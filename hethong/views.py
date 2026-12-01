"""Sprint 6 and system administration dashboards."""
from django.shortcuts import get_object_or_404, render

from accounts.decorators import role_required
from accounts.permissions import require_dean_for_dot
from dots.models import dot
from organization.models import bo_mon, giang_vien


@role_required("dean")
def sprint6_dashboard_view(request, dot_id=None):
    """Render an empty, honest dashboard until Sprint 6 workflows are implemented."""
    if dot_id is not None:
        current_dot = get_object_or_404(dot, id=dot_id)
    else:
        current_dot = dot.objects.order_by("-id").first()

    if current_dot:
        require_dean_for_dot(request.user, current_dot)

    context = {
        "active_sprint": 6,
        "active_tab": request.GET.get("tab", "summary"),
        "current_dot": current_dot,
        "danh_sach_ket_qua": [],
        "kpi": {
            "tong_sv": 0,
            "du_dieu_kien": 0,
            "gioi_xuat_sac": 0,
            "ty_le_hoan_thanh": 0,
        },
    }
    return render(request, "sprint6/dashboard.html", context)


@role_required("admin")
def quantri_view(request):
    """System administration dashboard with live catalog counts."""
    context = {
        "active_sprint": 7,
        "tong_so_gv": giang_vien.objects.count(),
        "tong_so_bo_mon": bo_mon.objects.count(),
    }
    return render(request, "quantri/dashboard.html", context)
