from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select, and_, func, delete

from ..database import async_session
from ..models.memo import Memo, ReminderRule
from ..models.channel import MemoChannel, NotificationChannel, SiteNotification
from ..models.status import StatusTemplate
from ..models.label import MemoLabel, LabelCategory
from ..services.notification_service import send_notification
from ..services.quotes import get_unused_quote

scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")


def _format_notification(memo: Memo, status_name: str, labels: list[str]) -> str:
    lines = [
        "【即刻提醒】",
        f"标题：{memo.title}",
    ]
    if memo.content:
        lines.append(f"内容：{memo.content}")
    if memo.start_time:
        dt = memo.start_time
        lines.append(f"开始：{dt.year}年{dt.month:02d}月{dt.day:02d}日 {dt.hour:02d}:{dt.minute:02d}")
    if memo.due_date:
        dt = memo.due_date
        lines.append(f"截止：{dt.year}年{dt.month:02d}月{dt.day:02d}日 {dt.hour:02d}:{dt.minute:02d}")
    if status_name:
        lines.append(f"状态：{status_name}")
    if labels:
        lines.append(f"标签：{'，'.join(labels)}")
    return "\n".join(lines)


def _format_overdue_notification(memo: Memo, status_name: str, labels: list[str]) -> str:
    lines = [
        "【即刻提醒代办逾期自动处理通知】",
        f"标题：{memo.title}",
    ]
    if memo.content:
        lines.append(f"内容：{memo.content}")
    if memo.start_time:
        dt = memo.start_time
        lines.append(f"开始：{dt.year}年{dt.month:02d}月{dt.day:02d}日 {dt.hour:02d}:{dt.minute:02d}")
    if memo.due_date:
        dt = memo.due_date
        lines.append(f"截止：{dt.year}年{dt.month:02d}月{dt.day:02d}日 {dt.hour:02d}:{dt.minute:02d}")
    if status_name:
        lines.append(f"状态：{status_name}")
    if labels:
        lines.append(f"标签：{'，'.join(labels)}")
    return "\n".join(lines)


async def _trim_notifications(user_id: int, db, max_count: int = 99):
    count = (await db.execute(
        select(func.count(SiteNotification.id)).where(SiteNotification.user_id == user_id)
    )).scalar()
    if count >= max_count:
        keep_ids = (await db.execute(
            select(SiteNotification.id).where(SiteNotification.user_id == user_id)
            .order_by(SiteNotification.created_at.desc()).limit(max_count)
        )).scalars().all()
        if keep_ids:
            await db.execute(
                delete(SiteNotification).where(
                    SiteNotification.user_id == user_id,
                    SiteNotification.id.notin_(keep_ids),
                )
            )


async def process_due_reminders():
    async with async_session() as db:
        try:
            now = datetime.now()
            result = await db.execute(
                select(ReminderRule).where(
                    ReminderRule.is_enabled == True,
                    ReminderRule.remind_at <= now,
                ).limit(100)
            )
            due_reminders = result.scalars().all()
            if not due_reminders:
                return

            tasks = []
            for reminder in due_reminders:
                reminder.is_enabled = False
                reminder_id = reminder.id
                memo_id = reminder.memo_id
                tasks.append((reminder_id, memo_id))

            await db.commit()

            for reminder_id, memo_id in tasks:
                await _send_for_reminder(memo_id)

        except Exception:
            await db.rollback()


async def _send_for_reminder(memo_id: int):
    async with async_session() as db:
        try:
            memo_result = await db.execute(
                select(Memo).where(Memo.id == memo_id, Memo.is_deleted == False)
            )
            memo = memo_result.scalar_one_or_none()
            if not memo:
                return

            status_result = await db.execute(
                select(StatusTemplate).where(StatusTemplate.id == memo.status_id)
            )
            st = status_result.scalar_one_or_none()
            status_name = st.name if st else ""

            if status_name in ("已完成", "已取消"):
                return

            label_result = await db.execute(
                select(LabelCategory).join(MemoLabel).where(MemoLabel.memo_id == memo_id)
            )
            labels = [lb.name for lb in label_result.scalars().all()]

            message = _format_notification(memo, status_name, labels)

            try:
                quote = await get_unused_quote(memo.user_id, db)
                message = message + "\n\n" + quote
            except Exception:
                pass

            channel_result = await db.execute(
                select(MemoChannel).where(MemoChannel.memo_id == memo_id)
            )
            memo_channels = channel_result.scalars().all()
            channel_ids = [mc.channel_id for mc in memo_channels]

            notified = False
            if channel_ids:
                ch_result = await db.execute(
                    select(NotificationChannel).where(
                        NotificationChannel.id.in_(channel_ids),
                        NotificationChannel.is_enabled == True,
                    )
                )
                channels = ch_result.scalars().all()
                for ch in channels:
                    success = await send_notification(ch, message)
                    if success:
                        notified = True

            if notified:
                await _trim_notifications(memo.user_id, db)
                notif = SiteNotification(
                    user_id=memo.user_id,
                    memo_id=memo.id,
                    title=f"备忘提醒：{memo.title}",
                    summary=memo.content[:100] if memo.content else "",
                )
                db.add(notif)
                await db.commit()

        except Exception:
            await db.rollback()


async def process_overdue_auto_complete():
    async with async_session() as db:
        try:
            now = datetime.now()
            deadline = now - timedelta(hours=24)

            done_result = await db.execute(
                select(StatusTemplate.id).where(StatusTemplate.name == "已完成")
            )
            done_id = done_result.scalar()
            cancel_result = await db.execute(
                select(StatusTemplate.id).where(StatusTemplate.name == "已取消")
            )
            cancel_id = cancel_result.scalar()
            completed_ids = [x for x in [done_id, cancel_id] if x]

            if not done_id:
                return

            result = await db.execute(
                select(Memo).where(
                    Memo.is_deleted == False,
                    Memo.due_date < deadline,
                    ~Memo.status_id.in_(completed_ids) if completed_ids else True,
                ).limit(50)
            )
            overdue_memos = result.scalars().all()

            for memo in overdue_memos:
                memo.status_id = done_id
                await db.flush()
                await _notify_overdue_auto(memo.id, db)

            await db.commit()
        except Exception:
            await db.rollback()


async def _notify_overdue_auto(memo_id: int, db):
    try:
        memo_result = await db.execute(
            select(Memo).where(Memo.id == memo_id)
        )
        memo = memo_result.scalar_one_or_none()
        if not memo:
            return

        status_result = await db.execute(
            select(StatusTemplate).where(StatusTemplate.id == memo.status_id)
        )
        st = status_result.scalar_one_or_none()
        status_name = st.name if st else "已完成"

        label_result = await db.execute(
            select(LabelCategory).join(MemoLabel).where(MemoLabel.memo_id == memo_id)
        )
        labels = [lb.name for lb in label_result.scalars().all()]

        message = _format_overdue_notification(memo, status_name, labels)

        try:
            quote = await get_unused_quote(memo.user_id, db)
            message = message + "\n\n" + quote
        except Exception:
            pass

        channel_result = await db.execute(
            select(MemoChannel).where(MemoChannel.memo_id == memo_id)
        )
        memo_channels = channel_result.scalars().all()
        channel_ids = [mc.channel_id for mc in memo_channels]

        notified = False
        if channel_ids:
            ch_result = await db.execute(
                select(NotificationChannel).where(
                    NotificationChannel.id.in_(channel_ids),
                    NotificationChannel.is_enabled == True,
                )
            )
            channels = ch_result.scalars().all()
            for ch in channels:
                success = await send_notification(ch, message)
                if success:
                    notified = True

        if notified:
            await _trim_notifications(memo.user_id, db)
            notif = SiteNotification(
                user_id=memo.user_id,
                memo_id=memo.id,
                title=f"代办逾期自动处理：{memo.title}",
                summary=memo.content[:100] if memo.content else "",
            )
            db.add(notif)

    except Exception:
        pass


_scheduler_started = False


def start_scheduler():
    global _scheduler_started
    if _scheduler_started:
        return
    _scheduler_started = True
    scheduler.add_job(
        process_due_reminders,
        "interval",
        seconds=30,
        id="reminder_check",
        replace_existing=True,
    )
    scheduler.add_job(
        process_overdue_auto_complete,
        "interval",
        seconds=60,
        id="overdue_auto_complete",
        replace_existing=True,
    )
    scheduler.start()


def stop_scheduler():
    global _scheduler_started
    if scheduler.running:
        scheduler.shutdown(wait=False)
    _scheduler_started = False
