"""models 映射现有 MySQL `web_admin` 表。

全部 `managed = False`：表结构与种子数据由 `sql/schema.sql` 维护，
Django 只负责读写，不执行建表/删表。关联表 `sys_user_role` / `sys_role_menu`
使用原生 SQL 读写（复合主键，无自增 id）。

约定：
- 逻辑删除字段统一为 `deleted`（0=未删除，1=已删除），查询时需显式过滤；
- 状态字段统一为 `status`（1=启用，0=停用），登录与权限计算只认启用记录；
- `create_time` / `update_time` 由数据库或 ORM 自动维护。
"""

from django.db import models


class SysUser(models.Model):
    """系统用户表 `sys_user`。密码列存放 bcrypt 哈希，不存明文。"""

    # 主键
    id = models.BigAutoField(primary_key=True)
    # 登录账号（登录唯一凭证，业务层按 username + deleted=0 查找）
    username = models.CharField(max_length=64)
    # bcrypt 哈希后的密码串
    password = models.CharField(max_length=128)
    # 显示昵称
    nickname = models.CharField(max_length=64)
    # 邮箱 / 手机号 / 头像，均可为空
    email = models.CharField(max_length=128, null=True)
    phone = models.CharField(max_length=32, null=True)
    avatar = models.CharField(max_length=255, null=True)
    # 账号状态：1=启用，0=停用（停用后登录直接拒绝）
    status = models.SmallIntegerField(default=1)
    # 备注
    remark = models.CharField(max_length=255, null=True)
    # 创建/更新时间
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)
    # 逻辑删除标记：0=正常，1=已删除
    deleted = models.SmallIntegerField(default=0)

    class Meta:
        managed = False
        db_table = "sys_user"


class SysRole(models.Model):
    """系统角色表 `sys_role`。角色通过 `sys_user_role` 关联用户、`sys_role_menu` 关联菜单。"""

    # 主键
    id = models.BigAutoField(primary_key=True)
    # 角色编码（前端/权限判断使用的稳定标识）
    role_code = models.CharField(max_length=64)
    # 角色类型：SUPER_ADMIN / SYSTEM_ADMIN / BUSINESS_ADMIN / MONITOR / AUDITOR / CUSTOM
    # 用于 /system/role/types 计算默认菜单与默认权限
    role_type = models.CharField(max_length=32, default="CUSTOM")
    # 角色显示名称
    role_name = models.CharField(max_length=64)
    # 状态：1=启用，0=停用（停用角色不参与用户权限并集）
    status = models.SmallIntegerField(default=1)
    # 备注
    remark = models.CharField(max_length=255, null=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)
    # 逻辑删除标记：0=正常，1=已删除
    deleted = models.SmallIntegerField(default=0)

    class Meta:
        managed = False
        db_table = "sys_role"


class SysMenu(models.Model):
    """系统菜单/权限表 `sys_menu`。同时驱动动态路由与权限码（perms）来源。"""

    # 主键
    id = models.BigAutoField(primary_key=True)
    # 父菜单 ID，0 表示顶级菜单
    parent_id = models.BigIntegerField(default=0)
    # 菜单名称（前端侧边栏/面包屑展示）
    menu_name = models.CharField(max_length=64)
    # 菜单类型：1=目录，2=菜单，3=按钮（按钮不参与路由，只提供 perms 权限码）
    menu_type = models.SmallIntegerField()
    # 前端路由路径
    path = models.CharField(max_length=255, null=True)
    # 前端组件相对路径（映射 src/views/**/*.vue）
    component = models.CharField(max_length=255, null=True)
    # 菜单图标名
    icon = models.CharField(max_length=64, null=True)
    # 权限标识，如 system:user:list；v-permission 与后端鉴权均使用
    perms = models.CharField(max_length=128, null=True)
    # 同级排序值（升序）
    sort = models.IntegerField(default=0)
    # 是否在侧边栏可见：1=显示，0=隐藏
    visible = models.SmallIntegerField(default=1)
    # 状态：1=启用，0=停用（停用菜单不进入路由，其 perms 不计入角色基础权限）
    status = models.SmallIntegerField(default=1)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "sys_menu"


class SysDictType(models.Model):
    """字典类型表 `sys_dict_type`，定义一组字典的编码与名称。"""

    id = models.BigAutoField(primary_key=True)
    # 字典名称（展示用）
    dict_name = models.CharField(max_length=64)
    # 字典类型编码（唯一标识，关联 sys_dict_data.dict_type）
    dict_type = models.CharField(max_length=64)
    # 状态：1=启用，0=停用
    status = models.SmallIntegerField(default=1)
    remark = models.CharField(max_length=255, null=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "sys_dict_type"


class SysDictData(models.Model):
    """字典数据表 `sys_dict_data`，保存某个字典类型下的选项。"""

    id = models.BigAutoField(primary_key=True)
    # 所属字典类型编码
    dict_type = models.CharField(max_length=64)
    # 选项展示标签
    dict_label = models.CharField(max_length=64)
    # 选项实际值
    dict_value = models.CharField(max_length=64)
    # 排序值（升序）
    sort = models.IntegerField(default=0)
    # 状态：1=启用，0=停用
    status = models.SmallIntegerField(default=1)
    remark = models.CharField(max_length=255, null=True)
    create_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "sys_dict_data"


class SysConfig(models.Model):
    """系统参数表 `sys_config`，按 config_key 读写系统配置项。"""

    id = models.BigAutoField(primary_key=True)
    # 参数名称（展示用）
    config_name = models.CharField(max_length=128)
    # 参数键（唯一标识）
    config_key = models.CharField(max_length=128)
    # 参数值（字符串存储）
    config_value = models.CharField(max_length=512)
    remark = models.CharField(max_length=255, null=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "sys_config"


class SysOperLog(models.Model):
    """操作日志表 `sys_oper_log`，由 endpoint 装饰器在携带 log 参数时自动写入。"""

    id = models.BigAutoField(primary_key=True)
    # 操作标题，如「用户管理-新增」
    title = models.CharField(max_length=64)
    # 业务类型标识（如 INSERT / UPDATE / DELETE）
    business_type = models.CharField(max_length=32)
    # 处理该请求的视图函数全名（module.function）
    method = models.CharField(max_length=255)
    # 请求路径与 HTTP 方法
    request_uri = models.CharField(max_length=255)
    request_method = models.CharField(max_length=16)
    # 操作人信息（公开接口/未登录时为 NULL）
    operator_id = models.BigIntegerField(null=True)
    operator_name = models.CharField(max_length=64, null=True)
    operator_ip = models.CharField(max_length=64, null=True)
    # 请求参数序列化文本
    params = models.TextField(null=True)
    # 执行结果：1=成功，0=失败
    status = models.SmallIntegerField(default=1)
    # 失败时的错误信息
    error_msg = models.TextField(null=True)
    # 请求耗时（毫秒）
    cost_ms = models.BigIntegerField(default=0)
    create_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "sys_oper_log"


class SysNotice(models.Model):
    """业务公告表 `sys_notice`。"""

    id = models.BigAutoField(primary_key=True)
    # 公告标题
    title = models.CharField(max_length=128)
    # 公告正文
    content = models.TextField(null=True)
    # 公告类型：1=通知，2=公告（具体以业务约定为准）
    notice_type = models.SmallIntegerField(default=1)
    # 状态：1=发布/启用，0=关闭
    status = models.SmallIntegerField(default=1)
    # 创建人账号名
    create_by = models.CharField(max_length=64, null=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)
    # 逻辑删除标记：0=正常，1=已删除
    deleted = models.SmallIntegerField(default=0)

    class Meta:
        managed = False
        db_table = "sys_notice"
