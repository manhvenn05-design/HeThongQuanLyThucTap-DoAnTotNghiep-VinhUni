from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.contrib import messages
from django.utils import timezone
from accounts.decorators import role_required
from accounts.permissions import require_dean_for_dot
from django.http import Http404
from dots.models import dot
from dots.selectors import lay_dot_cho_truong_khoa
from dots.services import danh_sach_mau_dot, tinh_moc_theo_so_tuan, SO_TUAN_MAU_CHUAN
from hoso.models import ho_so, lan_nhap_danh_sach, dong_nhap_danh_sach
from hoso.services.excel_service import (
    boc_tach_file_excel,
    xac_nhan_nhap_danh_sach,
    dong_bo_diem_usmart,
)
from hoso.selectors import (
    get_hoso_queryset_for_dot,
    get_hoso_statistics_for_dot,
    get_distinct_classes_for_dot,
    get_dot_milestones_and_weights,
)
from core.state import chuyen_trang_thai_dot, StateTransitionError
from core.constants import DotTrangThai


@role_required("dean")
def sprint1_dashboard(request, dot_id=None):
    """Màn hình Bảng điều khiển chính của Sprint 1 (CHUAN_BI)"""
    current_dot = lay_dot_cho_truong_khoa(request, dot_id, [DotTrangThai.CHUAN_BI])
    if dot_id and not current_dot:
        raise Http404("Không tìm thấy đợt được yêu cầu.")

    if not current_dot:
        messages.info(request, "Khoa chưa có đợt thực tập nào. Hãy mở đợt mới để bắt đầu.")
        return redirect("tao_dot")
    require_dean_for_dot(request.user, current_dot)

    # Bộ lọc tìm kiếm & điều kiện tốt nghiệp (UC06)
    q = request.GET.get("q", "").strip()
    lop_filter = request.GET.get("lop", "").strip()
    status_filter = request.GET.get("status", "all").strip()

    # Truy vấn qua Selector tầng dữ liệu (Data Access Layer)
    ho_so_qs = get_hoso_queryset_for_dot(current_dot, q=q, lop=lop_filter, status_filter=status_filter)
    stats = get_hoso_statistics_for_dot(current_dot)
    danh_sach_lop = get_distinct_classes_for_dot(current_dot)
    moc_thoi_gian, trong_so, cac_lan_nhap = get_dot_milestones_and_weights(current_dot)

    # Phân tách chuyên trách theo Submenu (section: students | upload | milestones)
    active_section = request.GET.get("section", "students")

    context = {
        "current_dot": current_dot,
        "danh_sach_ho_so": ho_so_qs,
        "tong_ho_so": stats["tong_ho_so"],
        "co_diem_count": stats["co_diem_count"],
        "thieu_diem_count": stats["thieu_diem_count"],
        "tyle_diem": stats["tyle_diem"],
        "du_dieu_kien_count": stats["du_dieu_kien_count"],
        "chua_du_dieu_kien_count": stats["chua_du_dieu_kien_count"],
        "tyle_du_dieu_kien": stats["tyle_du_dieu_kien"],
        "danh_sach_lop": danh_sach_lop,
        "moc_thoi_gian": moc_thoi_gian,
        "trong_so": trong_so,
        "cac_lan_nhap": cac_lan_nhap,
        "q": q,
        "lop_filter": lop_filter,
        "status_filter": status_filter,
        "active_section": active_section,
        "default_start_date": timezone.localdate(),
        "presets": [p for p in danh_sach_mau_dot() if p["loai"] == current_dot.loai],
        "custom_base_mocs": [
            {"ten": ten, "tuan": tuan} for _ma, ten, _loai, tuan in tinh_moc_theo_so_tuan(SO_TUAN_MAU_CHUAN)
        ],
        "co_the_sua_moc": current_dot.trang_thai != DotTrangThai.HOAN_TAT,
        "cac_buoc": _cac_buoc_vong_doi(current_dot.trang_thai),
    }
    return render(request, "sprint1/dashboard.html", context)


_BUOC_VONG_DOI = [
    (DotTrangThai.CHUAN_BI, "Chuẩn bị đợt", "Nhập danh sách, mốc"),
    (DotTrangThai.PHAN_CONG, "Phân công GV", "Giai đoạn kế tiếp"),
    (DotTrangThai.CHOT_DE_TAI, "Chốt đề tài", "Duyệt đề xuất"),
    (DotTrangThai.THUC_HIEN, "Thực hiện", "Minh chứng định kỳ"),
    (DotTrangThai.CHAM_DIEM, "Chấm điểm", "HD, PB, Hội đồng"),
    (DotTrangThai.HOAN_TAT, "Khóa sổ", "Lưu trữ CSDL"),
]


def _cac_buoc_vong_doi(trang_thai):
    """Sáu bước của thanh tiến trình, đánh dấu xong / hiện tại / sắp tới theo trạng thái thật của đợt.

    Đợt đã HOAN_TAT thì cả sáu bước đều xong.
    """
    thu_tu = [ma for ma, _ten, _mo_ta in _BUOC_VONG_DOI]
    vi_tri = thu_tu.index(trang_thai) if trang_thai in thu_tu else 0
    hoan_tat = trang_thai == DotTrangThai.HOAN_TAT
    ket_qua = []
    for i, (_ma, ten, mo_ta) in enumerate(_BUOC_VONG_DOI):
        if i < vi_tri or hoan_tat:
            tt = "xong"
        elif i == vi_tri:
            tt = "hien_tai"
        else:
            tt = "sap_toi"
        ket_qua.append({"ten": ten, "mo_ta": mo_ta, "trang_thai": tt})
    return ket_qua


@role_required("dean")
def upload_excel_view(request, dot_id):
    """Xử lý tải lên file Excel danh sách sinh viên (UC04)"""
    current_dot = get_object_or_404(dot, id=dot_id)
    current_user = require_dean_for_dot(request.user, current_dot)
    if request.method == "POST":
        file_excel = request.FILES.get("file_excel")
        if not file_excel:
            messages.error(request, "Vui lòng chọn file Excel (.xlsx) để tải lên!")
            return redirect("sprint1_dashboard_dot", dot_id=dot_id)

        if not file_excel.name.endswith(('.xlsx', '.xls')):
            messages.error(request, "Định dạng file không hợp lệ! Vui lòng chỉ tải lên file Excel (.xlsx, .xls)")
            return redirect("sprint1_dashboard_dot", dot_id=dot_id)

        gioi_han = settings.EXCEL_IMPORT_MAX_UPLOAD_BYTES
        if file_excel.size > gioi_han:
            messages.error(request, f"File quá lớn (tối đa {gioi_han // (1024 * 1024)} MB).")
            return redirect("sprint1_dashboard_dot", dot_id=dot_id)

        try:
            lan_nhap = boc_tach_file_excel(current_dot, current_user, file_excel)
            messages.success(request, f"Đã bóc tách thành công file '{file_excel.name}': {lan_nhap.tong_dong} dòng ({lan_nhap.dong_hop_le} hợp lệ, {lan_nhap.dong_loi} lỗi).")
            return redirect("preview_excel", lan_nhap_id=lan_nhap.id)
        except Exception as e:
            messages.error(request, f"Lỗi khi đọc file Excel: {str(e)}")
            return redirect("sprint1_dashboard_dot", dot_id=dot_id)

    return redirect("sprint1_dashboard_dot", dot_id=dot_id)


@role_required("dean")
def preview_excel_view(request, lan_nhap_id):
    """Màn hình xem trước kết quả bóc tách file Excel (UC05)"""
    lan_nhap = get_object_or_404(lan_nhap_danh_sach, id=lan_nhap_id)
    require_dean_for_dot(request.user, lan_nhap.dot)
    dong_qs = lan_nhap.cac_dong_boc_tach.all().order_by("so_dong")

    filter_trang_thai = request.GET.get("trang_thai", "")
    if filter_trang_thai:
        dong_qs = dong_qs.filter(trang_thai_dong=filter_trang_thai)

    context = {
        "current_dot": lan_nhap.dot,
        "lan_nhap": lan_nhap,
        "danh_sach_dong": dong_qs,
        "filter_trang_thai": filter_trang_thai,
    }
    return render(request, "sprint1/preview_import.html", context)


@role_required("dean")
def confirm_excel_view(request, lan_nhap_id):
    """Xác nhận nạp các dòng hợp lệ vào đợt (UC05)"""
    lan_nhap = get_object_or_404(lan_nhap_danh_sach, id=lan_nhap_id)
    current_user = require_dean_for_dot(request.user, lan_nhap.dot)
    if request.method == "POST":
        try:
            count = xac_nhan_nhap_danh_sach(lan_nhap, current_user)
            messages.success(request, f"Xác nhận thành công! Đã thêm {count} hồ sơ sinh viên vào đợt.")
        except Exception as e:
            messages.error(request, f"Lỗi khi xác nhận danh sách: {str(e)}")
        return redirect("sprint1_dashboard_dot", dot_id=lan_nhap.dot.id)

    return redirect("preview_excel", lan_nhap_id=lan_nhap_id)


@role_required("dean")
def sync_usmart_view(request, dot_id):
    """Đồng bộ điểm TB tích lũy từ USMART (UC06)"""
    current_dot = get_object_or_404(dot, id=dot_id)
    current_user = require_dean_for_dot(request.user, current_dot)
    if request.method == "POST":
        try:
            res = dong_bo_diem_usmart(current_dot, current_user)
            messages.success(
                request,
                f"Đồng bộ USMART hoàn tất: {res['so_co_diem']} sinh viên có điểm, {res['so_thieu']} sinh viên chưa có điểm."
            )
        except Exception as e:
            messages.error(request, f"Lỗi đồng bộ USMART: {str(e)}")
        if request.POST.get("tro_ve") == "phancong":
            return redirect("phancong:dashboard_dot", dot_id=dot_id)

    return redirect("sprint1_dashboard_dot", dot_id=dot_id)


@role_required("dean")
def advance_phase_view(request, dot_id):
    """Chuyển đợt sang bước Phân công hướng dẫn (UC03)"""
    current_dot = get_object_or_404(dot, id=dot_id)
    current_user = require_dean_for_dot(request.user, current_dot)
    if request.method == "POST":
        try:
            chuyen_trang_thai_dot(
                dot_obj=current_dot,
                trang_thai_moi=DotTrangThai.PHAN_CONG,
                nguoi_thuc_hien=current_user,
                ly_do="Trưởng khoa duyệt hoàn tất khâu chuẩn bị, chuyển sang phân công GVHD."
            )
            messages.success(request, f"Đã chuyển đợt {current_dot.ma_dot} sang giai đoạn: '2. Phân công hướng dẫn' thành công!")
            return redirect("phancong:dashboard_dot", dot_id=dot_id)
        except StateTransitionError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(request, f"Lỗi: {str(e)}")

    return redirect("sprint1_dashboard_dot", dot_id=dot_id)
