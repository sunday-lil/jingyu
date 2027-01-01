"""v2.8.1 首页改版后端契约：昵称 emoji 统一校验、日记本/时光胶囊分家、新增树种。"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.main import app
from app.utils.constants import DEFAULT_SHOP_ITEMS


def _client():
    return TestClient(app)


def _register(c, nickname: str | None = None):
    nick = nickname or ("rework_" + uuid.uuid4().hex[:8])
    r = c.post("/api/auth/register", json={"nickname": nick, "password": "test-pass-123456"})
    assert r.status_code == 201, r.text
    return r.json()


def test_register_rejects_emoji_nickname():
    with _client() as c:
        r = c.post("/api/auth/register", json={"nickname": "小鱼🐟", "password": "test-pass-123456"})
        assert r.status_code == 400, r.text
        assert "emoji" in r.text


def test_profile_nickname_rejects_emoji_and_accepts_plain_text():
    with _client() as c:
        _register(c)
        bad = c.patch("/api/profile", json={"nickname": "岛主🌙"})
        assert bad.status_code == 400, bad.text
        assert "emoji" in bad.text
        good = c.patch("/api/profile", json={"nickname": "静屿岛主"})
        assert good.status_code == 200, good.text
        assert good.json().get("nickname") == "静屿岛主"


def test_diary_note_and_capsule_are_listed_separately():
    with _client() as c:
        _register(c)
        unlock = (datetime.now() + timedelta(days=7)).isoformat()
        note = c.post("/api/diary", json={"content": "只写给自己看的日记本", "is_public": False})
        assert note.status_code == 201, note.text
        capsule = c.post("/api/diary", json={
            "content": "到期才拆的时光胶囊", "kind": "capsule", "unlock_at": unlock,
        })
        assert capsule.status_code == 201, capsule.text
        bottle = c.post("/api/diary", json={"content": "放进海里的漂流瓶", "is_public": True})
        assert bottle.status_code == 201, bottle.text

        note_id, capsule_id, bottle_id = note.json()["id"], capsule.json()["id"], bottle.json()["id"]

        # 日记本：只返回普通私密日记
        notebook = c.get("/api/diary/mine", params={"kind": "note"}).json()
        notebook_ids = {row["id"] for row in notebook["items"]}
        assert note_id in notebook_ids
        assert capsule_id not in notebook_ids and bottle_id not in notebook_ids

        # 不带 kind 时保持旧的「全部日记」行为
        everything = c.get("/api/diary/mine").json()
        assert {note_id, capsule_id, bottle_id}.issubset({row["id"] for row in everything["items"]})

        # 时光胶囊页：timed_only 只返回定时封存的胶囊
        capsules = c.get("/api/diary/capsule", params={"timed_only": True}).json()
        capsule_ids = {row["id"] for row in capsules["items"]}
        assert capsule_id in capsule_ids
        assert note_id not in capsule_ids and bottle_id not in capsule_ids

        # 不带 timed_only 时保持旧行为（全部私密日记），历史数据不消失
        legacy = c.get("/api/diary/capsule").json()
        legacy_ids = {row["id"] for row in legacy["items"]}
        assert {note_id, capsule_id}.issubset(legacy_ids)
        assert bottle_id not in legacy_ids

        # 非法的 kind 会被拒绝
        assert c.get("/api/diary/mine", params={"kind": "unknown"}).status_code == 422


def test_shop_includes_added_tree_species():
    names = {item["name"] for item in DEFAULT_SHOP_ITEMS if item["item_type"] == "flower"}
    assert {"枫树", "柳树", "桂树"}.issubset(names)
    for item in DEFAULT_SHOP_ITEMS:
        if item["item_type"] == "flower":
            assert item["cost_currency"] == "leaves"
