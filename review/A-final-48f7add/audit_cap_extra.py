from __future__ import annotations
import os,sys,tempfile,secrets,datetime as dt,json
from pathlib import Path
from unittest.mock import patch
H=Path(__file__).resolve().parent;D=Path(tempfile.mkdtemp(prefix='jy-capextra-'));C=H/'clean';sys.path.insert(0,str(C));os.chdir(C)
os.environ.update(QI_DATABASE_URL='sqlite:///'+(D/'db.sqlite').as_posix(),QI_DATA_DIR=str(D),QI_LOG_DIR=str(D/'logs'),QI_STATIC_DIR=str(D/'static'),QI_AUDIO_DIR=str(D/'static/audio'),QI_SECRET_KEY='cap',QI_ADMIN_PASSWORD='cap',QI_NVIDIA_API_KEY='')
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models.user import User
from app.models.music import Music
from app.models.energy import EnergyRecord,MusicListenReward
from app.config import settings
from app.utils import timeutil
out={}
with TestClient(app) as c:
 name='capextra_'+secrets.token_hex(3);pw='audit-pass-123456';uid=c.post('/api/auth/register',json={'nickname':name,'password':pw}).json()['id'];s=SessionLocal();m=s.query(Music).first();p=settings.static_dir/m.audio_url.removeprefix('/static/');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'x'*12000);now=dt.datetime(2026,12,20,11,0,0);s.add_all([EnergyRecord(user_id=uid,amount=1,source='listen_music',music_id=900+i,created_at=now) for i in range(20)]);s.commit();mid=m.id;s.close()
 with patch('app.utils.timeutil.now_utc_naive',return_value=now):
  r=c.post('/api/music/listen-complete',json={'music_id':mid,'progress':.9})
 s=SessionLocal();out['cap_same_day']={'body':r.json(),'claims':s.query(MusicListenReward).filter_by(user_id=uid,music_id=mid).count(),'records':s.query(EnergyRecord).filter_by(user_id=uid,music_id=mid,source='listen_music').count()};s.close()
 tomorrow=now+dt.timedelta(days=1)
 with patch('app.utils.timeutil.now_utc_naive',return_value=tomorrow):
  r2=c.post('/api/music/listen-complete',json={'music_id':mid,'progress':.9})
 s=SessionLocal();out['next_day']={'body':r2.json(),'claims':s.query(MusicListenReward).filter_by(user_id=uid,music_id=mid).count(),'records':s.query(EnergyRecord).filter_by(user_id=uid,music_id=mid,source='listen_music').count(),'balance':s.get(User,uid).total_energy};s.close()
# expired existing window path at daily cap
with TestClient(app) as c:
 name='capextra2_'+secrets.token_hex(3);pw='audit-pass-123456';uid=c.post('/api/auth/register',json={'nickname':name,'password':pw}).json()['id'];s=SessionLocal();m=s.query(Music).first();p=settings.static_dir/m.audio_url.removeprefix('/static/');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'x'*12000);now=dt.datetime(2026,12,22,11,0,0);s.add_all([EnergyRecord(user_id=uid,amount=1,source='listen_music',music_id=900+i,created_at=now) for i in range(20)]);s.add(MusicListenReward(user_id=uid,music_id=m.id,last_granted_at=now-dt.timedelta(days=2)));s.commit();mid=m.id;s.close()
 with patch('app.utils.timeutil.now_utc_naive',return_value=now):
  r3=c.post('/api/music/listen-complete',json={'music_id':mid,'progress':.9})
 s=SessionLocal();out['expired_window_at_cap']={'body':r3.json(),'claims':s.query(MusicListenReward).filter_by(user_id=uid,music_id=mid).count(),'records':s.query(EnergyRecord).filter_by(user_id=uid,music_id=mid,source='listen_music').count()};s.close()
print(json.dumps(out,ensure_ascii=False));Path(__file__).resolve().parent.joinpath('proof/cap_extra.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
