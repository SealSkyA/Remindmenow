from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..database import get_db
from ..models.user import User
from ..models.label import LabelCategory, MemoLabel
from ..api.deps import get_current_user
from ..core.exceptions import NotFound, Conflict
from ..schemas.config import LabelCreate, LabelUpdate

router = APIRouter(prefix="/api/v1/labels", tags=["labels"])


@router.get("")
async def list_labels(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(LabelCategory).where(LabelCategory.user_id == user.id)
    )
    labels = result.scalars().all()
    return {
        "items": [{"id": l.id, "name": l.name, "color": l.color} for l in labels]
    }


@router.post("")
async def create_label(
    req: LabelCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    existing = await db.execute(
        select(LabelCategory).where(
            LabelCategory.user_id == user.id, LabelCategory.name == req.name
        )
    )
    if existing.scalar_one_or_none():
        raise Conflict("该标签名称已存在")
    label = LabelCategory(user_id=user.id, name=req.name, color=req.color)
    db.add(label)
    await db.flush()
    return {"id": label.id, "message": "标签创建成功"}


@router.put("/{label_id}")
async def update_label(
    label_id: int,
    req: LabelUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(LabelCategory).where(
            LabelCategory.id == label_id, LabelCategory.user_id == user.id
        )
    )
    label = result.scalar_one_or_none()
    if not label:
        raise NotFound("标签不存在")
    if req.name is not None:
        label.name = req.name
    if req.color is not None:
        label.color = req.color
    return {"message": "标签更新成功"}


@router.delete("/{label_id}")
async def delete_label(
    label_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(LabelCategory).where(
            LabelCategory.id == label_id, LabelCategory.user_id == user.id
        )
    )
    label = result.scalar_one_or_none()
    if not label:
        raise NotFound("标签不存在")
    from sqlalchemy import text
    await db.execute(text("DELETE FROM memo_labels WHERE label_id = :lid"), {"lid": label_id})
    await db.delete(label)
    return {"message": "标签已删除"}
