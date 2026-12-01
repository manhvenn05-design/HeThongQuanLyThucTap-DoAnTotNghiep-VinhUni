"""Shared access checks for application roles and faculty-scoped dean access."""
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.utils import timezone

from accounts.selectors import get_nguoi_dung_for_user, get_user_roles
from core.constants import MaVaiTro


def require_dean_for_dot(user, dot_obj):
    """Require a current Trưởng khoa assignment for this exact faculty and return identity."""
    identity = get_nguoi_dung_for_user(user)
    if user.is_superuser:
        if not identity:
            raise PermissionDenied
        return identity
    if not identity:
        raise PermissionDenied

    today = timezone.localdate()
    has_scope = identity.phan_quyen_vai_tro.filter(
        vai_tro__ma_vai_tro=MaVaiTro.TRUONG_KHOA,
        khoa_id=dot_obj.khoa_id,
        hieu_luc_tu__lte=today,
    ).filter(
        Q(hieu_luc_den__isnull=True) | Q(hieu_luc_den__gte=today)
    ).exists()
    if not has_scope:
        raise PermissionDenied
    return identity


def require_user_access_to_dot(user, dot_obj):
    """Require a recognized account to have an actual relationship with a batch."""
    if user.is_superuser or "admin" in get_user_roles(user):
        return
    identity = get_nguoi_dung_for_user(user)
    if not identity:
        raise PermissionDenied

    roles = get_user_roles(user)
    if "dean" in roles:
        try:
            require_dean_for_dot(user, dot_obj)
            return
        except PermissionDenied:
            pass
    if "lecturer" in roles and dot_obj.cac_ho_so.filter(
        giang_vien_huong_dan__nguoi_dung=identity
    ).exists():
        return
    if "student" in roles and dot_obj.cac_ho_so.filter(
        sinh_vien__nguoi_dung=identity
    ).exists():
        return
    raise PermissionDenied


def require_lecturer_identity(user, lecturer):
    """Require a lecturer account to act only for its own lecturer record."""
    identity = get_nguoi_dung_for_user(user)
    if user.is_superuser:
        return identity
    if not identity or not get_user_roles(user).intersection({"lecturer"}):
        raise PermissionDenied
    if lecturer.nguoi_dung_id != identity.id:
        raise PermissionDenied
    return identity


def require_student_identity(user, student):
    """Require a student account to act only for its own student record."""
    identity = get_nguoi_dung_for_user(user)
    if user.is_superuser:
        return identity
    if not identity or "student" not in get_user_roles(user):
        raise PermissionDenied
    if student.nguoi_dung_id != identity.id:
        raise PermissionDenied
    return identity
