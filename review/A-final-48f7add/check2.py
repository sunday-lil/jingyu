from pathlib import Path
import os,sys,sqlite3,json,subprocess as sp,tempfile,logging,secrets,threading,datetime as dt,shutil
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
H=Path(__file__).resolve().parent; D=Path(tempfile.mkdtemp(prefix='jy-review-')); P=H/'proof'; os.chdir(H/'clean');sys.path.insert(0,os.getcwd()); assert not Path('.env').exists()
os.environ.update(QI_DATABASE_URL='sqlite:///'+(D/'audit.db').as_posix(),QI_ADMIN_PASSWORD=secrets.token_hex(10),QI_SECRET_KEY=secrets.token_hex(24),QI_NVIDIA_API_KEY='',QI_LOG_DIR=str(D/'logs'),QI_DATA_DIR=str(D),QI_RUN_DIR=str(D/'run'),QI_STATIC_DIR=str(Path('static').resolve()),QI_AUDIO_DIR=str(Path('static/audio').resolve()),QI_HOST='127.0.0.1')
logging.disable(logging.CRITICAL)
if __name__=='__main__':
 sp.run([sys.executable,'-c',"from app.database import init_db;init_db()"],cwd=H/'prior',check=True)
 db=sqlite3.connect(D/'audit.db'); db.execute("insert into users(id,nickname,password_hash,encryption_salt,total_energy,leaves,is_admin,avatar) values(20,'T4','test','test',30,7,0,'x')");db.executemany('insert into diaries(user_id,content,is_public,send_to_ai_hole) values(20,?,?,0)',[(str(i),i==51) for i in range(52)]);db.commit()
 def counts(c):return [c.execute(sql).fetchall() for sql in ['select count(*),sum(is_public),sum(cast(content as integer)) from diaries where user_id=20','select total_energy,leaves from users where id=20','pragma integrity_check','pragma foreign_key_check','select count(*) from musics','select count(*) from shop_items']]
 bak=sqlite3.connect(D/'backup.db');db.backup(bak);old=counts(db);bak.close();db.close()
 from app.main import app
 from app.database import engine,SessionLocal
 from app.models import *
 from app.routers import music
 from app.services import flower_service as fs
 from app.utils import timeutil as clock
 from fastapi.testclient import TestClient
 from sqlalchemy import event
 assert Path(engine.url.database).resolve()==D/'audit.db'
 db=sqlite3.connect(D/'audit.db');q=lambda sql,*args:db.execute(sql,args).fetchall();out={}
 def log(k,v):out[k]=v;print(k,v,flush=True);(P/'checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
 with TestClient(app):a=counts(db)
 with TestClient(app) as c:
  bak=sqlite3.connect(D/'backup.db');copy=sqlite3.connect(D/'restore.db');bak.backup(copy);log('Q01',[old,a,counts(db),counts(copy)==old,q("select count(*) from sqlite_master where type='table'")]);copy.close();bak.close()
  def user(name):
   x=TestClient(app);r=x.post('/api/auth/register',json={'nickname':name,'password':secrets.token_hex(10)});assert r.status_code==201;return x,r.json()['id']
  def post(x,path,**d):return x.post('/api/'+path,json=d)
  def balance(uid):return q('select total_energy,leaves from users where id=?',uid)[0]
  def pair(fn):
   b=threading.Barrier(2)
   def w(_):b.wait();return fn()
   with ThreadPoolExecutor(2) as pool:return list(pool.map(w,range(2)))
  x,u=user('journal');save=lambda text:post(x,'diary',operation_id='same',content=text);r=save('alpha');log('J05',[r.json()['id'],save('alpha').json()['id'],save('beta').status_code,balance(u),q('select content from diaries where user_id=?',u)])
  x,u=user('seven');today=clock.today_local();db.execute('update users set total_energy=30 where id=?',(u,));db.executemany("insert into mood_checkins(user_id,check_date,mood_emoji) values(?,?,'calm')",[(u,(today-dt.timedelta(days=i)).isoformat()) for i in range(1,7)]);db.commit()
  check=lambda:post(x,'mood/checkin',mood_emoji='happy');r=check().json();batch=post(x,'mood/checkin/batch',mood_emojis=['happy','calm','sad']).json();check();log('R01',[balance(u),q('select source,count(*),sum(amount) from energy_records where user_id=? group by source',u),q('select count(*) from garden_items where user_id=?',u),q('select count(*) from mood_checkins where user_id=? and check_date=?',u,today.isoformat())]);log('R09',[list(r),list(batch)])
  for i, in q('select id from mood_checkins where user_id=? and check_date=?',u,today.isoformat()):assert x.delete(f'/api/mood/checkin/{i}').status_code==200
  with patch.object(clock,'now_utc_naive',return_value=dt.datetime.combine(today,dt.time(10))) as now:
   grants=[]
   for i in [0,*range(1,8),*range(9,16)]:
    now.return_value=dt.datetime.combine(today+dt.timedelta(days=i),dt.time(10));grants.append(check().json()['granted_energy'])
   log('R02',[grants,balance(u),q("select count(*) from energy_records where user_id=? and source='streak_7'",u)])
  x,u=user('midnight');start,end=clock.day_bounds_utc_naive(today);db.executemany("insert into energy_records(user_id,amount,source,created_at) values(?,1,'checkin',?)",[(u,(end-dt.timedelta(seconds=1)).isoformat(' '))]*5);db.commit()
  with patch.object(clock,'now_utc_naive',return_value=end-dt.timedelta(seconds=1)) as now:
   first=check().json();now.return_value=end;second=check().json();log('R03',[first['check_date'],first['granted_energy'],second['check_date'],second['granted_energy'],q('select created_at from energy_records where user_id=? order by id desc limit 1',u),end.isoformat()])
  tracks=c.get('/api/music').json();ready=[t['id'] for t in tracks if t['playable']];pending=[t['id'] for t in tracks if not t['playable']];listen=lambda m,p=1:post(x,'music/listen-complete',music_id=m,progress=p)
  log('M01',[len(ready),len(pending),[listen(i).status_code for i in pending]])
  x,u=user('cutoff');mid=ready[0];a=[listen(mid,p).json()['granted'] for p in [.899,.90]];t=dt.datetime.fromisoformat(q('select created_at from energy_records where user_id=?',u)[0][0]);
  for sec in [86399,86400,86401]:
   with patch('app.utils.timeutil.now_utc_naive',return_value=t+dt.timedelta(seconds=sec)):a.append(listen(mid).json()['granted'])
  log('R04',a)
  x,u=user('raceMusic');bar=threading.Barrier(2);original=music.claim_music_window
  def sync(*args,**kwargs):bar.wait(timeout=5);return original(*args,**kwargs)
  with patch.object(music,'claim_music_window',sync):log('R08',[pair(lambda:listen(mid).json()['granted']),balance(u),q('select count(*) from energy_records where user_id=?',u)])
  x,u=user('listener');
  for i in range(10):
   db.execute("update energy_records set created_at=datetime('now','-2 days') where user_id=?",(u,));db.execute('delete from music_listen_rewards where user_id=?',(u,));db.commit();assert listen(mid).json()['granted']
  before=balance(u)
  for m in ready[1:10]:assert listen(m).json()['granted']
  log('R06',[before,balance(u),q('select count(*) from garden_items where user_id=?',u)])
  x,u=user('author');ids=[post(x,'diary',content=str(i),is_public=True).json()['id'] for i in range(10)];author=x;aid=u;x,u=user('reader');
  with patch('app.services.diary_service.random.choice',side_effect=lambda rows:next(d for d in rows if d.id==target)):
   for target in [ids[0]]+ids:assert x.get('/api/diary/pick/random').status_code==200
  log('R07',[q('select count(*) from diary_picks where user_id=?',u),balance(u),post(x,f'diary/{target}/picked').status_code]);
  rewards=[post(x,f'diary/{target}/encourage',content='test').json()['granted_energy'] for _ in range(11)];log('P04',[rewards,q('select count(*) from notifications where user_id=?',aid),balance(u)])
  for _ in range(6):check()
  for _ in range(6):post(x,'diary',content='test')
  with patch.object(music,'is_playable_music',return_value=True):
   for m in [t['id'] for t in tracks][:21]:listen(m)
  statuses=[post(x,'therapy/baduanjin/checkin',move_key='general').status_code for _ in range(2)];log('R05',[q('select source,sum(amount) from energy_records where user_id=? group by source',u),statuses])
  def flower(dew,stage='seed'):
   db.execute('update users set total_energy=? where id=?',(dew,u));i=db.execute("insert into user_flowers(user_id,flower_type,stage,watered_count,version) values(?,'sample',?,0,0)",(u,stage)).lastrowid;db.commit();return f'garden/flowers/{i}'
  x,u=user('gardener');g=[]
  for n in (1,2):
   path=flower(n);g.append([pair(lambda:post(x,path+'/water').status_code),balance(u),c if False else x.get('/api/'+path).json()['stage']])
  log('G01',[g,q('select source,amount from energy_records where user_id=?',u)])
  path=flower(8);t=clock.now_utc_naive().replace(microsecond=0)
  with patch('app.utils.timeutil.now_utc_naive',return_value=t) as now:
   stages=[post(x,path+'/water').json()['stage'] for _ in range(8)]
   for sec in [604800,604801]:
    now.return_value=t+dt.timedelta(seconds=sec);stages.append([x.get('/api/'+path).json()['stage'],x.get('/api/garden/flowers').json()['items'][0]['stage'] if False else next(row['stage'] for row in x.get('/api/garden/flowers').json()['items'] if row['id']==int(path.split('/')[-1]))])
   log('G02',[stages,balance(u)]);collect=pair(lambda:post(x,path+'/collect').status_code)
  path=flower(1)
  def fault(conn,cursor,sql,*args):
   if sql.startswith('UPDATE users SET total_energy'):raise RuntimeError('synthetic rollback')
  event.listen(engine,'after_cursor_execute',fault)
  try:post(x,path+'/water')
  except RuntimeError:pass
  finally:event.remove(engine,'after_cursor_execute',fault)
  log('G03',[collect,balance(u),x.get('/api/'+path).json()['watered_count']]);shop=x.get('/api/garden/shop').json();res=[]
  for kind in ['costume','flower']:
   item=next(it for it in shop if it['item_type']==kind and it['cost']>0);cost=item['cost'];db.execute('update users set total_energy=?,leaves=? where id=?',(cost,cost,u));db.commit();buy=lambda:post(x,'energy/exchange',item_id=item['id']).status_code;res.append([kind,cost,pair(buy),balance(u),buy()])
  log('G04',[res,q('select source,amount from energy_records where user_id=?',u)])
 db.close();engine.dispose()
