"""日记 / 漂流瓶服务。

v2.3 调整：
- 移除密码加密，日记改明文存储（content 字段）。
- 拾取漂流瓶直接返回明文 content（不再需要前端解密）。
- 鼓励语留言后创建 Notification，通知漂流瓶所有者。
"""

from __future__ import annotations

import random
from datetime import datetime, date, timedelta
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.diary import Diary, DiaryPick
from app.models.encouragement import Encouragement
from app.models.notification import Notification
from app.utils import timeutil

TRASH_RETENTION_DAYS = 30


def _trash_cutoff(now: datetime) -> datetime:
    return now - timedelta(days=TRASH_RETENTION_DAYS)


def _purge_expired_trash(db: Session, user_id: int, now: datetime) -> int:
    """Delete expired trash rows for this user; retention is measured by server UTC."""
    expired = (
        db.query(Diary)
        .filter(
            Diary.user_id == user_id,
            Diary.deleted_at.is_not(None),
            Diary.deleted_at < _trash_cutoff(now),
        )
        .all()
    )
    for row in expired:
        db.delete(row)
    if expired:
        db.flush()
    return len(expired)


def diary_kind(diary: Diary) -> str:
    """兼容未迁移的 ORM 对象；公开旧数据视为 bottle。"""
    if diary.kind in ("note", "bottle", "capsule"):
        return diary.kind
    return "bottle" if diary.is_public else "note"


def diary_sealed(diary: Diary, now: datetime) -> bool:
    return (
        diary_kind(diary) == "capsule"
        and diary.unlock_at is not None
        and now < diary.unlock_at
    )


def diary_status(diary: Diary, now: datetime) -> str:
    if diary.deleted_at is not None:
        return "trashed"
    kind = diary_kind(diary)
    if kind == "capsule":
        if diary_sealed(diary, now):
            return "sealed"
        return "opened" if diary.opened_at is not None else "ready"
    return kind


def diary_content_visible(diary: Diary, now: datetime) -> bool:
    """时光胶囊在真正开启前不通过任何列表/详情响应返回正文。"""
    return not (diary_kind(diary) == "capsule" and diary.opened_at is None)


# ─────────────────────────────────────────────────────────────
# 创建
# ─────────────────────────────────────────────────────────────

def create_diary(
    db: Session,
    user: User,
    content: str,
    mood_type: Optional[str] = None,
    is_public: bool = False,
    operation_id: Optional[str] = None,
    kind: str | None = None,
    title: str | None = None,
    unlock_at: datetime | None = None,
) -> Diary:
    """写入一条日记（明文）。

    - is_public=True：放入漂流瓶，公开可见，允许评论。
    - is_public=False：埋进“时光胶囊”，仅自己可见。
    """
    diary = Diary(
        user_id=user.id,
        content=content,
        content_encrypted="",  # 老库 NOT NULL 兼容占位，新代码不使用
        mood_type=mood_type,
        is_public=is_public,
        kind=kind or ("bottle" if is_public else "note"),
        title=title or None,
        unlock_at=unlock_at,
        operation_id=operation_id,
        created_at=timeutil.now_utc_naive(),
        send_to_ai_hole=False,  # 遗留列，固定 False
    )
    db.add(diary)
    db.flush()
    return diary


# ─────────────────────────────────────────────────────────────
# 我的瓶子
# ─────────────────────────────────────────────────────────────

def list_my_diaries(
    db: Session,
    user_id: int,
    *,
    page: int = 1,
    per_page: int = 20,
    is_public: Optional[bool] = None,
    kind: Optional[str] = None,
) -> tuple[list[Diary], int]:
    """我的日记列表（时间倒序）。is_public=None 返回全部。"""
    q = db.query(Diary).filter(Diary.user_id == user_id, Diary.deleted_at.is_(None))
    if is_public is not None:
        q = q.filter(Diary.is_public == is_public)
    if kind is not None:
        q = q.filter(Diary.kind == kind)
    total = q.count()
    diaries = (
        q.order_by(Diary.created_at.desc(), Diary.id.desc())
        .limit(per_page)
        .offset((page - 1) * per_page)
        .all()
    )
    return diaries, total


def get_diary_detail(db: Session, user: User, diary_id: int) -> Diary:
    diary = db.get(Diary, diary_id)
    if diary is None or diary.user_id != user.id or diary.deleted_at is not None:
        raise HTTPException(status_code=404, detail="漂流瓶已被海浪卷走")
    return diary


# ─────────────────────────────────────────────────────────────
# 回收站（B04）
# ─────────────────────────────────────────────────────────────

def move_diary_to_trash(db: Session, user: User, diary_id: int) -> Diary:
    diary = db.get(Diary, diary_id)
    if diary is None or diary.user_id != user.id:
        raise HTTPException(status_code=404, detail="日记不存在")
    if diary.deleted_at is None:
        diary.deleted_at = timeutil.now_utc_naive()
        # 移入回收站立即退出公开池；恢复时也保持仅自己可见。
        diary.is_public = False
        if diary.kind == "bottle":
            diary.kind = "note"
        db.flush()
    return diary


def list_trash(db: Session, user: User, page: int = 1, per_page: int = 20) -> tuple[list[Diary], int]:
    now = timeutil.now_utc_naive()
    _purge_expired_trash(db, user.id, now)
    q = db.query(Diary).filter(
        Diary.user_id == user.id,
        Diary.deleted_at.is_not(None),
        Diary.deleted_at >= _trash_cutoff(now),
    )
    total = q.count()
    rows = (
        q.order_by(Diary.deleted_at.desc(), Diary.id.desc())
        .limit(per_page)
        .offset((page - 1) * per_page)
        .all()
    )
    return rows, total


def restore_from_trash(db: Session, user: User, diary_id: int) -> Diary:
    diary = db.get(Diary, diary_id)
    if diary is None or diary.user_id != user.id:
        raise HTTPException(status_code=404, detail="回收站里的日记不存在")
    if diary.deleted_at is None:
        return diary
    now = timeutil.now_utc_naive()
    if diary.deleted_at < _trash_cutoff(now):
        raise HTTPException(status_code=410, detail="已超过 30 天保留期，无法恢复")
    diary.deleted_at = None
    diary.is_public = False
    if diary.kind == "bottle":
        diary.kind = "note"
    db.flush()
    return diary


def empty_trash(db: Session, user: User) -> int:
    rows = db.query(Diary).filter(
        Diary.user_id == user.id, Diary.deleted_at.is_not(None)
    ).all()
    for row in rows:
        db.delete(row)
    db.flush()
    return len(rows)


# ─────────────────────────────────────────────────────────────
# 陌生人拾取
# ─────────────────────────────────────────────────────────────

def pick_random_bottle(
    db: Session,
    current_user: User,
) -> Optional[dict]:
    """随机拾取一条公开漂流瓶（明文返回）。

    - 不取自己的。
    - v2.3 起漂流瓶明文存储，直接返回 content。
    """
    candidates = (
        db.query(Diary)
        .filter(Diary.is_public == True, Diary.user_id != current_user.id,  # noqa: E712
                Diary.deleted_at.is_(None))
        .order_by(Diary.created_at.desc(), Diary.id.desc())
        .limit(50)
        .all()
    )
    if not candidates:
        return None
    chosen = random.choice(candidates)
    enc_count = (
        db.query(func.count(Encouragement.id))
        .filter(Encouragement.diary_id == chosen.id)
        .scalar()
    )
    return {
        "id": chosen.id,
        "mood_type": chosen.mood_type,
        "content": chosen.content,
        "created_at": chosen.created_at.isoformat() if chosen.created_at else None,
        "encouragement_count": int(enc_count or 0),
    }


def mark_bottle_picked(db: Session, current_user: User, diary_id: int) -> bool:
    """由客户端在正文实际展示后确认拾取；只记录不同瓶子，幂等。"""
    diary = db.get(Diary, diary_id)
    if (diary is None or not diary.is_public or diary.deleted_at is not None
            or diary.user_id == current_user.id):
        raise HTTPException(status_code=404, detail="漂流瓶不存在或已被收回")
    already = (
        db.query(DiaryPick.id)
        .filter(DiaryPick.user_id == current_user.id, DiaryPick.diary_id == diary_id)
        .first()
    )
    if already is not None:
        return False
    try:
        with db.begin_nested():
            db.add(DiaryPick(user_id=current_user.id, diary_id=diary_id))
            db.flush()
        return True
    except IntegrityError:
        return False


# ─────────────────────────────────────────────────────────────
# 鼓励语（评论）
# ─────────────────────────────────────────────────────────────

def leave_encouragement(
    db: Session,
    from_user: User,
    diary_id: int,
    content: str,
) -> Encouragement:
    """给一条漂流瓶留一条匿名鼓励，并通知漂流瓶所有者。"""
    diary = db.get(Diary, diary_id)
    if diary is None or not diary.is_public or diary.deleted_at is not None:
        raise HTTPException(status_code=404, detail="漂流瓶不存在")
    if diary.user_id == from_user.id:
        raise HTTPException(status_code=400, detail="不能给自己鼓励哦")
    enc = Encouragement(
        from_user_id=from_user.id,
        to_user_id=diary.user_id,
        diary_id=diary_id,
        content=content[:200],
        created_at=timeutil.now_utc_naive(),
    )
    db.add(enc)
    db.flush()
    # 创建站内通知（v2.3 新增：评论返回发布者 + 消息提醒）
    notif = Notification(
        user_id=diary.user_id,
        type="encouragement",
        content=f"💛 你的漂流瓶收到了一条匿名鼓励：「{content[:30]}{'…' if len(content) > 30 else ''}」",
        related_id=diary_id,
        created_at=timeutil.now_utc_naive(),
    )
    db.add(notif)
    db.flush()
    return enc


def encouragement_counts(db: Session, diary_ids: list[int]) -> dict[int, int]:
    """批量取多条日记的鼓励数，避免列表接口 N+1。"""
    if not diary_ids:
        return {}
    rows = (
        db.query(Encouragement.diary_id, func.count(Encouragement.id))
        .filter(Encouragement.diary_id.in_(diary_ids))
        .group_by(Encouragement.diary_id)
        .all()
    )
    return {int(diary_id): int(count) for diary_id, count in rows}


def list_diary_encouragements(
    db: Session, diary_id: int
) -> list[Encouragement]:
    """某条漂流瓶收到的所有鼓励（按时间正序）。"""
    return (
        db.query(Encouragement)
        .filter(Encouragement.diary_id == diary_id)
        .order_by(Encouragement.created_at.asc())
        .all()
    )
