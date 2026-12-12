from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from accounts.models import nguoi_dung, nguoi_dung_vai_tro, vai_tro
from core.constants import DotLoai, DotTrangThai, HoSoTrangThai, MaVaiTro
from core.state import StateTransitionError, chuyen_trang_thai_dot, chuyen_trang_thai_ho_so
from dots.models import dot
from hoso.models import ho_so
from organization.models import khoa, sinh_vien


class CentralStateTransitionTests(TestCase):
    def setUp(self):
        self.faculty = khoa.objects.create(ma_khoa="STATE", ten_khoa="Khoa kiểm thử trạng thái")
        self.actor = nguoi_dung.objects.create(
            ma_dinh_danh_cong="STATE_ACTOR", ho_ten="Người kiểm thử", loai_nguoi_dung="CAN_BO"
        )
        self.batch = dot.objects.create(
            ma_dot="STATE_BATCH",
            ten_dot="Đợt kiểm thử",
            loai=DotLoai.DO_AN,
            hoc_ky=1,
            nam_hoc="2026-2027",
            khoa=self.faculty,
            trang_thai=DotTrangThai.CHUAN_BI,
            nguoi_tao=self.actor,
        )
        student_identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="STATE_STUDENT", ho_ten="Sinh viên kiểm thử", loai_nguoi_dung="SINH_VIEN"
        )
        student = sinh_vien.objects.create(
            nguoi_dung=student_identity,
            ma_sinh_vien="STATE_STUDENT",
            khoa=self.faculty,
        )
        self.dossier = ho_so.objects.create(dot=self.batch, sinh_vien=student)

    def test_batch_cannot_skip_lifecycle_stages(self):
        with self.assertRaises(StateTransitionError):
            chuyen_trang_thai_dot(
                self.batch,
                DotTrangThai.THUC_HIEN,
                self.actor,
                ly_do="Không được bỏ qua các giai đoạn.",
            )

        self.batch.refresh_from_db()
        self.assertEqual(self.batch.trang_thai, DotTrangThai.CHUAN_BI)

    def test_dossier_rejects_invalid_backwards_transition(self):
        self.dossier.trang_thai = HoSoTrangThai.HOAN_TAT
        self.dossier.save(update_fields=["trang_thai"])

        with self.assertRaises(StateTransitionError):
            chuyen_trang_thai_ho_so(
                self.dossier,
                HoSoTrangThai.DANG_THUC_HIEN,
                self.actor,
                ly_do="Hồ sơ đã hoàn tất.",
            )

        self.dossier.refresh_from_db()
        self.assertEqual(self.dossier.trang_thai, HoSoTrangThai.HOAN_TAT)

    def test_dossier_allows_defined_next_transition(self):
        chuyen_trang_thai_ho_so(
            self.dossier,
            HoSoTrangThai.CHO_XAC_NHAN,
            self.actor,
            ly_do="Gửi phân công GVHD.",
        )

        self.dossier.refresh_from_db()
        self.assertEqual(self.dossier.trang_thai, HoSoTrangThai.CHO_XAC_NHAN)

    def test_anonymous_users_are_redirected_from_business_dashboards(self):
        protected_urls = [
            reverse("sprint1_dashboard"),
            reverse("phancong:dashboard"),
            reverse("detai:dashboard"),
            reverse("thuchien:dashboard"),
            reverse("chamdiem:dashboard"),
            reverse("hethong:dashboard"),
            reverse("quantri"),
            reverse("giangvien_portal"),
            reverse("sinhvien_portal"),
        ]

        for url in protected_urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 302)

    def test_student_cannot_access_dean_dashboard(self):
        student_identity = self.dossier.sinh_vien.nguoi_dung
        user = User.objects.create_user(
            username=student_identity.ma_dinh_danh_cong,
            password="test-password",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("phancong:dashboard_dot", kwargs={"dot_id": self.batch.id}))

        self.assertEqual(response.status_code, 403)

    def test_dean_assignment_is_limited_to_its_faculty(self):
        other_faculty = khoa.objects.create(ma_khoa="OTHER", ten_khoa="Khoa khác")
        identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="STATE_DEAN", ho_ten="Trưởng khoa khác", loai_nguoi_dung="CAN_BO"
        )
        user = User.objects.create_user(username="STATE_DEAN", password="test-password")
        role = vai_tro.objects.create(ma_vai_tro=MaVaiTro.TRUONG_KHOA, ten_vai_tro="Trưởng khoa")
        nguoi_dung_vai_tro.objects.create(
            nguoi_dung=identity,
            vai_tro=role,
            khoa=other_faculty,
        )
        self.client.force_login(user)

        response = self.client.get(reverse("phancong:dashboard_dot", kwargs={"dot_id": self.batch.id}))

        self.assertEqual(response.status_code, 403)
