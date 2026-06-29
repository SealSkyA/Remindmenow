import json
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from cryptography.fernet import Fernet
import httpx

from ..database import get_db
from ..models.user import User
from ..models.channel import NotificationChannel, MemoChannel
from ..services.quotes import get_unused_quote
from ..api.deps import get_current_user
from ..core.exceptions import NotFound, AppException
from ..schemas.config import ChannelCreate, ChannelUpdate
from ..config import get_settings

router = APIRouter(prefix="/api/v1/channels", tags=["channels"])
settings = get_settings()


def get_cipher() -> Fernet:
    key = settings.ENCRYPTION_KEY.encode()
    if len(key) < 44:
        from base64 import urlsafe_b64encode
        from hashlib import sha256
        key = urlsafe_b64encode(sha256(key).digest())
    return Fernet(key)


@router.get("")
async def list_channels(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(NotificationChannel).where(NotificationChannel.user_id == user.id)
    )
    channels = result.scalars().all()
    cipher = get_cipher()
    items = []
    for c in channels:
        config_data = {}
        try:
            config_data = json.loads(cipher.decrypt(c.config.encode()).decode())
            if c.type == "wecom":
                config_data = {"corpid": config_data.get("corpid",""), "agentid": config_data.get("agentid","")}
            elif c.type == "dingtalk":
                config_data = {"name": config_data.get("name","")}
            elif c.type == "wecom_bot":
                config_data = {"name": config_data.get("name","")}
            elif c.type == "email":
                config_data = {
                    "email_from": config_data.get("email_from",""),
                    "email_to": config_data.get("email_to",""),
                    "smtp_host": config_data.get("smtp_host",""),
                    "smtp_port": config_data.get("smtp_port",""),
                }
            elif c.type == "bark":
                config_data = {
                    "bark_url": config_data.get("bark_url",""),
                }
            elif c.type == "pushplus":
                token = config_data.get("token","")
                config_data = {
                    "token": token[:8] + "***" if len(token) > 8 else "***",
                }
            if "email_auth_code" in config_data:
                config_data["email_auth_code"] = "***"
            if "password" in config_data:
                config_data = {k: "***" if k == "password" else v for k, v in config_data.items()}
            if "secret" in config_data:
                config_data["secret"] = "***"
            if "webhook" in config_data:
                config_data["webhook"] = config_data["webhook"][:30] + "***"
        except Exception:
            config_data = {}
        items.append({
            "id": c.id,
            "type": c.type,
            "config": config_data,
            "is_enabled": c.is_enabled,
            "is_verified": c.is_verified,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        })
    return {"items": items}


@router.post("")
async def create_channel(
    req: ChannelCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if req.type not in ("wecom", "email", "dingtalk", "wecom_bot", "bark", "pushplus"):
        raise AppException("VALIDATION_ERROR", "不支持的通知通道类型")
    cipher = get_cipher()
    encrypted = cipher.encrypt(json.dumps(req.config).encode()).decode()
    channel = NotificationChannel(
        user_id=user.id, type=req.type, config=encrypted
    )
    db.add(channel)
    await db.flush()
    return {"id": channel.id, "message": "通知通道创建成功"}


@router.put("/{channel_id}")
async def update_channel(
    channel_id: int,
    req: ChannelUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(NotificationChannel).where(
            NotificationChannel.id == channel_id, NotificationChannel.user_id == user.id
        )
    )
    channel = result.scalar_one_or_none()
    if not channel:
        raise NotFound("通知通道不存在")
    if req.config is not None:
        cipher = get_cipher()
        channel.config = cipher.encrypt(json.dumps(req.config).encode()).decode()
    if req.is_enabled is not None:
        channel.is_enabled = req.is_enabled
    return {"message": "通知通道更新成功"}


@router.delete("/{channel_id}")
async def delete_channel(
    channel_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(NotificationChannel).where(
            NotificationChannel.id == channel_id, NotificationChannel.user_id == user.id
        )
    )
    channel = result.scalar_one_or_none()
    if not channel:
        raise NotFound("通知通道不存在")
    await db.execute(text("DELETE FROM memo_channels WHERE channel_id = :cid"), {"cid": channel_id})
    await db.delete(channel)
    return {"message": "通知通道已删除"}


@router.post("/{channel_id}/verify")
async def verify_channel(
    channel_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(NotificationChannel).where(
            NotificationChannel.id == channel_id, NotificationChannel.user_id == user.id
        )
    )
    channel = result.scalar_one_or_none()
    if not channel:
        raise NotFound("通知通道不存在")

    cipher = get_cipher()
    config_data = json.loads(cipher.decrypt(channel.config.encode()).decode())

    try:
        quote = await get_unused_quote(user.id, db)
    except Exception:
        quote = ""
    test_msg = f"[即刻提醒] 这是一条测试消息，你的{{channel_name}}通知通道配置成功！"
    if quote:
        test_msg += f"\n\n{quote}"

    try:
        if channel.type == "wecom":
            corpid = config_data.get("corpid", "")
            secret = config_data.get("secret", "")
            agentid = config_data.get("agentid", "")
            async with httpx.AsyncClient(timeout=10) as client:
                token_resp = await client.get(
                    f"{settings.WECOM_API_BASE}/cgi-bin/gettoken",
                    params={"corpid": corpid, "corpsecret": secret},
                )
                token_data = token_resp.json()
                if token_data.get("errcode") != 0:
                    raise Exception(token_data.get("errmsg", "获取access_token失败"))

                access_token = token_data["access_token"]
                send_resp = await client.post(
                    f"{settings.WECOM_API_BASE}/cgi-bin/message/send",
                    params={"access_token": access_token},
                    json={
                        "touser": "@all",
                        "msgtype": "text",
                        "agentid": int(agentid),
                        "text": {"content": test_msg.format(channel_name="企业微信")},
                    },
                )
                if send_resp.json().get("errcode") != 0:
                    raise Exception(send_resp.json().get("errmsg", "消息发送失败"))

        elif channel.type == "dingtalk":
            webhook = config_data.get("webhook", "")
            secret = config_data.get("secret", "")
            async with httpx.AsyncClient(timeout=10) as client:
                payload = {"msgtype": "text", "text": {"content": test_msg.format(channel_name="钉钉")}}
                url = webhook
                if secret:
                    import time, hmac, hashlib, base64
                    timestamp = str(round(time.time() * 1000))
                    sign_str = f"{timestamp}\n{secret}"
                    sign = base64.b64encode(
                        hmac.new(secret.encode(), sign_str.encode(), hashlib.sha256).digest()
                    ).decode()
                    url = f"{webhook}&timestamp={timestamp}&sign={sign}"
                resp = await client.post(url, json=payload)
                if resp.json().get("errcode") != 0:
                    raise Exception(resp.json().get("errmsg", "消息发送失败"))

        elif channel.type == "wecom_bot":
            webhook = config_data.get("webhook", "")
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(webhook, json={
                    "msgtype": "text",
                    "text": {"content": test_msg.format(channel_name="企业微信机器人"), "mentioned_list": ["@all"]},
                })
                if resp.json().get("errcode") != 0:
                    raise Exception(resp.json().get("errmsg", "消息发送失败"))

        elif channel.type == "email":
            from ..services.notification_service import _send_email
            success = await _send_email(
                smtp_host=config_data.get("smtp_host", "smtp.qq.com"),
                smtp_port=int(config_data.get("smtp_port", 587)),
                email_from=config_data.get("email_from", ""),
                email_auth_code=config_data.get("email_auth_code", ""),
                email_to=config_data.get("email_to", ""),
                message=test_msg.format(channel_name="邮件"),
            )
            if not success:
                raise Exception("邮件发送失败，请检查 SMTP 配置")

        elif channel.type == "bark":
            from ..services.notification_service import _send_bark
            success = await _send_bark(
                bark_url=config_data.get("bark_url", ""),
                message=test_msg.format(channel_name="Bark"),
            )
            if not success:
                raise Exception("Bark 推送失败，请检查链接是否正确")

        elif channel.type == "pushplus":
            from ..services.notification_service import _send_pushplus
            success = await _send_pushplus(
                token=config_data.get("token", ""),
                message=test_msg.format(channel_name="PushPlus"),
            )
            if not success:
                raise Exception("PushPlus 推送失败，请检查 Token 是否正确")

        channel.is_verified = True
        return {"message": "通知通道验证成功"}
    except Exception as e:
        raise AppException("CHANNEL_VERIFY_FAILED", f"配置验证失败: {str(e)}")
