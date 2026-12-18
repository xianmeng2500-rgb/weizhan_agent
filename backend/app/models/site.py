"""微站项目模型"""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Site(Base):
    """微站项目"""
    __tablename__ = "sites"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), nullable=False, comment="微站名称")
    code = Column(String(64), unique=True, index=True, nullable=False, comment="微站唯一码(用于URL)")
    template = Column(String(20), default="default", nullable=False, comment="模板: default/classic/dark/festive")
    layout = Column(String(20), default="grid", nullable=False, comment="布局: grid/button")
    kv_image = Column(String(500), nullable=True, comment="KV图URL")
    title_config = Column(Text, nullable=True, comment="微站标题配置JSON(文本/字体/颜色/大小/粗细/位置)")
    background_color = Column(String(20), default="", nullable=True, comment="自定义背景色")
    background_image = Column(String(500), nullable=True, comment="背景图URL")
    share_image = Column(String(500), nullable=True, comment="微信分享图标")
    share_title = Column(String(128), nullable=True, comment="微信分享标题")
    share_subtitle = Column(String(255), nullable=True, comment="微信分享副标题")
    customer_service_config = Column(Text, nullable=True, comment="客服配置JSON")
    login_fields_config = Column(Text, nullable=True, comment="登录字段配置JSON")
    login_form_config = Column(Text, nullable=True, comment="登录表单配置JSON(位置等)")
    grid_offset_y = Column(Float, nullable=True, default=0.0, comment="九宫格布局垂直偏移百分比(0-100)")
    grid_columns = Column(Integer, nullable=True, default=3, comment="九宫格每行列数(2或3)，默认3")
    need_login = Column(Boolean, default=False, nullable=False, comment="是否需要登录")
    login_require_password = Column(Boolean, default=True, nullable=False, comment="登录是否需要密码")
    need_checkin = Column(Boolean, default=False, nullable=False, comment="是否需要签到系统")
    start_time = Column(DateTime, nullable=True, comment="开启时间")
    end_time = Column(DateTime, nullable=True, comment="关闭时间")
    online_at = Column(DateTime, nullable=True, comment="最近一次上线时间(UTC)")
    offline_at = Column(DateTime, nullable=True, comment="自动下线时间(UTC)=上线时间+30天")
    status = Column(String(20), default="draft", nullable=False, comment="状态: draft/online/offline")
    close_message = Column(Text, nullable=True, comment="关闭后提示文案")
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True, comment="创建者")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), comment="创建时间")
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), comment="更新时间")

    # 关系
    modules = relationship("Module", back_populates="site", cascade="all, delete-orphan", order_by="Module.sort_order")
    accounts = relationship("SiteAccount", back_populates="site", cascade="all, delete-orphan")
    access_logs = relationship("AccessLog", back_populates="site", cascade="all, delete-orphan")
    form_submissions = relationship("FormSubmission", back_populates="site", cascade="all, delete-orphan")
    checkin_configs = relationship("CheckinConfig", back_populates="site", cascade="all, delete-orphan")
    checkin_sessions = relationship("CheckinSession", back_populates="site", cascade="all, delete-orphan")
    checkin_records = relationship("CheckinRecord", back_populates="site", cascade="all, delete-orphan")
    # session_credits 为记账记录(site_id 可空)：删除站点时仅解除关联、保留历史，不删除记录
    session_credits = relationship("SessionCredit", back_populates="site")
