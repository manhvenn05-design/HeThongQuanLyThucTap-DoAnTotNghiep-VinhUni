"""
Tầng Selectors cho app thuchien (Theo dõi thực hiện & Minh chứng tiến độ - UC16, UC17, UC18, UC31).
Chứa toàn bộ các hàm truy vấn dữ liệu minh chứng, tệp đính kèm, nhận xét và thống kê KPI cho Trưởng khoa / GVHD / SV.
"""
from typing import Optional, List, Dict, Any
from django.db.models import QuerySet, Q, Count, Max
from django.utils import timezone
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


def lay_dot_thuc_hien(dot_id: Optional[int] = None) -> Optional[dot]:
    """
    Lấy đợt đang ở giai đoạn THUC_HIEN (hoặc theo dot_id).
    """
    if dot_id:
        return dot.objects.filter(id=dot_id).first()
    return dot.objects.filter(trang_thai=DotTrangThai.THUC_HIEN).order_by("-id").first()


def lay_mocs_tien_do_cua_dot(dot_obj: dot) -> QuerySet:
    """
    Lấy các mốc nộp minh chứng tiến độ; mốc báo cáo cuối thuộc UC19/Sprint 5.
    """
    return dot_moc_thoi_gian.objects.filter(
        dot=dot_obj,
        loai_moc=LoaiMocThoiGian.NOP_TIEN_DO,
    ).order_by("thu_tu", "han_cuoi")


def lay_cac_moc_qua_han_chua_nop(dot_obj: dot, thoi_diem=None) -> Dict[int, List[dot_moc_thoi_gian]]:
    """Map hồ sơ sang các mốc NOP_TIEN_DO đã hết hạn nhưng chưa có minh chứng đúng mốc."""
    thoi_diem = thoi_diem or timezone.now()
    mocs = list(dot_moc_thoi_gian.objects.filter(
        dot=dot_obj,
        loai_moc=LoaiMocThoiGian.NOP_TIEN_DO,
        han_cuoi__lt=thoi_diem,
    ).order_by("thu_tu", "han_cuoi"))
    if not mocs:
        return {}

    ho_so_ids = list(ho_so.objects.filter(
        dot=dot_obj,
        trang_thai=HoSoTrangThai.DANG_THUC_HIEN,
    ).values_list("id", flat=True))
    if not ho_so_ids:
        return {}

    da_nop = set(minh_chung.objects.filter(
        ho_so_id__in=ho_so_ids,
        moc_id__in=[moc.id for moc in mocs],
    ).values_list("ho_so_id", "moc_id"))

    return {
        hs_id: [moc for moc in mocs if (hs_id, moc.id) not in da_nop]
        for hs_id in ho_so_ids
        if any((hs_id, moc.id) not in da_nop for moc in mocs)
    }


def lay_danh_sach_minh_chung_cua_ho_so(ho_so_obj: ho_so) -> QuerySet:
    """
    Lấy toàn bộ lịch sử các lần nộp minh chứng của một hồ sơ sinh viên,
    kèm tệp đính kèm và nhận xét của GVHD.
    """
    return minh_chung.objects.filter(
        ho_so=ho_so_obj
    ).select_related("moc").prefetch_related(
        "cac_tep_dinh_kem",
        "cac_nhan_xet_cua_gv__giang_vien__nguoi_dung"
    ).order_by("-ngay_nop")


def lay_thong_tin_noi_thuc_tap_cua_ho_so(ho_so_obj: ho_so) -> Optional[thong_tin_noi_thuc_tap]:
    """
    Lấy thông tin đơn vị thực tập doanh nghiệp của hồ sơ (nếu có).
    """
    return thong_tin_noi_thuc_tap.objects.filter(ho_so=ho_so_obj).first()


def lay_tien_do_sinh_vien_cho_gvhd(giang_vien_obj: giang_vien, dot_obj: dot) -> List[Dict[str, Any]]:
    """
    Lấy danh sách tiến độ sinh viên được phân công cho GVHD này trong đợt (Cổng GVHD - UC17, UC18).
    """
    hs_list = ho_so.objects.filter(
        dot=dot_obj,
        giang_vien_huong_dan=giang_vien_obj
    ).select_related("sinh_vien__nguoi_dung", "de_tai_hien_tai").prefetch_related(
        "cac_lan_nop_minh_chung__cac_tep_dinh_kem",
        "cac_lan_nop_minh_chung__cac_nhan_xet_cua_gv",
        "cac_lan_nop_minh_chung__moc"
    ).order_by("sinh_vien__ma_sinh_vien")

    results = []
    for hs in hs_list:
        mc_list = list(hs.cac_lan_nop_minh_chung.all())
        latest_mc = mc_list[0] if mc_list else None
        has_pending = any(mc.trang_thai == MinhChungTrangThai.DA_NOP for mc in mc_list)
        has_late = any(mc.tre_han for mc in mc_list)

        results.append({
            "ho_so": hs,
            "sinh_vien": hs.sinh_vien,
            "de_tai": hs.de_tai_hien_tai.ten_de_tai if hs.de_tai_hien_tai else "Chưa đăng ký đề tài",
            "so_lan_nop": len(mc_list),
            "cac_minh_chung": mc_list,
            "lan_nop_moi_nhat": latest_mc,
            "cho_nhan_xet": has_pending,
            "co_tre_han": has_late,
        })
    return results


def lay_du_lieu_dashboard_sprint4(
    dot_obj: dot,
    q: str = "",
    lop_filter: str = "",
    gv_filter: str = "",
    status_filter: str = "all"
) -> Dict[str, Any]:
    """
    Cung cấp toàn bộ dữ liệu KPI, biểu đồ tiến độ và danh sách hồ sơ cho Dashboard Trưởng khoa (Sprint 4 - UC18, UC31).
    """
    # 1. Truy vấn toàn bộ hồ sơ trong đợt
    qs = ho_so.objects.filter(dot=dot_obj).select_related(
        "sinh_vien__nguoi_dung",
        "giang_vien_huong_dan__nguoi_dung",
        "de_tai_hien_tai",
        "thong_tin_noi_thuc_tap"
    ).prefetch_related(
        "cac_lan_nop_minh_chung__cac_tep_dinh_kem",
        "cac_lan_nop_minh_chung__cac_nhan_xet_cua_gv",
        "cac_lan_nop_minh_chung__moc"
    )

    tong_sv = qs.count()
    moc_qua_han_theo_ho_so = lay_cac_moc_qua_han_chua_nop(dot_obj)

    # Thống kê tổng hợp số liệu
    da_nop_count = 0
    tre_han_count = 0
    chua_nop_count = 0
    ho_so_thieu_moc_qua_han_count = 0
    cho_nhan_xet_count = 0

    all_items = []
    classes_set = set()
    lecturers_set = set()

    for hs in qs:
        sv = hs.sinh_vien
        gv = hs.giang_vien_huong_dan
        if sv.lop:
            classes_set.add(sv.lop)
        if gv:
            lecturers_set.add((gv.id, gv.nguoi_dung.ho_ten))

        mc_list = list(hs.cac_lan_nop_minh_chung.all())
        latest_mc = mc_list[0] if mc_list else None
        moc_qua_han_chua_nop = moc_qua_han_theo_ho_so.get(hs.id, [])
        if moc_qua_han_chua_nop:
            ho_so_thieu_moc_qua_han_count += 1
        co_nop_tre = any(mc.tre_han for mc in mc_list)
        is_late = co_nop_tre or bool(moc_qua_han_chua_nop)
        is_pending = any(mc.trang_thai == MinhChungTrangThai.DA_NOP for mc in mc_list)

        if is_late:
            tre_han_count += 1
            trang_thai_tien_do = "TRE_HAN"
            trang_thai_badge = "Quá mốc / Nộp trễ"
        elif not mc_list:
            chua_nop_count += 1
            trang_thai_tien_do = "CHUA_NOP"
            trang_thai_badge = "Chưa nộp (chưa quá hạn)"
        else:
            da_nop_count += 1
            trang_thai_tien_do = "DUNG_HAN"
            trang_thai_badge = "Đúng tiến độ"

        if is_pending:
            cho_nhan_xet_count += 1

        all_items.append({
            "ho_so": hs,
            "sinh_vien": sv,
            "giang_vien": gv,
            "de_tai": hs.de_tai_hien_tai.ten_de_tai if hs.de_tai_hien_tai else "Chưa chốt",
            "so_lan_nop": len(mc_list),
            "lan_nop_moi_nhat": latest_mc,
            "trang_thai_tien_do": trang_thai_tien_do,
            "trang_thai_badge": trang_thai_badge,
            "is_late": is_late,
            "co_nop_tre": co_nop_tre,
            "co_moc_qua_han_chua_nop": bool(moc_qua_han_chua_nop),
            "moc_qua_han_chua_nop": moc_qua_han_chua_nop,
            "co_minh_chung": bool(mc_list),
            "is_pending": is_pending,
            "noi_thuc_tap": getattr(hs, "thong_tin_noi_thuc_tap", None),
        })

    # 2. Áp dụng bộ lọc tìm kiếm
    filtered_items = []
    for item in all_items:
        sv = item["sinh_vien"]
        gv = item["giang_vien"]

        # Lọc từ khóa (Mã SV, họ tên SV, tên đề tài)
        if q:
            match_q = (
                q.lower() in sv.ma_sinh_vien.lower()
                or q.lower() in sv.nguoi_dung.ho_ten.lower()
                or q.lower() in item["de_tai"].lower()
            )
            if not match_q:
                continue

        # Lọc theo lớp
        if lop_filter and sv.lop != lop_filter:
            continue

        # Lọc theo GVHD
        if gv_filter and (not gv or str(gv.id) != gv_filter):
            continue

        # Lọc theo trạng thái nộp
        if status_filter == "da_nop" and not item["co_minh_chung"]:
            continue
        if status_filter == "tre_han" and not item["is_late"]:
            continue
        if status_filter == "chua_nop" and item["co_minh_chung"]:
            continue
        if status_filter == "cho_nhan_xet" and not item["is_pending"]:
            continue

        filtered_items.append(item)

    # 3. Tính tỷ lệ hoàn thành
    ty_le_da_nop = round((da_nop_count / tong_sv * 100), 1) if tong_sv > 0 else 0
    ty_le_tre_han = round((tre_han_count / tong_sv * 100), 1) if tong_sv > 0 else 0

    return {
        "current_dot": dot_obj,
        "danh_sach_tien_do": filtered_items,
        "kpi": {
            "tong_sv": tong_sv,
            "da_nop_count": da_nop_count,
            "tre_han_count": tre_han_count,
            "chua_nop_count": chua_nop_count,
            "ho_so_thieu_moc_qua_han_count": ho_so_thieu_moc_qua_han_count,
            "cho_nhan_xet_count": cho_nhan_xet_count,
            "ty_le_da_nop": ty_le_da_nop,
            "ty_le_tre_han": ty_le_tre_han,
        },
        "danh_sach_lop": sorted(list(classes_set)),
        "danh_sach_gv": sorted(list(lecturers_set), key=lambda x: x[1]),
        "mocs_tien_do": lay_mocs_tien_do_cua_dot(dot_obj),
        "q": q,
        "lop_filter": lop_filter,
        "gv_filter": gv_filter,
        "status_filter": status_filter,
    }
