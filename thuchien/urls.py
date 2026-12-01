from django.urls import path
from . import views

app_name = "thuchien"

urlpatterns = [
    path("tep/<int:tep_id>/tai/", views.tai_tep_minh_chung_view, name="tai_tep_minh_chung"),
    # Bảng điều hành Trưởng khoa (Sprint 4 - UC18, UC31)
    path("", views.sprint4_dashboard_view, name="dashboard"),
    path("<int:dot_id>/", views.sprint4_dashboard_view, name="dashboard_dot"),

    # Hành động Sinh viên (UC16)
    path("nop-minh-chung/", views.sinh_vien_nop_minh_chung_action, name="sinh_vien_nop_minh_chung"),
    path("luu-noi-thuc-tap/", views.sinh_vien_luu_noi_thuc_tap_action, name="sinh_vien_luu_noi_thuc_tap"),

    # Hành động Giảng viên hướng dẫn (UC17)
    path("minh-chung/<int:minh_chung_id>/nhan-xet/", views.gvhd_nhan_xet_action, name="gvhd_nhan_xet"),

    # Hành động Trưởng khoa (UC18, chuyển Sprint 5)
    path("<int:dot_id>/nhac-nho/", views.truong_khoa_nhac_nho_action, name="truong_khoa_nhac_nho"),
    path("<int:dot_id>/chuyen-sang-cham-diem/", views.chuyen_sang_cham_diem_action, name="chuyen_sang_cham_diem"),
]
