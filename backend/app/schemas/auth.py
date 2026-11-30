"""认证相关Schema"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


# ---------------- 邮箱自助注册 / 邮箱验证码登录 ----------------

class MailCodeSendRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255, description="邮箱地址")
    purpose: str = Field("login", pattern="^(register|login)$", description="register/login")


class MailCodeSendOut(BaseModel):
    message: str
    expires_in: int = 0
    debug_code: Optional[str] = None  # 仅调试模式返回


class EmailRegisterRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    code: str = Field(..., min_length=4, max_length=10)
    nickname: Optional[str] = Field(None, max_length=64)
    password: Optional[str] = Field(None, min_length=6, max_length=64, description="选填，设置后也可用密码登录")
    recommend_code: Optional[str] = Field(None, max_length=32, description="分销推广码（选填）")


class LoginByCodeRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    code: str = Field(..., min_length=4, max_length=10)


class RegistrationStatusOut(BaseModel):
    enabled: bool
    mail_provider: str


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., min_length=6, max_length=64)
    new_password: str = Field(..., min_length=6, max_length=64)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    nickname: str | None = None
    role: str | None = None


class FrontendLoginRequest(BaseModel):
    username: str
    password: str | None = None  # 无密码模式下可不传
    login_field: str | None = None  # 使用哪个登录字段标识 (如 "username", "phone", "custom_xxx")
    custom_fields: dict[str, str] | None = None  # 自定义字段值
    login_fields: dict[str, str] | None = None  # 所有配置的登录字段值 {key: value}，用于多字段匹配


class UserInfo(BaseModel):
    id: int
    username: str
    nickname: str | None = None
    role: str
    is_active: bool = True

    model_config = {"from_attributes": True}


class AdminUserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=6, max_length=64)
    nickname: Optional[str] = Field(None, max_length=64)
    role: str = Field("sub_admin", description="角色: super_admin/admin/sub_admin")
    recommend_code: Optional[str] = Field(None, max_length=32, description="分销推广码（推荐人）")


class AdminUserUpdate(BaseModel):
    password: Optional[str] = Field(None, min_length=6, max_length=64)
    nickname: Optional[str] = Field(None, max_length=64)
    role: Optional[str] = None
    is_active: Optional[bool] = None
    recommend_code: Optional[str] = Field(None, max_length=32, description="重置为指定推荐人推广码（传空串清除推荐人）")


class AdminUserOut(BaseModel):
    id: int
    username: str
    nickname: Optional[str] = None
    role: str
    is_active: bool
    created_by: Optional[int] = None
    recommend_code: Optional[str] = None
    recommend_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
