from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


def _client():
    return TestClient(app)


def _register(c):
    r = c.post("/api/auth/register", json={"nickname": "notif_" + uuid.uuid4().hex[:8], "password": "test-pass-123456"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _future(c, title, unlock_iso, now):
    with patch("app.utils.timeutil.now_utc_naive", return_value=now):
        r = c.post("/api/diary", json={
            "content": "未来信正文-" + title, "kind": "capsule", "title": title, "unlock_at": unlock_iso,
        })
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_due_notification_is_unique_no_preview_and_open_marks_read():
    with _client() as c:
        _register(c)
        base = datetime(2026, 12, 21, 10, 0, 0)
        unlock = base + timedelta(days=7)
        did = _future(c, "七天信", unlock.isoformat(), base)

        with patch("app.utils.timeutil.now_utc_naive", return_value=base):
            assert c.get("/api/notifications/unread").json()["unread"] == 0
            assert c.get("/api/notifications").json()["items"] == []

        due = unlock + timedelta(seconds=1)
        with patch("app.utils.timeutil.now_utc_naive", return_value=due):
            first = c.get("/api/notifications").json()["items"]
            assert len(first) == 1
            n = first[0]
            assert n["type"] == "future_due" and n["event"] == "future_due"
            assert n["available"] is True and n["is_read"] is False
            assert "正文" not in n["content"] and "七天信" not in n["content"]
            # Calling unread/list again must not duplicate the due notice.
            assert c.get("/api/notifications/unread").json()["unread"] == 1
            assert len([x for x in c.get("/api/notifications").json()["items"] if x["event"] == "future_due"]) == 1
            opened = c.post(f"/api/diary/{did}/open", json={"operation_id": "open-once"})
            assert opened.status_code == 200 and opened.json()["content"] == "未来信正文-七天信"
            assert c.get("/api/notifications/unread").json()["unread"] == 0
            items = [x for x in c.get("/api/notifications").json()["items"] if x["event"] == "future_due"]
            assert len(items) == 1 and items[0]["is_read"] is True
            # Re-open is idempotent and still does not create a second notice.
            assert c.post(f"/api/diary/{did}/open", json={"operation_id": "open-once"}).status_code == 200
            assert len([x for x in c.get("/api/notifications").json()["items"] if x["event"] == "future_due"]) == 1


def test_notifications_single_read_all_read_and_removed_target_redaction():
    with _client() as c, _client() as other:
        _register(c)
        _register(other)
        base = datetime(2026, 12, 21, 10, 0, 0)
        unlock = base + timedelta(days=1)
        one = _future(c, "第一封", unlock.isoformat(), base)
        two = _future(c, "第二封", unlock.isoformat(), base)
        due = unlock + timedelta(seconds=1)
        with patch("app.utils.timeutil.now_utc_naive", return_value=due):
            items = [x for x in c.get("/api/notifications").json()["items"] if x["event"] == "future_due"]
            assert len(items) == 2
            first = items[0]
            # Removing a target makes the existing notification unavailable and redacted.
            assert c.delete(f"/api/diary/{two}").status_code == 204
            after_trash = c.get("/api/notifications").json()["items"]
            trash_notice = next(x for x in after_trash if x["object_id"] == two)
            assert trash_notice["available"] is False and trash_notice["content"] == "内容已不可用"
            # Foreign user cannot mark owner's notice read.
            other_id = other.get("/api/notifications").json()["items"]
            assert other_id == []
            owner_notice = next(x for x in c.get("/api/notifications").json()["items"] if x["object_id"] == one)
            assert other.post(f"/api/notifications/{owner_notice['id']}/read").json()["success"] is False
            marked = c.post(f"/api/notifications/{owner_notice['id']}/read").json()
            assert marked["success"] is True and marked["unread"] == 1
            all_read = c.post("/api/notifications/read-all").json()
            assert all_read["success"] is True and all_read["unread"] == 0
            assert c.get("/api/notifications/unread").json()["unread"] == 0
