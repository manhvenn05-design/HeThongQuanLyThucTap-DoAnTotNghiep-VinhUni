"""Hạn mức tự tính sát (số SV ÷ số GV): sinh viên bị từ chối vẫn phân công lại được, kể cả vượt hạn mức."""
import shutil
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import nguoi_dung
from core.constants import DotLoai, PhanCongHuongDanTrangThai
from hethong.models import nhat_ky_he_thong
from hoso.services.dang_ky_hoc_phan_service import tao_dot_tu_file_dang_ky, tao_file_mau
from organization.models import giang_vien
from phancong.models import phan_cong_huong_dan
from phancong.services.allocation_service import (
    gan_sinh_vien_thu_cong,
    gui_ban_phan_cong_cho_giang_vien,
    gv_phan_hoi_phan_cong,
    lay_hoac_tao_ban_phan_cong,
    thuat_toan_snake_draft,
)

HIEU_LUC = (PhanCongHuongDanTrangThai.CHO_XAC_NHAN, PhanCongHuongDanTrangThai.DONG_Y, PhanCongHuongDanTrangThai.NHAP)


class VuotHanMucKhiPhanCongLaiTestCase(TestCase):
    def setUp(self):
        call_command("demo_khoi_tao", stdout=StringIO())
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        tep = tmp / "dang_ky.xlsx"
        tep.write_bytes(tao_file_mau(DotLoai.DO_AN))
        self.truong_khoa = nguoi_dung.objects.get(ma_dinh_danh_cong="CB_TK01")
        khoa_obj = giang_vien.objects.get(ma_can_bo="CB_TK01").khoa
        self.dot, _ = tao_dot_tu_file_dang_ky(duong_dan=tep, ten_tep=tep.name, khoa_obj=khoa_obj,
                                              nguoi_tao=self.truong_khoa)
        self.assertEqual(self.dot.so_sv_toi_da_moi_gv, 2)  # 12 SV ÷ 6 GV
        self.bpc = lay_hoac_tao_ban_phan_cong(self.dot, self.truong_khoa)
        thuat_toan_snake_draft(self.dot, self.bpc, self.truong_khoa)
        gui_ban_phan_cong_cho_giang_vien(self.bpc, self.truong_khoa)
        self.bpc.refresh_from_db()

    def _tai(self, gv_id):
        return phan_cong_huong_dan.objects.filter(ban_phan_cong=self.bpc, giang_vien_id=gv_id,
                                                  trang_thai__in=HIEU_LUC).count()

    def _tu_choi(self, pc):
        gv_phan_hoi_phan_cong(pc, dong_y=False, ly_do="Đang quá tải", nguoi_thuc_hien=pc.giang_vien.nguoi_dung)
        pc.refresh_from_db()
        return pc

    def test_moi_gv_vua_du_han_muc_sau_khi_chia(self):
        for gv in giang_vien.objects.all():
            self.assertEqual(self._tai(gv.id), 2)

    def test_phan_bo_lai_tu_dong_duoc_vuot_han_muc(self):
        pc = self._tu_choi(phan_cong_huong_dan.objects.filter(ban_phan_cong=self.bpc).order_by("id").first())
        gv_tu_choi = pc.giang_vien_id
        so = thuat_toan_snake_draft(self.dot, self.bpc, self.truong_khoa)
        self.assertEqual(so, 1)
        moi = phan_cong_huong_dan.objects.get(ban_phan_cong=self.bpc, ho_so=pc.ho_so)
        self.assertEqual(moi.trang_thai, PhanCongHuongDanTrangThai.CHO_XAC_NHAN)
        self.assertNotEqual(moi.giang_vien_id, gv_tu_choi)
        self.assertEqual(self._tai(moi.giang_vien_id), 3)
        self.assertTrue(nhat_ky_he_thong.objects.filter(
            hanh_dong="PHAN_BO_BO_SUNG_GVHD", mo_ta__contains="Vượt hạn mức").exists())

    def test_gan_tay_sinh_vien_bi_tu_choi_cho_gv_da_day(self):
        pc = self._tu_choi(phan_cong_huong_dan.objects.filter(ban_phan_cong=self.bpc).order_by("id").first())
        gv_khac = giang_vien.objects.exclude(id=pc.giang_vien_id).first()
        moi = gan_sinh_vien_thu_cong(self.bpc, pc.ho_so_id, gv_khac.id, self.truong_khoa)
        self.assertEqual(moi.giang_vien_id, gv_khac.id)
        self.assertEqual(self._tai(gv_khac.id), 3)
        self.assertTrue(nhat_ky_he_thong.objects.filter(
            hanh_dong="GAN_GVHD_THU_CONG", mo_ta__contains="vượt hạn mức").exists())

    def test_sinh_vien_khong_bi_tu_choi_van_bi_chan_khi_gv_day(self):
        pc = phan_cong_huong_dan.objects.filter(ban_phan_cong=self.bpc).order_by("id").first()
        gv_khac = giang_vien.objects.exclude(id=pc.giang_vien_id).first()
        with self.assertRaisesMessage(ValueError, "đã đạt hạn mức tối đa"):
            gan_sinh_vien_thu_cong(self.bpc, pc.ho_so_id, gv_khac.id, self.truong_khoa)

    def test_khong_gan_lai_dung_gv_da_tu_choi(self):
        pc = self._tu_choi(phan_cong_huong_dan.objects.filter(ban_phan_cong=self.bpc).order_by("id").first())
        with self.assertRaisesMessage(ValueError, "đã từ chối"):
            gan_sinh_vien_thu_cong(self.bpc, pc.ho_so_id, pc.giang_vien_id, self.truong_khoa)

    def test_hop_thoai_gan_tay_mo_cho_gv_da_day_voi_sv_bi_tu_choi(self):
        pc = self._tu_choi(phan_cong_huong_dan.objects.filter(ban_phan_cong=self.bpc).order_by("id").first())
        self.client.login(username="CB_TK01", password="Demo@2026")
        r = self.client.get(reverse("phancong:dashboard_dot", args=[self.dot.id]))
        self.assertContains(r, f"'{pc.giang_vien_id}')\"")  # truyền id GV đã từ chối cho hộp thoại
        self.assertContains(r, 'id="modalVuotHanMuc"')
