import tempfile
from decimal import Decimal
from random import Random

from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.utils import timezone
from accounts.models import nguoi_dung, vai_tro, nguoi_dung_vai_tro
from organization.models import khoa, bo_mon, giang_vien, sinh_vien
from dots.models import dot, dot_moc_thoi_gian, dot_trong_so
from hoso.models import ho_so
from phancong.models import phan_cong_huong_dan, ban_phan_cong
from chamdiem.models import phan_cong_cham, diem_thanh_phan, ket_qua_ho_so, hoi_dong, thanh_vien_hoi_dong
from core.constants import (
    DotLoai,
    DotTrangThai,
    HoSoTrangThai,
    BanPhanCongTrangThai,
    PhanCongHuongDanTrangThai,
    PhanCongChamLoai,
    ThanhPhanDiem,
    DiemThanhPhanTrangThai,
    LoaiMocThoiGian,
    MinhChungLoai,
    KetQuaXacMinh,
    LyDoXacMinh,
)
from chamdiem.models import xac_minh_noi_thuc_tap
from chamdiem.services import (
    AssignmentValidationError, FinalReportValidationError, GradingValidationError,
    sinh_vien_nop_bao_cao_cuoi, luu_diem_thanh_phan,
    phan_cong_phan_bien, tao_hoi_dong_va_phan_cong,
    ghi_nhan_xac_minh_noi_thuc_tap,
    FinalizationValidationError, chot_ket_qua_hang_loat,
)
from chamdiem.services.finalization_service import danh_gia_ket_qua_ho_so
from hethong.selectors import lay_ket_qua_sinh_vien
from hethong.models import nhat_ky_he_thong


class ChamDiemSecurityTestCase(TestCase):
    """Kiểm tra các ràng buộc bảo mật & liêm chính dữ liệu theo GEMINI.md"""

    def setUp(self):
        # 1. Tạo khoa & bộ môn
        self.khoa_cntt = khoa.objects.create(
            ma_khoa="CNTT",
            ten_khoa="Khoa Công nghệ Thông tin"
        )
        self.bo_mon_ktpm = bo_mon.objects.create(
            khoa=self.khoa_cntt,
            ma_bo_mon="KTPM",
            ten_bo_mon="Kỹ thuật phần mềm"
        )

        # 2. Tạo người dùng Trưởng khoa & Giảng viên
        self.user_dean = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_TK01",
            ho_ten="TS. Phan Anh Phong",
            email="dean@vinhuni.edu.vn",
            loai_nguoi_dung="CAN_BO"
        )
        self.user_gv1 = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_GV01",
            ho_ten="TS. Cao Thanh Sơn",
            email="gv1@vinhuni.edu.vn",
            loai_nguoi_dung="CAN_BO"
        )
        self.user_gv2 = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_GV02",
            ho_ten="TS. Phạm Minh Đức",
            email="gv2@vinhuni.edu.vn",
            loai_nguoi_dung="CAN_BO"
        )
        self.user_sv = nguoi_dung.objects.create(
            ma_dinh_danh_cong="211108234",
            ho_ten="Nguyễn Trọng Mạnh",
            email="sv1@vinhuni.edu.vn",
            loai_nguoi_dung="SINH_VIEN"
        )

        self.gv1 = giang_vien.objects.create(
            nguoi_dung=self.user_gv1,
            khoa=self.khoa_cntt,
            bo_mon=self.bo_mon_ktpm,
            ma_can_bo="CB_GV01",
            hoc_vi="TS"
        )
        self.gv2 = giang_vien.objects.create(
            nguoi_dung=self.user_gv2,
            khoa=self.khoa_cntt,
            bo_mon=self.bo_mon_ktpm,
            ma_can_bo="CB_GV02",
            hoc_vi="TS"
        )
        self.sv = sinh_vien.objects.create(
            nguoi_dung=self.user_sv,
            khoa=self.khoa_cntt,
            ma_sinh_vien="211108234",
            lop="62K1-CNTT"
        )

        # 3. Tạo đợt & hồ sơ
        self.dot_obj = dot.objects.create(
            khoa=self.khoa_cntt,
            ma_dot="DOT26_HK2_TEST",
            ten_dot="Đợt Test HK2",
            nam_hoc="2026-2027",
            hoc_ky=2,
            trang_thai=DotTrangThai.CHAM_DIEM,
            nguoi_tao=self.user_dean
        )
        self.hs = ho_so.objects.create(
            dot=self.dot_obj,
            sinh_vien=self.sv,
            trang_thai=HoSoTrangThai.CHO_PHAN_BIEN
        )

        # 4. Tạo bản phân công & gán GV1 làm GVHD
        self.bpc = ban_phan_cong.objects.create(
            dot=self.dot_obj,
            trang_thai=BanPhanCongTrangThai.DA_CONG_BO,
            nguoi_tao=self.user_dean
        )
        self.pchd = phan_cong_huong_dan.objects.create(
            ban_phan_cong=self.bpc,
            ho_so=self.hs,
            giang_vien=self.gv1,
            trang_thai=PhanCongHuongDanTrangThai.DONG_Y
        )

    def test_gvpb_cannot_be_same_as_gvhd(self):
        """Rule GEMINI.md: Giảng viên phản biện không được trùng với GVHD của cùng một hồ sơ"""
        # Thử phân công GV1 (vốn là GVHD của hồ sơ) làm GVPB
        pcc = phan_cong_cham(
            ho_so=self.hs,
            loai=PhanCongChamLoai.PHAN_BIEN,
            giang_vien=self.gv1,  # Trùng GVHD
            nguoi_phan_cong=self.user_dean
        )
        with self.assertRaises(ValidationError):
            pcc.clean()

    def test_gvpb_can_be_different_lecturer(self):
        """Phân công giảng viên khác (GV2) làm phản biện phải hợp lệ"""
        pcc = phan_cong_cham(
            ho_so=self.hs,
            loai=PhanCongChamLoai.PHAN_BIEN,
            giang_vien=self.gv2,  # Khác GVHD
            nguoi_phan_cong=self.user_dean
        )
        try:
            pcc.clean()
        except ValidationError:
            self.fail("Phân công GVPB khác GVHD không được ném ra ValidationError!")

    def test_diem_da_gui_cannot_be_modified_without_reopen(self):
        """Rule GEMINI.md: Điểm đã gửi (DA_GUI) không thể chỉnh sửa nếu không có lệnh mở lại từ Trưởng khoa"""
        diem_obj = diem_thanh_phan.objects.create(
            ho_so=self.hs,
            thanh_phan=ThanhPhanDiem.HUONG_DAN,
            nguoi_cham=self.gv1,
            diem=8.50,
            trang_thai=DiemThanhPhanTrangThai.DA_GUI
        )
        # Thử chỉnh sửa điểm khi trạng thái vẫn đang là DA_GUI
        diem_obj.diem = 9.50
        with self.assertRaises(ValidationError):
            diem_obj.clean()

    def test_diem_thanh_phan_valid_range(self):
        """Điểm số phải nằm trong khoảng từ 0.00 đến 10.00"""
        diem_invalid = diem_thanh_phan(
            ho_so=self.hs,
            thanh_phan=ThanhPhanDiem.HUONG_DAN,
            nguoi_cham=self.gv1,
            diem=11.00,
            trang_thai=DiemThanhPhanTrangThai.NHAP
        )
        with self.assertRaises(ValidationError):
            diem_invalid.clean()

    def test_only_assigned_reviewer_can_save_and_submit_score(self):
        dot_trong_so.objects.create(
            dot=self.dot_obj, thanh_phan=ThanhPhanDiem.PHAN_BIEN, trong_so=20,
        )
        phan_cong_cham.objects.create(
            ho_so=self.hs, loai=PhanCongChamLoai.PHAN_BIEN,
            giang_vien=self.gv2, nguoi_phan_cong=self.user_dean,
        )
        with self.assertRaises(GradingValidationError):
            luu_diem_thanh_phan(
                ho_so_obj=self.hs, giang_vien_obj=self.gv1,
                thanh_phan=ThanhPhanDiem.PHAN_BIEN, diem="8.5",
            )
        draft = luu_diem_thanh_phan(
            ho_so_obj=self.hs, giang_vien_obj=self.gv2,
            thanh_phan=ThanhPhanDiem.PHAN_BIEN, diem="8.50", nhan_xet="Nhận xét",
        )
        self.assertEqual(draft.trang_thai, DiemThanhPhanTrangThai.NHAP)
        final = luu_diem_thanh_phan(
            ho_so_obj=self.hs, giang_vien_obj=self.gv2,
            thanh_phan=ThanhPhanDiem.PHAN_BIEN, diem="8.75", gui_diem=True,
        )
        self.assertEqual(final.trang_thai, DiemThanhPhanTrangThai.DA_GUI)
        with self.assertRaises(GradingValidationError):
            luu_diem_thanh_phan(
                ho_so_obj=self.hs, giang_vien_obj=self.gv2,
                thanh_phan=ThanhPhanDiem.PHAN_BIEN, diem="9.0",
            )

    def test_score_submission_rejects_out_of_range_values(self):
        phan_cong_cham.objects.create(
            ho_so=self.hs, loai=PhanCongChamLoai.PHAN_BIEN,
            giang_vien=self.gv2, nguoi_phan_cong=self.user_dean,
        )
        with self.assertRaises(GradingValidationError):
            luu_diem_thanh_phan(
                ho_so_obj=self.hs, giang_vien_obj=self.gv2,
                thanh_phan=ThanhPhanDiem.PHAN_BIEN, diem="10.01",
            )
        with self.assertRaises(GradingValidationError):
            luu_diem_thanh_phan(
                ho_so_obj=self.hs, giang_vien_obj=self.gv2,
                thanh_phan=ThanhPhanDiem.PHAN_BIEN, diem="8.999",
            )

    def test_workplace_score_requires_entered_reference_date(self):
        self.hs.giang_vien_huong_dan = self.gv1
        self.hs.trang_thai = HoSoTrangThai.CHAM_HUONG_DAN
        self.hs.save(update_fields=["giang_vien_huong_dan", "trang_thai"])
        with self.assertRaises(GradingValidationError):
            luu_diem_thanh_phan(
                ho_so_obj=self.hs, giang_vien_obj=self.gv1,
                thanh_phan=ThanhPhanDiem.NOI_THUC_TAP, diem="8.00",
                da_doi_chieu_ban_goc=True,
            )

    def test_verification_requires_note_and_date_and_marks_suspicion_reason(self):
        dot_trong_so.objects.create(dot=self.dot_obj, thanh_phan=ThanhPhanDiem.NOI_THUC_TAP, trong_so=Decimal("25"))
        self.hs.giang_vien_huong_dan = self.gv1
        self.hs.trang_thai = HoSoTrangThai.CHAM_HUONG_DAN
        self.hs.save(update_fields=["giang_vien_huong_dan", "trang_thai"])
        with self.assertRaises(GradingValidationError):
            ghi_nhan_xac_minh_noi_thuc_tap(
                ho_so_obj=self.hs, giang_vien_obj=self.gv1,
                ket_qua=KetQuaXacMinh.NGHI_VAN,
                da_doi_chieu_ban_goc=True,
            )
        with self.assertRaises(GradingValidationError):
            ghi_nhan_xac_minh_noi_thuc_tap(
                ho_so_obj=self.hs, giang_vien_obj=self.gv1,
                ket_qua=KetQuaXacMinh.NGHI_VAN, ghi_chu="Đã liên hệ đơn vị.",
                da_doi_chieu_ban_goc=True,
            )
        record = ghi_nhan_xac_minh_noi_thuc_tap(
            ho_so_obj=self.hs, giang_vien_obj=self.gv1,
            ket_qua=KetQuaXacMinh.NGHI_VAN, ghi_chu="Đã liên hệ đơn vị.",
            da_doi_chieu_ban_goc=True, ngay_doi_chieu=timezone.localdate(),
        )
        self.assertEqual(record.ly_do_can_xac_minh, LyDoXacMinh.NGHI_VAN)
        self.assertEqual(record.ghi_chu, "Đã liên hệ đơn vị.")

    def test_dean_can_assign_reviewer_only_when_different_from_supervisor(self):
        self.hs.giang_vien_huong_dan = self.gv1
        self.hs.save(update_fields=["giang_vien_huong_dan"])
        with self.assertRaises(AssignmentValidationError):
            phan_cong_phan_bien(
                dot_obj=self.dot_obj, ho_so_ids=[self.hs.id],
                giang_vien_obj=self.gv1, nguoi_phan_cong=self.user_dean,
            )
        assignments = phan_cong_phan_bien(
            dot_obj=self.dot_obj, ho_so_ids=[self.hs.id],
            giang_vien_obj=self.gv2, nguoi_phan_cong=self.user_dean,
        )
        self.assertEqual(len(assignments), 1)
        self.assertEqual(assignments[0].giang_vien_id, self.gv2.id)

    def test_dean_dashboard_renders_real_assignment_workspace(self):
        admin_user = User.objects.create_superuser(
            username=self.user_dean.ma_dinh_danh_cong,
            email="dean-dashboard@example.test", password="test-password",
        )
        dot_trong_so.objects.create(dot=self.dot_obj, thanh_phan=ThanhPhanDiem.HUONG_DAN, trong_so=Decimal("40"))
        dot_trong_so.objects.create(dot=self.dot_obj, thanh_phan=ThanhPhanDiem.PHAN_BIEN, trong_so=Decimal("20"))
        dot_trong_so.objects.create(dot=self.dot_obj, thanh_phan=ThanhPhanDiem.HOI_DONG, trong_so=Decimal("40"))
        client = Client()
        client.force_login(admin_user)
        response = client.get(reverse("chamdiem:dashboard_dot", args=[self.dot_obj.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Phân công giảng viên phản biện")
        self.assertContains(response, "Tạo hội đồng bảo vệ")

    def test_dean_dashboard_hides_council_section_when_batch_has_no_council_weight(self):
        admin_user = User.objects.create_superuser(
            username=self.user_dean.ma_dinh_danh_cong,
            email="dean-dashboard-pb@example.test", password="test-password",
        )
        dot_trong_so.objects.create(dot=self.dot_obj, thanh_phan=ThanhPhanDiem.HUONG_DAN, trong_so=Decimal("40"))
        dot_trong_so.objects.create(dot=self.dot_obj, thanh_phan=ThanhPhanDiem.NOI_THUC_TAP, trong_so=Decimal("30"))
        dot_trong_so.objects.create(dot=self.dot_obj, thanh_phan=ThanhPhanDiem.PHAN_BIEN, trong_so=Decimal("30"))
        client = Client()
        client.force_login(admin_user)
        response = client.get(reverse("chamdiem:dashboard_dot", args=[self.dot_obj.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Phân công giảng viên phản biện")
        self.assertNotContains(response, "Tạo hội đồng bảo vệ")

    def test_dossier_with_reviewer_can_still_be_assigned_to_council(self):
        """Đồ án có cả trọng số PB và HĐ: đã có GVPB vẫn phải xếp được hội đồng."""
        self.hs.giang_vien_huong_dan = self.gv1
        self.hs.save(update_fields=["giang_vien_huong_dan"])
        phan_cong_phan_bien(
            dot_obj=self.dot_obj, ho_so_ids=[self.hs.id],
            giang_vien_obj=self.gv2, nguoi_phan_cong=self.user_dean,
        )
        council, assignments = tao_hoi_dong_va_phan_cong(
            dot_obj=self.dot_obj, ten_hoi_dong="Hội đồng sau phản biện",
            thoi_gian_bao_ve=timezone.now() + timezone.timedelta(days=2),
            dia_diem="Phòng B",
            giang_vien_ids=[self.gv1.id, self.gv2.id], ho_so_ids=[self.hs.id],
            nguoi_phan_cong=self.user_dean,
        )
        self.assertEqual(len(assignments), 1)
        # Không được phân công phản biện lần hai, cũng không được xếp hội đồng lần hai.
        with self.assertRaises(AssignmentValidationError):
            phan_cong_phan_bien(
                dot_obj=self.dot_obj, ho_so_ids=[self.hs.id],
                giang_vien_obj=self.gv2, nguoi_phan_cong=self.user_dean,
            )
        with self.assertRaises(AssignmentValidationError):
            tao_hoi_dong_va_phan_cong(
                dot_obj=self.dot_obj, ten_hoi_dong="Hội đồng trùng",
                thoi_gian_bao_ve=timezone.now() + timezone.timedelta(days=3),
                dia_diem="Phòng C",
                giang_vien_ids=[self.gv1.id, self.gv2.id], ho_so_ids=[self.hs.id],
                nguoi_phan_cong=self.user_dean,
            )

    def test_lecturer_reviewer_and_council_tabs_render_only_real_assignments(self):
        self.hs.giang_vien_huong_dan = self.gv1
        self.hs.save(update_fields=["giang_vien_huong_dan"])
        phan_cong_cham.objects.create(
            ho_so=self.hs, loai=PhanCongChamLoai.PHAN_BIEN,
            giang_vien=self.gv2, nguoi_phan_cong=self.user_dean,
        )
        council = hoi_dong.objects.create(
            dot=self.dot_obj, ten_hoi_dong="Hội đồng của hồ sơ",
            thoi_gian_bao_ve=timezone.now(), dia_diem="Phòng kiểm thử",
        )
        thanh_vien_hoi_dong.objects.create(hoi_dong=council, giang_vien=self.gv2)
        phan_cong_cham.objects.create(
            ho_so=self.hs, loai=PhanCongChamLoai.HOI_DONG,
            hoi_dong=council, nguoi_phan_cong=self.user_dean,
        )
        lecturer_user = User.objects.create_user(
            username=self.user_gv2.ma_dinh_danh_cong,
            email="reviewer@example.test", password="test-password",
        )
        lecturer_role = vai_tro.objects.create(
            ma_vai_tro="GIANG_VIEN", ten_vai_tro="Giảng viên",
        )
        nguoi_dung_vai_tro.objects.create(
            nguoi_dung=self.user_gv2, vai_tro=lecturer_role, khoa=self.khoa_cntt,
        )
        client = Client()
        client.force_login(lecturer_user)

        reviewer_response = client.get(reverse("giangvien_portal") + "?tab=phanbien")
        self.assertEqual(reviewer_response.status_code, 200)
        self.assertContains(reviewer_response, "Hồ sơ được phân công phản biện")
        self.assertContains(reviewer_response, "Gửi điểm chính thức")
        self.assertNotContains(reviewer_response, "2 sinh viên")

        council_response = client.get(reverse("giangvien_portal") + "?tab=hoidong")
        self.assertEqual(council_response.status_code, 200)
        self.assertContains(council_response, "Hội đồng của hồ sơ")
        self.assertContains(council_response, "Phòng kiểm thử")
        self.assertContains(council_response, "Gửi điểm chính thức")

    def test_dean_can_create_one_sitting_council_and_assign_members(self):
        self.hs.giang_vien_huong_dan = self.gv1
        self.hs.save(update_fields=["giang_vien_huong_dan"])
        council, assignments = tao_hoi_dong_va_phan_cong(
            dot_obj=self.dot_obj, ten_hoi_dong="Hội đồng kiểm thử",
            thoi_gian_bao_ve=timezone.now() + timezone.timedelta(days=2),
            dia_diem="Phòng A",
            giang_vien_ids=[self.gv1.id, self.gv2.id], ho_so_ids=[self.hs.id],
            nguoi_phan_cong=self.user_dean,
        )
        self.assertEqual(council.ten_hoi_dong, "Hội đồng kiểm thử")
        self.assertEqual(council.danh_sach_thanh_vien.count(), 2)
        self.assertEqual(len(assignments), 1)
        self.assertEqual(assignments[0].hoi_dong_id, council.id)

    def test_only_council_members_can_submit_council_scores(self):
        self.hs.giang_vien_huong_dan = self.gv1
        self.hs.save(update_fields=["giang_vien_huong_dan"])
        dot_trong_so.objects.create(
            dot=self.dot_obj, thanh_phan=ThanhPhanDiem.HOI_DONG, trong_so=40,
        )
        council, _assignments = tao_hoi_dong_va_phan_cong(
            dot_obj=self.dot_obj, ten_hoi_dong="Hội đồng chấm",
            thoi_gian_bao_ve=timezone.now() + timezone.timedelta(days=1),
            dia_diem="Phòng B", giang_vien_ids=[self.gv2.id],
            ho_so_ids=[self.hs.id], nguoi_phan_cong=self.user_dean,
        )
        with self.assertRaises(GradingValidationError):
            luu_diem_thanh_phan(
                ho_so_obj=self.hs, giang_vien_obj=self.gv1,
                thanh_phan=ThanhPhanDiem.HOI_DONG, diem="8.25",
            )
        score = luu_diem_thanh_phan(
            ho_so_obj=self.hs, giang_vien_obj=self.gv2,
            thanh_phan=ThanhPhanDiem.HOI_DONG, diem="8.25", gui_diem=True,
        )
        self.assertEqual(score.trang_thai, DiemThanhPhanTrangThai.DA_GUI)
        self.assertEqual(score.ho_so_id, self.hs.id)


class FinalReportSubmissionTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.private_root = tempfile.TemporaryDirectory()
        self.faculty = khoa.objects.create(ma_khoa="CNTT", ten_khoa="Khoa CNTT")
        self.department = bo_mon.objects.create(
            khoa=self.faculty, ma_bo_mon="KTPM", ten_bo_mon="Kỹ thuật phần mềm"
        )
        self.dean_identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="DEAN_REPORT_TEST",
            ho_ten="Trưởng khoa kiểm thử",
            loai_nguoi_dung="CAN_BO",
        )
        self.student_identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="SV_REPORT_TEST",
            ho_ten="Sinh viên kiểm thử",
            loai_nguoi_dung="SINH_VIEN",
        )
        self.student = sinh_vien.objects.create(
            nguoi_dung=self.student_identity,
            khoa=self.faculty,
            ma_sinh_vien="SV_REPORT_TEST",
        )
        self.supervisor_identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="GV_REPORT_TEST",
            ho_ten="Giảng viên kiểm thử",
            loai_nguoi_dung="GIANG_VIEN",
        )
        self.supervisor = giang_vien.objects.create(
            nguoi_dung=self.supervisor_identity,
            khoa=self.faculty,
            bo_mon=self.department,
            ma_can_bo="GV_REPORT_TEST",
        )
        self.batch = dot.objects.create(
            ma_dot="DOT_REPORT_TEST",
            ten_dot="Đợt kiểm thử báo cáo cuối",
            loai=DotLoai.THUC_TAP,
            hoc_ky=2,
            nam_hoc="2026-2027",
            khoa=self.faculty,
            trang_thai=DotTrangThai.THUC_HIEN,
            nguoi_tao=self.dean_identity,
        )
        # Thực tập chuyên ngành: GVHD 50% + đơn vị thực tập 50% (xác minh nơi thực tập áp dụng).
        dot_trong_so.objects.create(dot=self.batch, thanh_phan=ThanhPhanDiem.HUONG_DAN, trong_so=Decimal("50"))
        dot_trong_so.objects.create(dot=self.batch, thanh_phan=ThanhPhanDiem.NOI_THUC_TAP, trong_so=Decimal("50"))
        self.dossier = ho_so.objects.create(
            dot=self.batch,
            sinh_vien=self.student,
            giang_vien_huong_dan=self.supervisor,
            trang_thai=HoSoTrangThai.DANG_THUC_HIEN,
        )
        now = timezone.now()
        self.milestone = dot_moc_thoi_gian.objects.create(
            dot=self.batch,
            ma_moc="NOP_BAO_CAO_CUOI",
            ten_moc="Nộp báo cáo cuối",
            loai_moc=LoaiMocThoiGian.NOP_BAO_CAO,
            thu_tu=1,
            ngay_mo=now - timezone.timedelta(days=1),
            han_cuoi=now + timezone.timedelta(days=3),
        )

    def tearDown(self):
        self.private_root.cleanup()

    def _upload(self, name="bao-cao.pdf"):
        return SimpleUploadedFile(name, b"%PDF-1.4 test report", content_type="application/pdf")

    def test_final_report_is_private_and_moves_dossier_to_supervisor_grading(self):
        with self.settings(PRIVATE_MEDIA_ROOT=self.private_root.name):
            report = sinh_vien_nop_bao_cao_cuoi(
                self.dossier, self._upload(), self.student_identity, "127.0.0.1"
            )

        self.dossier.refresh_from_db()
        self.assertEqual(report.loai, MinhChungLoai.BAO_CAO_CUOI)
        self.assertEqual(self.dossier.trang_thai, HoSoTrangThai.CHAM_HUONG_DAN)


        attachment = report.cac_tep_dinh_kem.get()
        self.assertNotIn("/media/", attachment.duong_dan)
        self.assertTrue(attachment.duong_dan.startswith(f"minh_chung/{self.dossier.id}/"))
        check = xac_minh_noi_thuc_tap.objects.get(ho_so=self.dossier)
        self.assertEqual(check.can_xac_minh, Random(self.dossier.id).random() < 0.10)

    def test_report_submission_rejects_before_milestone_opens(self):
        self.milestone.ngay_mo = timezone.now() + timezone.timedelta(hours=1)
        self.milestone.save(update_fields=["ngay_mo"])

        with self.settings(PRIVATE_MEDIA_ROOT=self.private_root.name):
            with self.assertRaises(FinalReportValidationError):
                sinh_vien_nop_bao_cao_cuoi(
                    self.dossier, self._upload(), self.student_identity
                )

        self.assertFalse(self.dossier.cac_lan_nop_minh_chung.exists())
        self.dossier.refresh_from_db()
        self.assertEqual(self.dossier.trang_thai, HoSoTrangThai.DANG_THUC_HIEN)

    def test_final_report_is_accepted_while_batch_is_grading(self):
        """Đặc tả 5.1: báo cáo cuối vẫn nộp được khi đợt đã sang CHAM_DIEM."""
        self.batch.trang_thai = DotTrangThai.CHAM_DIEM
        self.batch.save(update_fields=["trang_thai"])
        with self.settings(PRIVATE_MEDIA_ROOT=self.private_root.name):
            sinh_vien_nop_bao_cao_cuoi(
                self.dossier, self._upload(), self.student_identity, "127.0.0.1"
            )
        self.dossier.refresh_from_db()
        self.assertEqual(self.dossier.trang_thai, HoSoTrangThai.CHAM_HUONG_DAN)

    def test_final_report_requires_configured_milestone(self):
        self.milestone.delete()
        with self.settings(PRIVATE_MEDIA_ROOT=self.private_root.name):
            with self.assertRaises(FinalReportValidationError):
                sinh_vien_nop_bao_cao_cuoi(
                    self.dossier, self._upload(), self.student_identity
                )

    def test_verification_sampling_rate_is_configurable(self):
        with self.settings(
            PRIVATE_MEDIA_ROOT=self.private_root.name,
            XAC_MINH_TY_LE=1.0,
        ):
            sinh_vien_nop_bao_cao_cuoi(
                self.dossier, self._upload(), self.student_identity,
            )
        record = xac_minh_noi_thuc_tap.objects.get(ho_so=self.dossier)
        self.assertTrue(record.can_xac_minh)
        self.assertEqual(record.ly_do_can_xac_minh, LyDoXacMinh.NGAU_NHIEN)

    def test_student_can_submit_only_for_own_dossier_through_portal_action(self):
        student_user = User.objects.create_user(
            username=self.student_identity.ma_dinh_danh_cong,
            email="student-report@example.test",
            password="test-password",
        )
        self.client.force_login(student_user)

        with self.settings(PRIVATE_MEDIA_ROOT=self.private_root.name):
            response = self.client.post(
                reverse("chamdiem:nop_bao_cao_cuoi"),
                {"ho_so_id": self.dossier.id, "file_bao_cao": self._upload()},
            )

        self.assertEqual(response.status_code, 302)
        self.dossier.refresh_from_db()
        self.assertEqual(self.dossier.trang_thai, HoSoTrangThai.CHAM_HUONG_DAN)

    def test_final_report_service_rejects_a_different_actor(self):
        with self.settings(PRIVATE_MEDIA_ROOT=self.private_root.name):
            with self.assertRaises(FinalReportValidationError):
                sinh_vien_nop_bao_cao_cuoi(
                    self.dossier, self._upload(), self.dean_identity,
                )
        self.assertFalse(self.dossier.cac_lan_nop_minh_chung.exists())


class FinalizationWorkflowTestCase(TestCase):
    """UC25–27: complete score matrix, atomic closeout, and immutable result snapshot."""

    def setUp(self):
        self.faculty = khoa.objects.create(ma_khoa="FNL", ten_khoa="Khoa kiểm thử")
        self.department = bo_mon.objects.create(
            khoa=self.faculty, ma_bo_mon="FNL", ten_bo_mon="Bộ môn kiểm thử",
        )
        self.dean = nguoi_dung.objects.create(
            ma_dinh_danh_cong="DEAN_FNL_TEST", ho_ten="Trưởng khoa kiểm thử",
            loai_nguoi_dung="CAN_BO",
        )
        self.graders = []
        for code, name in (("GV_FNL_1", "Giảng viên một"), ("GV_FNL_2", "Giảng viên hai")):
            identity = nguoi_dung.objects.create(
                ma_dinh_danh_cong=code, ho_ten=name, loai_nguoi_dung="CAN_BO",
            )
            self.graders.append(giang_vien.objects.create(
                nguoi_dung=identity, khoa=self.faculty, bo_mon=self.department,
                ma_can_bo=code,
            ))
        self.student_identity = nguoi_dung.objects.create(
            ma_dinh_danh_cong="SV_FNL_TEST", ho_ten="Sinh viên kiểm thử",
            loai_nguoi_dung="SINH_VIEN",
        )
        student = sinh_vien.objects.create(
            nguoi_dung=self.student_identity, khoa=self.faculty, ma_sinh_vien="SV_FNL_TEST",
        )
        self.batch = dot.objects.create(
            khoa=self.faculty, ma_dot="DOT_FNL_TEST", ten_dot="Đợt tổng kết kiểm thử",
            nam_hoc="2026-2027", hoc_ky=2, trang_thai=DotTrangThai.CHAM_DIEM,
            nguoi_tao=self.dean,
        )
        self.dossier = ho_so.objects.create(
            dot=self.batch, sinh_vien=student, giang_vien_huong_dan=self.graders[0],
            trang_thai=HoSoTrangThai.CHO_PHAN_BIEN,
        )
        for component, weight in (
            (ThanhPhanDiem.HUONG_DAN, 40),
            (ThanhPhanDiem.PHAN_BIEN, 20),
            (ThanhPhanDiem.HOI_DONG, 40),
        ):
            dot_trong_so.objects.create(dot=self.batch, thanh_phan=component, trong_so=weight)
        phan_cong_cham.objects.create(
            ho_so=self.dossier, loai=PhanCongChamLoai.PHAN_BIEN,
            giang_vien=self.graders[1], nguoi_phan_cong=self.dean,
        )
        self.council = hoi_dong.objects.create(
            dot=self.batch, ten_hoi_dong="Hội đồng kiểm thử",
            thoi_gian_bao_ve=timezone.now(), dia_diem="Phòng A",
        )
        for grader in self.graders:
            thanh_vien_hoi_dong.objects.create(hoi_dong=self.council, giang_vien=grader)
        phan_cong_cham.objects.create(
            ho_so=self.dossier, loai=PhanCongChamLoai.HOI_DONG,
            hoi_dong=self.council, nguoi_phan_cong=self.dean,
        )
        self._save_score(ThanhPhanDiem.HUONG_DAN, self.graders[0], "8.00")
        self._save_score(ThanhPhanDiem.PHAN_BIEN, self.graders[1], "7.00")
        self._save_score(ThanhPhanDiem.HOI_DONG, self.graders[0], "9.00")
        self._save_score(ThanhPhanDiem.HOI_DONG, self.graders[1], "7.00")

    def _save_score(self, component, grader, score):
        return diem_thanh_phan.objects.create(
            ho_so=self.dossier, thanh_phan=component, nguoi_cham=grader,
            diem=score, trang_thai=DiemThanhPhanTrangThai.DA_GUI,
            ngay_gui=timezone.now(),
        )

    def test_closeout_uses_weights_and_council_member_average(self):
        archived = chot_ket_qua_hang_loat(
            dot_obj=self.batch, ho_so_ids=[self.dossier.id], nguoi_chot=self.dean,
        )
        self.assertEqual(archived[0].diem_cuoi, Decimal("7.80"))
        council_snapshot = next(
            item for item in archived[0].trong_so_su_dung["thanh_phan"]
            if item["thanh_phan"] == ThanhPhanDiem.HOI_DONG
        )
        self.assertEqual(council_snapshot["diem"], "8.00")
        self.dossier.refresh_from_db()
        self.batch.refresh_from_db()
        self.assertEqual(self.dossier.trang_thai, HoSoTrangThai.HOAN_TAT)
        self.assertEqual(self.batch.trang_thai, DotTrangThai.HOAN_TAT)
        student_account = User.objects.create_user(
            username=self.student_identity.ma_dinh_danh_cong,
            email="student-result-owner@example.test", password="test-password",
        )
        self.assertIsNotNone(lay_ket_qua_sinh_vien(student_account, self.dossier))
        self.assertFalse(nhat_ky_he_thong.objects.filter(
            doi_tuong_id=archived[0].id, mo_ta__contains="7.80",
        ).exists())

    def test_missing_council_member_score_blocks_closeout_without_partial_writes(self):
        diem_thanh_phan.objects.filter(
            ho_so=self.dossier, thanh_phan=ThanhPhanDiem.HOI_DONG,
            nguoi_cham=self.graders[1],
        ).delete()
        preview = danh_gia_ket_qua_ho_so(self.dossier)
        self.assertFalse(preview["du_dieu_kien"])
        self.assertIsNone(preview["diem_cuoi"])
        with self.assertRaises(FinalizationValidationError) as raised:
            chot_ket_qua_hang_loat(
                dot_obj=self.batch, ho_so_ids=[self.dossier.id], nguoi_chot=self.dean,
            )
        self.assertIn("Giảng viên hai", str(raised.exception))
        self.assertFalse(ket_qua_ho_so.objects.filter(ho_so=self.dossier).exists())
        self.dossier.refresh_from_db()
        self.assertEqual(self.dossier.trang_thai, HoSoTrangThai.CHO_PHAN_BIEN)

    def test_invalid_weight_total_blocks_closeout(self):
        dot_trong_so.objects.filter(dot=self.batch).update(trong_so=30)
        preview = danh_gia_ket_qua_ho_so(self.dossier)
        self.assertFalse(preview["du_dieu_kien"])
        self.assertIsNone(preview["diem_cuoi"])
        with self.assertRaises(FinalizationValidationError):
            chot_ket_qua_hang_loat(
                dot_obj=self.batch, ho_so_ids=[self.dossier.id], nguoi_chot=self.dean,
            )
        self.assertFalse(ket_qua_ho_so.objects.filter(ho_so=self.dossier).exists())

    def test_negative_weight_blocks_preview(self):
        dot_trong_so.objects.create(
            dot=self.batch, thanh_phan=ThanhPhanDiem.NOI_THUC_TAP,
            trong_so=Decimal("-10.00"),
        )
        preview = danh_gia_ket_qua_ho_so(self.dossier)
        self.assertFalse(preview["du_dieu_kien"])
        self.assertIsNone(preview["diem_cuoi"])
        self.assertIn("giá trị âm", " ".join(preview["errors"]))

    def test_out_of_range_submitted_score_blocks_preview(self):
        diem_thanh_phan.objects.filter(
            ho_so=self.dossier, thanh_phan=ThanhPhanDiem.HUONG_DAN,
        ).update(diem=Decimal("11.00"))
        preview = danh_gia_ket_qua_ho_so(self.dossier)
        self.assertFalse(preview["du_dieu_kien"])
        self.assertIsNone(preview["diem_cuoi"])
        self.assertTrue(any("ngoài thang 0–10" in error for error in preview["errors"]))

    def test_student_result_is_hidden_until_finalized(self):
        student_account = User.objects.create_user(
            username=self.student_identity.ma_dinh_danh_cong,
            email="student-result-before@example.test", password="test-password",
        )
        self.assertIsNone(lay_ket_qua_sinh_vien(student_account, self.dossier))

    def test_saved_result_keeps_original_snapshot_after_weight_changes(self):
        result = chot_ket_qua_hang_loat(
            dot_obj=self.batch, ho_so_ids=[self.dossier.id], nguoi_chot=self.dean,
        )[0]
        original_snapshot = result.trong_so_su_dung.copy()
        dot_trong_so.objects.filter(dot=self.batch).update(trong_so=25)
        result.refresh_from_db()
        self.assertEqual(result.trong_so_su_dung, original_snapshot)
        self.assertEqual(result.diem_cuoi, Decimal("7.80"))

    def test_dean_dashboard_uses_real_matrix_and_closeout_post(self):
        account = User.objects.create_superuser(
            username=self.dean.ma_dinh_danh_cong,
            email="dean-finalization@example.test", password="test-password",
        )
        client = Client()
        client.force_login(account)
        response = client.get(reverse("hethong:sprint6_dashboard_dot", args=[self.batch.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sinh viên kiểm thử")
        self.assertContains(response, "7,80")
        response = client.post(
            reverse("hethong:chot_ket_qua", args=[self.batch.id]),
            {"ho_so_ids": [str(self.dossier.id)]},
        )
        self.assertEqual(response.status_code, 302)
        self.dossier.refresh_from_db()
        self.assertEqual(self.dossier.trang_thai, HoSoTrangThai.HOAN_TAT)

    def test_student_portal_shows_only_the_owners_finalized_result(self):
        account = User.objects.create_user(
            username=self.student_identity.ma_dinh_danh_cong,
            email="student-finalization@example.test", password="test-password",
        )
        client = Client()
        client.force_login(account)
        url = reverse("sinhvien_portal") + "?step=4&sub=grades"
        response = client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kết quả chính thức sẽ hiển thị")
        self.assertNotContains(response, "7,80")

        chot_ket_qua_hang_loat(
            dot_obj=self.batch, ho_so_ids=[self.dossier.id], nguoi_chot=self.dean,
        )
        response = client.get(url)
        self.assertContains(response, "7,80")
        self.assertContains(response, "Điểm cuối cùng (hệ 10)")
        other_account = User.objects.create_user(
            username="OTHER_STUDENT_RESULT", email="other-result@example.test",
            password="test-password",
        )
        self.assertIsNone(lay_ket_qua_sinh_vien(other_account, self.dossier))
