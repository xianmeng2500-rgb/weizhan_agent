"""系统配置 Schema"""
import json
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator


class SystemConfigUpdate(BaseModel):
    h5_domain: Optional[str] = Field(None, max_length=500)
    wechat_share_enabled: Optional[bool] = None
    wechat_app_id: Optional[str] = Field(None, max_length=128)
    wechat_app_secret: Optional[str] = Field(None, max_length=255)
    oss_access_key_id: Optional[str] = Field(None, max_length=255)
    oss_access_key_secret: Optional[str] = Field(None, max_length=255)
    oss_bucket_name: Optional[str] = Field(None, max_length=255)
    oss_endpoint: Optional[str] = Field(None, max_length=500)
    oss_custom_domain: Optional[str] = Field(None, max_length=500)
    local_icon_library: Optional[list[dict[str, Any]]] = None
    ai_provider: Optional[str] = Field(None, max_length=50)
    ai_api_key: Optional[str] = Field(None, max_length=255)
    ai_image_model: Optional[str] = Field(None, max_length=100)
    max_accounts_per_site: Optional[int] = Field(None, ge=1, description="单个微站登录账号数上限")
    max_submissions_per_site: Optional[int] = Field(None, ge=1, description="单个微站报名人数上限")
    distribution_enabled: Optional[bool] = Field(None, description="是否启用分销返佣")
    rebate_rate: Optional[int] = Field(None, ge=0, le=20, description="返佣比例(百分比)")
    # 邮箱自助注册 / 邮箱验证码
    self_register_enabled: Optional[bool] = Field(None, description="是否开放邮箱自助注册")
    # 自助注册新手体验包
    register_gift_enabled: Optional[bool] = Field(None, description="自助注册是否赠送新手体验包")
    register_gift_credit_quantity: Optional[int] = Field(None, ge=0, le=50, description="赠送上线额度次数(0=不赠送)")
    register_gift_membership_days: Optional[int] = Field(None, ge=0, le=365, description="赠送体验会员天数(0=不赠送)")
    mail_provider: Optional[str] = Field(None, pattern="^(debug|smtp)$", description="debug/smtp")
    smtp_host: Optional[str] = Field(None, max_length=255)
    smtp_port: Optional[int] = Field(None, ge=1, le=65535)
    smtp_user: Optional[str] = Field(None, max_length=255)
    smtp_password: Optional[str] = Field(None, max_length=255, description="留空表示不修改")
    smtp_from: Optional[str] = Field(None, max_length=255)
    smtp_use_ssl: Optional[bool] = None
    mail_debug_expose_code: Optional[bool] = Field(None, description="调试模式接口返回验证码(生产必须关闭)")

    @field_validator("h5_domain", "oss_custom_domain")
    @classmethod
    def normalize_domain(cls, value: Optional[str]) -> Optional[str]:
        return value.strip().rstrip("/") if value else value


class SystemConfigOut(BaseModel):
    h5_domain: str = ""
    wechat_share_enabled: bool = False
    wechat_app_id: str = ""
    wechat_app_secret_configured: bool = False
    oss_access_key_id: str = ""
    oss_access_key_secret_configured: bool = False
    oss_bucket_name: str = ""
    oss_endpoint: str = ""
    oss_custom_domain: str = ""
    local_icon_library: list[dict[str, Any]] = []
    ai_provider: str = "dashscope"
    ai_api_key_configured: bool = False
    ai_image_model: str = "wanx2.1-t2i-turbo"
    max_accounts_per_site: int = 2000
    max_submissions_per_site: int = 2000
    distribution_enabled: bool = False
    rebate_rate: int = 10
    self_register_enabled: bool = True
    register_gift_enabled: bool = True
    register_gift_credit_quantity: int = 1
    register_gift_membership_days: int = 7
    mail_provider: str = "debug"
    smtp_host: str = ""
    smtp_port: int = 465
    smtp_user: str = ""
    smtp_password_configured: bool = False
    smtp_from: str = ""
    smtp_use_ssl: bool = True
    mail_debug_expose_code: bool = True
