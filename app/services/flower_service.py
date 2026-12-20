"""屿上花田 — 花朵生长周期服务（v2.6.7）。

读路径只做派生状态展示；写路径用余额条件 UPDATE + 花朵 version
乐观锁，确保扣款、成长、拾叶在并发下只生效一次。
"""
from __future__ import annotations

from datetime import datetime, timedelta
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.energy import EnergyRecord
from app.models.garden import (
    UserFlower, STAGE_SEED, STAGE_SPROUT, STAGE_BUD, STAGE_BLOOM,
    STAGE_WILTED, STAGE_ORDER, WATER_TO_NEXT_STAGE, WILT_DAYS_AFTER_BLOOM,
)
from app.utils import timeutil

LEAVES_FROM_WILTED_FLOWER = 2


def _should_wilt(flower: UserFlower, now: datetime | None = None) -> bool:
    if flower.stage != STAGE_BLOOM or flower.bloom_at is None:
        return False
    base_time = flower.last_watered_at or flower.bloom_at
    return (now or timeutil.now_utc_naive()) - base_time > timedelta(days=WILT_DAYS_AFTER_BLOOM)


def _display_wilt(flower: UserFlower) -> UserFlower:
    """只改变内存中的展示状态，不把 GET 当成写接口。"""
    if _should_wilt(flower):
        flower.stage = STAGE_WILTED
        flower.wilted_at = flower.wilted_at or timeutil.now_utc_naive()
    return flower


def list_my_flowers(db: Session, user_id: int) -> list[UserFlower]:
    flowers = (
        db.query(UserFlower)
        .filter(UserFlower.user_id == user_id)
        .order_by(UserFlower.planted_at.desc())
        .all()
    )
    return [_display_wilt(f) for f in flowers]


def water_flower(db: Session, user: User, flower_id: int) -> UserFlower:
    uid = user.id
    for _attempt in range(4):
        flower = db.get(UserFlower, flower_id)
        if flower is None or flower.user_id != uid:
            raise HTTPException(status_code=404, detail="这朵花不在你的岛上")
        now = timeutil.now_utc_naive()
        if flower.stage == STAGE_WILTED or _should_wilt(flower, now):
            raise HTTPException(status_code=400, detail="花已枯萎，无法再浇水。可以拾取它化作落叶")

        old_version = flower.version or 0
        values = {"version": old_version + 1, "last_watered_at": now}
        if flower.stage == STAGE_BLOOM:
            values["stage"] = STAGE_BLOOM
        else:
            count = (flower.watered_count or 0) + 1
            needed = WATER_TO_NEXT_STAGE.get(flower.stage, 0)
            if needed > 0 and count >= needed:
                idx = STAGE_ORDER.index(flower.stage)
                new_stage = STAGE_ORDER[idx + 1]
                values.update(stage=new_stage, watered_count=0)
                if new_stage == STAGE_BLOOM:
                    values["bloom_at"] = now
            else:
                values["watered_count"] = count
        rows = (
            db.query(UserFlower)
            .filter(
                UserFlower.id == flower_id,
                UserFlower.user_id == uid,
                UserFlower.version == old_version,
            )
            .update(values, synchronize_session=False)
        )
        if not rows:
            db.rollback()
            continue
        paid = (
            db.query(User)
            .filter(User.id == uid, User.total_energy >= 1)
            .update({User.total_energy: User.total_energy - 1,
                     User.resource_version: User.resource_version + 1}, synchronize_session=False)
        )
        if not paid:
            db.rollback()
            raise HTTPException(status_code=400, detail="露水不足，先去听一曲古琴或写篇日记吧")
        db.add(EnergyRecord(
            user_id=uid, amount=-1, source="water", note="浇花",
            created_at=now,
        ))
        db.flush()
        db.expire_all()
        return db.get(UserFlower, flower_id)
    raise HTTPException(status_code=409, detail="这朵花刚刚有人动过，请刷新后再试")


def collect_wilted_leaves(db: Session, user: User, flower_id: int) -> int:
    flower = db.get(UserFlower, flower_id)
    if flower is None or flower.user_id != user.id:
        raise HTTPException(status_code=404, detail="这朵花不在你的岛上")
    if not _should_wilt(flower) and flower.stage != STAGE_WILTED:
        raise HTTPException(status_code=400, detail="这朵花还没枯萎，不能拾取")
    old_version = flower.version or 0
    rows = (
        db.query(UserFlower)
        .filter(
            UserFlower.id == flower_id,
            UserFlower.user_id == user.id,
            UserFlower.version == old_version,
        )
        .delete(synchronize_session=False)
    )
    if not rows:
        db.rollback()
        raise HTTPException(status_code=409, detail="这朵花已经被拾取过了")
    db.query(User).filter(User.id == user.id).update(
        {User.leaves: User.leaves + LEAVES_FROM_WILTED_FLOWER,
         User.resource_version: User.resource_version + 1}, synchronize_session=False
    )
    db.flush()
    return LEAVES_FROM_WILTED_FLOWER


def get_flower_detail(db: Session, user: User, flower_id: int) -> UserFlower:
    flower = db.get(UserFlower, flower_id)
    if flower is None or flower.user_id != user.id:
        raise HTTPException(status_code=404, detail="这朵花不在你的岛上")
    return _display_wilt(flower)
