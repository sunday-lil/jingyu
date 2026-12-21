from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal, engine
from app.models.diary import Diary, DiaryPick
from app.models.energy import EnergyRecord, MusicListenReward
from app.models.garden import UserFlower
from app.models.user import User
from app.config import settings
from app.models.music import Music
from app.utils import timeutil
def new_client():
    return TestClient(app)

def register(client, nickname, password="test-pass-123456"):
    r = client.post("/api/auth/register", json={"nickname": nickname, "password": password})
    assert r.status_code == 201, r.text
    return r.json()


def _user(name):
    c = new_client()
    with c:
        data = register(c, name)
    return c, data["id"]


def _client():
    return TestClient(app)


def _balance(uid):
    s = SessionLocal()
    try:
        u = s.get(User, uid)
        return u.total_energy, u.leaves, u.resource_version
    finally:
        s.close()


def test_diary_operation_conflict_and_trim_before_limit(client):
    nick = "rw_op_" + uuid.uuid4().hex[:8]
    d = register(client, nick)
    op = "rw-" + uuid.uuid4().hex
    r1 = client.post("/api/diary", json={"content": "  " + ("甲" * 4998) + "  ", "operation_id": op})
    assert r1.status_code == 201 and isinstance(r1.json()["id"], int)
    # 同号同内容可以重放；同号异内容/异可见性必须 409。
    assert client.post("/api/diary", json={"content": "甲" * 4998, "operation_id": op}).status_code == 201
    assert client.post("/api/diary", json={"content": "另一篇", "operation_id": op}).status_code == 409
    assert client.post("/api/diary", json={"content": "甲" * 4998, "is_public": True, "operation_id": op}).status_code == 409
    s = SessionLocal()
    try:
        assert s.query(EnergyRecord).filter_by(user_id=d["id"], source="write_diary").count() == 1
    finally:
        s.close()


def test_pick_get_is_read_only_and_confirm_is_idempotent():
    author, aid = _user("rw_a_" + uuid.uuid4().hex[:6])
    picker, pid = _user("rw_p_" + uuid.uuid4().hex[:6])
    with author, picker:
        did = author.post("/api/diary", json={"content": "合成公开", "is_public": True}).json()["id"]
        with patch("app.services.diary_service.random.choice", side_effect=lambda rows: next(d for d in rows if d.id == did)):
            r = picker.get("/api/diary/pick/random")
        assert r.status_code == 200 and r.json()["id"] == did
        s = SessionLocal()
        try:
            assert s.query(DiaryPick).filter_by(user_id=pid).count() == 0
        finally:
            s.close()
        assert picker.post(f"/api/diary/{did}/picked").status_code == 200
        assert picker.post(f"/api/diary/{did}/picked").status_code == 200
        s = SessionLocal()
        try:
            assert s.query(DiaryPick).filter_by(user_id=pid, diary_id=did).count() == 1
        finally:
            s.close()


def test_music_rolling_window_uses_same_injected_clock():
    c = _client()
    with c:
        name = "rw_music_" + uuid.uuid4().hex[:6]
        uid = c.post("/api/auth/register", json={"nickname": name, "password": "test-pass-123456"}).json()["id"]
        s = SessionLocal()
        try:
            m = s.query(Music).first()
            # 临时测试静态目录中准备一个可播放尺寸文件。
            rel = m.audio_url.removeprefix("/static/")
            path = settings.static_dir / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x" * 12000)
            mid = m.id
        finally:
            s.close()
        base = datetime(2026, 12, 20, 10, 0, 0)
        def call(now):
            with patch("app.routers.music.timeutil.now_utc_naive", return_value=now):
                return c.post("/api/music/listen-complete", json={"music_id": mid, "progress": 0.9}).json()["granted"]
        assert call(base) is True
        assert call(base + timedelta(seconds=86399)) is False
        assert call(base + timedelta(seconds=86400)) is True
        assert call(base + timedelta(seconds=86401)) is False


def test_music_limit_does_not_reserve_window_without_reward(client):
    """R04: daily cap rejection must not occupy a rolling track window."""
    from datetime import datetime
    from app.models.energy import MusicListenReward
    from app.models.user import User
    from app.models.music import Music
    from app.config import settings
    from app.utils import timeutil

    nick = "rw_cap_" + uuid.uuid4().hex[:6]
    data = register(client, nick)
    s = SessionLocal()
    try:
        user = s.get(User, data["id"])
        user.total_energy = 0
        track = s.query(Music).first()
        path = settings.static_dir / track.audio_url.removeprefix("/static/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x" * 12000)
        now = datetime(2026, 12, 20, 12, 0, 0)
        for i in range(20):
            s.add(EnergyRecord(
                user_id=user.id, amount=1, source="listen_music",
                music_id=9000 + i, created_at=now,
            ))
        s.commit()
        mid = track.id
    finally:
        s.close()

    with patch("app.utils.timeutil.now_utc_naive", return_value=now):
        response = client.post("/api/music/listen-complete", json={"music_id": mid, "progress": 0.9})
    assert response.status_code == 200
    assert response.json()["granted"] is False

    # A fresh Session verifies state after the request transaction has ended.
    s = SessionLocal()
    try:
        assert s.query(MusicListenReward).filter_by(user_id=data["id"], music_id=mid).count() == 0
        assert s.query(EnergyRecord).filter_by(user_id=data["id"], music_id=mid, source="listen_music").count() == 0
        assert s.get(User, data["id"]).total_energy == 0
    finally:
        s.close()

    # Once the Shanghai calendar day changes, the same track can be rewarded.
    tomorrow = now + timedelta(days=1)
    with patch("app.utils.timeutil.now_utc_naive", return_value=tomorrow):
        retry = client.post("/api/music/listen-complete", json={"music_id": mid, "progress": 0.9})
    assert retry.status_code == 200 and retry.json()["granted"] is True
    s = SessionLocal()
    try:
        assert s.query(MusicListenReward).filter_by(user_id=data["id"], music_id=mid).count() == 1
        assert s.query(EnergyRecord).filter_by(user_id=data["id"], music_id=mid, source="listen_music").count() == 1
        assert s.get(User, data["id"]).total_energy == 1
    finally:
        s.close()


def test_music_concurrent_window_grants_once():
    c = _client()
    with c:
        name = "rw_race_" + uuid.uuid4().hex[:6]
        uid = c.post("/api/auth/register", json={"nickname": name, "password": "test-pass-123456"}).json()["id"]
    c1, c2 = _client(), _client()
    with c1, c2:
        for x in (c1, c2):
            assert x.post("/api/auth/login", json={"nickname": name, "password": "test-pass-123456"}).status_code == 200
        s = SessionLocal()
        try:
            m = s.query(Music).first()
            path = settings.static_dir / m.audio_url.removeprefix("/static/")
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(b"x" * 12000)
            mid = m.id
        finally:
            s.close()
        import threading
        from app.services import energy_service
        original = energy_service.claim_music_window
        barrier = threading.Barrier(2)
        def synchronized(*args, **kwargs):
            barrier.wait(timeout=5)
            return original(*args, **kwargs)
        def one(client):
            return client.post("/api/music/listen-complete", json={"music_id": mid, "progress": 0.9}).json()["granted"]
        with patch.object(energy_service, "claim_music_window", side_effect=synchronized):
            with ThreadPoolExecutor(2) as pool:
                flags = list(pool.map(one, [c1, c2]))
        assert flags.count(True) == 1
        s = SessionLocal()
        try:
            assert s.query(EnergyRecord).filter_by(user_id=uid, music_id=mid, source="listen_music").count() == 1
            assert s.query(MusicListenReward).filter_by(user_id=uid, music_id=mid).count() == 1
        finally:
            s.close()


def test_water_has_ledger_and_therapy_cross_day_resets():
    c = _client()
    with c:
        name = "rw_water_" + uuid.uuid4().hex[:6]
        uid = c.post("/api/auth/register", json={"nickname": name, "password": "test-pass-123456"}).json()["id"]
        s = SessionLocal()
        try:
            u = s.get(User, uid); u.total_energy = 2
            f = UserFlower(user_id=uid, flower_type="合成", stage="seed", watered_count=0)
            s.add(f); s.commit(); fid = f.id
        finally:
            s.close()
        assert c.post(f"/api/garden/flowers/{fid}/water").status_code == 200
        assert c.post(f"/api/garden/flowers/{fid}/water").status_code == 200
        s = SessionLocal()
        try:
            assert s.query(EnergyRecord).filter_by(user_id=uid, source="water").count() == 2
            assert s.get(User, uid).total_energy == 0
        finally:
            s.close()
        # 跟练跨上海自然日：第二次必须重新可用。
        today = timeutil.today_local(); end = timeutil.day_bounds_utc_naive(today)[1]
        with patch("app.services.therapy_service.timeutil.now_utc_naive", return_value=end - timedelta(seconds=1)) as now:
            assert c.post("/api/therapy/baduanjin/checkin", json={"move_key": "general"}).status_code == 200
            now.return_value = end
            assert c.post("/api/therapy/baduanjin/checkin", json={"move_key": "general"}).status_code == 200


def test_pid_identity_checks_real_creation_time():
    import start, os, json, tempfile
    from pathlib import Path
    folder = Path(tempfile.mkdtemp())
    monkeypatch = __import__('pytest').MonkeyPatch()
    monkeypatch.setattr(start, 'RUN_DIR', folder)
    monkeypatch.setattr(start, 'PID_META', folder / 'healing.pid.json')
    monkeypatch.setattr(start, 'VITE_META', folder / 'vite.pid.json')
    meta = start.PID_META
    start._write_pid_meta(meta, os.getpid())
    assert start._pid_identity_ok(os.getpid(), meta) is True
    data = json.loads(meta.read_text())
    data["creation_time"] = "1"
    meta.write_text(json.dumps(data))
    assert start._pid_identity_ok(os.getpid(), meta) is False
    monkeypatch.undo()


def test_test_fixture_rejects_explicit_non_temp_database(tmp_path):
    import os, subprocess, sys
    outside = tmp_path / "outside.db"
    outside.write_bytes(b"sentinel")
    env = dict(os.environ, QI_DATABASE_URL="sqlite:///" + outside.as_posix())
    r = subprocess.run([sys.executable, "-c", "import runpy;runpy.run_path('tests/conftest.py')"], env=env, capture_output=True)
    assert r.returncode != 0
    assert outside.read_bytes() == b"sentinel"


def test_idempotency_conflict_vs_replay_api_contract(client):
    d=register(client,'rw_contract_'+uuid.uuid4().hex[:6]); op='contract-'+uuid.uuid4().hex
    first=client.post('/api/diary',json={'content':'snapshot','is_public':False,'operation_id':op}).json()
    replay=client.post('/api/diary',json={'content':'snapshot','is_public':False,'operation_id':op})
    assert replay.status_code==201 and replay.json()['idempotent_replay'] is True
    assert replay.json()['is_public'] is False and 'resource_version' in replay.json()
    conflict=client.post('/api/diary',json={'content':'snapshot','is_public':True,'operation_id':op})
    assert conflict.status_code==409
    s=SessionLocal()
    try:
            assert s.query(EnergyRecord).filter_by(user_id=d['id'],source='write_diary').count()==1
    finally:s.close()


def test_badge_response_contains_each_badges_own_leaf_reward(client):
    nick = "rw_badge_" + uuid.uuid4().hex[:6]
    data = register(client, nick)
    s = SessionLocal()
    try:
        for i in range(29):
            s.add(Diary(user_id=data["id"], content=f"合成日记{i}", is_public=False))
        s.commit()
    finally:
        s.close()
    response = client.post("/api/diary", json={"content": "第三十篇", "is_public": False})
    assert response.status_code == 201
    badges = response.json()["new_badges"]
    assert len(badges) == 1
    assert badges[0]["name"] == "日记达人"
    assert badges[0]["leaves"] == 20
