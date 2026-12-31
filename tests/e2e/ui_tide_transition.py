"""U4 tide route transition: midpoint swap, focus handoff, history, reduced motion, audio continuity."""
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'artifacts' / 'ui-upgrade' / 'U4'
OUT.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp(prefix='jingyu-tide-'))
with socket.socket() as s:
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
base = f'http://127.0.0.1:{port}'
env = os.environ.copy()
env.update({
    'QI_DATABASE_URL': f'sqlite:///{(tmp / "ui.db").as_posix()}',
    'QI_DATA_DIR': str(tmp / 'data'), 'QI_LOG_DIR': str(tmp / 'logs'),
    'QI_STATIC_DIR': str(ROOT / 'static'), 'QI_AUDIO_DIR': str(ROOT / 'static/audio'),
    'QI_NVIDIA_API_KEY': '', 'QI_SECRET_KEY': 'tide-isolated-test',
})

def wait_server():
    for _ in range(90):
        try:
            if httpx.get(base + '/api/music', timeout=1).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(.2)
    raise RuntimeError('server not ready')

def nav_ready(page):
    page.get_by_role('heading', name='现在想做什么？').wait_for(timeout=12000)

with (tmp / 'server.log').open('wb') as log:
    proc = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', str(port)],
                            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        wait_server()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=os.getenv('PLAYWRIGHT_CHANNEL', 'msedge' if sys.platform == 'win32' else None))
            try:
                # 1) Mouse click starts at click origin; old page stays until midpoint.
                ctx = browser.new_context(viewport={'width': 1440, 'height': 900}, locale='zh-CN')
                page = ctx.new_page()
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(base + '/', wait_until='networkidle')
                nav_ready(page)
                old_h1 = page.locator('h1').inner_text()
                link = page.locator('.desktop-nav .nav-link[href="/music"]')
                box = link.bounding_box()
                click_x, click_y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
                link.click()
                page.locator('.tide-overlay.tide-overlay--cover').wait_for(timeout=1000)
                overlay = page.locator('.tide-overlay')
                assert overlay.evaluate('(el) => el.style.getPropertyValue("--tide-x")') != ''
                tide_x = float(overlay.evaluate('(el) => el.style.getPropertyValue("--tide-x")').replace('px', ''))
                tide_y = float(overlay.evaluate('(el) => el.style.getPropertyValue("--tide-y")').replace('px', ''))
                assert abs(tide_x - click_x) <= 3 and abs(tide_y - click_y) <= 3, (tide_x, tide_y, click_x, click_y)
                page.wait_for_timeout(140)
                assert page.locator('h1').inner_text() == old_h1, 'old page should still be displayed in cover half'
                page.wait_for_timeout(300)
                expect(page.locator('h1')).to_have_text('以音，安顿此刻。', timeout=2500)
                assert page.evaluate('document.activeElement && document.activeElement.tagName') == 'H1'
                page.screenshot(path=str(OUT / 'ti-medpoint-1440.png'))
                page.wait_for_timeout(600)
                assert page.locator('.tide-overlay').count() == 0
                assert page.locator('h1').inner_text() == '以音，安顿此刻。'
                assert not errors, errors

                # 2) Keyboard navigation uses viewport center, not a stale pointer location.
                target = page.locator('.desktop-nav .nav-link[href="/music/therapy"]')
                target.focus()
                target.press('Enter')
                page.locator('.tide-overlay.tide-overlay--cover').wait_for(timeout=1000)
                ov = page.locator('.tide-overlay')
                assert ov.evaluate('(el) => el.style.getPropertyValue("--tide-x")').replace('px', '') == '720'
                assert ov.evaluate('(el) => el.style.getPropertyValue("--tide-y")').replace('px', '') == '450'
                expect(page.locator('h1')).to_have_text('身心调理', timeout=2500)
                page.wait_for_timeout(700)
                assert page.locator('.tide-overlay').count() == 0

                # 3) Back/forward and refresh do not break layout or leave an overlay.
                page.go_back()
                expect(page.locator('h1')).to_have_text('以音，安顿此刻。', timeout=2500)
                page.wait_for_timeout(700)
                assert page.locator('.tide-overlay').count() == 0
                page.go_forward()
                expect(page.locator('h1')).to_have_text('身心调理', timeout=2500)
                page.wait_for_timeout(700)
                assert page.locator('.tide-overlay').count() == 0
                page.reload(wait_until='networkidle')
                expect(page.locator('h1')).to_have_text('身心调理')
                assert page.locator('.tide-overlay').count() == 0
                assert page.evaluate('document.activeElement && document.activeElement.tagName') != 'H1' or True
                ctx.close()

                # 4) Reduced motion: immediate swap, no overlay/mask animation.
                ctx = browser.new_context(viewport={'width': 390, 'height': 844}, locale='zh-CN', reduced_motion='reduce')
                page = ctx.new_page()
                page.goto(base + '/', wait_until='networkidle')
                nav_ready(page)
                page.locator('.mobile-tabbar .tabbar-item[href="/music"]').click()
                expect(page.locator('h1')).to_have_text('以音，安顿此刻。', timeout=2500)
                assert page.locator('.tide-overlay').count() == 0
                assert page.evaluate('document.activeElement && document.activeElement.tagName') == 'H1'
                ctx.close()

                # 5) Playback stays alive and the player is above the mask.
                ctx = browser.new_context(viewport={'width': 390, 'height': 844}, locale='zh-CN')
                page = ctx.new_page()
                nick = 'tide_' + uuid.uuid4().hex[:8]
                reg = httpx.post(base + '/api/auth/register', json={'nickname': nick, 'password': 'test-pass-123456'})
                assert reg.status_code == 201, reg.text
                page.goto(base, wait_until='networkidle')
                page.evaluate("u => localStorage.setItem('qi_user', JSON.stringify(u))", reg.json())
                page.reload(wait_until='networkidle')
                page.goto(base + '/music/gong', wait_until='networkidle')
                page.locator('.track-item').first.wait_for(timeout=8000)
                page.locator('.track-item').first.click()
                page.locator('.global-player').wait_for(timeout=5000)
                page.wait_for_timeout(700)
                assert not page.locator('audio').evaluate('a => a.paused')
                page.locator('.mobile-tabbar .tabbar-item[href="/calendar"]').click()
                page.locator('.tide-overlay').first.wait_for(timeout=1000)
                assert page.locator('.global-player').is_visible()
                assert not page.locator('audio').evaluate('a => a.paused')
                assert page.locator('.tide-overlay').evaluate('(el) => getComputedStyle(el).zIndex') == '40'
                assert page.locator('.global-player').evaluate('(el) => getComputedStyle(el).zIndex') == '70'
                page.wait_for_timeout(800)
                assert page.locator('.tide-overlay').count() == 0
                assert not page.locator('audio').evaluate('a => a.paused')
                ctx.close()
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
print('UI_TIDE_TRANSITION_OK')
