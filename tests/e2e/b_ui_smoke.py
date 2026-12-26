"""B01 navigation smoke: mobile five-slot tabbar, more dialog and desktop destinations."""
import os, re, socket, subprocess, sys, tempfile, time, shutil
from pathlib import Path
from urllib.parse import parse_qs, urlparse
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
            # v2.8 editorial visual contract: one clear H1, three action cards, the
            # primary listen card is the intentional dark gradient surface (not a
            # flat white bootstrap-style card).
            assert page.locator("h1").count() == 1
            assert page.locator(".hero-title").inner_text().replace("\n", "") == "静屿"
            assert page.locator(".quick-action").count() == 3
            listen_style = page.locator(".quick-action--listen").evaluate(
                "el => { const s = getComputedStyle(el); return { bg: s.backgroundImage, radius: parseFloat(s.borderRadius) }; }"
            )
            assert "linear-gradient" in listen_style["bg"], listen_style
            assert listen_style["radius"] >= 16, listen_style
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
                # Mobile player floats above the floating tabbar, never on top of it.
                player_box = page.locator(".global-player").bounding_box()
                tabbar_box = page.locator(".mobile-tabbar").bounding_box()
                assert player_box and tabbar_box
                assert player_box["y"] + player_box["height"] <= tabbar_box["y"] - 4, (player_box, tabbar_box)
                page.get_by_role("button", name="继续上次播放").click()
                page.get_by_role("button", name="正在播放 · 点按暂停").wait_for(timeout=2500)
                assert page.locator(".global-player__title").inner_text() == current_title
                # A homepage quick-play queue has one track. Manual “next” must really stop audio.
                page.locator(".global-player__control[aria-label='下一首']").click()
                page.wait_for_function("() => document.querySelector('audio')?.paused === true")
                assert page.locator(".global-player__status").inner_text() == "已暂停"
                page.locator(".global-player__control[aria-label='关闭播放器']").click()
                page.locator(".global-player").wait_for(state="detached", timeout=3000)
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
            expect(page.locator(".guide-card__head").nth(1)).to_have_attribute("aria-expanded", "true")
            head_box = page.locator(".guide-card__head").nth(1).bounding_box()
            card_box = page.locator(".guide-card").nth(1).bounding_box()
            assert abs(head_box["width"] - card_box["width"]) <= 2, (head_box, card_box)
            assert page.locator(".guide-card__actions .guide-card__action").count() == 4
            for target in ["/diary/write", "/diary/pick", "/diary/capsule", "/diary/trash"]:
                assert page.locator(f'.guide-card__action[href="{target}"]').count() == 1
            for box in [page.locator(".guide-card__action").nth(i).bounding_box() for i in range(4)]:
                assert box["height"] >= 44, box
            page.locator('.guide-card__action[href="/diary/pick"]').click()
            page.wait_for_url("**/login**")
            assert parse_qs(urlparse(page.url).query).get("next") == ["/diary/pick"]
            # On the music page, the optional AI helper sits below the card grid with breathing room.
            page.goto(BASE + "/music", wait_until="networkidle")
            page.locator(".yin-grid").wait_for(timeout=12000)
            page.locator(".ai-section__inner").wait_for(timeout=5000)
            # Every sound-map card is a real, keyboard-focusable link (not div@click).
            assert page.locator(".music-header__title").inner_text() == "以音，安顿此刻。"
            yin_cards = page.locator("a.yin-card")
            assert yin_cards.count() == 6
            assert yin_cards.evaluate_all("els => els.every(el => el.tabIndex >= 0 && el.getAttribute('href'))")
            assert yin_cards.evaluate_all("els => els.map(el => el.getAttribute('href'))") == [
                "/music/gong", "/music/shang", "/music/jue", "/music/zhi", "/music/yu", "/music/western",
            ]
            layout = page.evaluate("""() => {
                const grid = document.querySelector('.yin-grid');
                const gridBox = grid.getBoundingClientRect();
                const aiBox = document.querySelector('.ai-section__inner').getBoundingClientRect();
                const ai = document.querySelector('.ai-section');
                return {
                    after: Boolean(grid.compareDocumentPosition(ai) & Node.DOCUMENT_POSITION_FOLLOWING),
                    gap: aiBox.top - gridBox.bottom,
                };
            }""")
            assert layout["after"] is True, layout
            # 24px is the design minimum; allow sub-pixel layout rounding on Linux.
            assert layout["gap"] >= 23.9, layout
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert not errors, errors
            ctx.close()
        # Primary links must really navigate, not only expose the right href.
        nav_ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")
        nav_page = nav_ctx.new_page()
        for css, target in [(".quick-action--write", "/diary/write"), (".quick-action--mood", "/calendar")]:
            nav_page.goto(BASE + "/", wait_until="networkidle")
            nav_page.locator(css).click()
            nav_page.wait_for_url("**/login**")
            assert parse_qs(urlparse(nav_page.url).query).get("next") == [target]
        nav_ctx.close()
        # If the optional music lookup fails, quick-listen falls back to the library it describes.
        fallback_ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="zh-CN")
        fallback_page = fallback_ctx.new_page()
        fallback_page.route(re.compile(r"/api/music/?$"), lambda route: route.abort())
        fallback_page.goto(BASE + "/", wait_until="networkidle")
        fallback_page.get_by_role("heading", name="现在想做什么？").wait_for(timeout=12000)
        fallback_play = fallback_page.locator(".quick-action--listen")
        expect(fallback_play).to_be_enabled(timeout=5000)
        expect(fallback_play.locator(".quick-action__desc")).to_have_text("打开曲库查看可播放曲目")
        fallback_play.click()
        expect(fallback_page).to_have_url(re.compile(r"/music$"))
        fallback_ctx.close()
        browser.close()
    print("B_UI_SMOKE_OK")
finally:
    proc.terminate()
    try: proc.wait(timeout=5)
    except Exception: proc.kill()
    log.close(); shutil.rmtree(TMP, ignore_errors=True)
