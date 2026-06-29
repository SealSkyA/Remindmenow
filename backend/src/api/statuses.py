from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..database import get_db
from ..models.user import User
from ..models.status import StatusTemplate
from ..api.deps import get_current_user
from ..core.exceptions import NotFound, Conflict, AppException
from ..schemas.config import StatusCreate, StatusUpdate

router = APIRouter(prefix="/api/v1/statuses", tags=["statuses"])


@router.get("")
async def list_statuses(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from ..services.status_service import ensure_preset_statuses
    await ensure_preset_statuses(db, user.id)
    result = await db.execute(
        select(StatusTemplate).where(StatusTemplate.user_id == user.id).order_by(StatusTemplate.sort_order)
    )
    statuses = result.scalars().all()
    return {
        "items": [
            {"id": s.id, "name": s.name, "color": s.color, "is_preset": s.is_preset, "sort_order": s.sort_order}
            for s in statuses
        ]
    }


@router.post("")
async def create_status(
    req: StatusCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    existing = await db.execute(
        select(StatusTemplate).where(
            StatusTemplate.user_id == user.id, StatusTemplate.name == req.name
        )
    )
    if existing.scalar_one_or_none():
        raise Conflict("该状态名称已存在")
    max_order = await db.execute(
        select(StatusTemplate.sort_order).where(StatusTemplate.user_id == user.id).order_by(StatusTemplate.sort_order.desc()).limit(1)
    )
    max_val = max_order.scalar() or 0
    status = StatusTemplate(
        user_id=user.id, name=req.name, color=req.color, sort_order=max_val + 1
    )
    db.add(status)
    await db.flush()
    return {"id": status.id, "message": "状态创建成功"}


@router.put("/{status_id}")
async def update_status(
    status_id: int,
    req: StatusUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(StatusTemplate).where(
            StatusTemplate.id == status_id, StatusTemplate.user_id == user.id
        )
    )
    status = result.scalar_one_or_none()
    if not status:
        raise NotFound("状态不存在")
    if status.is_preset:
        raise AppException("VALIDATION_ERROR", "预设状态不可编辑")
    if req.name is not None:
        dup = await db.execute(
            select(StatusTemplate).where(
                StatusTemplate.user_id == user.id,
                StatusTemplate.name == req.name,
                StatusTemplate.id != status_id,
            )
        )
        if dup.scalar_one_or_none():
            raise Conflict("该状态名称已存在")
        status.name = req.name
    if req.color is not None:
        status.color = req.color
    return {"message": "状态更新成功"}


@router.delete("/{status_id}")
async def delete_status(
    status_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(StatusTemplate).where(
            StatusTemplate.id == status_id, StatusTemplate.user_id == user.id
        )
    )
    status = result.scalar_one_or_none()
    if not status:
        raise NotFound("状态不存在")
    if status.is_preset:
        raise AppException("VALIDATION_ERROR", "预设状态不可删除")

    default = await db.execute(
        select(StatusTemplate).where(
            StatusTemplate.user_id == user.id, StatusTemplate.name == "待办"
        )
    )
    default_status = default.scalar_one_or_none()
    default_id = default_status.id if default_status else None

    if default_id:
        from sqlalchemy import update, text as sa_text
        await db.execute(sa_text("UPDATE memos SET status_id = :sid WHERE status_id = :oid"), {"sid": default_id, "oid": status_id})

    await db.delete(status)
    return {"message": "状态已删除，相关备忘已转为待办"}
