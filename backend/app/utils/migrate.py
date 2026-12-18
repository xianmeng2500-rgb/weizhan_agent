"""轻量幂等表结构迁移

背景：本项目线上用宝塔面板部署，未引入 alembic。
`Base.metadata.create_all()` 只能建新表，**不会给已存在的表补列**。
新增列时用这里的 ensure_columns() 做幂等 ALTER，启动时自动补，
避免每次上线都要手动执行 SQL。

用法（main.py lifespan 内调用）：
    from app.utils.migrate import ensure_schema
    ensure_schema(engine)
"""
import logging

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

# 表名 -> [(列名, 建列 DDL 片段), ...]
_REQUIRED_COLUMNS: dict[str, list[tuple[str, str]]] = {
    # 微站在线时长倒计时（上线后 N 天自动下线）
    "sites": [
        ("online_at", "DATETIME NULL COMMENT '最近一次上线时间(UTC)'"),
        ("offline_at", "DATETIME NULL COMMENT '自动下线时间(UTC)'"),
        ("grid_columns", "INT NULL DEFAULT 3 COMMENT '九宫格每行列数(2或3)'"),
    ],
    # 自由拖拽按钮「是否显示标题」
    "modules": [
        ("show_title", "TINYINT(1) NULL DEFAULT NULL COMMENT '自由布局是否显示按钮标题(null/0=仅显示图标)'"),
    ],
    # 邮箱自助注册 / 邮箱验证码登录
    "users": [
        ("email", "VARCHAR(255) NULL COMMENT '邮箱(验证码注册/登录)'"),
    ],
    # 邮件与注册开关（补列带 DEFAULT，存量行自动填充，不产生 NULL）
    "system_configs": [
        ("self_register_enabled", "TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否开放邮箱自助注册'"),
        # 自助注册新手体验包（补列带 DEFAULT，存量行自动生效）
        ("register_gift_enabled", "TINYINT(1) NOT NULL DEFAULT 1 COMMENT '自助注册是否赠送新手体验包'"),
        ("register_gift_credit_quantity", "INT NOT NULL DEFAULT 1 COMMENT '赠送上线额度次数'"),
        ("register_gift_membership_days", "INT NOT NULL DEFAULT 7 COMMENT '赠送体验会员天数'"),
        ("mail_provider", "VARCHAR(20) NOT NULL DEFAULT 'debug' COMMENT '邮件服务商: debug/smtp'"),
        ("smtp_host", "VARCHAR(255) NULL COMMENT 'SMTP 主机'"),
        ("smtp_port", "INT NOT NULL DEFAULT 465 COMMENT 'SMTP 端口'"),
        ("smtp_user", "VARCHAR(255) NULL COMMENT 'SMTP 账号'"),
        ("smtp_password", "VARCHAR(255) NULL COMMENT 'SMTP 密码或授权码'"),
        ("smtp_from", "VARCHAR(255) NULL COMMENT '发件人地址'"),
        ("smtp_use_ssl", "TINYINT(1) NOT NULL DEFAULT 1 COMMENT 'True=SSL / False=STARTTLS'"),
        ("mail_debug_expose_code", "TINYINT(1) NOT NULL DEFAULT 1 COMMENT '调试模式接口返回验证码'"),
    ],
    # 兼容旧版短信验证码表：旧表以 phone 为主键外的必填列且无 email，
    # create_all 不会给已存在的表补列，必须在这里补齐（详见 _REQUIRED_COLUMN_MODIFICATIONS）
    "verification_codes": [
        ("email", "VARCHAR(255) NULL COMMENT '邮箱'"),
        ("attempts", "INT NOT NULL DEFAULT 0 COMMENT '已校验次数(防暴力破解)'"),
    ],
}

# 幂等加索引：表名 -> [(索引名, 列名), ...]
_REQUIRED_INDEXES: dict[str, list[tuple[str, str]]] = {
    "users": [("ix_users_email", "email")],
    "verification_codes": [("ix_verification_codes_email", "email")],
}

# 幂等加唯一索引：表名 -> [(索引名, 列名), ...]
# 注意：MySQL 唯一索引允许多行 NULL，因此给存量账号补 email 列后不会冲突
_REQUIRED_UNIQUE_INDEXES: dict[str, list[tuple[str, str]]] = {
    "users": [("uq_users_email", "email")],
}

# 幂等改列属性：表名 -> [(列名, MODIFY DDL, 目标 nullable), ...]
# 旧 verification_codes.phone 为 NOT NULL 且新模型不再写入，严格模式下 INSERT 会报
# "Field 'phone' doesn't have a default value"，必须放宽为可空。
_REQUIRED_COLUMN_MODIFICATIONS: dict[str, list[tuple[str, str, str]]] = {
    "verification_codes": [
        ("phone", "VARCHAR(20) NULL COMMENT '旧版手机号列(兼容)'", "YES"),
    ],
}


def ensure_schema(engine: Engine) -> None:
    """补齐缺失的列与索引（已存在则跳过，可重复执行）"""
    try:
        inspector = inspect(engine)
        existing_tables = set(inspector.get_table_names())
    except Exception as e:  # noqa: BLE001 数据库不可用时不应阻断启动
        logger.warning(f"[MIGRATE] 跳过表结构检查（无法连接数据库）: {e}")
        return

    with engine.begin() as conn:
        for table, columns in _REQUIRED_COLUMNS.items():
            if table not in existing_tables:
                continue  # 新表由 create_all 负责
            try:
                present = {c["name"] for c in inspect(engine).get_columns(table)}
            except Exception as e:  # noqa: BLE001
                logger.warning(f"[MIGRATE] 读取 {table} 列信息失败: {e}")
                continue
            for col_name, ddl in columns:
                if col_name in present:
                    continue
                logger.info(f"[MIGRATE] {table} 补列: {col_name}")
                try:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {ddl}"))
                except Exception as e:  # noqa: BLE001 单条失败不影响其他迁移
                    logger.error(f"[MIGRATE] {table} 补列 {col_name} 失败: {e}")

        # 改列属性（幂等）：仅在列存在且 nullable 与目标不一致时执行
        for table, mods in _REQUIRED_COLUMN_MODIFICATIONS.items():
            if table not in existing_tables:
                continue
            try:
                col_info = {c["name"]: c for c in inspect(engine).get_columns(table)}
            except Exception as e:  # noqa: BLE001
                logger.warning(f"[MIGRATE] 读取 {table} 列信息失败: {e}")
                continue
            for col_name, ddl, expected_nullable in mods:
                info = col_info.get(col_name)
                if not info:
                    continue  # 新表本来就没有该列，无需处理
                current_nullable = "YES" if info.get("nullable") else "NO"
                if current_nullable == expected_nullable:
                    continue
                logger.info(f"[MIGRATE] {table} 改列属性: {col_name} -> {expected_nullable}")
                try:
                    conn.execute(text(f"ALTER TABLE {table} MODIFY COLUMN {col_name} {ddl}"))
                except Exception as e:  # noqa: BLE001
                    logger.error(f"[MIGRATE] {table} 改列 {col_name} 失败: {e}")

        # 合并普通索引与唯一索引计划（同名表可同时存在两种索引）
        index_plan: dict[str, list[tuple[str, str, bool]]] = {}
        for table, indexes in _REQUIRED_INDEXES.items():
            index_plan.setdefault(table, []).extend((n, c, False) for n, c in indexes)
        for table, indexes in _REQUIRED_UNIQUE_INDEXES.items():
            index_plan.setdefault(table, []).extend((n, c, True) for n, c in indexes)

        for table, indexes in index_plan.items():
            if table not in existing_tables:
                continue
            try:
                present_idx = {i["name"] for i in inspect(engine).get_indexes(table)}
            except Exception as e:  # noqa: BLE001
                logger.warning(f"[MIGRATE] 读取 {table} 索引信息失败: {e}")
                continue
            for idx_name, col, unique in indexes:
                if idx_name in present_idx:
                    continue
                logger.info(f"[MIGRATE] {table} 补{'唯一' if unique else ''}索引: {idx_name}")
                clause = "CREATE UNIQUE INDEX" if unique else "CREATE INDEX"
                try:
                    conn.execute(text(f"{clause} {idx_name} ON {table} ({col})"))
                except Exception as e:  # noqa: BLE001
                    logger.error(f"[MIGRATE] {table} 补索引 {idx_name} 失败: {e}")
