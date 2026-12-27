import shutil
import tempfile
from io import BytesIO
from pathlib import Path

import openpyxl
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse

from hoso.models import lan_nhap_danh_sach
from phancong.tests import _Sprint2DuLieuMau


class TepExcelDanhSachSinhVienTests(_Sprint2DuLieuMau):
    def setUp(self):
        super().setUp()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        ghi_de = override_settings(PRIVATE_MEDIA_ROOT=self.tmp)
        ghi_de.enable()
        self.addCleanup(ghi_de.disable)

    def _tai_len(self):
        wb = openpyxl.Workbook()
        wb.active.append(["STT", "MSSV", "Họ và tên", "Lớp"])
        wb.active.append([1, "2299000001", "Sinh viên thử", "K63"])
        buf = BytesIO()
        wb.save(buf)
        return self.client.post(reverse("upload_excel", args=[self.dot_test.id]), {
            "file_excel": SimpleUploadedFile("danh sách.xlsx", buf.getvalue()),
        }, follow=True)

    def test_luu_vao_vung_rieng_tu_khong_nam_trong_media(self):
        self._tai_len()
        lan_nhap = lan_nhap_danh_sach.objects.get()
        self.assertEqual((lan_nhap.ten_tep, lan_nhap.dong_hop_le), ("danh sách.xlsx", 1))
        duong_dan = Path(lan_nhap.duong_dan)
        self.assertTrue(duong_dan.is_file())
        self.assertTrue(duong_dan.is_relative_to(self.tmp))
        self.assertFalse(duong_dan.is_relative_to(settings.MEDIA_ROOT))

    @override_settings(EXCEL_IMPORT_MAX_UPLOAD_BYTES=1024)
    def test_tu_choi_file_qua_lon(self):
        self.assertContains(self._tai_len(), "File quá lớn")
        self.assertFalse(lan_nhap_danh_sach.objects.exists())
        self.assertEqual(list(self.tmp.rglob("*.xlsx")), [])
