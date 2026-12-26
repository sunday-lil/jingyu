"""B01 navigation smoke: mobile five-slot tabbar, more dialog and desktop destinations."""
import os, socket, subprocess, sys, tempfile, time, shutil
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="jingyu-b-ui-"))
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
BASE = f"http://127.0.0.1:{port}"
env = os.environ.copy()
env.update({
    "QI_DATABASE_URL": f"sqlite:///{(TMP / 'ui.db').as_posix()}",
    "QI_DATA_DIR": str(TMP / "data"), "QI_LOG_DIR": str(TMP / "logs"),
    "QI_STATIC_DIR": str(ROOT / "static"), "QI_AUDIO_DIR": str(ROOT / "static" / "audio"),
    "QI_NVIDIA_API_KEY": "", "QI_SECRET_KEY": "b-ui-test-secret",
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
        browser = pw.chromium.launch(channel=os.getenv("PLAYWRIGHT_CHANNEL", "msedge" if sys.platform == "win32" else None), headless=True)
        for width, height in [(320, 640), (390, 844), (768, 1024), (1440, 900)]:
            ctx = browser.new_context(viewport={"width": width, "height": height}, locale="zh-CN")
            page = ctx.new_page(); errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(BASE + "/", wait_until="networkidle")
            page.get_by_role("heading", name="现在想做什么？").wait_for(timeout=12000)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert page.get_by_role("heading", name="现在想做什么？").count() == 1
            assert page.get_by_role("button", name="先听一首").count() == 1
            assert page.get_by_role("link", name="写一篇日记 默认仅自己可见").get_attribute("href") == "/diary/write"
            assert page.get_by_role("link", name="记下今天心情 记录一条，不会自动提交").get_attribute("href") == "/calendar"
            assert page.get_by_role("heading", name="记录与舒缓").count() == 1
            assert page.get_by_role("heading", name="照料这座岛").count() == 1
            assert page.get_by_role("link", name="日记海岸 写下心事，也可以拾瓶或回看私密内容").get_attribute("href") == "/diary"
            if width == 390:
                page.get_by_role("button", name="先听一首").wait_for()
                assert page.get_by_role("button", name="先听一首").is_enabled()
                page.get_by_role("button", name="先听一首").click()
                page.locator(".global-player").wait_for(timeout=5000)
                assert page.locator(".global-player__title").inner_text()
                current_title = page.locator(".global-player__title").inner_text()
                page.get_by_role("button", name="正在播放 · 点按暂停").click()
                page.get_by_role("button", name="继续上次播放").wait_for(timeout=2500)
                assert page.locator(".global-player__title").inner_text() == current_title
                page.get_by_role("button", name="继续上次播放").click()
                page.get_by_role("button", name="正在播放 · 点按暂停").wait_for(timeout=2500)
                assert page.locator(".global-player__title").inner_text() == current_title
            if width <= 768:
                assert page.locator(".mobile-tabbar .tabbar-item__label").all_inner_texts() == ["首页", "听曲", "日记", "心情", "更多"]
                more = page.locator(".tabbar-more")
                assert more.get_attribute("aria-expanded") == "false"
                more.click(); page.wait_for_timeout(100)
                assert more.get_attribute("aria-expanded") == "true"
                assert page.locator(".mobile-drawer").get_attribute("role") == "dialog"
                assert page.evaluate("document.activeElement.classList.contains('mobile-drawer__close')")
                page.keyboard.press("Escape"); page.wait_for_timeout(420)
                expect(page.locator(".mobile-drawer")).to_have_count(0, timeout=3000)
                assert page.evaluate("document.activeElement.classList.contains('tabbar-more')")
                page.goto(BASE + "/music/therapy", wait_until="networkidle")
                assert "is-active" in more.get_attribute("class")
                active = page.locator(".mobile-tabbar .is-active").count()
                assert active == 1, active
            else:
                links = page.locator(".desktop-nav .nav-link")
                assert links.count() == 7
                assert page.locator(".desktop-nav .is-active").count() == 1
                assert page.locator(".desktop-nav .nav-brand.is-active").count() == 1
                page.goto(BASE + "/music/therapy", wait_until="networkidle")
                active_text = page.locator(".desktop-nav .nav-link.is-active").all_inner_texts()
                assert len(active_text) == 1 and "身心调理" in active_text[0]
            # Open the guide details, and verify next-step links remain directly reachable.
            page.goto(BASE + "/", wait_until="networkidle")
            page.locator(".guide-card__head").nth(1).click()
            assert page.locator(".guide-card__actions .guide-card__action").count() == 4
            for target in ["/diary/write", "/diary/pick", "/diary/capsule", "/diary/trash"]:
                assert page.locator(f'.guide-card__action[href="{target}"]').count() == 1
            assert not errors, errors
            ctx.close()
        browser.close()
    print("B_UI_SMOKE_OK")
finally:
    proc.terminate()
    try: proc.wait(timeout=5)
    except Exception: proc.kill()
    log.close(); shutil.rmtree(TMP, ignore_errors=True)
