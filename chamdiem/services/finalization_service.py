"""UC25/UC26: calculate, validate, and permanently close dossier results."""
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone

from chamdiem.models import diem_thanh_phan, ket_qua_ho_so, phan_cong_cham
from core.constants import (
    DiemThanhPhanTrangThai,
    DotTrangThai,
    HoSoTrangThai,
    PhanCongChamLoai,
    ThanhPhanDiem,
)
from core.state import chuyen_trang_thai_dot, chuyen_trang_thai_ho_so
from dots.models import dot_trong_so
from hethong.models import nhat_ky_he_thong
from hoso.models import ho_so
from organization.models import giang_vien


class FinalizationValidationError(Exception):
    """Raised when a result cannot be calculated or archived safely."""


def _score_snapshot(dossier, weights):
    """Calculate weighted score and explain every missing assigned score."""
    missing = []
    components = []
    weighted_total = Decimal("0")

    for weight_row in weights:
        component = weight_row.thanh_phan
        expected = []
        if component in (ThanhPhanDiem.HUONG_DAN, ThanhPhanDiem.NOI_THUC_TAP):
            if dossier.giang_vien_huong_dan_id:
                expected = [dossier.giang_vien_huong_dan]
        elif component == ThanhPhanDiem.PHAN_BIEN:
            assignments = list(phan_cong_cham.objects.filter(
                ho_so=dossier, loai=PhanCongChamLoai.PHAN_BIEN,
            ).select_related("giang_vien__nguoi_dung"))
            if len(assignments) > 1:
                missing.append(f"{weight_row.get_thanh_phan_display()}: có nhiều phân công, cần rà soát")
                continue
            expected = [item.giang_vien for item in assignments if item.giang_vien_id]
        elif component == ThanhPhanDiem.HOI_DONG:
            council_ids = list(phan_cong_cham.objects.filter(
                ho_so=dossier, loai=PhanCongChamLoai.HOI_DONG,
                hoi_dong__dot_id=dossier.dot_id,
            ).values_list("hoi_dong_id", flat=True).distinct())
            if len(council_ids) > 1:
                missing.append(f"{weight_row.get_thanh_phan_display()}: có nhiều hội đồng được gán, cần rà soát")
                continue
            expected = list(giang_vien.objects.filter(
                cac_hoi_dong_tham_gia__hoi_dong_id__in=council_ids
            ).select_related("nguoi_dung").distinct())

        if not expected:
            missing.append(f"{weight_row.get_thanh_phan_display()}: chưa có người chấm được phân công")
            continue

        expected_ids = {lecturer.id for lecturer in expected}
        submitted = {
            row.nguoi_cham_id: row
            for row in diem_thanh_phan.objects.filter(
                ho_so=dossier,
                thanh_phan=component,
                nguoi_cham_id__in=expected_ids,
                trang_thai=DiemThanhPhanTrangThai.DA_GUI,
                diem__isnull=False,
            ).select_related("nguoi_cham__nguoi_dung")
        }
        absent = [
            lecturer for lecturer in expected
            if lecturer.id not in submitted
            or submitted[lecturer.id].diem < 0
            or submitted[lecturer.id].diem > 10
        ]
        if absent:
            invalid = [
                lecturer.nguoi_dung.ho_ten for lecturer in absent
                if lecturer.id in submitted
            ]
            pending = [
                lecturer.nguoi_dung.ho_ten for lecturer in absent
                if lecturer.id not in submitted
            ]
            component_name = weight_row.get_thanh_phan_display()
            if invalid:
                missing.append(
                    f"{component_name}: điểm ngoài thang 0–10 của {', '.join(invalid)}"
                )
            if pending:
                missing.append(f"{component_name}: chờ {', '.join(pending)}")
            continue

        average = sum(
            (submitted[lecturer.id].diem for lecturer in expected), Decimal("0")
        ) / Decimal(len(expected))
        weighted_total += average * weight_row.trong_so / Decimal("100")
        components.append({
            "thanh_phan": component,
            "ten_thanh_phan": weight_row.get_thanh_phan_display(),
            "diem": str(average.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "trong_so": str(weight_row.trong_so),
            "nguoi_cham": [lecturer.nguoi_dung.ho_ten for lecturer in expected],
            "nhan_xet": [
                {
                    "nguoi_cham": lecturer.nguoi_dung.ho_ten,
                    "noi_dung": submitted[lecturer.id].nhan_xet or "",
                }
                for lecturer in expected
            ],
        })

    return {
        "diem_cuoi": weighted_total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "trong_so_su_dung": {"thanh_phan": components},
        "thanh_phan": components,
        "thieu": missing,
    }


def danh_gia_ket_qua_ho_so(dossier):
    """Return a non-mutating score preview or the reasons it cannot be closed."""
    configured_weights = list(dot_trong_so.objects.filter(
        dot_id=dossier.dot_id,
    ).order_by("id"))
    weights = [item for item in configured_weights if item.trong_so > 0]
    errors = []
    if dossier.trang_thai != HoSoTrangThai.CHO_PHAN_BIEN:
        errors.append("Hồ sơ chưa đến bước tổng hợp điểm.")
    if any(item.trong_so < 0 for item in configured_weights):
        errors.append("Cấu hình trọng số có giá trị âm; cần chỉnh lại trước khi tổng hợp.")
    if not weights:
        errors.append("Đợt chưa cấu hình thành phần điểm có trọng số dương.")
    elif sum((item.trong_so for item in weights), Decimal("0")) != Decimal("100"):
        errors.append("Tổng trọng số thành phần điểm phải bằng 100%.")

    result = _score_snapshot(dossier, weights) if weights else {
        "diem_cuoi": None, "trong_so_su_dung": {"thanh_phan": []},
        "thanh_phan": [], "thieu": [],
    }
    errors.extend(result["thieu"])
    # A partial weighted sum is not a final score. In particular, do not expose
    # a plausible-looking number when weights are invalid or a grader is missing.
    final_score = result["diem_cuoi"] if not errors else None
    return {
        **result,
        "diem_cuoi": final_score,
        "errors": errors,
        "du_dieu_kien": not errors,
    }


@transaction.atomic
def chot_ket_qua_hang_loat(*, dot_obj, ho_so_ids, nguoi_chot, ip_address=None):
    """Archive a selected set atomically; no row is closed unless every row passes."""
    if dot_obj.trang_thai != DotTrangThai.CHAM_DIEM:
        raise FinalizationValidationError("Đợt chưa ở giai đoạn chấm điểm.")
    ids = list(dict.fromkeys(ho_so_ids))
    if not ids:
        raise FinalizationValidationError("Chọn ít nhất một hồ sơ đủ điều kiện để chốt.")

    dossiers = list(ho_so.objects.select_for_update().select_related(
        "dot", "sinh_vien__nguoi_dung", "giang_vien_huong_dan__nguoi_dung",
    ).filter(id__in=ids, dot=dot_obj).order_by("id"))
    if len(dossiers) != len(ids):
        raise FinalizationValidationError("Có hồ sơ không thuộc đợt đang chọn.")

    previews = [(dossier, danh_gia_ket_qua_ho_so(dossier)) for dossier in dossiers]
    failed = [
        f"{dossier.sinh_vien.ma_sinh_vien}: {'; '.join(preview['errors'])}"
        for dossier, preview in previews if not preview["du_dieu_kien"]
    ]
    if failed:
        raise FinalizationValidationError("Chưa thể chốt: " + " | ".join(failed))

    archived = []
    for dossier, preview in previews:
        if ket_qua_ho_so.objects.filter(ho_so=dossier).exists():
            raise FinalizationValidationError(
                f"Hồ sơ {dossier.sinh_vien.ma_sinh_vien} đã có kết quả lưu trữ."
            )
        result = ket_qua_ho_so.objects.create(
            ho_so=dossier,
            diem_cuoi=preview["diem_cuoi"],
            trong_so_su_dung=preview["trong_so_su_dung"],
            ngay_chot=timezone.now(),
            nguoi_chot=nguoi_chot,
            da_luu_tru=True,
        )
        chuyen_trang_thai_ho_so(
            dossier, HoSoTrangThai.HOAN_TAT, nguoi_chot,
            ly_do="Trưởng khoa đã tổng hợp và lưu kết quả hồ sơ.",
            ip_address=ip_address,
        )
        nhat_ky_he_thong.objects.create(
            nguoi_thuc_hien=nguoi_chot,
            hanh_dong="CHOT_KET_QUA_HO_SO",
            doi_tuong_loai="ket_qua_ho_so",
            doi_tuong_id=result.id,
            mo_ta=f"Lưu kết quả hồ sơ sinh viên {dossier.sinh_vien.ma_sinh_vien}.",
            dia_chi_ip=ip_address,
            thoi_gian=timezone.now(),
        )
        archived.append(result)

    if not ho_so.objects.filter(dot=dot_obj).exclude(
        trang_thai=HoSoTrangThai.HOAN_TAT
    ).exists():
        chuyen_trang_thai_dot(
            dot_obj, DotTrangThai.HOAN_TAT, nguoi_chot,
            ly_do="Toàn bộ hồ sơ trong đợt đã có kết quả được lưu.",
            ip_address=ip_address,
        )
    return archived
