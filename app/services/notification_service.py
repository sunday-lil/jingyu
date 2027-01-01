"""B06 通知去重与时光胶囊到期补发。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.diary import Diary
from app.models.notification import Notification
from app.models.user import User
from app.utils import timeutil


FUTURE_DUE_EVENT = "future_due"


def ensure_due_notifications(db: Session, user: User, now: datetime | None = None) -> int:
    """Idempotently materialize due time-capsule notifications.

    Called on notification list/unread and explicit open, so a restart/sleep
    across the due time still produces exactly one notification per letter round.
    """
    now = now or timeutil.now_utc_naive()
    due = (
        db.query(Diary)
        .filter(
            Diary.user_id == user.id,
            Diary.kind == "capsule",
            Diary.unlock_at.is_not(None),
            Diary.unlock_at <= now,
            Diary.deleted_at.is_(None),
        )
        .all()
    )
    created = 0
    for diary in due:
        round_no = int(diary.revision or 1)
        exists = (
            db.query(Notification.id)
            .filter(
                Notification.user_id == user.id,
                Notification.event == FUTURE_DUE_EVENT,
                Notification.object_id == diary.id,
                Notification.round == round_no,
            )
            .first()
        )
        if exists is not None:
            continue
        db.add(Notification(
            user_id=user.id,
            type="future_due",
            content="你埋下的时光胶囊已到期，可以开启了",
            related_id=diary.id,
            event=FUTURE_DUE_EVENT,
            object_type="diary",
            object_id=diary.id,
            round=round_no,
            is_read=diary.opened_at is not None,
            created_at=now,
        ))
        try:
            db.flush()
            created += 1
        except IntegrityError:
            db.rollback()
    return created


def notification_item(db: Session, n: Notification) -> dict:
    """Redacted notification view; a removed diary never leaves a dangling preview."""
    data = n.to_dict()
    target = None
    if n.object_id is not None:
        target = db.get(Diary, n.object_id)
    elif n.related_id is not None:
        target = db.get(Diary, n.related_id)
    if target is not None or n.object_id is not None or n.type == "future_due":
        available = target is not None and target.deleted_at is None
        data["available"] = available
        if not available:
            data["content"] = "内容已不可用"
    else:
        data["available"] = True
    return data
