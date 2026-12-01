"""Dashboard placeholder for Sprint 5 until the grading workflow is implemented."""
from django.shortcuts import get_object_or_404, render

from accounts.decorators import role_required
from accounts.permissions import require_dean_for_dot
from dots.models import dot


@role_required("dean")
def sprint5_dashboard_view(request, dot_id=None):
    """Render an empty, honest dashboard; grading data must come from implemented services."""
    if dot_id is not None:
        current_dot = get_object_or_404(dot, id=dot_id)
    else:
        current_dot = dot.objects.order_by("-id").first()

    if current_dot:
        require_dean_for_dot(request.user, current_dot)

    context = {
        "active_sprint": 5,
        "current_dot": current_dot,
        "active_tab": request.GET.get("tab", "matrix"),
        "danh_sach_cham_diem": [],
        "danh_sach_hoi_dong": [],
        "kpi": {
            "tong_sv": 0,
            "da_cham_hd": 0,
            "da_cham_pb": 0,
            "da_cham_hdong": 0,
            "diem_tb_chung": 0,
        },
    }
    return render(request, "sprint5/dashboard.html", context)
