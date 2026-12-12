"""Transactional organization catalog administration services (UC29)."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from hethong.models import nhat_ky_he_thong
from organization.models import bo_mon, khoa


class OrganizationAdministrationError(ValueError):
    """Raised for invalid catalog changes or unsafe deactivation."""


def _write_catalog_audit(actor, action, object_type, object_id, description, ip_address):
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=actor,
        hanh_dong=action,
        doi_tuong_loai=object_type,
        doi_tuong_id=object_id,
        mo_ta=description,
        dia_chi_ip=ip_address,
        thoi_gian=timezone.now(),
    )


@transaction.atomic
def luu_khoa(*, ma_khoa, ten_khoa, khoa_id=None, actor=None, ip_address=None):
    """Create or edit a faculty; no delete operation is exposed."""
    item = khoa.objects.select_for_update().get(pk=khoa_id) if khoa_id else khoa()
    item.ma_khoa = (ma_khoa or "").strip().upper()
    item.ten_khoa = (ten_khoa or "").strip()
    duplicates = khoa.objects.filter(ma_khoa__iexact=item.ma_khoa)
    if item.pk:
        duplicates = duplicates.exclude(pk=item.pk)
    if duplicates.exists():
        raise OrganizationAdministrationError("Mã khoa đã được sử dụng.")
    try:
        item.full_clean()
        item.save()
    except ValidationError as exc:
        raise OrganizationAdministrationError("Mã hoặc tên khoa không hợp lệ, hoặc đã bị trùng.") from exc
    action = "CAP_NHAT_KHOA" if khoa_id else "TAO_KHOA"
    _write_catalog_audit(
        actor, action, "khoa", item.id,
        f"{ 'Cập nhật' if khoa_id else 'Tạo' } danh mục khoa {item.ma_khoa}.", ip_address,
    )
    return item


@transaction.atomic
def doi_trang_thai_khoa(*, khoa_id, dang_hoat_dong, actor=None, ip_address=None):
    item = khoa.objects.select_for_update().get(pk=khoa_id)
    if dang_hoat_dong and not item.dang_hoat_dong:
        # Re-activation is allowed; active faculty is required for new departments/roles.
        item.dang_hoat_dong = True
    elif not dang_hoat_dong and item.dang_hoat_dong:
        if item.cac_bo_mon.filter(dang_hoat_dong=True).exists():
            raise OrganizationAdministrationError(
                "Hãy ngừng hoạt động các bộ môn trực thuộc trước khi ngừng khoa."
            )
        item.dang_hoat_dong = False
    else:
        return item
    item.save(update_fields=["dang_hoat_dong"])
    action = "MO_HOAT_DONG_KHOA" if dang_hoat_dong else "NGUNG_HOAT_DONG_KHOA"
    _write_catalog_audit(
        actor, action, "khoa", item.id,
        f"Cập nhật trạng thái danh mục khoa {item.ma_khoa}.", ip_address,
    )
    return item


@transaction.atomic
def luu_bo_mon(*, khoa_id, ma_bo_mon, ten_bo_mon, bo_mon_id=None, actor=None, ip_address=None):
    item = bo_mon.objects.select_for_update().get(pk=bo_mon_id) if bo_mon_id else bo_mon()
    try:
        faculty = khoa.objects.get(pk=khoa_id)
    except khoa.DoesNotExist as exc:
        raise OrganizationAdministrationError("Không tìm thấy khoa chủ quản.") from exc
    if not faculty.dang_hoat_dong and (not bo_mon_id or item.khoa_id != faculty.id):
        raise OrganizationAdministrationError("Không thể tạo hoặc chuyển bộ môn sang khoa đã ngừng hoạt động.")
    item.khoa = faculty
    item.ma_bo_mon = (ma_bo_mon or "").strip().upper()
    item.ten_bo_mon = (ten_bo_mon or "").strip()
    duplicates = bo_mon.objects.filter(khoa=faculty, ma_bo_mon__iexact=item.ma_bo_mon)
    if item.pk:
        duplicates = duplicates.exclude(pk=item.pk)
    if duplicates.exists():
        raise OrganizationAdministrationError("Mã bộ môn đã được sử dụng trong khoa này.")
    try:
        item.full_clean()
        item.save()
    except ValidationError as exc:
        raise OrganizationAdministrationError("Mã hoặc tên bộ môn không hợp lệ, hoặc đã bị trùng.") from exc
    action = "CAP_NHAT_BO_MON" if bo_mon_id else "TAO_BO_MON"
    _write_catalog_audit(
        actor, action, "bo_mon", item.id,
        f"{ 'Cập nhật' if bo_mon_id else 'Tạo' } danh mục bộ môn {item.ma_bo_mon}.", ip_address,
    )
    return item


@transaction.atomic
def doi_trang_thai_bo_mon(*, bo_mon_id, dang_hoat_dong, actor=None, ip_address=None):
    item = bo_mon.objects.select_for_update().select_related("khoa").get(pk=bo_mon_id)
    if dang_hoat_dong and not item.khoa.dang_hoat_dong:
        raise OrganizationAdministrationError("Không thể kích hoạt bộ môn thuộc khoa đã ngừng hoạt động.")
    if item.dang_hoat_dong == dang_hoat_dong:
        return item
    item.dang_hoat_dong = dang_hoat_dong
    item.save(update_fields=["dang_hoat_dong"])
    action = "MO_HOAT_DONG_BO_MON" if dang_hoat_dong else "NGUNG_HOAT_DONG_BO_MON"
    _write_catalog_audit(
        actor, action, "bo_mon", item.id,
        f"Cập nhật trạng thái danh mục bộ môn {item.ma_bo_mon}.", ip_address,
    )
    return item
