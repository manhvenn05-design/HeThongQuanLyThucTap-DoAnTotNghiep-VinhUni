"""Read-only selectors for Sprint 5 scoring and student report pages."""
from django.db.models import Q
from django.utils import timezone

from chamdiem.models import diem_thanh_phan, hoi_dong, phan_cong_cham, xac_minh_noi_thuc_tap
from core.constants import (
    DiemThanhPhanTrangThai, DotTrangThai, HoSoTrangThai, LoaiMocThoiGian,
    MinhChungLoai, ThanhPhanDiem,
)
from dots.models import dot_moc_thoi_gian
from hoso.models import ho_so
from organization.models import giang_vien
from thuchien.models import minh_chung


def lay_du_lieu_bao_cao_cuoi(ho_so_obj):
    """Return the configured final-report milestone and the dossier's real submission."""
    if not ho_so_obj:
        return {
            "moc_bao_cao_cuoi": None,
            "bao_cao_cuoi": None,
            "co_the_nop_bao_cao_cuoi": False,
        }

    moc = dot_moc_thoi_gian.objects.filter(
        dot_id=ho_so_obj.dot_id,
        loai_moc=LoaiMocThoiGian.NOP_BAO_CAO,
    ).order_by("thu_tu", "id").first()
    bao_cao = minh_chung.objects.filter(
        ho_so=ho_so_obj,
        loai=MinhChungLoai.BAO_CAO_CUOI,
    ).prefetch_related("cac_tep_dinh_kem").order_by("-ngay_nop", "-id").first()

    is_open = bool(moc and (not moc.ngay_mo or timezone.now() >= moc.ngay_mo))
    return {
        "moc_bao_cao_cuoi": moc,
        "bao_cao_cuoi": bao_cao,
        "co_the_nop_bao_cao_cuoi": bool(
            is_open
            and not bao_cao
            and ho_so_obj.trang_thai == HoSoTrangThai.DANG_THUC_HIEN
            and ho_so_obj.dot.trang_thai == DotTrangThai.THUC_HIEN
        ),
    }


def lay_cac_phieu_cham_cua_giang_vien(giang_vien_obj):
    """Return only dossiers and score components assigned to this lecturer."""
    dossiers = ho_so.objects.filter(
        Q(giang_vien_huong_dan=giang_vien_obj, trang_thai=HoSoTrangThai.CHAM_HUONG_DAN)
        | Q(cac_phan_cong_cham__giang_vien=giang_vien_obj, trang_thai=HoSoTrangThai.CHO_PHAN_BIEN)
        | Q(cac_phan_cong_cham__hoi_dong__danh_sach_thanh_vien__giang_vien=giang_vien_obj,
            trang_thai=HoSoTrangThai.CHO_PHAN_BIEN)
    ).select_related("dot", "sinh_vien__nguoi_dung", "giang_vien_huong_dan__nguoi_dung").distinct()

    rows = []
    for dossier in dossiers:
        components = []
        if dossier.trang_thai == HoSoTrangThai.CHAM_HUONG_DAN and dossier.giang_vien_huong_dan_id == giang_vien_obj.id:
            components.append(ThanhPhanDiem.HUONG_DAN)
            if dossier.dot.loai == "THUC_TAP":
                components.append(ThanhPhanDiem.NOI_THUC_TAP)
        else:
            if phan_cong_cham.objects.filter(ho_so=dossier, loai="PHAN_BIEN", giang_vien=giang_vien_obj).exists():
                components.append(ThanhPhanDiem.PHAN_BIEN)
            if phan_cong_cham.objects.filter(
                ho_so=dossier, loai="HOI_DONG",
                hoi_dong__danh_sach_thanh_vien__giang_vien=giang_vien_obj,
            ).exists():
                components.append(ThanhPhanDiem.HOI_DONG)
        for component in components:
            score = diem_thanh_phan.objects.filter(
                ho_so=dossier, thanh_phan=component, nguoi_cham=giang_vien_obj
            ).first()
            council_assignment = None
            if component == ThanhPhanDiem.HOI_DONG:
                council_assignment = phan_cong_cham.objects.filter(
                    ho_so=dossier, loai="HOI_DONG",
                    hoi_dong__danh_sach_thanh_vien__giang_vien=giang_vien_obj,
                ).select_related("hoi_dong").first()
            rows.append({"ho_so": dossier, "thanh_phan": component,
                         "ten_thanh_phan": dict(ThanhPhanDiem.choices)[component],
                         "diem_obj": score,
                         "da_gui": bool(score and score.trang_thai == DiemThanhPhanTrangThai.DA_GUI),
                         "hoi_dong": council_assignment.hoi_dong if council_assignment else None,
                         "xac_minh": xac_minh_noi_thuc_tap.objects.filter(ho_so=dossier).first()
                         if component == ThanhPhanDiem.NOI_THUC_TAP else None})
    return rows


def lay_du_lieu_phan_cong(dot_obj):
    """Return only actual unassigned dossiers, faculty lecturers, and existing councils."""
    eligible = ho_so.objects.filter(
        dot=dot_obj, trang_thai=HoSoTrangThai.CHO_PHAN_BIEN,
    ).select_related("sinh_vien__nguoi_dung", "giang_vien_huong_dan__nguoi_dung", "de_tai_hien_tai")
    assigned_ids = phan_cong_cham.objects.filter(ho_so__dot=dot_obj).values_list("ho_so_id", flat=True)
    unassigned = list(eligible.exclude(id__in=assigned_ids).order_by("sinh_vien__ma_sinh_vien"))
    lecturers = list(giang_vien.objects.filter(khoa_id=dot_obj.khoa_id).select_related("nguoi_dung").order_by("nguoi_dung__ho_ten"))
    councils = hoi_dong.objects.filter(dot=dot_obj).prefetch_related(
        "danh_sach_thanh_vien__giang_vien__nguoi_dung", "danh_sach_ho_so_bao_ve__ho_so__sinh_vien"
    ).order_by("thoi_gian_bao_ve", "ten_hoi_dong")
    return {
        "ho_so_chua_phan_cong": unassigned,
        "giang_vien_cung_khoa": lecturers,
        "danh_sach_hoi_dong_that": councils,
        "dot_dang_mo_cham": dot_obj.trang_thai == DotTrangThai.CHAM_DIEM,
    }
