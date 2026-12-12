"""Kiểm thử UC03: Trưởng khoa mở đợt mới qua giao diện."""
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import nguoi_dung, nguoi_dung_vai_tro, vai_tro
from core.constants import DotLoai, DotTrangThai, HinhThucCham, MaVaiTro, NguoiDungTrangThai, ThanhPhanDiem
from dots.models import dot
from hethong.models import nhat_ky_he_thong
from organization.models import khoa


class TaoDotViewTestCase(TestCase):
    def setUp(self):
        self.khoa_a = khoa.objects.create(ma_khoa="CNTT", ten_khoa="Khoa CNTT")
        self.khoa_b = khoa.objects.create(ma_khoa="DIEN", ten_khoa="Khoa Điện")
        role = vai_tro.objects.create(ma_vai_tro=MaVaiTro.TRUONG_KHOA, ten_vai_tro="Trưởng khoa")
        self.dean = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_TK01", ho_ten="Trưởng khoa A", email="tk-a@example.test",
            loai_nguoi_dung="CAN_BO", trang_thai=NguoiDungTrangThai.HOAT_DONG,
        )
        nguoi_dung_vai_tro.objects.create(nguoi_dung=self.dean, vai_tro=role, khoa=self.khoa_a)
        User.objects.create_user(username="CB_TK01", password="x-test-pass")
        self.client = Client()
        self.client.login(username="CB_TK01", password="x-test-pass")

    def _post(self, **overrides):
        data = {
            "ma_dot": "tt-hk1-2627", "ten_dot": "Thực tập chuyên ngành HK1", "loai": DotLoai.THUC_TAP,
            "hoc_ky": "1", "nam_hoc": "2026-2027", "khoa_id": str(self.khoa_a.id),
            "preset_option": "TT_CHUYEN_NGANH_13_TUAN", "start_date": "2026-10-01",
            "total_weeks": "13", "so_sv_toi_da_moi_gv": "5",
        }
        data.update(overrides)
        return self.client.post(reverse("tao_dot"), data)

    def test_empty_faculty_dashboard_redirects_to_create_page(self):
        response = self.client.get(reverse("sprint1_dashboard"), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mở đợt thực tập mới")
        self.assertContains(response, "Thực tập tốt nghiệp")
        self.assertContains(response, "Thực tập chuyên ngành")
        self.assertNotContains(response, "Đồ án tốt nghiệp")

    def test_dean_opens_batch_with_milestones_weights_and_audit_log(self):
        response = self._post()
        created = dot.objects.get(ma_dot="TT-HK1-2627")
        self.assertRedirects(response, reverse("sprint1_dashboard_dot", args=[created.id]))
        self.assertEqual(created.trang_thai, DotTrangThai.CHUAN_BI)
        self.assertEqual(created.loai, DotLoai.THUC_TAP)
        self.assertEqual(created.hinh_thuc_cham, HinhThucCham.PHAN_BIEN)
        self.assertEqual(created.khoa, self.khoa_a)
        self.assertEqual(created.nguoi_tao, self.dean)
        self.assertEqual(created.cac_moc_thoi_gian.count(), 6)
        self.assertEqual(
            dict(created.cac_trong_so.values_list("thanh_phan", "trong_so")),
            {ThanhPhanDiem.HUONG_DAN: 50, ThanhPhanDiem.NOI_THUC_TAP: 50},
        )
        self.assertTrue(nhat_ky_he_thong.objects.filter(hanh_dong="TAO_DOT", doi_tuong_id=created.id).exists())
        self.assertEqual(self.client.session["active_dot_id"], created.id)

    def test_graduation_internship_uses_council_weights(self):
        self._post(ma_dot="TTTN-2627", loai=DotLoai.DO_AN, preset_option="TT_TOT_NGHIEP_13_TUAN")
        created = dot.objects.get(ma_dot="TTTN-2627")
        self.assertEqual(created.get_loai_display(), "Thực tập tốt nghiệp")
        self.assertEqual(created.hinh_thuc_cham, HinhThucCham.HOI_DONG)
        self.assertEqual(
            dict(created.cac_trong_so.values_list("thanh_phan", "trong_so")),
            {ThanhPhanDiem.HUONG_DAN: 25, ThanhPhanDiem.NOI_THUC_TAP: 25, ThanhPhanDiem.HOI_DONG: 50},
        )

    def test_custom_template_keeps_chosen_type(self):
        self._post(ma_dot="DA-CUSTOM", loai=DotLoai.DO_AN, preset_option="CUSTOM", total_weeks="12")
        created = dot.objects.get(ma_dot="DA-CUSTOM")
        self.assertEqual(created.loai, DotLoai.DO_AN)
        self.assertEqual(created.hinh_thuc_cham, HinhThucCham.HOI_DONG)

    def test_rejects_duplicate_code_and_mismatched_template(self):
        self._post()
        self._post(ten_dot="Trùng mã")
        self.assertEqual(dot.objects.filter(ma_dot="TT-HK1-2627").count(), 1)
        self._post(ma_dot="SAI-MAU", loai=DotLoai.DO_AN, preset_option="TT_CHUYEN_NGANH_13_TUAN")
        self.assertFalse(dot.objects.filter(ma_dot="SAI-MAU").exists())
        self._post(ma_dot="SAI-NAM", nam_hoc="2026-2028")
        self.assertFalse(dot.objects.filter(ma_dot="SAI-NAM").exists())

    def test_dean_cannot_open_batch_for_another_faculty(self):
        self._post(ma_dot="KHOA-KHAC", khoa_id=str(self.khoa_b.id))
        self.assertFalse(dot.objects.filter(ma_dot="KHOA-KHAC").exists())


class CapNhatLichMocTestCase(TaoDotViewTestCase):
    """UC03: điều chỉnh từng mốc thời gian sau khi sinh theo mẫu."""

    def _dot_va_moc(self):
        self._post()
        created = dot.objects.get(ma_dot="TT-HK1-2627")
        return created, list(created.cac_moc_thoi_gian.order_by("thu_tu"))

    def _payload(self, mocs, **thay_doi):
        data = {}
        for m in mocs:
            data[f"ten_moc_{m.id}"] = m.ten_moc
            data[f"ngay_mo_{m.id}"] = timezone.localtime(m.ngay_mo).strftime("%Y-%m-%dT%H:%M")
            data[f"han_cuoi_{m.id}"] = timezone.localtime(m.han_cuoi).strftime("%Y-%m-%dT%H:%M")
        data.update(thay_doi)
        return data

    def test_dean_adjusts_deadline_and_name_with_audit_log(self):
        created, mocs = self._dot_va_moc()
        cuoi = mocs[-1]
        moi = timezone.localtime(cuoi.han_cuoi) + timezone.timedelta(days=7)
        self.client.post(reverse("cap_nhat_lich_moc", args=[created.id]), self._payload(
            mocs, **{f"han_cuoi_{cuoi.id}": moi.strftime("%Y-%m-%dT%H:%M"), f"ten_moc_{cuoi.id}": "Bảo vệ & tổng kết"},
        ))
        cuoi.refresh_from_db()
        self.assertEqual(cuoi.ten_moc, "Bảo vệ & tổng kết")
        self.assertEqual(timezone.localtime(cuoi.han_cuoi).date(), moi.date())
        self.assertTrue(nhat_ky_he_thong.objects.filter(hanh_dong="CAP_NHAT_MOC_THOI_GIAN").exists())

    def test_rejects_open_after_deadline_and_out_of_order_deadline(self):
        created, mocs = self._dot_va_moc()
        goc = [(m.ngay_mo, m.han_cuoi) for m in mocs]
        m2 = mocs[1]
        sai = timezone.localtime(m2.han_cuoi) + timezone.timedelta(days=1)
        self.client.post(reverse("cap_nhat_lich_moc", args=[created.id]), self._payload(
            mocs, **{f"ngay_mo_{m2.id}": sai.strftime("%Y-%m-%dT%H:%M")},
        ))
        truoc_m1 = timezone.localtime(mocs[0].han_cuoi) - timezone.timedelta(days=1)
        self.client.post(reverse("cap_nhat_lich_moc", args=[created.id]), self._payload(
            mocs, **{f"han_cuoi_{m2.id}": truoc_m1.strftime("%Y-%m-%dT%H:%M"),
                     f"ngay_mo_{m2.id}": ""},
        ))
        self.assertEqual([(m.ngay_mo, m.han_cuoi) for m in created.cac_moc_thoi_gian.order_by("thu_tu")], goc)

    def test_completed_batch_milestones_are_locked(self):
        created, mocs = self._dot_va_moc()
        dot.objects.filter(pk=created.pk).update(trang_thai=DotTrangThai.HOAN_TAT)
        cuoi = mocs[-1]
        moi = timezone.localtime(cuoi.han_cuoi) + timezone.timedelta(days=7)
        self.client.post(reverse("cap_nhat_lich_moc", args=[created.id]), self._payload(
            mocs, **{f"han_cuoi_{cuoi.id}": moi.strftime("%Y-%m-%dT%H:%M")},
        ))
        cuoi.refresh_from_db()
        self.assertEqual(cuoi.han_cuoi, mocs[-1].han_cuoi)
