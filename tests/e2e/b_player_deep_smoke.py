"""B02 regression: a guest-started player stays active through login."""
import os, socket, subprocess, sys, tempfile, time, shutil, uuid
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]; TMP=Path(tempfile.mkdtemp(prefix='jingyu-b-player-deep-'))
s=socket.socket();s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.close();BASE=f'http://127.0.0.1:{port}'
env=os.environ.copy();env.update(QI_DATABASE_URL=f"sqlite:///{(TMP/'ui.db').as_posix()}",QI_DATA_DIR=str(TMP/'data'),QI_LOG_DIR=str(TMP/'logs'),QI_STATIC_DIR=str(ROOT/'static'),QI_AUDIO_DIR=str(ROOT/'static/audio'),QI_NVIDIA_API_KEY='',QI_SECRET_KEY='b-player-deep-test')
log=(TMP/'srv.log').open('wb');proc=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
try:
 for _ in range(90):
  try:
   if httpx.get(BASE+'/api/music',timeout=1).status_code==200:break
  except Exception:time.sleep(.2)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(channel=os.getenv('PLAYWRIGHT_CHANNEL','msedge' if sys.platform=='win32' else None),headless=True,args=['--autoplay-policy=no-user-gesture-required']);ctx=browser.new_context(viewport={'width':390,'height':844});page=ctx.new_page();nick='guestplayer_'+uuid.uuid4().hex[:7];pwrd='test-pass-123456';ctx.request.post(BASE+'/api/auth/register',data={'nickname':nick,'password':pwrd});page.goto(BASE+'/music/gong',wait_until='networkidle');page.locator('.track-item').first.wait_for();page.locator('.track-item').first.click();page.locator('.global-player').wait_for();page.wait_for_timeout(450);title=page.locator('.global-player__title').inner_text();before=page.locator('audio').evaluate('a=>({src:a.currentSrc,paused:a.paused})')
  page.locator('.mobile-topbar__login').click();page.wait_for_url('**/login');page.get_by_placeholder('你的昵称').fill(nick);page.get_by_placeholder('至少 6 位').fill(pwrd);page.get_by_role('button',name='回到岛上').click();page.wait_for_timeout(900)
  after=page.locator('audio').evaluate('a=>({src:a.currentSrc,paused:a.paused})');assert page.locator('.global-player__title').inner_text()==title;assert before['src']==after['src'] and after['paused'] is False
  # A login-driven owner change must not clear the guest's already-started track.
  assert page.locator('audio').count()==1
  browser.close()
 print('B_PLAYER_DEEP_SMOKE_OK')
finally:
 proc.terminate()
 try:proc.wait(timeout=5)
 except Exception:proc.kill()
 log.close();shutil.rmtree(TMP,ignore_errors=True)
