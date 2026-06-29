import json
import time
import hmac
import hashlib
import base64
import asyncio
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
import httpx
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..api.channels import get_cipher
from ..models.channel import NotificationChannel

settings = get_settings()


async def send_notification(
    channel: NotificationChannel,
    message: str,
    db: Optional[AsyncSession] = None,
) -> bool:
    cipher = get_cipher()
    try:
        config_data = json.loads(cipher.decrypt(channel.config.encode()).decode())
    except Exception:
        return False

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
                    return False
                access_token = token_data["access_token"]
                send_resp = await client.post(
                    f"{settings.WECOM_API_BASE}/cgi-bin/message/send",
                    params={"access_token": access_token},
                    json={
                        "touser": "@all",
                        "msgtype": "text",
                        "agentid": int(agentid),
                        "text": {"content": message},
                    },
                )
                return send_resp.json().get("errcode") == 0

        elif channel.type == "dingtalk":
            webhook = config_data.get("webhook", "")
            secret = config_data.get("secret", "")
            async with httpx.AsyncClient(timeout=10) as client:
                payload = {"msgtype": "text", "text": {"content": message}}
                url = webhook
                if secret:
                    timestamp = str(round(time.time() * 1000))
                    sign_str = f"{timestamp}\n{secret}"
                    sign = base64.b64encode(
                        hmac.new(secret.encode(), sign_str.encode(), hashlib.sha256).digest()
                    ).decode()
                    url = f"{webhook}&timestamp={timestamp}&sign={sign}"
                resp = await client.post(url, json=payload)
                return resp.json().get("errcode") == 0

        elif channel.type == "wecom_bot":
            webhook = config_data.get("webhook", "")
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(webhook, json={
                    "msgtype": "text",
                    "text": {"content": message, "mentioned_list": ["@all"]},
                })
                return resp.json().get("errcode") == 0

        elif channel.type == "email":
            return await _send_email(
                smtp_host=config_data.get("smtp_host", "smtp.qq.com"),
                smtp_port=int(config_data.get("smtp_port", 587)),
                email_from=config_data.get("email_from", ""),
                email_auth_code=config_data.get("email_auth_code", ""),
                email_to=config_data.get("email_to", ""),
                message=message,
            )

        elif channel.type == "bark":
            return await _send_bark(
                bark_url=config_data.get("bark_url", ""),
                message=message,
            )

        elif channel.type == "pushplus":
            return await _send_pushplus(
                token=config_data.get("token", ""),
                message=message,
            )

        return False
    except Exception:
        return False


async def _send_email(
    smtp_host: str,
    smtp_port: int,
    email_from: str,
    email_auth_code: str,
    email_to: str,
    message: str,
) -> bool:
    try:
        msg = MIMEText(message, "plain", "utf-8")
        msg["From"] = email_from
        msg["To"] = email_to
        msg["Subject"] = Header("[即刻提醒] 备忘提醒", "utf-8")

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: _smtp_send(
            smtp_host, smtp_port, email_from, email_auth_code, email_to, msg
        ))
        return True
    except Exception:
        return False


def _smtp_send(host, port, user, password, to_addr, msg):
    if port == 465:
        server = smtplib.SMTP_SSL(host, port, timeout=10)
    else:
        server = smtplib.SMTP(host, port, timeout=10)
        server.starttls()
    server.login(user, password)
    server.sendmail(user, [to_addr], msg.as_string())
    server.quit()


async def _send_bark(bark_url: str, message: str) -> bool:
    try:
        from urllib.parse import quote
        base = bark_url.rstrip("/")
        body = quote(message, safe="")
        url = f"{base}/{body}"
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url)
            data = resp.json()
            return data.get("code") == 200
    except Exception:
        return False


async def _send_pushplus(token: str, message: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.post(
                "http://www.pushplus.plus/send",
                json={"token": token, "title": "即刻提醒", "content": message},
            )
            data = resp.json()
            if data.get("code") == 200:
                return True
            resp2 = await client.get(
                "http://www.pushplus.plus/send",
                params={"token": token, "title": "即刻提醒", "content": message},
            )
            data2 = resp2.json()
            return data2.get("code") == 200
    except Exception:
        return False
