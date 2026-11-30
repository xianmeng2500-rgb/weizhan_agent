-- 2026-11-30 应急迁移：短信版验证码表 -> 邮箱版
--
-- 现象：接口报 1054 Unknown column 'verification_codes.email' in 'field list'
-- 原因：verification_codes 表由旧版（短信）模型创建，字段是 phone；
--       create_all 只建新表、不给已存在的表补列，所以启动时没修好。
--
-- 用法：宝塔面板 / phpMyAdmin 选中对应数据库后执行。
--       若某条语句报 1060 Duplicate column 或 1061 Duplicate key，说明该列/索引已存在，跳过该行即可。
--       正常情况下【重启后端服务】后 app/utils/migrate.py 的 ensure_schema() 会自动完成，无需手工执行。

-- 先自查当前表结构（可选）
-- SHOW COLUMNS FROM verification_codes;
-- SHOW COLUMNS FROM users;
-- SHOW COLUMNS FROM system_configs;

-- 1) 验证码表：补 email、attempts；放宽旧 phone 列为可空；补 email 索引
ALTER TABLE verification_codes ADD COLUMN email VARCHAR(255) NULL COMMENT '邮箱' AFTER id;
ALTER TABLE verification_codes ADD COLUMN attempts INT NOT NULL DEFAULT 0 COMMENT '已校验次数(防暴力破解)' AFTER used;
ALTER TABLE verification_codes MODIFY COLUMN phone VARCHAR(20) NULL COMMENT '旧版手机号列(兼容)';
CREATE INDEX ix_verification_codes_email ON verification_codes (email);

-- 2) 用户表：补 email 及索引
ALTER TABLE users ADD COLUMN email VARCHAR(255) NULL COMMENT '邮箱(验证码注册/登录)';
CREATE INDEX ix_users_email ON users (email);
CREATE UNIQUE INDEX uq_users_email ON users (email);

-- 3) 系统配置表：补邮箱与注册开关列
ALTER TABLE system_configs ADD COLUMN self_register_enabled TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否开放邮箱自助注册';
ALTER TABLE system_configs ADD COLUMN mail_provider VARCHAR(20) NOT NULL DEFAULT 'debug' COMMENT '邮件服务商: debug/smtp';
ALTER TABLE system_configs ADD COLUMN smtp_host VARCHAR(255) NULL COMMENT 'SMTP 主机';
ALTER TABLE system_configs ADD COLUMN smtp_port INT NOT NULL DEFAULT 465 COMMENT 'SMTP 端口';
ALTER TABLE system_configs ADD COLUMN smtp_user VARCHAR(255) NULL COMMENT 'SMTP 账号';
ALTER TABLE system_configs ADD COLUMN smtp_password VARCHAR(255) NULL COMMENT 'SMTP 密码或授权码';
ALTER TABLE system_configs ADD COLUMN smtp_from VARCHAR(255) NULL COMMENT '发件人地址';
ALTER TABLE system_configs ADD COLUMN smtp_use_ssl TINYINT(1) NOT NULL DEFAULT 1 COMMENT 'True=SSL / False=STARTTLS';
ALTER TABLE system_configs ADD COLUMN mail_debug_expose_code TINYINT(1) NOT NULL DEFAULT 1 COMMENT '调试模式接口返回验证码';

-- 4) 验证（可选）
-- SHOW COLUMNS FROM verification_codes;
-- 应包含：id, email, phone(可空), code, purpose, expires_at, used, attempts, ip, created_at
