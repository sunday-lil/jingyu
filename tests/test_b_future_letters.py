from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.diary import Diary
from app.models.energy import EnergyRecord


def _client():
    return TestClient(app)


def _register(c):
    r = c.post("/api/auth/register", json={"nickname": "letter_" + uuid.uuid4().hex[:8], "password": "test-pass-123456"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _energy(uid):
    s = SessionLocal()
    try:
        return s.query(EnergyRecord).filter(EnergyRecord.user_id == uid).count()
    finally:
        s.close()


def test_future_letter_hides_content_until_due_and_open_is_idempotent():
    with _client() as c:
        uid = _register(c)
        base = datetime(2026, 12, 21, 10, 0, 0)
        unlock = base + timedelta(days=7)
        with patch("app.utils.timeutil.now_utc_naive", return_value=base):
            r = c.post("/api/diary", json={
                "content": "到期后才能看的未来信", "kind": "capsule",
                "title": "给七天后", "unlock_at": unlock.isoformat(),
            })
        assert r.status_code == 201, r.text
        data = r.json()
        assert data["kind"] == "capsule" and data["status"] == "sealed"
        assert "content" not in data
        did = data["id"]
        before = _energy(uid)

        with patch("app.utils.timeutil.now_utc_naive", return_value=base):
            mine = c.get("/api/diary/mine").json()["items"]
            row = next(x for x in mine if x["id"] == did)
            assert row["kind"] == "capsule" and row["status"] == "sealed"
            assert row["title"] == "给七天后" and "content" not in row
            detail = c.get(f"/api/diary/{did}").json()
            assert "content" not in detail and detail["status"] == "sealed"
            early = c.post(f"/api/diary/{did}/open", json={"operation_id": "open-1"})
            assert early.status_code == 409 and "2026-12-28" in early.text
            assert c.get(f"/api/diary/{did}").json().get("content") is None
            assert c.post(f"/api/diary/{did}/extract", json={"revision": 1}).status_code == 409

        opened_at = unlock + timedelta(seconds=2)
        with patch("app.utils.timeutil.now_utc_naive", return_value=unlock + timedelta(seconds=1)):
            # Due but not opened yet: content still stays out of list/detail.
            assert "content" not in c.get(f"/api/diary/{did}").json()
        with patch("app.utils.timeutil.now_utc_naive", return_value=opened_at):
            first = c.post(f"/api/diary/{did}/open", json={"operation_id": "open-1"})
            assert first.status_code == 200, first.text
            assert first.json()["content"] == "到期后才能看的未来信"
            assert first.json()["status"] == "opened"
            second = c.post(f"/api/diary/{did}/open", json={"operation_id": "open-1"})
            assert second.status_code == 200 and second.json()["opened_at"] == first.json()["opened_at"]
            # Opened letters remain private and readable, but cannot be directly made public.
            assert c.get(f"/api/diary/{did}").json()["content"] == "到期后才能看的未来信"
            assert c.patch(f"/api/diary/{did}", json={"revision": 1, "is_public": True}).status_code == 409
            wrong = c.post(f"/api/diary/{did}/extract", json={"revision": 99})
            assert wrong.status_code == 409
            extracted = c.post(f"/api/diary/{did}/extract", json={"revision": 1})
            assert extracted.status_code == 200, extracted.text
            assert extracted.json()["kind"] == "note" and extracted.json()["content"] == "到期后才能看的未来信"
            assert extracted.json()["id"] == did
            assert c.get(f"/api/diary/{did}").json()["kind"] == "note"
        assert _energy(uid) == before


def test_future_letter_rejects_invalid_fields_and_preserves_expiry_in_trash():
    with _client() as c:
        uid = _register(c)
        future = (datetime(2026, 12, 22, 10, 0, 0)).isoformat()
        assert c.post("/api/diary", json={
            "content": "不能公开封存", "kind": "capsule", "is_public": True, "unlock_at": future,
        }).status_code == 422
        assert c.post("/api/diary", json={"content": "缺时间", "kind": "capsule"}).status_code == 422
        assert c.post("/api/diary", json={
            "content": "过去时间", "kind": "capsule", "unlock_at": datetime(2020, 1, 1).isoformat(),
        }).status_code == 422

        with patch("app.utils.timeutil.now_utc_naive", return_value=datetime(2026, 12, 21, 10, 0, 0)):
            created = c.post("/api/diary", json={
                "content": "放进回收站也仍然封存", "kind": "capsule", "unlock_at": future,
            }).json()
            did = created["id"]
            assert created["status"] == "sealed"
            # Sealed content cannot be edited.
            assert c.patch(f"/api/diary/{did}", json={
                "revision": 1, "content": "偷改正文",
            }).status_code == 409
            # Stale revision also conflicts.
            assert c.patch(f"/api/diary/{did}", json={"revision": 2, "title": "x"}).status_code == 409
            assert c.delete(f"/api/diary/{did}").status_code == 204
            trash = c.get("/api/diary/trash").json()["items"][0]
            assert trash["kind"] == "capsule" and trash["is_public"] is False and "content" not in trash
            assert c.post(f"/api/diary/{did}/restore").status_code == 200
            restored = c.get(f"/api/diary/{did}").json()
            assert restored["kind"] == "capsule" and restored["status"] == "sealed"
            assert restored["unlock_at"] == future and "content" not in restored


def test_patch_revision_public_bottle_roundtrip():
    with _client() as c:
        _register(c)
        d = c.post("/api/diary", json={"content": "普通私密", "is_public": False}).json()
        did = d["id"]
        assert d["kind"] == "note" and d["revision"] == 1
        public = c.patch(f"/api/diary/{did}", json={"revision": 1, "is_public": True, "title": "公开标题"})
        assert public.status_code == 200, public.text
        assert public.json()["kind"] == "bottle" and public.json()["is_public"] is True
        assert public.json()["revision"] == 2
        assert c.patch(f"/api/diary/{did}", json={"revision": 1, "content": "旧版本"}).status_code == 409
        private = c.patch(f"/api/diary/{did}", json={"revision": 2, "is_public": False})
        assert private.status_code == 200 and private.json()["kind"] == "note"
        assert private.json()["is_public"] is False and private.json()["revision"] == 3
