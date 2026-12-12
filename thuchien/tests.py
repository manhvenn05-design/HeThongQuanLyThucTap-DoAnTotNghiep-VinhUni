from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from core.constants import (
    DotTrangThai,
    DotLoai,
    HoSoTrangThai,
    MinhChungLoai,
    MinhChungTrangThai,
    LoaiMocThoiGian,
    MaVaiTro,
)
from accounts.models import nguoi_dung, vai_tro, nguoi_dung_vai_tro
from organization.models import khoa, bo_mon, giang_vien, sinh_vien
from dots.models import dot, dot_moc_thoi_gian
from hoso.models import ho_so
from detai.models import de_tai
from hethong.models import thong_bao, nhat_ky_he_thong
from thuchien.models import (
    thong_tin_noi_thuc_tap,
    minh_chung,
    tep_dinh_kem,
    nhan_xet_minh_chung,
)
from thuchien.services.progress_service import (
    ProgressValidationError,
    sinh_vien_nop_minh_chung,
    sinh_vien_cap_nhat_noi_thuc_tap,
    gvhd_nhan_xet_minh_chung,
    truong_khoa_nhac_nho_tien_do,
    chuyen_sang_giai_doan_cham_diem,
)
from thuchien.selectors import (
    lay_dot_thuc_hien,
    lay_mocs_tien_do_cua_dot,
    lay_danh_sach_minh_chung_cua_ho_so,
    lay_thong_tin_noi_thuc_tap_cua_ho_so,
    lay_tien_do_sinh_vien_cho_gvhd,
    lay_du_lieu_dashboard_sprint4,
)


class Sprint4ProgressTestCase(TestCase):
    def setUp(self):
        self.client = Client()

        # 1. Tổ chức & Người dùng
        self.khoa_cntt = khoa.objects.create(ma_khoa="CNTT", ten_khoa="Khoa Công nghệ Thông tin")
        self.bm_ktpm = bo_mon.objects.create(ma_bo_mon="KTPM", ten_bo_mon="Kỹ thuật phần mềm", khoa=self.khoa_cntt)

        # Trưởng khoa
        self.user_tk = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_TK01",
            ho_ten="TS. Trưởng Khoa",
            loai_nguoi_dung="CAN_BO"
        )
        self.auth_tk = User.objects.create_user(username="CB_TK01")
        role_tk = vai_tro.objects.create(ma_vai_tro=MaVaiTro.TRUONG_KHOA, ten_vai_tro="Trưởng khoa")
        nguoi_dung_vai_tro.objects.create(
            nguoi_dung=self.user_tk,
            vai_tro=role_tk,
            khoa=self.khoa_cntt,
        )
        self.gv_tk = giang_vien.objects.create(
            nguoi_dung=self.user_tk,
            ma_can_bo="CB_TK01",
            khoa=self.khoa_cntt,
            hoc_vi="TS"
        )

        # GVHD 1
        self.user_gv1 = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_GV01",
            ho_ten="ThS. Nguyễn Văn Thầy",
            loai_nguoi_dung="GIANG_VIEN"
        )
        self.auth_gv1 = User.objects.create_user(username="CB_GV01")
        self.gv1 = giang_vien.objects.create(
            nguoi_dung=self.user_gv1,
            ma_can_bo="CB_GV01",
            khoa=self.khoa_cntt,
            bo_mon=self.bm_ktpm,
            hoc_vi="ThS"
        )

        # GVHD 2 (không hướng dẫn)
        self.user_gv2 = nguoi_dung.objects.create(
            ma_dinh_danh_cong="CB_GV02",
            ho_ten="TS. Trần Văn Khác",
            loai_nguoi_dung="GIANG_VIEN"
        )
        self.auth_gv2 = User.objects.create_user(username="CB_GV02")
        self.gv2 = giang_vien.objects.create(
            nguoi_dung=self.user_gv2,
            ma_can_bo="CB_GV02",
            khoa=self.khoa_cntt,
            bo_mon=self.bm_ktpm,
            hoc_vi="TS"
        )

        # Sinh viên 1 & 2
        self.user_sv1 = nguoi_dung.objects.create(
            ma_dinh_danh_cong="22A1001",
            ho_ten="Nguyễn Thị An",
            loai_nguoi_dung="SINH_VIEN"
        )
        self.auth_sv1 = User.objects.create_user(username="22A1001")
        self.sv1 = sinh_vien.objects.create(
            nguoi_dung=self.user_sv1,
            ma_sinh_vien="22A1001",
            khoa=self.khoa_cntt,
            lop="63KTPM1"
        )

        self.user_sv2 = nguoi_dung.objects.create(
            ma_dinh_danh_cong="22A1002",
            ho_ten="Trần Đình Bình",
            loai_nguoi_dung="SINH_VIEN"
        )
        self.auth_sv2 = User.objects.create_user(username="22A1002")
        self.sv2 = sinh_vien.objects.create(
            nguoi_dung=self.user_sv2,
            ma_sinh_vien="22A1002",
            khoa=self.khoa_cntt,
            lop="63KTPM2"
        )

        self.user_sv3 = nguoi_dung.objects.create(
            ma_dinh_danh_cong="22A1003",
            ho_ten="Lê Văn Cường",
            loai_nguoi_dung="SINH_VIEN"
        )
        self.auth_sv3 = User.objects.create_user(username="22A1003")
        self.sv3 = sinh_vien.objects.create(
            nguoi_dung=self.user_sv3,
            ma_sinh_vien="22A1003",
            khoa=self.khoa_cntt,
            lop="63KTPM1"
        )

        # 2. Đợt & Mốc thời gian
        now = timezone.now()
        self.dot_thuc_hien = dot.objects.create(
            ma_dot="DATN_2026_S4",
            ten_dot="Đồ án tốt nghiệp K63 - Giai đoạn 4",
            loai=DotLoai.DO_AN,
            khoa=self.khoa_cntt,
            nguoi_tao=self.user_tk,
            trang_thai=DotTrangThai.THUC_HIEN,
            nam_hoc="2025-2026",
            hoc_ky=2
        )

        # Mốc 1: Đúng hạn (hạn cuối sau 5 ngày)
        self.moc_dung_han = dot_moc_thoi_gian.objects.create(
            dot=self.dot_thuc_hien,
            ma_moc="MOC_01",
            loai_moc=LoaiMocThoiGian.NOP_TIEN_DO,
            ten_moc="Báo cáo tiến độ Tuần 8",
            thu_tu=1,
            han_cuoi=now + timedelta(days=5)
        )

        # Mốc 2: Quá hạn (hạn cuối trước 3 ngày)
        self.moc_tre_han = dot_moc_thoi_gian.objects.create(
            dot=self.dot_thuc_hien,
            ma_moc="MOC_02",
            loai_moc=LoaiMocThoiGian.NOP_TIEN_DO,
            ten_moc="Báo cáo tiến độ Tuần 4",
            thu_tu=2,
            han_cuoi=now - timedelta(days=3)
        )

        # 3. Hồ sơ
        self.hs1 = ho_so.objects.create(
            sinh_vien=self.sv1,
            dot=self.dot_thuc_hien,
            giang_vien_huong_dan=self.gv1,
            trang_thai=HoSoTrangThai.DANG_THUC_HIEN
        )
        self.dt1 = de_tai.objects.create(
            ho_so=self.hs1,
            ten_de_tai="Hệ thống chấm trắc nghiệm bằng AI",
            trang_thai="CHINH_THUC"
        )

        self.hs2 = ho_so.objects.create(
            sinh_vien=self.sv2,
            dot=self.dot_thuc_hien,
            giang_vien_huong_dan=self.gv1,
            trang_thai=HoSoTrangThai.DANG_THUC_HIEN
        )

        # Hồ sơ 3: trạng thái TRONG_DANH_SACH (không được nộp minh chứng)
        self.hs3 = ho_so.objects.create(
            sinh_vien=self.sv3,
            dot=self.dot_thuc_hien,
            trang_thai=HoSoTrangThai.TRONG_DANH_SACH
        )

    # ==========================================================================
    # UC16: SINH VIÊN NỘP MINH CHỨNG & THÔNG TIN DOANH NGHIỆP
    # ==========================================================================

    def test_sinh_vien_nop_minh_chung_dung_han(self):
        """Sinh viên nộp minh chứng trước hạn mốc -> tre_han = False"""
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs1,
            moc_obj=self.moc_dung_han,
            loai=MinhChungLoai.TIEN_DO,
            ghi_chu="Đã hoàn thành module xác thực và giao diện",
            file_name="Bao_cao_tuan_8.pdf",
            file_path="https://example.edu/uploads/test.pdf",
            nguoi_thuc_hien=self.user_sv1
        )
        self.assertEqual(mc.trang_thai, MinhChungTrangThai.DA_NOP)
        self.assertFalse(mc.tre_han)
        self.assertEqual(mc.cac_tep_dinh_kem.count(), 1)
        self.assertEqual(mc.cac_tep_dinh_kem.first().ten_tep, "Bao_cao_tuan_8.pdf")

        # Kiểm tra thông báo gửi cho GVHD
        tb = thong_bao.objects.filter(nguoi_nhan=self.user_gv1).first()
        self.assertIsNotNone(tb)
        self.assertIn("đã nộp minh chứng", tb.tieu_de)

    def test_sinh_vien_nop_minh_chung_tre_han(self):
        """Sinh viên nộp minh chứng sau hạn mốc -> tre_han = True"""
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs1,
            moc_obj=self.moc_tre_han,
            loai=MinhChungLoai.TIEN_DO,
            ghi_chu="Nộp bù báo cáo tuần 4",
            file_name="Bao_cao_tuan_4.pdf",
            file_path="https://example.edu/uploads/week-4.pdf",
            nguoi_thuc_hien=self.user_sv1
        )
        self.assertTrue(mc.tre_han)

    def test_submission_without_selected_milestone_is_not_silently_attached(self):
        with self.assertRaises(ProgressValidationError):
            sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                loai=MinhChungLoai.TIEN_DO,
                file_path="https://example.edu/evidence/free-submission",
                nguoi_thuc_hien=self.user_sv1,
            )

    def test_progress_submission_before_milestone_opens_is_rejected(self):
        self.moc_dung_han.ngay_mo = timezone.now() + timedelta(days=1)
        self.moc_dung_han.save(update_fields=["ngay_mo"])

        with self.assertRaises(ProgressValidationError):
            sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                moc_obj=self.moc_dung_han,
                loai=MinhChungLoai.TIEN_DO,
                file_path="https://example.edu/evidence/too-early",
                nguoi_thuc_hien=self.user_sv1,
            )

    def test_supervisor_comment_does_not_redirect_to_external_referer(self):
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs1,
            moc_obj=self.moc_dung_han,
            file_path="https://example.edu/evidence/safe-return",
            nguoi_thuc_hien=self.user_sv1,
        )
        self.client.force_login(self.auth_gv1)
        response = self.client.post(
            reverse("thuchien:gvhd_nhan_xet", kwargs={"minh_chung_id": mc.id}),
            {"noi_dung": "Đã xem minh chứng."},
            HTTP_REFERER="https://outside.example/",
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/giangvien/?tab=huongdan&sub=tiendo")

    def test_progress_evidence_cannot_use_final_report_milestone(self):
        moc_bao_cao = dot_moc_thoi_gian.objects.create(
            dot=self.dot_thuc_hien,
            ma_moc="NOP_BAO_CAO_CUOI",
            loai_moc=LoaiMocThoiGian.NOP_BAO_CAO,
            ten_moc="Nộp báo cáo cuối",
            thu_tu=4,
            han_cuoi=timezone.now() + timedelta(days=10),
        )
        with self.assertRaises(ProgressValidationError):
            sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                moc_obj=moc_bao_cao,
                loai=MinhChungLoai.TIEN_DO,
                file_path="https://example.edu/evidence/final-report-as-progress",
            )

    def test_internship_confirmation_cannot_use_final_report_milestone(self):
        self.dot_thuc_hien.loai = DotLoai.THUC_TAP
        self.dot_thuc_hien.save(update_fields=["loai"])
        moc_bao_cao = dot_moc_thoi_gian.objects.create(
            dot=self.dot_thuc_hien,
            ma_moc="NOP_BAO_CAO_XAC_NHAN",
            loai_moc=LoaiMocThoiGian.NOP_BAO_CAO,
            ten_moc="Mốc báo cáo cuối",
            thu_tu=4,
            han_cuoi=timezone.now() + timedelta(days=10),
        )
        with self.assertRaises(ProgressValidationError):
            sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                moc_obj=moc_bao_cao,
                loai=MinhChungLoai.GIAY_XAC_NHAN,
                file_path="https://example.edu/evidence/confirmation-as-final-report",
            )

    def test_submission_rejected_after_dot_leaves_implementation_phase(self):
        self.dot_thuc_hien.trang_thai = DotTrangThai.CHAM_DIEM
        self.dot_thuc_hien.save(update_fields=["trang_thai"])
        self.hs1.refresh_from_db()

        with self.assertRaises(ProgressValidationError):
            sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                moc_obj=self.moc_dung_han,
                file_path="https://example.edu/evidence/after-phase",
            )

    def test_enterprise_details_rejected_after_dot_leaves_implementation_phase(self):
        self.dot_thuc_hien.trang_thai = DotTrangThai.CHAM_DIEM
        self.dot_thuc_hien.save(update_fields=["trang_thai"])
        self.hs1.refresh_from_db()

        with self.assertRaises(ProgressValidationError):
            sinh_vien_cap_nhat_noi_thuc_tap(
                ho_so_obj=self.hs1,
                ten_don_vi="Công ty mẫu",
                nguoi_xac_nhan="Người xác nhận",
            )

    def test_moc_chua_mo_bao_ngay_mo_va_bi_khoa_trong_form(self):
        from datetime import timedelta
        from django.utils import timezone as tz
        self.moc_dung_han.ngay_mo = tz.now() + timedelta(days=3)
        self.moc_dung_han.han_cuoi = tz.now() + timedelta(days=10)
        self.moc_dung_han.save(update_fields=["ngay_mo", "han_cuoi"])
        with self.assertRaises(ProgressValidationError) as ctx:
            sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                moc_obj=self.moc_dung_han,
                loai=MinhChungLoai.TIEN_DO,
                file_name="a.pdf",
                file_path="https://example.edu/a.pdf",
                nguoi_thuc_hien=self.user_sv1,
            )
        self.assertIn("chưa mở", str(ctx.exception))
        self.assertIn(tz.localtime(self.moc_dung_han.ngay_mo).strftime("%d/%m/%Y"), str(ctx.exception))

    def test_upload_file_is_saved_outside_public_media(self):
        """Tệp thật được lưu trong vùng riêng tư, không chỉ tạo đường dẫn giả trong CSDL."""
        with TemporaryDirectory() as private_root, override_settings(PRIVATE_MEDIA_ROOT=private_root):
            uploaded = SimpleUploadedFile("Bao_cao_tuan_8.pdf", b"sample pdf", content_type="application/pdf")
            mc = sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                moc_obj=self.moc_dung_han,
                loai=MinhChungLoai.TIEN_DO,
                file_obj=uploaded,
                nguoi_thuc_hien=self.user_sv1,
            )
            attachment = mc.cac_tep_dinh_kem.get()
            self.assertTrue((Path(private_root) / attachment.duong_dan).is_file())
            self.assertEqual(attachment.kich_thuoc, len(b"sample pdf"))

    def test_private_attachment_download_requires_owner_or_assigned_lecturer(self):
        with TemporaryDirectory() as private_root, override_settings(PRIVATE_MEDIA_ROOT=private_root):
            uploaded = SimpleUploadedFile("Bao_cao_tuan_8.pdf", b"private evidence", content_type="application/pdf")
            mc = sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                moc_obj=self.moc_dung_han,
                file_obj=uploaded,
                nguoi_thuc_hien=self.user_sv1,
            )
            attachment = mc.cac_tep_dinh_kem.get()
            url = reverse("thuchien:tai_tep_minh_chung", kwargs={"tep_id": attachment.id})

            self.client.force_login(self.auth_sv2)
            self.assertEqual(self.client.get(url).status_code, 403)

            self.client.force_login(self.auth_sv1)
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            try:
                self.assertEqual(b"".join(response.streaming_content), b"private evidence")
            finally:
                response.close()

            self.client.force_login(self.auth_gv1)
            lecturer_response = self.client.get(url)
            try:
                self.assertEqual(lecturer_response.status_code, 200)
                self.assertEqual(b"".join(lecturer_response.streaming_content), b"private evidence")
            finally:
                lecturer_response.close()

    def test_dean_from_another_faculty_cannot_download_private_attachment(self):
        with TemporaryDirectory() as private_root, override_settings(PRIVATE_MEDIA_ROOT=private_root):
            uploaded = SimpleUploadedFile("evidence.pdf", b"faculty scoped evidence", content_type="application/pdf")
            mc = sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                moc_obj=self.moc_dung_han,
                file_obj=uploaded,
                nguoi_thuc_hien=self.user_sv1,
            )
            attachment = mc.cac_tep_dinh_kem.get()
            other_faculty = khoa.objects.create(ma_khoa="KHOA2", ten_khoa="Khoa Khác")
            other_dean = nguoi_dung.objects.create(
                ma_dinh_danh_cong="CB_TK02",
                ho_ten="Trưởng khoa khác",
                loai_nguoi_dung="CAN_BO",
            )
            role = vai_tro.objects.get(ma_vai_tro=MaVaiTro.TRUONG_KHOA)
            nguoi_dung_vai_tro.objects.create(
                nguoi_dung=other_dean,
                vai_tro=role,
                khoa=other_faculty,
            )
            auth_other_dean = User.objects.create_user(username="CB_TK02")
            self.client.force_login(auth_other_dean)

            response = self.client.get(reverse(
                "thuchien:tai_tep_minh_chung",
                kwargs={"tep_id": attachment.id},
            ))
            self.assertEqual(response.status_code, 403)

    def test_sinh_vien_nop_minh_chung_rejects_non_https_link(self):
        with self.assertRaises(ProgressValidationError):
            sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs1,
                moc_obj=self.moc_dung_han,
                file_path="http://example.edu/evidence",
            )

    def test_giay_xac_nhan_is_accepted_for_graduation_internship_dot(self):
        """Thực tập tốt nghiệp (DO_AN) cũng nộp giấy xác nhận của đơn vị."""
        self.assertEqual(self.dot_thuc_hien.loai, DotLoai.DO_AN)
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs1,
            moc_obj=self.moc_dung_han,
            loai=MinhChungLoai.GIAY_XAC_NHAN,
            file_path="https://example.edu/evidence/internship-confirmation",
            nguoi_thuc_hien=self.user_sv1,
        )
        self.assertEqual(mc.loai, MinhChungLoai.GIAY_XAC_NHAN)

    def test_giay_xac_nhan_is_accepted_for_internship_dot(self):
        self.dot_thuc_hien.loai = DotLoai.THUC_TAP
        self.dot_thuc_hien.save(update_fields=["loai"])
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs1,
            moc_obj=self.moc_dung_han,
            loai=MinhChungLoai.GIAY_XAC_NHAN,
            file_path="https://example.edu/evidence/internship-confirmation-valid",
            nguoi_thuc_hien=self.user_sv1,
        )
        self.assertEqual(mc.loai, MinhChungLoai.GIAY_XAC_NHAN)

    def test_sinh_vien_nop_minh_chung_sai_trang_thai_ho_so(self):
        """Hồ sơ ở trạng thái CHUAN_BI nộp minh chứng -> lỗi ProgressValidationError"""
        with self.assertRaises(ProgressValidationError):
            sinh_vien_nop_minh_chung(
                ho_so_obj=self.hs3,
                moc_obj=self.moc_dung_han,
                ghi_chu="Nộp sai thời điểm"
            )

    def test_sinh_vien_cap_nhat_noi_thuc_tap(self):
        """Sinh viên cập nhật thành công thông tin doanh nghiệp tiếp nhận"""
        self.dot_thuc_hien.loai = DotLoai.THUC_TAP
        self.dot_thuc_hien.save(update_fields=["loai"])
        ntt = sinh_vien_cap_nhat_noi_thuc_tap(
            ho_so_obj=self.hs1,
            ten_don_vi="Công ty Phần mềm FPT Vinh",
            nguoi_xac_nhan="Trần Văn Giám Đốc",
            chuc_vu="Trưởng phòng R&D",
            so_dien_thoai="0988123456",
            email="fpt_vinh@fpt.com",
            dia_chi="Đại lộ Lê Nin, TP. Vinh",
            nguoi_thuc_hien=self.user_sv1
        )
        self.assertEqual(ntt.ten_don_vi, "Công ty Phần mềm FPT Vinh")
        self.assertEqual(ntt.nguoi_xac_nhan, "Trần Văn Giám Đốc")

    def test_sinh_vien_adds_internship_details_for_graduation_internship_dot(self):
        """Thực tập tốt nghiệp (DO_AN) cũng lưu thông tin đơn vị thực tập."""
        self.assertEqual(self.dot_thuc_hien.loai, DotLoai.DO_AN)
        sinh_vien_cap_nhat_noi_thuc_tap(
            ho_so_obj=self.hs1,
            ten_don_vi="Công ty mẫu",
            nguoi_xac_nhan="Người xác nhận",
            nguoi_thuc_hien=self.user_sv1,
        )
        self.assertTrue(thong_tin_noi_thuc_tap.objects.filter(ho_so=self.hs1, ten_don_vi="Công ty mẫu").exists())

    def test_sinh_vien_cap_nhat_noi_thuc_tap_thieu_thong_tin(self):
        """Tên đơn vị rỗng -> báo lỗi ProgressValidationError"""
        with self.assertRaises(ProgressValidationError):
            sinh_vien_cap_nhat_noi_thuc_tap(
                ho_so_obj=self.hs1,
                ten_don_vi="",
                nguoi_xac_nhan="Trần Văn Giám Đốc"
            )

    # ==========================================================================
    # UC17: GVHD NHẬN XÉT MINH CHỨNG TIẾN ĐỘ
    # ==========================================================================

    def test_gvhd_nhan_xet_minh_chung_thanh_cong(self):
        """GVHD gửi nhận xét -> minh_chung chuyển sang CO_NHAN_XET & SV nhận thông báo"""
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs1,
            moc_obj=self.moc_dung_han,
            ghi_chu="Bài nộp tuần 8",
            file_path="https://example.edu/evidence/week-8",
            nguoi_thuc_hien=self.user_sv1
        )
        self.assertEqual(mc.trang_thai, MinhChungTrangThai.DA_NOP)

        nx = gvhd_nhan_xet_minh_chung(
            minh_chung_obj=mc,
            giang_vien_obj=self.gv1,
            noi_dung="Tiến độ tốt, cần chú ý bổ sung phần test tự động.",
            nguoi_thuc_hien=self.user_gv1
        )
        self.assertIsNotNone(nx.id)
        mc.refresh_from_db()
        self.assertEqual(mc.trang_thai, MinhChungTrangThai.CO_NHAN_XET)

        # Kiểm tra thông báo gửi cho sinh viên
        tb = thong_bao.objects.filter(nguoi_nhan=self.user_sv1).first()
        self.assertIsNotNone(tb)
        self.assertIn("đã nhận xét minh chứng", tb.tieu_de)

    def test_gvhd_nhan_xet_sai_quyen_han(self):
        """Giảng viên không hướng dẫn hồ sơ này nhận xét -> lỗi ProgressValidationError"""
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs1,
            moc_obj=self.moc_dung_han,
            ghi_chu="Bài nộp",
            file_path="https://example.edu/evidence/review-1",
            nguoi_thuc_hien=self.user_sv1
        )
        with self.assertRaises(ProgressValidationError):
            gvhd_nhan_xet_minh_chung(
                minh_chung_obj=mc,
                giang_vien_obj=self.gv2,  # gv2 không hướng dẫn hs1
                noi_dung="Nhận xét trái quyền",
                nguoi_thuc_hien=self.user_gv2
            )

    def test_gvhd_nhan_xet_noi_dung_rong(self):
        """Nhận xét rỗng -> lỗi ProgressValidationError"""
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs1,
            moc_obj=self.moc_dung_han,
            ghi_chu="Bài nộp",
            file_path="https://example.edu/evidence/review-2",
            nguoi_thuc_hien=self.user_sv1
        )
        with self.assertRaises(ProgressValidationError):
            gvhd_nhan_xet_minh_chung(
                minh_chung_obj=mc,
                giang_vien_obj=self.gv1,
                noi_dung="   ",
                nguoi_thuc_hien=self.user_gv1
            )

    # ==========================================================================
    # UC18: TRƯỞNG KHOA NHẮC NHỞ HÀNG LOẠT & CHUYỂN GIAI ĐOẠN (SPRINT 5)
    # ==========================================================================

    def test_truong_khoa_nhac_nho_tien_do(self):
        """Trưởng khoa gửi nhắc nhở cho 2 hồ sơ sinh viên"""
        count = truong_khoa_nhac_nho_tien_do(
            danh_sach_ho_so_ids=[self.hs1.id, self.hs2.id],
            loi_nhan="Khẩn trương hoàn thành báo cáo tuần 8",
            nguoi_thuc_hien=self.user_tk
        )
        self.assertEqual(count, 2)
        tb_sv1 = thong_bao.objects.filter(nguoi_nhan=self.user_sv1, loai="NHAC_TIEN_DO").first()
        tb_sv2 = thong_bao.objects.filter(nguoi_nhan=self.user_sv2, loai="NHAC_TIEN_DO").first()
        self.assertIsNotNone(tb_sv1)
        self.assertIsNotNone(tb_sv2)

    def test_reminders_skip_dossiers_that_are_not_in_progress(self):
        self.hs3.trang_thai = HoSoTrangThai.HOAN_TAT
        self.hs3.save(update_fields=["trang_thai"])

        count = truong_khoa_nhac_nho_tien_do(
            danh_sach_ho_so_ids=[self.hs1.id, self.hs2.id, self.hs3.id],
            nguoi_thuc_hien=self.user_tk,
        )

        self.assertEqual(count, 2)
        self.assertFalse(thong_bao.objects.filter(
            nguoi_nhan=self.user_sv3,
            loai="NHAC_TIEN_DO",
        ).exists())

    def test_chuyen_sang_giai_doan_cham_diem(self):
        """Trưởng khoa kết thúc giai đoạn thực hiện -> chuyển đợt sang CHAM_DIEM (Sprint 5)"""
        d = chuyen_sang_giai_doan_cham_diem(
            dot_obj=self.dot_thuc_hien,
            nguoi_thuc_hien=self.user_tk
        )
        self.assertEqual(d.trang_thai, DotTrangThai.CHAM_DIEM)

    # ==========================================================================
    # SELECTORS & VIEWS TESTS
    # ==========================================================================

    def test_selectors_dashboard_sprint4(self):
        """Kiểm tra selector tổng hợp KPI cho Dashboard Sprint 4"""
        data = lay_du_lieu_dashboard_sprint4(self.dot_thuc_hien)
        self.assertEqual(data["kpi"]["tong_sv"], 3)
        self.assertEqual(data["kpi"]["ho_so_thieu_moc_qua_han_count"], 2)
        self.assertIn("danh_sach_tien_do", data)

    def test_lay_dot_thuc_hien_does_not_fallback_to_other_phase(self):
        self.dot_thuc_hien.trang_thai = DotTrangThai.CHAM_DIEM
        self.dot_thuc_hien.save(update_fields=["trang_thai"])
        self.assertIsNone(lay_dot_thuc_hien())

    def test_student_submit_action_is_blocked_without_active_implementation_dot(self):
        self.dot_thuc_hien.trang_thai = DotTrangThai.CHAM_DIEM
        self.dot_thuc_hien.save(update_fields=["trang_thai"])
        self.client.force_login(self.auth_sv1)

        response = self.client.post(reverse("thuchien:sinh_vien_nop_minh_chung"), {
            "moc_id": self.moc_dung_han.id,
            "loai": MinhChungLoai.TIEN_DO,
            "link_url": "https://example.edu/evidence/no-active-dot",
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(minh_chung.objects.exists())

    def test_dashboard_flags_each_missed_overdue_milestone(self):
        """Nộp một mốc không che giấu mốc quá hạn khác còn thiếu."""
        moc_thu_ba = dot_moc_thoi_gian.objects.create(
            dot=self.dot_thuc_hien,
            ma_moc="MOC_03",
            loai_moc=LoaiMocThoiGian.NOP_TIEN_DO,
            ten_moc="Báo cáo tiến độ Tuần 2",
            thu_tu=3,
            han_cuoi=timezone.now() - timedelta(days=1),
        )
        # SV2 đã nộp mốc sẽ đến hạn, nhưng hiện vẫn thiếu cả hai mốc đã quá hạn.
        sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs2,
            moc_obj=self.moc_dung_han,
            file_path="https://example.edu/evidence/week-8",
            nguoi_thuc_hien=self.user_sv2,
        )

        data = lay_du_lieu_dashboard_sprint4(self.dot_thuc_hien)
        item = next(row for row in data["danh_sach_tien_do"] if row["ho_so"] == self.hs2)
        self.assertEqual(item["trang_thai_tien_do"], "TRE_HAN")
        self.assertEqual(
            {moc.id for moc in item["moc_qua_han_chua_nop"]},
            {self.moc_tre_han.id, moc_thu_ba.id},
        )

    def test_dashboard_does_not_flag_future_milestone_as_overdue(self):
        self.moc_tre_han.han_cuoi = timezone.now() + timedelta(days=2)
        self.moc_tre_han.save(update_fields=["han_cuoi"])

        data = lay_du_lieu_dashboard_sprint4(self.dot_thuc_hien)
        item = next(row for row in data["danh_sach_tien_do"] if row["ho_so"] == self.hs1)
        self.assertFalse(item["is_late"])
        self.assertEqual(item["trang_thai_tien_do"], "CHUA_NOP")

    def test_default_reminder_targets_only_active_dossiers_missing_expired_milestone(self):
        self.client.force_login(self.auth_tk)
        response = self.client.post(reverse(
            "thuchien:truong_khoa_nhac_nho",
            kwargs={"dot_id": self.dot_thuc_hien.id},
        ))

        self.assertEqual(response.status_code, 302)
        reminded_ids = set(thong_bao.objects.filter(
            loai="NHAC_TIEN_DO",
        ).values_list("nguoi_nhan_id", flat=True))
        self.assertEqual(reminded_ids, {self.user_sv1.id, self.user_sv2.id})

    def test_selectors_tien_do_gvhd(self):
        """Kiểm tra selector danh sách sinh viên theo dõi cho GVHD"""
        items = lay_tien_do_sinh_vien_cho_gvhd(self.gv1, self.dot_thuc_hien)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["sinh_vien"], self.sv1)

    def test_sprint4_dashboard_view(self):
        """Dashboard Sprint 4 trả về HTTP 200"""
        self.client.force_login(self.auth_tk)
        url = reverse("thuchien:dashboard")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "sprint4/dashboard.html")
        self.assertEqual(resp.context["current_dot"], self.dot_thuc_hien)
        self.assertEqual(len(resp.context["mocs_tien_do"]), 2)

    def test_sinh_vien_nop_minh_chung_view_action(self):
        """POST nộp minh chứng chuyển hướng redirect (302)"""
        self.client.force_login(self.auth_sv1)
        url = reverse("thuchien:sinh_vien_nop_minh_chung")
        resp = self.client.post(url, {
            "ho_so_id": self.hs1.id,
            "moc_id": self.moc_dung_han.id,
            "loai": MinhChungLoai.TIEN_DO,
            "link_url": "https://github.com/vinhuni/project",
            "ghi_chu": "Báo cáo nộp qua view action"
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.hs1.cac_lan_nop_minh_chung.count(), 1)

    def test_sinh_vien_luu_noi_thuc_tap_view_action(self):
        """POST lưu nơi thực tập chuyển hướng redirect (302)"""
        self.dot_thuc_hien.loai = DotLoai.THUC_TAP
        self.dot_thuc_hien.save(update_fields=["loai"])
        self.client.force_login(self.auth_sv1)
        url = reverse("thuchien:sinh_vien_luu_noi_thuc_tap")
        resp = self.client.post(url, {
            "ho_so_id": self.hs1.id,
            "ten_don_vi": "Tập đoàn Viettel Nghệ An",
            "nguoi_xac_nhan": "Nguyễn Trọng Trưởng",
            "chuc_vu": "Trưởng phòng",
            "dia_chi": "Đường Lê Nin, TP. Vinh"
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(thong_tin_noi_thuc_tap.objects.filter(ho_so=self.hs1).count(), 1)

    def test_gvhd_nhan_xet_view_action(self):
        """POST nhận xét minh chứng chuyển hướng redirect (302)"""
        self.client.force_login(self.auth_gv1)
        mc = sinh_vien_nop_minh_chung(
            ho_so_obj=self.hs1,
            moc_obj=self.moc_dung_han,
            ghi_chu="Bài nộp",
            file_path="https://example.edu/evidence/view-action",
            nguoi_thuc_hien=self.user_sv1
        )
        url = reverse("thuchien:gvhd_nhan_xet", kwargs={"minh_chung_id": mc.id})
        resp = self.client.post(url, {
            "noi_dung": "Đồng ý với các module đã hoàn thiện, tuần sau tiến hành test.",
            "gv_id": self.gv1.id
        })
        self.assertEqual(resp.status_code, 302)
        mc.refresh_from_db()
        self.assertEqual(mc.trang_thai, MinhChungTrangThai.CO_NHAN_XET)

    def test_truong_khoa_nhac_nho_view_action(self):
        """POST nhắc nhở tiến độ chuyển hướng redirect (302)"""
        self.client.force_login(self.auth_tk)
        url = reverse("thuchien:truong_khoa_nhac_nho", kwargs={"dot_id": self.dot_thuc_hien.id})
        resp = self.client.post(url, {
            "ho_so_ids": [self.hs1.id, self.hs2.id],
            "loi_nhan": "Nhắc nhở qua web dashboard"
        })
        self.assertEqual(resp.status_code, 302)

    def test_chuyen_sang_cham_diem_view_action(self):
        """POST chuyển đợt sang chấm điểm chuyển hướng redirect (302)"""
        self.client.force_login(self.auth_tk)
        url = reverse("thuchien:chuyen_sang_cham_diem", kwargs={"dot_id": self.dot_thuc_hien.id})
        resp = self.client.post(url)
        self.assertEqual(resp.status_code, 302)
        self.dot_thuc_hien.refresh_from_db()
        self.assertEqual(self.dot_thuc_hien.trang_thai, DotTrangThai.CHAM_DIEM)

    def test_sprint4_views_require_login(self):
        """Ẩn danh không được xem dashboard hoặc gọi action Sprint 4."""
        dashboard = self.client.get(reverse("thuchien:dashboard"))
        submit = self.client.post(reverse("thuchien:sinh_vien_nop_minh_chung"))
        self.assertEqual(dashboard.status_code, 302)
        self.assertEqual(submit.status_code, 302)

    def test_dean_actions_require_matching_faculty_role(self):
        """Tài khoản giảng viên không được gọi thao tác dành cho Trưởng khoa."""
        self.client.force_login(self.auth_gv1)
        response = self.client.post(reverse(
            "thuchien:truong_khoa_nhac_nho",
            kwargs={"dot_id": self.dot_thuc_hien.id},
        ))
        self.assertEqual(response.status_code, 403)
