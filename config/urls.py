"""
URL configuration for config project.
"""
from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.urls import path, include
from django.views.decorators.http import require_safe
from django.conf import settings
from django.conf.urls.static import static
from hethong.views import quantri_view
from hethong.thong_bao_views import mo_thong_bao_view, doc_tat_ca_thong_bao_view
from hethong.admin_views import (
    cap_nhat_trang_thai_tai_khoan_view,
    danh_muc_quan_tri_view,
    danh_sach_tai_khoan_view,
    gan_vai_tro_view,
    luu_bo_mon_view,
    luu_khoa_view,
    nhat_ky_quan_tri_view,
    tao_tai_khoan_view,
    trang_thai_bo_mon_view,
    trang_thai_khoa_view,
)
from organization.views import giangvien_portal_view, sinhvien_portal_view
from accounts.views import captcha_view, login_view, logout_view, doi_mat_khau_view
from core.views import home_view, news_list_view, news_detail_view
from dots.views import (
    cap_nhat_lich_moc_view, switch_dot_view, tao_dot_view, update_batch_preset_view, update_dot_weights_view,
    file_mau_dang_ky_view, tao_dot_tu_file_huy_view, tao_dot_tu_file_view, tao_dot_tu_file_xac_nhan_view,
    tao_dot_tu_file_xem_truoc_view,
)
from hoso.views import (
    sprint1_dashboard,
    upload_excel_view,
    preview_excel_view,
    confirm_excel_view,
    sync_usmart_view,
    advance_phase_view,
)

# Django Admin dùng chung trang đăng nhập ở /login/ và không nhận mật khẩu qua form riêng, để không còn
# lối vào thứ hai thiếu captcha và thiếu khóa tài khoản.
admin.site.login = require_safe(staff_member_required(admin.site.login, login_url=settings.LOGIN_URL))

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Trang giới thiệu công khai; biểu mẫu đăng nhập ở /login/.
    path('', home_view, name='home'),
    path('tin-tuc/', news_list_view, name='news_list'),
    path('tin-tuc/<slug:slug>/', news_detail_view, name='news_detail'),
    path('login/', login_view, name='login'),
    path('captcha/', captcha_view, name='captcha'),
    path('logout/', logout_view, name='logout'),
    path('doi-mat-khau/', doi_mat_khau_view, name='doi_mat_khau'),

    # Sprint 1 (CHUAN_BI) routes (Bảng điều khiển Trưởng khoa)
    path('sprint1/', sprint1_dashboard, name='sprint1_dashboard'),
    path('dots/switch/<int:dot_id>/', switch_dot_view, name='switch_dot'),
    path('dot/tao-moi/', tao_dot_view, name='tao_dot'),
    path('dot/tao-tu-file/', tao_dot_tu_file_view, name='tao_dot_tu_file'),
    path('dot/tao-tu-file/xem-truoc/', tao_dot_tu_file_xem_truoc_view, name='tao_dot_tu_file_xem_truoc'),
    path('dot/tao-tu-file/xac-nhan/', tao_dot_tu_file_xac_nhan_view, name='tao_dot_tu_file_xac_nhan'),
    path('dot/tao-tu-file/huy/', tao_dot_tu_file_huy_view, name='tao_dot_tu_file_huy'),
    path('dot/file-mau-dang-ky/', file_mau_dang_ky_view, name='file_mau_dang_ky'),
    path('dot/<int:dot_id>/config-preset/', update_batch_preset_view, name='update_batch_preset'),
    path('dot/<int:dot_id>/update-weights/', update_dot_weights_view, name='update_dot_weights'),
    path('dot/<int:dot_id>/cap-nhat-moc/', cap_nhat_lich_moc_view, name='cap_nhat_lich_moc'),
    path('dot/<int:dot_id>/', sprint1_dashboard, name='sprint1_dashboard_dot'),
    path('dot/<int:dot_id>/upload-excel/', upload_excel_view, name='upload_excel'),
    path('import/<int:lan_nhap_id>/preview/', preview_excel_view, name='preview_excel'),
    path('import/<int:lan_nhap_id>/confirm/', confirm_excel_view, name='confirm_excel'),
    path('dot/<int:dot_id>/sync-usmart/', sync_usmart_view, name='sync_usmart'),
    path('dot/<int:dot_id>/advance-phase/', advance_phase_view, name='advance_phase'),

    # Sprint 2 (PHAN_CONG) routes
    path('phancong/', include('phancong.urls', namespace='phancong')),

    # Sprint 3 (CHOT_DE_TAI) routes
    path('detai/', include('detai.urls', namespace='detai')),

    # Sprint 4 (THUC_HIEN) routes
    path('thuchien/', include('thuchien.urls', namespace='thuchien')),

    # Sprint 5 (CHAM_DIEM) routes
    path('chamdiem/', include('chamdiem.urls', namespace='chamdiem')),

    # Sprint 6 (HOAN_TAT) routes
    path('hoantat/', include('hethong.urls', namespace='hethong')),

    # Quản trị hệ thống (UC02, UC29, UC30)
    path('quantri/', quantri_view, name='quantri'),
    path('thong-bao/<int:thong_bao_id>/mo/', mo_thong_bao_view, name='mo_thong_bao'),
    path('thong-bao/doc-tat-ca/', doc_tat_ca_thong_bao_view, name='doc_tat_ca_thong_bao'),
    path('quantri/tai-khoan/', danh_sach_tai_khoan_view, name='quantri_accounts'),
    path('quantri/tai-khoan/tao/', tao_tai_khoan_view, name='quantri_account_create'),
    path('quantri/tai-khoan/<int:identity_id>/trang-thai/', cap_nhat_trang_thai_tai_khoan_view, name='quantri_account_status'),
    path('quantri/tai-khoan/<int:identity_id>/vai-tro/', gan_vai_tro_view, name='quantri_account_role'),
    path('quantri/danh-muc/', danh_muc_quan_tri_view, name='quantri_catalogs'),
    path('quantri/khoa/tao/', luu_khoa_view, name='quantri_faculty_create'),
    path('quantri/khoa/<int:faculty_id>/sua/', luu_khoa_view, name='quantri_faculty_edit'),
    path('quantri/khoa/<int:faculty_id>/trang-thai/', trang_thai_khoa_view, name='quantri_faculty_status'),
    path('quantri/bo-mon/tao/', luu_bo_mon_view, name='quantri_department_create'),
    path('quantri/bo-mon/<int:department_id>/sua/', luu_bo_mon_view, name='quantri_department_edit'),
    path('quantri/bo-mon/<int:department_id>/trang-thai/', trang_thai_bo_mon_view, name='quantri_department_status'),
    path('quantri/nhat-ky/', nhat_ky_quan_tri_view, name='quantri_audit'),

    # CỔNG CHUYÊN BIỆT CHO CÁC ACTOR (Role-Based Portals)
    path('giangvien/', giangvien_portal_view, name='giangvien_portal'),
    path('sinhvien/', sinhvien_portal_view, name='sinhvien_portal'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
