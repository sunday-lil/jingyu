"""音乐可播放性判断（与数据库无关，适用于 API / 推荐）。"""
from __future__ import annotations
from pathlib import Path
from app.config import settings
from app.models.music import Music


def is_playable_music(m: Music) -> bool:
    if not m.audio_url or not m.audio_url.startswith("/static/"):
        return False
    rel = m.audio_url.removeprefix("/static/").lstrip("/")
    try:
        path = (settings.static_dir / rel).resolve()
        root = settings.static_dir.resolve()
        return path.is_relative_to(root) and path.is_file() and path.stat().st_size > 10000
    except OSError:
        return False
