from django.urls import path
from . import views

app_name = "chamdiem"

urlpatterns = [
    path("", views.sprint5_dashboard_view, name="dashboard"),
    path("<int:dot_id>/", views.sprint5_dashboard_view, name="dashboard_dot"),
    path("<int:dot_id>/phan-cong/", views.truong_khoa_phan_cong_cham_action, name="phan_cong_cham"),
    path("sinh-vien/bao-cao-cuoi/", views.sinh_vien_nop_bao_cao_cuoi_action, name="nop_bao_cao_cuoi"),
    path("giang-vien/luu-diem/", views.giang_vien_luu_diem_action, name="luu_diem"),
]
