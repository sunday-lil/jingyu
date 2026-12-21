"""B03 server-side draft smoke: autosave, refresh recovery prompt, submit cleanup."""
import os, socket, subprocess, sys, tempfile, time, shutil, uuid
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="jingyu-b-draft-"))
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
BASE = f"http://127.0.0.1:{port}"
env = os.environ.copy()
env.update({
    "QI_DATABASE_URL": f"sqlite:///{(TMP / 'ui.db').as_posix()}",
    "QI_DATA_DIR": str(TMP / "data"), "QI_LOG_DIR": str(TMP / "logs"),
    "QI_STATIC_DIR": str(ROOT / "static"), "QI_AUDIO_DIR": str(ROOT / "static" / "audio"),
    "QI_NVIDIA_API_KEY": "", "QI_SECRET_KEY": "b-draft-test-secret",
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
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="zh-CN")
        page = ctx.new_page()
        nick = "draftui_" + uuid.uuid4().hex[:8]
        reg = ctx.request.post(BASE + "/api/auth/register", data={"nickname": nick, "password": "test-pass-123456"})
        assert reg.status == 201, reg.text()
        page.goto(BASE); page.evaluate("u=>localStorage.setItem('qi_user',JSON.stringify(u))", reg.json()); page.reload(wait_until="networkidle")
        page.goto(BASE + "/diary/write", wait_until="networkidle")
        page.locator("textarea.content-area").fill("B03 服务端草稿自动保存测试")
        page.get_by_text("草稿已保存到你的账号").wait_for(timeout=6000)
        drafts = ctx.request.get(BASE + "/api/diary/drafts").json()["items"]
        assert len(drafts) == 1 and drafts[0]["content"] == "B03 服务端草稿自动保存测试"
        page.reload(wait_until="networkidle")
        page.locator(".draft-prompt").wait_for(timeout=5000)
        page.get_by_role("button", name="继续上次草稿").click()
        assert page.locator("textarea.content-area").input_value() == "B03 服务端草稿自动保存测试"
        page.get_by_role("button", name="🔒 保存私密日记").click()
        page.wait_for_url("**/diary", timeout=6000)
        page.wait_for_timeout(400)
        assert ctx.request.get(BASE + "/api/diary/drafts").json()["items"] == []
        browser.close()
    print("B_DRAFT_SMOKE_OK")
finally:
    proc.terminate()
    try: proc.wait(timeout=5)
    except Exception: proc.kill()
    log.close(); shutil.rmtree(TMP, ignore_errors=True)
