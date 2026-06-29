from datetime import datetime
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_

from ..database import get_db
from ..models.user import User
from ..api.deps import get_current_user
from ..core.exceptions import AppException, NotFound
from ..core.security import hash_password

router = APIRouter(prefix="/api/v1/admin/users", tags=["admin-users"])


def require_admin(user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise AppException("FORBIDDEN", "权限不足，仅管理员可操作", 403)
    return user


class SetExpiryRequest(BaseModel):
    expires_at: str | None = None


@router.get("")
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: str = "",
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    conds = [User.role != "admin"]
    if keyword:
        conds.append(or_(
            User.email.ilike(f"%{keyword}%"),
            User.phone.ilike(f"%{keyword}%"),
            User.nickname.ilike(f"%{keyword}%"),
        ))

    count_q = select(func.count(User.id)).where(and_(*conds))
    total = (await db.execute(count_q)).scalar()

    offset = (page - 1) * size
    q = select(User).where(and_(*conds)).order_by(User.created_at.desc()).offset(offset).limit(size)
    result = await db.execute(q)
    users = result.scalars().all()

    items = []
    for u in users:
        items.append({
            "id": u.id,
            "email": u.email,
            "phone": u.phone,
            "nickname": u.nickname,
            "is_active": u.is_active,
            "expires_at": u.expires_at.isoformat() if u.expires_at else None,
            "role": u.role,
            "force_password_change": u.force_password_change,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        })

    return {"total": total, "page": page, "size": size, "items": items}


@router.put("/{user_id}/activate")
async def activate_user(
    user_id: int,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    u = result.scalar_one_or_none()
    if not u:
        raise NotFound("用户不存在")
    u.is_active = True
    await db.commit()
    return {"message": "用户已激活"}


@router.put("/{user_id}/deactivate")
async def deactivate_user(
    user_id: int,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    u = result.scalar_one_or_none()
    if not u:
        raise NotFound("用户不存在")
    if u.role == "admin":
        raise AppException("FORBIDDEN", "不能禁用管理员账号", 403)
    u.is_active = False
    await db.commit()
    return {"message": "用户已禁用"}


@router.put("/{user_id}/expiry")
async def set_user_expiry(
    user_id: int,
    req: SetExpiryRequest,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    u = result.scalar_one_or_none()
    if not u:
        raise NotFound("用户不存在")
    u.expires_at = datetime.fromisoformat(req.expires_at) if req.expires_at else None
    await db.commit()
    return {"message": "到期时间已更新"}


@router.put("/{user_id}/reset-password")
async def reset_user_password(
    user_id: int,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    u = result.scalar_one_or_none()
    if not u:
        raise NotFound("用户不存在")
    if u.role == "admin":
        raise AppException("FORBIDDEN", "不能重置管理员密码", 403)
    u.password_hash = hash_password("123456")
    u.force_password_change = True
    await db.commit()
    return {"message": "密码已重置为 123456"}

