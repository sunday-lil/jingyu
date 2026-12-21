"""古琴音乐 API。"""

from __future__ import annotations

from datetime import timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.deps import get_current_user_optional, get_current_user
from app.models.energy import EnergyRecord
from app.models.music import Music, MusicFavorite, MusicRecent
from app.models.user import User
from app.schemas.music import MusicOut, ListenCompleteIn
from app.services.energy_service import (
    grant_energy,
    check_achievements,
    claim_music_window,
    release_music_window,
)
from app.utils import timeutil
from app.services.music_service import is_playable_music


router = APIRouter(prefix="/api/music", tags=["music"])


def _music_out(m: Music) -> MusicOut:
    return MusicOut(
        id=m.id, title=m.title, audio_url=m.audio_url, cover_image=m.cover_image,
        yin_type=m.yin_type, category=m.category, duration=m.duration,
        tags=m.tag_list(), playable=is_playable_music(m),
    )


@router.get("", response_model=List[MusicOut])
def list_music(
    yin_type: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """列出所有曲目（可按 yin_type / category 过滤）。

    v2.3：新增 category 参数（classic 五音古曲 / western 古琴弹西洋）。
    """
    q = db.query(Music)
    if yin_type:
        q = q.filter(Music.yin_type == yin_type)
    if category:
        q = q.filter(Music.category == category)
    rows = q.order_by(Music.id.asc()).all()
    return [_music_out(m) for m in rows]


@router.get("/yin/{yin}")
def list_music_by_yin(yin: str, db: Session = Depends(get_db)):
    """按五音列出曲目（宫/商/角/徵/羽）。

    v2.4.9 修复：前端 MusicDetailView 调用 /api/music/yin/{yin}，
    该端点在重构中丢失导致五音详情页「曲目加载失败」。
    v2.5.3：只返回 classic 古曲——西洋曲虽带五音归类（yin_type 分散在
    五音里），但统一归入「西洋曲谱」板块展示，不再混进五音页。
    """
    rows = (
        db.query(Music)
        .filter(Music.yin_type == yin, Music.category == "classic")
        .order_by(Music.id.asc())
        .all()
    )
    return {"musics": [_music_out(m) for m in rows]}


@router.get("/library")
def get_music_library(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(MusicRecent).filter(MusicRecent.user_id == user.id).order_by(
        MusicRecent.played_at.desc(), MusicRecent.id.desc()
    ).limit(20).all()
    favorite_ids = {
        row[0] for row in db.query(MusicFavorite.music_id).filter(MusicFavorite.user_id == user.id).all()
    }
    return {
        "recent": [
            {**_music_out(track).model_dump(), "position_seconds": row.position_seconds, "played_at": row.played_at.isoformat()}
            for row in rows if (track := db.get(Music, row.music_id)) is not None
        ],
        "favorites": [_music_out(track).model_dump() for mid in favorite_ids if (track := db.get(Music, mid)) is not None],
    }


@router.put("/recents/{music_id}")
def save_music_recent(music_id: int, body: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    track = db.get(Music, music_id)
    if track is None:
        raise HTTPException(status_code=404, detail="曲子不存在")
    position = body.get("position_seconds", 0)
    if not isinstance(position, (int, float)) or not 0 <= position <= max(track.duration, 0) + 5:
        raise HTTPException(status_code=422, detail="播放位置无效")
    now = timeutil.now_utc_naive()
    row = db.query(MusicRecent).filter_by(user_id=user.id, music_id=music_id).first()
    if row is None:
        try:
            with db.begin_nested():
                db.add(MusicRecent(user_id=user.id, music_id=music_id, position_seconds=position, played_at=now, updated_at=now))
                db.flush()
            db.commit()
        except IntegrityError:
            db.rollback()
            row = db.query(MusicRecent).filter_by(user_id=user.id, music_id=music_id).first()
    if row is not None:
        # An older in-flight beacon/request must not move the resume point back.
        if now >= row.updated_at:
            row.position_seconds = position
            row.played_at = now
            row.updated_at = now
        db.commit()
    return {"success": True, "music_id": music_id, "position_seconds": position}


@router.put("/favorites/{music_id}")
def add_music_favorite(music_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    track = db.get(Music, music_id)
    if track is None:
        raise HTTPException(status_code=404, detail="曲子不存在")
    try:
        with db.begin_nested():
            db.add(MusicFavorite(user_id=user.id, music_id=music_id))
            db.flush()
        db.commit()
    except IntegrityError:
        db.rollback()
    return {"success": True, "music_id": music_id, "favorited": True}


@router.delete("/favorites/{music_id}")
def remove_music_favorite(music_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(MusicFavorite).filter_by(user_id=user.id, music_id=music_id).delete(synchronize_session=False)
    db.commit()
    return {"success": True, "music_id": music_id, "favorited": False}


@router.get("/{music_id}", response_model=MusicOut)
def get_music(music_id: int, db: Session = Depends(get_db)):
    m = db.get(Music, music_id)
    if m is None:
        raise HTTPException(status_code=404, detail="这首曲子找不到了")
    return _music_out(m)


@router.post("/listen-complete")
def listen_complete(
    body: ListenCompleteIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """前端在播放进度 ≥ 90% 时调用，发 +1 露水。

    - 单日上限 20
    - 同一首歌 24h 内重复调用不重复发放
    """
    if body.progress < 0.9:
        return {"granted": False, "reason": "进度不足 90%"}

    music = db.get(Music, body.music_id)
    if music is None:
        raise HTTPException(status_code=404, detail="曲子不存在")
    if not is_playable_music(music):
        raise HTTPException(status_code=400, detail="这首曲目音频暂未上线")

    # 同一首歌 24h 内重复调用不重复发放；先兼容旧流水，再原子占用滚动窗口。
    now = timeutil.now_utc_naive()
    cutoff = now - timedelta(hours=24)
    existing = (
        db.query(EnergyRecord)
        .filter(
            EnergyRecord.user_id == user.id,
            EnergyRecord.music_id == body.music_id,
            EnergyRecord.source == "listen_music",
            EnergyRecord.created_at > cutoff,
        )
        .first()
    )
    if existing is not None:
        return {"granted": False, "reason": "这首 24 小时内已经听过了"}

    # UI playback interval checks are client-side; server enforces the same
    # daily cap. Check before claiming a rolling window so the denied request
    # can never reserve the track's next 24-hour slot.
    from app.services.energy_service import can_grant_today
    if not can_grant_today(db, user.id, "listen_music", 1):
        return {"granted": False, "reason": "今日露水已达上限"}
    if not claim_music_window(db, user, body.music_id, now, cutoff):
        return {"granted": False, "reason": "这首 24 小时内已经听过了"}

    record = grant_energy(
        db, user, amount=1, source="listen_music",
        note=f"听完《{music.title}》", music_id=body.music_id,
    )
    if record is None:
        # The nested unique-window claim has already been released from the
        # surrounding request transaction, so a capped attempt is retryable.
        release_music_window(db, user, body.music_id, now)
        db.commit()
        return {"granted": False, "reason": "今日露水已达上限"}
    # v2.4.2：听满 10 首 → 琴音知音徽章
    achievement = check_achievements(db, user)
    db.commit()
    # expire_on_commit=False，user.total_energy 仍是旧值，必须重新查 DB
    new_total, leaves, version = db.query(
        User.total_energy, User.leaves, User.resource_version
    ).filter(User.id == user.id).one()
    return {
        "granted": True,
        "amount": 1,
        "new_total_energy": new_total or 0,
        "leaves_balance": leaves or 0,
        "resource_version": version or 0,
        "reward": {
            "dew_delta": 1,
            "leaves_delta": achievement.get("new_leaves", 0),
            "dew_balance": new_total or 0,
            "leaves_balance": achievement.get("leaves_balance", 0) or 0,
            "resource_version": version or 0,
            "new_badges": achievement.get("new_badges", []),
        },
        # v2.4.2：附加资源变动信息
        "new_leaves": achievement.get("new_leaves", 0),
        "leaves_balance": achievement.get("leaves_balance", 0),
        "new_badges": achievement.get("new_badges", []),
    }
