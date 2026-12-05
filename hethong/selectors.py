"""Permission-scoped read models for Sprint 6 score closeout and results."""
from chamdiem.models import ket_qua_ho_so
from chamdiem.services.finalization_service import danh_gia_ket_qua_ho_so
from accounts.selectors import get_nguoi_dung_for_user
from core.constants import HoSoTrangThai
from hoso.models import ho_so


def lay_du_lieu_tong_hop_dot(dot_obj):
    """Build the dean's score matrix from actual dossiers and persisted results."""
    dossiers = ho_so.objects.filter(dot=dot_obj).select_related(
        "sinh_vien__nguoi_dung", "giang_vien_huong_dan__nguoi_dung", "de_tai_hien_tai",
    ).prefetch_related("cac_diem_thanh_phan__nguoi_cham__nguoi_dung").order_by(
        "sinh_vien__ma_sinh_vien"
    )
    rows = []
    for index, dossier in enumerate(dossiers, start=1):
        saved = ket_qua_ho_so.objects.filter(ho_so=dossier).first()
        if saved:
            components = saved.trong_so_su_dung.get("thanh_phan", [])
            preview = {
                "du_dieu_kien": True,
                "diem_cuoi": saved.diem_cuoi,
                "thanh_phan": components,
                "errors": [],
            }
        else:
            preview = danh_gia_ket_qua_ho_so(dossier)
        rows.append({
            "stt": index,
            "ho_so": dossier,
            "sinh_vien": dossier.sinh_vien,
            "ket_qua": saved,
            "thanh_phan": preview["thanh_phan"],
            "diem_cuoi": preview["diem_cuoi"],
            "loi_chua_du": preview["errors"],
            "du_dieu_kien": bool(
                not saved
                and dossier.trang_thai == HoSoTrangThai.CHO_PHAN_BIEN
                and preview["du_dieu_kien"]
            ),
            "da_chot": bool(saved),
        })

    total = len(rows)
    eligible = sum(row["du_dieu_kien"] for row in rows)
    archived = sum(row["da_chot"] for row in rows)
    return {
        "danh_sach_ket_qua": rows,
        "kpi": {
            "tong_ho_so": total,
            "du_dieu_kien": eligible,
            "da_luu": archived,
            "can_hoan_thien": total - eligible - archived,
        },
    }


def lay_ket_qua_sinh_vien(user, ho_so_obj):
    """Expose only the logged-in student's already finalized result."""
    identity = get_nguoi_dung_for_user(user)
    if (
        not identity
        or not ho_so_obj
        or ho_so_obj.sinh_vien.nguoi_dung_id != identity.id
        or ho_so_obj.trang_thai != HoSoTrangThai.HOAN_TAT
    ):
        return None
    result = ket_qua_ho_so.objects.filter(
        ho_so_id=ho_so_obj.id,
        ho_so__sinh_vien__nguoi_dung_id=identity.id,
        ho_so__trang_thai=HoSoTrangThai.HOAN_TAT,
        da_luu_tru=True,
    ).first()
    if not result:
        return None
    return {
        "diem_cuoi": result.diem_cuoi,
        "ngay_chot": result.ngay_chot,
        "thanh_phan": result.trong_so_su_dung.get("thanh_phan", []),
    }
