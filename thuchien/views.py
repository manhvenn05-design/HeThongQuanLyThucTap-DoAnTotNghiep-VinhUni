"""
Tầng Views cho app thuchien (Giai đoạn 4: Thực hiện & Minh chứng - UC16, UC17, UC18, UC31).
Tuân thủ kiến trúc phân tầng Django MVT:
- Views mỏng, ủy quyền logic cho selectors và services.
- Nhận request, gọi service xử lý, phản hồi flash messages và redirect.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.files.storage import FileSystemStorage
from django.db.models import Q
from django.http import FileResponse, Http404
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from accounts.decorators import role_required
from accounts.permissions import (
    require_dean_for_dot,
    require_lecturer_identity,
    require_student_identity,
)
from core.constants import DotTrangThai, HoSoTrangThai, MinhChungLoai, MaVaiTro
from dots.models import dot, dot_moc_thoi_gian
from dots.selectors import lay_dot_cho_truong_khoa
from organization.models import giang_vien, sinh_vien
from organization.selectors import lay_ho_so_cua_sinh_vien
from accounts.selectors import get_nguoi_dung_by_identifier
from hoso.models import ho_so
from thuchien.models import minh_chung, tep_dinh_kem
from thuchien.selectors import (
    lay_dot_thuc_hien,
    lay_du_lieu_dashboard_sprint4,
    lay_cac_moc_qua_han_chua_nop,
)
from thuchien.services import (
    ProgressValidationError,
    sinh_vien_nop_minh_chung,
    sinh_vien_cap_nhat_noi_thuc_tap,
    gvhd_nhan_xet_minh_chung,
    truong_khoa_nhac_nho_tien_do,
    chuyen_sang_giai_doan_cham_diem,
)
from thuchien.services.progress_service import TRANG_THAI_DOT_CAP_NHAT_NOI_THUC_TAP


def _lay_nguoi_dung_cua_request(request):
    """Lấy hồ sơ nghiệp vụ gắn với tài khoản đã đăng nhập, không dùng người mẫu thay thế."""
    if not request.user.is_authenticated:
        return None
    return (
        get_nguoi_dung_by_identifier(request.user.username)
        or get_nguoi_dung_by_identifier(request.user.email or "")
    )


def _lay_sinh_vien_cua_request(request):
    nguoi_dung = _lay_nguoi_dung_cua_request(request)
    if not nguoi_dung:
        return None
    return sinh_vien.objects.filter(nguoi_dung=nguoi_dung).select_related("nguoi_dung").first()


def _lay_giang_vien_cua_request(request):
    nguoi_dung = _lay_nguoi_dung_cua_request(request)
    if not nguoi_dung:
        return None
    return giang_vien.objects.filter(nguoi_dung=nguoi_dung).select_related("nguoi_dung", "khoa").first()


def _kiem_tra_truong_khoa(request, dot_obj):
    """Chỉ Trưởng khoa có vai trò còn hiệu lực trong đúng khoa mới được thao tác."""
    if request.user.is_superuser:
        return _lay_nguoi_dung_cua_request(request)

    nguoi_dung = _lay_nguoi_dung_cua_request(request)
    if not nguoi_dung:
        raise PermissionDenied

    ngay_hien_tai = timezone.localdate()
    co_quyen = nguoi_dung.phan_quyen_vai_tro.filter(
        vai_tro__ma_vai_tro=MaVaiTro.TRUONG_KHOA,
        khoa=dot_obj.khoa,
        hieu_luc_tu__lte=ngay_hien_tai,
    ).filter(
        Q(hieu_luc_den__isnull=True) | Q(hieu_luc_den__gte=ngay_hien_tai)
    ).exists()
    if not co_quyen:
        raise PermissionDenied
    return nguoi_dung


def _duoc_tai_tep_minh_chung(request, tep):
    if request.user.is_superuser:
        return True

    nguoi_dung = _lay_nguoi_dung_cua_request(request)
    if not nguoi_dung:
        return False

    ho_so_obj = tep.minh_chung.ho_so
    if ho_so_obj.sinh_vien.nguoi_dung_id == nguoi_dung.id:
        return True
    if ho_so_obj.giang_vien_huong_dan_id and ho_so_obj.giang_vien_huong_dan.nguoi_dung_id == nguoi_dung.id:
        return True

    try:
        _kiem_tra_truong_khoa(request, ho_so_obj.dot)
        return True
    except PermissionDenied:
        return False


@role_required("dean")
def sprint4_dashboard_view(request, dot_id=None):
    """
    Màn hình Bảng điều khiển Giám sát tiến độ & Minh chứng đồ án toàn khoa (Dành cho Trưởng khoa - UC18, UC31).
    """
    dot_obj = lay_dot_cho_truong_khoa(request, dot_id, [DotTrangThai.THUC_HIEN])
    if dot_id and not dot_obj:
        raise Http404("Không tìm thấy đợt được yêu cầu.")
    if not dot_obj:
        return redirect("sprint1_dashboard")

    _kiem_tra_truong_khoa(request, dot_obj)

    q = request.GET.get("q", "").strip()
    lop_filter = request.GET.get("lop", "").strip()
    gv_filter = request.GET.get("gv", "").strip()
    status_filter = request.GET.get("status", "all").strip()

    data = lay_du_lieu_dashboard_sprint4(
        dot_obj=dot_obj,
        q=q,
        lop_filter=lop_filter,
        gv_filter=gv_filter,
        status_filter=status_filter
    )

    context = {
        "active_sprint": 4,
        "current_dot": dot_obj,
        **data
    }
    return render(request, "sprint4/dashboard.html", context)


@role_required("student")
@require_POST
def sinh_vien_nop_minh_chung_action(request):
    """
    Sinh viên nộp minh chứng tiến độ hoặc tải lên báo cáo (UC16).
    """
    sv = _lay_sinh_vien_cua_request(request)
    if not sv:
        raise PermissionDenied
    require_student_identity(request.user, sv)

    hs = lay_ho_so_cua_sinh_vien(sv, HoSoTrangThai.DANG_THUC_HIEN)
    # Chỉ nhận thao tác tiến độ khi đợt của chính hồ sơ đang ở giai đoạn thực hiện.
    if not hs or hs.dot.trang_thai != DotTrangThai.THUC_HIEN:
        raise PermissionDenied

    moc_id = request.POST.get("moc_id")
    loai = request.POST.get("loai", MinhChungLoai.TIEN_DO)
    ghi_chu = request.POST.get("ghi_chu", "").strip()
    file_upload = request.FILES.get("file_minh_chung")
    link_url = request.POST.get("link_url", "").strip()

    moc_obj = None
    if moc_id:
        if not moc_id.isdigit():
            messages.error(request, "Mốc thời gian không hợp lệ.")
            return redirect("/sinhvien/?step=3&sub=logs")
        moc_obj = dot_moc_thoi_gian.objects.filter(id=int(moc_id), dot=hs.dot).first()
        if not moc_obj:
            messages.error(request, "Mốc thời gian không thuộc đợt của hồ sơ.")
            return redirect("/sinhvien/?step=3&sub=logs")

    file_name = None
    file_path = None
    if link_url:
        file_name = f"Liên kết tài liệu / Mã nguồn Git ({link_url[:40]}...)"
        file_path = link_url

    nguoi_dung = sv.nguoi_dung
    ip = request.META.get("REMOTE_ADDR")

    try:
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=hs,
            moc_obj=moc_obj,
            loai=loai,
            ghi_chu=ghi_chu,
            file_obj=file_upload,
            file_name=file_name,
            file_path=file_path,
            nguoi_thuc_hien=nguoi_dung,
            ip_address=ip
        )
        tre_text = " (Hệ thống ghi nhận nộp trễ hạn)" if mc.tre_han else ""
        messages.success(request, f"Nộp minh chứng tiến độ thành công!{tre_text} Hồ sơ đã gửi đến GVHD phụ trách.")
    except ProgressValidationError as e:
        messages.error(request, f"Không thể nộp minh chứng: {str(e)}")
    except Exception as e:
        messages.error(request, f"Lỗi hệ thống khi nộp minh chứng: {str(e)}")

    return redirect("/sinhvien/?step=3&sub=logs")


@role_required("student")
@require_POST
def sinh_vien_luu_noi_thuc_tap_action(request):
    """
    Sinh viên cập nhật thông tin đơn vị thực tập doanh nghiệp (UC16, UC31).
    """
    sv = _lay_sinh_vien_cua_request(request)
    if not sv:
        raise PermissionDenied
    require_student_identity(request.user, sv)

    hs = lay_ho_so_cua_sinh_vien(sv)
    # Khai báo đơn vị thực tập mở từ giai đoạn Chốt đề tài đến hết giai đoạn Thực hiện.
    if not hs or hs.dot.trang_thai not in TRANG_THAI_DOT_CAP_NHAT_NOI_THUC_TAP:
        raise PermissionDenied

    ten_don_vi = request.POST.get("ten_don_vi", "").strip()
    nguoi_xac_nhan = request.POST.get("nguoi_xac_nhan", "").strip()
    chuc_vu = request.POST.get("chuc_vu", "").strip()
    so_dien_thoai = request.POST.get("so_dien_thoai", "").strip()
    email = request.POST.get("email", "").strip()
    dia_chi = request.POST.get("dia_chi", "").strip()

    nguoi_dung = sv.nguoi_dung
    ip = request.META.get("REMOTE_ADDR")

    try:
        sinh_vien_cap_nhat_noi_thuc_tap(
            ho_so_obj=hs,
            ten_don_vi=ten_don_vi,
            nguoi_xac_nhan=nguoi_xac_nhan,
            chuc_vu=chuc_vu,
            so_dien_thoai=so_dien_thoai,
            email=email,
            dia_chi=dia_chi,
            nguoi_thuc_hien=nguoi_dung,
            ip_address=ip
        )
        messages.success(request, f"Đã lưu thành công thông tin đơn vị thực tập: '{ten_don_vi}'!")
    except ProgressValidationError as e:
        messages.error(request, f"Không thể lưu thông tin: {str(e)}")
    except Exception as e:
        messages.error(request, f"Lỗi hệ thống: {str(e)}")

    return redirect("/sinhvien/?step=3&sub=enterprise")


@role_required("lecturer")
@require_POST
def gvhd_nhan_xet_action(request, minh_chung_id):
    """
    Giảng viên hướng dẫn ghi nhận xét, đánh giá cho một minh chứng của sinh viên (UC17).
    """
    mc = get_object_or_404(minh_chung, id=minh_chung_id)
    gv = _lay_giang_vien_cua_request(request)
    if not gv:
        raise PermissionDenied
    require_lecturer_identity(request.user, gv)

    noi_dung = request.POST.get("noi_dung", "").strip()
    nguoi_dung = gv.nguoi_dung
    ip = request.META.get("REMOTE_ADDR")

    try:
        gvhd_nhan_xet_minh_chung(
            minh_chung_obj=mc,
            giang_vien_obj=gv,
            noi_dung=noi_dung,
            nguoi_thuc_hien=nguoi_dung,
            ip_address=ip
        )
        messages.success(request, f"Đã lưu nhận xét đánh giá tiến độ cho sinh viên {mc.ho_so.sinh_vien.nguoi_dung.ho_ten}!")
    except ProgressValidationError as e:
        messages.error(request, f"Không thể gửi nhận xét: {str(e)}")
    except Exception as e:
        messages.error(request, f"Lỗi lưu nhận xét: {str(e)}")

    referer = request.META.get("HTTP_REFERER")
    if referer and url_has_allowed_host_and_scheme(
        referer,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(referer)
    return redirect("/giangvien/?tab=huongdan&sub=tiendo")


@role_required("dean")
@require_POST
def truong_khoa_nhac_nho_action(request, dot_id):
    """
    Trưởng khoa gửi nhắc nhở / cảnh báo tiến độ hàng loạt cho sinh viên chưa nộp hoặc nộp trễ (UC18).
    """
    dot_obj = get_object_or_404(dot, id=dot_id)
    nguoi_dung = _kiem_tra_truong_khoa(request, dot_obj)
    ip = request.META.get("REMOTE_ADDR")

    raw_ids = request.POST.getlist("ho_so_ids")
    single_id = request.POST.get("ho_so_id")
    if single_id and single_id not in raw_ids:
        raw_ids.append(single_id)

    ho_so_ids = [int(i) for i in raw_ids if str(i).isdigit()]
    loi_nhan = request.POST.get("loi_nhan", "").strip()

    if not ho_so_ids:
        # Mặc định chỉ nhắc hồ sơ đã quá hạn một mốc tiến độ mà chưa có lần nộp
        # gắn với chính mốc đó; không nhắc sinh viên trước hạn hoặc theo lịch sử rỗng.
        ho_so_ids = sorted(lay_cac_moc_qua_han_chua_nop(dot_obj).keys())

    # Chỉ gửi nhắc nhở cho hồ sơ trong chính đợt đang mở trên màn hình.
    ho_so_ids = list(ho_so.objects.filter(dot=dot_obj, id__in=ho_so_ids).values_list("id", flat=True))

    try:
        count = truong_khoa_nhac_nho_tien_do(
            danh_sach_ho_so_ids=ho_so_ids,
            loi_nhan=loi_nhan,
            nguoi_thuc_hien=nguoi_dung,
            ip_address=ip
        )
        messages.success(request, f"Đã gửi cảnh báo nhắc nhở tiến độ thành công cho {count} sinh viên!")
    except Exception as e:
        messages.error(request, f"Không thể gửi nhắc nhở: {str(e)}")

    return redirect(f"/thuchien/{dot_id}/")


@role_required("dean")
@require_POST
def chuyen_sang_cham_diem_action(request, dot_id):
    """
    Trưởng khoa chuyển đợt sang Giai đoạn 5: Chấm điểm & Bảo vệ (Sprint 5).
    """
    dot_obj = get_object_or_404(dot, id=dot_id)
    nguoi_dung = _kiem_tra_truong_khoa(request, dot_obj)
    ip = request.META.get("REMOTE_ADDR")

    try:
        chuyen_sang_giai_doan_cham_diem(
            dot_obj=dot_obj,
            nguoi_thuc_hien=nguoi_dung,
            ip_address=ip
        )
        messages.success(request, f"Đã chuyển đợt {dot_obj.ten_dot} sang Giai đoạn 5: Chấm điểm & Đánh giá tốt nghiệp!")
        return redirect("chamdiem:dashboard_dot", dot_id=dot_obj.id)
    except Exception as e:
        messages.error(request, f"Không thể chuyển giai đoạn: {str(e)}")
        return redirect(f"/thuchien/{dot_id}/")


@role_required("dean", "lecturer", "student", "admin")
def tai_tep_minh_chung_view(request, tep_id):
    """Chỉ phục vụ tệp sau khi xác minh SV sở hữu, GVHD được phân công hoặc Trưởng khoa."""
    tep = get_object_or_404(
        tep_dinh_kem.objects.select_related(
            "minh_chung__ho_so__sinh_vien__nguoi_dung",
            "minh_chung__ho_so__giang_vien_huong_dan__nguoi_dung",
            "minh_chung__ho_so__dot__khoa",
        ),
        id=tep_id,
    )
    if tep.la_lien_ket_ngoai:
        raise Http404
    if not _duoc_tai_tep_minh_chung(request, tep):
        raise PermissionDenied

    storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)
    if not storage.exists(tep.duong_dan):
        raise Http404
    try:
        evidence_file = storage.open(tep.duong_dan, "rb")
    except FileNotFoundError:
        raise Http404
    return FileResponse(
        evidence_file,
        as_attachment=True,
        filename=tep.ten_tep,
        content_type=tep.loai_mime,
    )
