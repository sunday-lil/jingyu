"""U15 page sweep: upgraded pages, both 390 and 1440, isolated DB, overflow/h1/errors and screenshots."""
import json, os, shutil, socket, subprocess, sys, tempfile, time, uuid
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'artifacts/ui-upgrade/U15'
OUT.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp(prefix='jingyu-pages-'))
with socket.socket() as s:
    s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
base = f'http://127.0.0.1:{port}'
env = os.environ.copy()
env.update(QI_DATABASE_URL=f'sqlite:///{(tmp / "ui.db").as_posix()}', QI_DATA_DIR=str(tmp / 'data'),
           QI_LOG_DIR=str(tmp / 'logs'), QI_STATIC_DIR=str(ROOT / 'static'),
           QI_AUDIO_DIR=str(ROOT / 'static/audio'), QI_NVIDIA_API_KEY='', QI_SECRET_KEY='pages-isolated-test')
rows = []
with (tmp / 'server.log').open('wb') as log:
    proc = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', str(port)],
                            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(100):
            try:
                if httpx.get(base + '/api/music', timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(.2)
        else:
            raise RuntimeError('server not ready')
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=os.getenv('PLAYWRIGHT_CHANNEL', 'msedge' if sys.platform == 'win32' else None))
            try:
                for width in (390, 1440):
                    ctx = browser.new_context(viewport={'width': width, 'height': 900}, locale='zh-CN')
                    page = ctx.new_page()
                    errors = []
                    page.on('pageerror', lambda e: errors.append(str(e)))
                    nick = 'pages_' + uuid.uuid4().hex[:8]
                    # 通过浏览器上下文的 request 注册，让 session cookie 与 localStorage 同时落到该上下文，
                    # 否则 userStore 校验会话时会把游客态重定向到 /login（旧写法用 httpx 单独注册，cookie 不在浏览器里）。
                    reg = ctx.request.post(base + '/api/auth/register', data={'nickname': nick, 'password': 'test-pass-123456'})
                    assert reg.status in (200, 201), reg.text()
                    page.goto(base, wait_until='networkidle')
                    page.evaluate("u => localStorage.setItem('qi_user', JSON.stringify(u))", reg.json())
                    page.reload(wait_until='networkidle')
                    for route in ('/', '/music', '/music/gong', '/music/therapy', '/diary', '/diary/write',
                                  '/calendar', '/garden', '/shop', '/profile', '/notifications',
                                  '/diary/capsule', '/diary/trash', '/diary/pick', '/login', '/register',
                                  '/forgot-password', '/missing-u15'):
                        page.goto(base + route, wait_until='networkidle')
                        page.wait_for_selector('h1', timeout=8000)
                        page.wait_for_timeout(150)
                        data = page.evaluate('({w:innerWidth,sw:document.documentElement.scrollWidth,h1:document.querySelectorAll("h1").length})')
                        assert data['sw'] <= data['w'], (width, route, data)
                        assert data['h1'] == 1, (width, route, data)
                        assert not errors, (route, errors)
                        slug = route.strip('/').replace('/', '-') or 'home'
                        if route in ('/', '/music/gong', '/diary', '/calendar', '/garden', '/shop', '/profile', '/login', '/missing-u15'):
                            page.screenshot(path=str(OUT / f'{slug}-{width}.png'), full_page=True)
                        rows.append({'width': width, 'route': route, **data, 'pageErrors': errors})
                    ctx.close()
            finally:
                browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill(); proc.wait(timeout=5)
shutil.rmtree(tmp, ignore_errors=True)
(OUT / 'measurements.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
print('UI_UPGRADE_PAGES_OK', len(rows), 'page/viewport checks')
