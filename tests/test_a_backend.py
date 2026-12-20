from __future__ import annotations

from datetime import timedelta
import uuid
import pytest
from app.database import SessionLocal, engine
from app.config import settings
from app.models.diary import Diary, DiaryPick
from app.models.energy import EnergyRecord
from app.models.garden import UserFlower, STAGE_BLOOM, STAGE_WILTED
from app.models.mood import MoodCheckin
from app.models.user import User
from app.utils.timeutil import today_local
from fastapi.testclient import TestClient
from app.main import app

def new_client():
    return TestClient(app)

def register(client, nickname, password="test-pass-123456"):
    r = client.post("/api/auth/register", json={"nickname": nickname, "password": password})
    assert r.status_code == 201, r.text
    return r.json()


def uid_of(nickname: str) -> int:
    s = SessionLocal()
    try:
        return s.query(User).filter(User.nickname == nickname).one().id
    finally:
        s.close()


def test_diary_defaults_private_and_boundaries(client):
    nick = "t_j01_" + uuid.uuid4().hex[:8]
    data = register(client, nick)
    r1 = client.post("/api/diary", json={"content": "只给自己看的第一篇"})
    assert r1.status_code == 201
    r2 = client.post("/api/diary", json={"content": "第二篇"})
    assert r2.status_code == 201
    assert r1.json()["id"] != r2.json()["id"]
    s = SessionLocal()
    try:
        rows = s.query(Diary).filter(Diary.user_id == data["id"]).all()
        assert len(rows) == 2 and all(not x.is_public for x in rows)
    finally:
        s.close()
    assert client.post("/api/diary", json={"content": "   \n\t"}).status_code == 422
    assert client.post("/api/diary", json={"content": "a" * 5000}).status_code == 201
    assert client.post("/api/diary", json={"content": "a" * 5001}).status_code == 422


def test_streak_reward_once_per_streak_segment(client):
    nick = "t_streak_" + uuid.uuid4().hex[:8]
    data = register(client, nick)
    s = SessionLocal()
    try:
        today = today_local()
        for i in range(1, 7):
            s.add(MoodCheckin(user_id=data["id"], check_date=today - timedelta(days=i), mood_emoji="calm"))
        s.commit()
    finally:
        s.close()
    r = client.post("/api/mood/checkin", json={"mood_emoji": "calm"})
    assert r.status_code == 200, r.text
    r_batch = client.post("/api/mood/checkin/batch", json={"mood_emojis": ["happy", "calm", "tired"]})
    assert r_batch.status_code == 200
    r2 = client.post("/api/mood/checkin", json={"mood_emoji": "calm"})
    assert r2.status_code == 200
    s = SessionLocal()
    try:
        assert s.query(MoodCheckin).filter(MoodCheckin.user_id == data["id"], MoodCheckin.check_date == today_local()).count() == 5
        streak = s.query(EnergyRecord).filter(EnergyRecord.user_id == data["id"], EnergyRecord.source == "streak_7").all()
        assert len(streak) == 1 and streak[0].amount == 5
    finally:
        s.close()


def test_pick_badge_requires_distinct_picked_bottles(client, monkeypatch):
    author = "t_author_" + uuid.uuid4().hex[:8]
    picker = "t_picker_" + uuid.uuid4().hex[:8]
    a = new_client(); p = new_client()
    with a, p:
        ad = register(a, author)
        register(p, picker)
        for i in range(10):
            assert a.post("/api/diary", json={"content": f"公开瓶子 {i}", "is_public": True}).status_code == 201
        s = SessionLocal()
        try:
            from app.services import diary_service
            ids = [d.id for d in s.query(Diary).filter(Diary.user_id == ad["id"], Diary.is_public == True).all()]
            seq = iter(ids)
            monkeypatch.setattr(diary_service.random, "choice", lambda candidates: s.get(Diary, next(seq)))
            for _ in range(10):
                r = p.get("/api/diary/pick/random")
                assert r.status_code == 200, r.text
        finally:
            s.close()
        s = SessionLocal()
        try:
            assert s.query(DiaryPick).filter(DiaryPick.user_id == uid_of(picker)).count() == 10
            badges = s.query(EnergyRecord).filter(EnergyRecord.user_id == uid_of(picker)).all()
            assert any(r.source == "encourage" for r in badges) is False
        finally:
            s.close()


def test_flower_read_is_derived_and_collect_once(client):
    nick = "t_flower_" + uuid.uuid4().hex[:8]
    data = register(client, nick)
    s = SessionLocal()
    try:
        f = UserFlower(user_id=data["id"], flower_type="茉莉", stage=STAGE_BLOOM, watered_count=0,
                       bloom_at=today_local() - timedelta(days=9), last_watered_at=today_local() - timedelta(days=9))
        s.add(f); s.commit(); fid = f.id
    finally:
        s.close()
    r = client.get("/api/garden/flowers")
    assert r.status_code == 200
    assert next(x for x in r.json()["items"] if x["id"] == fid)["stage"] == STAGE_WILTED
    s = SessionLocal()
    try:
        assert s.get(UserFlower, fid).stage == STAGE_BLOOM  # GET 不落写
        before = s.get(User, data["id"]).leaves
    finally:
        s.close()
    r = client.post(f"/api/garden/flowers/{fid}/collect")
    assert r.status_code == 200, r.text
    s = SessionLocal()
    try:
        assert s.get(UserFlower, fid) is None
        assert s.get(User, data["id"]).leaves == before + 2
    finally:
        s.close()
    assert client.post(f"/api/garden/flowers/{fid}/collect").status_code in (400, 404, 409)


def test_music_playable_flags_and_rejects_placeholder(client):
    r = client.get("/api/music", params={"category": "western"})
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 6 and all(x["playable"] is False for x in rows)
    r2 = client.post("/api/music/listen-complete", json={"music_id": rows[0]["id"], "progress": 0.95})
    assert r2.status_code in (400, 401)


def test_isolated_database_guard():
    assert "healing-test.db" in str(engine.url.database)
    assert "healing-test.db" in settings.database_url


def test_diary_operation_id_is_idempotent(client):
    nick = "t_idem_" + uuid.uuid4().hex[:8]
    data = register(client, nick)
    op = "op-" + uuid.uuid4().hex
    r1 = client.post("/api/diary", json={"content": "同一份保存", "operation_id": op})
    r2 = client.post("/api/diary", json={"content": "同一份保存", "operation_id": op})
    assert r1.status_code == 201 and r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"] and r2.json().get("idempotent_replay") is True
    s = SessionLocal()
    try:
        assert s.query(Diary).filter(Diary.user_id == data["id"], Diary.operation_id == op).count() == 1
        award = s.query(EnergyRecord).filter(EnergyRecord.user_id == data["id"], EnergyRecord.source == "write_diary").all()
        assert len(award) == 1
    finally:
        s.close()
    op2 = "op-" + uuid.uuid4().hex
    r3 = client.post("/api/diary", json={"content": "同一份保存", "operation_id": op2})
    assert r3.status_code == 201 and r3.json()["id"] != r1.json()["id"]


def test_daily_limit_boundaries_follow_shanghai_day(client, monkeypatch):
    import datetime as dt
    from app.utils import timeutil
    from app.services.energy_service import today_grant_total
    nick = "t_tz_" + uuid.uuid4().hex[:8]
    data = register(client, nick)
    monkeypatch.setattr(timeutil, "today_local", lambda: dt.date(2026, 12, 20))
    s = SessionLocal()
    try:
        # 2026-12-20 Asia/Shanghai = [2026-12-19 16:00Z, 2026-12-20 16:00Z)
        s.add_all([
            EnergyRecord(user_id=data["id"], amount=1, source="checkin", created_at=dt.datetime(2026,12,19,15,59,59)),
            EnergyRecord(user_id=data["id"], amount=1, source="checkin", created_at=dt.datetime(2026,12,19,16,0,0)),
            EnergyRecord(user_id=data["id"], amount=1, source="checkin", created_at=dt.datetime(2026,12,20,15,59,59)),
            EnergyRecord(user_id=data["id"], amount=1, source="checkin", created_at=dt.datetime(2026,12,20,16,0,0)),
        ])
        s.commit()
        assert today_grant_total(s, data["id"], "checkin") == 2
    finally:
        s.close()


def test_concurrent_water_with_two_dew_does_not_lose_update(client):
    from concurrent.futures import ThreadPoolExecutor
    from app.services.flower_service import water_flower
    from app.models.garden import UserFlower, STAGE_SPROUT
    nick = "t_water_" + uuid.uuid4().hex[:8]
    data = register(client, nick)
    s = SessionLocal()
    try:
        u = s.get(User, data["id"]); u.total_energy = 2
        f = UserFlower(user_id=u.id, flower_type="茉莉", stage="seed", watered_count=0)
        s.add(f); s.commit(); fid = f.id
    finally:
        s.close()
    def worker(_):
        ss = SessionLocal()
        try:
            uu = ss.get(User, data["id"]); ff = water_flower(ss, uu, fid); ss.commit(); return ff.stage
        finally:
            ss.close()
    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(worker, range(2)))
    assert len(results) == 2
    s = SessionLocal()
    try:
        f = s.get(UserFlower, fid); u = s.get(User, data["id"])
        assert f.stage == STAGE_SPROUT and f.watered_count == 0 and u.total_energy == 0
    finally:
        s.close()
