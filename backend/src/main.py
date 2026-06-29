import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text, select

from .config import get_settings
from .database import engine, Base
from .api import auth, memos, calendar, reminders, channels, statuses, labels, users, admin
from .services.reminder_scheduler import start_scheduler, stop_scheduler

settings = get_settings()

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        try:
            await conn.run_sync(lambda c: c.execute(text("ALTER TABLE memos ADD COLUMN start_time DATETIME")))
        except Exception:
            pass
        try:
            await conn.run_sync(lambda c: c.execute(text("ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 0")))
        except Exception:
            pass
        try:
            await conn.run_sync(lambda c: c.execute(text("ALTER TABLE users ADD COLUMN expires_at DATETIME")))
        except Exception:
            pass
        try:
            await conn.run_sync(lambda c: c.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'user'")))
        except Exception:
            pass
        try:
            await conn.run_sync(lambda c: c.execute(text("ALTER TABLE users ADD COLUMN force_password_change INTEGER DEFAULT 0")))
        except Exception:
            pass
        try:
            await conn.run_sync(lambda c: c.execute(text("CREATE INDEX ix_memo_channels_memo_id ON memo_channels (memo_id)")))
        except Exception:
            pass
        try:
            await conn.run_sync(lambda c: c.execute(text("CREATE INDEX ix_memo_channels_channel_id ON memo_channels (channel_id)")))
        except Exception:
            pass
        try:
            await conn.run_sync(lambda c: c.execute(text("CREATE INDEX ix_notification_channels_user_id ON notification_channels (user_id)")))
        except Exception:
            pass
        try:
            await conn.run_sync(lambda c: c.execute(text("CREATE INDEX ix_site_notifications_memo_id ON site_notifications (memo_id)")))
        except Exception:
            pass
    await _seed_admin()
    start_scheduler()
    yield
    stop_scheduler()
    await engine.dispose()


async def _seed_admin():
    from .models.user import User
    from .core.security import hash_password
    from .database import async_session
    async with async_session() as db:
        result = await db.execute(select(User).where(User.email == "admin"))
        if not result.scalar_one_or_none():
            db.add(User(
                email="admin",
                password_hash=hash_password("100Trust!@"),
                nickname="超级管理员",
                is_active=True,
                role="admin",
            ))
            await db.commit()


app = FastAPI(
    title="即刻提醒 API",
    description="个人效率工具 - 备忘管理、日历展示、定时提醒、多渠道通知",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    from .core.exceptions import AppException
    if isinstance(exc, AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.detail["message"] if isinstance(exc.detail, dict) else str(exc.detail)},
        )
    return JSONResponse(
        status_code=500,
        content={"code": "INTERNAL_ERROR", "message": "服务器内部错误"},
    )


app.include_router(auth.router)
app.include_router(memos.router)
app.include_router(calendar.router)
app.include_router(reminders.router)
app.include_router(channels.router)
app.include_router(statuses.router)
app.include_router(labels.router)
app.include_router(users.router)
app.include_router(admin.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


if os.path.isdir(FRONTEND_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIR, "assets")), name="assets")
    favicon_path = os.path.join(FRONTEND_DIR, "vite.svg")
    if os.path.isfile(favicon_path):
        app.mount("/vite.svg", StaticFiles(directory=FRONTEND_DIR), name="favicon")

    @app.get("/{full_path:path}", response_class=HTMLResponse)
    async def spa_fallback(full_path: str):
        index_path = os.path.join(FRONTEND_DIR, "index.html")
        if os.path.isfile(index_path):
            return FileResponse(index_path)
        return HTMLResponse("<h1>前端文件未找到，请先构建前端</h1>", status_code=404)
