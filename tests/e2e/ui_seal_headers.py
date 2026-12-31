"""T2 seal headers: isolated server, seven viewport widths, screenshot evidence."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BEFORE = '--before' in sys.argv
OUT = ROOT / 'artifacts/ui-upgrade/T2' / ('before-72e0d77' if BEFORE else 'after')
OUT.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp(prefix='jingyu-seals-'))
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
base = f'http://127.0.0.1:{port}'
env = os.environ.copy()
env.update(QI_DATABASE_URL=f'sqlite:///{(tmp / "ui.db").as_posix()}', QI_DATA_DIR=str(tmp / 'data'),
           QI_LOG_DIR=str(tmp / 'logs'), QI_STATIC_DIR=str(ROOT / 'static'),
           QI_NVIDIA_API_KEY='', QI_SECRET_KEY='seal-header-isolated-test')
rows = []
try:
    with (tmp / 'server.log').open('wb') as log:
        proc = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', str(port)], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(90):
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
                    for width in (320, 390, 768, 769, 1024, 1280, 1440):
                        for route in ('/login', '/register', '/forgot-password', '/missing-t2', '/music/therapy'):
                            page = browser.new_page(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
                            errors = []
                            page.on('pageerror', lambda e: errors.append(str(e)))
                            page.goto(base + route, wait_until='networkidle')
                            if not BEFORE and route == '/login' and width in (390, 1440):
                                for phase in ('dawn', 'day', 'dusk', 'night'):
                                    page.goto(base + route + '?phase=' + phase, wait_until='networkidle')
                                    assert page.locator('.app-shell').get_attribute('data-phase') == phase
                                    assert page.locator('.app-shell').evaluate('(el)=>getComputedStyle(el).getPropertyValue("--phase-wash").trim()')
                                    assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
                                page.goto(base + route, wait_until='networkidle')
                            measured = page.evaluate('({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
                            assert measured['width'] == measured['scrollWidth'], (route, measured)
                            assert page.locator('h1').count() == 1
                            if route == '/music/therapy':
                                assert page.locator('h1').inner_text() == ('🌿 身心调理' if BEFORE else '身心调理')
                            else:
                                icon = page.locator('.not-found__icon' if route == '/missing-t2' else '.auth-card__icon')
                                size = 48 if route == '/missing-t2' else 36
                                if BEFORE:
                                    assert icon.inner_text() == {'/login':'🌿','/register':'🌊','/forgot-password':'🔑','/missing-t2':'🌊'}[route]
                                else:
                                    assert icon.inner_text() == ('屿' if size == 48 else '静')
                                    assert icon.get_attribute('aria-hidden') == 'true'
                                    box = icon.bounding_box()
                                    assert box['width'] == size and box['height'] == size, box
                            if width in (390, 1440):
                                page.screenshot(path=str(OUT / f'{route.strip("/").replace("/", "-")}-{width}.png'), full_page=True)
                            assert not errors, errors
                            rows.append(dict(route=route, **measured, pageErrors=errors))
                            page.close()
                finally:
                    browser.close()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
(OUT / 'measurements.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
print('UI_SEAL_HEADERS_OK', len(rows), 'page/viewport checks')
