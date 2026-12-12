import shutil
import tempfile
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse

from core.constants import DeTaiTrangThai
from detai import tests as _tests_goc
from detai.models import de_tai, tep_minh_hoa_de_tai
from detai.services.topic_service import gvhd_phe_duyet_de_tai

PNG_1PX = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
)


class _DuLieu(_tests_goc.Sprint3TopicTestCase):
    pass


for _ten in [t for t in dir(_tests_goc.Sprint3TopicTestCase) if t.startswith("test_")]:
    setattr(_DuLieu, _ten, None)


class TepMinhHoaDeTaiTestCase(_DuLieu):
    def setUp(self):
        super().setUp()
        self.kho = tempfile.mkdtemp()
        self._ghi_de = override_settings(PRIVATE_MEDIA_ROOT=self.kho)
        self._ghi_de.enable()
        self.auth_sv1 = User.objects.create_user(username="21110001", password="test-password")
        self.auth_sv2 = User.objects.create_user(username="21110002", password="test-password")
        self.client.force_login(self.auth_sv1)

    def tearDown(self):
        self._ghi_de.disable()
        shutil.rmtree(self.kho, ignore_errors=True)
        super().tearDown()

    def _gui(self, **them):
        data = {"loai_dang_ky": "DE_XUAT", "ten_de_tai": "Hệ thống điểm danh bằng khuôn mặt", "mo_ta": "Mô tả"}
        data.update(them)
        return self.client.post(reverse("detai:sinh_vien_dang_ky"), data, follow=True)

    def _tep_tren_dia(self):
        return [p for p in Path(self.kho).rglob("*") if p.is_file()]

    def test_gui_de_xuat_kem_anh_pdf_va_lien_ket(self):
        resp = self._gui(
            tep_minh_hoa=[
                SimpleUploadedFile("giao_dien.png", PNG_1PX, content_type="image/png"),
                SimpleUploadedFile("y_tuong.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
            ],
            lien_ket_minh_hoa="https://drive.google.com/file/d/abc/view\n",
        )
        self.assertContains(resp, "Đã gửi đề xuất đề tài")
        dt = de_tai.objects.get(ho_so=self.hs1)
        teps = list(dt.cac_tep_minh_hoa.all())
        self.assertEqual(len(teps), 3)
        self.assertEqual(len(self._tep_tren_dia()), 2)
        self.assertContains(resp, "giao_dien.png")

        anh = next(t for t in teps if t.ten_tep == "giao_dien.png")
        r = self.client.get(reverse("detai:xem_tep_minh_hoa", args=[anh.id]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "image/png")
        self.assertIn("inline", r["Content-Disposition"])
        self.assertEqual(r["X-Content-Type-Options"], "nosniff")

        # GVHD xem được và thấy trong hàng đợi duyệt
        self.client.force_login(self.auth_gv1)
        self.assertEqual(self.client.get(reverse("detai:xem_tep_minh_hoa", args=[anh.id])).status_code, 200)
        r = self.client.get("/giangvien/?tab=huongdan&sub=detai")
        self.assertContains(r, "Tệp minh họa (3)")
        self.assertContains(r, "y_tuong.pdf")

    def test_nguoi_khong_lien_quan_khong_xem_duoc(self):
        self._gui(tep_minh_hoa=[SimpleUploadedFile("a.png", PNG_1PX, content_type="image/png")])
        tep = tep_minh_hoa_de_tai.objects.get()
        self.client.force_login(self.auth_sv2)
        self.assertEqual(self.client.get(reverse("detai:xem_tep_minh_hoa", args=[tep.id])).status_code, 403)
        self.client.force_login(self.auth_gv2)
        self.assertEqual(self.client.get(reverse("detai:xem_tep_minh_hoa", args=[tep.id])).status_code, 403)

    def test_tep_sai_dinh_dang_khong_luu_ca_de_tai(self):
        resp = self._gui(tep_minh_hoa=[SimpleUploadedFile("hack.html", b"<script>", content_type="text/html")])
        self.assertContains(resp, "không đúng định dạng")
        self.assertFalse(de_tai.objects.filter(ho_so=self.hs1).exists())
        self.assertEqual(self._tep_tren_dia(), [])

    def test_qua_so_luong_va_lien_ket_khong_https(self):
        resp = self._gui(lien_ket_minh_hoa="http://example.com/video")
        self.assertContains(resp, "HTTPS")
        resp = self._gui(lien_ket_minh_hoa="\n".join(f"https://example.com/{i}" for i in range(6)))
        self.assertContains(resp, "tối đa 5")
        self.assertFalse(de_tai.objects.filter(ho_so=self.hs1).exists())

    @override_settings(DE_TAI_TEP_MAX_UPLOAD_BYTES=10)
    def test_tep_qua_dung_luong(self):
        resp = self._gui(tep_minh_hoa=[SimpleUploadedFile("lon.mp4", b"x" * 11, content_type="video/mp4")])
        self.assertContains(resp, "vượt quá")
        self.assertFalse(de_tai.objects.filter(ho_so=self.hs1).exists())

    def test_them_xoa_tep_va_khoa_sau_khi_chot(self):
        self._gui()
        dt = de_tai.objects.get(ho_so=self.hs1)
        r = self.client.post(
            reverse("detai:them_tep_minh_hoa", args=[dt.id]),
            {"tep_minh_hoa": SimpleUploadedFile("slide.pptx", b"pptx", content_type="application/octet-stream")},
            follow=True,
        )
        self.assertContains(r, "Đã thêm 1 tệp")
        tep = dt.cac_tep_minh_hoa.get()
        r = self.client.get(reverse("detai:xem_tep_minh_hoa", args=[tep.id]))
        self.assertIn("attachment", r["Content-Disposition"])
        r.close()

        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.post(reverse("detai:xoa_tep_minh_hoa", args=[tep.id]), follow=True)
        self.assertContains(r, "Đã xóa tệp minh họa")
        self.assertFalse(dt.cac_tep_minh_hoa.exists())
        self.assertEqual(self._tep_tren_dia(), [])

        self.client.post(
            reverse("detai:them_tep_minh_hoa", args=[dt.id]),
            {"lien_ket_minh_hoa": "https://youtu.be/demo"},
        )
        gvhd_phe_duyet_de_tai(dt, chap_nhan=True, nguoi_thuc_hien=self.user_gv1)
        tep = dt.cac_tep_minh_hoa.get()
        r = self.client.post(reverse("detai:xoa_tep_minh_hoa", args=[tep.id]), follow=True)
        self.assertContains(r, "đã được chốt")
        self.assertTrue(dt.cac_tep_minh_hoa.exists())

        # Sinh viên khác không thêm được vào đề tài của người khác
        self.client.force_login(self.auth_sv2)
        r = self.client.post(reverse("detai:them_tep_minh_hoa", args=[dt.id]), {"lien_ket_minh_hoa": "https://x.y/z"})
        self.assertEqual(r.status_code, 403)

    def test_nop_lai_sau_tra_lai_giu_tep_va_huy_xoa_tep(self):
        self._gui(tep_minh_hoa=[SimpleUploadedFile("a.png", PNG_1PX, content_type="image/png")])
        dt = de_tai.objects.get(ho_so=self.hs1)
        gvhd_phe_duyet_de_tai(dt, chap_nhan=False, gop_y="Bổ sung phạm vi", nguoi_thuc_hien=self.user_gv1)
        self._gui(ten_de_tai="Bản sửa")
        dt_moi = de_tai.objects.get(ho_so=self.hs1, trang_thai=DeTaiTrangThai.CHO_CHOT)
        self.assertEqual(dt_moi.cac_tep_minh_hoa.count(), 1)

        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("detai:sinh_vien_huy_dang_ky"))
        self.assertFalse(tep_minh_hoa_de_tai.objects.filter(de_tai_id=dt_moi.id).exists())
        self.assertEqual(self._tep_tren_dia(), [])
