from __future__ import annotations
import os, sys, tempfile, secrets, datetime as dt, threading, json
from pathlib import Path
from unittest.mock import patch
H=Path(__file__).resolve().parent; D=Path(tempfile.mkdtemp(prefix='jy-local-audit-')); CLEAN=H/'clean'; sys.path.insert(0,str(CLEAN)); os.chdir(CLEAN)
# isolate every mutable path from the local repository and snapshot
os.environ.update(QI_DATABASE_URL='sqlite:///'+(D/'audit.db').as_posix(), QI_DATA_DIR=str(D), QI_LOG_DIR=str(D/'logs'), QI_STATIC_DIR=str(D/'static'), QI_AUDIO_DIR=str(D/'static/audio'), QI_RUN_DIR=str(D/'run'), QI_SECRET_KEY='local-audit', QI_ADMIN_PASSWORD='local-audit-admin', QI_NVIDIA_API_KEY='')
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal, engine
from app.models.user import User
from app.models.energy import EnergyRecord, MusicListenReward
from app.models.diary import Diary, DiaryPick
from app.models.garden import UserFlower
from app.models.music import Music
from app.config import settings
from app.utils import timeutil
from app.services import diary_service
assert Path(str(engine.url.database)).resolve()==(D/'audit.db').resolve()
out={}
def rec(k,v):
 out[k]=v; print(k,v,flush=True); (H/'proof'/'audit_api.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
def reg(c,name):
 r=c.post('/api/auth/register',json={'nickname':name,'password':secrets.token_hex(10)});assert r.status_code==201,r.text;return r.json()['id']
with TestClient(app) as c0:
 s=SessionLocal(); tracks=s.query(Music).filter(Music.category=='classic').limit(2).all(); ids=[m.id for m in tracks]
 for m in tracks:
  p=settings.static_dir/m.audio_url.removeprefix('/static/');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'x'*12000)
 s.close()
 # J05
 c=TestClient(app);name='audit_j_'+secrets.token_hex(3);uid=reg(c,name);op='op-'+secrets.token_hex(3);body={'content':'snapshot','is_public':False,'operation_id':op}
 r1=c.post('/api/diary',json=body);r2=c.post('/api/diary',json=body);r3=c.post('/api/diary',json={'content':'changed','is_public':False,'operation_id':op});r4=c.post('/api/diary',json={'content':'snapshot','is_public':True,'operation_id':op})
 s=SessionLocal();n=s.query(Diary).filter_by(user_id=uid,operation_id=op).count();a=s.query(EnergyRecord).filter_by(user_id=uid,source='write_diary').count();s.close();rec('J05',[r1.status_code,r2.status_code,r2.json().get('idempotent_replay'),r3.status_code,r4.status_code,n,a])
 # R04 exact boundaries
 c=TestClient(app);uid=reg(c,'audit_r04_'+secrets.token_hex(3));mid=ids[0];base=dt.datetime(2026,12,20,10,0,0);res=[]
 for sec in [0,86399,86400,86401]:
  with patch('app.utils.timeutil.now_utc_naive',return_value=base+dt.timedelta(seconds=sec)):
   r=c.post('/api/music/listen-complete',json={'music_id':mid,'progress':0.9});res.append([sec,r.status_code,r.json().get('granted'),r.json().get('resource_version')])
 rec('R04',res)
 # R08 two independent sessions, barrier exactly at atomic claim entry
 c1=TestClient(app);c2=TestClient(app);name='audit_r08_'+secrets.token_hex(3);uid=reg(c1,name);c2.post('/api/auth/login',json={'nickname':name,'password':'wrong'})
 # create with known password so both clients can login
 import httpx
 pw='audit-password-123';rr=httpx.Client(base_url='http://testserver') if False else None
 c1=TestClient(app);c2=TestClient(app);name='audit_race_'+secrets.token_hex(3);reg(c1,name);pw='audit-pass-123456'; # use registration password by register directly
 # reset registration call with explicit password
 c1=TestClient(app);c2=TestClient(app);name='audit_race_'+secrets.token_hex(3);r=c1.post('/api/auth/register',json={'nickname':name,'password':pw});assert r.status_code==201;u=r.json()['id'];assert c2.post('/api/auth/login',json={'nickname':name,'password':pw}).status_code==200
 mid=ids[1];bar=threading.Barrier(2);orig=__import__('app.routers.music',fromlist=['claim_music_window']).claim_music_window
 def sync(*args,**kwargs):bar.wait(timeout=8);return orig(*args,**kwargs)
 import app.routers.music as mr
 with patch.object(mr,'claim_music_window',side_effect=sync):
  vals={}
  def work(tag,client):
   r=client.post('/api/music/listen-complete',json={'music_id':mid,'progress':0.9});vals[tag]=(r.status_code,r.json().get('granted'))
  ts=[threading.Thread(target=work,args=(i,c)) for i,c in enumerate((c1,c2))]
  [t.start() for t in ts];[t.join(timeout=15) for t in ts]
 s=SessionLocal();rec('R08',[vals,s.query(MusicListenReward).filter_by(user_id=u,music_id=mid).count(),s.query(EnergyRecord).filter_by(user_id=u,music_id=mid,source='listen_music').count(),s.get(User,u).total_energy]);s.close()
 # R03 therapy across Shanghai midnight
 c=TestClient(app);uid=reg(c,'audit_r03_'+secrets.token_hex(3));today=timeutil.today_local();end=timeutil.day_bounds_utc_naive(today)[1]
 with patch('app.utils.timeutil.now_utc_naive',return_value=end-dt.timedelta(seconds=1)) as now:
  a=c.post('/api/therapy/baduanjin/checkin',json={'move_key':'general'});now.return_value=end;b=c.post('/api/therapy/baduanjin/checkin',json={'move_key':'general'})
 rec('R03-therapy',[a.status_code,b.status_code])
 # G01 water ledger
 c=TestClient(app);name='audit_g01_'+secrets.token_hex(3);uid=reg(c,name);s=SessionLocal();u=s.get(User,uid);u.total_energy=2;f=UserFlower(user_id=uid,flower_type='audit',stage='seed',watered_count=0);s.add(f);s.commit();fid=f.id;s.close();w=[c.post(f'/api/garden/flowers/{fid}/water').status_code for _ in range(2)];s=SessionLocal();rec('G01',[w,s.query(EnergyRecord).filter_by(user_id=uid,source='water').count(),s.get(User,uid).total_energy]);s.close()
 # R07 GET read-only then explicit picked
 author=TestClient(app);picker=TestClient(app);an='audit_a_'+secrets.token_hex(3);pn='audit_p_'+secrets.token_hex(3);aid=reg(author,an);pid=reg(picker,pn);did=author.post('/api/diary',json={'content':'public-audit','is_public':True}).json()['id'];s=SessionLocal();diary=s.get(Diary,did);s.close()
 with patch.object(diary_service.random,'choice',side_effect=lambda rows:next(d for d in rows if d.id==did)):
  g=picker.get('/api/diary/pick/random');
 s=SessionLocal();a=s.query(DiaryPick).filter_by(user_id=pid).count();s.close();p1=picker.post(f'/api/diary/{did}/picked');p2=picker.post(f'/api/diary/{did}/picked');s=SessionLocal();b=s.query(DiaryPick).filter_by(user_id=pid,diary_id=did).count();s.close();rec('R07',[g.status_code,a,p1.status_code,p2.status_code,b])
