from datetime import datetime, timedelta
from calendar import monthrange
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import Optional

from ..database import get_db
from ..models.user import User
from ..models.memo import Memo, ReminderRule
from ..models.label import LabelCategory, MemoLabel
from ..models.channel import NotificationChannel, MemoChannel
from ..models.status import StatusTemplate
from ..api.deps import get_current_user

router = APIRouter(prefix="/api/v1/calendar", tags=["calendar"])


@router.get("/month")
async def month_view(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    first_day = datetime(year, month, 1)
    _, days_in_month = monthrange(year, month)
    last_day = first_day + timedelta(days=days_in_month)

    result = await db.execute(
        select(func.date(Memo.due_date), func.count(Memo.id))
        .where(
            Memo.user_id == user.id,
            Memo.is_deleted == False,
            Memo.due_date >= first_day,
            Memo.due_date < last_day,
        )
        .group_by(func.date(Memo.due_date))
    )
    counts = {str(r[0]): r[1] for r in result.all()}

    days = []
    for d in range(1, days_in_month + 1):
        date_str = f"{year}-{month:02d}-{d:02d}"
        days.append({"date": date_str, "count": counts.get(date_str, 0)})

    return {
        "year": year,
        "month": month,
        "days_in_month": days_in_month,
        "first_day_of_week": first_day.weekday(),
        "days": days,
    }


async def _enrich_memos(db: AsyncSession, memos: list[Memo]) -> list[dict]:
    if not memos:
        return []

    memo_ids = [m.id for m in memos]

    status_result = await db.execute(
        select(StatusTemplate).where(StatusTemplate.id.in_([m.status_id for m in memos]))
    )
    status_map = {st.id: st for st in status_result.scalars().all()}

    label_result = await db.execute(
        select(MemoLabel, LabelCategory).join(LabelCategory, MemoLabel.label_id == LabelCategory.id)
        .where(MemoLabel.memo_id.in_(memo_ids))
    )
    label_map: dict[int, list] = {}
    for ml, lb in label_result.all():
        label_map.setdefault(ml.memo_id, []).append({"id": lb.id, "name": lb.name, "color": lb.color})

    channel_result = await db.execute(
        select(MemoChannel, NotificationChannel)
        .join(NotificationChannel, MemoChannel.channel_id == NotificationChannel.id)
        .where(MemoChannel.memo_id.in_(memo_ids))
    )
    channel_map: dict[int, list] = {}
    for mc, ch in channel_result.all():
        channel_map.setdefault(mc.memo_id, []).append({"id": ch.id, "type": ch.type})

    reminder_result = await db.execute(
        select(ReminderRule).where(ReminderRule.memo_id.in_(memo_ids))
    )
    reminder_map: dict[int, list] = {}
    for r in reminder_result.scalars().all():
        reminder_map.setdefault(r.memo_id, []).append({
            "id": r.id,
            "remind_at": r.remind_at.isoformat() if r.remind_at else None,
            "is_enabled": r.is_enabled,
        })

    items = []
    for m in memos:
        st = status_map.get(m.status_id)
        items.append({
            "id": m.id,
            "title": m.title,
            "content": m.content,
            "start_time": m.start_time.isoformat() if m.start_time else None,
            "due_date": m.due_date.isoformat() if m.due_date else None,
            "status": {"id": st.id, "name": st.name, "color": st.color} if st else None,
            "status_id": m.status_id,
            "is_recurring": m.is_recurring,
            "labels": label_map.get(m.id, []),
            "channels": channel_map.get(m.id, []),
            "reminders": reminder_map.get(m.id, []),
        })
    return items


@router.get("/week")
async def week_view(
    date: str = Query(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    target = datetime.strptime(date, "%Y-%m-%d")
    monday = target - timedelta(days=target.weekday())
    sunday = monday + timedelta(days=6, hours=23, minutes=59, seconds=59)

    result = await db.execute(
        select(Memo).where(
            Memo.user_id == user.id,
            Memo.is_deleted == False,
            Memo.due_date >= monday,
            Memo.due_date <= sunday,
        ).order_by(Memo.due_date.asc())
    )
    memos = list(result.scalars().all())
    enriched = await _enrich_memos(db, memos)

    days_data = {}
    for i in range(7):
        day = monday + timedelta(days=i)
        days_data[day.strftime("%Y-%m-%d")] = []

    for m in enriched:
        ds = m["due_date"][:10] if m["due_date"] else ""
        days_data.setdefault(ds, []).append(m)

    return {
        "week_start": monday.strftime("%Y-%m-%d"),
        "week_end": sunday.strftime("%Y-%m-%d"),
        "days": [{"date": d, "memos": memos} for d, memos in days_data.items()],
    }


@router.get("/day")
async def day_view(
    date: str = Query(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    target = datetime.strptime(date, "%Y-%m-%d")
    next_day = target + timedelta(days=1)

    result = await db.execute(
        select(Memo).where(
            Memo.user_id == user.id,
            Memo.is_deleted == False,
            Memo.due_date >= target,
            Memo.due_date < next_day,
        ).order_by(Memo.due_date.asc())
    )
    memos = list(result.scalars().all())
    enriched = await _enrich_memos(db, memos)

    return {"date": date, "memos": enriched}
