"""心情打卡 API。"""

from __future__ import annotations

from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.models.mood import MoodCheckin
from app.schemas.mood import MoodCheckinIn, MoodCheckinOut, MoodBatchIn
from app.services.mood_service import (
    add_checkin,
    get_month_checkins,
    get_recent_trend,
    get_current_streak,
    get_streak_info,
    get_today_moods,
)
from app.services.energy_service import grant_energy, check_achievements, claim_once
from app.utils import timeutil
from app.utils.constants import MOOD_INFO


router = APIRouter(prefix="/api/mood", tags=["mood"])

def _settle_checkin(db: Session, user: User) -> tuple[int, dict]:
    """单条和批量共用：普通打卡 +1，七天阶段奖每段仅一次。"""
    granted = 0
    if grant_energy(db, user, amount=1, source="checkin", note="今日手帐") is not None:
        granted += 1
    streak, streak_start = get_streak_info(db, user.id)
    if streak == 7 and streak_start is not None and claim_once(
        db, user, "streak_7", streak_start.isoformat()
    ):
        if grant_energy(
            db, user, amount=5, source="streak_7",
            note="连续 7 天打卡", bypass_limit=True,
        ) is not None:
            granted += 5
    return granted, check_achievements(db, user)



@router.post("/checkin", response_model=MoodCheckinOut)
def checkin(
    body: MoodCheckinIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """添加一条心情记录（一天可以有多条）。"""
    record = add_checkin(
        db, user,
        mood_emoji=body.mood_emoji,
        note=body.note,
        check_date=body.check_date,
    )
    granted, achievement = _settle_checkin(db, user)
    db.commit()
    # expire_on_commit=False：重新查 DB 取最新余额
    new_total, leaves_balance, version = db.query(User.total_energy, User.leaves, User.resource_version).filter(User.id == user.id).one()
    out = MoodCheckinOut(
        id=record.id,
        check_date=record.check_date.isoformat(),
        mood_emoji=record.mood_emoji,
        note=record.note,
        created_at=record.created_at.isoformat() if record.created_at else "",
    )
    # v2.4.2：附加资源变动信息（前端用于 toast + 更新余额）
    out_dict = out.model_dump()
    out_dict["new_total_energy"] = new_total
    out_dict["granted_energy"] = granted
    out_dict["new_leaves"] = achievement.get("new_leaves", 0)
    out_dict["leaves_balance"] = achievement.get("leaves_balance", 0)
    out_dict["resource_version"] = version or 0
    out_dict["new_badges"] = achievement.get("new_badges", [])
    out_dict["reward"] = {"dew_delta": granted, "leaves_delta": achievement.get("new_leaves", 0),
                          "dew_balance": new_total or 0, "leaves_balance": achievement.get("leaves_balance", 0) or 0,
                          "resource_version": version or 0, "new_badges": achievement.get("new_badges", [])}
    return out_dict


@router.post("/checkin/batch")
def batch_checkin(
    body: MoodBatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """批量添加多条心情记录（一次选择多个心情）。"""
    if not body.mood_emojis:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="至少选一个心情")

    records = []
    for mood_key in body.mood_emojis:
        record = add_checkin(
            db, user,
            mood_emoji=mood_key,
            note=body.note,
        )
        records.append(record)

    granted, achievement = _settle_checkin(db, user)
    db.commit()
    # expire_on_commit=False：重新查 DB 取最新余额
    new_total, leaves_balance, version = db.query(User.total_energy, User.leaves, User.resource_version).filter(User.id == user.id).one()
    return {
        "count": len(records),
        "items": [
            {
                "id": r.id,
                "check_date": r.check_date.isoformat(),
                "mood_emoji": r.mood_emoji,
                "note": r.note,
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in records
        ],
        # v2.4.2：附加资源变动信息（前端用于 toast + 更新余额）
        "new_total_energy": new_total,
        "granted_energy": granted,
        "new_leaves": achievement.get("new_leaves", 0),
        "leaves_balance": achievement.get("leaves_balance", 0),
        "resource_version": version or 0,
        "new_badges": achievement.get("new_badges", []),
        "reward": {"dew_delta": granted, "leaves_delta": achievement.get("new_leaves", 0),
                   "dew_balance": new_total or 0, "leaves_balance": achievement.get("leaves_balance", 0) or 0,
                   "resource_version": version or 0, "new_badges": achievement.get("new_badges", [])},
    }


@router.get("/today")
def today_checkin(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """今日所有心情记录。"""
    records = get_today_moods(db, user.id)
    if not records:
        return {"checked_in": False, "moods": []}
    return {
        "checked_in": True,
        "moods": [
            {
                "id": r.id,
                "mood_emoji": r.mood_emoji,
                "note": r.note,
                "check_date": r.check_date.isoformat(),
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in records
        ],
    }


@router.delete("/checkin/{checkin_id}")
def delete_checkin(
    checkin_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除一条今日心情记录（v2.5.3：选错 emoji 可撤销）。

    仅允许删除当天自己的记录；已发放的露水/徽章不回收
    （误删可重新打卡，露水靠每日上限自然约束）。
    """
    record = (
        db.query(MoodCheckin)
        .filter(
            MoodCheckin.id == checkin_id,
            MoodCheckin.user_id == user.id,
            MoodCheckin.check_date == timeutil.today_local(),
        )
        .first()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="找不到这条打卡记录（只能删除今天的）")
    db.delete(record)
    db.commit()
    return {"success": True, "deleted": checkin_id}


@router.get("/calendar")
def calendar(
    year: int = Query(default=None, ge=1970, le=2100),
    month: int = Query(default=None, ge=1, le=12),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """某月所有打卡，按日期分组（支持一天多条）。"""
    today = timeutil.today_local()
    y = year or today.year
    m = month or today.month
    records = get_month_checkins(db, user.id, y, m)
    # 按日期分组
    by_date: dict[str, list[dict]] = {}
    for r in records:
        d = r.check_date.isoformat()
        by_date.setdefault(d, []).append({
            "id": r.id,
            "mood_emoji": r.mood_emoji,
            "note": r.note,
            "created_at": r.created_at.isoformat() if r.created_at else "",
        })
    # 转为列表
    items = []
    for d, moods in sorted(by_date.items()):
        # 兼容旧格式：mood_emoji 取第一条，新增 moods 数组
        emojis = [m["mood_emoji"] for m in moods]
        items.append({
            "check_date": d,
            "mood_emoji": emojis[0],  # 兼容前端旧字段
            "mood_emojis": emojis,     # 新字段：所有心情
            "moods": moods,             # 完整记录
            "note": moods[0]["note"] if moods else None,
        })
    return {"year": y, "month": m, "items": items}


@router.get("/trend")
def trend(
    days: int = Query(default=30, ge=7, le=90),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """近 N 天每日心情趋势（多条取平均分）。"""
    items = get_recent_trend(db, user.id, days)
    streak = get_current_streak(db, user.id)
    return {"days": days, "items": items, "current_streak": streak}
