from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import nguoi_dung, nguoi_dung_vai_tro, vai_tro
from accounts.tests_captcha import lay_ma_captcha
from core.constants import LoaiNguoiDung, MaVaiTro, NguoiDungTrangThai
from hethong.models import nhat_ky_he_thong
from organization.models import bo_mon, khoa


class QuanTriUc28To30Tests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="test_admin", password="test-password", is_staff=True,
        )
        self.client.force_login(self.admin_user)
        self.faculty = khoa.objects.create(ma_khoa="TEST", ten_khoa="Khoa kiểm thử")

    def test_anonymous_and_non_admin_cannot_open_management_pages(self):
        self.client.logout()
        response = self.client.get(reverse("quantri_accounts"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

        lecturer_user = User.objects.create_user(username="lecturer", password="test-password")
        nguoi_dung.objects.create(
            ma_dinh_danh_cong="lecturer", ho_ten="Giảng viên thử nghiệm",
            loai_nguoi_dung=LoaiNguoiDung.GIANG_VIEN,
        )
        self.client.force_login(lecturer_user)
        self.assertEqual(self.client.get(reverse("quantri_accounts")).status_code, 403)

    def test_create_account_is_pending_and_has_no_password(self):
        response = self.client.post(reverse("quantri_account_create"), {
            "ma_dinh_danh_cong": "SV_TEST_1",
            "ho_ten": "Sinh viên thử nghiệm",
            "email": "sv1@example.test",
            "loai_nguoi_dung": LoaiNguoiDung.SINH_VIEN,
            "ma_captcha": lay_ma_captcha(self.client),
        })
        self.assertRedirects(response, reverse("quantri_accounts"))
        identity = nguoi_dung.objects.get(ma_dinh_danh_cong="SV_TEST_1")
        auth_user = User.objects.get(username="SV_TEST_1")
        self.assertEqual(identity.trang_thai, NguoiDungTrangThai.CHUA_KICH_HOAT)
        self.assertFalse(auth_user.is_active)
        self.assertFalse(auth_user.has_usable_password())
        self.assertTrue(nhat_ky_he_thong.objects.filter(doi_tuong_id=identity.id).exists())

    def test_case_insensitive_duplicate_account_is_rejected(self):
        nguoi_dung.objects.create(
            ma_dinh_danh_cong="SV_DUP", ho_ten="Đã tồn tại",
            loai_nguoi_dung=LoaiNguoiDung.SINH_VIEN,
        )
        response = self.client.post(reverse("quantri_account_create"), {
            "ma_dinh_danh_cong": "sv_dup", "ho_ten": "Tên mới",
            "email": "new@example.test", "loai_nguoi_dung": LoaiNguoiDung.SINH_VIEN,
            "ma_captcha": lay_ma_captcha(self.client),
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["form"].errors), ["ma_dinh_danh_cong"])
        self.assertEqual(nguoi_dung.objects.filter(ma_dinh_danh_cong__iexact="sv_dup").count(), 1)

    def test_status_change_syncs_django_authentication(self):
        identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_ACTIVE", ho_ten="Cán bộ",
            loai_nguoi_dung=LoaiNguoiDung.GIANG_VIEN,
            trang_thai=NguoiDungTrangThai.CHUA_KICH_HOAT,
        )
        auth_user = User.objects.create_user(username="CB_ACTIVE", password="test-password", is_active=False)
        response = self.client.post(reverse("quantri_account_status", args=[identity.id]), {
            "trang_thai": NguoiDungTrangThai.HOAT_DONG,
        })
        self.assertRedirects(response, reverse("quantri_accounts"))
        identity.refresh_from_db()
        auth_user.refresh_from_db()
        self.assertEqual(identity.trang_thai, NguoiDungTrangThai.HOAT_DONG)
        self.assertTrue(auth_user.is_active)

        response = self.client.post(reverse("quantri_account_status", args=[identity.id]), {
            "trang_thai": NguoiDungTrangThai.KHOA,
        })
        self.assertRedirects(response, reverse("quantri_accounts"))
        identity.refresh_from_db()
        auth_user.refresh_from_db()
        self.assertEqual(identity.trang_thai, NguoiDungTrangThai.KHOA)
        self.assertFalse(auth_user.is_active)

    def test_student_cannot_receive_faculty_or_admin_role(self):
        student = nguoi_dung.objects.create(
            ma_dinh_danh_cong="SV_ROLE", ho_ten="Sinh viên",
            loai_nguoi_dung=LoaiNguoiDung.SINH_VIEN,
        )
        today = timezone.localdate()
        response = self.client.post(reverse("quantri_account_role", args=[student.id]), {
            "ma_vai_tro": MaVaiTro.TRUONG_KHOA,
            "khoa": self.faculty.id,
            "hieu_luc_tu": today.isoformat(),
            "hieu_luc_den": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(nguoi_dung_vai_tro.objects.filter(nguoi_dung=student).exists())

    def test_role_assignment_is_scoped_and_updatable_without_duplicates(self):
        lecturer = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_ROLE", ho_ten="Giảng viên",
            loai_nguoi_dung=LoaiNguoiDung.GIANG_VIEN,
        )
        today = timezone.localdate()
        payload = {
            "ma_vai_tro": MaVaiTro.GIANG_VIEN,
            "khoa": self.faculty.id,
            "hieu_luc_tu": today.isoformat(),
            "hieu_luc_den": "",
        }
        self.assertRedirects(
            self.client.post(reverse("quantri_account_role", args=[lecturer.id]), payload),
            reverse("quantri_accounts"),
        )
        self.assertRedirects(
            self.client.post(reverse("quantri_account_role", args=[lecturer.id]), payload),
            reverse("quantri_accounts"),
        )
        self.assertEqual(nguoi_dung_vai_tro.objects.filter(nguoi_dung=lecturer).count(), 1)

    def test_catalogs_are_soft_deactivated_and_parent_requires_inactive_children(self):
        department = bo_mon.objects.create(
            khoa=self.faculty, ma_bo_mon="BM01", ten_bo_mon="Bộ môn thử nghiệm",
        )
        self.client.post(reverse("quantri_faculty_status", args=[self.faculty.id]), {"dang_hoat_dong": "0"})
        self.faculty.refresh_from_db()
        self.assertTrue(self.faculty.dang_hoat_dong)

        self.client.post(reverse("quantri_department_status", args=[department.id]), {"dang_hoat_dong": "0"})
        self.client.post(reverse("quantri_faculty_status", args=[self.faculty.id]), {"dang_hoat_dong": "0"})
        self.faculty.refresh_from_db()
        department.refresh_from_db()
        self.assertFalse(self.faculty.dang_hoat_dong)
        self.assertFalse(department.dang_hoat_dong)
        self.assertTrue(khoa.objects.filter(pk=self.faculty.pk).exists())
        self.assertTrue(bo_mon.objects.filter(pk=department.pk).exists())

    def test_catalog_duplicate_code_is_rejected_without_schema_change(self):
        khoa.objects.create(ma_khoa="CNTT", ten_khoa="Công nghệ thông tin")
        response = self.client.post(reverse("quantri_faculty_create"), {
            "ma_khoa": "cntt", "ten_khoa": "Tên bị trùng",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(khoa.objects.filter(ma_khoa__iexact="CNTT").count(), 1)

    def test_department_can_be_created_and_edited(self):
        response = self.client.post(reverse("quantri_department_create"), {
            "khoa": self.faculty.id,
            "ma_bo_mon": "BM02",
            "ten_bo_mon": "Bộ môn mới",
        })
        self.assertRedirects(response, reverse("quantri_catalogs"))
        department = bo_mon.objects.get(khoa=self.faculty, ma_bo_mon="BM02")
        response = self.client.post(reverse("quantri_department_edit", args=[department.id]), {
            "khoa": self.faculty.id,
            "ma_bo_mon": "BM03",
            "ten_bo_mon": "Bộ môn đã sửa",
        })
        self.assertRedirects(response, reverse("quantri_catalogs"))
        department.refresh_from_db()
        self.assertEqual(department.ma_bo_mon, "BM03")
        self.assertEqual(department.ten_bo_mon, "Bộ môn đã sửa")

    def test_audit_view_filters_and_never_exposes_free_text_or_ip(self):
        actor = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_AUDIT", ho_ten="Người ghi nhật ký",
            loai_nguoi_dung=LoaiNguoiDung.GIANG_VIEN,
        )
        secret_text = "Điểm số nhạy cảm 9.5; không được hiển thị"
        log = nhat_ky_he_thong.objects.create(
            nguoi_thuc_hien=actor,
            hanh_dong="TAO_KHOA",
            doi_tuong_loai="khoa",
            doi_tuong_id=self.faculty.id,
            mo_ta=secret_text,
            dia_chi_ip="203.0.113.9",
            thoi_gian=timezone.now(),
        )
        response = self.client.get(reverse("quantri_audit"), {
            "actor": actor.id, "action": "TAO_KHOA",
            "from": (timezone.localdate() - timedelta(days=1)).isoformat(),
            "to": (timezone.localdate() + timedelta(days=1)).isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tạo khoa")
        self.assertContains(response, "Người ghi nhật ký")
        self.assertNotContains(response, secret_text)
        self.assertNotContains(response, "203.0.113.9")
        self.assertNotContains(response, ">TAO_KHOA<")
        self.assertEqual(nhat_ky_he_thong.objects.get(pk=log.pk).mo_ta, secret_text)

    def test_audit_is_read_only_and_post_is_not_allowed(self):
        response = self.client.post(reverse("quantri_audit"), {})
        self.assertEqual(response.status_code, 405)
