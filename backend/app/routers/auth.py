"""认证路由 - 后台管理员登录与账号管理"""
import logging
import secrets
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.config import settings
from app.utils.security import verify_password, create_access_token, hash_password
from app.utils.rate_limit import _client_ip
from app.services import mail_service, distribution_service
from app.utils.deps import (
    get_current_admin,
    can_manage_accounts,
    can_manage_target_role,
    ROLE_SUPER_ADMIN,
    ROLE_ADMIN,
    ROLE_SUB_ADMIN,
)
from app.schemas.auth import (
    LoginRequest, TokenResponse, UserInfo,
    AdminUserCreate, AdminUserUpdate, AdminUserOut,
    ChangePasswordRequest,
    MailCodeSendRequest, MailCodeSendOut, EmailRegisterRequest,
    LoginByCodeRequest, RegistrationStatusOut,
)

router = APIRouter(prefix="/auth", tags=["认证"])
logger = logging.getLogger(__name__)


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """管理员登录"""
    user = db.query(User).filter(User.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账号已被禁用",
        )
    token = create_access_token(subject=str(user.id), token_type="admin")
    return TokenResponse(
        access_token=token,
        nickname=user.nickname or user.username,
        role=user.role,
    )


# ---------------- 邮箱自助注册 / 邮箱验证码登录 ----------------

def _find_by_email(db: Session, email: str) -> User | None:
    """按邮箱查用户；兼容历史账号仅把邮箱填在 username 的情况"""
    email = mail_service.normalize_email(email)
    return db.query(User).filter(
        or_(User.email == email, User.username == email)
    ).first()


def _issue_token(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(subject=str(user.id), token_type="admin"),
        nickname=user.nickname or user.username,
        role=user.role,
    )


@router.get("/registration-status", response_model=RegistrationStatusOut)
def registration_status(db: Session = Depends(get_db)):
    """公开接口：前端据此决定是否展示「注册」入口"""
    cfg = mail_service.get_mail_settings(db)
    return RegistrationStatusOut(
        enabled=mail_service.get_registration_enabled(db),
        mail_provider=cfg.provider,
    )


@router.post("/send-code", response_model=MailCodeSendOut)
def send_mail_code(
    req: MailCodeSendRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """发送邮箱验证码（register / login 两种用途）"""
    if not mail_service.is_valid_email(req.email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="邮箱格式不正确")
    if req.purpose == "register" and not mail_service.get_registration_enabled(db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="当前未开放自助注册")

    email = mail_service.normalize_email(req.email)
    user = _find_by_email(db, email)
    if req.purpose == "register" and user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该邮箱已注册，请直接登录")
    if req.purpose == "login" and not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该邮箱未注册，请先注册")

    result = mail_service.send_code(db, email, req.purpose, _client_ip(request))
    if not result.ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=result.message)
    return MailCodeSendOut(
        message=result.message,
        expires_in=result.expires_in,
        debug_code=result.debug_code,
    )


@router.post("/register", response_model=TokenResponse)
def register_by_email(req: EmailRegisterRequest, db: Session = Depends(get_db)):
    """邮箱 + 验证码注册，成功后直接登录

    默认角色由 settings.SELF_REGISTER_ROLE 控制（默认 admin，可建站并管理自己的子账号）；
    注册成功后发放「新手体验包」（体验会员 + 上线额度，可在系统配置中调整/关闭）。
    """
    if not mail_service.get_registration_enabled(db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="当前未开放自助注册")
    email = mail_service.normalize_email(req.email)
    if not mail_service.is_valid_email(email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="邮箱格式不正确")
    if _find_by_email(db, email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该邮箱已注册，请直接登录")

    ok, err = mail_service.verify_code(db, email, "register", req.code)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)

    # 推广码先校验，避免注册到一半失败
    recommender = None
    if req.recommend_code and req.recommend_code.strip():
        recommender = distribution_service.resolve_recommend_code(db, req.recommend_code.strip())
        if not recommender:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="推广码不存在或对应账号已停用")

    # 用户名默认取邮箱；与存量账号冲突时加前缀，仍冲突则报错
    username = email
    if db.query(User).filter(User.username == username).first():
        username = f"u_{email}"
        if db.query(User).filter(User.username == username).first():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="账号名冲突，请联系管理员")

    user = User(
        username=username,
        email=email,
        # 未设置密码时生成随机哈希，兼容 password_hash 非空约束；此类用户用邮箱验证码登录
        password_hash=hash_password(req.password or secrets.token_urlsafe(24)),
        nickname=req.nickname or email.split("@")[0],
        role=settings.SELF_REGISTER_ROLE,
        is_active=True,
        created_by=None,
        recommend_by=recommender.id if recommender else None,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # 发放新手体验包：仅自助注册触发，失败不阻断注册
    try:
        from app.services import billing_service
        billing_service.grant_register_gift(db, user)
    except Exception as e:  # noqa: BLE001 赠送异常不影响账号创建
        db.rollback()
        logger.warning(f"[GIFT] 注册赠送失败 user_id={user.id}: {e}", exc_info=True)

    return _issue_token(user)


@router.post("/login-by-code", response_model=TokenResponse)
def login_by_code(req: LoginByCodeRequest, db: Session = Depends(get_db)):
    """邮箱 + 验证码登录"""
    email = mail_service.normalize_email(req.email)
    if not mail_service.is_valid_email(email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="邮箱格式不正确")
    user = _find_by_email(db, email)
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该邮箱未注册，请先注册")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被禁用")

    ok, err = mail_service.verify_code(db, email, "login", req.code)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    # 兼容历史账号：仅 username 为邮箱时补齐 email 字段
    if not user.email:
        user.email = email
        db.commit()
    return _issue_token(user)


@router.get("/me", response_model=UserInfo)
def me(current: User = Depends(get_current_admin)):
    """获取当前管理员信息"""
    return UserInfo.model_validate(current)


@router.post("/change-password")
def change_password(
    req: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_admin),
):
    """当前登录账号修改自己的密码"""
    if not verify_password(req.old_password, current.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="原密码不正确")
    if req.old_password == req.new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="新密码不能与原密码相同")
    current.password_hash = hash_password(req.new_password)
    db.commit()
    return {"message": "密码修改成功"}


@router.post("/logout")
def logout(current: User = Depends(get_current_admin)):
    """退出登录(JWT无状态, 前端丢弃token即可)"""
    return {"message": "已退出登录"}


# ---------------- 后台账号管理 ----------------

@router.get("/accounts", response_model=list[AdminUserOut])
def list_accounts(
    keyword: str | None = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_admin),
):
    """后台账号列表

    - 超级管理员: 查看所有账号(排除自己, 避免误操作)
    - 管理员: 仅查看自己创建的子账号
    - 子账号: 无权限
    """
    if not can_manage_accounts(current):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权管理账号")

    q = db.query(User)
    if current.role == ROLE_SUPER_ADMIN:
        q = q.filter(User.id != current.id)
    elif current.role == ROLE_ADMIN:
        q = q.filter(User.created_by == current.id, User.role == ROLE_SUB_ADMIN)
    if keyword:
        q = q.filter(
            (User.username.like(f"%{keyword}%")) | (User.nickname.like(f"%{keyword}%"))
        )
    users = q.order_by(User.created_at.desc()).all()
    return [AdminUserOut.model_validate(u) for u in users]


@router.post("/accounts", response_model=AdminUserOut)
def create_account(
    req: AdminUserCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_admin),
):
    """创建后台账号

    - 超级管理员: 可创建任意角色
    - 管理员: 只能创建子账号(sub_admin), 且归属自己
    - 子账号: 无权限
    """
    if not can_manage_accounts(current):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权管理账号")
    if req.role not in (ROLE_SUPER_ADMIN, ROLE_ADMIN, ROLE_SUB_ADMIN):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的角色")
    if not can_manage_target_role(current, req.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="您无权创建该角色的账号",
        )
    if db.query(User).filter(User.username == req.username).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名已存在")

    user = User(
        username=req.username,
        password_hash=hash_password(req.password),
        nickname=req.nickname,
        role=req.role,
        is_active=True,
        created_by=current.id,
    )
    db.add(user)
    db.flush()  # 先拿到 user.id，用于后续自推校验
    if req.recommend_code:
        _apply_recommend_code(db, user, req.recommend_code, current)
    db.commit()
    db.refresh(user)
    return AdminUserOut.model_validate(user)


@router.get("/accounts/{user_id}", response_model=AdminUserOut)
def get_account(
    user_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_admin),
):
    """账号详情"""
    if not can_manage_accounts(current):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权管理账号")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="账号不存在")
    _check_account_scope(user, current)
    return AdminUserOut.model_validate(user)


@router.put("/accounts/{user_id}", response_model=AdminUserOut)
def update_account(
    user_id: int,
    req: AdminUserUpdate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_admin),
):
    """编辑账号(改密码/昵称/角色/启用状态)"""
    if not can_manage_accounts(current):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权管理账号")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="账号不存在")
    _check_account_scope(user, current)

    # 角色变更需校验权限
    if req.role is not None and req.role != user.role:
        if req.role not in (ROLE_SUPER_ADMIN, ROLE_ADMIN, ROLE_SUB_ADMIN):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效的角色")
        if not can_manage_target_role(current, req.role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="您无权将该账号设置为该角色",
            )
        user.role = req.role

    if req.password:
        user.password_hash = hash_password(req.password)
    if req.nickname is not None:
        user.nickname = req.nickname
    if req.is_active is not None:
        # 不能禁用自己
        if user.id == current.id and not req.is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能禁用当前登录账号")
        user.is_active = req.is_active
    if req.recommend_code is not None:
        # 推荐人调整仅超管可操作（管理员创建子账号时由 create 接口处理）
        if current.role != ROLE_SUPER_ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="仅超管可调整推荐人")
        if req.recommend_code.strip() == "":
            user.recommend_by = None
        else:
            _apply_recommend_code(db, user, req.recommend_code, current)

    db.commit()
    db.refresh(user)
    return AdminUserOut.model_validate(user)


@router.delete("/accounts/{user_id}")
def delete_account(
    user_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_admin),
):
    """删除账号"""
    if not can_manage_accounts(current):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权管理账号")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="账号不存在")
    _check_account_scope(user, current)

    if user.id == current.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能删除当前登录账号")
    if user.role == ROLE_SUPER_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="不能删除超级管理员")

    db.delete(user)
    db.commit()
    return {"message": "已删除"}


def _check_account_scope(user: User, current: User):
    """校验 current 是否有权操作 user 账号"""
    if current.role == ROLE_SUPER_ADMIN:
        return
    if current.role == ROLE_ADMIN:
        # 管理员只能操作自己创建的子账号
        if user.created_by != current.id or user.role != ROLE_SUB_ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权操作该账号")
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权操作该账号")


def _apply_recommend_code(db: Session, user: User, code: str, operator: User):
    """按推广码为账号绑定推荐人（分销）

    - 推广码不存在或对应账号停用 → 400
    - 推广码归属操作者本人或目标账号本人（自推）→ 400
    """
    from app.services import distribution_service
    recommender = distribution_service.resolve_recommend_code(db, code)
    if not recommender:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="推广码不存在或对应账号已停用")
    if recommender.id == operator.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能填写自己的推广码")
    if user.id and recommender.id == user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能填写自己的推广码")
    user.recommend_by = recommender.id
