-- ============================================================================
-- web-framework 后台管理系统数据库脚本
--
-- 使用方式：人工执行一次即可（不接入 DatabaseManager 自动执行）。
-- 原因见 common-module/mybatis-sharding/mybatis-sharding-usage.md 第 9 节 Q3：
-- 生产环境的表结构应由迁移工具/运维脚本直接对物理库执行，业务代码只处理 DML。
--
-- 字符集：utf8mb4，兼容 emoji 与多字节字符。
-- ============================================================================

CREATE DATABASE IF NOT EXISTS `web_admin` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE `web_admin`;

-- ----------------------------------------------------------------------------
-- 用户表
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_user`
(
    `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '用户 ID',
    `username`    VARCHAR(64)     NOT NULL COMMENT '登录账号',
    `password`    VARCHAR(128)    NOT NULL COMMENT '密码（BCrypt 加密）',
    `nickname`    VARCHAR(64)     NOT NULL COMMENT '昵称',
    `email`       VARCHAR(128)    DEFAULT NULL COMMENT '邮箱',
    `phone`       VARCHAR(32)     DEFAULT NULL COMMENT '手机号',
    `avatar`      VARCHAR(255)    DEFAULT NULL COMMENT '头像地址',
    `status`      TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1=启用 0=停用',
    `remark`      VARCHAR(255)    DEFAULT NULL COMMENT '备注',
    `create_time` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `update_time` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    `deleted`     TINYINT         NOT NULL DEFAULT 0 COMMENT '逻辑删除：1=已删除 0=未删除',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_username` (`username`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='系统用户表';

-- ----------------------------------------------------------------------------
-- 角色表
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_role`
(
    `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '角色 ID',
    `role_code`   VARCHAR(64)     NOT NULL COMMENT '角色编码（如 ADMIN）',
    `role_type`   VARCHAR(32)     NOT NULL DEFAULT 'CUSTOM' COMMENT '角色类型：SUPER_ADMIN/SYSTEM_ADMIN/BUSINESS_ADMIN/MONITOR/AUDITOR/CUSTOM',
    `role_name`   VARCHAR(64)     NOT NULL COMMENT '角色名称',
    `status`      TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1=启用 0=停用',
    `remark`      VARCHAR(255)    DEFAULT NULL COMMENT '备注',
    `create_time` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `update_time` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    `deleted`     TINYINT         NOT NULL DEFAULT 0 COMMENT '逻辑删除：1=已删除 0=未删除',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_role_code` (`role_code`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='角色表';

-- ----------------------------------------------------------------------------
-- 用户-角色关联表
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_user_role`
(
    `user_id` BIGINT UNSIGNED NOT NULL COMMENT '用户 ID',
    `role_id` BIGINT UNSIGNED NOT NULL COMMENT '角色 ID',
    PRIMARY KEY (`user_id`, `role_id`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='用户角色关联表';

-- ----------------------------------------------------------------------------
-- 菜单表（含目录/菜单/按钮三级类型，按钮权限用 perms 字段承载）
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_menu`
(
    `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '菜单 ID',
    `parent_id`   BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '父菜单 ID，0 表示根节点',
    `menu_name`   VARCHAR(64)     NOT NULL COMMENT '菜单/按钮名称',
    `menu_type`   TINYINT         NOT NULL COMMENT '类型：1=目录 2=菜单 3=按钮',
    `path`        VARCHAR(255)    DEFAULT NULL COMMENT '前端路由 path（目录/菜单）',
    `component`   VARCHAR(255)    DEFAULT NULL COMMENT '前端组件路径（菜单）',
    `icon`        VARCHAR(64)     DEFAULT NULL COMMENT '图标',
    `perms`       VARCHAR(128)    DEFAULT NULL COMMENT '权限标识（如 system:user:add），按钮/菜单校验用',
    `sort`        INT             NOT NULL DEFAULT 0 COMMENT '排序号，越小越靠前',
    `visible`     TINYINT         NOT NULL DEFAULT 1 COMMENT '是否显示：1=显示 0=隐藏',
    `status`      TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1=启用 0=停用',
    `create_time` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `update_time` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_parent_id` (`parent_id`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='菜单/路由/按钮权限表';

-- ----------------------------------------------------------------------------
-- 角色-菜单关联表
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_role_menu`
(
    `role_id` BIGINT UNSIGNED NOT NULL COMMENT '角色 ID',
    `menu_id` BIGINT UNSIGNED NOT NULL COMMENT '菜单 ID',
    PRIMARY KEY (`role_id`, `menu_id`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='角色菜单关联表';

-- ----------------------------------------------------------------------------
-- 角色权限点覆盖表：在角色菜单权限基础上，为指定角色单独开启/屏蔽某个权限点
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_role_permission`
(
    `role_id`   BIGINT UNSIGNED NOT NULL COMMENT '角色 ID',
    `perm_code` VARCHAR(128)    NOT NULL COMMENT '权限标识（对应 sys_menu.perms）',
    `effect`    VARCHAR(8)      NOT NULL COMMENT '生效方式：allow=开启 deny=屏蔽',
    PRIMARY KEY (`role_id`, `perm_code`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='角色权限点覆盖表';

-- ----------------------------------------------------------------------------
-- 字典类型表
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_dict_type`
(
    `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '字典类型 ID',
    `dict_name`   VARCHAR(64)     NOT NULL COMMENT '字典名称',
    `dict_type`   VARCHAR(64)     NOT NULL COMMENT '字典类型编码（如 sys_user_status）',
    `status`      TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1=启用 0=停用',
    `remark`      VARCHAR(255)    DEFAULT NULL COMMENT '备注',
    `create_time` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `update_time` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_dict_type` (`dict_type`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='字典类型表';

-- ----------------------------------------------------------------------------
-- 字典数据表
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_dict_data`
(
    `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '字典数据 ID',
    `dict_type`   VARCHAR(64)     NOT NULL COMMENT '所属字典类型编码',
    `dict_label`  VARCHAR(64)     NOT NULL COMMENT '字典标签（展示用）',
    `dict_value`  VARCHAR(64)     NOT NULL COMMENT '字典键值（存储用）',
    `sort`        INT             NOT NULL DEFAULT 0 COMMENT '排序号',
    `status`      TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1=启用 0=停用',
    `remark`      VARCHAR(255)    DEFAULT NULL COMMENT '备注',
    `create_time` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_dict_type` (`dict_type`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='字典数据表';

-- ----------------------------------------------------------------------------
-- 参数配置表
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_config`
(
    `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '参数 ID',
    `config_name`   VARCHAR(128)    NOT NULL COMMENT '参数名称',
    `config_key`    VARCHAR(128)    NOT NULL COMMENT '参数键名',
    `config_value`  VARCHAR(512)    NOT NULL COMMENT '参数键值',
    `remark`        VARCHAR(255)    DEFAULT NULL COMMENT '备注',
    `create_time`   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `update_time`   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_config_key` (`config_key`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='系统参数配置表';

-- ----------------------------------------------------------------------------
-- 操作日志表（由 AOP 自动写入，业务代码不手写）
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_oper_log`
(
    `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '日志 ID',
    `title`         VARCHAR(64)     NOT NULL COMMENT '操作模块标题',
    `business_type` VARCHAR(32)     NOT NULL COMMENT '业务类型：INSERT/UPDATE/DELETE/EXPORT/IMPORT/OTHER',
    `method`        VARCHAR(255)    NOT NULL COMMENT '方法全限定名',
    `request_uri`   VARCHAR(255)    NOT NULL COMMENT '请求 URI',
    `request_method`VARCHAR(16)     NOT NULL COMMENT 'HTTP 方法',
    `operator_id`   BIGINT UNSIGNED DEFAULT NULL COMMENT '操作人用户 ID',
    `operator_name` VARCHAR(64)     DEFAULT NULL COMMENT '操作人账号',
    `operator_ip`   VARCHAR(64)     DEFAULT NULL COMMENT '操作人 IP',
    `params`        TEXT            DEFAULT NULL COMMENT '请求参数（JSON）',
    `status`        TINYINT         NOT NULL DEFAULT 1 COMMENT '结果：1=成功 0=失败',
    `error_msg`     TEXT            DEFAULT NULL COMMENT '失败时的异常信息',
    `cost_ms`       BIGINT          NOT NULL DEFAULT 0 COMMENT '耗时（毫秒）',
    `create_time`   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '操作时间',
    PRIMARY KEY (`id`),
    KEY `idx_create_time` (`create_time`),
    KEY `idx_operator_id` (`operator_id`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='操作日志表';

-- ----------------------------------------------------------------------------
-- 公告表（业务管理示例模块：查询/新增/修改/删除/导入/导出 的模板）
-- ----------------------------------------------------------------------------
CREATE TABLE `sys_notice`
(
    `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '公告 ID',
    `title`         VARCHAR(128)    NOT NULL COMMENT '公告标题',
    `content`       TEXT            DEFAULT NULL COMMENT '公告内容',
    `notice_type`   TINYINT         NOT NULL DEFAULT 1 COMMENT '类型：1=通知 2=公告',
    `status`        TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1=正常 0=关闭',
    `create_by`     VARCHAR(64)     DEFAULT NULL COMMENT '创建人账号',
    `create_time`   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `update_time`   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    `deleted`       TINYINT         NOT NULL DEFAULT 0 COMMENT '逻辑删除：1=已删除 0=未删除',
    PRIMARY KEY (`id`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='公告表（业务管理示例）';

-- ============================================================================
-- 初始化数据：超级管理员、管理员角色、示例菜单
-- 默认密码均为 admin123，BCrypt 加密串（生产环境务必登录后立即修改）。
-- ============================================================================

INSERT INTO `sys_role` (`id`, `role_code`, `role_type`, `role_name`, `remark`)
VALUES (1, 'ADMIN', 'SUPER_ADMIN', '超级管理员', '拥有全部权限，内置角色不可删除');

INSERT INTO `sys_user` (`id`, `username`, `password`, `nickname`, `remark`)
VALUES (1, 'admin', '$2a$10$bU1M5Olq.PnSnYp3PrXKs.cAhcxFX.WjGLmF4v8X7YrXtiloceyjm', '系统管理员', '初始账号，密码 admin123');

INSERT INTO `sys_user_role` (`user_id`, `role_id`)
VALUES (1, 1);

-- 一级目录：系统管理
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (1, 0, '系统管理', 1, '/system', NULL, 'system', NULL, 1);

-- 二级菜单：用户管理 + 按钮权限
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (10, 1, '用户管理', 2, 'user', 'system/user/index', 'user', 'system:user:list', 1);
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `perms`, `sort`)
VALUES (101, 10, '新增用户', 3, 'system:user:add', 1),
       (102, 10, '修改用户', 3, 'system:user:edit', 2),
       (103, 10, '删除用户', 3, 'system:user:remove', 3);

-- 二级菜单：角色管理 + 按钮权限
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (11, 1, '角色管理', 2, 'role', 'system/role/index', 'role', 'system:role:list', 2);
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `perms`, `sort`)
VALUES (111, 11, '新增角色', 3, 'system:role:add', 1),
       (112, 11, '修改角色', 3, 'system:role:edit', 2),
       (113, 11, '删除角色', 3, 'system:role:remove', 3);

-- 二级菜单：菜单管理 + 按钮权限
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (12, 1, '菜单管理', 2, 'menu', 'system/menu/index', 'menu', 'system:menu:list', 3);
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `perms`, `sort`)
VALUES (121, 12, '新增菜单', 3, 'system:menu:add', 1),
       (122, 12, '修改菜单', 3, 'system:menu:edit', 2),
       (123, 12, '删除菜单', 3, 'system:menu:remove', 3);

-- 二级菜单：参数配置 + 按钮权限
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (13, 1, '参数配置', 2, 'config', 'system/config/index', 'config', 'system:config:list', 4);
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `perms`, `sort`)
VALUES (131, 13, '新增参数', 3, 'system:config:add', 1),
       (132, 13, '修改参数', 3, 'system:config:edit', 2),
       (133, 13, '删除参数', 3, 'system:config:remove', 3);

-- 二级菜单：字典管理（字典数据页由字典类型页跳转，不单独挂路由） + 按钮权限
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (14, 1, '字典管理', 2, 'dict', 'system/dict/type/index', 'dict', 'system:dict:list', 5);
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `perms`, `sort`)
VALUES (141, 14, '新增字典', 3, 'system:dict:add', 1),
       (142, 14, '修改字典', 3, 'system:dict:edit', 2),
       (143, 14, '删除字典', 3, 'system:dict:remove', 3);

-- 二级菜单：操作日志（只读，无按钮权限）
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (15, 1, '操作日志', 2, 'log', 'system/log/index', 'log', 'system:log:list', 6);

-- 二级菜单：后台发布 + 执行发布按钮权限（一级页签，位于业务管理之后）
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (16, 0, '后台发布', 2, 'release', 'system/release/index', 'release', 'system:release:list', 3);
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `perms`, `sort`)
VALUES (161, 16, '执行发布', 3, 'system:release:execute', 1);

-- 一级目录：业务管理
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (2, 0, '业务管理', 1, '/business', NULL, 'business', NULL, 2);

-- 二级菜单：公告管理 + 按钮权限（含导入导出）
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (20, 2, '公告管理', 2, 'notice', 'business/notice/index', 'notice', 'business:notice:list', 1);
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `perms`, `sort`)
VALUES (201, 20, '新增公告', 3, 'business:notice:add', 1),
       (202, 20, '修改公告', 3, 'business:notice:edit', 2),
       (203, 20, '删除公告', 3, 'business:notice:remove', 3),
       (204, 20, '导出公告', 3, 'business:notice:export', 4),
       (205, 20, '导入公告', 3, 'business:notice:import', 5);

-- 一级目录：监控
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (3, 0, '监控', 1, '/monitor', NULL, 'monitor', NULL, 4);

-- 二级菜单：在线用户 + 强退按钮权限
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (30, 3, '在线用户', 2, 'online', 'monitor/online/index', 'online', 'monitor:online:list', 1);
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `perms`, `sort`)
VALUES (301, 30, '强制下线', 3, 'monitor:online:forceLogout', 1);

-- 二级菜单：服务器监控（只读，无按钮权限）
INSERT INTO `sys_menu` (`id`, `parent_id`, `menu_name`, `menu_type`, `path`, `component`, `icon`, `perms`, `sort`)
VALUES (31, 3, '服务器监控', 2, 'server', 'monitor/server/index', 'server', 'monitor:server:view', 2);

-- 超级管理员角色拥有全部菜单
INSERT INTO `sys_role_menu` (`role_id`, `menu_id`)
SELECT 1, `id` FROM `sys_menu`;
