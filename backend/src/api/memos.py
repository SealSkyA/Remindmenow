from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, text, case
from typing import Optional

from ..database import get_db
from ..models.user import User
from ..models.memo import Memo, ReminderRule, MemoComment
from ..models.channel import MemoChannel, SiteNotification
from ..models.status import StatusTemplate
from ..models.label import MemoLabel
from ..api.deps import get_current_user
from ..core.exceptions import NotFound, AppException
from ..schemas.memo import MemoCreate, MemoUpdate, MemoListQuery, MemoStats, MemoCommentCreate, ReminderCreate, SnoozeRequest
from ..services.status_service import ensure_preset_statuses

router = APIRouter(prefix="/api/v1/memos", tags=["memos"])

async def get_memo_or_404(db: AsyncSession, memo_id: int, user_id: int) -> Memo:
    result = await db.execute(
        select(Memo).where(Memo.id == memo_id, Memo.user_id == user_id)
    )
    memo = result.scalar_one_or_none()
    if not memo:
        raise NotFound("备忘不存在或已被删除")
    return memo


@router.get("")
async def list_memos(
    status: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    trashed: bool = False,
    overdue: bool = False,
    today: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conditions = [Memo.user_id == user.id, Memo.is_deleted == trashed]

    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    done_name = await db.execute(
        select(StatusTemplate.id).where(StatusTemplate.user_id == user.id, StatusTemplate.name == "已完成")
    )
    done_id = done_name.scalar()
    cancel_name = await db.execute(
        select(StatusTemplate.id).where(StatusTemplate.user_id == user.id, StatusTemplate.name == "已取消")
    )
    cancel_id = cancel_name.scalar()
    completed_ids = [x for x in [done_id, cancel_id] if x]

    if overdue:
        conditions.append(Memo.due_date < today_start)
        if completed_ids:
            conditions.append(~Memo.status_id.in_(completed_ids))
    elif today == "todo":
        conditions.append(Memo.due_date >= today_start)
        conditions.append(Memo.due_date < today_end)
        if completed_ids:
            conditions.append(~Memo.status_id.in_(completed_ids))
    elif today == "due":
        conditions.append(Memo.due_date >= today_start)
        conditions.append(Memo.due_date < today_end)

    if status:
        stmt = select(StatusTemplate.id).where(
            StatusTemplate.user_id == user.id, StatusTemplate.name == status
        )
        status_result = await db.execute(stmt)
        status_id = status_result.scalar()
        if status_id:
            conditions.append(Memo.status_id == status_id)

    if keyword:
        conditions.append(
            or_(Memo.title.ilike(f"%{keyword}%"), Memo.content.ilike(f"%{keyword}%"))
        )

    count_q = select(func.count(Memo.id)).where(and_(*conditions))
    total = (await db.execute(count_q)).scalar()

    offset = (page - 1) * size
    order_col = Memo.deleted_at.desc() if trashed else Memo.due_date.asc()
    if completed_ids and not trashed:
        done_order = case((Memo.status_id.in_(completed_ids), 1), else_=0)
        completed_sort = case((Memo.status_id.in_(completed_ids), Memo.start_time), else_=None)
        active_sort = case((Memo.status_id.notin_(completed_ids), Memo.due_date), else_=None)
        q = (
            select(Memo)
            .where(and_(*conditions))
            .order_by(done_order, completed_sort.desc(), active_sort.asc())
            .offset(offset)
            .limit(size)
        )
    else:
        q = (
            select(Memo)
            .where(and_(*conditions))
            .order_by(order_col)
            .offset(offset)
            .limit(size)
        )
    result = await db.execute(q)
    memos = result.scalars().all()

    items = []
    memo_ids = [m.id for m in memos]
    all_labels: dict[int, list[dict]] = {}
    all_channels: dict[int, list[dict]] = {}
    all_statuses: dict[int, dict] = {}
    all_reminders: dict[int, list[dict]] = {}

    if memo_ids:
        from ..models.label import LabelCategory
        from ..models.channel import NotificationChannel

        label_rows = (await db.execute(
            select(MemoLabel, LabelCategory).join(LabelCategory, MemoLabel.label_id == LabelCategory.id)
            .where(MemoLabel.memo_id.in_(memo_ids))
        )).all()
        for ml, lc in label_rows:
            all_labels.setdefault(ml.memo_id, []).append({"id": lc.id, "name": lc.name, "color": lc.color})

        chan_rows = (await db.execute(
            select(MemoChannel, NotificationChannel).join(NotificationChannel, MemoChannel.channel_id == NotificationChannel.id)
            .where(MemoChannel.memo_id.in_(memo_ids))
        )).all()
        for mc, nc in chan_rows:
            all_channels.setdefault(mc.memo_id, []).append({"id": nc.id, "type": nc.type})

        status_rows = (await db.execute(
            select(StatusTemplate).where(StatusTemplate.id.in_([m.status_id for m in memos]))
        )).scalars().all()
        all_statuses = {st.id: {"id": st.id, "name": st.name, "color": st.color} for st in status_rows}

        reminder_rows = (await db.execute(
            select(ReminderRule).where(ReminderRule.memo_id.in_(memo_ids))
        )).scalars().all()
        for r in reminder_rows:
            all_reminders.setdefault(r.memo_id, []).append({
                "id": r.id,
                "remind_at": r.remind_at.isoformat() if r.remind_at else None,
                "is_enabled": r.is_enabled,
            })

    for m in memos:
        st = all_statuses.get(m.status_id)
        reminders = all_reminders.get(m.id, [])
        items.append({
            "id": m.id,
            "title": m.title,
            "content": m.content,
            "start_time": m.start_time.isoformat() if m.start_time else None,
            "due_date": m.due_date.isoformat() if m.due_date else None,
            "status": st or None,
            "status_id": m.status_id,
            "is_recurring": m.is_recurring,
            "recur_rule": m.recur_rule,
            "is_deleted": m.is_deleted,
            "deleted_at": m.deleted_at.isoformat() if m.deleted_at else None,
            "created_at": m.created_at.isoformat() if m.created_at else None,
            "reminders": reminders,
            "labels": all_labels.get(m.id, []),
            "channels": all_channels.get(m.id, []),
        })

    return {"total": total, "page": page, "size": size, "items": items}


@router.get("/statistics")
async def memo_statistics(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await ensure_preset_statuses(db, user.id)
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    base = [Memo.user_id == user.id, Memo.is_deleted == False]

    done_name = await db.execute(
        select(StatusTemplate.id).where(StatusTemplate.user_id == user.id, StatusTemplate.name == "已完成")
    )
    done_id = done_name.scalar()
    cancel_name = await db.execute(
        select(StatusTemplate.id).where(StatusTemplate.user_id == user.id, StatusTemplate.name == "已取消")
    )
    cancel_id = cancel_name.scalar()

    completed_ids = []
    if done_id:
        completed_ids.append(done_id)
    if cancel_id:
        completed_ids.append(cancel_id)

    today_not_done = base + [
        Memo.due_date >= today_start, Memo.due_date < today_end,
        ~Memo.status_id.in_(completed_ids) if completed_ids else True,
    ]
    today_total = (await db.execute(select(func.count(Memo.id)).where(and_(*today_not_done)))).scalar()

    today_due_cond = base + [Memo.due_date >= today_start, Memo.due_date < today_end]
    today_due = (await db.execute(select(func.count(Memo.id)).where(and_(*today_due_cond)))).scalar()

    overdue_cond = base + [
        Memo.due_date < today_start,
        ~Memo.status_id.in_(completed_ids) if completed_ids else True,
    ]
    overdue = (await db.execute(select(func.count(Memo.id)).where(and_(*overdue_cond)))).scalar()

    return MemoStats(today_total=today_total, today_due=today_due, overdue=overdue)


@router.post("")
async def create_memo(
    req: MemoCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await ensure_preset_statuses(db, user.id)
    memo = Memo(
        user_id=user.id,
        title=req.title,
        content=req.content,
        start_time=req.start_time,
        due_date=req.due_date,
        status_id=req.status_id,
        is_recurring=req.is_recurring,
        recur_rule=req.recur_config,
    )
    db.add(memo)
    await db.flush()

    for rt in req.reminder_times:
        db.add(ReminderRule(memo_id=memo.id, remind_at=rt))
    for cid in req.channel_ids:
        db.add(MemoChannel(memo_id=memo.id, channel_id=cid))
    for lid in req.label_ids:
        db.add(MemoLabel(memo_id=memo.id, label_id=lid))

    return {"id": memo.id, "message": "备忘创建成功"}


@router.get("/{memo_id}")
async def get_memo(
    memo_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    memo = await get_memo_or_404(db, memo_id, user.id)
    status_result = await db.execute(select(StatusTemplate).where(StatusTemplate.id == memo.status_id))
    st = status_result.scalar_one()
    labels_result = await db.execute(select(MemoLabel).where(MemoLabel.memo_id == memo.id))
    label_rows = labels_result.scalars().all()
    label_ids = [ml.label_id for ml in label_rows]
    channel_result = await db.execute(select(MemoChannel).where(MemoChannel.memo_id == memo.id))
    channel_rows = channel_result.scalars().all()
    channel_ids = [mc.channel_id for mc in channel_rows]

    labels_list = []
    if label_ids:
        from ..models.label import LabelCategory
        lc_result = await db.execute(
            select(LabelCategory).where(LabelCategory.id.in_(label_ids))
        )
        labels_list = [{"id": lc.id, "name": lc.name, "color": lc.color} for lc in lc_result.scalars().all()]

    channels_list = []
    if channel_ids:
        from ..models.channel import NotificationChannel
        nc_result = await db.execute(
            select(NotificationChannel).where(NotificationChannel.id.in_(channel_ids))
        )
        channels_list = [{"id": nc.id, "type": nc.type} for nc in nc_result.scalars().all()]
    reminder_result = await db.execute(
        select(ReminderRule).where(ReminderRule.memo_id == memo.id)
    )
    reminders = reminder_result.scalars().all()
    comment_result = await db.execute(
        select(MemoComment).where(MemoComment.memo_id == memo.id).order_by(MemoComment.created_at.asc())
    )
    comments = comment_result.scalars().all()

    return {
        "id": memo.id,
        "title": memo.title,
        "content": memo.content,
        "start_time": memo.start_time.isoformat() if memo.start_time else None,
        "due_date": memo.due_date.isoformat() if memo.due_date else None,
        "status": {"id": st.id, "name": st.name, "color": st.color},
        "status_id": memo.status_id,
        "is_recurring": memo.is_recurring,
        "recur_rule": memo.recur_rule,
        "is_deleted": memo.is_deleted,
        "created_at": memo.created_at.isoformat() if memo.created_at else None,
        "updated_at": memo.updated_at.isoformat() if memo.updated_at else None,
        "reminders": [{"id": r.id, "remind_at": r.remind_at.isoformat() if r.remind_at else None, "is_enabled": r.is_enabled, "snoozed_until": r.snoozed_until.isoformat() if r.snoozed_until else None} for r in reminders],
        "labels": labels_list,
        "channels": channels_list,
        "comments": [{"id": c.id, "content": c.content, "created_at": c.created_at.isoformat() if c.created_at else None} for c in comments],
    }


@router.put("/{memo_id}")
async def update_memo(
    memo_id: int,
    req: MemoUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    memo = await get_memo_or_404(db, memo_id, user.id)
    update_data = req.model_dump(exclude_unset=True)
    reminder_times = update_data.pop("reminder_times", None)
    channel_ids = update_data.pop("channel_ids", None)
    label_ids = update_data.pop("label_ids", None)

    for key, val in update_data.items():
        setattr(memo, key, val)

    if reminder_times is not None:
        await db.execute(text("DELETE FROM reminder_rules WHERE memo_id = :mid"), {"mid": memo.id})
        for rt in reminder_times:
            db.add(ReminderRule(memo_id=memo.id, remind_at=rt))
    if channel_ids is not None:
        await db.execute(text("DELETE FROM memo_channels WHERE memo_id = :mid"), {"mid": memo.id})
        for cid in channel_ids:
            db.add(MemoChannel(memo_id=memo.id, channel_id=cid))
    if label_ids is not None:
        await db.execute(text("DELETE FROM memo_labels WHERE memo_id = :mid"), {"mid": memo.id})
        for lid in label_ids:
            db.add(MemoLabel(memo_id=memo.id, label_id=lid))

    return {"message": "备忘更新成功"}


@router.delete("/{memo_id}")
async def delete_memo(
    memo_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    memo = await get_memo_or_404(db, memo_id, user.id)
    memo.is_deleted = True
    memo.deleted_at = datetime.now(timezone.utc)
    return {"message": "备忘已移入回收站"}


@router.post("/{memo_id}/restore")
async def restore_memo(
    memo_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Memo).where(Memo.id == memo_id, Memo.user_id == user.id, Memo.is_deleted == True)
    )
    memo = result.scalar_one_or_none()
    if not memo:
        raise NotFound("备忘不存在或不在回收站")
    memo.is_deleted = False
    memo.deleted_at = None
    return {"message": "备忘已恢复"}


@router.post("/{memo_id}/comments")
async def add_comment(
    memo_id: int,
    req: MemoCommentCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    memo = await get_memo_or_404(db, memo_id, user.id)
    comment = MemoComment(memo_id=memo.id, content=req.content)
    db.add(comment)
    return {"id": comment.id, "message": "备注添加成功"}
