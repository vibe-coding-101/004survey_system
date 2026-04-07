"""
邮件发送服务

通过 SMTP 发送验证码邮件。
"""

import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from aiosmtplib import SMTP

from app.config import settings

logger = logging.getLogger(__name__)

VERIFICATION_TEMPLATE = """\
<div style="max-width:480px;margin:0 auto;font-family:sans-serif;color:#333;">
  <h2 style="color:#1a73e8;">问卷调查系统 - 验证码</h2>
  <p>您的验证码是：</p>
  <p style="font-size:32px;font-weight:bold;letter-spacing:6px;color:#1a73e8;">{code}</p>
  <p>验证码有效期为 5 分钟，请尽快使用。</p>
  <hr style="border:none;border-top:1px solid #eee;margin:24px 0;">
  <p style="font-size:12px;color:#999;">如非本人操作，请忽略此邮件。</p>
</div>
"""


async def send_verification_email(to: str, code: str, purpose: str) -> None:
    """
    发送验证码邮件

    Args:
        to: 收件人邮箱
        code: 6 位验证码
        purpose: 用途 (register / reset_password)
    """
    purpose_label = {"register": "注册", "reset_password": "重置密码"}.get(
        purpose, "验证"
    )
    subject = f"【问卷调查系统】{purpose_label}验证码：{code}"

    msg = MIMEMultipart("alternative")
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(VERIFICATION_TEMPLATE.format(code=code), "html", "utf-8"))

    try:
        smtp = SMTP(
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            use_tls=settings.SMTP_PORT == 465,
        )
        async with smtp:
            # port 587 使用 STARTTLS
            if settings.SMTP_PORT != 465:
                await smtp.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                await smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            await smtp.send_message(msg)
        logger.info(f"验证码邮件已发送: to={to}, purpose={purpose}")
    except Exception as e:
        logger.error(f"邮件发送失败: to={to}, error={e}")
        raise
