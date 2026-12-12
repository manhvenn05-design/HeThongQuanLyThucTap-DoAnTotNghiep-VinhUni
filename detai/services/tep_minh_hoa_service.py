"""
Tệp minh họa đề tài: sinh viên gửi kèm ảnh, tài liệu, video ngắn hoặc liên kết HTTPS
để GVHD hình dung đề tài trước khi chốt (UC14, UC15).

Tệp lưu ở vùng riêng tư (PRIVATE_MEDIA_ROOT), không phục vụ trực tiếp qua MEDIA_URL.
Chỉ thêm/xóa được khi đề tài còn Chờ duyệt hoặc Bị trả lại; đề tài đã chốt thì khóa.
"""
from pathlib import PurePosixPath
from typing import Iterable, Optional
from urllib.parse import urlparse
from uuid import uuid4

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import transaction
from django.utils import timezone
from django.utils.text import get_valid_filename

from core.constants import DeTaiTrangThai, DotTrangThai, HoSoTrangThai
from detai.models import de_tai, tep_minh_hoa_de_tai
from hethong.models import nhat_ky_he_thong

TRANG_THAI_DE_TAI_SUA_TEP = (DeTaiTrangThai.CHO_CHOT, DeTaiTrangThai.TRA_LAI)

# MIME xác định theo đuôi tệp phía máy chủ, không tin giá trị trình duyệt gửi lên.
MIME_THEO_DUOI = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
    ".pdf": "application/pdf", ".mp4": "video/mp4",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".ppt": "application/vnd.ms-powerpoint",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}
# Chỉ các định dạng này được mở xem ngay trên trình duyệt; còn lại luôn tải về.
DUOI_XEM_TRUC_TIEP = {".jpg", ".jpeg", ".png", ".webp", ".pdf", ".mp4"}


class TepMinhHoaError(Exception):
    """Lỗi nghiệp vụ khi thêm/xóa tệp minh họa đề tài."""


def _kho():
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def _duoi(ten: str) -> str:
    return PurePosixPath(ten.replace("\\", "/")).suffix.lower()


def kiem_tra_quyen_sua_tep(dt_obj: de_tai):
    hs = dt_obj.ho_so
    if dt_obj.trang_thai not in TRANG_THAI_DE_TAI_SUA_TEP:
        raise TepMinhHoaError("Đề tài đã được chốt, không thể thay đổi tệp minh họa.")
    if hs.trang_thai != HoSoTrangThai.CHO_CHOT_DE_TAI or hs.dot.trang_thai != DotTrangThai.CHOT_DE_TAI:
        raise TepMinhHoaError("Chỉ thay đổi tệp minh họa trong giai đoạn đăng ký và chốt đề tài.")


def kiem_tra_dau_vao(files: Iterable, lien_ket: Iterable[str], so_tep_hien_co: int = 0):
    """Kiểm tra trước khi ghi bất cứ thứ gì, để lỗi tệp không làm hỏng việc gửi đề tài."""
    files = [f for f in files if f]
    lien_ket = [u.strip() for u in lien_ket if u and u.strip()]
    toi_da = settings.DE_TAI_TEP_TOI_DA
    if so_tep_hien_co + len(files) + len(lien_ket) > toi_da:
        raise TepMinhHoaError(f"Mỗi đề tài gửi kèm tối đa {toi_da} tệp hoặc liên kết.")
    max_bytes = settings.DE_TAI_TEP_MAX_UPLOAD_BYTES
    for f in files:
        if _duoi(f.name) not in settings.DE_TAI_TEP_ALLOWED_EXTENSIONS:
            raise TepMinhHoaError(
                f"Tệp '{f.name}' không đúng định dạng cho phép (ảnh, PDF, Word, PowerPoint, video mp4)."
            )
        if f.size > max_bytes:
            raise TepMinhHoaError(
                f"Tệp '{f.name}' vượt quá {max_bytes // (1024 * 1024)} MB. Video dài hãy gửi liên kết Google Drive/YouTube."
            )
    for u in lien_ket:
        parsed = urlparse(u)
        if parsed.scheme != "https" or not parsed.netloc or len(u) > 500:
            raise TepMinhHoaError("Liên kết minh họa phải là địa chỉ HTTPS hợp lệ (ví dụ Google Drive, YouTube).")
    return files, lien_ket


def luu_tep_minh_hoa(dt_obj: de_tai, files, lien_ket, *, nguoi_thuc_hien, ip_address=None, da_ghi=None) -> int:
    """
    Ghi tệp vào vùng riêng tư và tạo bản ghi. `da_ghi` (nếu truyền) nhận các đường dẫn đã ghi để
    người gọi xóa khi transaction bên ngoài thất bại.
    """
    kiem_tra_quyen_sua_tep(dt_obj)
    files, lien_ket = kiem_tra_dau_vao(files, lien_ket, dt_obj.cac_tep_minh_hoa.count())
    if not files and not lien_ket:
        return 0

    kho = _kho()
    if da_ghi is None:
        da_ghi = []
    try:
        for f in files:
            ten_goc = f.name.replace("\\", "/").rsplit("/", 1)[-1]
            ten_an_toan = get_valid_filename(ten_goc) or "tep"
            duong_dan = kho.save(f"de_tai/{dt_obj.ho_so_id}/{uuid4().hex}_{ten_an_toan}", f)
            da_ghi.append(duong_dan)
            tep_minh_hoa_de_tai.objects.create(
                de_tai=dt_obj,
                ten_tep=ten_goc[:255],
                duong_dan=duong_dan,
                loai_mime=MIME_THEO_DUOI.get(_duoi(ten_goc), "application/octet-stream"),
                kich_thuoc=f.size,
                nguoi_tai=nguoi_thuc_hien,
            )
        for u in lien_ket:
            tep_minh_hoa_de_tai.objects.create(
                de_tai=dt_obj,
                ten_tep=(urlparse(u).netloc + urlparse(u).path)[:255] or "Liên kết minh họa",
                duong_dan=u,
                loai_mime="text/uri-list",
                kich_thuoc=0,
                nguoi_tai=nguoi_thuc_hien,
            )
    except Exception:
        for p in da_ghi:
            kho.delete(p)
        raise

    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=nguoi_thuc_hien,
        hanh_dong="THEM_TEP_MINH_HOA_DE_TAI",
        doi_tuong_loai="de_tai",
        doi_tuong_id=dt_obj.id,
        mo_ta=f"Gửi kèm {len(files)} tệp và {len(lien_ket)} liên kết minh họa cho đề tài.",
        dia_chi_ip=ip_address,
        thoi_gian=timezone.now(),
    )
    return len(files) + len(lien_ket)


def xoa_tep_vat_ly(duong_dans: Iterable[str]):
    kho = _kho()
    for p in duong_dans:
        if p and not p.startswith("https://"):
            try:
                kho.delete(p)
            except OSError:
                pass


@transaction.atomic
def xoa_tep_minh_hoa(tep: tep_minh_hoa_de_tai, *, nguoi_thuc_hien, ip_address=None):
    dt_obj = tep.de_tai
    kiem_tra_quyen_sua_tep(dt_obj)
    duong_dan, ten = tep.duong_dan, tep.ten_tep
    tep.delete()
    transaction.on_commit(lambda: xoa_tep_vat_ly([duong_dan]))
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=nguoi_thuc_hien,
        hanh_dong="XOA_TEP_MINH_HOA_DE_TAI",
        doi_tuong_loai="de_tai",
        doi_tuong_id=dt_obj.id,
        mo_ta=f"Xóa tệp minh họa '{ten}'.",
        dia_chi_ip=ip_address,
        thoi_gian=timezone.now(),
    )


def chuyen_tep_sang_de_tai_moi(ho_so_obj, dt_moi: de_tai, *, giu_lai: bool = True) -> int:
    """
    Khi sinh viên sửa và nộp lại sau khi bị trả lại, bản đề tài mới được tạo; mang theo tệp minh họa
    của bản bị trả lại gần nhất để GVHD vẫn xem được (sinh viên có thể xóa bớt sau đó).
    """
    if not giu_lai:
        return 0
    cu = (
        de_tai.objects.filter(ho_so=ho_so_obj, trang_thai=DeTaiTrangThai.TRA_LAI)
        .exclude(id=dt_moi.id)
        .order_by("-id")
        .first()
    )
    if not cu:
        return 0
    con_cho = max(0, settings.DE_TAI_TEP_TOI_DA - dt_moi.cac_tep_minh_hoa.count())
    ids = list(cu.cac_tep_minh_hoa.order_by("id").values_list("id", flat=True)[:con_cho])
    return tep_minh_hoa_de_tai.objects.filter(id__in=ids).update(de_tai=dt_moi)


def gui_de_xuat_kem_tep(ho_so_obj, *, ten_de_tai, mo_ta, files, lien_ket, nguoi_thuc_hien, ip_address=None):
    """
    Gửi đề xuất đề tài (UC14) kèm tệp/liên kết minh họa trong một giao dịch.
    Kiểm tra tệp trước; nếu bất kỳ bước nào lỗi thì không lưu đề tài và xóa các tệp đã ghi.
    """
    from detai.services.topic_service import sinh_vien_de_xuat_de_tai

    files, lien_ket = kiem_tra_dau_vao(files, lien_ket)
    da_ghi = []
    try:
        with transaction.atomic():
            dt_obj = sinh_vien_de_xuat_de_tai(
                ho_so_obj, ten_de_tai=ten_de_tai, mo_ta=mo_ta,
                nguoi_thuc_hien=nguoi_thuc_hien, ip_address=ip_address,
            )
            chuyen_tep_sang_de_tai_moi(ho_so_obj, dt_obj)
            dt_obj.ho_so = ho_so_obj
            luu_tep_minh_hoa(
                dt_obj, files, lien_ket,
                nguoi_thuc_hien=nguoi_thuc_hien, ip_address=ip_address, da_ghi=da_ghi,
            )
    except Exception:
        xoa_tep_vat_ly(da_ghi)
        raise
    return dt_obj


def them_tep_vao_de_tai(dt_obj: de_tai, *, files, lien_ket, nguoi_thuc_hien, ip_address=None) -> int:
    """Bổ sung tệp/liên kết cho đề tài đang chờ duyệt hoặc bị trả lại."""
    da_ghi = []
    try:
        with transaction.atomic():
            so = luu_tep_minh_hoa(
                dt_obj, files, lien_ket,
                nguoi_thuc_hien=nguoi_thuc_hien, ip_address=ip_address, da_ghi=da_ghi,
            )
    except Exception:
        xoa_tep_vat_ly(da_ghi)
        raise
    if so == 0:
        raise TepMinhHoaError("Vui lòng chọn ít nhất một tệp hoặc nhập một liên kết.")
    return so
