"""T1: real browser measurements at seven widths; isolated test database."""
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
OUT = ROOT / 'artifacts' / 'ui-upgrade' / 'T1'
OUT.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp(prefix='jingyu-targets-'))
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
base = f'http://127.0.0.1:{port}'
env = os.environ.copy()
env.update(QI_DATABASE_URL=f'sqlite:///{(tmp / "test.db").as_posix()}',
           QI_DATA_DIR=str(tmp / 'data'), QI_LOG_DIR=str(tmp / 'logs'),
           QI_STATIC_DIR=str(ROOT / 'static'), QI_AUDIO_DIR=str(ROOT / 'static/audio'),
           QI_NVIDIA_API_KEY='', QI_SECRET_KEY='isolated-ui-targets-test')
rows = []
with (tmp / 'server.log').open('wb') as log:
    proc = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.main:app',
                             '--host', '127.0.0.1', '--port', str(port)],
                            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(90):
            try:
                if httpx.get(base + '/api/music', timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(.2)
        else:
            raise RuntimeError('test server not ready')
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=os.getenv('PLAYWRIGHT_CHANNEL', 'msedge' if sys.platform == 'win32' else None))
            try:
                for width in (320, 390, 768, 769, 1024, 1280, 1440):
                    page = browser.new_page(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    # v2.8.1 首页已移除“先听一首”快捷动作（首页改为品牌对开页 → 登录/注册 → 岛上指南 → 功能板块），
                    # 因此从琴音详情页点一首曲目来唤起常驻播放器；后续测量项不变。
                    page.goto(base + '/music/gong', wait_until='networkidle')
                    page.locator('.track-item').first.click()
                    bar = page.locator('.global-player')
                    bar.wait_for()
                    data = page.evaluate('''() => {
                      const rect = el => {const r=el.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,bottom:r.bottom}};
                      return {innerWidth,scrollWidth:document.documentElement.scrollWidth,
                        player:rect(document.querySelector('.global-player')),
                        tabbar:rect(document.querySelector('.mobile-tabbar')),
                        controls:[...document.querySelectorAll('.global-player__control')].map(rect)};
                    }''')
                    assert data['scrollWidth'] <= width, data
                    assert all(r['width'] >= 44 and r['height'] >= 44 for r in data['controls']), data
                    assert max(r['y'] for r in data['controls']) - min(r['y'] for r in data['controls']) < 1, data
                    if width <= 768:
                        assert data['player']['bottom'] <= data['tabbar']['y'], data
                    if width in (390, 1440):
                        page.screenshot(path=str(OUT / f'after-{width}.png'))
                        # Reconstruct only the pre-T1 CSS in this isolated page.
                        # This is a comparison fixture, not a historical screenshot.
                        old_style = page.add_style_tag(content='''
                          .global-player__control {min-width:36px!important;min-height:36px!important}
                          @media(max-width:768px){.global-player__control {min-width:40px!important;min-height:40px!important}}
                          .global-player__control--main {min-width:44px!important;min-height:44px!important}
                        ''')
                        page.screenshot(path=str(OUT / f'before-css-fixture-{width}.png'))
                        old_style.evaluate('(el)=>el.remove()')
                    page.get_by_role('button', name='展开播放器控制').click()
                    heights = page.locator('.global-player__row .btn').evaluate_all('(els)=>els.map(e=>e.getBoundingClientRect().height)')
                    assert all(h >= 44 for h in heights), heights
                    assert not errors, errors
                    rows.append(dict(data, panelButtonHeights=heights, pageErrors=errors))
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
shutil.rmtree(tmp, ignore_errors=True)
(OUT / 'measurements.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
print('UI_PLAYER_TARGETS_OK', [(r['innerWidth'], r['scrollWidth']) for r in rows])
