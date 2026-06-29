import hashlib
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from ..database import get_db
from ..models.user import User
from ..models.label import RefreshToken
from ..core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from ..core.exceptions import Conflict, Unauthorized, AppException
from ..schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from ..api.deps import get_current_user

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

@router.post("/register", response_model=TokenResponse)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    if not req.email and not req.phone:
        raise AppException("VALIDATION_ERROR", "请填写邮箱或手机号")
    if req.email:
        result = await db.execute(select(User).where(User.email == req.email))
        if result.scalar_one_or_none():
            raise Conflict("该邮箱已被注册")
    if req.phone:
        result = await db.execute(select(User).where(User.phone == req.phone))
        if result.scalar_one_or_none():
            raise Conflict("该手机号已被注册")

    user = User(
        email=req.email,
        phone=req.phone,
        password_hash=hash_password(req.password),
        nickname=req.nickname or req.email or req.phone,
    )
    db.add(user)
    await db.flush()

    from ..services.status_service import create_preset_statuses
    await create_preset_statuses(db, user.id)

    access = create_access_token({"sub": str(user.id)})
    refresh = create_refresh_token({"sub": str(user.id)})
    rt = RefreshToken(
        user_id=user.id,
        token_hash=hashlib.sha256(refresh.encode()).hexdigest(),
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db.add(rt)
    return TokenResponse(access_token=access, refresh_token=refresh)


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    return await _do_login(req.account, req.password, db)


@router.post("/login-form")
async def login_form(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    form = await request.form()
    account = form.get("username", "")
    password = form.get("password", "")
    if account and password:
        try:
            await _do_login(account, password, db)
        except Exception:
            pass
    return HTMLResponse("<html><body><script>window.close()</script></body></html>")


async def _do_login(account: str, password: str, db: AsyncSession) -> TokenResponse:
    result = await db.execute(
        select(User).where((User.email == account) | (User.phone == account))
    )
    user = result.scalar_one_or_none()
    if not user or not verify_password(password, user.password_hash):
        raise AppException("INVALID_CREDENTIALS", "账号或密码错误，请重试", 401)

    if user.locked_until and user.locked_until > datetime.now(timezone.utc):
        raise AppException("ACCOUNT_LOCKED", "账号已被锁定，请15分钟后重试", 429)

    if user.role != "admin":
        if not user.is_active:
            raise AppException("NOT_ACTIVATED", "正在授权，请稍等......", 403)
        if user.expires_at and user.expires_at < datetime.now():
            raise AppException("ACCOUNT_EXPIRED", "账号已过期，请联系管理员续期", 403)

    if user.login_fail_count >= 5:
        user.login_fail_count = 0
        user.locked_until = None

    access = create_access_token({"sub": str(user.id)})
    refresh = create_refresh_token({"sub": str(user.id)})
    rt = RefreshToken(
        user_id=user.id,
        token_hash=hashlib.sha256(refresh.encode()).hexdigest(),
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db.add(rt)
    return TokenResponse(access_token=access, refresh_token=refresh, force_password_change=user.force_password_change)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(refresh_token: str, db: AsyncSession = Depends(get_db)):
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise Unauthorized()
    user_id = payload.get("sub")
    th = hashlib.sha256(refresh_token.encode()).hexdigest()
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == th, RefreshToken.user_id == int(user_id))
    )
    rt = result.scalar_one_or_none()
    if not rt:
        raise Unauthorized()
    if rt.expires_at < datetime.now(timezone.utc):
        await db.delete(rt)
        raise Unauthorized()
    await db.delete(rt)

    access = create_access_token({"sub": str(user_id)})
    new_refresh = create_refresh_token({"sub": str(user_id)})
    new_rt = RefreshToken(
        user_id=int(user_id),
        token_hash=hashlib.sha256(new_refresh.encode()).hexdigest(),
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db.add(new_rt)
    return TokenResponse(access_token=access, refresh_token=new_refresh)


@router.post("/logout")
async def logout(user: User = Depends(get_current_user)):
    return {"message": "已退出登录"}
