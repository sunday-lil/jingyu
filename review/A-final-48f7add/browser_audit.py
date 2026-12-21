import os, subprocess, sys, tempfile, time, uuid, shutil, socket, json, sqlite3
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
H=Path(__file__).resolve().parent; C=H/'clean'; T=Path(tempfile.mkdtemp(prefix='jy-local-ui-')); s=socket.socket(); s.bind(('127.0.0.1',0)); port=s.getsockname()[1]; s.close(); BASE=f'http://127.0.0.1:{port}'; out={}
env=os.environ.copy(); env.update(QI_DATABASE_URL=f"sqlite:///{(T/'db.sqlite').as_posix()}", QI_DATA_DIR=str(T/'data'), QI_LOG_DIR=str(T/'logs'), QI_STATIC_DIR=str(C/'static'), QI_AUDIO_DIR=str(C/'static/audio'), QI_RUN_DIR=str(T/'run'), QI_SECRET_KEY='browser-audit', QI_ADMIN_PASSWORD='browser-audit-admin', QI_NVIDIA_API_KEY='')
log=(T/'server.log').open('wb'); p=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port)],cwd=C,env=env,stdout=log,stderr=subprocess.STDOUT)
try:
 for _ in range(90):
  try:
   if httpx.get(BASE+'/api/music',timeout=1).status_code==200: break
  except Exception: time.sleep(.15)
 else: raise RuntimeError('server failed')
 with sync_playwright() as w:
  b=w.chromium.launch(channel='msedge',headless=True)
  for width in [390,1440]:
   ctx=b.new_context(viewport={'width':width,'height':844 if width==390 else 900},locale='zh-CN'); pg=ctx.new_page(); L=pg.locator; pg.set_default_timeout(6500); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)[:100])); pw='audit-pass-123456'; n1='Audit'+str(width)+uuid.uuid4().hex[:4]; n2='Other'+str(width)+uuid.uuid4().hex[:4]; n3='Clean'+str(width)+uuid.uuid4().hex[:4]
   for n in (n1,n2,n3): httpx.post(BASE+'/api/auth/register',json={'nickname':n,'password':pw})
   cc=sqlite3.connect(T/'db.sqlite');cc.execute('delete from diaries where is_public=1');cc.commit();cc.close()
   # login source browser by setting localStorage from API login
   r=ctx.request.post(BASE+'/api/auth/login',data={'nickname':n1,'password':pw}); pg.goto(BASE); pg.evaluate('u=>localStorage.setItem("qi_user",JSON.stringify(u))',r.json()); pg.reload(wait_until='networkidle')
   # create own public and other comments -> unread 1 for source
   did=ctx.request.post(BASE+'/api/diary',data={'content':'owned','is_public':True}).json()['id']; o=httpx.Client(base_url=BASE); o.post('/api/auth/login',json={'nickname':n2,'password':pw}); o.post(f'/api/diary/{did}/encourage',json={'content':'hello'}); pg.goto(BASE+'/'); pg.wait_for_timeout(600); before=L('.mobile-topbar__bell-badge, .nav-bell__badge').all_inner_texts(); ctx.clear_cookies(); pg.evaluate('localStorage.clear()'); pg.goto(BASE+'/login'); L('.auth-form input').first.fill(n3); L('.auth-form input').last.fill(pw); L('.auth-submit').click(); L('.module-card').first.wait_for(); pg.wait_for_timeout(400); after=L('.mobile-topbar__bell-badge, .nav-bell__badge').all_inner_texts();
   # create 52 private by source after login source again
   ctx.clear_cookies(); pg.evaluate('localStorage.clear()'); pg.goto(BASE+'/login'); L('.auth-form input').first.fill(n1); L('.auth-form input').last.fill(pw); L('.auth-submit').click(); L('.module-card').first.wait_for();
   for i in range(52): ctx.request.post(BASE+'/api/diary',data={'content':f'item{i}','is_public':False})
   pg.goto(BASE+'/diary'); L('.diary-item').first.wait_for(); pg.route('**/api/diary/mine?page=2&*',lambda r:r.abort(),times=1); L('.timeline__pager button').click(); L('.timeline__error').wait_for(); L('.timeline__pager button').click(); pg.wait_for_timeout(350); second=L('.diary-item').count(); L('.timeline__pager button').click(); pg.wait_for_timeout(350); third=L('.diary-item').count();
   # P02 delayed inspiration, switch bottle; create fresh public by other and delete prior
   o.delete(f'/api/diary/{did}'); o.post('/api/diary',json={'content':'fresh bottle','is_public':True}); pg.goto(BASE+'/diary/pick'); L('.pick-hero__btn').click(); L('.bottle-card').wait_for(); pending=[]; pg.route('**/api/ai/encouragement',lambda r:pending.append(r),times=1); L('.ai-encouragement__btn').click(); pg.wait_for_timeout(200); L('.pick-again button').click(); pg.wait_for_timeout(400); loading=L('.ai-encouragement__loading').count(); disabled=L('.ai-encouragement__btn').is_disabled() if L('.ai-encouragement__btn').count() else None
   if pending: pending[0].fulfill(json={'text':'old ai'})
   pg.wait_for_timeout(350); after_ai=[L('.ai-encouragement__loading').count(), L('.ai-encouragement__btn').is_disabled() if L('.ai-encouragement__btn').count() else None]
   # P05 delete public bottle then send
   pubs=o.get('/api/diary/mine?per_page=100').json()['items']; target=next(x['id'] for x in pubs if x['is_public']); o.delete(f'/api/diary/{target}'); L('.encourage-form__input').fill('text'); L('.encourage-form__btn').click(); pg.wait_for_timeout(500); p05=[L('.bottle-card').count(), L('.toast').all_inner_texts()]
   # M02 rejected play
   pg.goto(BASE+'/music/gong'); L('.track-item').first.wait_for(); pg.evaluate("()=>{HTMLMediaElement.prototype.play=function(){return Promise.reject(new Error('blocked'))}}"); L('.track-item').first.click(); L('.ctrl-btn--play').click(); pg.wait_for_timeout(350); m02=[L('.ctrl-btn--play').inner_text(), L('.toast').all_inner_texts(), L('audio').first.evaluate('a=>a.paused')]
   out[str(width)]={'unread':[before,after],'pagination':[second,third],'p02':[loading,disabled,after_ai],'p05':p05,'m02':m02,'errs':errs}; print(width,out[str(width)],flush=True); ctx.close()
  b.close(); (H/'proof'/'audit_browser.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
finally:
 p.terminate()
 try:p.wait(timeout=5)
 except Exception:p.kill()
 log.close(); shutil.rmtree(T,ignore_errors=True)
