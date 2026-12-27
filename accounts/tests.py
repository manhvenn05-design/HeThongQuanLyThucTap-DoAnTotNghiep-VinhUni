from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import nguoi_dung, nguoi_dung_vai_tro, vai_tro
from accounts.selectors import get_user_role, get_user_roles
from accounts.tests_captcha import lay_ma_captcha
from core.constants import LoaiNguoiDung, MaVaiTro, NguoiDungTrangThai
from organization.models import khoa


class AccountRoleResolutionTests(TestCase):
    def test_unlinked_user_has_no_business_role(self):
        user = User.objects.create_user(username="unlinked", password="pass")

        self.assertIsNone(get_user_role(user))
        self.assertEqual(get_user_roles(user), set())

    def test_role_requires_active_business_identity(self):
        user = User.objects.create_user(username="CB_TK90", password="pass")
        identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_TK90",
            ho_ten="Người dùng chưa kích hoạt",
            loai_nguoi_dung=LoaiNguoiDung.GIANG_VIEN,
            trang_thai=NguoiDungTrangThai.CHUA_KICH_HOAT,
        )
        faculty = khoa.objects.create(ma_khoa="TEST90", ten_khoa="Khoa kiểm thử")
        dean_role = vai_tro.objects.create(
            ma_vai_tro=MaVaiTro.TRUONG_KHOA,
            ten_vai_tro="Trưởng khoa",
        )
        nguoi_dung_vai_tro.objects.create(
            nguoi_dung=identity,
            vai_tro=dean_role,
            khoa=faculty,
            hieu_luc_tu=timezone.localdate(),
        )

        self.assertIsNone(get_user_role(user))
        self.assertEqual(get_user_roles(user), set())

    def test_expired_dean_assignment_does_not_grant_role(self):
        user = User.objects.create_user(username="CB_TK91", password="pass")
        identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_TK91",
            ho_ten="Trưởng khoa hết hiệu lực",
            loai_nguoi_dung="CAN_BO",
        )
        faculty = khoa.objects.create(ma_khoa="TEST91", ten_khoa="Khoa kiểm thử")
        dean_role = vai_tro.objects.create(
            ma_vai_tro=MaVaiTro.TRUONG_KHOA,
            ten_vai_tro="Trưởng khoa",
        )
        nguoi_dung_vai_tro.objects.create(
            nguoi_dung=identity,
            vai_tro=dean_role,
            khoa=faculty,
            hieu_luc_tu=timezone.localdate().replace(year=timezone.localdate().year - 2),
            hieu_luc_den=timezone.localdate().replace(year=timezone.localdate().year - 1),
        )

        self.assertIsNone(get_user_role(user))

    def test_login_does_not_follow_external_next_url(self):
        user = User.objects.create_superuser(
            username="login_admin", email="login-admin@example.test", password="test-password"
        )

        response = self.client.post(
            f"{reverse('login')}?next=https://outside.example/",
            {"username": user.username, "password": "test-password", "ma_captcha": lay_ma_captcha(self.client)},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("quantri"))

    def test_logout_requires_post(self):
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
