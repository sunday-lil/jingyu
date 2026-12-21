from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.energy import EnergyRecord


def _client():
    return TestClient(app)


def _register(client):
    nick = "draft_" + uuid.uuid4().hex[:8]
    r = client.post("/api/auth/register", json={"nickname": nick, "password": "test-pass-123456"})
    assert r.status_code == 201, r.text
    return r.json()


def _energy_count(uid):
    s = SessionLocal()
    try:
        return s.query(EnergyRecord).filter(EnergyRecord.user_id == uid).count()
    finally:
        s.close()


def test_server_drafts_are_private_versioned_and_do_not_grant_rewards():
    with _client() as c:
        me = _register(c)
        d = c.post("/api/diary/drafts", json={"content": "第一版草稿", "mode": "private"})
        assert d.status_code == 201, d.text
        draft = d.json()
        assert draft["revision"] == 1 and draft["content"] == "第一版草稿"
        assert _energy_count(me["id"]) == 0
        listed = c.get("/api/diary/drafts").json()
        assert len(listed["items"]) == 1 and listed["items"][0]["id"] == draft["id"]

        updated = c.put(f"/api/diary/drafts/{draft['id']}", json={
            "content": "第二版草稿", "mode": "capsule", "revision": 1,
        })
        assert updated.status_code == 200, updated.text
        assert updated.json()["revision"] == 2 and updated.json()["mode"] == "capsule"

        # A stale editor cannot overwrite the newer revision.
        stale = c.put(f"/api/diary/drafts/{draft['id']}", json={
            "content": "旧端覆盖", "mode": "private", "revision": 1,
        })
        assert stale.status_code == 409
        current = c.get("/api/diary/drafts").json()["items"][0]
        assert current["content"] == "第二版草稿" and current["revision"] == 2
        assert _energy_count(me["id"]) == 0

        # Drafts are isolated by owner.
        with _client() as other:
            _register(other)
            assert other.get("/api/diary/drafts").json()["items"] == []
            assert other.put(f"/api/diary/drafts/{draft['id']}", json={
                "content": "越权", "mode": "private", "revision": 2,
            }).status_code == 404
            assert other.delete(f"/api/diary/drafts/{draft['id']}").status_code == 404


def test_submitting_diary_consumes_draft_and_replay_does_not_duplicate_reward():
    with _client() as c:
        me = _register(c)
        draft = c.post("/api/diary/drafts", json={"content": "从草稿提交", "mode": "capsule"}).json()
        op = "draft-submit-" + uuid.uuid4().hex
        r = c.post("/api/diary", json={
            "content": "从草稿提交", "is_public": False, "operation_id": op, "draft_id": draft["id"],
        })
        assert r.status_code == 201, r.text
        assert r.json()["granted_energy"] == 2
        assert c.get("/api/diary/drafts").json()["items"] == []
        before = _energy_count(me["id"])
        replay = c.post("/api/diary", json={
            "content": "从草稿提交", "is_public": False, "operation_id": op, "draft_id": draft["id"],
        })
        assert replay.status_code == 201 and replay.json()["idempotent_replay"] is True
        assert _energy_count(me["id"]) == before
        assert c.get("/api/diary/mine").json()["total"] == 1


def test_draft_can_be_discarded_and_does_not_accept_foreign_draft_on_submit():
    with _client() as c:
        _register(c)
        draft = c.post("/api/diary/drafts", json={"content": "将被丢弃", "mode": "private"}).json()
        assert c.delete(f"/api/diary/drafts/{draft['id']}").status_code == 204
        assert c.get("/api/diary/drafts").json()["items"] == []
        with _client() as other:
            _register(other)
            own = other.post("/api/diary/drafts", json={"content": "别人的草稿", "mode": "private"}).json()
            r = c.post("/api/diary", json={
                "content": "不该保存", "is_public": False, "operation_id": "foreign-draft-" + uuid.uuid4().hex,
                "draft_id": own["id"],
            })
            assert r.status_code == 404
            assert c.get("/api/diary/mine").json()["total"] == 0
