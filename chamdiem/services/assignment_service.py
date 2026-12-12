"""Dean assignment rules for reviewer and council scoring (UC22)."""
from django.db import transaction
from django.utils import timezone

from chamdiem.models import hoi_dong, phan_cong_cham, thanh_vien_hoi_dong
from core.constants import DotTrangThai, HoSoTrangThai, PhanCongChamLoai
from hethong.models import nhat_ky_he_thong, thong_bao
from hoso.models import ho_so
from organization.models import giang_vien


class AssignmentValidationError(Exception):
    """Raised when a dean assignment is outside the batch or business rules."""


def _eligible_dossiers(dot_obj, dossier_ids):
    ids = list(dict.fromkeys(dossier_ids))
    if not ids:
        raise AssignmentValidationError("Chọn ít nhất một hồ sơ cần phân công.")
    dossiers = list(ho_so.objects.select_for_update().select_related(
        "sinh_vien__nguoi_dung", "giang_vien_huong_dan__nguoi_dung"
    ).filter(id__in=ids, dot=dot_obj, trang_thai=HoSoTrangThai.CHO_PHAN_BIEN))
    if len(dossiers) != len(ids):
        raise AssignmentValidationError("Có hồ sơ không thuộc đợt này hoặc chưa đến giai đoạn phân công chấm.")
    return dossiers


def _log_assignment(actor, action, object_type, object_id, description, ip_address):
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=actor, hanh_dong=action,
        doi_tuong_loai=object_type, doi_tuong_id=object_id,
        mo_ta=description, dia_chi_ip=ip_address, thoi_gian=timezone.now(),
    )


@transaction.atomic
def phan_cong_phan_bien(*, dot_obj, ho_so_ids, giang_vien_obj, nguoi_phan_cong, ip_address=None):
    if dot_obj.trang_thai != DotTrangThai.CHAM_DIEM:
        raise AssignmentValidationError("Đợt chưa mở giai đoạn chấm điểm.")
    if giang_vien_obj.khoa_id != dot_obj.khoa_id:
        raise AssignmentValidationError("Giảng viên phản biện phải thuộc cùng khoa với đợt.")
    dossiers = _eligible_dossiers(dot_obj, ho_so_ids)
    for dossier in dossiers:
        if dossier.giang_vien_huong_dan_id == giang_vien_obj.id:
            raise AssignmentValidationError("Giảng viên phản biện không được trùng với GVHD của hồ sơ.")
        # Một hồ sơ có thể vừa có phản biện vừa có hội đồng khi cả hai thành phần có trọng số;
        # chỉ chặn phân công trùng cùng loại.
        if phan_cong_cham.objects.filter(ho_so=dossier, loai=PhanCongChamLoai.PHAN_BIEN).exists():
            raise AssignmentValidationError("Hồ sơ đã có giảng viên phản biện; cần rà soát trước khi thay đổi.")
    assignments = []
    for dossier in dossiers:
        assignment = phan_cong_cham.objects.create(
            ho_so=dossier, loai=PhanCongChamLoai.PHAN_BIEN,
            giang_vien=giang_vien_obj, nguoi_phan_cong=nguoi_phan_cong,
        )
        assignments.append(assignment)
        thong_bao.objects.create(
            nguoi_nhan=giang_vien_obj.nguoi_dung, loai="PHAN_CONG_CHAM",
            tieu_de="Bạn được phân công phản biện hồ sơ sinh viên",
            noi_dung=f"Bạn được phân công phản biện hồ sơ của sinh viên {dossier.sinh_vien.ma_sinh_vien} trong đợt {dot_obj.ten_dot}.",
            duong_dan_dieu_huong="/giangvien/?tab=phanbien",
        )
        _log_assignment(nguoi_phan_cong, "PHAN_CONG_PHAN_BIEN", "phan_cong_cham", assignment.id,
                        f"Phân công giảng viên phản biện cho hồ sơ #{dossier.id}.", ip_address)
    return assignments


@transaction.atomic
def tao_hoi_dong_va_phan_cong(*, dot_obj, ten_hoi_dong, thoi_gian_bao_ve, dia_diem,
                              giang_vien_ids, ho_so_ids, nguoi_phan_cong, ip_address=None):
    if dot_obj.trang_thai != DotTrangThai.CHAM_DIEM:
        raise AssignmentValidationError("Đợt chưa mở giai đoạn chấm điểm.")
    name = (ten_hoi_dong or "").strip()
    location = (dia_diem or "").strip()
    if not name or len(name) > 150 or not thoi_gian_bao_ve:
        raise AssignmentValidationError("Cần nhập tên hội đồng và thời gian bảo vệ hợp lệ.")
    if len(location) > 200:
        raise AssignmentValidationError("Địa điểm không được dài quá 200 ký tự.")
    member_ids = list(dict.fromkeys(giang_vien_ids))
    if not member_ids:
        raise AssignmentValidationError("Chọn ít nhất một thành viên hội đồng.")
    members = list(giang_vien.objects.select_related("nguoi_dung").filter(
        id__in=member_ids, khoa_id=dot_obj.khoa_id
    ))
    if len(members) != len(member_ids):
        raise AssignmentValidationError("Mọi thành viên hội đồng phải là giảng viên thuộc khoa của đợt.")
    dossiers = _eligible_dossiers(dot_obj, ho_so_ids)
    if any(
        phan_cong_cham.objects.filter(ho_so=dossier, loai=PhanCongChamLoai.HOI_DONG).exists()
        for dossier in dossiers
    ):
        raise AssignmentValidationError("Có hồ sơ đã được phân công hội đồng; cần rà soát trước khi thay đổi.")

    council = hoi_dong.objects.create(
        dot=dot_obj, ten_hoi_dong=name,
        thoi_gian_bao_ve=thoi_gian_bao_ve, dia_diem=location or None,
    )
    thanh_vien_hoi_dong.objects.bulk_create([
        thanh_vien_hoi_dong(hoi_dong=council, giang_vien=member)
        for member in members
    ])
    assignments = []
    for dossier in dossiers:
        assignment = phan_cong_cham.objects.create(
            ho_so=dossier, loai=PhanCongChamLoai.HOI_DONG,
            hoi_dong=council, nguoi_phan_cong=nguoi_phan_cong,
        )
        assignments.append(assignment)
    for member in members:
        thong_bao.objects.create(
            nguoi_nhan=member.nguoi_dung, loai="PHAN_CONG_CHAM",
            tieu_de=f"Bạn là thành viên {council.ten_hoi_dong}",
            noi_dung=f"Hội đồng bảo vệ diễn ra lúc {timezone.localtime(thoi_gian_bao_ve).strftime('%H:%M %d/%m/%Y')} tại {location or 'chưa cập nhật địa điểm'}.",
            duong_dan_dieu_huong="/giangvien/?tab=hoidong",
        )
    _log_assignment(nguoi_phan_cong, "TAO_HOI_DONG", "hoi_dong", council.id,
                    f"Tạo hội đồng và phân công {len(assignments)} hồ sơ trong đợt {dot_obj.ma_dot}.", ip_address)
    return council, assignments
