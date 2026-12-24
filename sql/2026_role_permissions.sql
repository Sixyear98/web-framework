-- 角色类型与权限点覆盖表升级脚本（已有库执行一次即可；新库请直接执行 schema.sql）
USE `web_admin`;

ALTER TABLE `sys_role`
    ADD COLUMN `role_type` VARCHAR(32) NOT NULL DEFAULT 'CUSTOM'
        COMMENT '角色类型：SUPER_ADMIN/SYSTEM_ADMIN/BUSINESS_ADMIN/MONITOR/AUDITOR/CUSTOM'
        AFTER `role_code`;

UPDATE `sys_role` SET `role_type` = 'SUPER_ADMIN' WHERE `role_code` = 'ADMIN';

CREATE TABLE IF NOT EXISTS `sys_role_permission`
(
    `role_id`   BIGINT UNSIGNED NOT NULL COMMENT '角色 ID',
    `perm_code` VARCHAR(128)    NOT NULL COMMENT '权限标识（对应 sys_menu.perms）',
    `effect`    VARCHAR(8)      NOT NULL COMMENT '生效方式：allow=开启 deny=屏蔽',
    PRIMARY KEY (`role_id`, `perm_code`)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4 COMMENT ='角色权限点覆盖表';
