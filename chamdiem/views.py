"""Sprint 5 report, assignment, grading, and workplace verification views."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils.dateparse import parse_date, parse_datetime
from django.utils import timezone

from accounts.decorators import role_required
from accounts.permissions import require_dean_for_dot, require_student_identity, require_lecturer_identity
from dots.models import dot
from hoso.models import ho_so
from organization.selectors import get_current_student, get_current_lecturer
from core.constants import DotTrangThai
from chamdiem.services import (FinalReportValidationError, sinh_vien_nop_bao_cao_cuoi,
                                GradingValidationError, luu_diem_thanh_phan,
                                ghi_nhan_xac_minh_noi_thuc_tap, AssignmentValidationError,
                                phan_cong_phan_bien, tao_hoi_dong_va_phan_cong)
from chamdiem.selectors import lay_cac_phieu_cham_cua_giang_vien, lay_du_lieu_phan_cong


@role_required("dean")
def sprint5_dashboard_view(request, dot_id=None):
    """Render an empty, honest dashboard; grading data must come from implemented services."""
    if dot_id is not None:
        current_dot = get_object_or_404(dot, id=dot_id)
    else:
        current_dot = dot.objects.filter(trang_thai=DotTrangThai.CHAM_DIEM).order_by("-id").first()
        if current_dot is None:
            current_dot = dot.objects.order_by("-id").first()

    if current_dot:
        require_dean_for_dot(request.user, current_dot)

    context = {
        "active_sprint": 5,
        "current_dot": current_dot,
        **(lay_du_lieu_phan_cong(current_dot) if current_dot else {
            "ho_so_chua_phan_cong": [], "giang_vien_cung_khoa": [],
            "danh_sach_hoi_dong_that": [], "dot_dang_mo_cham": False,
        }),
    }
    return render(request, "sprint5/dashboard.html", context)


@role_required("dean")
@require_POST
def truong_khoa_phan_cong_cham_action(request, dot_id):
    current_dot = get_object_or_404(dot, id=dot_id)
    actor = require_dean_for_dot(request.user, current_dot)
    try:
        if request.POST.get("loai_phan_cong") == "PHAN_BIEN":
            from organization.models import giang_vien
            reviewer = get_object_or_404(giang_vien, id=request.POST.get("giang_vien_id"))
            phan_cong_phan_bien(
                dot_obj=current_dot, ho_so_ids=[request.POST.get("ho_so_id")],
                giang_vien_obj=reviewer, nguoi_phan_cong=actor,
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, "Đã phân công giảng viên phản biện.")
        elif request.POST.get("loai_phan_cong") == "HOI_DONG":
            scheduled_at = parse_datetime(request.POST.get("thoi_gian_bao_ve", ""))
            if scheduled_at and timezone.is_naive(scheduled_at):
                scheduled_at = timezone.make_aware(scheduled_at, timezone.get_current_timezone())
            _council, assignments = tao_hoi_dong_va_phan_cong(
                dot_obj=current_dot, ten_hoi_dong=request.POST.get("ten_hoi_dong"),
                thoi_gian_bao_ve=scheduled_at, dia_diem=request.POST.get("dia_diem"),
                giang_vien_ids=request.POST.getlist("giang_vien_ids"),
                ho_so_ids=request.POST.getlist("ho_so_ids"),
                nguoi_phan_cong=actor, ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, f"Đã tạo hội đồng và phân công {len(assignments)} hồ sơ.")
        else:
            raise AssignmentValidationError("Loại phân công không hợp lệ.")
    except AssignmentValidationError as exc:
        messages.error(request, str(exc))
    except Exception:
        messages.error(request, "Chưa thể lưu phân công. Hãy kiểm tra tên hội đồng, danh sách và dữ liệu đã chọn.")
    return redirect("chamdiem:dashboard_dot", dot_id=current_dot.id)


@role_required("student")
@require_POST
def sinh_vien_nop_bao_cao_cuoi_action(request):
    """Accept a final report only for the authenticated student's own dossier."""
    student = get_current_student(request.user)
    if not student:
        raise PermissionDenied
    require_student_identity(request.user, student)

    dossier_id = request.POST.get("ho_so_id")
    dossier = get_object_or_404(
        ho_so.objects.select_related("dot", "sinh_vien__nguoi_dung"),
        id=dossier_id,
        sinh_vien=student,
    )
    try:
        report = sinh_vien_nop_bao_cao_cuoi(
            ho_so_obj=dossier,
            file_obj=request.FILES.get("file_bao_cao"),
            nguoi_thuc_hien=dossier.sinh_vien.nguoi_dung,
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        suffix = " Hệ thống ghi nhận hồ sơ nộp trễ hạn." if report.tre_han else ""
        messages.success(request, f"Đã nộp báo cáo cuối thành công.{suffix}")
    except FinalReportValidationError as exc:
        messages.error(request, str(exc))
    except Exception:
        messages.error(request, "Chưa thể lưu báo cáo lúc này. Vui lòng thử lại hoặc liên hệ hỗ trợ.")
    return redirect("/sinhvien/?step=4&sub=report")


@role_required("lecturer")
@require_POST
def giang_vien_luu_diem_action(request):
    lecturer = get_current_lecturer(request.user)
    if not lecturer:
        raise PermissionDenied
    require_lecturer_identity(request.user, lecturer)
    dossier = get_object_or_404(ho_so, id=request.POST.get("ho_so_id"))
    action = request.POST.get("action", "draft")
    component = request.POST.get("thanh_phan")
    try:
        if action == "verify":
            ghi_nhan_xac_minh_noi_thuc_tap(
                ho_so_obj=dossier, giang_vien_obj=lecturer,
                ket_qua=request.POST.get("ket_qua_xac_minh"),
                ghi_chu=request.POST.get("ghi_chu_xac_minh", ""),
                da_doi_chieu_ban_goc=request.POST.get("da_doi_chieu_ban_goc") == "on",
                ngay_doi_chieu=parse_date(request.POST.get("ngay_doi_chieu", "")),
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, "Đã lưu kết quả xác minh nơi thực tập.")
        else:
            luu_diem_thanh_phan(
                ho_so_obj=dossier, giang_vien_obj=lecturer,
                thanh_phan=component, diem=request.POST.get("diem"),
                nhan_xet=request.POST.get("nhan_xet", ""),
                gui_diem=(action == "submit"),
                da_doi_chieu_ban_goc=request.POST.get("da_doi_chieu_ban_goc") == "on",
                ngay_doi_chieu=parse_date(request.POST.get("ngay_doi_chieu", "")),
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            messages.success(request, "Đã gửi điểm chính thức và khóa phiếu." if action == "submit" else "Đã lưu bản nháp điểm.")
    except GradingValidationError as exc:
        messages.error(request, str(exc))
    except Exception:
        messages.error(request, "Chưa thể lưu thao tác chấm điểm lúc này.")
    return redirect("/giangvien/?tab=huongdan&sub=chamdiem")
