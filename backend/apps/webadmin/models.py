"""models 映射现有 MySQL `web_admin` 表。

全部 `managed = False`：表结构与种子数据由 `sql/schema.sql` 维护，
Django 只负责读写，不执行建表/删表。关联表 `sys_user_role` / `sys_role_menu`
使用原生 SQL 读写（复合主键，无自增 id）。
"""

from django.db import models


class SysUser(models.Model):
    id = models.BigAutoField(primary_key=True)
    username = models.CharField(max_length=64)
    password = models.CharField(max_length=128)
    nickname = models.CharField(max_length=64)
    email = models.CharField(max_length=128, null=True)
    phone = models.CharField(max_length=32, null=True)
    avatar = models.CharField(max_length=255, null=True)
    status = models.SmallIntegerField(default=1)
    remark = models.CharField(max_length=255, null=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)
    deleted = models.SmallIntegerField(default=0)

    class Meta:
        managed = False
        db_table = "sys_user"


class SysRole(models.Model):
    id = models.BigAutoField(primary_key=True)
    role_code = models.CharField(max_length=64)
    role_type = models.CharField(max_length=32, default="CUSTOM")
    role_name = models.CharField(max_length=64)
    status = models.SmallIntegerField(default=1)
    remark = models.CharField(max_length=255, null=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)
    deleted = models.SmallIntegerField(default=0)

    class Meta:
        managed = False
        db_table = "sys_role"


class SysMenu(models.Model):
    id = models.BigAutoField(primary_key=True)
    parent_id = models.BigIntegerField(default=0)
    menu_name = models.CharField(max_length=64)
    menu_type = models.SmallIntegerField()
    path = models.CharField(max_length=255, null=True)
    component = models.CharField(max_length=255, null=True)
    icon = models.CharField(max_length=64, null=True)
    perms = models.CharField(max_length=128, null=True)
    sort = models.IntegerField(default=0)
    visible = models.SmallIntegerField(default=1)
    status = models.SmallIntegerField(default=1)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "sys_menu"


class SysDictType(models.Model):
    id = models.BigAutoField(primary_key=True)
    dict_name = models.CharField(max_length=64)
    dict_type = models.CharField(max_length=64)
    status = models.SmallIntegerField(default=1)
    remark = models.CharField(max_length=255, null=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "sys_dict_type"


class SysDictData(models.Model):
    id = models.BigAutoField(primary_key=True)
    dict_type = models.CharField(max_length=64)
    dict_label = models.CharField(max_length=64)
    dict_value = models.CharField(max_length=64)
    sort = models.IntegerField(default=0)
    status = models.SmallIntegerField(default=1)
    remark = models.CharField(max_length=255, null=True)
    create_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "sys_dict_data"


class SysConfig(models.Model):
    id = models.BigAutoField(primary_key=True)
    config_name = models.CharField(max_length=128)
    config_key = models.CharField(max_length=128)
    config_value = models.CharField(max_length=512)
    remark = models.CharField(max_length=255, null=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "sys_config"


class SysOperLog(models.Model):
    id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=64)
    business_type = models.CharField(max_length=32)
    method = models.CharField(max_length=255)
    request_uri = models.CharField(max_length=255)
    request_method = models.CharField(max_length=16)
    operator_id = models.BigIntegerField(null=True)
    operator_name = models.CharField(max_length=64, null=True)
    operator_ip = models.CharField(max_length=64, null=True)
    params = models.TextField(null=True)
    status = models.SmallIntegerField(default=1)
    error_msg = models.TextField(null=True)
    cost_ms = models.BigIntegerField(default=0)
    create_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "sys_oper_log"


class SysNotice(models.Model):
    id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=128)
    content = models.TextField(null=True)
    notice_type = models.SmallIntegerField(default=1)
    status = models.SmallIntegerField(default=1)
    create_by = models.CharField(max_length=64, null=True)
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)
    deleted = models.SmallIntegerField(default=0)

    class Meta:
        managed = False
        db_table = "sys_notice"
