"""B02 global player smoke: one audio element, cross-route playback, queue and timer UI."""
import os, socket, subprocess, sys, tempfile, time, shutil, uuid
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="jingyu-b-player-"))
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
BASE = f"http://127.0.0.1:{port}"
env = os.environ.copy()
env.update({
    "QI_DATABASE_URL": f"sqlite:///{(TMP / 'ui.db').as_posix()}",
    "QI_DATA_DIR": str(TMP / "data"), "QI_LOG_DIR": str(TMP / "logs"),
    "QI_STATIC_DIR": str(ROOT / "static"), "QI_AUDIO_DIR": str(ROOT / "static" / "audio"),
    "QI_NVIDIA_API_KEY": "", "QI_SECRET_KEY": "b-player-test-secret",
})
log = (TMP / "server.log").open("wb")
proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
                        cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
try:
    for _ in range(90):
        try:
            if httpx.get(BASE + "/api/music", timeout=1).status_code == 200:
                break
        except Exception:
            time.sleep(0.2)
    else:
        raise RuntimeError("server not ready")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("PLAYWRIGHT_CHANNEL", "msedge" if sys.platform == "win32" else None), headless=True,
                                      args=["--autoplay-policy=no-user-gesture-required"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="zh-CN")
        page = ctx.new_page(); errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        nick = "playerui_" + uuid.uuid4().hex[:8]
        reg = ctx.request.post(BASE + "/api/auth/register", data={"nickname": nick, "password": "test-pass-123456"})
        assert reg.status == 201, reg.text()
        page.goto(BASE); page.evaluate("u=>localStorage.setItem('qi_user',JSON.stringify(u))", reg.json()); page.reload(wait_until="networkidle")
        page.goto(BASE + "/music/gong", wait_until="networkidle")
        page.locator(".track-item").first.wait_for(timeout=5000)
        page.locator(".track-item").first.click()
        page.locator(".global-player").wait_for(timeout=6000)
        page.wait_for_timeout(700)
        assert page.locator("audio").count() == 1
        assert page.locator(".global-player").is_visible()
        title1 = page.locator(".global-player__title").inner_text()
        assert not page.locator("audio").evaluate("a => a.paused"), "audio should be playing"
        # Navigating to another route keeps the exact same global audio element and playback.
        page.locator(".mobile-tabbar .tabbar-item", has_text="日记").click()
        page.wait_for_url("**/diary", timeout=5000)
        assert page.locator(".global-player").is_visible()
        assert page.locator(".global-player__title").inner_text() == title1
        assert page.locator("audio").count() == 1 and not page.locator("audio").evaluate("a => a.paused")
        # Queue next and expanded timer controls.
        page.locator(".global-player__control[aria-label='下一首']").click()
        page.wait_for_timeout(500)
        title2 = page.locator(".global-player__title").inner_text()
        assert title2 != title1
        page.locator(".global-player__control[aria-label='展开播放器控制']").click()
        page.get_by_role("button", name="15 分钟").click()
        page.locator(".global-player__panel").get_by_text("将在", exact=False).first.wait_for(timeout=2000)
        # Close removes the mini bar and stops audio.
        page.locator(".global-player__control[aria-label='关闭播放器']").click()
        page.wait_for_timeout(250)
        assert page.locator(".global-player").count() == 0
        # T4: native avatar button must open its editor with keyboard activation.
        page.goto(BASE + '/profile', wait_until='networkidle')
        avatar = page.get_by_role('button', name='修改头像和昵称', exact=True)
        avatar.focus()
        assert avatar.evaluate('(el)=>document.activeElement === el')
        avatar.press('Enter')
        page.get_by_role('heading', name='修改头像和昵称').wait_for()
        page.get_by_role('button', name='取消', exact=True).click()
        # T5: authenticated mobile header remains 52px with 44px controls.
        for width in (320, 390, 768):
            page.set_viewport_size({'width': width, 'height': 900})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert page.locator('.mobile-topbar').bounding_box()['height'] == 52
            for selector in ('.mobile-topbar__bell', '.mobile-topbar__logout'):
                assert page.locator(selector).bounding_box()['height'] >= 44
        assert not errors, errors
        browser.close()
    print("B_PLAYER_SMOKE_OK")
finally:
    proc.terminate()
    try: proc.wait(timeout=5)
    except Exception: proc.kill()
    log.close(); shutil.rmtree(TMP, ignore_errors=True)
