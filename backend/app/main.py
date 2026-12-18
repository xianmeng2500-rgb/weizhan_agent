"""FastAPI 应用入口"""
import asyncio
import logging
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import os

from app.config import settings
from app.database import engine, Base, SessionLocal
from app.models import User, SystemConfig, MembershipPlan
from app.utils.security import hash_password
from app.routers import auth, sites, modules, accounts, upload, stats, public, form_submissions, system_config, checkin
from app.routers import billing, admin_billing
from app.routers import ai_generate
from app.routers import templates
from app.routers import distribution
from app.services import billing_service, site_lifecycle
from app.utils.migrate import ensure_schema
from app.utils.rate_limit import RateLimitMiddleware

# 配置日志
logging.basicConfig(level=logging.DEBUG if settings.DEBUG else logging.INFO)
logger = logging.getLogger(__name__)


async def _billing_expiry_loop():
    """后台定时任务：会员过期检查(每小时) + 场次额度过期检查(每天)"""
    while True:
        try:
            db = SessionLocal()
            try:
                expired_members = billing_service.expire_memberships(db)
                expired_credits = billing_service.expire_credits(db)
                if expired_members or expired_credits:
                    logger.info(f"[BILLING] 过期检查: 会员 {expired_members} 个, 额度 {expired_credits} 条")
            finally:
                db.close()
        except Exception as e:
            logger.error(f"[BILLING] 过期检查任务异常: {e}", exc_info=True)
        # 每 10 分钟检查一次（额度过期检查逻辑幂等，无需严格按天）
        await asyncio.sleep(600)


async def _site_expiry_loop():
    """后台定时任务：微站上线满 N 天自动下线（每 10 分钟检查一次）"""
    while True:
        try:
            db = SessionLocal()
            try:
                expired = site_lifecycle.expire_online_sites(db)
                if expired:
                    logger.info(f"[SITE] 到期自动下线微站 {expired} 个")
            finally:
                db.close()
        except Exception as e:
            logger.error(f"[SITE] 在线时长检查任务异常: {e}", exc_info=True)
        await asyncio.sleep(600)


def _init_default_plans(db: Session):
    """初始化默认套餐（已存在则跳过）"""
    if not db.query(MembershipPlan).filter(MembershipPlan.plan_type == "membership").first():
        db.add(MembershipPlan(
            name="年费会员", plan_type="membership", price=49900,
            duration_days=365, description="可创建和管理微站，有效期365天",
        ))
    if not db.query(MembershipPlan).filter(MembershipPlan.plan_type == "session_credit").first():
        db.add(MembershipPlan(
            name="上线场次", plan_type="session_credit", price=29900,
            credit_quantity=1, description="单次上线额度，微站每上线一次消耗1个，购买后1年内有效",
        ))
    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期: 启动时创建表并初始化默认管理员"""
    # 创建上传目录
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), settings.UPLOAD_DIR)
    os.makedirs(upload_dir, exist_ok=True)

    # 依赖自检：以下包均在 requirements.txt 中声明，早期部署环境可能只装了部分
    # （AI 生图所需的 Pillow / dashscope 是后续版本新增的依赖）
    missing_deps = []
    for mod in ("PIL", "dashscope", "oss2", "pymysql", "sqlalchemy", "jose", "bcrypt", "multipart"):
        try:
            __import__(mod)
        except ImportError:
            missing_deps.append(mod)
    if missing_deps:
        logger.warning(
            "[WARNING] 以下依赖未安装：%s；相关功能将不可用。"
            "请在部署环境执行 pip install -r requirements.txt 后重启服务",
            ", ".join(missing_deps),
        )

    # dashscope 版本自检：官方要求 >= 2.0.1 才完整支持 wan2.5-i2i-preview 的 images 参数。
    # 低于该版本时图生图会把模型发到 text2image 接口，报 "url error, please check url!"。
    # 用 >= 声明时，已装旧版的环境执行 pip install -r requirements.txt 不会自动升级，
    # 故在启动时明确告警，避免再次出现「本地好、线上坏」。
    if "dashscope" not in missing_deps:
        try:
            from importlib.metadata import version as _pkg_version
            _ds_ver = _pkg_version("dashscope")
            _ds_parts = tuple(int(p) for p in _ds_ver.split(".")[:2] if p.isdigit())
            if _ds_parts and _ds_parts < (2, 0):
                logger.warning(
                    "[WARNING] dashscope 版本 %s 过低（要求 >= 2.0.1），图生图会报 "
                    "'url error, please check url!'。请执行 pip install -U 'dashscope>=2.0.1' 后重启服务",
                    _ds_ver,
                )
        except Exception:
            pass

    # 尝试连接数据库并初始化
    try:
        # 创建所有表
        Base.metadata.create_all(bind=engine)

        # 幂等补齐新增列/索引（create_all 不会给已存在的表补列）
        ensure_schema(engine)

        # 初始化单例系统配置
        db = SessionLocal()
        try:
            if not db.query(SystemConfig).filter(SystemConfig.id == 1).first():
                db.add(SystemConfig(id=1))
                db.commit()

            # 创建默认管理员（账号密码可在 .env 中配置 ADMIN_USERNAME / ADMIN_PASSWORD）
            admin = db.query(User).filter(User.username == settings.ADMIN_USERNAME).first()
            if not admin:
                admin = User(
                    username=settings.ADMIN_USERNAME,
                    password_hash=hash_password(settings.ADMIN_PASSWORD),
                    nickname="超级管理员",
                    role="super_admin",
                )
                db.add(admin)
                db.commit()
                logger.info(f"[INFO] 默认管理员已创建: {settings.ADMIN_USERNAME} / {settings.ADMIN_PASSWORD}")

            # 初始化默认计费套餐
            _init_default_plans(db)

            # 已上线但无上线时间的微站：补记倒计时（从本次启动起算，避免发版即下线）
            site_lifecycle.backfill_online_sites(db)
        finally:
            db.close()
        logger.info("[INFO] 数据库连接成功，所有表已就绪")
    except Exception as e:
        logger.error(f"[ERROR] 数据库连接失败，请检查 MySQL 服务和 .env 配置")
        logger.error(f"[ERROR] 错误详情: {e}")
        logger.error(f"[ERROR] 堆栈: {traceback.format_exc()}")
        logger.warning("[WARNING] 服务仍将启动，但所有数据库操作将失败！")

    # 启动计费过期检查后台任务
    expiry_task = asyncio.create_task(_billing_expiry_loop())
    # 启动微站在线时长倒计时任务
    site_expiry_task = asyncio.create_task(_site_expiry_loop())

    yield

    expiry_task.cancel()
    site_expiry_task.cancel()


app = FastAPI(
    title=settings.APP_NAME,
    description="微站系统后端API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# IP 限流中间件（先注册, 使 CORS 保持最外层, 429 响应也带跨域头）
# 中间件内部判断 settings.RATE_LIMIT_ENABLED
app.add_middleware(RateLimitMiddleware)

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    # 暴露站点关闭标识头，H5 据此整页展示下线提示（跨域时默认读不到自定义头）
    expose_headers=["X-Site-Closed"],
)

# 静态文件(本地上传)
upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), settings.UPLOAD_DIR)
os.makedirs(upload_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=upload_dir), name="static")

# 注册路由
api_prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=api_prefix)
app.include_router(sites.router, prefix=api_prefix)
app.include_router(modules.router, prefix=api_prefix)
app.include_router(accounts.router, prefix=api_prefix)
app.include_router(upload.router, prefix=api_prefix)
app.include_router(stats.router, prefix=api_prefix)
app.include_router(stats.dashboard_router, prefix=api_prefix)
app.include_router(form_submissions.router, prefix=api_prefix)
app.include_router(system_config.router, prefix=api_prefix)
app.include_router(checkin.router, prefix=api_prefix)
app.include_router(billing.router, prefix=api_prefix)
app.include_router(admin_billing.router, prefix=api_prefix)
app.include_router(ai_generate.router, prefix=api_prefix)
app.include_router(templates.router, prefix=api_prefix)
app.include_router(distribution.router, prefix=api_prefix)
# 公开接口不在/api/v1下, 直接挂在/p
app.include_router(public.router)
app.include_router(form_submissions.public_router)


@app.get("/")
def health():
    return {"status": "ok", "app": settings.APP_NAME}


# 全局异常处理：捕获未预料的数据库错误
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request, exc: SQLAlchemyError):
    """捕获所有 SQLAlchemy 异常，返回友好的错误信息"""
    logger.error(f"数据库异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": f"数据库操作失败: {str(exc)}"},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """捕获所有未处理的异常"""
    logger.error(f"未处理异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": f"服务器内部错误: {str(exc)}"},
    )
