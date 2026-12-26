"""Kiểm thử tạo đợt hoàn chỉnh từ file đăng ký học phần của Phòng Đào tạo."""
import shutil
import tempfile
from datetime import date
from io import BytesIO, StringIO
from pathlib import Path

import openpyxl
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.constants import DotLoai, DotTrangThai, HoSoTrangThai, LanNhapTrangThai
from dots.models import dot
from hethong.models import nhat_ky_he_thong
from hoso.models import ho_so, lan_nhap_danh_sach
from hoso.services.dang_ky_hoc_phan_service import (
    doc_file_dang_ky, lich_moc_du_kien, ngay_bat_dau_demo, tao_file_mau,
)

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _file_dang_dong(rows):
    """File kiểu 'phẳng': thông tin học phần lặp lại ở từng dòng sinh viên."""
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in rows:
        ws.append(r)
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


TIEU_DE_PHANG = ["STT", "Mã SV", "Họ và tên", "Lớp", "Tên học phần", "Năm học", "Học kỳ",
                 "Từ tuần", "Đến tuần", "Ngày bắt đầu", "Ngày kết thúc", "Ngày đăng ký"]


def _dong_phang(i, mssv, ten_hp="Thực tập chuyên ngành", tu=1, den=10,
                bd=date(2026, 9, 7), kt=date(2026, 11, 15)):
    return [i, mssv, f"Sinh viên {i}", "K63-CNTT1", ten_hp, "2026 - 2027", "Học kỳ I", tu, den, bd, kt,
            "01/08/2026"]


class DocFileDangKyTestCase(TestCase):
    def test_file_mau_tot_nghiep(self):
        kq = doc_file_dang_ky(BytesIO(tao_file_mau(DotLoai.DO_AN)))
        hp = kq.hoc_phan
        self.assertEqual(kq.loi_chung, [])
        self.assertEqual(hp.loai, DotLoai.DO_AN)
        self.assertEqual((hp.nam_hoc, hp.hoc_ky, hp.tuan_bat_dau, hp.tuan_ket_thuc, hp.so_tuan),
                         ("2026-2027", 2, 22, 34, 13))
        self.assertEqual((hp.ngay_bat_dau, hp.ngay_ket_thuc), (date(2027, 1, 25), date(2027, 4, 25)))
        self.assertEqual(hp.ma_dot, "TTTN-2026-2027-HK2")
        self.assertEqual(hp.preset_key, "TT_TOT_NGHIEP_13_TUAN")
        self.assertEqual((kq.so_hop_le, kq.so_loi), (12, 2))
        self.assertEqual(kq.dong[0].ho_ten, "Nguyễn Khánh Duy")
        self.assertEqual(kq.dong[0].ngay_dang_ky, date(2026, 12, 2))

    def test_file_mau_chuyen_nganh(self):
        kq = doc_file_dang_ky(BytesIO(tao_file_mau(DotLoai.THUC_TAP)))
        self.assertEqual(kq.hoc_phan.loai, DotLoai.THUC_TAP)
        self.assertEqual(kq.hoc_phan.preset_key, "TT_CHUYEN_NGANH_13_TUAN")
        self.assertTrue(kq.tao_duoc)

    def test_file_phang_va_so_tuan_tuy_chinh(self):
        kq = doc_file_dang_ky(_file_dang_dong([TIEU_DE_PHANG] + [_dong_phang(i, f"22510610{i:02d}") for i in range(1, 4)]))
        hp = kq.hoc_phan
        self.assertEqual(kq.loi_chung, [])
        self.assertEqual((hp.loai, hp.nam_hoc, hp.hoc_ky, hp.so_tuan), (DotLoai.THUC_TAP, "2026-2027", 1, 10))
        self.assertEqual(hp.preset_key, "CUSTOM")
        self.assertEqual(kq.so_hop_le, 3)

    def test_nhieu_hoc_phan_trong_mot_file_bi_tu_choi(self):
        rows = [TIEU_DE_PHANG, _dong_phang(1, "2251061001"),
                _dong_phang(2, "2251061002", ten_hp="Thực tập tốt nghiệp")]
        kq = doc_file_dang_ky(_file_dang_dong(rows))
        self.assertTrue(any("một học phần" in loi for loi in kq.loi_chung))
        self.assertFalse(kq.tao_duoc)

    def test_ten_hoc_phan_khong_ro_loai(self):
        kq = doc_file_dang_ky(_file_dang_dong([TIEU_DE_PHANG, _dong_phang(1, "2251061001", ten_hp="Lập trình web")]))
        self.assertTrue(any("không cho biết" in loi for loi in kq.loi_chung))

    def test_tuan_khong_khop_ngay(self):
        kq = doc_file_dang_ky(_file_dang_dong([TIEU_DE_PHANG, _dong_phang(1, "2251061001", tu=1, den=13)]))
        self.assertTrue(any("không khớp" in loi for loi in kq.loi_chung))

    def test_file_khong_phai_excel(self):
        kq = doc_file_dang_ky(BytesIO(b"khong phai excel"))
        self.assertFalse(kq.tao_duoc)
        self.assertTrue(kq.loi_chung)

    def test_khong_co_cot_ma_sinh_vien(self):
        kq = doc_file_dang_ky(_file_dang_dong([["STT", "Họ tên"], [1, "A"]]))
        self.assertTrue(any("Mã sinh viên" in loi for loi in kq.loi_chung))


    def test_file_demo_khop_lich_theo_ngay(self):
        hom_nay = date(2026, 12, 26)
        bd = ngay_bat_dau_demo(hom_nay)
        self.assertEqual(bd, date(2026, 10, 12))  # thứ Hai, 10–11 tuần trước hôm demo
        for loai in (DotLoai.DO_AN, DotLoai.THUC_TAP):
            kq = doc_file_dang_ky(BytesIO(tao_file_mau(loai, ngay_bat_dau=bd)))
            hp = kq.hoc_phan
            self.assertEqual(kq.loi_chung, [])
            self.assertTrue(kq.tao_duoc)
            self.assertEqual((hp.loai, hp.nam_hoc, hp.hoc_ky, hp.so_tuan), (loai, "2026-2027", 1, 13))
            self.assertEqual((hp.tuan_bat_dau, hp.tuan_ket_thuc), (6, 18))
            self.assertEqual((hp.ngay_bat_dau, hp.ngay_ket_thuc), (bd, date(2027, 1, 10)))
            self.assertTrue(all(d.ngay_dang_ky < bd for d in kq.dong if d.ngay_dang_ky))
            # Hôm demo nằm trong cửa sổ mốc Nộp báo cáo cuối (tuần 9 → 12).
            moc_bao_cao = lich_moc_du_kien(hp)[4]
            self.assertEqual(moc_bao_cao["tuan"], 12)
            self.assertLessEqual(moc_bao_cao["ngay_mo"].date(), hom_nay)
            self.assertLess(hom_nay, moc_bao_cao["han_cuoi"].date())

    def test_file_demo_moi_ngay_trong_nam_deu_doc_duoc(self):
        from datetime import timedelta
        ngay = date(2026, 1, 1)
        while ngay.year == 2026:
            hp = doc_file_dang_ky(BytesIO(tao_file_mau(DotLoai.DO_AN, ngay_bat_dau=ngay_bat_dau_demo(ngay)))).hoc_phan
            self.assertEqual(hp.so_tuan, 13, ngay)
            ngay += timedelta(days=17)

    def test_sheet_huong_dan_khong_anh_huong_bo_doc(self):
        wb = openpyxl.load_workbook(BytesIO(tao_file_mau(DotLoai.DO_AN)))
        self.assertEqual(wb.sheetnames, ["Danh sách đăng ký", "Hướng dẫn"])
        self.assertEqual(doc_file_dang_ky(BytesIO(tao_file_mau(DotLoai.DO_AN))).so_hop_le, 12)


class TaoDotTuFileTestCase(TestCase):
    def setUp(self):
        call_command("demo_khoi_tao", stdout=StringIO())
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        ghi_de = override_settings(PRIVATE_MEDIA_ROOT=self.tmp)
        ghi_de.enable()
        self.addCleanup(ghi_de.disable)
        self.client.login(username="CB_TK01", password="Demo@2026")

    def _tai_len(self, noi_dung=None, ten="dang_ky.xlsx"):
        noi_dung = noi_dung if noi_dung is not None else tao_file_mau(DotLoai.DO_AN)
        return self.client.post(reverse("tao_dot_tu_file"), {
            "file_dang_ky": SimpleUploadedFile(ten, noi_dung, content_type=XLSX),
        })

    def test_tai_file_demo(self):
        r = self.client.get(reverse("file_mau_dang_ky") + "?loai=chuyen-nganh&demo=1")
        self.assertEqual(r.status_code, 200)
        self.assertIn("demo_dang_ky_thuc_tap_chuyen_nganh.xlsx", r["Content-Disposition"])
        hp = doc_file_dang_ky(BytesIO(r.content)).hoc_phan
        self.assertEqual((hp.loai, hp.ngay_bat_dau), (DotLoai.THUC_TAP, ngay_bat_dau_demo(timezone.localdate())))

    def test_thanh_tien_trinh_theo_trang_thai_that(self):
        import re
        self._tai_len()
        self.client.post(reverse("tao_dot_tu_file_xac_nhan"))
        d = dot.objects.get(ma_dot="TTTN-2026-2027-HK2")
        html = self.client.get(reverse("sprint1_dashboard_dot", args=[d.id])).content.decode()
        buoc_hien_tai = re.search(r'aria-current="step">(.*?)</li>', html, re.S).group(1)
        self.assertIn("Phân công GV", buoc_hien_tai)
        self.assertIn("Đang tiến hành", buoc_hien_tai)
        self.assertEqual(html.count('aria-current="step"'), 1)
        self.assertEqual(html.count("Đã xong"), 1)  # chỉ bước Chuẩn bị đã xong

    def test_cac_buoc_vong_doi(self):
        from hoso.views import _cac_buoc_vong_doi
        tt = lambda trang_thai: [b["trang_thai"] for b in _cac_buoc_vong_doi(trang_thai)]
        self.assertEqual(tt(DotTrangThai.CHUAN_BI), ["hien_tai"] + ["sap_toi"] * 5)
        self.assertEqual(tt(DotTrangThai.THUC_HIEN), ["xong"] * 3 + ["hien_tai", "sap_toi", "sap_toi"])
        self.assertEqual(tt(DotTrangThai.HOAN_TAT), ["xong"] * 6)

    def test_tao_dot_hoan_chinh_va_sang_phan_cong(self):
        r = self._tai_len()
        self.assertRedirects(r, reverse("tao_dot_tu_file_xem_truoc"))
        r = self.client.get(reverse("tao_dot_tu_file_xem_truoc"))
        self.assertContains(r, "TTTN-2026-2027-HK2")
        self.assertContains(r, "Dòng lỗi sẽ bị bỏ qua (2)")
        self.assertContains(r, "12 sinh viên ÷ 6 giảng viên của khoa")
        self.assertNotContains(r, 'name="so_sv_toi_da_moi_gv"')
        self.assertEqual(dot.objects.count(), 0)  # xem trước chưa ghi gì

        r = self.client.post(reverse("tao_dot_tu_file_xac_nhan"), {"so_sv_toi_da_moi_gv": "4"})
        d = dot.objects.get(ma_dot="TTTN-2026-2027-HK2")
        self.assertRedirects(r, reverse("phancong:dashboard_dot", args=[d.id]), fetch_redirect_response=False)
        self.assertEqual(d.trang_thai, DotTrangThai.PHAN_CONG)
        # 12 sinh viên hợp lệ ÷ 6 giảng viên của khoa (kể cả Trưởng khoa) = 2, tự tính, không nhập tay.
        self.assertEqual((d.loai, d.nam_hoc, d.hoc_ky, d.so_sv_toi_da_moi_gv), (DotLoai.DO_AN, "2026-2027", 2, 2))
        self.assertEqual(d.cac_moc_thoi_gian.count(), 6)
        self.assertEqual(d.cac_trong_so.count(), 3)
        moc_dau = d.cac_moc_thoi_gian.order_by("thu_tu").first()
        self.assertEqual(timezone.localtime(moc_dau.ngay_mo).date(), date(2027, 1, 25))
        self.assertEqual(ho_so.objects.filter(dot=d, trang_thai=HoSoTrangThai.TRONG_DANH_SACH).count(), 12)
        lan = lan_nhap_danh_sach.objects.get(dot=d)
        self.assertEqual((lan.trang_thai, lan.dong_hop_le, lan.dong_loi), (LanNhapTrangThai.DA_XAC_NHAN, 12, 2))
        self.assertTrue(Path(lan.duong_dan).resolve().is_relative_to(self.tmp.resolve()))
        self.assertTrue(nhat_ky_he_thong.objects.filter(hanh_dong="TAO_DOT_TU_FILE_DANG_KY", doi_tuong_id=d.id).exists())
        self.assertNotIn("tao_dot_tu_file", self.client.session)

    def test_khong_tao_trung_hoc_phan(self):
        self._tai_len()
        self.client.post(reverse("tao_dot_tu_file_xac_nhan"), {"so_sv_toi_da_moi_gv": "5"})
        self._tai_len()
        r = self.client.get(reverse("tao_dot_tu_file_xem_truoc"))
        self.assertContains(r, "đã được tạo trước đó")
        self.client.post(reverse("tao_dot_tu_file_xac_nhan"), {"so_sv_toi_da_moi_gv": "5"})
        self.assertEqual(dot.objects.count(), 1)

    def test_file_loi_khong_tao_dot(self):
        rows = [TIEU_DE_PHANG, _dong_phang(1, "2251061001", ten_hp="Lập trình web")]
        self._tai_len(_file_dang_dong(rows).getvalue())
        r = self.client.post(reverse("tao_dot_tu_file_xac_nhan"), {"so_sv_toi_da_moi_gv": "5"})
        self.assertRedirects(r, reverse("tao_dot_tu_file_xem_truoc"), fetch_redirect_response=False)
        self.assertEqual(dot.objects.count(), 0)

    def test_tu_choi_file_khong_phai_xlsx(self):
        r = self._tai_len(b"abc", ten="danh_sach.csv")
        self.assertRedirects(r, reverse("tao_dot"), fetch_redirect_response=False)
        self.assertNotIn("tao_dot_tu_file", self.client.session)

    def test_huy_xoa_file_cho(self):
        self._tai_len()
        duong_dan = Path(self.client.session["tao_dot_tu_file"]["duong_dan"])
        self.assertTrue(duong_dan.is_file())
        self.client.post(reverse("tao_dot_tu_file_huy"))
        self.assertFalse(duong_dan.exists())
        self.assertNotIn("tao_dot_tu_file", self.client.session)

    def test_giang_vien_khong_duoc_tao(self):
        self.client.logout()
        self.client.login(username="CB_GV01", password="Demo@2026")
        r = self._tai_len()
        self.assertFalse(r.get("Location", "").endswith(reverse("tao_dot_tu_file_xem_truoc")))
        self.assertNotIn("tao_dot_tu_file", self.client.session)
        self.assertEqual(dot.objects.count(), 0)

    def test_tai_file_mau(self):
        for tham_so, loai in (("", DotLoai.DO_AN), ("?loai=chuyen-nganh", DotLoai.THUC_TAP)):
            r = self.client.get(reverse("file_mau_dang_ky") + tham_so)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r["Content-Type"], XLSX)
            self.assertEqual(doc_file_dang_ky(BytesIO(r.content)).hoc_phan.loai, loai)

    def test_trang_mo_dot_co_o_tai_file(self):
        r = self.client.get(reverse("tao_dot"))
        self.assertContains(r, "Tạo đợt từ file đăng ký học phần")
        self.assertContains(r, "Tạo đợt thủ công")

    def test_trang_phan_cong_nhac_dong_bo_usmart(self):
        self._tai_len()
        self.client.post(reverse("tao_dot_tu_file_xac_nhan"), {"so_sv_toi_da_moi_gv": "5"})
        d = dot.objects.get()
        url = reverse("phancong:dashboard_dot", args=[d.id])
        self.assertContains(self.client.get(url), "12/12</strong> sinh viên chưa có điểm đầu vào")
        r = self.client.post(reverse("sync_usmart", kwargs={"dot_id": d.id}), {"tro_ve": "phancong"})
        self.assertRedirects(r, url, fetch_redirect_response=False)


class HanMucHuongDanTestCase(TestCase):
    def setUp(self):
        call_command("demo_khoi_tao", stdout=StringIO())
        from organization.models import khoa
        self.khoa = khoa.objects.get()

    def test_lam_tron_len(self):
        from hoso.services.dang_ky_hoc_phan_service import tinh_han_muc_huong_dan
        self.assertEqual(tinh_han_muc_huong_dan(12, self.khoa).han_muc, 2)
        self.assertEqual(tinh_han_muc_huong_dan(13, self.khoa).han_muc, 3)
        self.assertEqual(tinh_han_muc_huong_dan(1, self.khoa).han_muc, 1)

    def test_khoa_khong_co_giang_vien(self):
        from organization.models import khoa
        from hoso.services.dang_ky_hoc_phan_service import tinh_han_muc_huong_dan
        khoa_moi = khoa.objects.create(ma_khoa="KTEST", ten_khoa="Khoa thử")
        kq = tinh_han_muc_huong_dan(10, khoa_moi)
        self.assertIsNone(kq.han_muc)
        self.assertIn("chưa có giảng viên", kq.loi)

    def test_vuot_muc_toi_da(self):
        from hoso.services.dang_ky_hoc_phan_service import tinh_han_muc_huong_dan
        self.assertIn("vượt mức", tinh_han_muc_huong_dan(6 * 51, self.khoa).loi)
