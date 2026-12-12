"""
Tầng Services nghiệp vụ cho app thuchien: Theo dõi thực hiện đồ án & Nộp minh chứng (UC16, UC17, UC18, UC31).
Tuân thủ nghiêm ngặt quy tắc GEMINI.md:
- Logic chuyển trạng thái đợt và hồ sơ bắt buộc gọi qua core.state.
- Validate chặt chẽ hạn mốc thời gian, người nhận xét, nội dung minh chứng.
- Tự động đánh dấu nộp trễ hạn (tre_han = True) nếu quá hạn mốc.
"""
from pathlib import PurePosixPath
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse
from uuid import uuid4
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.core.files.uploadedfile import UploadedFile
from django.core.files.storage import FileSystemStorage
from django.utils.text import get_valid_filename
from core.constants import (
    DotTrangThai,
    HoSoTrangThai,
    MinhChungLoai,
    MinhChungTrangThai,
    LoaiMocThoiGian,
)
from dots.models import dot, dot_moc_thoi_gian
from organization.models import giang_vien, sinh_vien
from hoso.models import ho_so
from thuchien.models import (
    thong_tin_noi_thuc_tap,
    minh_chung,
    tep_dinh_kem,
    nhan_xet_minh_chung,
)
from hethong.models import thong_bao, nhat_ky_he_thong
from core.state import chuyen_trang_thai_dot, chuyen_trang_thai_ho_so


class ProgressValidationError(Exception):
    """Lỗi vi phạm ràng buộc nghiệp vụ theo dõi tiến độ và minh chứng"""
    pass


# ==============================================================================
# UC16: SINH VIÊN NỘP MINH CHỨNG TIẾN ĐỘ & THÔNG TIN NƠI THỰC TẬP
# ==============================================================================

@transaction.atomic
def sinh_vien_nop_minh_chung(
    ho_so_obj: ho_so,
    moc_obj: Optional[dot_moc_thoi_gian] = None,
    loai: str = MinhChungLoai.TIEN_DO,
    ghi_chu: str = "",
    file_obj: Optional[UploadedFile] = None,
    file_name: Optional[str] = None,
    file_path: Optional[str] = None,
    nguoi_thuc_hien = None,
    ip_address: Optional[str] = None
) -> minh_chung:
    """
    Sinh viên nộp minh chứng tiến độ / báo cáo định kỳ (UC16).
    - Kiểm tra hồ sơ ở trạng thái DANG_THUC_HIEN.
    - Quá hạn của mốc vẫn nhận nhưng tự động đánh dấu tre_han = True.
    - Tạo tep_dinh_kem lưu thông tin tệp hoặc đường dẫn tài liệu.
    - Gửi thông báo đến GVHD phụ trách.
    """
    if ho_so_obj.trang_thai != HoSoTrangThai.DANG_THUC_HIEN:
        raise ProgressValidationError(
            f"Hồ sơ đang ở trạng thái [{ho_so_obj.get_trang_thai_display()}], không thể nộp minh chứng tiến độ!"
        )
    if ho_so_obj.dot.trang_thai != DotTrangThai.THUC_HIEN:
        raise ProgressValidationError("Đợt hiện không ở giai đoạn thực hiện nên chưa thể nộp minh chứng.")

    if loai not in [MinhChungLoai.TIEN_DO, MinhChungLoai.GIAY_XAC_NHAN]:
        raise ProgressValidationError("Loại minh chứng này thuộc quy trình nộp báo cáo cuối, chưa mở trong giai đoạn thực hiện.")

    if loai == MinhChungLoai.TIEN_DO and moc_obj is None:
        raise ProgressValidationError("Vui lòng chọn mốc thời gian cho minh chứng tiến độ.")

    if not file_obj and not file_path:
        raise ProgressValidationError("Vui lòng đính kèm tệp hoặc cung cấp liên kết minh chứng.")

    if file_path:
        parsed_url = urlparse(file_path)
        if parsed_url.scheme != "https" or not parsed_url.netloc:
            raise ProgressValidationError("Liên kết minh chứng phải là địa chỉ HTTPS hợp lệ.")

    if file_obj:
        max_size = settings.MINH_CHUNG_MAX_UPLOAD_BYTES
        if file_obj.size > max_size:
            raise ProgressValidationError(
                f"Tệp vượt quá dung lượng cho phép ({max_size // (1024 * 1024)} MB)."
            )
        extension = PurePosixPath(file_obj.name.replace("\\", "/")).suffix.lower()
        if extension not in settings.MINH_CHUNG_ALLOWED_EXTENSIONS:
            raise ProgressValidationError("Định dạng tệp này chưa được cho phép.")

    now = timezone.now()

    # Mốc tiến độ phải được chọn rõ ràng; giấy xác nhận thực tập có thể nộp riêng.
    # Nếu có mốc, mốc đó phải thuộc đợt và đúng loại.
    if moc_obj:
        if moc_obj.dot_id != ho_so_obj.dot_id:
            raise ProgressValidationError("Mốc thời gian không thuộc đợt của hồ sơ.")
        if moc_obj.loai_moc != LoaiMocThoiGian.NOP_TIEN_DO:
            raise ProgressValidationError("Mốc thời gian không phù hợp với loại minh chứng đã chọn.")
        if moc_obj.ngay_mo and now < moc_obj.ngay_mo:
            raise ProgressValidationError(
                f"Mốc '{moc_obj.ten_moc}' chưa mở: bắt đầu nhận minh chứng từ "
                f"{timezone.localtime(moc_obj.ngay_mo).strftime('%H:%M %d/%m/%Y')}."
            )

    # Kiểm tra nộp trễ hạn
    tre_han = False
    if moc_obj and now > moc_obj.han_cuoi:
        tre_han = True

    # 1. Khởi tạo bản ghi minh_chung và lưu tệp vào vùng riêng tư, không phục vụ
    # trực tiếp qua MEDIA_URL. Nếu transaction lỗi, xóa các tệp đã ghi để tránh rác.
    mc = minh_chung.objects.create(
        ho_so=ho_so_obj,
        moc=moc_obj,
        loai=loai,
        ghi_chu=ghi_chu.strip() if ghi_chu else "",
        ngay_nop=now,
        tre_han=tre_han,
        trang_thai=MinhChungTrangThai.DA_NOP
    )

    storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)
    stored_paths = []
    attachment_specs = []
    try:
        if file_obj:
            raw_name = file_obj.name.replace("\\", "/").rsplit("/", 1)[-1]
            safe_name = get_valid_filename(raw_name)
            relative_name = f"minh_chung/{ho_so_obj.id}/{uuid4().hex}_{safe_name}"
            stored_name = storage.save(relative_name, file_obj)
            stored_paths.append(stored_name)
            attachment_specs.append({
                "ten_tep": raw_name[:255],
                "duong_dan": stored_name,
                "loai_mime": getattr(file_obj, "content_type", None) or "application/octet-stream",
                "kich_thuoc": file_obj.size,
            })

        if file_path:
            attachment_specs.append({
                "ten_tep": (file_name or "Liên kết minh chứng")[:255],
                "duong_dan": file_path,
                "loai_mime": "text/uri-list",
                "kich_thuoc": 0,
            })

        for spec in attachment_specs:
            tep_dinh_kem.objects.create(
                minh_chung=mc,
                nguoi_tai=nguoi_thuc_hien or ho_so_obj.sinh_vien.nguoi_dung,
                ngay_tai=now,
                **spec,
            )
    except Exception:
        for stored_name in stored_paths:
            storage.delete(stored_name)
        raise

    actual_names = ", ".join(spec["ten_tep"] for spec in attachment_specs)

    # 3. Gửi thông báo đến Giảng viên hướng dẫn
    if ho_so_obj.giang_vien_huong_dan and ho_so_obj.giang_vien_huong_dan.nguoi_dung:
        moc_str = f" cho {moc_obj.ten_moc}" if moc_obj else ""
        tre_str = " (Nộp trễ hạn)" if tre_han else ""
        thong_bao.objects.create(
            nguoi_nhan=ho_so_obj.giang_vien_huong_dan.nguoi_dung,
            loai="MINH_CHUNG",
            tieu_de=f"Sinh viên {ho_so_obj.sinh_vien.nguoi_dung.ho_ten} đã nộp minh chứng{tre_str}",
            noi_dung=f"Sinh viên {ho_so_obj.sinh_vien.nguoi_dung.ho_ten} ({ho_so_obj.sinh_vien.ma_sinh_vien}) đã nộp minh chứng [{mc.get_loai_display()}]{moc_str}. Ghi chú: {ghi_chu or 'Không có'}"
        )

    # 4. Ghi nhật ký hệ thống
    if nguoi_thuc_hien:
        nhat_ky_he_thong.objects.create(
            nguoi_thuc_hien=nguoi_thuc_hien,
            hanh_dong="NOP_MINH_CHUNG",
            doi_tuong_loai="minh_chung",
            doi_tuong_id=mc.id,
            mo_ta=f"SV {ho_so_obj.sinh_vien.ma_sinh_vien} nộp minh chứng ({actual_names}). Trễ hạn: {'Có' if tre_han else 'Không'}",
            dia_chi_ip=ip_address,
            thoi_gian=now
        )

    return mc


TRANG_THAI_HO_SO_CAP_NHAT_NOI_THUC_TAP = (HoSoTrangThai.CHO_CHOT_DE_TAI, HoSoTrangThai.DANG_THUC_HIEN)
TRANG_THAI_DOT_CAP_NHAT_NOI_THUC_TAP = (DotTrangThai.CHOT_DE_TAI, DotTrangThai.THUC_HIEN)


@transaction.atomic
def sinh_vien_cap_nhat_noi_thuc_tap(
    ho_so_obj: ho_so,
    ten_don_vi: str,
    nguoi_xac_nhan: str,
    chuc_vu: str = "",
    so_dien_thoai: str = "",
    email: str = "",
    dia_chi: str = "",
    nguoi_thuc_hien = None,
    ip_address: Optional[str] = None
) -> thong_tin_noi_thuc_tap:
    """
    Sinh viên cập nhật thông tin đơn vị thực tập doanh nghiệp (UC16, UC31).
    """
    ten_don_vi = ten_don_vi.strip()
    nguoi_xac_nhan = nguoi_xac_nhan.strip()

    # Sinh viên thường biết đơn vị tiếp nhận ngay khi chốt đề tài, nên cho khai báo từ giai đoạn Chốt đề tài
    # đến hết giai đoạn Thực hiện. Nộp minh chứng vẫn chỉ mở ở giai đoạn Thực hiện.
    if ho_so_obj.trang_thai not in TRANG_THAI_HO_SO_CAP_NHAT_NOI_THUC_TAP:
        raise ProgressValidationError("Chỉ cập nhật được nơi thực tập sau khi đã có giảng viên hướng dẫn và trước khi kết thúc giai đoạn thực hiện.")
    if ho_so_obj.dot.trang_thai not in TRANG_THAI_DOT_CAP_NHAT_NOI_THUC_TAP:
        raise ProgressValidationError("Đợt hiện không ở giai đoạn Chốt đề tài hoặc Thực hiện nên không thể cập nhật nơi thực tập.")

    if not ten_don_vi:
        raise ProgressValidationError("Tên cơ quan, doanh nghiệp thực tập không được để trống!")
    if not nguoi_xac_nhan:
        raise ProgressValidationError("Người phụ trách / ký xác nhận tại đơn vị không được để trống!")

    obj, created = thong_tin_noi_thuc_tap.objects.update_or_create(
        ho_so=ho_so_obj,
        defaults={
            "ten_don_vi": ten_don_vi,
            "nguoi_xac_nhan": nguoi_xac_nhan,
            "chuc_vu": chuc_vu.strip() if chuc_vu else "",
            "so_dien_thoai": so_dien_thoai.strip() if so_dien_thoai else "",
            "email": email.strip() if email else "",
            "dia_chi": dia_chi.strip() if dia_chi else "",
        }
    )

    if nguoi_thuc_hien:
        nhat_ky_he_thong.objects.create(
            nguoi_thuc_hien=nguoi_thuc_hien,
            hanh_dong="CAP_NHAT_NOI_THUC_TAP",
            doi_tuong_loai="thong_tin_noi_thuc_tap",
            doi_tuong_id=obj.id,
            mo_ta=f"Cập nhật nơi thực tập cho SV {ho_so_obj.sinh_vien.ma_sinh_vien}: {ten_don_vi}",
            dia_chi_ip=ip_address,
            thoi_gian=timezone.now()
        )

    return obj


# ==============================================================================
# UC17: GVHD THEO DÕI & NHẬN XÉT MINH CHỨNG TIẾN ĐỘ
# ==============================================================================

@transaction.atomic
def gvhd_nhan_xet_minh_chung(
    minh_chung_obj: minh_chung,
    giang_vien_obj: giang_vien,
    noi_dung: str,
    nguoi_thuc_hien = None,
    ip_address: Optional[str] = None
) -> nhan_xet_minh_chung:
    """
    Giảng viên hướng dẫn ghi nhận xét, đánh giá tiến độ cho một lần nộp minh chứng (UC17).
    - Cập nhật trạng thái minh chứng sang CO_NHAN_XET.
    - Gửi thông báo đến sinh viên.
    """
    noi_dung = noi_dung.strip()
    if not noi_dung:
        raise ProgressValidationError("Nội dung nhận xét đánh giá không được để trống!")

    # Kiểm tra quyền: Chỉ GVHD của hồ sơ mới được nhận xét
    if minh_chung_obj.ho_so.giang_vien_huong_dan != giang_vien_obj:
        raise ProgressValidationError("Chỉ Giảng viên hướng dẫn trực tiếp của sinh viên mới có quyền nhận xét minh chứng này!")

    now = timezone.now()

    nx = nhan_xet_minh_chung.objects.create(
        minh_chung=minh_chung_obj,
        giang_vien=giang_vien_obj,
        noi_dung=noi_dung,
        ngay_tao=now
    )

    # Chuyển trạng thái minh chứng sang Đã có nhận xét
    minh_chung_obj.trang_thai = MinhChungTrangThai.CO_NHAN_XET
    minh_chung_obj.save(update_fields=["trang_thai"])

    # Gửi thông báo cho sinh viên
    sv_user = minh_chung_obj.ho_so.sinh_vien.nguoi_dung
    if sv_user:
        thong_bao.objects.create(
            nguoi_nhan=sv_user,
            loai="NHAN_XET_MINH_CHUNG",
            tieu_de=f"GVHD {giang_vien_obj.nguoi_dung.ho_ten} đã nhận xét minh chứng tiến độ",
            noi_dung=f"Thầy/Cô đã đánh giá lần nộp minh chứng '{minh_chung_obj.moc.ten_moc if minh_chung_obj.moc else 'tiến độ'}': {noi_dung}"
        )

    # Ghi nhật ký hệ thống
    if nguoi_thuc_hien:
        nhat_ky_he_thong.objects.create(
            nguoi_thuc_hien=nguoi_thuc_hien,
            hanh_dong="NHAN_XET_MINH_CHUNG",
            doi_tuong_loai="nhan_xet_minh_chung",
            doi_tuong_id=nx.id,
            mo_ta=f"GVHD {giang_vien_obj.nguoi_dung.ho_ten} nhận xét minh chứng #{minh_chung_obj.id} của SV {minh_chung_obj.ho_so.sinh_vien.ma_sinh_vien}",
            dia_chi_ip=ip_address,
            thoi_gian=now
        )

    return nx


# ==============================================================================
# UC18: TRƯỞNG KHOA GIÁM SÁT TIẾN ĐỘ TOÀN ĐỢT & NHẮC NHỞ HÀNG LOẠT
# ==============================================================================

@transaction.atomic
def truong_khoa_nhac_nho_tien_do(
    danh_sach_ho_so_ids: List[int],
    loi_nhan: str = "",
    nguoi_thuc_hien = None,
    ip_address: Optional[str] = None
) -> int:
    """
    Trưởng khoa gửi thông báo cảnh báo / nhắc nhở tiến độ cho danh sách sinh viên nộp trễ / chưa nộp (UC18).
    """
    if not danh_sach_ho_so_ids:
        return 0

    qs = ho_so.objects.filter(
        id__in=set(danh_sach_ho_so_ids),
        trang_thai=HoSoTrangThai.DANG_THUC_HIEN,
    ).select_related("sinh_vien__nguoi_dung", "giang_vien_huong_dan__nguoi_dung", "dot")

    loi_nhan_chuan = loi_nhan.strip() or "Vui lòng khẩn trương hoàn thiện báo cáo và nộp minh chứng tiến độ lên hệ thống theo đúng quy định của Khoa."

    count = 0
    now = timezone.now()
    for hs in qs:
        # Gửi thông báo cho sinh viên
        thong_bao.objects.create(
            nguoi_nhan=hs.sinh_vien.nguoi_dung,
            loai="NHAC_TIEN_DO",
            tieu_de=f"[CẢNH BÁO TIẾN ĐỘ] Nhắc nhở nộp minh chứng thực tập - {hs.dot.ten_dot}",
            noi_dung=loi_nhan_chuan
        )
        count += 1

    if nguoi_thuc_hien:
        nhat_ky_he_thong.objects.create(
            nguoi_thuc_hien=nguoi_thuc_hien,
            hanh_dong="NHAC_TIEN_DO_HANG_LOAT",
            doi_tuong_loai="dot",
            doi_tuong_id=qs.first().dot.id if qs.exists() else 0,
            mo_ta=f"Trưởng khoa gửi nhắc nhở tiến độ hàng loạt cho {count} sinh viên.",
            dia_chi_ip=ip_address,
            thoi_gian=now
        )

    return count


@transaction.atomic
def chuyen_sang_giai_doan_cham_diem(
    dot_obj: dot,
    nguoi_thuc_hien,
    ip_address: Optional[str] = None
) -> dot:
    """
    Trưởng khoa chuyển đợt từ THUC_HIEN sang CHAM_DIEM (Sprint 5).
    Gọi qua dịch vụ chuyển trạng thái duy nhất core.state.chuyen_trang_thai_dot.
    """
    chuyen_trang_thai_dot(
        dot_obj=dot_obj,
        trang_thai_moi=DotTrangThai.CHAM_DIEM,
        nguoi_thuc_hien=nguoi_thuc_hien,
        ly_do="Trưởng khoa chuyển đợt sang Giai đoạn 5: Chấm điểm & Bảo vệ tốt nghiệp",
        ip_address=ip_address
    )
    return dot_obj
