"""独立测试环境：任何测试都不允许接触仓库的 data/healing.db。"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TMP = Path(tempfile.mkdtemp(prefix="jingyu-tests-"))
TEST_DB = TMP / "healing-test.db"

# 必须在 import app 之前设置；QI_ 前缀由 pydantic-settings 覆盖 .env。
# 如果调用方显式指定了数据库，只允许指向本次随机临时目录，绝不静默绕过。
_requested = os.environ.get("QI_DATABASE_URL")
if _requested:
    _path = _requested.removeprefix("sqlite:///")
    try:
        _resolved = Path(_path).resolve()
    except OSError:
        _resolved = None
    if (_resolved is None or _resolved.name != TEST_DB.name
            or not _resolved.is_relative_to(TMP.resolve())):
        raise RuntimeError("隔离夹具拒绝运行：QI_DATABASE_URL 不是本次临时测试数据库")
else:
    os.environ["QI_DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["QI_DATA_DIR"] = str(TMP / "data")
os.environ["QI_LOG_DIR"] = str(TMP / "logs")
os.environ["QI_AUDIO_DIR"] = str(TMP / "static" / "audio")
os.environ["QI_STATIC_DIR"] = str(TMP / "static")
os.environ["QI_NVIDIA_API_KEY"] = ""
os.environ["QI_SECRET_KEY"] = "test-only-secret-key"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.database import SessionLocal, engine  # noqa: E402
from app.config import settings  # noqa: E402


def _assert_isolated() -> None:
    assert settings.database_url.startswith("sqlite:///")
    assert Path(str(engine.url.database)).resolve() == TEST_DB.resolve()
    assert Path(str(engine.url.database)).resolve() != (ROOT / "data" / "healing.db").resolve()
    assert not str(settings.database_url).endswith("data/healing.db")


_assert_isolated()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db():
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()


def register(client: TestClient, nickname: str, password: str = "test-pass-123456"):
    r = client.post("/api/auth/register", json={"nickname": nickname, "password": password})
    assert r.status_code == 201, r.text
    return r.json()


def new_client():
    return TestClient(app)


def make_user(nickname: str, password: str = "test-pass-123456"):
    c = new_client()
    with c:
        data = register(c, nickname, password)
    return data
