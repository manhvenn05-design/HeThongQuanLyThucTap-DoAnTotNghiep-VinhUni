import re
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from accounts import captcha_services
from accounts.models import nguoi_dung
from core.constants import LoaiNguoiDung


def lay_ma_captcha(client) -> str:
    """Tải ảnh như trình duyệt rồi đọc đáp án trong session máy chủ (chỉ dùng trong test)."""
    client.get(reverse("captcha"))
    return client.session[captcha_services.KHOA_PHIEN]["ma"]


class AnhCaptchaTests(TestCase):
    def test_tra_ve_anh_png_khong_cache_va_khong_lo_dap_an(self):
        resp = self.client.get(reverse("captcha"))
        ma = self.client.session[captcha_services.KHOA_PHIEN]["ma"]
        self.assertEqual(resp["Content-Type"], "image/png")
        self.assertIn("no-store", resp["Cache-Control"])
        self.assertEqual(Image.open(BytesIO(resp.content)).size, (200, 64))
        self.assertNotIn(ma.encode(), resp.content)
        self.assertNotIn(ma, str(resp.headers) + str(resp.cookies))

    def test_ma_co_ca_chu_va_so(self):
        for _ in range(200):
            ma = captcha_services.sinh_ma_captcha()
            self.assertEqual(len(ma), captcha_services.DO_DAI_MA)
            self.assertTrue(any(c.isalpha() for c in ma) and any(c.isdigit() for c in ma))


class DangNhapCaptchaTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("cap_admin", "cap@example.test", "test-password")

    def _dang_nhap(self, ma, mat_khau="test-password", url=None):
        return self.client.post(url or reverse("login"), {
            "username": "cap_admin", "password": mat_khau, "ma_captcha": ma,
        })

    def _da_dang_nhap(self):
        return "_auth_user_id" in self.client.session

    def test_trang_dang_nhap_co_captcha(self):
        resp = self.client.get(reverse("login"))
        self.assertContains(resp, reverse("captcha"))
        self.assertContains(resp, 'name="ma_captcha"')

    def test_dung_captcha_thi_dang_nhap_duoc_khong_phan_biet_hoa_thuong(self):
        resp = self._dang_nhap(f" {lay_ma_captcha(self.client).lower()} ")
        self.assertRedirects(resp, reverse("quantri"), fetch_redirect_response=False)
        self.assertTrue(self._da_dang_nhap())

    def test_sai_hoac_thieu_captcha_thi_khong_kiem_tra_mat_khau(self):
        lay_ma_captcha(self.client)
        with patch("accounts.views.xac_thuc_nguoi_dung_da_nang") as xac_thuc:
            for ma in ("SAI00", "", "Đ" * 5):
                resp = self._dang_nhap(ma)
                self.assertContains(resp, "Mã xác nhận không đúng hoặc đã hết hạn")
                self.assertContains(resp, 'value="cap_admin"')
        xac_thuc.assert_not_called()
        self.assertFalse(self._da_dang_nhap())

    def test_ma_chi_dung_mot_lan_ke_ca_khi_sai_mat_khau(self):
        ma = lay_ma_captcha(self.client)
        self.assertContains(self._dang_nhap(ma, "sai-mat-khau"), "mật khẩu không chính xác")
        self.assertContains(self._dang_nhap(ma), "Mã xác nhận không đúng hoặc đã hết hạn")
        self.assertFalse(self._da_dang_nhap())

    def test_ma_het_han(self):
        ma = lay_ma_captcha(self.client)
        sau_do = captcha_services.time.time() + captcha_services.HAN_DUNG_GIAY + 1
        with patch("accounts.captcha_services.time.time", return_value=sau_do):
            self.assertContains(self._dang_nhap(ma), "Mã xác nhận không đúng hoặc đã hết hạn")

    def test_tai_anh_moi_huy_ma_cu(self):
        cu = lay_ma_captcha(self.client)
        with patch("accounts.captcha_services.sinh_ma_captcha", return_value="ACD34" if cu != "ACD34" else "EFH67"):
            self.client.get(reverse("captcha"))
        self.assertContains(self._dang_nhap(cu), "Mã xác nhận không đúng hoặc đã hết hạn")

    def test_django_admin_khong_co_loi_dang_nhap_rieng(self):
        url_admin = reverse("admin:login")
        resp = self.client.get(url_admin)
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(resp["Location"].startswith(reverse("login")))
        du_lieu = {"username": "cap_admin", "password": "test-password"}
        self.assertEqual(self.client.post(url_admin, du_lieu).status_code, 405)
        self.assertFalse(self._da_dang_nhap())
        # Người đã đăng nhập cũng không dùng form này để dò mật khẩu tài khoản khác được.
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(url_admin, du_lieu).status_code, 405)

    def test_vao_admin_roi_dang_nhap_thi_quay_lai_admin(self):
        resp = self.client.get(reverse("admin:index"), follow=True)
        url_login = re.search(r'action="(/login/[^"]*)"', resp.content.decode())[1]
        resp = self.client.post(url_login, {
            "username": "cap_admin", "password": "test-password", "ma_captcha": lay_ma_captcha(self.client),
        }, follow=True)
        self.assertEqual(resp.request["PATH_INFO"], reverse("admin:index"))
        self.assertEqual(resp.status_code, 200)


class TaoTaiKhoanCaptchaTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user("cap_staff", password="x", is_staff=True))
        self.url = reverse("quantri_account_create")

    def test_sai_captcha_thi_khong_tao_tai_khoan(self):
        self.assertContains(self.client.get(self.url), reverse("captcha"))
        lay_ma_captcha(self.client)
        resp = self.client.post(self.url, {
            "ma_dinh_danh_cong": "SV_CAP", "ho_ten": "Sinh viên", "email": "",
            "loai_nguoi_dung": LoaiNguoiDung.SINH_VIEN, "ma_captcha": "SAI00",
        })
        self.assertContains(resp, "Mã xác nhận không đúng hoặc đã hết hạn")
        self.assertFalse(nguoi_dung.objects.filter(ma_dinh_danh_cong="SV_CAP").exists())
