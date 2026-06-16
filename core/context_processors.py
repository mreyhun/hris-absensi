from accounts.models import User
from leaves.models import LeaveRequest


def pending_approvals(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {}
    if user.role == User.ROLE_MANAGER and hasattr(user, "employee"):
        count = LeaveRequest.objects.filter(
            employee__manager=user.employee, status=LeaveRequest.STATUS_PENDING
        ).count()
        return {"pending_badge": count}
    if user.role == User.ROLE_HR:
        count = LeaveRequest.objects.filter(status=LeaveRequest.STATUS_PENDING).count()
        return {"pending_badge": count}
    return {}
