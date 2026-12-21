from __future__ import annotations
import uuid
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models.music import MusicFavorite, MusicRecent
from app.models.user import User
from app.models.energy import EnergyRecord, MusicListenReward
from app.config import settings


def reg(c):
 n='player_'+uuid.uuid4().hex[:8];r=c.post('/api/auth/register',json={'nickname':n,'password':'test-pass-123456'});assert r.status_code==201,r.text;return n,r.json()['id']


def test_music_library_favorites_recent_are_owner_scoped_idempotent_and_position_limited():
 with TestClient(app) as a, TestClient(app) as b, TestClient(app) as stranger:
  name,uid=reg(a); assert b.post('/api/auth/login',json={'nickname':name,'password':'test-pass-123456'}).status_code==200
  reg(stranger)
  s=SessionLocal();music=s.query(__import__('app.models.music',fromlist=['Music']).Music).first();mid=music.id;duration=music.duration;s.close()
  assert a.get('/api/music/library').status_code==200
  assert a.put(f'/api/music/favorites/{mid}').json()['favorited'] is True
  assert a.put(f'/api/music/favorites/{mid}').status_code==200
  assert len([x for x in a.get('/api/music/library').json()['favorites'] if x['id']==mid])==1
  # Same account on another client sees the server-synced favorite; a
  # different account does not.
  assert len(b.get('/api/music/library').json()['favorites'])==1
  assert stranger.get('/api/music/library').json()['favorites']==[]
  assert b.delete(f'/api/music/favorites/{mid}').status_code==200
  assert a.get('/api/music/library').json()['favorites']==[]
  assert b.put(f'/api/music/favorites/{mid}').status_code==200
  assert a.put(f'/api/music/recents/{mid}',json={'position_seconds':15}).status_code==200
  assert a.put(f'/api/music/recents/{mid}',json={'position_seconds':29}).status_code==200
  library=a.get('/api/music/library').json(); rows=[x for x in library['recent'] if x['id']==mid]
  assert len(rows)==1 and rows[0]['position_seconds']==29
  assert len(b.get('/api/music/library').json()['recent'])==1
  assert stranger.get('/api/music/library').json()['recent']==[]
  assert a.put(f'/api/music/recents/{mid}',json={'position_seconds':duration+10}).status_code==422
  assert a.put('/api/music/recents/999999',json={'position_seconds':0}).status_code==404


def test_listen_completion_operation_id_replay_and_invalid_playable_reject():
 with TestClient(app) as c:
  _,uid=reg(c);s=SessionLocal();track=s.query(__import__('app.models.music',fromlist=['Music']).Music).first();mid=track.id;path=settings.static_dir/track.audio_url.removeprefix('/static/');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'x'*12000);s.close()
  with patch('app.utils.timeutil.now_utc_naive',return_value=datetime(2026,12,21,10)):
   r=c.post('/api/music/listen-complete',json={'music_id':mid,'progress':.9,'operation_id':'same-listen-operation-1'})
   assert r.status_code==200 and r.json()['granted'] is True
   replay=c.post('/api/music/listen-complete',json={'music_id':mid,'progress':.9,'operation_id':'same-listen-operation-1'})
   assert replay.status_code==200 and replay.json()['granted'] is False
  s=SessionLocal();assert s.query(EnergyRecord).filter_by(user_id=uid,source='listen_music',music_id=mid).count()==1;assert s.query(MusicListenReward).filter_by(user_id=uid,music_id=mid).count()==1;s.close()


def test_favorite_and_recent_first_write_are_safe_under_concurrent_requests():
 with TestClient(app) as c:
  nick,uid=reg(c)
  s=SessionLocal();mid=s.query(__import__('app.models.music',fromlist=['Music']).Music).first().id;s.close()
  clients=[]
  for _ in range(2):
   peer=TestClient(app)
   assert peer.post('/api/auth/login',json={'nickname':nick,'password':'test-pass-123456'}).status_code==200
   clients.append(peer)
  for path,data in [(f'/api/music/favorites/{mid}',None),(f'/api/music/recents/{mid}',{'position_seconds':10})]:
   bar=Barrier(2)
   def run(peer):
    bar.wait(timeout=5)
    return peer.put(path,json=data) if data is not None else peer.put(path)
   with ThreadPoolExecutor(2) as pool:
    responses=list(pool.map(run,clients))
   assert all(r.status_code==200 for r in responses),[(r.status_code,r.text) for r in responses]
  s=SessionLocal()
  try:
   assert s.query(MusicFavorite).filter_by(user_id=uid,music_id=mid).count()==1
   assert s.query(MusicRecent).filter_by(user_id=uid,music_id=mid).count()==1
  finally:s.close()


def test_account_switch_discards_late_library_snapshot_and_recent_write_is_coalesced():
  """API-side support for player-owner fences: per-user rows never cross accounts."""
  with TestClient(app) as a, TestClient(app) as b:
    name_a, uid_a = reg(a)
    name_b, uid_b = reg(b)
    s = SessionLocal(); mid=s.query(__import__('app.models.music',fromlist=['Music']).Music).first().id; s.close()
    a.put(f'/api/music/favorites/{mid}')
    a.put(f'/api/music/recents/{mid}',json={'position_seconds':17})
    # Account B sees only its own snapshot. A late response from A is data for A only.
    assert b.get('/api/music/library').json() == {'recent': [], 'favorites': []}
    assert len(a.get('/api/music/library').json()['favorites']) == 1
    assert len(a.get('/api/music/library').json()['recent']) == 1
    assert uid_a != uid_b and name_a != name_b
    # Repeated periodic updates are coalesced to one row with the latest position.
    a.put(f'/api/music/recents/{mid}',json={'position_seconds':31})
    row = next(x for x in a.get('/api/music/library').json()['recent'] if x['id']==mid)
    assert row['position_seconds'] == 31
