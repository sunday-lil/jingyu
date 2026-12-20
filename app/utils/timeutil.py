"""统一业务时钟：持久化时间用 UTC，自然日按 Asia/Shanghai 计算。"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

SHANGHAI = ZoneInfo("Asia/Shanghai")


def now_utc_naive() -> datetime:
    """当前 UTC 时间（naive，匹配 SQLite/ORM 的 DateTime 列）。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def today_local() -> date:
    """当前业务自然日（Asia/Shanghai）。"""
    return now_utc_naive().replace(tzinfo=timezone.utc).astimezone(SHANGHAI).date()


def day_bounds_utc_naive(day: date | None = None) -> tuple[datetime, datetime]:
    """返回某个上海自然日对应的 UTC naive 半开区间 [start, end)。"""
    d = day or today_local()
    start_local = datetime.combine(d, time.min, tzinfo=SHANGHAI)
    end_local = datetime.combine(d + timedelta(days=1), time.min, tzinfo=SHANGHAI)
    return (
        start_local.astimezone(timezone.utc).replace(tzinfo=None),
        end_local.astimezone(timezone.utc).replace(tzinfo=None),
    )
