from django.contrib.auth.models import User
from django.urls import reverse

from core.constants import DeTaiTrangThai, DotTrangThai, HoSoTrangThai
from detai.models import de_tai
from detai.services.topic_service import (
    TopicValidationError,
    gvhd_phe_duyet_de_tai,
    sinh_vien_chon_de_tai_goi_y,
    sinh_vien_de_xuat_de_tai,
    sinh_vien_huy_dang_ky_de_tai,
    tao_de_tai_goi_y,
)
from detai import tests as _tests_goc
from hethong.models import nhat_ky_he_thong, thong_bao
from thuchien.models import thong_tin_noi_thuc_tap


class _DuLieu(_tests_goc.Sprint3TopicTestCase):
    """Dùng lại dữ liệu mẫu Sprint 3 nhưng không chạy lại các test của lớp gốc."""


for _ten in [t for t in dir(_tests_goc.Sprint3TopicTestCase) if t.startswith("test_")]:
    setattr(_DuLieu, _ten, None)


class HuyDangKyDeTaiTestCase(_DuLieu):
    def setUp(self):
        super().setUp()
        self.auth_sv1 = User.objects.create_user(username="21110001", password="test-password")
        self.client.force_login(self.auth_sv1)

    def test_huy_de_xuat_dang_cho_duyet_qua_giao_dien(self):
        sinh_vien_de_xuat_de_tai(self.hs1, ten_de_tai="Đề tài thử", nguoi_thuc_hien=self.user_sv1)
        resp = self.client.get("/sinhvien/?step=2")
        self.assertContains(resp, "Hủy đăng ký / đề xuất")

        resp = self.client.post(reverse("detai:sinh_vien_huy_dang_ky"), follow=True)
        self.assertContains(resp, "Đã hủy đăng ký đề tài")
        self.assertFalse(de_tai.objects.filter(ho_so=self.hs1).exists())
        self.hs1.refresh_from_db()
        self.assertEqual(self.hs1.trang_thai, HoSoTrangThai.CHO_CHOT_DE_TAI)
        self.assertTrue(thong_bao.objects.filter(nguoi_nhan=self.user_gv1, tieu_de__contains="hủy đăng ký").exists())
        self.assertTrue(nhat_ky_he_thong.objects.filter(hanh_dong="HUY_DANG_KY_DE_TAI").exists())

        # Đề xuất lại được ngay
        dt = sinh_vien_de_xuat_de_tai(self.hs1, ten_de_tai="Đề tài mới", nguoi_thuc_hien=self.user_sv1)
        self.assertEqual(dt.trang_thai, DeTaiTrangThai.CHO_CHOT)

    def test_huy_tra_lai_cho_cho_de_tai_goi_y(self):
        gy = tao_de_tai_goi_y(self.dot_test, self.gv1, "Đề tài gợi ý 1 chỗ", so_luong_toi_da=1, nguoi_thuc_hien=self.user_gv1)
        sinh_vien_chon_de_tai_goi_y(self.hs1, gy, nguoi_thuc_hien=self.user_sv1)
        with self.assertRaises(TopicValidationError):
            sinh_vien_chon_de_tai_goi_y(self.hs2, gy, nguoi_thuc_hien=self.user_sv2)

        sinh_vien_huy_dang_ky_de_tai(self.hs1, nguoi_thuc_hien=self.user_sv1)
        dt2 = sinh_vien_chon_de_tai_goi_y(self.hs2, gy, nguoi_thuc_hien=self.user_sv2)
        self.assertEqual(dt2.de_tai_goi_y, gy)

    def test_khong_huy_duoc_de_tai_da_chot(self):
        dt = sinh_vien_de_xuat_de_tai(self.hs1, ten_de_tai="Đề tài thử", nguoi_thuc_hien=self.user_sv1)
        gvhd_phe_duyet_de_tai(dt, chap_nhan=True, nguoi_thuc_hien=self.user_gv1)
        resp = self.client.get("/sinhvien/?step=2")
        self.assertNotContains(resp, "Hủy đăng ký / đề xuất")
        self.hs1.refresh_from_db()
        with self.assertRaises(TopicValidationError):
            sinh_vien_huy_dang_ky_de_tai(self.hs1, nguoi_thuc_hien=self.user_sv1)
        self.assertTrue(de_tai.objects.filter(id=dt.id, trang_thai=DeTaiTrangThai.DA_CHOT).exists())

    def test_khong_co_de_tai_thi_bao_loi(self):
        resp = self.client.post(reverse("detai:sinh_vien_huy_dang_ky"), follow=True)
        self.assertContains(resp, "không có đề tài nào đang chờ duyệt")

    def test_chi_nhan_post(self):
        self.assertEqual(self.client.get(reverse("detai:sinh_vien_huy_dang_ky")).status_code, 405)


class KhaiBaoDonViTuGiaiDoanChotDeTaiTestCase(_DuLieu):
    def setUp(self):
        super().setUp()
        self.auth_sv1 = User.objects.create_user(username="21110001", password="test-password")
        self.client.force_login(self.auth_sv1)

    def test_khai_bao_don_vi_khi_dang_chot_de_tai(self):
        resp = self.client.get("/sinhvien/?step=3&sub=enterprise")
        self.assertContains(resp, "Cập nhật thông tin DN")
        resp = self.client.get("/sinhvien/?step=3&sub=logs")
        self.assertContains(resp, "Nộp minh chứng mở khi đợt chuyển sang giai đoạn Thực hiện")

        resp = self.client.post(reverse("thuchien:sinh_vien_luu_noi_thuc_tap"), {
            "ten_don_vi": "Công ty Phần mềm Vinh",
            "nguoi_xac_nhan": "Nguyễn Văn Đ",
            "chuc_vu": "Trưởng phòng",
        }, follow=True)
        self.assertContains(resp, "Đã lưu thành công thông tin đơn vị thực tập")
        self.assertTrue(thong_tin_noi_thuc_tap.objects.filter(ho_so=self.hs1, ten_don_vi="Công ty Phần mềm Vinh").exists())

    def test_khong_khai_bao_khi_dot_chua_toi_chot_de_tai(self):
        self.dot_test.trang_thai = DotTrangThai.PHAN_CONG
        self.dot_test.save(update_fields=["trang_thai"])
        resp = self.client.post(reverse("thuchien:sinh_vien_luu_noi_thuc_tap"), {
            "ten_don_vi": "Công ty X", "nguoi_xac_nhan": "Người Y",
        })
        self.assertEqual(resp.status_code, 403)
        self.assertFalse(thong_tin_noi_thuc_tap.objects.filter(ho_so=self.hs1).exists())


class ThongBaoDongMinhChungTestCase(_DuLieu):
    def test_giai_doan_cham_diem_bao_ro_va_an_nut_nop(self):
        from hoso.models import ho_so
        self.dot_test.trang_thai = DotTrangThai.CHAM_DIEM
        self.dot_test.save(update_fields=["trang_thai"])
        ho_so.objects.filter(pk=self.hs1.pk).update(trang_thai=HoSoTrangThai.DANG_THUC_HIEN)
        self.client.force_login(User.objects.create_user(username="21110001", password="x"))
        resp = self.client.get("/sinhvien/?step=3&sub=logs")
        self.assertContains(resp, "Giai đoạn nộp minh chứng tiến độ đã kết thúc")
        self.assertContains(resp, "Nộp báo cáo cuối ở Bước 4")
        self.assertNotContains(resp, "Nộp minh chứng đầu tiên")
