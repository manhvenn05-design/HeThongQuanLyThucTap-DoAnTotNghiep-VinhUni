"""
Views cho Sprint 3: Đăng ký & Chốt đề tài (UC12, UC13, UC14, UC15).
Phân tầng kiến trúc rõ ràng: View mỏng, chỉ nhận request, gọi Selector/Service, trả về Response.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.http import FileResponse, HttpResponse, Http404
from django.core.exceptions import PermissionDenied
from django.utils.http import url_has_allowed_host_and_scheme
from accounts.decorators import role_required
from accounts.permissions import require_dean_for_dot, require_lecturer_identity
from core.constants import DotTrangThai, DeTaiGoiYTrangThai, DeTaiNguon, DeTaiTrangThai, HoSoTrangThai
from dots.models import dot
from dots.selectors import lay_dot_cho_truong_khoa
from organization.models import giang_vien, sinh_vien
from hoso.models import ho_so
from detai.models import de_tai_goi_y, de_tai
from accounts.selectors import get_nguoi_dung_for_user
from organization.selectors import get_current_lecturer, get_current_student, lay_ho_so_cua_sinh_vien
from detai.selectors import (
    lay_dot_chot_de_tai,
    lay_du_lieu_dashboard_sprint3,
    lay_danh_sach_de_tai_goi_y_cua_gv,
    lay_hang_doi_duyet_de_tai_cho_gv,
    lay_de_tai_goi_y_cho_sinh_vien,
)
from detai.services.topic_service import (
    tao_de_tai_goi_y,
    dong_hoac_mo_de_tai_goi_y,
    sinh_vien_chon_de_tai_goi_y,
    sinh_vien_de_xuat_de_tai,
    sinh_vien_huy_dang_ky_de_tai,
    gvhd_phe_duyet_de_tai,
    gvhd_duyet_hang_loat_de_tai,
    TopicValidationError,
)
from core.state import chuyen_trang_thai_dot, StateTransitionError
from detai.models import tep_minh_hoa_de_tai
from detai.services.tep_minh_hoa_service import (
    DUOI_XEM_TRUC_TIEP,
    TepMinhHoaError,
    gui_de_xuat_kem_tep,
    them_tep_vao_de_tai,
    xoa_tep_minh_hoa,
)


def _lay_nguoi_thuc_hien(request, dot_obj):
    """Lấy người thao tác thực tế; không ghi nhận người tạo đợt thay người dùng."""
    return get_nguoi_dung_for_user(request.user)


def _safe_referer(request, fallback):
    referer = request.META.get("HTTP_REFERER")
    if referer and url_has_allowed_host_and_scheme(
        referer, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return referer
    return fallback


@role_required("dean")
def sprint3_dashboard_view(request, dot_id=None):
    """Màn hình chính Sprint 3: Bảng điều hành giám sát & định hướng đề tài toàn khoa (Dành cho Trưởng khoa)"""
    dot_obj = lay_dot_cho_truong_khoa(
        request, dot_id, [DotTrangThai.CHOT_DE_TAI, DotTrangThai.PHAN_CONG, DotTrangThai.THUC_HIEN]
    )
    if not dot_obj:
        if dot_id:
            raise Http404("Không tìm thấy đợt được yêu cầu.")
        return redirect("sprint1_dashboard")
    require_dean_for_dot(request.user, dot_obj)

    bo_mon_id = request.GET.get("bo_mon")
    bo_mon_id = int(bo_mon_id) if bo_mon_id and bo_mon_id.isdigit() else None
    search_query = request.GET.get("q")
    active_tab = request.GET.get("tab", "queue")

    context_data = lay_du_lieu_dashboard_sprint3(
        dot_obj=dot_obj,
        bo_mon_id=bo_mon_id,
        search_query=search_query
    )
    context_data["active_sprint"] = 3
    context_data["active_tab"] = active_tab

    return render(request, "sprint3/dashboard.html", context_data)


@role_required("lecturer")
@require_POST
def tao_de_tai_goi_y_action(request):
    """Giảng viên hướng dẫn tạo đề tài gợi ý mới (UC12)"""
    dot_id = request.POST.get("dot_id")
    dot_obj = get_object_or_404(dot, id=dot_id)
    gv = get_current_lecturer(request.user)

    if not gv:
        messages.error(request, "Không xác định được danh tính Giảng viên hướng dẫn!")
        return redirect(_safe_referer(request, "/giangvien/?tab=huongdan&sub=detai"))
    require_lecturer_identity(request.user, gv)
    if dot_obj.khoa_id != gv.khoa_id:
        raise PermissionDenied
    if not dot_obj.cac_ho_so.filter(giang_vien_huong_dan=gv).exists():
        messages.error(
            request,
            "Chưa thể tạo đề tài gợi ý: thầy/cô chưa là giảng viên hướng dẫn chính thức trong đợt này. "
            "Đề tài gợi ý tạo được sau khi Trưởng khoa công bố danh sách phân công.",
        )
        return redirect(_safe_referer(request, "/giangvien/?tab=huongdan&sub=detai"))

    ten_de_tai = request.POST.get("ten_de_tai", "").strip()
    mo_ta = request.POST.get("mo_ta", "").strip()
    so_luong_str = request.POST.get("so_luong_toi_da", "1").strip()
    so_luong_toi_da = int(so_luong_str) if so_luong_str.isdigit() else 1

    try:
        ip = request.META.get("REMOTE_ADDR")
        nguoi_dung = _lay_nguoi_thuc_hien(request, dot_obj)
        tao_de_tai_goi_y(
            dot_obj=dot_obj,
            giang_vien_obj=gv,
            ten_de_tai=ten_de_tai,
            mo_ta=mo_ta,
            so_luong_toi_da=so_luong_toi_da,
            nguoi_thuc_hien=nguoi_dung,
            ip_address=ip
        )
        messages.success(request, f"Đã thêm thành công đề tài gợi ý: '{ten_de_tai}'!")
    except Exception as e:
        messages.error(request, f"Lỗi tạo đề tài: {str(e)}")

    return redirect(_safe_referer(request, "/giangvien/?tab=huongdan&sub=detai"))


@role_required("lecturer")
@require_POST
def doi_trang_thai_goi_y_action(request, gy_id):
    """Giảng viên bật/tắt nhận đăng ký cho đề tài gợi ý"""
    gy = get_object_or_404(de_tai_goi_y, id=gy_id)
    gv = get_current_lecturer(request.user)
    if not gv:
        raise PermissionDenied
    require_lecturer_identity(request.user, gv)
    if gy.giang_vien_id != gv.id:
        raise PermissionDenied
    nguoi_dung = _lay_nguoi_thuc_hien(request, gy.dot)
    ip = request.META.get("REMOTE_ADDR")

    mo_moi = (gy.trang_thai != DeTaiGoiYTrangThai.MO)
    dong_hoac_mo_de_tai_goi_y(gy, mo_dang_ky=mo_moi, nguoi_thuc_hien=nguoi_dung, ip_address=ip)

    status_text = "Mở nhận đăng ký" if mo_moi else "Đóng nhận đăng ký"
    messages.success(request, f"Đã chuyển trạng thái đề tài thành: {status_text}!")
    return redirect(_safe_referer(request, "/giangvien/?tab=huongdan&sub=detai"))


@role_required("student")
@require_POST
def sinh_vien_dang_ky_de_tai_action(request):
    """Sinh viên chọn đề tài từ gợi ý của GV (UC13) hoặc tự đề xuất đề tài mới (UC14)"""
    sv = get_current_student(request.user)
    if not sv:
        messages.error(request, "Không xác định được danh tính sinh viên đăng nhập!")
        return redirect("/sinhvien/?step=2")

    hs = lay_ho_so_cua_sinh_vien(sv, HoSoTrangThai.CHO_CHOT_DE_TAI)

    if not hs:
        messages.error(request, "Không tìm thấy hồ sơ thực tập của bạn trong đợt này!")
        return redirect("/sinhvien/?step=2")
    if hs.dot.trang_thai != DotTrangThai.CHOT_DE_TAI:
        messages.error(request, "Đợt của bạn hiện không trong giai đoạn đăng ký và chốt đề tài.")
        return redirect("/sinhvien/?step=2")

    if hs.sinh_vien_id != sv.id:
        raise PermissionDenied

    loai_dang_ky = request.POST.get("loai_dang_ky")  # 'GOI_Y' hoặc 'DE_XUAT'
    ip = request.META.get("REMOTE_ADDR")
    nguoi_dung = _lay_nguoi_thuc_hien(request, hs.dot)

    try:
        if loai_dang_ky == "GOI_Y":
            gy_id = request.POST.get("de_tai_goi_y_id")
            if not gy_id:
                messages.error(request, "Vui lòng chọn một đề tài trong danh sách gợi ý!")
                return redirect("/sinhvien/?step=2")
            gy = get_object_or_404(de_tai_goi_y, id=int(gy_id))
            sinh_vien_chon_de_tai_goi_y(hs, gy, nguoi_thuc_hien=nguoi_dung, ip_address=ip)
            messages.success(request, f"Bạn đã chọn đề tài gợi ý '{gy.ten_de_tai}' thành công! Hồ sơ đã gửi đến GVHD chờ phê duyệt.")

        elif loai_dang_ky == "DE_XUAT":
            ten_de_tai = request.POST.get("ten_de_tai", "").strip()
            mo_ta = request.POST.get("mo_ta", "").strip()
            gui_de_xuat_kem_tep(
                hs,
                ten_de_tai=ten_de_tai,
                mo_ta=mo_ta,
                files=request.FILES.getlist("tep_minh_hoa"),
                lien_ket=_doc_lien_ket(request),
                nguoi_thuc_hien=nguoi_dung,
                ip_address=ip,
            )
            messages.success(request, f"Đã gửi đề xuất đề tài '{ten_de_tai}' thành công đến Thầy/Cô hướng dẫn!")
        else:
            messages.error(request, "Hình thức đăng ký đề tài không hợp lệ!")
    except Exception as e:
        messages.error(request, f"Không thể đăng ký đề tài: {str(e)}")

    return redirect("/sinhvien/?step=2")


def _doc_lien_ket(request):
    """Mỗi dòng trong ô liên kết là một liên kết minh họa."""
    return [d.strip() for d in request.POST.get("lien_ket_minh_hoa", "").splitlines() if d.strip()]


def _duoc_xem_tep_minh_hoa(request, tep):
    if request.user.is_superuser:
        return True
    nguoi_dung = get_nguoi_dung_for_user(request.user)
    if not nguoi_dung:
        return False
    hs = tep.de_tai.ho_so
    if hs.sinh_vien.nguoi_dung_id == nguoi_dung.id:
        return True
    if hs.giang_vien_huong_dan_id and hs.giang_vien_huong_dan.nguoi_dung_id == nguoi_dung.id:
        return True
    try:
        require_dean_for_dot(request.user, hs.dot)
        return True
    except PermissionDenied:
        return False


@role_required("dean", "lecturer", "student", "admin")
def xem_tep_minh_hoa_view(request, tep_id):
    """Ảnh, PDF, video mp4 mở xem ngay trên trình duyệt; định dạng khác tải về. Chỉ người liên quan được xem."""
    tep = get_object_or_404(
        tep_minh_hoa_de_tai.objects.select_related(
            "de_tai__ho_so__sinh_vien", "de_tai__ho_so__giang_vien_huong_dan", "de_tai__ho_so__dot",
        ),
        id=tep_id,
    )
    if not _duoc_xem_tep_minh_hoa(request, tep):
        raise PermissionDenied
    if tep.la_lien_ket_ngoai:
        return redirect(tep.duong_dan)
    kho = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)
    try:
        f = kho.open(tep.duong_dan, "rb")
    except (FileNotFoundError, OSError):
        raise Http404("Không tìm thấy tệp.")
    resp = FileResponse(
        f,
        as_attachment=tep.duoi_tep not in DUOI_XEM_TRUC_TIEP,
        filename=tep.ten_tep,
        content_type=tep.loai_mime,
    )
    resp["X-Content-Type-Options"] = "nosniff"
    resp["Content-Security-Policy"] = "sandbox"
    return resp


@role_required("student")
@require_POST
def them_tep_minh_hoa_action(request, de_tai_id):
    """Sinh viên bổ sung tệp/liên kết minh họa cho đề tài đang chờ duyệt hoặc bị trả lại."""
    sv = get_current_student(request.user)
    dt_obj = get_object_or_404(de_tai.objects.select_related("ho_so__dot", "ho_so__sinh_vien"), id=de_tai_id)
    if not sv or dt_obj.ho_so.sinh_vien_id != sv.id:
        raise PermissionDenied
    try:
        so = them_tep_vao_de_tai(
            dt_obj,
            files=request.FILES.getlist("tep_minh_hoa"),
            lien_ket=_doc_lien_ket(request),
            nguoi_thuc_hien=_lay_nguoi_thuc_hien(request, dt_obj.ho_so.dot),
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        messages.success(request, f"Đã thêm {so} tệp/liên kết minh họa cho đề tài.")
    except TepMinhHoaError as e:
        messages.error(request, str(e))
    return redirect("/sinhvien/?step=2")


@role_required("student")
@require_POST
def xoa_tep_minh_hoa_action(request, tep_id):
    sv = get_current_student(request.user)
    tep = get_object_or_404(
        tep_minh_hoa_de_tai.objects.select_related("de_tai__ho_so__dot", "de_tai__ho_so__sinh_vien"), id=tep_id
    )
    if not sv or tep.de_tai.ho_so.sinh_vien_id != sv.id:
        raise PermissionDenied
    try:
        xoa_tep_minh_hoa(
            tep,
            nguoi_thuc_hien=_lay_nguoi_thuc_hien(request, tep.de_tai.ho_so.dot),
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        messages.success(request, "Đã xóa tệp minh họa.")
    except TepMinhHoaError as e:
        messages.error(request, str(e))
    return redirect("/sinhvien/?step=2")


@role_required("student")
@require_POST
def sinh_vien_huy_dang_ky_de_tai_action(request):
    """Sinh viên hủy đề tài đang chờ GVHD duyệt để chọn hoặc đề xuất lại."""
    sv = get_current_student(request.user)
    if not sv:
        messages.error(request, "Không xác định được danh tính sinh viên đăng nhập!")
        return redirect("/sinhvien/?step=2")
    hs = lay_ho_so_cua_sinh_vien(sv, HoSoTrangThai.CHO_CHOT_DE_TAI)
    if not hs:
        messages.error(request, "Không tìm thấy hồ sơ thực tập của bạn trong đợt này!")
        return redirect("/sinhvien/?step=2")
    if hs.sinh_vien_id != sv.id:
        raise PermissionDenied
    try:
        ten = sinh_vien_huy_dang_ky_de_tai(
            hs, nguoi_thuc_hien=_lay_nguoi_thuc_hien(request, hs.dot), ip_address=request.META.get("REMOTE_ADDR")
        )
        messages.success(request, f"Đã hủy đăng ký đề tài '{ten}'. Bạn có thể chọn đề tài gợi ý khác hoặc tự đề xuất đề tài mới.")
    except TopicValidationError as e:
        messages.error(request, f"Không thể hủy đăng ký: {e}")
    return redirect("/sinhvien/?step=2")


@role_required("lecturer")
@require_POST
def gvhd_phe_duyet_action(request, de_tai_id):
    """GVHD duyệt chốt (chấp nhận) hoặc trả lại đề tài kèm góp ý (UC15)"""
    dt = get_object_or_404(de_tai, id=de_tai_id)
    gv = get_current_lecturer(request.user)
    if not gv:
        raise PermissionDenied
    require_lecturer_identity(request.user, gv)
    if dt.ho_so.giang_vien_huong_dan_id != gv.id:
        raise PermissionDenied
    nguoi_dung = _lay_nguoi_thuc_hien(request, dt.ho_so.dot)
    ip = request.META.get("REMOTE_ADDR")

    hanh_dong = request.POST.get("hanh_dong")  # 'CHAP_NHAN' hoặc 'TRA_LAI'
    gop_y = request.POST.get("gop_y", "").strip()

    try:
        if hanh_dong == "CHAP_NHAN":
            gvhd_phe_duyet_de_tai(dt, chap_nhan=True, gop_y="", nguoi_thuc_hien=nguoi_dung, ip_address=ip)
            messages.success(request, f"Đã chốt chính thức đề tài '{dt.ten_de_tai}' cho sinh viên {dt.ho_so.sinh_vien.nguoi_dung.ho_ten}! Hồ sơ đã chuyển sang giai đoạn Thực hiện.")
        elif hanh_dong == "TRA_LAI":
            if not gop_y:
                messages.error(request, "Bắt buộc phải nhập ý kiến góp ý khi yêu cầu sinh viên chỉnh sửa đề tài!")
                return redirect(_safe_referer(request, "/giangvien/?tab=huongdan&sub=detai"))
            gvhd_phe_duyet_de_tai(dt, chap_nhan=False, gop_y=gop_y, nguoi_thuc_hien=nguoi_dung, ip_address=ip)
            messages.warning(request, f"Đã trả lại đề tài cho sinh viên {dt.ho_so.sinh_vien.nguoi_dung.ho_ten} kèm nội dung góp ý chỉnh sửa.")
        else:
            messages.error(request, "Hành động phê duyệt không hợp lệ!")
    except Exception as e:
        messages.error(request, f"Lỗi phê duyệt: {str(e)}")

    return redirect(_safe_referer(request, "/giangvien/?tab=huongdan&sub=detai"))


@role_required("lecturer")
@require_POST
def gvhd_duyet_tat_ca_action(request, dot_id):
    """GVHD duyệt đồng loạt tất cả các đề tài đang chờ của sinh viên mình phụ trách"""
    dot_obj = get_object_or_404(dot, id=dot_id)
    gv = get_current_lecturer(request.user)
    if not gv:
        messages.error(request, "Không xác định được giảng viên!")
        return redirect("/giangvien/?tab=huongdan&sub=detai")
    require_lecturer_identity(request.user, gv)

    nguoi_dung = _lay_nguoi_thuc_hien(request, dot_obj)
    ip = request.META.get("REMOTE_ADDR")

    # Lấy các đề tài CHO_CHOT của GV này
    ids = list(de_tai.objects.filter(
        ho_so__dot=dot_obj,
        ho_so__giang_vien_huong_dan=gv,
        trang_thai=DeTaiTrangThai.CHO_CHOT
    ).values_list("id", flat=True))

    if not ids:
        messages.info(request, "Không có đề tài nào đang chờ duyệt!")
        return redirect("/giangvien/?tab=huongdan&sub=detai")

    count = gvhd_duyet_hang_loat_de_tai(ids, gv, nguoi_thuc_hien=nguoi_dung, ip_address=ip)
    messages.success(request, f"Đã duyệt chốt chính thức thành công toàn bộ {count} đề tài thực tập!")
    return redirect("/giangvien/?tab=huongdan&sub=detai")


@role_required("dean")
@require_POST
def chuyen_sang_thuc_hien_action(request, dot_id):
    """Trưởng khoa chuyển đợt sang Giai đoạn 4: Thực hiện & Minh chứng"""
    dot_obj = get_object_or_404(dot, id=dot_id)
    nguoi_dung = require_dean_for_dot(request.user, dot_obj)
    ip = request.META.get("REMOTE_ADDR")

    try:
        chuyen_trang_thai_dot(
            dot_obj=dot_obj,
            trang_thai_moi=DotTrangThai.THUC_HIEN,
            nguoi_thuc_hien=nguoi_dung,
            ly_do="Chuyển sang Giai đoạn 4: Thực hiện thực tập và nộp minh chứng",
            ip_address=ip
        )
        messages.success(request, "Đã chuyển đợt thành công sang Giai đoạn 4: Thực hiện & Nộp minh chứng tiến độ!")
        return redirect("thuchien:dashboard_dot", dot_id=dot_obj.id)
    except Exception as e:
        messages.error(request, f"Không thể chuyển giai đoạn: {str(e)}")
        return redirect("detai:dashboard_dot", dot_id=dot_id)
