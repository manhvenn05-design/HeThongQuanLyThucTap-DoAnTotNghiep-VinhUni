"""
Tầng Services cho app dots (Quản lý Đợt - UC03).
Chứa toàn bộ logic nghiệp vụ mở đợt, sinh mốc thời gian theo preset (15 tuần, 10 tuần, 8 tuần, tùy chỉnh)
và cấu hình trọng số điểm theo quy chế.
"""
from datetime import timedelta
from typing import Optional, List, Dict, Tuple
from django.db import transaction
from django.utils import timezone
from dots.models import dot, dot_moc_thoi_gian, dot_trong_so
from core.constants import (
    DotLoai,
    DotTrangThai,
    HinhThucCham,
    LoaiMocThoiGian,
    ThanhPhanDiem,
)
from hethong.models import nhat_ky_he_thong


class DotConfigurationError(Exception):
    """Lỗi khi cấu hình mốc không còn phù hợp với trạng thái hoặc dữ liệu đợt."""


SO_TUAN_MAU_CHUAN = 13  # 1 học kỳ

# Khung 6 mốc dùng chung cho hai loại thực tập: (mã mốc, tên mốc, loại mốc, tuần hạn chót trong khung 13 tuần).
_MOC_KHUNG_13_TUAN = [
    ("MOC_TIEP_NHAN", "Tiếp nhận sinh viên & phân công hướng dẫn", LoaiMocThoiGian.PHAN_CONG, 2),
    ("MOC_CHOT_DE_TAI", "Chốt đề tài / nội dung thực tập", LoaiMocThoiGian.CHOT_DE_TAI, 3),
    ("MOC_TIEN_DO_1", "Báo cáo tiến độ lần 1", LoaiMocThoiGian.NOP_TIEN_DO, 6),
    ("MOC_TIEN_DO_2", "Báo cáo tiến độ lần 2", LoaiMocThoiGian.NOP_TIEN_DO, 9),
    ("MOC_NOP_BAO_CAO", "Nộp báo cáo cuối & giấy xác nhận của đơn vị", LoaiMocThoiGian.NOP_BAO_CAO, 12),
    ("MOC_CHAM_DIEM", "Chấm điểm & tổng kết", LoaiMocThoiGian.CHAM_DIEM, 13),
]

# Trọng số mặc định theo loại đợt; Trưởng khoa vẫn chỉnh được ở màn hình cấu hình trọng số.
TRONG_SO_MAC_DINH = {
    DotLoai.DO_AN: [  # Thực tập tốt nghiệp
        (ThanhPhanDiem.HUONG_DAN, 25),
        (ThanhPhanDiem.NOI_THUC_TAP, 25),
        (ThanhPhanDiem.HOI_DONG, 50),
    ],
    DotLoai.THUC_TAP: [  # Thực tập chuyên ngành
        (ThanhPhanDiem.HUONG_DAN, 50),
        (ThanhPhanDiem.NOI_THUC_TAP, 50),
    ],
}

HINH_THUC_CHAM_MAC_DINH = {
    DotLoai.DO_AN: HinhThucCham.HOI_DONG,
    DotLoai.THUC_TAP: HinhThucCham.PHAN_BIEN,
}

PRESETS_CONFIG = {
    "TT_TOT_NGHIEP_13_TUAN": {
        "ten": "Thực tập tốt nghiệp (13 tuần · 1 học kỳ)",
        "so_tuan": SO_TUAN_MAU_CHUAN,
        "loai": DotLoai.DO_AN,
        "hinh_thuc": HinhThucCham.HOI_DONG,
        "mocs": _MOC_KHUNG_13_TUAN,
        "trong_so": TRONG_SO_MAC_DINH[DotLoai.DO_AN],
    },
    "TT_CHUYEN_NGANH_13_TUAN": {
        "ten": "Thực tập chuyên ngành (13 tuần · 1 học kỳ)",
        "so_tuan": SO_TUAN_MAU_CHUAN,
        "loai": DotLoai.THUC_TAP,
        "hinh_thuc": HinhThucCham.PHAN_BIEN,
        "mocs": _MOC_KHUNG_13_TUAN,
        "trong_so": TRONG_SO_MAC_DINH[DotLoai.THUC_TAP],
    },
}

MAU_TUY_CHINH = "CUSTOM"
SO_TUAN_TUY_CHINH_MIN = 6  # 6 mốc, mỗi mốc tối thiểu 1 tuần
SO_TUAN_TUY_CHINH_MAX = 24


def mau_mac_dinh_cua_loai(loai: str) -> str:
    """Mẫu 13 tuần tương ứng với loại đợt."""
    for key, cfg in PRESETS_CONFIG.items():
        if cfg["loai"] == loai:
            return key
    return MAU_TUY_CHINH


def danh_sach_mau_dot():
    """Dữ liệu mẫu đợt cho giao diện: tên, loại, số tuần, mốc (theo tuần) và trọng số hiển thị."""
    ket_qua = []
    for key, cfg in PRESETS_CONFIG.items():
        ket_qua.append({
            "key": key, "ten": cfg["ten"], "so_tuan": cfg["so_tuan"], "loai": cfg["loai"],
            "loai_label": DotLoai(cfg["loai"]).label,
            "trong_so": ", ".join(f"{ThanhPhanDiem(tp).label} {ty_le}%" for tp, ty_le in cfg["trong_so"]),
            "mocs": [{"ten": ten, "tuan": tuan} for _ma, ten, _loai, tuan in cfg["mocs"]],
        })
    return ket_qua


def tinh_moc_theo_so_tuan(so_tuan: int) -> List[Tuple[str, str, str, int]]:
    """Co giãn khung 6 mốc 13 tuần theo tổng số tuần tùy chỉnh; tuần hạn chót luôn tăng dần và mốc cuối = so_tuan."""
    ket_qua = []
    tuan_truoc = 0
    so_moc = len(_MOC_KHUNG_13_TUAN)
    for idx, (ma, ten, loai_moc, tuan_goc) in enumerate(_MOC_KHUNG_13_TUAN):
        con_lai = so_moc - idx - 1  # số mốc phía sau cần chừa ít nhất 1 tuần mỗi mốc
        tuan = round(tuan_goc * so_tuan / SO_TUAN_MAU_CHUAN)
        tuan = max(tuan_truoc + 1, min(tuan, so_tuan - con_lai))
        ket_qua.append((ma, ten, loai_moc, tuan))
        tuan_truoc = tuan
    return ket_qua


def _sinh_moc(dot_obj, ngay_bat_dau, mocs):
    moc_truoc_han = ngay_bat_dau
    for idx, (ma_moc, ten_moc, loai_moc, tuan) in enumerate(mocs, start=1):
        han = ngay_bat_dau + timedelta(weeks=tuan)
        dot_moc_thoi_gian.objects.create(
            dot=dot_obj,
            ma_moc=ma_moc,
            ten_moc=ten_moc,
            loai_moc=loai_moc,
            thu_tu=idx,
            ngay_mo=moc_truoc_han,
            han_cuoi=han,
        )
        moc_truoc_han = han


@transaction.atomic
def cap_nhat_cau_hinh_dot_preset(
    dot_obj: dot,
    preset_key: str,
    ngay_bat_dau: timezone.datetime,
    tong_so_tuan: int,
    nguoi_thuc_hien,
    ip_address: Optional[str] = None
) -> Tuple[dot, str, int]:
    """
    Sinh lại toàn bộ mốc thời gian và trọng số của đợt theo mẫu (UC03).
    Mẫu 13 tuần phải đúng loại đợt; mẫu tùy chỉnh co giãn 6 mốc theo số tuần và dùng trọng số mặc định của loại đợt.
    Chỉ áp dụng khi đợt đang ở giai đoạn CHUAN_BI.
    """
    dot_obj = dot.objects.select_for_update().get(pk=dot_obj.pk)
    if dot_obj.trang_thai != DotTrangThai.CHUAN_BI:
        raise DotConfigurationError("Chỉ được thay cấu hình mốc khi đợt còn ở giai đoạn chuẩn bị.")
    if preset_key != MAU_TUY_CHINH and preset_key not in PRESETS_CONFIG:
        raise DotConfigurationError("Mẫu cấu hình đợt không hợp lệ.")
    if preset_key in PRESETS_CONFIG and PRESETS_CONFIG[preset_key]["loai"] != dot_obj.loai:
        raise DotConfigurationError(
            f"Mẫu '{PRESETS_CONFIG[preset_key]['ten']}' không dùng cho đợt {dot_obj.get_loai_display().lower()}."
        )

    if dot_moc_thoi_gian.objects.filter(
        dot=dot_obj,
        cac_minh_chung_nop__isnull=False,
    ).exists():
        raise DotConfigurationError("Không thể thay mẫu vì mốc hiện tại đã có minh chứng được nộp.")

    # 1. Xóa mốc thời gian và trọng số cũ
    dot_obj.cac_moc_thoi_gian.all().delete()
    dot_obj.cac_trong_so.all().delete()

    if not ngay_bat_dau:
        ngay_bat_dau = timezone.now()

    # 2. Sinh mốc mới theo mẫu
    if preset_key in PRESETS_CONFIG:
        config = PRESETS_CONFIG[preset_key]
        so_tuan_that = config["so_tuan"]
        ten_preset = config["ten"]
        mocs = config["mocs"]
        trong_so = config["trong_so"]
        dot_obj.hinh_thuc_cham = config["hinh_thuc"]
    else:
        try:
            so_tuan_that = int(tong_so_tuan)
        except (TypeError, ValueError):
            raise DotConfigurationError("Số tuần tùy chỉnh phải là số nguyên.")
        if not SO_TUAN_TUY_CHINH_MIN <= so_tuan_that <= SO_TUAN_TUY_CHINH_MAX:
            raise DotConfigurationError(
                f"Số tuần tùy chỉnh phải trong khoảng {SO_TUAN_TUY_CHINH_MIN}–{SO_TUAN_TUY_CHINH_MAX}."
            )
        ten_preset = f"Tùy chỉnh {so_tuan_that} tuần ({dot_obj.get_loai_display().lower()})"
        mocs = tinh_moc_theo_so_tuan(so_tuan_that)
        trong_so = TRONG_SO_MAC_DINH.get(dot_obj.loai, TRONG_SO_MAC_DINH[DotLoai.THUC_TAP])
        dot_obj.hinh_thuc_cham = HINH_THUC_CHAM_MAC_DINH.get(dot_obj.loai, HinhThucCham.PHAN_BIEN)

    _sinh_moc(dot_obj, ngay_bat_dau, mocs)
    for thanh_phan, ty_le in trong_so:
        dot_trong_so.objects.create(dot=dot_obj, thanh_phan=thanh_phan, trong_so=ty_le)

    dot_obj.save()

    # 3. Ghi nhật ký hệ thống
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=nguoi_thuc_hien,
        hanh_dong="CAP_NHAT_CAU_HINH_DOT",
        doi_tuong_loai="dot",
        doi_tuong_id=dot_obj.id,
        mo_ta=f"Cập nhật cấu hình đợt sang: {ten_preset}. Thời lượng {so_tuan_that} tuần.",
        dia_chi_ip=ip_address,
        thoi_gian=timezone.now(),
    )

    return dot_obj, ten_preset, so_tuan_that


@transaction.atomic
def tao_dot_chuyen_nghiep(
    ma_dot: str,
    ten_dot: str,
    loai: str,
    hoc_ky: int,
    nam_hoc: str,
    khoa,
    nguoi_tao,
    preset_key: Optional[str] = None,
    ngay_bat_dau: Optional[timezone.datetime] = None,
    tong_so_tuan: int = SO_TUAN_MAU_CHUAN,
    so_sv_toi_da_moi_gv: int = 15,
    hinh_thuc_cham: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> dot:
    """
    Dịch vụ tạo mới đợt và tự động sinh các mốc thời gian trải đều theo tuần (UC03).
    """
    dot_obj = dot.objects.create(
        ma_dot=ma_dot.strip().upper(),
        ten_dot=ten_dot.strip(),
        loai=loai,
        hoc_ky=hoc_ky,
        nam_hoc=nam_hoc.strip(),
        khoa=khoa,
        trang_thai=DotTrangThai.CHUAN_BI,
        so_sv_toi_da_moi_gv=so_sv_toi_da_moi_gv,
        hinh_thuc_cham=hinh_thuc_cham or HINH_THUC_CHAM_MAC_DINH.get(loai, HinhThucCham.PHAN_BIEN),
        nguoi_tao=nguoi_tao,
    )

    cap_nhat_cau_hinh_dot_preset(
        dot_obj=dot_obj,
        preset_key=preset_key or mau_mac_dinh_cua_loai(loai),
        ngay_bat_dau=ngay_bat_dau or timezone.now(),
        tong_so_tuan=tong_so_tuan,
        nguoi_thuc_hien=nguoi_tao,
        ip_address=ip_address
    )

    return dot_obj


# ==============================================================================
# NGHIỆP VỤ CẤU HÌNH PHÂN PHỐI TRỌNG SỐ ĐIỂM (UC03, UC26)
# ==============================================================================

class TrongSoValidationError(Exception):
    """Lỗi vi phạm ràng buộc phân phối trọng số điểm."""
    pass


def lay_trong_so_mac_dinh(loai_dot: str) -> List[Tuple[str, float]]:
    """
    Trọng số mặc định theo loại đợt (Trưởng khoa chỉnh lại được):
    - Thực tập tốt nghiệp (DO_AN): Hướng dẫn 25%, Đơn vị thực tập 25%, Hội đồng 50%.
    - Thực tập chuyên ngành (THUC_TAP): Hướng dẫn 50%, Đơn vị thực tập 50%.
    """
    ds = TRONG_SO_MAC_DINH.get(loai_dot, TRONG_SO_MAC_DINH[DotLoai.THUC_TAP])
    return [(thanh_phan, float(ty_le)) for thanh_phan, ty_le in ds]


@transaction.atomic
def khoi_tao_trong_so_mac_dinh(dot_obj: dot) -> List[dot_trong_so]:
    """
    Khởi tạo trọng số mặc định cho đợt nếu chưa từng có cấu hình trọng số.
    """
    if dot_trong_so.objects.filter(dot=dot_obj).exists():
        return list(dot_trong_so.objects.filter(dot=dot_obj))

    ds_mac_dinh = lay_trong_so_mac_dinh(dot_obj.loai)
    created_list = []
    for thanh_phan, val in ds_mac_dinh:
        obj = dot_trong_so.objects.create(
            dot=dot_obj,
            thanh_phan=thanh_phan,
            trong_so=val
        )
        created_list.append(obj)
    return created_list


@transaction.atomic
def cap_nhat_trong_so_dot(
    dot_obj: dot,
    trong_so_dict: Dict[str, float],
    nguoi_thuc_hien,
    ip_address: Optional[str] = None
) -> List[dot_trong_so]:
    """
    Trưởng khoa tùy chỉnh phân phối trọng số điểm của đợt (UC03).
    Ràng buộc:
    1. Đợt chưa hoàn tất (chưa ở HOAN_TAT).
    2. Các trọng số phải >= 0.
    3. Tổng tất cả các thành phần điểm bắt buộc phải bằng đúng 100.0%.
    4. Ghi nhật ký hệ thống (nhat_ky_he_thong) theo quy chuẩn GEMINI.md.
    """
    if dot_obj.trang_thai == DotTrangThai.HOAN_TAT:
        raise TrongSoValidationError("Không thể chỉnh sửa cấu hình trọng số của đợt đã hoàn tất và lưu trữ!")

    # Validate các giá trị âm hoặc rỗng
    cleaned_weights = {}
    valid_components = [
        ThanhPhanDiem.HUONG_DAN,
        ThanhPhanDiem.NOI_THUC_TAP,
        ThanhPhanDiem.PHAN_BIEN,
        ThanhPhanDiem.HOI_DONG,
    ]

    for tp in valid_components:
        val = trong_so_dict.get(tp, 0.0)
        try:
            val_float = round(float(val), 2)
        except (ValueError, TypeError):
            val_float = 0.0

        if val_float < 0:
            raise TrongSoValidationError(f"Trọng số của thành phần [{tp}] không được là số âm ({val_float}%)!")
        if val_float > 100:
            raise TrongSoValidationError(f"Trọng số của thành phần [{tp}] không được vượt quá 100% ({val_float}%)!")

        cleaned_weights[tp] = val_float

    # Kiểm tra tổng trọng số
    tong_trong_so = round(sum(cleaned_weights.values()), 2)
    if abs(tong_trong_so - 100.0) > 0.01:
        raise TrongSoValidationError(
            f"Tổng phân bổ trọng số phải bằng đúng 100%! Hiện tại tổng là: {tong_trong_so}%."
        )

    # Xóa các trọng số cũ của đợt
    dot_obj.cac_trong_so.all().delete()

    # Tạo lại các thành phần có trọng số > 0
    updated_objs = []
    for tp, val in cleaned_weights.items():
        if val > 0:
            obj = dot_trong_so.objects.create(
                dot=dot_obj,
                thanh_phan=tp,
                trong_so=val
            )
            updated_objs.append(obj)

    # Ghi nhật ký hệ thống (UC30, không ghi điểm số, chỉ ghi cấu hình trọng số)
    if nguoi_thuc_hien:
        nhat_ky_he_thong.objects.create(
            nguoi_thuc_hien=nguoi_thuc_hien,
            hanh_dong="CAP_NHAT_TRONG_SO_DIEM",
            doi_tuong_loai="dot",
            doi_tuong_id=dot_obj.id,
            mo_ta=f"Trưởng khoa cập nhật cấu hình tỷ trọng cho đợt {dot_obj.ma_dot}.",
            dia_chi_ip=ip_address,
            thoi_gian=timezone.now(),
        )

    return updated_objs



MAU_DOT_HOP_LE = tuple(PRESETS_CONFIG.keys()) + (MAU_TUY_CHINH,)


@transaction.atomic
def truong_khoa_mo_dot_moi(
    *,
    ma_dot: str,
    ten_dot: str,
    loai: str,
    hoc_ky,
    nam_hoc: str,
    khoa_obj,
    nguoi_tao,
    preset_key: str,
    ngay_bat_dau,
    tong_so_tuan=15,
    so_sv_toi_da_moi_gv=15,
    ip_address: Optional[str] = None,
) -> dot:
    """
    UC03: Trưởng khoa mở đợt mới ở giai đoạn CHUAN_BI, sinh mốc và trọng số theo mẫu.
    Kiểm tra dữ liệu đầu vào trước khi gọi tao_dot_chuyen_nghiep và ghi nhật ký hệ thống.
    """
    import re

    ma_dot = (ma_dot or "").strip().upper()
    ten_dot = (ten_dot or "").strip()
    nam_hoc = (nam_hoc or "").strip()

    if not re.fullmatch(r"[A-Z0-9_\-]{3,30}", ma_dot):
        raise DotConfigurationError("Mã đợt gồm 3–30 ký tự chữ in hoa, chữ số, dấu gạch ngang hoặc gạch dưới.")
    if dot.objects.filter(ma_dot=ma_dot).exists():
        raise DotConfigurationError(f"Mã đợt {ma_dot} đã tồn tại.")
    if not ten_dot or len(ten_dot) > 200:
        raise DotConfigurationError("Vui lòng nhập tên đợt (tối đa 200 ký tự).")
    match = re.fullmatch(r"(\d{4})-(\d{4})", nam_hoc)
    if not match or int(match.group(2)) != int(match.group(1)) + 1:
        raise DotConfigurationError("Năm học phải có dạng YYYY-YYYY liên tiếp, ví dụ 2026-2027.")
    if loai not in DotLoai.values:
        raise DotConfigurationError("Loại đợt không hợp lệ.")
    try:
        hoc_ky = int(hoc_ky)
        tong_so_tuan = int(tong_so_tuan)
        so_sv_toi_da_moi_gv = int(so_sv_toi_da_moi_gv)
    except (TypeError, ValueError):
        raise DotConfigurationError("Học kỳ, số tuần và hạn mức sinh viên phải là số nguyên.")
    if hoc_ky not in (1, 2, 3):
        raise DotConfigurationError("Học kỳ không hợp lệ.")
    if not 1 <= so_sv_toi_da_moi_gv <= 50:
        raise DotConfigurationError("Hạn mức sinh viên mỗi giảng viên phải trong khoảng 1–50.")
    if preset_key not in MAU_DOT_HOP_LE:
        raise DotConfigurationError("Mẫu cấu hình đợt không hợp lệ.")
    if preset_key in PRESETS_CONFIG and PRESETS_CONFIG[preset_key]["loai"] != loai:
        raise DotConfigurationError(
            f"Mẫu '{PRESETS_CONFIG[preset_key]['ten']}' chỉ dùng cho đợt "
            f"{DotLoai(PRESETS_CONFIG[preset_key]['loai']).label.lower()}."
        )
    if not khoa_obj or not khoa_obj.dang_hoat_dong:
        raise DotConfigurationError("Khoa sở hữu đợt không hợp lệ hoặc đã ngừng hoạt động.")

    hinh_thuc = HINH_THUC_CHAM_MAC_DINH.get(loai, HinhThucCham.PHAN_BIEN)
    dot_obj = tao_dot_chuyen_nghiep(
        ma_dot=ma_dot,
        ten_dot=ten_dot,
        loai=loai,
        hoc_ky=hoc_ky,
        nam_hoc=nam_hoc,
        khoa=khoa_obj,
        nguoi_tao=nguoi_tao,
        preset_key=preset_key,
        ngay_bat_dau=ngay_bat_dau,
        tong_so_tuan=tong_so_tuan,
        so_sv_toi_da_moi_gv=so_sv_toi_da_moi_gv,
        hinh_thuc_cham=hinh_thuc,
        ip_address=ip_address,
    )
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=nguoi_tao,
        hanh_dong="TAO_DOT",
        doi_tuong_loai="dot",
        doi_tuong_id=dot_obj.id,
        mo_ta=f"Mở đợt mới {dot_obj.ma_dot} — {dot_obj.ten_dot} ({dot_obj.nam_hoc}, HK{dot_obj.hoc_ky}).",
        dia_chi_ip=ip_address,
        thoi_gian=timezone.now(),
    )
    return dot_obj


@transaction.atomic
def cap_nhat_lich_moc(*, dot_obj, du_lieu, nguoi_thuc_hien, ip_address: Optional[str] = None):
    """
    UC03: Trưởng khoa điều chỉnh tên, ngày mở và hạn chót của từng mốc (đợt chưa hoàn tất).
    du_lieu: {moc_id: {"ten_moc": str, "ngay_mo": datetime | None, "han_cuoi": datetime}}.
    Ràng buộc: tên không trống; ngày mở trước hạn chót; hạn chót không lùi so với mốc đứng trước.
    Minh chứng đã nộp giữ nguyên cờ trễ hạn đã ghi nhận lúc nộp.
    """
    dot_obj = dot.objects.select_for_update().get(pk=dot_obj.pk)
    if dot_obj.trang_thai == DotTrangThai.HOAN_TAT:
        raise DotConfigurationError("Đợt đã hoàn tất, không thể điều chỉnh mốc thời gian.")

    mocs = list(dot_moc_thoi_gian.objects.select_for_update().filter(dot=dot_obj).order_by("thu_tu", "han_cuoi"))
    if not mocs:
        raise DotConfigurationError("Đợt chưa có mốc thời gian để điều chỉnh.")
    ids = {m.id for m in mocs}
    if set(du_lieu) - ids:
        raise DotConfigurationError("Có mốc không thuộc đợt đang chọn.")

    han_truoc = None
    da_doi = []
    for moc in mocs:
        moi = du_lieu.get(moc.id)
        if moi is None:
            han_truoc = moc.han_cuoi
            continue
        ten = (moi.get("ten_moc") or "").strip()
        ngay_mo = moi.get("ngay_mo")
        han_cuoi = moi.get("han_cuoi")
        if not ten or len(ten) > 150:
            raise DotConfigurationError(f"Mốc {moc.thu_tu}: tên mốc không được trống và tối đa 150 ký tự.")
        if not han_cuoi:
            raise DotConfigurationError(f"Mốc {moc.thu_tu} ({ten}): vui lòng nhập hạn chót.")
        if ngay_mo and ngay_mo >= han_cuoi:
            raise DotConfigurationError(f"Mốc {moc.thu_tu} ({ten}): ngày mở phải trước hạn chót.")
        if han_truoc and han_cuoi < han_truoc:
            raise DotConfigurationError(
                f"Mốc {moc.thu_tu} ({ten}): hạn chót không được sớm hơn hạn chót của mốc đứng trước."
            )
        if (ten, ngay_mo, han_cuoi) != (moc.ten_moc, moc.ngay_mo, moc.han_cuoi):
            moc.ten_moc, moc.ngay_mo, moc.han_cuoi = ten, ngay_mo, han_cuoi
            moc.save(update_fields=["ten_moc", "ngay_mo", "han_cuoi"])
            da_doi.append(moc)
        han_truoc = han_cuoi

    if da_doi:
        nhat_ky_he_thong.objects.create(
            nguoi_thuc_hien=nguoi_thuc_hien,
            hanh_dong="CAP_NHAT_MOC_THOI_GIAN",
            doi_tuong_loai="dot",
            doi_tuong_id=dot_obj.id,
            mo_ta=f"Điều chỉnh {len(da_doi)} mốc thời gian của đợt {dot_obj.ma_dot}.",
            dia_chi_ip=ip_address,
            thoi_gian=timezone.now(),
        )
    return da_doi
