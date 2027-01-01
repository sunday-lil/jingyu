import os, subprocess, sys, tempfile, time, uuid, shutil
from datetime import datetime, timedelta
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[2]
TMP=Path(tempfile.mkdtemp(prefix='jingyu-ui-')); port=5058; BASE=f'http://127.0.0.1:{port}'
env=os.environ.copy(); env.update({
 'QI_DATABASE_URL': f"sqlite:///{(TMP/'ui.db').as_posix()}", 'QI_DATA_DIR': str(TMP/'data'),
 'QI_LOG_DIR': str(TMP/'logs'), 'QI_NVIDIA_API_KEY':'', 'QI_SECRET_KEY':'ui-test-secret'
})
log=(TMP/'server.log').open('wb')
proc=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
try:
    for _ in range(60):
        try:
            if httpx.get(BASE+'/api/music',timeout=1).status_code==200: break
        except Exception: time.sleep(.3)
    else: raise RuntimeError('server not ready')
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel=os.getenv('PLAYWRIGHT_CHANNEL', 'msedge' if sys.platform=='win32' else None),headless=True)
        c=b.new_context(viewport={'width':1440,'height':1000},locale='zh-CN'); pg=c.new_page(); errs=[]
        pg.on('pageerror',lambda e: errs.append(str(e)))
        nick='ui_'+uuid.uuid4().hex[:8]
        r=c.request.post(BASE+'/api/auth/register',data={'nickname':nick,'password':'test-pass-123456'})
        assert r.status==201, r.text()
        reg=r.json(); pg.goto(BASE); pg.evaluate("u=>localStorage.setItem('qi_user',JSON.stringify(u))", reg); pg.reload(wait_until='networkidle')
        # J01 default private
        pg.goto(BASE+'/diary/write',wait_until='networkidle')
        assert pg.locator('input[type=radio][value=private]').is_checked()
        pg.locator('textarea.content-area').fill('UI 默认私密测试')
        pg.get_by_role('button',name='🔒 保存到日记本').click()
        pg.wait_for_url('**/diary',timeout=5000)
        pg.get_by_text('UI 默认私密测试').first.wait_for(timeout=5000)
        # J02 public cancel then private save
        pg.goto(BASE+'/diary/write',wait_until='networkidle')
        pg.locator('textarea.content-area').fill('UI 取消公开测试')
        pg.locator('label.publish-option').filter(has_text='公开可见').click()
        pg.once('dialog',lambda d:d.dismiss())
        pg.get_by_role('button',name='🌊 放入海中').click(); pg.wait_for_timeout(500)
        assert '/diary/write' in pg.url
        pg.locator('label.publish-option').filter(has_text='保存到日记本').click()
        pg.get_by_role('button',name='🔒 保存到日记本').click(); pg.wait_for_url('**/diary'); pg.wait_for_timeout(400)
        r=c.request.get(BASE+'/api/diary/mine?per_page=100'); items=r.json()['items']
        ours=[x for x in items if x['content'] in ('UI 默认私密测试','UI 取消公开测试')]
        assert len(ours)==2 and all(not x['is_public'] for x in ours), ours
        # J03 capsule page has explicit permanent delete, cancel leaves record
        cap=c.request.post(BASE+'/api/diary',data={'content':'旧胶囊只读测试','kind':'capsule','unlock_at':(datetime.now()+timedelta(days=3)).isoformat()}).json()
        pg.goto(BASE+'/diary/capsule',wait_until='networkidle'); pg.wait_for_timeout(400)
        assert pg.get_by_text('取出',exact=True).count()==0
        pg.once('dialog',lambda d:d.dismiss()); pg.get_by_text('移入回收站',exact=True).first.click(); pg.wait_for_timeout(300)
        assert c.request.get(BASE+f"/api/diary/{cap['id']}").status==200
        # M01 western placeholders disabled
        pg.goto(BASE+'/music/western',wait_until='networkidle'); pg.wait_for_timeout(500)
        assert pg.get_by_text('音频准备中').count() >= 6
        first_track = pg.locator('.track-item').first
        assert first_track.get_attribute('aria-disabled') == 'true'
        assert first_track.get_attribute('role') == 'button' and first_track.get_attribute('tabindex') == '0'
        before=pg.locator('.track-item.is-active').count()
        # 占位曲目标了 aria-disabled，Playwright 的常规 click 会拒绝命中；用 force 绕过可操作性检查，只验证业务上不会激活。
        first_track.click(force=True); pg.wait_for_timeout(300)
        assert pg.locator('.track-item.is-active').count()==before==0
        # J06 401 draft restore same account: input capsule then emit expired by clearing cookie and submit
        pg.goto(BASE+'/diary/write?mode=capsule',wait_until='networkidle')
        pg.locator('textarea.content-area').fill('登录过期也不能丢的私密稿')
        assert pg.locator('input[type=radio][value=future]').is_checked()
        c.clear_cookies()
        pg.get_by_role('button',name='🕰 埋进时光胶囊').click()
        pg.wait_for_url('**/login**',timeout=5000); pg.wait_for_timeout(300)
        assert 'mode=capsule' in pg.url and 'next=' in pg.url, pg.url
        pg.get_by_placeholder('你的昵称').fill(nick)
        pg.get_by_placeholder('至少 6 位').fill('test-pass-123456')
        pg.get_by_role('button',name='回到岛上').click(); pg.wait_for_timeout(800)
        # recovery code modal may appear for old? newly registered has code; login returns no code.
        assert '/diary/write' in pg.url and 'mode=capsule' in pg.url, pg.url
        assert pg.locator('textarea.content-area').input_value()=='登录过期也不能丢的私密稿'
        assert pg.locator('input[type=radio][value=future]').is_checked()
        r=c.request.get(BASE+'/api/diary/mine?per_page=100'); assert not any(x.get('content')=='登录过期也不能丢的私密稿' for x in r.json()['items'])
        # P01 no auto AI call
        author='author_'+uuid.uuid4().hex[:8]; ac=b.new_context(); ar=ac.request.post(BASE+'/api/auth/register',data={'nickname':author,'password':'test-pass-123456'}); assert ar.status==201
        ac.request.post(BASE+'/api/diary',data={'content':'公开的温柔一句话','is_public':True})
        ai_calls=[]; pg.on('request',lambda req: ai_calls.append(req.url) if '/api/ai/encouragement' in req.url else None)
        pg.goto(BASE+'/diary/pick',wait_until='networkidle'); pg.get_by_role('button',name='🌊 拾一个').click(); pg.wait_for_timeout(800)
        assert '/api/ai/encouragement' not in ''.join(ai_calls)
        # P02/P03 UI send while picking not possible then send once
        if pg.locator('input.encourage-form__input').count():
            pg.locator('input.encourage-form__input').fill('愿你的今天轻一点')
            pg.get_by_role('button',name='送出').click(); pg.wait_for_timeout(600)
            assert pg.locator('.toast').inner_text()
        print('UI_SMOKE_OK errs=',errs[:5]); assert not errs
        b.close()
finally:
    proc.terminate()
    try: proc.wait(timeout=5)
    except Exception: proc.kill()
    log.close(); shutil.rmtree(TMP,ignore_errors=True)
