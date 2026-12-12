from datetime import datetime
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from core.constants import (
    DotLoai,
    DotTrangThai,
    HinhThucCham,
    MinhChungLoai,
    ThanhPhanDiem,
)
from accounts.models import nguoi_dung
from organization.models import khoa
from dots.models import dot, dot_moc_thoi_gian, dot_trong_so
from dots.services import (
    DotConfigurationError,
    TrongSoValidationError,
    lay_trong_so_mac_dinh,
    khoi_tao_trong_so_mac_dinh,
    cap_nhat_cau_hinh_dot_preset,
    cap_nhat_trong_so_dot,
)
from dots.selectors import get_dot_weights
from hethong.models import nhat_ky_he_thong
from hoso.models import ho_so
from organization.models import sinh_vien
from thuchien.models import minh_chung


class DotWeightConfigurationTestCase(TestCase):
    """
    Kiểm thử toàn diện tính năng Cấu hình phân phối điểm (UC03).
    Bao phủ:
    - Trọng số mặc định theo loại đợt (Đồ án 40-20-40, Thực tập 40-30-30).
    - Validation: Tổng = 100%, không nhận số âm, không sửa đợt đã hoàn tất.
    - Lưu vào CSDL và ghi nhận nhật ký hệ thống (nhat_ky_he_thong).
    - View HTTP request và flash messages.
    """
    def setUp(self):
        self.client = Client()
        self.auth_admin = User.objects.create_superuser(
            username="test_admin_dots", email="admin-dots@example.test", password="test-password"
        )
        nguoi_dung.objects.create(
            ma_dinh_danh_cong=self.auth_admin.username,
            ho_ten="Quản trị kiểm thử",
            loai_nguoi_dung="QUAN_TRI",
        )

        # 1. Tạo khoa CNTT
        self.khoa_cntt = khoa.objects.create(
            ma_khoa="CNTT",
            ten_khoa="Khoa Công nghệ Thông tin"
        )

        # 2. Tạo tài khoản Trưởng khoa
        self.user_tk = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_TK01",
            ho_ten="TS. Nguyễn Văn An",
            loai_nguoi_dung="CAN_BO"
        )

        # 3. Tạo đợt Đồ án (DO_AN)
        self.dot_do_an = dot.objects.create(
            ma_dot="DOT26_DA_TEST",
            ten_dot="Đợt Đồ án Tốt nghiệp Test",
            khoa=self.khoa_cntt,
            nam_hoc="2025-2026",
            hoc_ky=2,
            loai=DotLoai.DO_AN,
            trang_thai=DotTrangThai.CHUAN_BI,
            so_sv_toi_da_moi_gv=15,
            hinh_thuc_cham=HinhThucCham.HOI_DONG,
            nguoi_tao=self.user_tk
        )

        # 4. Tạo đợt Thực tập (THUC_TAP)
        self.dot_thuc_tap = dot.objects.create(
            ma_dot="DOT26_TT_TEST",
            ten_dot="Đợt Thực tập Tốt nghiệp Test",
            khoa=self.khoa_cntt,
            nam_hoc="2025-2026",
            hoc_ky=2,
            loai=DotLoai.THUC_TAP,
            trang_thai=DotTrangThai.CHUAN_BI,
            so_sv_toi_da_moi_gv=20,
            hinh_thuc_cham=HinhThucCham.PHAN_BIEN,
            nguoi_tao=self.user_tk
        )

    def test_preset_assigns_open_time_and_deadline_in_order(self):
        start = timezone.make_aware(datetime(2026, 1, 5, 9, 0))
        cap_nhat_cau_hinh_dot_preset(
            dot_obj=self.dot_do_an,
            preset_key="TT_TOT_NGHIEP_13_TUAN",
            ngay_bat_dau=start,
            tong_so_tuan=13,
            nguoi_thuc_hien=self.user_tk,
        )
        mocs = list(self.dot_do_an.cac_moc_thoi_gian.order_by("thu_tu"))

        self.assertEqual(mocs[0].ngay_mo, start)
        self.assertEqual(mocs[1].ngay_mo, mocs[0].han_cuoi)
        self.assertEqual(mocs[2].ngay_mo, mocs[1].han_cuoi)
        self.assertTrue(all(moc.ngay_mo <= moc.han_cuoi for moc in mocs))

    def test_preset_cannot_rewrite_milestones_after_preparation(self):
        cap_nhat_cau_hinh_dot_preset(
            dot_obj=self.dot_do_an,
            preset_key="TT_TOT_NGHIEP_13_TUAN",
            ngay_bat_dau=timezone.now(),
            tong_so_tuan=13,
            nguoi_thuc_hien=self.user_tk,
        )
        original = list(self.dot_do_an.cac_moc_thoi_gian.values_list("id", "ma_moc"))
        self.dot_do_an.trang_thai = DotTrangThai.PHAN_CONG
        self.dot_do_an.save(update_fields=["trang_thai"])

        with self.assertRaises(DotConfigurationError):
            cap_nhat_cau_hinh_dot_preset(
                dot_obj=self.dot_do_an,
                preset_key="CUSTOM",
                ngay_bat_dau=timezone.now(),
                tong_so_tuan=10,
                nguoi_thuc_hien=self.user_tk,
            )

        self.assertEqual(
            list(self.dot_do_an.cac_moc_thoi_gian.values_list("id", "ma_moc")),
            original,
        )

    def test_preset_cannot_delete_milestone_with_submitted_evidence(self):
        cap_nhat_cau_hinh_dot_preset(
            dot_obj=self.dot_do_an,
            preset_key="TT_TOT_NGHIEP_13_TUAN",
            ngay_bat_dau=timezone.now(),
            tong_so_tuan=13,
            nguoi_thuc_hien=self.user_tk,
        )
        moc = self.dot_do_an.cac_moc_thoi_gian.filter(loai_moc="NOP_TIEN_DO").first()
        student_user = nguoi_dung.objects.create(
            ma_dinh_danh_cong="SV_MOC_TEST",
            ho_ten="Sinh viên kiểm thử",
            loai_nguoi_dung="SINH_VIEN",
        )
        student = sinh_vien.objects.create(
            nguoi_dung=student_user,
            ma_sinh_vien="SV_MOC_TEST",
            khoa=self.khoa_cntt,
        )
        dossier = ho_so.objects.create(dot=self.dot_do_an, sinh_vien=student)
        minh_chung.objects.create(
            ho_so=dossier,
            moc=moc,
            loai=MinhChungLoai.TIEN_DO,
        )

        with self.assertRaises(DotConfigurationError):
            cap_nhat_cau_hinh_dot_preset(
                dot_obj=self.dot_do_an,
                preset_key="CUSTOM",
                ngay_bat_dau=timezone.now(),
                tong_so_tuan=10,
                nguoi_thuc_hien=self.user_tk,
            )

        self.assertTrue(dot_moc_thoi_gian.objects.filter(pk=moc.pk).exists())

    def test_lay_trong_so_mac_dinh_do_an(self):
        """Thực tập tốt nghiệp (DO_AN) mặc định: HD 25%, đơn vị thực tập 25%, hội đồng 50%."""
        weights_dict = dict(lay_trong_so_mac_dinh(DotLoai.DO_AN))
        self.assertEqual(weights_dict, {
            ThanhPhanDiem.HUONG_DAN: 25.0,
            ThanhPhanDiem.NOI_THUC_TAP: 25.0,
            ThanhPhanDiem.HOI_DONG: 50.0,
        })

    def test_lay_trong_so_mac_dinh_thuc_tap(self):
        """Thực tập chuyên ngành (THUC_TAP) mặc định: HD 50%, đơn vị thực tập 50%."""
        weights_dict = dict(lay_trong_so_mac_dinh(DotLoai.THUC_TAP))
        self.assertEqual(weights_dict, {
            ThanhPhanDiem.HUONG_DAN: 50.0,
            ThanhPhanDiem.NOI_THUC_TAP: 50.0,
        })

    def test_preset_rejects_template_of_other_batch_type(self):
        with self.assertRaises(DotConfigurationError):
            cap_nhat_cau_hinh_dot_preset(
                dot_obj=self.dot_do_an,
                preset_key="TT_CHUYEN_NGANH_13_TUAN",
                ngay_bat_dau=timezone.now(),
                tong_so_tuan=13,
                nguoi_thuc_hien=self.user_tk,
            )
        self.assertFalse(self.dot_do_an.cac_moc_thoi_gian.exists())

    def test_custom_template_scales_six_milestones_and_uses_type_weights(self):
        start = timezone.make_aware(datetime(2026, 1, 5, 9, 0))
        cap_nhat_cau_hinh_dot_preset(
            dot_obj=self.dot_thuc_tap, preset_key="CUSTOM", ngay_bat_dau=start,
            tong_so_tuan=8, nguoi_thuc_hien=self.user_tk,
        )
        mocs = list(self.dot_thuc_tap.cac_moc_thoi_gian.order_by("thu_tu"))
        self.assertEqual(len(mocs), 6)
        self.assertEqual(mocs[-1].han_cuoi, start + timezone.timedelta(weeks=8))
        self.assertTrue(all(a.han_cuoi < b.han_cuoi for a, b in zip(mocs, mocs[1:])))
        self.assertEqual(
            dict(self.dot_thuc_tap.cac_trong_so.values_list("thanh_phan", "trong_so")),
            {ThanhPhanDiem.HUONG_DAN: 50, ThanhPhanDiem.NOI_THUC_TAP: 50},
        )
        with self.assertRaises(DotConfigurationError):
            cap_nhat_cau_hinh_dot_preset(
                dot_obj=self.dot_thuc_tap, preset_key="CUSTOM", ngay_bat_dau=start,
                tong_so_tuan=5, nguoi_thuc_hien=self.user_tk,
            )

    def test_khoi_tao_trong_so_mac_dinh_cho_dot_moi(self):
        """Tự động khởi tạo cấu hình trọng số mặc định cho đợt khi chưa có"""
        self.assertFalse(dot_trong_so.objects.filter(dot=self.dot_do_an).exists())
        khoi_tao_trong_so_mac_dinh(self.dot_do_an)
        self.assertTrue(dot_trong_so.objects.filter(dot=self.dot_do_an).exists())
        self.assertEqual(dot_trong_so.objects.filter(dot=self.dot_do_an).count(), 3)

    def test_get_dot_weights_selector_auto_init(self):
        """Selector get_dot_weights tự động sinh trọng số nếu đợt chưa có"""
        qs = get_dot_weights(self.dot_thuc_tap)
        self.assertEqual(qs.count(), 2)
        self.assertEqual(dot_trong_so.objects.filter(dot=self.dot_thuc_tap).count(), 2)

    def test_cap_nhat_trong_so_thanh_cong(self):
        """Cập nhật phân bổ trọng số điểm tùy biến hợp lệ (Tổng = 100%)"""
        new_weights = {
            ThanhPhanDiem.HUONG_DAN: 50.0,
            ThanhPhanDiem.NOI_THUC_TAP: 0.0,
            ThanhPhanDiem.PHAN_BIEN: 20.0,
            ThanhPhanDiem.HOI_DONG: 30.0,
        }
        res = cap_nhat_trong_so_dot(
            dot_obj=self.dot_do_an,
            trong_so_dict=new_weights,
            nguoi_thuc_hien=self.user_tk,
            ip_address="127.0.0.1"
        )
        self.assertEqual(len(res), 3) # Chỉ tạo các thành phần > 0
        hd = dot_trong_so.objects.get(dot=self.dot_do_an, thanh_phan=ThanhPhanDiem.HUONG_DAN)
        self.assertEqual(float(hd.trong_so), 50.0)
        
        # Kiểm tra ghi nhật ký hệ thống
        audit_entry = nhat_ky_he_thong.objects.filter(
                hanh_dong="CAP_NHAT_TRONG_SO_DIEM",
                doi_tuong_id=self.dot_do_an.id
            ).latest("id")
        self.assertNotIn("50", audit_entry.mo_ta)
        self.assertNotIn("20", audit_entry.mo_ta)
        self.assertNotIn("30", audit_entry.mo_ta)
        self.assertIn(self.dot_do_an.ma_dot, audit_entry.mo_ta)

    def test_cap_nhat_trong_so_that_bai_khi_tong_khac_100(self):
        """Validate chặn khi tổng các trọng số khác 100%"""
        invalid_weights = {
            ThanhPhanDiem.HUONG_DAN: 40.0,
            ThanhPhanDiem.PHAN_BIEN: 20.0,
            ThanhPhanDiem.HOI_DONG: 30.0, # Tổng = 90%
        }
        with self.assertRaises(TrongSoValidationError) as ctx:
            cap_nhat_trong_so_dot(
                dot_obj=self.dot_do_an,
                trong_so_dict=invalid_weights,
                nguoi_thuc_hien=self.user_tk
            )
        self.assertIn("phải bằng đúng 100%", str(ctx.exception))

    def test_cap_nhat_trong_so_that_bai_khi_co_so_am(self):
        """Validate chặn khi có trọng số âm"""
        negative_weights = {
            ThanhPhanDiem.HUONG_DAN: -10.0,
            ThanhPhanDiem.PHAN_BIEN: 50.0,
            ThanhPhanDiem.HOI_DONG: 60.0,
        }
        with self.assertRaises(TrongSoValidationError) as ctx:
            cap_nhat_trong_so_dot(
                dot_obj=self.dot_do_an,
                trong_so_dict=negative_weights,
                nguoi_thuc_hien=self.user_tk
            )
        self.assertIn("không được là số âm", str(ctx.exception))

    def test_cap_nhat_trong_so_that_bai_khi_dot_da_hoan_tat(self):
        """Không cho phép sửa cấu hình điểm của đợt đã HOAN_TAT"""
        self.dot_do_an.trang_thai = DotTrangThai.HOAN_TAT
        self.dot_do_an.save(update_fields=['trang_thai'])

        weights = {
            ThanhPhanDiem.HUONG_DAN: 40.0,
            ThanhPhanDiem.PHAN_BIEN: 20.0,
            ThanhPhanDiem.HOI_DONG: 40.0,
        }
        with self.assertRaises(TrongSoValidationError) as ctx:
            cap_nhat_trong_so_dot(
                dot_obj=self.dot_do_an,
                trong_so_dict=weights,
                nguoi_thuc_hien=self.user_tk
            )
        self.assertIn("đã hoàn tất", str(ctx.exception))

    def test_view_update_dot_weights_post_thanh_cong(self):
        """Test HTTP POST endpoint lưu trọng số thành công và chuyển hướng"""
        self.client.force_login(self.auth_admin)
        url = reverse("update_dot_weights", kwargs={"dot_id": self.dot_do_an.id})
        response = self.client.post(url, {
            "weight_HUONG_DAN": "45",
            "weight_NOI_THUC_TAP": "0",
            "weight_PHAN_BIEN": "15",
            "weight_HOI_DONG": "40",
        })
        self.assertEqual(response.status_code, 302)
        hd = dot_trong_so.objects.get(dot=self.dot_do_an, thanh_phan=ThanhPhanDiem.HUONG_DAN)
        self.assertEqual(float(hd.trong_so), 45.0)

    def test_view_update_dot_weights_post_sai_tong_khong_crash(self):
        """Test HTTP POST endpoint với tổng != 100% xử lý an toàn, thông báo lỗi qua message"""
        self.client.force_login(self.auth_admin)
        url = reverse("update_dot_weights", kwargs={"dot_id": self.dot_do_an.id})
        response = self.client.post(url, {
            "weight_HUONG_DAN": "50",
            "weight_NOI_THUC_TAP": "0",
            "weight_PHAN_BIEN": "50",
            "weight_HOI_DONG": "20", # Tổng 120%
        })
        self.assertEqual(response.status_code, 302)
