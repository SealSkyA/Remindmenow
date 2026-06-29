from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..database import get_db
from ..models.user import User
from ..models.channel import SiteNotification
from ..models.label import DndSetting
from ..api.deps import get_current_user
from ..core.security import hash_password, verify_password
from ..core.exceptions import AppException
from ..schemas.auth import UserInfo, UpdateUserRequest, ChangePasswordRequest, ForceChangePasswordRequest
from ..schemas.config import DndSettingRequest

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me", response_model=UserInfo)
async def get_me(user: User = Depends(get_current_user)):
    return user


@router.put("/me")
async def update_me(
    req: UpdateUserRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if req.nickname is not None:
        user.nickname = req.nickname
    return {"message": "个人信息更新成功"}


@router.put("/me/password")
async def change_password(
    req: ChangePasswordRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not verify_password(req.old_password, user.password_hash):
        raise AppException("INVALID_CREDENTIALS", "原密码错误", 401)
    if len(req.new_password) < 6:
        raise AppException("VALIDATION_ERROR", "新密码长度不能少于6位")
    user.password_hash = hash_password(req.new_password)
    user.force_password_change = False
    return {"message": "密码修改成功"}


@router.put("/me/force-change-password")
async def force_change_password(
    req: ForceChangePasswordRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not user.force_password_change:
        raise AppException("FORBIDDEN", "当前无需强制修改密码", 403)
    user.password_hash = hash_password(req.new_password)
    user.force_password_change = False
    return {"message": "密码修改成功，将跳转至首页"}


@router.get("/me/notifications")
async def get_notifications(
    page: int = 1, size: int = 20,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from sqlalchemy import func
    offset = (page - 1) * size
    total = (await db.execute(
        select(func.count(SiteNotification.id)).where(SiteNotification.user_id == user.id)
    )).scalar()
    result = await db.execute(
        select(SiteNotification)
        .where(SiteNotification.user_id == user.id)
        .order_by(SiteNotification.created_at.desc())
        .offset(offset).limit(size)
    )
    notifications = result.scalars().all()
    unread = (await db.execute(
        select(func.count(SiteNotification.id)).where(
            SiteNotification.user_id == user.id, SiteNotification.is_read == False
        )
    )).scalar()

    return {
        "total": total, "unread": unread, "page": page, "size": size,
        "items": [
            {
                "id": n.id, "memo_id": n.memo_id, "title": n.title,
                "summary": n.summary, "is_read": n.is_read,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in notifications
        ],
    }


@router.patch("/me/notifications/{notif_id}/read")
async def mark_notification_read(
    notif_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(SiteNotification).where(
            SiteNotification.id == notif_id, SiteNotification.user_id == user.id
        )
    )
    notif = result.scalar_one_or_none()
    if notif:
        notif.is_read = True
    return {"message": "已标记为已读"}


@router.delete("/me/notifications")
async def clear_notifications(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from sqlalchemy import delete as sa_delete
    await db.execute(
        sa_delete(SiteNotification).where(SiteNotification.user_id == user.id)
    )
    return {"message": "已清空全部通知"}


@router.patch("/me/dnd")
async def set_dnd(
    req: DndSettingRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(DndSetting).where(DndSetting.user_id == user.id)
    )
    dnd = result.scalar_one_or_none()
    if dnd:
        dnd.is_enabled = req.is_enabled
        dnd.start_time = req.start_time
        dnd.end_time = req.end_time
    else:
        dnd = DndSetting(
            user_id=user.id, is_enabled=req.is_enabled,
            start_time=req.start_time, end_time=req.end_time,
        )
        db.add(dnd)
    return {"message": "免打扰设置已更新"}


@router.get("/me/dnd")
async def get_dnd(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(DndSetting).where(DndSetting.user_id == user.id)
    )
    dnd = result.scalar_one_or_none()
    if not dnd:
        return {"is_enabled": False, "start_time": None, "end_time": None}
    return {"is_enabled": dnd.is_enabled, "start_time": dnd.start_time, "end_time": dnd.end_time}
