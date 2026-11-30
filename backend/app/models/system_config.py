"""系统级配置模型（单例）"""
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from app.database import Base


class SystemConfig(Base):
    """系统级配置。仅保留 id=1 的单例记录。"""
    __tablename__ = "system_configs"

    id = Column(Integer, primary_key=True, default=1)
    h5_domain = Column(String(500), nullable=True, comment="移动端 H5 对外域名")

    wechat_share_enabled = Column(Boolean, default=False, nullable=False, comment="是否启用微信分享")
    wechat_app_id = Column(String(128), nullable=True, comment="微信 AppID")
    wechat_app_secret = Column(String(255), nullable=True, comment="微信 AppSecret")

    oss_access_key_id = Column(String(255), nullable=True, comment="OSS AccessKey ID")
    oss_access_key_secret = Column(String(255), nullable=True, comment="OSS AccessKey Secret")
    oss_bucket_name = Column(String(255), nullable=True, comment="OSS Bucket")
    oss_endpoint = Column(String(500), nullable=True, comment="OSS Endpoint")
    oss_custom_domain = Column(String(500), nullable=True, comment="OSS 自定义域名")

    local_icon_library = Column(Text, nullable=True, comment="本地图标库 JSON")
    ai_provider = Column(String(50), default="dashscope", nullable=False, comment="AI 服务商")
    ai_api_key = Column(String(255), nullable=True, comment="AI API Key（通义万相/DashScope）")
    ai_image_model = Column(String(100), default="wanx2.1-t2i-turbo", nullable=False, comment="AI 生图模型")
    # 分销配置
    distribution_enabled = Column(Boolean, default=False, nullable=False, comment="是否启用分销返佣")
    rebate_rate = Column(Integer, default=10, nullable=False, comment="返佣比例(百分比, 默认10%)")
    max_accounts_per_site = Column(Integer, default=2000, nullable=False, comment="单个微站登录账号数上限")
    max_submissions_per_site = Column(Integer, default=2000, nullable=False, comment="单个微站报名人数上限")
    # 邮箱自助注册 / 邮箱验证码
    self_register_enabled = Column(Boolean, default=True, nullable=False, comment="是否开放邮箱自助注册")
    # 自助注册新手体验包（赠送体验会员 + 上线额度）
    register_gift_enabled = Column(Boolean, default=True, nullable=False, comment="自助注册是否赠送新手体验包")
    register_gift_credit_quantity = Column(Integer, default=1, nullable=False, comment="赠送上线额度次数")
    register_gift_membership_days = Column(Integer, default=7, nullable=False, comment="赠送体验会员天数")
    mail_provider = Column(String(20), default="debug", nullable=False, comment="邮件服务商: debug/smtp")
    smtp_host = Column(String(255), nullable=True, comment="SMTP 主机")
    smtp_port = Column(Integer, default=465, nullable=False, comment="SMTP 端口(SSL 465 / STARTTLS 587)")
    smtp_user = Column(String(255), nullable=True, comment="SMTP 账号")
    smtp_password = Column(String(255), nullable=True, comment="SMTP 密码或授权码")
    smtp_from = Column(String(255), nullable=True, comment="发件人地址(为空则用 SMTP 账号)")
    smtp_use_ssl = Column(Boolean, default=True, nullable=False, comment="True=SSL(465) / False=STARTTLS(587)")
    mail_debug_expose_code = Column(Boolean, default=True, nullable=False, comment="调试模式接口返回验证码(生产必须关闭)")
    updated_by = Column(Integer, nullable=True, comment="最后修改人")
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
