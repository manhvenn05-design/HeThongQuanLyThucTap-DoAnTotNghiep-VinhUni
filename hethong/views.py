"""Sprint 6 and system administration dashboards."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.permissions import require_dean_for_dot
from dots.models import dot
from dots.selectors import lay_dot_cho_truong_khoa
from core.constants import DotTrangThai
from organization.models import bo_mon, giang_vien
from chamdiem.services import FinalizationValidationError, chot_ket_qua_hang_loat
from hethong.selectors import lay_du_lieu_tong_hop_dot


@role_required("dean")
def sprint6_dashboard_view(request, dot_id=None):
    """Show the actual score matrix and closeout eligibility for one faculty batch."""
    if dot_id is not None:
        current_dot = get_object_or_404(dot, id=dot_id)
    else:
        current_dot = lay_dot_cho_truong_khoa(request, None, [DotTrangThai.CHAM_DIEM, DotTrangThai.HOAN_TAT])

    if current_dot:
        require_dean_for_dot(request.user, current_dot)

    context = {
        "active_sprint": 6,
        "active_tab": request.GET.get("tab", "summary"),
        "current_dot": current_dot,
        **(lay_du_lieu_tong_hop_dot(current_dot) if current_dot else {
            "danh_sach_ket_qua": [],
            "kpi": {"tong_ho_so": 0, "du_dieu_kien": 0,
                   "da_luu": 0, "can_hoan_thien": 0},
        }),
    }
    return render(request, "sprint6/dashboard.html", context)


@role_required("dean")
@require_POST
def chot_ket_qua_dot_action(request, dot_id):
    """Close only selected dossiers after service-level completeness checks."""
    current_dot = get_object_or_404(dot, id=dot_id)
    actor = require_dean_for_dot(request.user, current_dot)
    try:
        archived = chot_ket_qua_hang_loat(
            dot_obj=current_dot,
            ho_so_ids=request.POST.getlist("ho_so_ids"),
            nguoi_chot=actor,
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        messages.success(request, f"Đã tổng hợp và lưu {len(archived)} hồ sơ.")
    except FinalizationValidationError as exc:
        messages.error(request, str(exc))
    except (TypeError, ValueError):
        messages.error(request, "Danh sách hồ sơ không hợp lệ.")
    return redirect("hethong:sprint6_dashboard_dot", dot_id=current_dot.id)


@role_required("admin")
def quantri_view(request):
    """System administration dashboard with live catalog counts."""
    context = {
        "active_sprint": 7,
        "tong_so_gv": giang_vien.objects.count(),
        "tong_so_bo_mon": bo_mon.objects.count(),
    }
    return render(request, "quantri/dashboard.html", context)
