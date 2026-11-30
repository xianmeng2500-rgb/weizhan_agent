"""邮箱验证码服务

设计要点：
    1. 验证码入库（verification_codes 表），不存进程内存 —— 多 worker 部署下同样可靠。
    2. 服务商可插拔：provider=debug 时不真发邮件，验证码通过接口返回；
       provider=smtp 时用 Python 标准库 smtplib 发信（零新增依赖，个人邮箱授权码即可）。
    3. 配置优先从 SystemConfig 单例表读取（后台可配），空值回退 .env。
    4. 三重限流：同邮箱发送间隔、单邮箱每日上限、单 IP 每日上限；验证码一次性 + 最大尝试次数。

注意：调试模式会把验证码直接返回给调用方，生产环境必须切换为 smtp 并关闭
「调试模式返回验证码」，否则任意人可获取他人邮箱的验证码。
"""
import logging
import random
import re
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import NamedTuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models import SystemConfig, VerificationCode

logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_PURPOSES = {"register", "login"}


class SendResult(NamedTuple):
    ok: bool
    message: str
    debug_code: str | None = None
    expires_in: int = 0


class MailSettings(NamedTuple):
    provider: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    smtp_from: str
    smtp_use_ssl: bool
    debug_expose_code: bool


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_RE.match((email or "").strip().lower()))


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def get_mail_settings(db: Session) -> MailSettings:
    """邮件配置：SystemConfig 优先，空值回退 .env"""
    cfg = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
    return MailSettings(
        provider=(cfg.mail_provider if cfg and cfg.mail_provider else settings.MAIL_PROVIDER) or "debug",
        smtp_host=(cfg.smtp_host if cfg else None) or settings.SMTP_HOST,
        smtp_port=int((cfg.smtp_port if cfg and cfg.smtp_port else settings.SMTP_PORT) or 465),
        smtp_user=(cfg.smtp_user if cfg else None) or settings.SMTP_USER,
        smtp_password=(cfg.smtp_password if cfg else None) or settings.SMTP_PASSWORD,
        smtp_from=(cfg.smtp_from if cfg else None) or settings.SMTP_FROM or settings.SMTP_USER,
        smtp_use_ssl=(
            bool(cfg.smtp_use_ssl)
            if cfg and cfg.smtp_use_ssl is not None
            else bool(settings.SMTP_USE_SSL)
        ),
        debug_expose_code=(
            bool(cfg.mail_debug_expose_code)
            if cfg and cfg.mail_debug_expose_code is not None
            else bool(settings.MAIL_DEBUG_EXPOSE_CODE)
        ),
    )


def get_registration_enabled(db: Session) -> bool:
    cfg = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
    if cfg and cfg.self_register_enabled is not None:
        return bool(cfg.self_register_enabled)
    return bool(settings.SELF_REGISTER_ENABLED)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _invalidate_previous(db: Session, email: str, purpose: str) -> None:
    """同一邮箱同一用途，只允许最新一条验证码有效"""
    db.query(VerificationCode).filter(
        VerificationCode.email == email,
        VerificationCode.purpose == purpose,
        VerificationCode.used == False,  # noqa: E712
    ).update({VerificationCode.used: True}, synchronize_session=False)


def _send_via_smtp(cfg: MailSettings, email: str, code: str) -> tuple[bool, str]:
    """通过 SMTP 发送验证码（标准库实现，支持 SSL / STARTTLS）"""
    if not all([cfg.smtp_host, cfg.smtp_user, cfg.smtp_password]):
        return False, "SMTP 配置不完整（需主机、账号、密码/授权码）"

    msg = EmailMessage()
    msg["Subject"] = "微站系统验证码"
    msg["From"] = cfg.smtp_from or cfg.smtp_user
    msg["To"] = email
    minutes = max(int(settings.MAIL_CODE_TTL_SECONDS / 60), 1)
    msg.set_content(
        f"您的验证码是：{code}\n\n{minutes} 分钟内有效，如非本人操作请忽略本邮件。"
    )

    try:
        if cfg.smtp_use_ssl:
            with smtplib.SMTP_SSL(cfg.smtp_host, cfg.smtp_port, timeout=10) as server:
                server.login(cfg.smtp_user, cfg.smtp_password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=10) as server:
                server.starttls()
                server.login(cfg.smtp_user, cfg.smtp_password)
                server.send_message(msg)
        return True, ""
    except Exception as e:  # noqa: BLE001
        logger.error(f"[MAIL] SMTP 发送失败: {e}", exc_info=True)
        return False, f"邮件发送失败: {e}"


def send_code(db: Session, email: str, purpose: str, ip: str = "") -> SendResult:
    """生成并发送邮箱验证码"""
    email = normalize_email(email)
    if not is_valid_email(email):
        return SendResult(False, "邮箱格式不正确")
    if purpose not in VALID_PURPOSES:
        return SendResult(False, "无效的验证码用途")

    now = utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # 限流 1: 同邮箱发送间隔
    last = (
        db.query(VerificationCode)
        .filter(VerificationCode.email == email)
        .order_by(VerificationCode.created_at.desc())
        .first()
    )
    if last and last.created_at and (now - last.created_at).total_seconds() < settings.MAIL_SEND_INTERVAL_SECONDS:
        wait = int(settings.MAIL_SEND_INTERVAL_SECONDS - (now - last.created_at).total_seconds())
        return SendResult(False, f"发送过于频繁，请 {wait} 秒后重试")

    # 限流 2/3: 单邮箱、单 IP 每日上限
    email_count = db.query(func.count(VerificationCode.id)).filter(
        VerificationCode.email == email,
        VerificationCode.created_at >= today_start,
    ).scalar() or 0
    if email_count >= settings.MAIL_DAILY_LIMIT_PER_EMAIL:
        return SendResult(False, "今日发送次数已达上限，请明天再试")
    if ip:
        ip_count = db.query(func.count(VerificationCode.id)).filter(
            VerificationCode.ip == ip,
            VerificationCode.created_at >= today_start,
        ).scalar() or 0
        if ip_count >= settings.MAIL_DAILY_LIMIT_PER_IP:
            return SendResult(False, "操作过于频繁，请稍后再试")

    code = f"{random.randint(0, 10 ** 6 - 1):06d}"
    _invalidate_previous(db, email, purpose)
    record = VerificationCode(
        email=email,
        code=code,
        purpose=purpose,
        expires_at=now + timedelta(seconds=settings.MAIL_CODE_TTL_SECONDS),
        used=False,
        attempts=0,
        ip=ip or None,
        created_at=now,
    )
    db.add(record)

    # 顺带清理 7 天前的历史记录，避免表膨胀
    db.query(VerificationCode).filter(
        VerificationCode.created_at < now - timedelta(days=7)
    ).delete(synchronize_session=False)

    cfg = get_mail_settings(db)
    if cfg.provider == "smtp":
        ok, err = _send_via_smtp(cfg, email, code)
        if not ok:
            db.rollback()
            return SendResult(False, err)
    elif cfg.provider != "debug":
        db.rollback()
        return SendResult(False, f"不支持的邮件服务商: {cfg.provider}")
    else:
        logger.info(f"[MAIL][DEBUG] {email} ({purpose}) 验证码: {code}")

    db.commit()
    expose = cfg.debug_expose_code and cfg.provider == "debug"
    return SendResult(True, "验证码已发送", code if expose else None, settings.MAIL_CODE_TTL_SECONDS)


def verify_code(db: Session, email: str, purpose: str, code: str) -> tuple[bool, str]:
    """校验验证码：取最新一条未使用记录，成功即作废（一次性）"""
    email = normalize_email(email)
    record = (
        db.query(VerificationCode)
        .filter(
            VerificationCode.email == email,
            VerificationCode.purpose == purpose,
            VerificationCode.used == False,  # noqa: E712
        )
        .order_by(VerificationCode.id.desc())
        .first()
    )
    if not record:
        return False, "请先获取验证码"
    if record.expires_at < utcnow():
        record.used = True
        db.commit()
        return False, "验证码已过期，请重新获取"
    if record.code != (code or "").strip():
        record.attempts = (record.attempts or 0) + 1
        if record.attempts >= settings.MAIL_MAX_VERIFY_ATTEMPTS:
            record.used = True
        db.commit()
        if record.used:
            return False, "错误次数过多，请重新获取验证码"
        return False, "验证码不正确"
    record.used = True
    db.commit()
    return True, ""
