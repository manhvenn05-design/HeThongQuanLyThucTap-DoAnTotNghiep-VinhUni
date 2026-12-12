"""Business services for student final report submission (UC19)."""
from pathlib import PurePosixPath
from random import Random
from uuid import uuid4

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import transaction
from django.utils import timezone
from django.utils.text import get_valid_filename

from dots.selectors import dot_co_thanh_phan_diem
from core.constants import (
    ThanhPhanDiem,
    DotTrangThai,
    HoSoTrangThai,
    LoaiMocThoiGian,
    MinhChungLoai,
    MinhChungTrangThai,
    LyDoXacMinh,
)
from core.state import chuyen_trang_thai_ho_so
from dots.models import dot_moc_thoi_gian
from hethong.models import nhat_ky_he_thong, thong_bao
from hoso.models import ho_so
from thuchien.models import minh_chung, tep_dinh_kem
from chamdiem.models import xac_minh_noi_thuc_tap


XAC_MINH_TY_LE_MAC_DINH = 0.10
FINAL_REPORT_ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx"}


class FinalReportValidationError(Exception):
    """Raised when a final report cannot be accepted under UC19."""


@transaction.atomic
def sinh_vien_nop_bao_cao_cuoi(
    ho_so_obj: ho_so,
    file_obj,
    nguoi_thuc_hien,
    ip_address=None,
) -> minh_chung:
    """Store one final report privately, flag late submissions and open grading."""
    if not file_obj:
        raise FinalReportValidationError("Vui lòng chọn tệp báo cáo cuối.")

    ho_so_obj = ho_so.objects.select_for_update().select_related(
        "dot", "sinh_vien__nguoi_dung", "giang_vien_huong_dan__nguoi_dung"
    ).get(pk=ho_so_obj.pk)
    if ho_so_obj.trang_thai != HoSoTrangThai.DANG_THUC_HIEN:
        raise FinalReportValidationError("Hồ sơ không ở trạng thái cho phép nộp báo cáo cuối.")
    if not nguoi_thuc_hien or ho_so_obj.sinh_vien.nguoi_dung_id != nguoi_thuc_hien.id:
        raise FinalReportValidationError("Chỉ sinh viên sở hữu hồ sơ mới được nộp báo cáo cuối.")
    # Đặc tả mục 5.1: giai đoạn CHAM_DIEM mở chức năng nộp báo cáo cuối; giữ cả THUC_HIEN
    # để sinh viên hoàn thành sớm có thể nộp khi mốc báo cáo cuối đã mở.
    if ho_so_obj.dot.trang_thai not in (DotTrangThai.THUC_HIEN, DotTrangThai.CHAM_DIEM):
        raise FinalReportValidationError("Đợt chưa mở giai đoạn nộp báo cáo cuối.")
    if minh_chung.objects.filter(
        ho_so=ho_so_obj, loai=MinhChungLoai.BAO_CAO_CUOI
    ).exists():
        raise FinalReportValidationError("Báo cáo cuối đã được nộp; hệ thống không nhận bản nộp trùng.")

    moc = dot_moc_thoi_gian.objects.filter(
        dot=ho_so_obj.dot,
        loai_moc=LoaiMocThoiGian.NOP_BAO_CAO,
    ).order_by("thu_tu", "id").first()
    if not moc:
        raise FinalReportValidationError("Đợt chưa được cấu hình mốc nộp báo cáo cuối.")

    now = timezone.now()
    if moc.ngay_mo and now < moc.ngay_mo:
        raise FinalReportValidationError("Mốc nộp báo cáo cuối chưa mở.")

    max_size = settings.MINH_CHUNG_MAX_UPLOAD_BYTES
    if file_obj.size > max_size:
        raise FinalReportValidationError(
            f"Tệp vượt quá dung lượng cho phép ({max_size // (1024 * 1024)} MB)."
        )
    raw_name = file_obj.name.replace("\\", "/").rsplit("/", 1)[-1]
    extension = PurePosixPath(raw_name).suffix.lower()
    if extension not in FINAL_REPORT_ALLOWED_EXTENSIONS:
        raise FinalReportValidationError("Định dạng tệp báo cáo này chưa được cho phép.")

    storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)
    stored_name = None
    try:
        safe_name = get_valid_filename(raw_name)
        stored_name = storage.save(
            f"minh_chung/{ho_so_obj.id}/{uuid4().hex}_{safe_name}", file_obj
        )
        bao_cao = minh_chung.objects.create(
            ho_so=ho_so_obj,
            moc=moc,
            loai=MinhChungLoai.BAO_CAO_CUOI,
            ghi_chu="",
            ngay_nop=now,
            tre_han=now > moc.han_cuoi,
            trang_thai=MinhChungTrangThai.DA_NOP,
        )
        tep_dinh_kem.objects.create(
            minh_chung=bao_cao,
            ten_tep=raw_name[:255],
            duong_dan=stored_name,
            loai_mime=getattr(file_obj, "content_type", None) or "application/octet-stream",
            kich_thuoc=file_obj.size,
            nguoi_tai=nguoi_thuc_hien,
            ngay_tai=now,
        )

        if dot_co_thanh_phan_diem(ho_so_obj.dot, ThanhPhanDiem.NOI_THUC_TAP):
            # A stable per-dossier seed means retries or repeated page views cannot
            # change who was selected for verification.
            rate = getattr(settings, "XAC_MINH_TY_LE", XAC_MINH_TY_LE_MAC_DINH)
            if not 0 <= rate <= 1:
                raise FinalReportValidationError("Tỷ lệ xác minh của hệ thống chưa được cấu hình hợp lệ.")
            selected = Random(ho_so_obj.id).random() < rate
            xac_minh_noi_thuc_tap.objects.get_or_create(
                ho_so=ho_so_obj,
                defaults={
                    "can_xac_minh": selected,
                    "ly_do_can_xac_minh": LyDoXacMinh.NGAU_NHIEN if selected else None,
                },
            )

        chuyen_trang_thai_ho_so(
            ho_so_obj=ho_so_obj,
            trang_thai_moi=HoSoTrangThai.CHAM_HUONG_DAN,
            nguoi_thuc_hien=nguoi_thuc_hien,
            ly_do="Sinh viên nộp báo cáo cuối theo UC19.",
            ip_address=ip_address,
        )

        gvhd = ho_so_obj.giang_vien_huong_dan
        if gvhd and gvhd.nguoi_dung_id:
            thong_bao.objects.create(
                nguoi_nhan=gvhd.nguoi_dung,
                loai="BAO_CAO_CUOI",
                tieu_de=f"Đã nhận báo cáo cuối của {ho_so_obj.sinh_vien.nguoi_dung.ho_ten}",
                noi_dung="Sinh viên đã nộp báo cáo cuối; vui lòng kiểm tra và thực hiện đánh giá hướng dẫn.",
                duong_dan_dieu_huong="/giangvien/?tab=huongdan&sub=chamdiem",
            )
        nhat_ky_he_thong.objects.create(
            nguoi_thuc_hien=nguoi_thuc_hien,
            hanh_dong="NOP_BAO_CAO_CUOI",
            doi_tuong_loai="minh_chung",
            doi_tuong_id=bao_cao.id,
            mo_ta=f"Sinh viên {ho_so_obj.sinh_vien.ma_sinh_vien} nộp báo cáo cuối (tệp: {raw_name[:180]}).",
            dia_chi_ip=ip_address,
            thoi_gian=now,
        )
        return bao_cao
    except Exception:
        if stored_name:
            storage.delete(stored_name)
        raise
