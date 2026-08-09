import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name="LoginLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("username", models.CharField(blank=True, max_length=150, verbose_name="登录账号")),
                ("result", models.CharField(choices=[("success", "成功"), ("failed", "失败"), ("logout", "退出")], max_length=20, verbose_name="结果")),
                ("ip_address", models.GenericIPAddressField(blank=True, null=True, verbose_name="IP 地址")),
                ("user_agent", models.CharField(blank=True, max_length=500, verbose_name="客户端")),
                ("message", models.CharField(blank=True, max_length=255, verbose_name="说明")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="时间")),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="login_logs", to=settings.AUTH_USER_MODEL, verbose_name="用户")),
            ],
            options={"verbose_name": "登录日志", "verbose_name_plural": "登录日志", "ordering": ("-created_at",)},
        ),
        migrations.CreateModel(
            name="OperationLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=40, verbose_name="操作类型")),
                ("target", models.CharField(blank=True, max_length=200, verbose_name="操作对象")),
                ("detail", models.TextField(blank=True, verbose_name="操作说明")),
                ("ip_address", models.GenericIPAddressField(blank=True, null=True, verbose_name="IP 地址")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="操作时间")),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="operation_logs", to=settings.AUTH_USER_MODEL, verbose_name="操作人")),
            ],
            options={"verbose_name": "操作日志", "verbose_name_plural": "操作日志", "ordering": ("-created_at",)},
        ),
    ]
