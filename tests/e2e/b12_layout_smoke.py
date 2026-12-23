"""B12 Playwright layout simulation: reduced motion and responsive viewport/zoom smoke."""
import os,socket,subprocess,sys,tempfile,time,shutil,uuid
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];TMP=Path(tempfile.mkdtemp(prefix='jingyu-b12-'));s=socket.socket();s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.close();BASE=f'http://127.0.0.1:{port}'
env=os.environ.copy();env.update(QI_DATABASE_URL=f"sqlite:///{(TMP/'db.sqlite').as_posix()}",QI_DATA_DIR=str(TMP/'data'),QI_LOG_DIR=str(TMP/'logs'),QI_STATIC_DIR=str(ROOT/'static'),QI_AUDIO_DIR=str(ROOT/'static/audio'),QI_NVIDIA_API_KEY='',QI_SECRET_KEY='b12')
log=(TMP/'srv.log').open('wb');proc=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
try:
 for _ in range(90):
  try:
   if httpx.get(BASE+'/api/music',timeout=1).status_code==200:break
  except Exception:time.sleep(.2)
 with sync_playwright() as pw:
  b=pw.chromium.launch(channel=os.getenv('PLAYWRIGHT_CHANNEL','msedge' if sys.platform=='win32' else None),headless=True)
  for width,height in [(320,640),(390,844),(768,1024),(1440,900)]:
   c=b.new_context(viewport={'width':width,'height':height},locale='zh-CN',reduced_motion='reduce');p=c.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)));nick='b12_'+uuid.uuid4().hex[:7];r=c.request.post(BASE+'/api/auth/register',data={'nickname':nick,'password':'test-pass-123456'});p.goto(BASE);p.evaluate('u=>localStorage.setItem("qi_user",JSON.stringify(u))',r.json());p.reload(wait_until='networkidle');p.goto(BASE+'/diary/write',wait_until='networkidle');p.locator('textarea.content-area').wait_for();p.set_viewport_size({'width':height,'height':width});p.evaluate("document.documentElement.style.zoom='2'");p.locator('textarea.content-area').fill('B12 long line '+('长中文内容，' * 80));p.keyboard.press('End');assert p.locator('textarea.content-area').input_value().endswith('，');assert not errors,errors;c.close()
  b.close()
 print('B12_LAYOUT_SMOKE_OK (simulated viewport + CSS zoom; not physical keyboard/soft-keyboard validation)')
finally:
 proc.terminate()
 try:proc.wait(timeout=5)
 except Exception:proc.kill()
 log.close();shutil.rmtree(TMP,ignore_errors=True)
