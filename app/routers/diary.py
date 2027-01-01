"""漂流瓶日记 / 时光胶囊 API。

v2.3 调整：移除密码加密，日记改明文存储。
v2.6.0 调整：移除 AI 树洞同步。v2.8.1 起：普通私密日记归「日记本」，定时封存日记归「时光胶囊」，入口均在日记海岸内。
"""

from __future__ import annotations

from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.models.diary import Diary, DiaryDraft
from app.models.notification import Notification
from app.schemas.diary import (
    DiaryCreateIn,
    DiaryDraftIn,
    DiaryDraftUpdateIn,
    DiaryExtractIn,
    DiaryOpenIn,
    DiaryUpdateIn,
    EncouragementIn,
)
from app.services.diary_service import (
    create_diary,
    list_my_diaries,
    get_diary_detail,
    pick_random_bottle,
    mark_bottle_picked,
    leave_encouragement,
    list_diary_encouragements,
    encouragement_counts,
    move_diary_to_trash,
    list_trash,
    restore_from_trash,
    empty_trash,
    TRASH_RETENTION_DAYS,
    diary_kind,
    diary_sealed,
    diary_status,
    diary_content_visible,
)
from app.services.energy_service import grant_energy, check_achievements
from app.services.notification_service import ensure_due_notifications
from app.utils import timeutil


router = APIRouter(prefix="/api/diary", tags=["diary"])


def _draft_out(d: DiaryDraft) -> dict:
    return {
        "id": d.id,
        "content": d.content,
        "mode": d.mode,
        "revision": d.revision,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "updated_at": d.updated_at.isoformat() if d.updated_at else None,
    }


def _drop_owned_draft(db: Session, user: User, draft_id: int | None) -> None:
    if not draft_id:
        return
    draft = db.get(DiaryDraft, draft_id)
    if draft is not None and draft.user_id == user.id:
        db.delete(draft)


def _normalize_dt(value):
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _diary_view(d, now, *, include_content=True):
    item = {
        "id": d.id,
        "title": d.title,
        "kind": diary_kind(d),
        "status": diary_status(d, now),
        "is_public": bool(d.is_public),
        "mood_type": d.mood_type,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "unlock_at": d.unlock_at.isoformat() if d.unlock_at else None,
        "opened_at": d.opened_at.isoformat() if d.opened_at else None,
        "revision": int(d.revision or 1),
    }
    if include_content and diary_content_visible(d, now):
        item["content"] = d.content
    return item


@router.post("", status_code=201)
def create_my_diary(
    body: DiaryCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """写一篇日记。

    - is_public=True：放入漂流瓶，公开可见，允许评论。
    - is_public=False：埋进时光胶囊，仅自己可见。
    """
    kind = body.kind or ("bottle" if body.is_public else "note")
    if kind == "bottle":
        is_public = True
    else:
        if body.is_public and body.kind is not None:
            raise HTTPException(status_code=422, detail="时光胶囊或普通私密日记不能同时设为公开")
        is_public = False
    now = timeutil.now_utc_naive()
    unlock_at = _normalize_dt(body.unlock_at)
    if kind == "capsule":
        if unlock_at is None:
            raise HTTPException(status_code=422, detail="时光胶囊需要指定解封时间")
        if unlock_at <= now:
            raise HTTPException(status_code=422, detail="解封时间必须晚于当前时间")
    else:
        unlock_at = None
    title = (body.title or "").strip() or None

    def _existing_by_op():
        if not body.operation_id:
            return None
        return (
            db.query(Diary)
            .filter(Diary.user_id == user.id, Diary.operation_id == body.operation_id)
            .first()
        )

    def _replay_or_conflict(existing):
        if (existing.content != body.content or existing.is_public != is_public
                or diary_kind(existing) != kind or (existing.title or None) != title
                or existing.unlock_at != unlock_at
                or (existing.mood_type or None) != (body.mood_type or None)):
            raise HTTPException(status_code=409, detail="这个操作号已用于另一份日记，请重新提交当前修改")
        total, leaves, version = db.query(User.total_energy, User.leaves, User.resource_version).filter(User.id == user.id).one()
        if body.draft_id:
            draft = db.get(DiaryDraft, body.draft_id)
            if draft is not None and draft.user_id == user.id:
                db.delete(draft)
                db.commit()
        view = _diary_view(existing, now)
        return {"id": existing.id, "created_at": existing.created_at.isoformat() if existing.created_at else None,
                "is_public": bool(existing.is_public),
                "kind": view["kind"], "status": view["status"], "title": view["title"],
                "unlock_at": view["unlock_at"], "opened_at": view["opened_at"],
                "revision": view["revision"], **({"content": existing.content} if "content" in view else {}),
                "granted_energy": 0, "new_total_energy": total or 0, "new_leaves": 0,
                "leaves_balance": leaves or 0, "resource_version": version or 0,
                "new_badges": [], "idempotent_replay": True}
    existing = _existing_by_op()
    if existing is not None:
        return _replay_or_conflict(existing)
    draft = None
    if body.draft_id:
        draft = db.get(DiaryDraft, body.draft_id)
        if draft is None or draft.user_id != user.id:
            raise HTTPException(status_code=404, detail="草稿不存在")
    try:
        diary = create_diary(
            db, user, content=body.content, mood_type=body.mood_type,
            is_public=is_public, operation_id=body.operation_id,
            kind=kind, title=title, unlock_at=unlock_at,
        )
        if draft is not None:
            db.delete(draft)
        # 写日记发 +2 露水（达到每日上限时 granted_energy 为 0）
        energy_record = grant_energy(db, user, amount=2, source="write_diary", note="写日记")
        achievement = check_achievements(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = _existing_by_op()
        if existing is None:
            raise
        return _replay_or_conflict(existing)
    new_total, version = db.query(User.total_energy, User.resource_version).filter(User.id == user.id).one()

    view = _diary_view(diary, timeutil.now_utc_naive())
    return {
        "id": diary.id,
        "created_at": diary.created_at.isoformat() if diary.created_at else None,
        "kind": view["kind"], "status": view["status"], "title": view["title"],
        "unlock_at": view["unlock_at"], "opened_at": view["opened_at"], "revision": view["revision"],
        **({"content": diary.content} if "content" in view else {}),
        "granted_energy": 2 if energy_record else 0,
        "new_total_energy": new_total,
        "new_leaves": achievement.get("new_leaves", 0),
        "leaves_balance": achievement.get("leaves_balance", 0),
        "new_badges": achievement.get("new_badges", []),
        "is_public": bool(diary.is_public),
        "resource_version": version or 0,
        "idempotent_replay": False,
    }


@router.get("/drafts")
def list_drafts(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """B03 服务端草稿列表；草稿保存不产生奖励。"""
    rows = (
        db.query(DiaryDraft)
        .filter(DiaryDraft.user_id == user.id)
        .order_by(DiaryDraft.updated_at.desc(), DiaryDraft.id.desc())
        .limit(20)
        .all()
    )
    return {"items": [_draft_out(d) for d in rows]}


@router.post("/drafts", status_code=201)
def create_draft(
    body: DiaryDraftIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = timeutil.now_utc_naive()
    d = DiaryDraft(
        user_id=user.id, content=body.content, mode=body.mode,
        revision=1, created_at=now, updated_at=now,
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    return _draft_out(d)


@router.put("/drafts/{draft_id}")
def update_draft(
    draft_id: int,
    body: DiaryDraftUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """只接受当前 revision 的写入；两端冲突返回 409，由客户端另存副本。"""
    now = timeutil.now_utc_naive()
    updated = (
        db.query(DiaryDraft)
        .filter(
            DiaryDraft.id == draft_id,
            DiaryDraft.user_id == user.id,
            DiaryDraft.revision == body.revision,
        )
        .update({
            DiaryDraft.content: body.content,
            DiaryDraft.mode: body.mode,
            DiaryDraft.revision: DiaryDraft.revision + 1,
            DiaryDraft.updated_at: now,
        }, synchronize_session=False)
    )
    if not updated:
        exists = db.get(DiaryDraft, draft_id)
        if exists is None or exists.user_id != user.id:
            raise HTTPException(status_code=404, detail="草稿不存在")
        raise HTTPException(status_code=409, detail="草稿已在另一处更新，请另存副本")
    db.commit()
    db.refresh(db.get(DiaryDraft, draft_id))
    return _draft_out(db.get(DiaryDraft, draft_id))


@router.delete("/drafts/{draft_id}", status_code=204)
def discard_draft(
    draft_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    d = db.get(DiaryDraft, draft_id)
    if d is None or d.user_id != user.id:
        raise HTTPException(status_code=404, detail="草稿不存在")
    db.delete(d)
    db.commit()
    return None


@router.get("/mine")
def list_mine(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    kind: str | None = Query(None, pattern="^(note|capsule|bottle)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """我的日记列表（明文）。"""
    diaries, total = list_my_diaries(db, user.id, page=page, per_page=per_page, kind=kind,
                                   is_public=False if kind == 'note' else None)
    counts = encouragement_counts(db, [d.id for d in diaries])
    now = timeutil.now_utc_naive()
    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "items": [
            {**_diary_view(d, now), "encouragement_count": counts.get(d.id, 0)}
            for d in diaries
        ],
    }


@router.get("/capsule")
@router.get("/corner", deprecated=True)
def list_capsule(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
    timed_only: bool = Query(False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """时光胶囊列表。默认保持旧行为（全部私密日记）；timed_only=true 只返回定时封存的时光胶囊。

    /corner 是 v2.6.4 前的旧路径，保留别名兼容旧书签。
    """
    diaries, total = list_my_diaries(
        db, user.id, page=page, per_page=per_page, is_public=False,
        kind='capsule' if timed_only else None
    )
    counts = encouragement_counts(db, [d.id for d in diaries])
    now = timeutil.now_utc_naive()
    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "items": [
            {**_diary_view(d, now), "encouragement_count": counts.get(d.id, 0)}
            for d in diaries
        ],
    }


@router.get("/trash")
def list_my_trash(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """回收站：仅本人可见，默认保留 30 天；过期内容不返回正文。"""
    rows, total = list_trash(db, user, page, per_page)
    db.commit()
    now = timeutil.now_utc_naive()
    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "retention_days": TRASH_RETENTION_DAYS,
        "items": [
            {
                **_diary_view(d, now),
                "is_public": False,
                "deleted_at": d.deleted_at.isoformat() if d.deleted_at else None,
                "expires_at": (d.deleted_at + timedelta(days=TRASH_RETENTION_DAYS)).isoformat() if d.deleted_at else None,
            }
            for d in rows
        ],
    }


@router.delete("/trash")
def clear_my_trash(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """清空回收站；该操作不可恢复，界面必须二次确认。"""
    count = empty_trash(db, user)
    db.commit()
    return {"success": True, "deleted": count}


@router.post("/{diary_id}/restore")
def restore_my_diary(
    diary_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """从回收站恢复为仅自己可见；不重新发奖、不重新公开。"""
    diary = restore_from_trash(db, user, diary_id)
    db.commit()
    return {"success": True, "id": diary.id, "is_public": False}


@router.patch("/{diary_id}")
def update_diary(
    diary_id: int,
    body: DiaryUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """B05 乐观编辑：revision 不匹配 409；封存中不可改正文/直接公开。"""
    diary = get_diary_detail(db, user, diary_id)
    if int(diary.revision or 1) != body.revision:
        raise HTTPException(status_code=409, detail="日记已在另一处更新，请刷新后再编辑")
    now = timeutil.now_utc_naive()
    kind = diary_kind(diary)
    if kind == "capsule":
        if diary_sealed(diary, now) and body.content is not None:
            raise HTTPException(status_code=409, detail="时光胶囊封存中，到期前不能修改正文")
        if body.is_public is True:
            raise HTTPException(status_code=409, detail="时光胶囊不能直接转为公开，请先取出")
    if body.content is not None:
        diary.content = body.content
    if body.title is not None:
        diary.title = body.title.strip() or None
    if kind != "capsule" and body.is_public is not None:
        diary.is_public = bool(body.is_public)
        diary.kind = "bottle" if body.is_public else "note"
    diary.revision = int(diary.revision or 1) + 1
    db.commit()
    return _diary_view(diary, now)


@router.post("/{diary_id}/open")
def open_future_letter(
    diary_id: int,
    body: DiaryOpenIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """到期开启时光胶囊；重复开启不重复通知，未到期返回 409 与解封时间。"""
    diary = db.get(Diary, diary_id)
    if diary is None or diary.user_id != user.id or diary.deleted_at is not None:
        raise HTTPException(status_code=404, detail="时光胶囊不存在")
    if diary_kind(diary) != "capsule":
        raise HTTPException(status_code=409, detail="这不是时光胶囊")
    now = timeutil.now_utc_naive()
    if diary.unlock_at is not None and now < diary.unlock_at:
        raise HTTPException(
            status_code=409,
            detail=f"还没到开启时间，将于 {diary.unlock_at.isoformat()} 解封",
        )
    ensure_due_notifications(db, user, now)
    if diary.opened_at is None:
        diary.opened_at = now
    db.query(Notification).filter(
        Notification.user_id == user.id,
        Notification.event == "future_due",
        Notification.object_id == diary.id,
    ).update({Notification.is_read: True}, synchronize_session=False)
    db.commit()
    return {
        "id": diary.id,
        "kind": "capsule",
        "status": "opened",
        "content": diary.content,
        "title": diary.title,
        "unlock_at": diary.unlock_at.isoformat() if diary.unlock_at else None,
        "opened_at": diary.opened_at.isoformat() if diary.opened_at else None,
        "revision": int(diary.revision or 1),
    }


@router.post("/{diary_id}/extract")
def extract_future_letter(
    diary_id: int,
    body: DiaryExtractIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """已开启的时光胶囊取出为普通私密，保留 id 与正文，不删除、不发奖。"""
    diary = db.get(Diary, diary_id)
    if diary is None or diary.user_id != user.id or diary.deleted_at is not None:
        raise HTTPException(status_code=404, detail="时光胶囊不存在")
    if diary_kind(diary) != "capsule" or diary.opened_at is None:
        raise HTTPException(status_code=409, detail="时光胶囊尚未开启，不能取出")
    if int(diary.revision or 1) != body.revision:
        raise HTTPException(status_code=409, detail="日记已在另一处更新，请刷新后再取出")
    diary.kind = "note"
    diary.unlock_at = None
    diary.opened_at = None
    diary.is_public = False
    diary.revision = int(diary.revision or 1) + 1
    db.commit()
    return _diary_view(diary, timeutil.now_utc_naive())


@router.get("/{diary_id}")
def get_diary(
    diary_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """单个日记详情（明文 + 收到的鼓励）。"""
    diary = get_diary_detail(db, user, diary_id)
    now = timeutil.now_utc_naive()
    view = _diary_view(diary, now)
    if "content" in view:
        encs = list_diary_encouragements(db, diary.id)
        view["encouragements"] = [
            {"id": e.id, "content": e.content, "created_at": e.created_at.isoformat()}
            for e in encs
        ]
    return view


@router.get("/pick/random")
def pick_random(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """随机拾取一条公开漂流瓶（明文）。"""
    result = pick_random_bottle(db, user)
    if result is None:
        raise HTTPException(status_code=404, detail="海面上暂时没有瓶子")
    return result


@router.post("/{diary_id}/picked")
def confirm_bottle_picked(
    diary_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """正文展示后确认已拾取；GET 只读，不在这里发徽章奖励。"""
    mark_bottle_picked(db, user, diary_id)
    achievement = check_achievements(db, user)
    db.commit()
    total, leaves, version = db.query(User.total_energy, User.leaves, User.resource_version).filter(User.id == user.id).one()
    return {
        "success": True, "new_total_energy": total or 0,
        "new_leaves": achievement.get("new_leaves", 0),
        "leaves_balance": achievement.get("leaves_balance", 0),
        "resource_version": version or 0,
        "new_badges": achievement.get("new_badges", []),
    }


@router.delete("/{diary_id}", status_code=204)
def delete_diary(
    diary_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """移入回收站（30 天内可恢复）；不再物理删除。"""
    move_diary_to_trash(db, user, diary_id)
    db.commit()
    return None


@router.post("/{diary_id}/encourage", status_code=201)
def encourage(
    diary_id: int,
    body: EncouragementIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """给一条漂流瓶留匿名鼓励语（评论返回发布者 + 消息提醒）。"""
    enc = leave_encouragement(db, user, diary_id, body.content)
    # 留言鼓励发 +1 露水（达到每日上限时 granted_energy 为 0）
    energy_record = grant_energy(db, user, amount=1, source="encourage", note="留言鼓励")
    # v2.4.2：拾满 10 个漂流瓶 → 拾瓶旅人徽章（encourage 计数即拾瓶计数）
    achievement = check_achievements(db, user)
    db.commit()
    new_total, version = db.query(User.total_energy, User.resource_version).filter(User.id == user.id).one()
    return {
        "id": enc.id,
        "content": enc.content,
        "created_at": enc.created_at.isoformat(),
        "granted_energy": 1 if energy_record else 0,
        "new_total_energy": new_total,
        "resource_version": version or 0,
        # v2.4.2：附加资源变动信息
        "new_leaves": achievement.get("new_leaves", 0),
        "leaves_balance": achievement.get("leaves_balance", 0),
        "new_badges": achievement.get("new_badges", []),
    }
