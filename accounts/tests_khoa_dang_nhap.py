from io import StringIO

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import nguoi_dung
from accounts.tests_captcha import lay_ma_captcha
from core.constants import LoaiNguoiDung, NguoiDungTrangThai
from hethong.models import nhat_ky_he_thong

SAI_MAT_KHAU = "mật khẩu không chính xác"
BI_KHOA = "Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên"


# Băm nhanh cho riêng test: mỗi test đăng nhập nhiều lần, logic khóa không phụ thuộc thuật toán băm.
@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class KhoaDangNhapTests(TestCase):
    def setUp(self):
        self.gv = self._tao("CB_GV77", LoaiNguoiDung.GIANG_VIEN)
        self.qt = self._tao("QT77", LoaiNguoiDung.QUAN_TRI)

    def _tao(self, ma, loai, **user_kw):
        User.objects.create_user(username=ma, password="mat-khau-dung", **user_kw)
        return nguoi_dung.objects.create(ma_dinh_danh_cong=ma, ho_ten=ma, loai_nguoi_dung=loai)

    def _dang_nhap(self, ten, mat_khau="sai", client=None):
        c = client or self.client_class()  # mỗi lần một phiên mới: xóa cookie không né được bộ đếm
        return c.post(reverse("login"), {
            "username": ten, "password": mat_khau, "ma_captcha": lay_ma_captcha(c),
        })

    def _sai(self, so_lan, ten="CB_GV77"):
        for _ in range(so_lan):
            resp = self._dang_nhap(ten)
        return resp

    def _trang_thai(self, nd):
        nd.refresh_from_db()
        return nd.trang_thai, User.objects.get(username=nd.ma_dinh_danh_cong).is_active

    def test_sai_5_lan_chua_khoa_lan_thu_6_thi_khoa(self):
        self.assertContains(self._sai(5), SAI_MAT_KHAU)
        self.assertEqual(self._trang_thai(self.gv), (NguoiDungTrangThai.HOAT_DONG, True))
        self.assertContains(self._sai(1), BI_KHOA)
        self.assertEqual(self._trang_thai(self.gv), (NguoiDungTrangThai.KHOA, False))
        self.assertEqual(self._trang_thai(self.qt), (NguoiDungTrangThai.HOAT_DONG, True))

    def test_da_khoa_thi_mat_khau_dung_cung_khong_vao_duoc(self):
        self._sai(6)
        c = self.client_class()
        self.assertContains(self._dang_nhap("CB_GV77", "mat-khau-dung", c), BI_KHOA)
        self.assertNotIn("_auth_user_id", c.session)

    def test_dang_nhap_dung_thi_dem_lai_tu_dau(self):
        self._sai(5)
        self.assertEqual(self._dang_nhap("CB_GV77", "mat-khau-dung").status_code, 302)
        self.assertContains(self._sai(5), SAI_MAT_KHAU)
        self.assertContains(self._sai(1), BI_KHOA)

    def test_doi_hoa_thuong_khong_ne_duoc_bo_dem(self):
        self._sai(3, "cb_gv77")
        self.assertContains(self._sai(3, "CB_GV77"), BI_KHOA)

    def test_sai_captcha_khong_tinh_la_sai_mat_khau(self):
        for _ in range(8):
            self.client.post(reverse("login"), {"username": "CB_GV77", "password": "sai", "ma_captcha": "SAI00"})
        self.assertEqual(self._trang_thai(self.gv), (NguoiDungTrangThai.HOAT_DONG, True))

    def test_phien_dang_mo_cua_tai_khoan_bi_khoa_mat_hieu_luc(self):
        c = self.client_class()
        self._dang_nhap("CB_GV77", "mat-khau-dung", c)
        self._sai(6)
        self.assertRedirects(
            c.get(reverse("giangvien_portal")), f"{reverse('login')}?next={reverse('giangvien_portal')}",
            fetch_redirect_response=False,
        )

    def test_chi_quan_tri_mo_khoa_duoc_va_dem_lai_tu_dau(self):
        self._sai(6)
        url = reverse("quantri_account_status", args=[self.gv.id])
        mo = {"trang_thai": NguoiDungTrangThai.HOAT_DONG}

        self._tao("CB_GV78", LoaiNguoiDung.GIANG_VIEN)
        gv_khac = self.client_class()
        self._dang_nhap("CB_GV78", "mat-khau-dung", gv_khac)
        self.assertEqual(gv_khac.post(url, mo).status_code, 403)
        self.assertEqual(self._trang_thai(self.gv), (NguoiDungTrangThai.KHOA, False))

        quan_tri = self.client_class()
        self._dang_nhap("QT77", "mat-khau-dung", quan_tri)
        self.assertRedirects(quan_tri.post(url, mo), reverse("quantri_accounts"))
        self.assertEqual(self._trang_thai(self.gv), (NguoiDungTrangThai.HOAT_DONG, True))
        self.assertContains(self._sai(5), SAI_MAT_KHAU)
        self.assertEqual(self._dang_nhap("CB_GV77", "mat-khau-dung").status_code, 302)

    def test_tai_khoan_khong_ton_tai_khong_ghi_nhat_ky(self):
        self.assertContains(self._sai(7, "KHONG_CO"), SAI_MAT_KHAU)
        self.assertFalse(nhat_ky_he_thong.objects.filter(hanh_dong="DANG_NHAP_SAI").exists())

    def test_tai_khoan_chua_kich_hoat_giu_nguyen_trang_thai(self):
        nguoi_dung.objects.filter(pk=self.gv.pk).update(trang_thai=NguoiDungTrangThai.CHUA_KICH_HOAT)
        User.objects.filter(username="CB_GV77").update(is_active=False)
        self.assertContains(self._sai(7), SAI_MAT_KHAU)
        self.assertEqual(self._trang_thai(self.gv), (NguoiDungTrangThai.CHUA_KICH_HOAT, False))

    def test_nhat_ky_khong_ghi_mat_khau_da_nhap(self):
        for _ in range(6):
            self._dang_nhap("CB_GV77", "MatKhauGoNham#1")
        nhat_ky = nhat_ky_he_thong.objects.filter(doi_tuong_loai="nguoi_dung", doi_tuong_id=self.gv.id)
        self.assertEqual(nhat_ky.filter(hanh_dong="DANG_NHAP_SAI").count(), 6)
        self.assertEqual(nhat_ky.filter(hanh_dong="KHOA_DO_DANG_NHAP_SAI").count(), 1)
        self.assertNotIn("MatKhauGoNham#1", " ".join(nhat_ky.values_list("mo_ta", flat=True)))

    def test_quan_tri_vien_cuoi_cung_bi_khoa_thi_mo_bang_lenh_may_chu(self):
        self.assertContains(self._sai(6, "QT77"), BI_KHOA)
        call_command("mo_khoa_tai_khoan", "QT77", stdout=StringIO())
        self.assertEqual(self._trang_thai(self.qt), (NguoiDungTrangThai.HOAT_DONG, True))
        self.assertEqual(self._dang_nhap("QT77", "mat-khau-dung").status_code, 302)
        with self.assertRaises(CommandError):
            call_command("mo_khoa_tai_khoan", "QT77", stdout=StringIO())

    def test_superuser_cung_bi_khoa_va_quan_tri_mo_duoc(self):
        su = self._tao("SU77", LoaiNguoiDung.QUAN_TRI, is_staff=True, is_superuser=True)
        self.assertContains(self._sai(6, "SU77"), BI_KHOA)
        quan_tri = self.client_class()
        self._dang_nhap("QT77", "mat-khau-dung", quan_tri)
        quan_tri.post(reverse("quantri_account_status", args=[su.id]), {"trang_thai": NguoiDungTrangThai.HOAT_DONG})
        self.assertEqual(self._trang_thai(su), (NguoiDungTrangThai.HOAT_DONG, True))

    def test_superuser_khong_co_danh_tinh_nghiep_vu(self):
        User.objects.create_superuser("root77", password="mat-khau-dung")
        self.assertContains(self._sai(5, "root77"), SAI_MAT_KHAU)
        self.assertContains(self._sai(1, "root77"), BI_KHOA)
        self.assertFalse(User.objects.get(username="root77").is_active)
        call_command("mo_khoa_tai_khoan", "root77", stdout=StringIO())
        self.assertEqual(self._dang_nhap("root77", "mat-khau-dung").status_code, 302)
