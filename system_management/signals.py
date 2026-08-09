from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from .logging import client_ip
from .models import LoginLog


def _user_agent(request):
    return request.META.get("HTTP_USER_AGENT", "")[:500] if request else ""


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):
    LoginLog.objects.create(
        user=user,
        username=user.get_username(),
        result=LoginLog.Result.SUCCESS,
        ip_address=client_ip(request),
        user_agent=_user_agent(request),
    )


@receiver(user_logged_out)
def record_logout(sender, request, user, **kwargs):
    LoginLog.objects.create(
        user=user,
        username=user.get_username() if user else "",
        result=LoginLog.Result.LOGOUT,
        ip_address=client_ip(request),
        user_agent=_user_agent(request),
    )


@receiver(user_login_failed)
def record_failed_login(sender, credentials, request, **kwargs):
    LoginLog.objects.create(
        username=str(credentials.get("username", ""))[:150],
        result=LoginLog.Result.FAILED,
        ip_address=client_ip(request) if request else None,
        user_agent=_user_agent(request),
        message="账号或密码错误",
    )
