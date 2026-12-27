from io import BytesIO

import openpyxl
from django.contrib.auth.models import User
from django.urls import reverse

from accounts.models import nguoi_dung
from accounts.tests_captcha import lay_ma_captcha
from core.constants import BanPhanCongTrangThai, NguoiDungTrangThai
from hethong.models import nhat_ky_he_thong
from hoso.models import ho_so
from phancong.models import ban_phan_cong
from phancong.services.allocation_service import (
    cong_bo_danh_sach_chinh_thuc,
    gui_ban_phan_cong_cho_giang_vien,
    gv_dong_y_tat_ca,
    thuat_toan_snake_draft,
)
from phancong.tests import _Sprint2DuLieuMau


class TaiKhoanSinhVienSauCongBoTestCase(_Sprint2DuLieuMau):
    def _cong_bo(self):
        bpc = ban_phan_cong.objects.create(dot=self.dot_test, nguoi_tao=self.user_tk)
        thuat_toan_snake_draft(self.dot_test, bpc, self.user_tk)
        gui_ban_phan_cong_cho_giang_vien(bpc, self.user_tk)
        for gv in [self.gv_tk, *self.ds_gv]:
            gv_dong_y_tat_ca(bpc, gv, gv.nguoi_dung)
        cong_bo_danh_sach_chinh_thuc(bpc, self.user_tk)
        return bpc

    def _tai_file(self):
        resp = self.client.post(reverse("phancong:xuat_tai_khoan_sinh_vien", kwargs={"dot_id": self.dot_test.id}))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Cache-Control"], "no-store")
        wb = openpyxl.load_workbook(BytesIO(resp.content))
        mat_khau = {}
        for ws in wb.worksheets[1:]:
            for row in ws.iter_rows(min_row=5, values_only=True):
                if row[0] is None:
                    continue
                mat_khau[row[1]] = (row[4], row[5], ws.title)
        return wb, mat_khau

    def test_khong_tai_duoc_truoc_khi_cong_bo(self):
        bpc = ban_phan_cong.objects.create(dot=self.dot_test, nguoi_tao=self.user_tk)
        thuat_toan_snake_draft(self.dot_test, bpc, self.user_tk)
        resp = self.client.post(
            reverse("phancong:xuat_tai_khoan_sinh_vien", kwargs={"dot_id": self.dot_test.id}), follow=True
        )
        self.assertContains(resp, "Chỉ tải được tài khoản sinh viên sau khi công bố")
        self.assertFalse(User.objects.filter(username="21110001").exists())

    def test_file_theo_gvhd_moi_sinh_vien_mot_mat_khau_rieng(self):
        self._cong_bo()
        resp = self.client.get(reverse("phancong:dashboard_dot", kwargs={"dot_id": self.dot_test.id}))
        self.assertContains(resp, "Tải tài khoản sinh viên")

        wb, mat_khau = self._tai_file()
        self.assertEqual(wb.sheetnames[0], "Hướng dẫn")
        self.assertEqual(len(wb.sheetnames), 1 + 5)  # 5 GVHD
        self.assertEqual(len(mat_khau), 20)
        cac_mk = [v[0] for v in mat_khau.values()]
        self.assertEqual(len(set(cac_mk)), 20)

        for hs in ho_so.objects.filter(dot=self.dot_test).select_related("sinh_vien__nguoi_dung", "giang_vien_huong_dan"):
            mk, _, sheet = mat_khau[hs.sinh_vien.ma_sinh_vien]
            self.assertTrue(sheet.startswith(hs.giang_vien_huong_dan.ma_can_bo))
            user = User.objects.get(username=hs.sinh_vien.ma_sinh_vien)
            self.assertTrue(user.check_password(mk))
            self.assertTrue(hs.sinh_vien.nguoi_dung.__class__.objects.get(pk=hs.sinh_vien.nguoi_dung.pk).phai_doi_mat_khau)

        log = nhat_ky_he_thong.objects.filter(hanh_dong="CAP_MAT_KHAU_TAM").last()
        self.assertIsNotNone(log)
        for mk in cac_mk:
            self.assertNotIn(mk, log.mo_ta)

    def test_tai_lai_cap_mat_khau_moi_va_bo_qua_nguoi_da_doi(self):
        self._cong_bo()
        _, lan1 = self._tai_file()
        ma_da_doi = "21110001"
        # Sinh viên 1 đăng nhập và tự đổi mật khẩu
        c = self.client_class()
        c.post(reverse("login"), {
            "username": ma_da_doi, "password": lan1[ma_da_doi][0], "ma_captcha": lay_ma_captcha(c),
        })
        resp = c.post(reverse("doi_mat_khau"), {
            "old_password": lan1[ma_da_doi][0],
            "new_password1": "MatKhauRieng#2026",
            "new_password2": "MatKhauRieng#2026",
        })
        self.assertEqual(resp.status_code, 302)

        _, lan2 = self._tai_file()
        self.assertEqual(lan2[ma_da_doi][0], "—")
        self.assertIn("Đã tự đặt mật khẩu", lan2[ma_da_doi][1])
        self.assertTrue(User.objects.get(username=ma_da_doi).check_password("MatKhauRieng#2026"))

        ma_khac = "21110002"
        self.assertNotEqual(lan1[ma_khac][0], lan2[ma_khac][0])
        u = User.objects.get(username=ma_khac)
        self.assertFalse(u.check_password(lan1[ma_khac][0]))
        self.assertTrue(u.check_password(lan2[ma_khac][0]))

    def test_sinh_vien_chua_kich_hoat_khong_duoc_cap(self):
        self._cong_bo()
        nguoi_dung.objects.filter(ma_dinh_danh_cong="21110003").update(trang_thai=NguoiDungTrangThai.CHUA_KICH_HOAT)
        _, mk = self._tai_file()
        self.assertEqual(mk["21110003"][0], "—")
        self.assertIn("Chưa kích hoạt", mk["21110003"][1])
        self.assertFalse(User.objects.filter(username="21110003").exists())

    def test_giang_vien_khong_tai_duoc(self):
        self._cong_bo()
        self.client.force_login(self.auth_gv[self.ds_gv[0].id])
        resp = self.client.post(reverse("phancong:xuat_tai_khoan_sinh_vien", kwargs={"dot_id": self.dot_test.id}))
        self.assertIn(resp.status_code, (302, 403))
        self.assertFalse(User.objects.filter(username="21110001").exists())
        self.client.force_login(self.auth_admin)
        self.assertEqual(
            self.client.get(reverse("phancong:xuat_tai_khoan_sinh_vien", kwargs={"dot_id": self.dot_test.id})).status_code,
            405,
        )

    def test_dang_nhap_mat_khau_tam_bat_buoc_doi(self):
        self._cong_bo()
        _, mk = self._tai_file()
        ma = "21110005"
        c = self.client_class()
        resp = c.post(reverse("login"), {
            "username": ma, "password": mk[ma][0], "ma_captcha": lay_ma_captcha(c),
        })
        self.assertRedirects(resp, reverse("doi_mat_khau"), fetch_redirect_response=False)

        # Mọi trang khác bị chuyển về trang đổi mật khẩu
        resp = c.get(reverse("sinhvien_portal"))
        self.assertRedirects(resp, reverse("doi_mat_khau"), fetch_redirect_response=False)
        resp = c.get(reverse("doi_mat_khau"))
        self.assertContains(resp, "mật khẩu tạm")

        # Không được giữ nguyên mật khẩu tạm
        resp = c.post(reverse("doi_mat_khau"), {
            "old_password": mk[ma][0], "new_password1": mk[ma][0], "new_password2": mk[ma][0],
        })
        self.assertContains(resp, "Mật khẩu mới phải khác mật khẩu hiện tại")

        resp = c.post(reverse("doi_mat_khau"), {
            "old_password": mk[ma][0], "new_password1": "Vinh@Thuctap2026", "new_password2": "Vinh@Thuctap2026",
        })
        self.assertRedirects(resp, reverse("sinhvien_portal"), fetch_redirect_response=False)
        self.assertFalse(nguoi_dung.objects.get(ma_dinh_danh_cong=ma).phai_doi_mat_khau)
        self.assertEqual(c.get(reverse("sinhvien_portal")).status_code, 200)
        self.assertTrue(nhat_ky_he_thong.objects.filter(hanh_dong="DOI_MAT_KHAU").exists())
