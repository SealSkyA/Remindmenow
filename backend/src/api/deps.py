from fastapi import Depends, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..database import get_db
from ..core.security import decode_token
from ..core.exceptions import Unauthorized, TokenExpired
from ..models.user import User

security = HTTPBearer(auto_error=False)

async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not credentials:
        raise Unauthorized()
    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise TokenExpired()
    user_id = payload.get("sub")
    if not user_id:
        raise TokenExpired()
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if not user:
        raise Unauthorized()
    return user
