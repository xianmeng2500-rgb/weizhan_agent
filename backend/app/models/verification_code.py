"""邮箱验证码模型

验证码入库而非存进程内存：宝塔部署可能多 worker，内存字典会导致校验随机失败。
每次发送生成一条记录，校验时取该邮箱该用途最新一条未使用且未过期的记录。
"""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String
from app.database import Base


class VerificationCode(Base):
    """邮箱验证码"""
    __tablename__ = "verification_codes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), nullable=False, index=True, comment="邮箱")
    code = Column(String(10), nullable=False, comment="验证码(调试模式可明文查看)")
    purpose = Column(String(20), nullable=False, comment="用途: register/login")
    expires_at = Column(DateTime, nullable=False, comment="过期时间(UTC)")
    used = Column(Boolean, default=False, nullable=False, comment="是否已使用")
    attempts = Column(Integer, default=0, nullable=False, comment="已校验次数(防暴力破解)")
    ip = Column(String(64), nullable=True, comment="发送来源IP")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), comment="创建时间(UTC)")
