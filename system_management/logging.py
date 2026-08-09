from .models import OperationLog


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    value = forwarded.split(",", 1)[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    return value or None


def log_operation(request, action, target="", detail=""):
    return OperationLog.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        action=action,
        target=str(target)[:200],
        detail=str(detail),
        ip_address=client_ip(request),
    )
