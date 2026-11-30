"""微站在线生命周期：上线后倒计时 N 天自动下线

规则（v1.3）：
    微站上线后进入 30 天倒计时（由 settings.SITE_ONLINE_DAYS 控制，0 表示不限制），
    到期由后台定时任务自动置为 offline。重新上线会重新计时。
    手动下线 / 转为草稿时清空倒计时字段。
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Site

logger = logging.getLogger(__name__)


def online_days() -> int:
    """微站在线时长上限（天），0 表示不自动下线"""
    try:
        return max(int(settings.SITE_ONLINE_DAYS), 0)
    except (TypeError, ValueError):
        return 30


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def mark_online(site: Site, now: datetime | None = None) -> None:
    """上线：记录上线时间并计算自动下线时间"""
    now = now or utcnow()
    days = online_days()
    site.online_at = now
    site.offline_at = now + timedelta(days=days) if days > 0 else None


def mark_offline(site: Site) -> None:
    """下线/转草稿：清空倒计时字段"""
    site.online_at = None
    site.offline_at = None


def backfill_online_sites(db: Session) -> int:
    """为「已上线但没有上线时间」的历史微站补倒计时（幂等）

    起算点用当前时间而不是创建时间：避免老站点在本次发版后立刻被判定到期下线。
    返回补录数量。
    """
    days = online_days()
    if days <= 0:
        return 0
    now = utcnow()
    rows = db.query(Site).filter(
        Site.status == "online",
        Site.online_at.is_(None),
    ).all()
    for site in rows:
        mark_online(site, now)
    if rows:
        db.commit()
        logger.info(f"[SITE-LIFECYCLE] 为 {len(rows)} 个已上线微站补记倒计时，起算 {now} UTC")
    return len(rows)


def expire_online_sites(db: Session) -> int:
    """到期的在线微站自动下线（幂等），返回下线数量"""
    days = online_days()
    if days <= 0:
        return 0
    now = utcnow()
    rows = db.query(Site).filter(
        Site.status == "online",
        Site.offline_at.isnot(None),
        Site.offline_at <= now,
    ).all()
    for site in rows:
        site.status = "offline"
        mark_offline(site)
    if rows:
        db.commit()
        logger.info(f"[SITE-LIFECYCLE] 自动下线到期微站 {len(rows)} 个: {[s.code for s in rows]}")
    return len(rows)
