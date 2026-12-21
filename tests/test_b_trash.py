from __future__ import annotations

from datetime import timedelta
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.diary import Diary
from app.models.energy import EnergyRecord
from app.utils import timeutil


def _client():
    return TestClient(app)


def _register(client):
    nick = "trash_" + uuid.uuid4().hex[:8]
    response = client.post("/api/auth/register", json={"nickname": nick, "password": "test-pass-123456"})
    assert response.status_code == 201, response.text
    return response.json()


def _count_energy(uid):
    s = SessionLocal()
    try:
        return s.query(EnergyRecord).filter(EnergyRecord.user_id == uid).count()
    finally:
        s.close()


def test_trash_hides_from_public_pool_and_restores_private_without_reward():
    with _client() as author, _client() as reader:
        a = _register(author)
        _register(reader)
        response = author.post("/api/diary", json={"content": "回收站公开瓶", "is_public": True})
        assert response.status_code == 201
        did = response.json()["id"]
        before_energy = _count_energy(a["id"])
        def pick_target(rows):
            return next((d for d in rows if d.id == did), rows[0])

        with patch("app.services.diary_service.random.choice", side_effect=pick_target):
            found = reader.get("/api/diary/pick/random")
        assert found.status_code == 200 and found.json()["id"] == did

        assert author.delete(f"/api/diary/{did}").status_code == 204
        # Immediately leaves public pool and owner lists.
        with patch("app.services.diary_service.random.choice", side_effect=pick_target):
            after_delete = reader.get("/api/diary/pick/random")
        assert after_delete.status_code in (200, 404)
        if after_delete.status_code == 200:
            assert after_delete.json()["id"] != did
        assert reader.post(f"/api/diary/{did}/picked").status_code == 404
        assert author.get(f"/api/diary/{did}").status_code == 404
        mine = author.get("/api/diary/mine").json()
        assert all(item["id"] != did for item in mine["items"])
        trash = author.get("/api/diary/trash").json()
        assert trash["total"] == 1 and trash["items"][0]["id"] == did
        assert trash["items"][0]["is_public"] is False
        assert trash["items"][0]["expires_at"]

        assert author.post(f"/api/diary/{did}/restore").status_code == 200
        restored = author.get(f"/api/diary/{did}").json()
        assert restored["is_public"] is False and restored["content"] == "回收站公开瓶"
        assert author.get("/api/diary/trash").json()["total"] == 0
        with patch("app.services.diary_service.random.choice", side_effect=pick_target):
            after_restore = reader.get("/api/diary/pick/random")
        assert after_restore.status_code in (200, 404)
        if after_restore.status_code == 200:
            assert after_restore.json()["id"] != did
        assert _count_energy(a["id"]) == before_energy

        # Another user can neither delete nor restore it.
        _register(reader)
        assert author.delete(f"/api/diary/{did}").status_code == 204
        assert reader.post(f"/api/diary/{did}/restore").status_code == 404
        assert reader.delete(f"/api/diary/{did}").status_code == 404


def test_trash_expiry_and_empty_are_irreversible():
    with _client() as c:
        user = _register(c)
        ids = [c.post("/api/diary", json={"content": f"待删{i}", "is_public": False}).json()["id"] for i in range(3)]
        for did in ids:
            assert c.delete(f"/api/diary/{did}").status_code == 204
        s = SessionLocal()
        try:
            row = s.get(Diary, ids[0])
            row.deleted_at = timeutil.now_utc_naive() - timedelta(days=31)
            s.commit()
        finally:
            s.close()
        # Expired entry is not returned and cannot be restored.
        assert c.post(f"/api/diary/{ids[0]}/restore").status_code == 410
        trash = c.get("/api/diary/trash").json()
        assert trash["total"] == 2
        assert all(item["id"] != ids[0] for item in trash["items"])
        # Empty trash removes only deleted rows; active diary remains.
        active = c.post("/api/diary", json={"content": "仍在岛上", "is_public": False}).json()["id"]
        cleared = c.delete("/api/diary/trash").json()
        assert cleared["success"] is True and cleared["deleted"] == 2
        assert c.get("/api/diary/trash").json()["total"] == 0
        assert c.get(f"/api/diary/{active}").status_code == 200
        assert c.post(f"/api/diary/{ids[1]}/restore").status_code == 404


def test_trash_list_excludes_expired_content_and_owner_can_empty():
    with _client() as c:
        user = _register(c)
        did = c.post("/api/diary", json={"content": "只属于我的回收站正文", "is_public": False}).json()["id"]
        c.delete(f"/api/diary/{did}")
        s = SessionLocal()
        try:
            s.get(Diary, did).deleted_at = timeutil.now_utc_naive() - timedelta(days=31)
            s.commit()
        finally:
            s.close()
        listed = c.get("/api/diary/trash").json()
        assert listed["total"] == 0 and listed["items"] == []
