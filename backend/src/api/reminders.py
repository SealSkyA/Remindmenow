from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from ..database import get_db
from ..models.user import User
from ..models.memo import Memo, ReminderRule
from ..models.channel import SiteNotification
from ..api.deps import get_current_user
from ..core.exceptions import NotFound
from ..schemas.memo import ReminderCreate, SnoozeRequest

router = APIRouter(prefix="/api/v1/reminders", tags=["reminders"])


@router.get("")
async def list_reminders(
    memo_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if memo_id:
        result = await db.execute(
            select(ReminderRule).join(Memo).where(
                ReminderRule.memo_id == memo_id,
                Memo.user_id == user.id,
            )
        )
    else:
        result = await db.execute(
            select(ReminderRule).join(Memo).where(Memo.user_id == user.id)
        )
    reminders = result.scalars().all()
    return {
        "items": [
            {
                "id": r.id,
                "memo_id": r.memo_id,
                "remind_at": r.remind_at.isoformat() if r.remind_at else None,
                "is_enabled": r.is_enabled,
                "snoozed_until": r.snoozed_until.isoformat() if r.snoozed_until else None,
            }
            for r in reminders
        ]
    }


@router.post("")
async def create_reminder(
    memo_id: int,
    req: ReminderCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    memo_result = await db.execute(
        select(Memo).where(Memo.id == memo_id, Memo.user_id == user.id)
    )
    if not memo_result.scalar_one_or_none():
        raise NotFound("备忘不存在")
    reminder = ReminderRule(memo_id=memo_id, remind_at=req.remind_at)
    db.add(reminder)
    await db.flush()
    return {"id": reminder.id, "message": "提醒创建成功"}


@router.put("/{reminder_id}")
async def update_reminder(
    reminder_id: int,
    req: ReminderCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ReminderRule).join(Memo).where(
            ReminderRule.id == reminder_id,
            Memo.user_id == user.id,
        )
    )
    reminder = result.scalar_one_or_none()
    if not reminder:
        raise NotFound("提醒不存在")
    reminder.remind_at = req.remind_at
    return {"message": "提醒更新成功"}


@router.delete("/{reminder_id}")
async def delete_reminder(
    reminder_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ReminderRule).join(Memo).where(
            ReminderRule.id == reminder_id,
            Memo.user_id == user.id,
        )
    )
    reminder = result.scalar_one_or_none()
    if not reminder:
        raise NotFound("提醒不存在")
    await db.delete(reminder)
    return {"message": "提醒已删除"}


@router.patch("/{reminder_id}/toggle")
async def toggle_reminder(
    reminder_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ReminderRule).join(Memo).where(
            ReminderRule.id == reminder_id,
            Memo.user_id == user.id,
        )
    )
    reminder = result.scalar_one_or_none()
    if not reminder:
        raise NotFound("提醒不存在")
    reminder.is_enabled = not reminder.is_enabled
    return {"is_enabled": reminder.is_enabled}


@router.post("/{reminder_id}/snooze")
async def snooze_reminder(
    reminder_id: int,
    req: SnoozeRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ReminderRule).join(Memo).where(
            ReminderRule.id == reminder_id,
            Memo.user_id == user.id,
        )
    )
    reminder = result.scalar_one_or_none()
    if not reminder:
        raise NotFound("提醒不存在")
    reminder.snoozed_until = datetime.now(timezone.utc) + timedelta(minutes=req.minutes)
    return {"message": f"提醒将在{req.minutes}分钟后再次推送"}
