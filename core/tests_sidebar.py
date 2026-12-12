"""Thanh điều hướng chỉ hiện chức năng đúng vai trò; trang 403 có giao diện thân thiện."""
from django.contrib.auth.models import User
from django.test import Client, TestCase

from accounts.models import nguoi_dung, nguoi_dung_vai_tro, vai_tro
from core.constants import LoaiNguoiDung, MaVaiTro, NguoiDungTrangThai
from organization.models import khoa


class SidebarByRoleTestCase(TestCase):
    def setUp(self):
        self.khoa = khoa.objects.create(ma_khoa="CNTT", ten_khoa="Khoa CNTT")
        dean_role = vai_tro.objects.create(ma_vai_tro=MaVaiTro.TRUONG_KHOA, ten_vai_tro="Trưởng khoa")
        admin_role = vai_tro.objects.create(ma_vai_tro=MaVaiTro.QUAN_TRI, ten_vai_tro="Quản trị")
        dean = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_TK01", ho_ten="Trưởng khoa", email="tk@example.test",
            loai_nguoi_dung=LoaiNguoiDung.GIANG_VIEN, trang_thai=NguoiDungTrangThai.HOAT_DONG,
        )
        nguoi_dung_vai_tro.objects.create(nguoi_dung=dean, vai_tro=dean_role, khoa=self.khoa)
        admin = nguoi_dung.objects.create(
            ma_dinh_danh_cong="QT01", ho_ten="Quản trị", email="qt@example.test",
            loai_nguoi_dung=LoaiNguoiDung.QUAN_TRI, trang_thai=NguoiDungTrangThai.HOAT_DONG,
        )
        nguoi_dung_vai_tro.objects.create(nguoi_dung=admin, vai_tro=admin_role, khoa=None)
        User.objects.create_user("CB_TK01", password="x-test-pass")
        User.objects.create_user("QT01", password="x-test-pass")

    def _client(self, username):
        c = Client()
        c.login(username=username, password="x-test-pass")
        return c

    def test_dean_does_not_see_system_menu_and_gets_friendly_403(self):
        c = self._client("CB_TK01")
        page = c.get("/dot/tao-moi/")
        self.assertContains(page, "Quản lý Đợt & Sinh viên")
        self.assertNotContains(page, "C. HỆ THỐNG")
        denied = c.get("/quantri/")
        self.assertEqual(denied.status_code, 403)
        self.assertContains(denied, "Bạn không có quyền truy cập trang này", status_code=403)

    def test_admin_sees_system_menu_without_django_admin_link(self):
        page = self._client("QT01").get("/quantri/")
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "C. HỆ THỐNG")
        self.assertContains(page, "Tài khoản & vai trò")
        self.assertNotContains(page, "Django Admin CSDL")
        self.assertNotContains(page, "Quản lý Đợt & Sinh viên")
