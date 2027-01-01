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
            page.get_by_role("heading", name="岛上指南").wait_for(timeout=12000)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert page.get_by_role("heading", name="岛上指南").count() == 1
            # Homepage information architecture: one Hero title, guide first, named feature links.
            assert page.locator("h1").count() == 1
            assert page.locator(".hero-title").inner_text().replace("\n", "") == "静屿"
            assert page.locator(".module-card").count() >= 7
            # Feature order matches the guide: 身心调理 first, 琴音疗心 second; icons instead of single glyphs.
            module_titles = page.locator(".module-card__title").all_inner_texts()
            assert module_titles == ["身心调理", "琴音疗心", "日记海岸", "情绪日历", "落叶花坊", "屿上花田", "我的"], module_titles
            assert page.locator(".module-card__glyph svg").count() == page.locator(".module-card").count()
            # Hero: title has no small text above it and no frame; intro and 3D scene do not overlap.
            assert page.locator(".island-book__header > *").count() == 1
            hero_box = page.locator(".island-book__page--text").bounding_box()
            scene_box = page.locator(".island-book__page--scene").bounding_box()
            assert hero_box and scene_box
            if width > 768:
                assert hero_box["x"] + hero_box["width"] <= scene_box["x"] + 1, (hero_box, scene_box)
            else:
                assert hero_box["y"] + hero_box["height"] <= scene_box["y"] + 1, (hero_box, scene_box)
            listen_style = page.locator(".module-card").first.evaluate(
                "el => { const s = getComputedStyle(el); return { bg: s.backgroundImage, radius: parseFloat(s.borderRadius) }; }"
            )
            assert listen_style["radius"] >= 10, listen_style
            assert page.get_by_role("link", name="身心调理").count() >= 1
            assert page.get_by_role("link", name="琴音疗心").count() >= 1
            assert page.get_by_role("link", name="日记海岸").count() >= 1
            if width == 390:
                page.get_by_role("link", name="琴音疗心").first.wait_for()
                page.get_by_role("link", name="琴音疗心").first.click()
                page.wait_for_url("**/music", timeout=5000)
                # 等潮汐过场收尾（中点换页后会聚焦新页 h1），避免与随后打开的抽屉抢焦点。
                page.wait_for_function("!document.querySelector('.tide-overlay')", timeout=5000)
            if width <= 768:
                assert page.locator(".mobile-tabbar .tabbar-item__label").all_inner_texts() == ["首页", "听曲", "日记", "心情", "更多"]
                more = page.locator(".tabbar-more")
                assert more.get_attribute("aria-expanded") == "false"
                more.click()
                assert more.get_attribute("aria-expanded") == "true"
                assert page.locator(".mobile-drawer").get_attribute("role") == "dialog"
                # 抽屉两列四项与全站功能顺序一致（身心调理 → 落叶花坊 → 屿上花田 → 我的）。
                assert page.locator(".mobile-drawer__label").all_inner_texts() == ["身心调理", "落叶花坊", "屿上花田", "我的"]
                # 抽屉打开后焦点在下一帧/80ms 定时器内落到关闭按钮；CI 机器较慢时用条件等待而不是固定 100ms。
                page.wait_for_function(
                    "document.activeElement && document.activeElement.classList.contains('mobile-drawer__close')",
                    timeout=3000,
                )
                page.keyboard.press("Escape")
                expect(page.locator(".mobile-drawer")).to_have_count(0, timeout=3000)
                page.wait_for_function(
                    "document.activeElement && document.activeElement.classList.contains('tabbar-more')",
                    timeout=3000,
                )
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
            guide_titles = page.locator(".guide-card__title").all_inner_texts()
            assert guide_titles == ["身心调理", "琴音疗心", "日记海岸", "情绪日历", "落叶花坊", "屿上花田", "我的"], guide_titles
            diary_card = page.locator(".guide-card").filter(has=page.locator(".guide-card__title", has_text="日记海岸"))
            diary_head = diary_card.locator(".guide-card__head")
            diary_head.click()
            expect(diary_head).to_have_attribute("aria-expanded", "true")
            head_box = diary_head.bounding_box()
            card_box = diary_card.bounding_box()
            assert abs(head_box["width"] - card_box["width"]) <= 2, (head_box, card_box)
            assert diary_card.locator(".guide-card__actions .guide-card__action").count() == 4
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
            assert page.locator(".music-header__title").inner_text() == "琴音疗愈"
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
        for css, target in [(".module-card[href='/diary']", "/diary"), (".module-card[href='/calendar']", "/calendar")]:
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
        fallback_page.get_by_role("heading", name="岛上指南").wait_for(timeout=12000)
        fallback_play = fallback_page.locator("a[href='/music']").first
        expect(fallback_play).to_be_enabled(timeout=5000)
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
