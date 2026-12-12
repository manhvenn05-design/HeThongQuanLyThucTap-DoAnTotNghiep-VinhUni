from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from accounts.models import nguoi_dung
from chamdiem.selectors import lay_sinh_vien_chua_san_sang_cham
from core.constants import DotLoai, DotTrangThai, HoSoTrangThai, LoaiMocThoiGian
from dots.models import dot, dot_moc_thoi_gian
from hoso.models import ho_so
from organization.models import giang_vien, khoa, sinh_vien


class SinhVienChuaSanSangChamTestCase(TestCase):
    def setUp(self):
        k = khoa.objects.create(ma_khoa="CNTT", ten_khoa="CNTT")
        nd_gv = nguoi_dung.objects.create(ma_dinh_danh_cong="CB_GV01", ho_ten="GV 1", loai_nguoi_dung="GIANG_VIEN")
        self.gv = giang_vien.objects.create(nguoi_dung=nd_gv, ma_can_bo="CB_GV01", khoa=k)
        self.auth_gv = User.objects.create_user(username="CB_GV01", password="x")
        self.dot = dot.objects.create(
            ma_dot="D1", ten_dot="Đợt 1", khoa=k, nam_hoc="2026-2027", hoc_ky=1,
            loai=DotLoai.THUC_TAP, trang_thai=DotTrangThai.CHAM_DIEM, nguoi_tao=nd_gv,
        )
        self.moc = dot_moc_thoi_gian.objects.create(
            dot=self.dot, ma_moc="MOC_NOP_BAO_CAO", ten_moc="Nộp báo cáo cuối", loai_moc=LoaiMocThoiGian.NOP_BAO_CAO,
            thu_tu=5, ngay_mo=timezone.now() + timedelta(days=30), han_cuoi=timezone.now() + timedelta(days=50),
        )
        self.hs = {}
        for i, tt in enumerate([HoSoTrangThai.DANG_THUC_HIEN, HoSoTrangThai.CHO_CHOT_DE_TAI, HoSoTrangThai.CHAM_HUONG_DAN], 1):
            nd = nguoi_dung.objects.create(ma_dinh_danh_cong=f"SV{i}", ho_ten=f"SV {i}", loai_nguoi_dung="SINH_VIEN")
            sv = sinh_vien.objects.create(nguoi_dung=nd, ma_sinh_vien=f"SV{i}", khoa=k)
            self.hs[tt] = ho_so.objects.create(dot=self.dot, sinh_vien=sv, trang_thai=tt, giang_vien_huong_dan=self.gv)

    def test_ly_do_tung_sinh_vien(self):
        ds = {item["ho_so"].trang_thai: item["ly_do"] for item in lay_sinh_vien_chua_san_sang_cham(self.gv)}
        self.assertEqual(set(ds), {HoSoTrangThai.DANG_THUC_HIEN, HoSoTrangThai.CHO_CHOT_DE_TAI})
        self.assertIn("Chưa chốt đề tài", ds[HoSoTrangThai.CHO_CHOT_DE_TAI])
        self.assertIn(timezone.localtime(self.moc.ngay_mo).strftime("%d/%m/%Y"), ds[HoSoTrangThai.DANG_THUC_HIEN])

        self.moc.ngay_mo = timezone.now() - timedelta(days=1)
        self.moc.save(update_fields=["ngay_mo"])
        ds = {item["ho_so"].trang_thai: item["ly_do"] for item in lay_sinh_vien_chua_san_sang_cham(self.gv)}
        self.assertIn("Phiếu chấm hướng dẫn mở ngay khi sinh viên nộp", ds[HoSoTrangThai.DANG_THUC_HIEN])

    def test_hien_tren_cong_giang_vien(self):
        self.client.force_login(self.auth_gv)
        resp = self.client.get("/giangvien/?tab=huongdan&sub=chamdiem")
        self.assertContains(resp, "Sinh viên chưa thể chấm hướng dẫn (2)")
