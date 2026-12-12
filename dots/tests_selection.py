"""Kiểm thử cách chọn đợt làm việc cho Trưởng khoa, giảng viên và sinh viên khi có nhiều đợt."""
from types import SimpleNamespace

from django.contrib.auth.models import User
from django.test import TestCase

from accounts.models import nguoi_dung, nguoi_dung_vai_tro, vai_tro
from core.constants import DotLoai, DotTrangThai, HoSoTrangThai, MaVaiTro
from dots.models import dot
from dots.selectors import lay_dot_cho_truong_khoa
from hoso.models import ho_so
from organization.models import giang_vien, khoa, sinh_vien
from organization.selectors import _lay_dot_cho_giang_vien, lay_ho_so_cua_sinh_vien


class DotSelectionTestCase(TestCase):
    def setUp(self):
        self.khoa_a = khoa.objects.create(ma_khoa="CNTT", ten_khoa="Khoa CNTT")
        self.khoa_b = khoa.objects.create(ma_khoa="DIEN", ten_khoa="Khoa Điện")
        self.dean_identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_TK01", ho_ten="Trưởng khoa A",
            email="tk-a@example.test", loai_nguoi_dung="CAN_BO",
        )
        role = vai_tro.objects.create(ma_vai_tro=MaVaiTro.TRUONG_KHOA, ten_vai_tro="Trưởng khoa")
        nguoi_dung_vai_tro.objects.create(nguoi_dung=self.dean_identity, vai_tro=role, khoa=self.khoa_a)
        self.dean_user = User.objects.create_user(username="CB_TK01", password="x-test-pass")

        self.dot_a_cu = self._dot(self.khoa_a, "A_CU", DotTrangThai.HOAN_TAT)
        self.dot_a_th = self._dot(self.khoa_a, "A_TH", DotTrangThai.THUC_HIEN)
        self.dot_a_cb = self._dot(self.khoa_a, "A_CB", DotTrangThai.CHUAN_BI)
        self.dot_b = self._dot(self.khoa_b, "B_CD", DotTrangThai.CHAM_DIEM)

    def _dot(self, k, ma, trang_thai):
        return dot.objects.create(
            khoa=k, ma_dot=ma, ten_dot=f"Đợt {ma}", nam_hoc="2026-2027", hoc_ky=1,
            loai=DotLoai.THUC_TAP, trang_thai=trang_thai, nguoi_tao=self.dean_identity,
        )

    def _request(self, session=None):
        return SimpleNamespace(user=self.dean_user, session=session or {})

    def test_dean_gets_preferred_status_within_own_faculty(self):
        chosen = lay_dot_cho_truong_khoa(self._request(), None, [DotTrangThai.THUC_HIEN])
        self.assertEqual(chosen, self.dot_a_th)
        # Đợt khoa khác không bao giờ được chọn, kể cả khi đúng giai đoạn ưu tiên.
        chosen = lay_dot_cho_truong_khoa(self._request(), None, [DotTrangThai.CHAM_DIEM])
        self.assertEqual(chosen, self.dot_a_cb)

    def test_dean_session_choice_wins_only_for_own_faculty(self):
        chosen = lay_dot_cho_truong_khoa(
            self._request({"active_dot_id": self.dot_a_cu.id}), None, [DotTrangThai.THUC_HIEN]
        )
        self.assertEqual(chosen, self.dot_a_cu)
        chosen = lay_dot_cho_truong_khoa(
            self._request({"active_dot_id": self.dot_b.id}), None, [DotTrangThai.THUC_HIEN]
        )
        self.assertEqual(chosen, self.dot_a_th)

    def test_user_without_identity_gets_no_batch(self):
        stranger = User.objects.create_user(username="khong_ton_tai", password="x-test-pass")
        request = SimpleNamespace(user=stranger, session={})
        self.assertIsNone(lay_dot_cho_truong_khoa(request, None, [DotTrangThai.THUC_HIEN]))

    def test_lecturer_keeps_seeing_batch_in_grading_stage(self):
        gv_identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_GV01", ho_ten="GV Một",
            email="gv1@example.test", loai_nguoi_dung="CAN_BO",
        )
        gv = giang_vien.objects.create(nguoi_dung=gv_identity, khoa=self.khoa_a, ma_can_bo="CB_GV01")
        sv_identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="SV001", ho_ten="SV Một",
            email="sv1@example.test", loai_nguoi_dung="SINH_VIEN",
        )
        sv = sinh_vien.objects.create(nguoi_dung=sv_identity, khoa=self.khoa_a, ma_sinh_vien="SV001")
        grading = self._dot(self.khoa_a, "A_GRADE", DotTrangThai.CHAM_DIEM)
        ho_so.objects.create(
            dot=grading, sinh_vien=sv, giang_vien_huong_dan=gv,
            trang_thai=HoSoTrangThai.CHAM_HUONG_DAN,
        )
        self.assertEqual(_lay_dot_cho_giang_vien(gv), grading)

    def test_student_dossier_lookup_prefers_matching_status(self):
        sv_identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="SV002", ho_ten="SV Hai",
            email="sv2@example.test", loai_nguoi_dung="SINH_VIEN",
        )
        sv = sinh_vien.objects.create(nguoi_dung=sv_identity, khoa=self.khoa_a, ma_sinh_vien="SV002")
        dang_lam = ho_so.objects.create(
            dot=self.dot_a_th, sinh_vien=sv, trang_thai=HoSoTrangThai.DANG_THUC_HIEN,
        )
        moi_hon = ho_so.objects.create(
            dot=self.dot_a_cb, sinh_vien=sv, trang_thai=HoSoTrangThai.TRONG_DANH_SACH,
        )
        self.assertEqual(lay_ho_so_cua_sinh_vien(sv, HoSoTrangThai.DANG_THUC_HIEN), dang_lam)
        self.assertEqual(lay_ho_so_cua_sinh_vien(sv, HoSoTrangThai.HOAN_TAT), moi_hon)
