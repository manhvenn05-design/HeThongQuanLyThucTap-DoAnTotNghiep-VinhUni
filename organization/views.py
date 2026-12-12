"""
Views cho Cổng Giảng viên (Lecturer Workspace) và Cổng Sinh viên (Student Portal).
Được thiết kế chuyên biệt, tối giản và phân bậc rõ ràng theo vai trò của từng Actor.
Tuân thủ nghiêm ngặt mô hình Phân tầng Django MVT: View mỏng, gọi Selectors lấy dữ liệu.
"""
from django.shortcuts import render
from django.core.exceptions import PermissionDenied
from accounts.decorators import role_required
from organization.selectors import (
    lay_du_lieu_cong_giang_vien,
    lay_du_lieu_cong_sinh_vien,
)
from chamdiem.selectors import (
    lay_du_lieu_bao_cao_cuoi,
    lay_cac_phieu_cham_cua_giang_vien,
    lay_sinh_vien_chua_san_sang_cham,
)
from hethong.selectors import lay_ket_qua_sinh_vien


@role_required("lecturer")
def giangvien_portal_view(request):
    """
    CỔNG TÁC NGHIỆP GIẢNG VIÊN (UC10, UC12, UC15, UC18, UC20, UC22, UC24).
    Phân tách rõ ràng 3 vai trò: Hướng dẫn (GVHD), Phản biện (GVPB), và Hội đồng bảo vệ (HĐ).
    Tích hợp dữ liệu phân công thực tế từ Sprint 2, bảo đảm Giảng viên không thấy GPA đầu vào (Rule 3).
    """
    dot_id = request.GET.get("dot_id")
    dot_id_int = int(dot_id) if dot_id and dot_id.isdigit() else None
    gv_data = lay_du_lieu_cong_giang_vien(
        request.user, dot_id=dot_id_int, session_dot_id=request.session.get("active_dot_id")
    )
    if not gv_data.get("giang_vien"):
        raise PermissionDenied

    sub_tab = request.GET.get("tab", "huongdan")  # 'huongdan' | 'phanbien' | 'hoidong'
    sub_view = request.GET.get("sub", "sinhvien")  # 'sinhvien' | 'detai' | 'tiendo' | 'chamdiem'

    # Chỉ hiển thị phân công có thật trong CSDL cho tài khoản đã xác thực.
    danh_sach_huong_dan = gv_data["danh_sach_huong_dan"]
    score_rows = lay_cac_phieu_cham_cua_giang_vien(gv_data["giang_vien"])

    de_tai_goi_y = gv_data.get("de_tai_goi_y_list") or []

    context = {
        **gv_data,
        "active_sprint": 10,  # Đánh dấu đang ở Cổng Giảng viên
        "active_tab": sub_tab,
        "active_sub": sub_view,
        "danh_sach_huong_dan": danh_sach_huong_dan,
        "danh_sach_phan_bien": [row for row in score_rows if row["thanh_phan"] == "PHAN_BIEN"],
        "danh_sach_hoi_dong": [row for row in score_rows if row["thanh_phan"] == "HOI_DONG"],
        "cac_phieu_cham": score_rows,
        "sinh_vien_chua_san_sang_cham": lay_sinh_vien_chua_san_sang_cham(gv_data["giang_vien"]),
        "de_tai_goi_y": de_tai_goi_y,
    }
    return render(request, "portals/lecturer_portal.html", context)


@role_required("student")
def sinhvien_portal_view(request):
    """
    CỔNG HỌC TẬP & TỐT NGHIỆP SINH VIÊN (UC11, UC13, UC14, UC16, UC17, UC27).
    Quy trình 4 bước tinh gọn dành riêng cho sinh viên thực hiện đồ án.
    Tuân thủ UC11: Thông tin GVHD được cập nhật theo kết quả phân công chính thức.
    """
    dot_id = request.GET.get("dot_id")
    dot_id_int = int(dot_id) if dot_id and dot_id.isdigit() else None
    sv_data = lay_du_lieu_cong_sinh_vien(request.user, dot_id=dot_id_int)
    if not sv_data.get("sinh_vien"):
        raise PermissionDenied

    active_step = request.GET.get("step", "1")
    active_sub = request.GET.get("sub", "")

    # Đề tài hiện tại của sinh viên (Sprint 3 - Ưu tiên dữ liệu CSDL thật)
    de_tai_cua_toi = sv_data.get("de_tai_cua_toi")
    de_tai_goi_y = sv_data.get("de_tai_goi_y_list") or []

    ket_qua = lay_ket_qua_sinh_vien(request.user, sv_data.get("ho_so"))

    context = {
        **sv_data,
        "active_sprint": 20,  # Đánh dấu đang ở Cổng Sinh viên
        "active_step": active_step,
        "active_sub": active_sub,
        "de_tai_cua_toi": de_tai_cua_toi,
        "de_tai_goi_y": de_tai_goi_y,
        "ket_qua": ket_qua,
        **lay_du_lieu_bao_cao_cuoi(sv_data.get("ho_so")),
    }
    return render(request, "portals/student_portal.html", context)
