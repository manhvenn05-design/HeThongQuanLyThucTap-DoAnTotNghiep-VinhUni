"""
Tầng Selectors cho app accounts.
Chứa các hàm truy vấn thông tin người dùng và phân quyền vai trò.
"""
from typing import Optional
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone
from accounts.models import nguoi_dung, vai_tro, nguoi_dung_vai_tro
from core.constants import MaVaiTro, LoaiNguoiDung, NguoiDungTrangThai


def get_nguoi_dung_by_identifier(identifier: str) -> Optional[nguoi_dung]:
    """Tìm bản ghi người dùng theo mã định danh cổng hoặc email."""
    nd = nguoi_dung.objects.filter(ma_dinh_danh_cong__iexact=identifier).first()
    if not nd:
        nd = nguoi_dung.objects.filter(email__iexact=identifier).first()
    return nd


def get_django_user_by_identifier(identifier: str) -> Optional[User]:
    """Tìm Django auth User từ username, mã định danh cổng hoặc email."""
    user = User.objects.filter(username__iexact=identifier).first()
    if not user:
        nd = get_nguoi_dung_by_identifier(identifier)
        if nd:
            user = User.objects.filter(username__in=[identifier.lower(), nd.email]).first()
    return user


def get_nguoi_dung_for_user(user: User) -> Optional[nguoi_dung]:
    """Resolve an authenticated Django account to its active business identity."""
    if not user or not user.is_authenticated:
        return None
    nd = get_nguoi_dung_by_identifier(user.username)
    if not nd and user.email:
        nd = get_nguoi_dung_by_identifier(user.email)
    if nd and nd.trang_thai != NguoiDungTrangThai.HOAT_DONG:
        return None
    return nd


def get_user_roles(user: User) -> set[str]:
    """Return only roles supported by an active identity and current assignments."""
    if not user or not user.is_authenticated:
        return set()
    if user.is_superuser:
        return {"admin", "dean", "lecturer", "student"}

    nd = get_nguoi_dung_for_user(user)
    if not nd:
        return {"admin"} if user.is_staff else set()

    today = timezone.localdate()
    role_codes = set(
        nd.phan_quyen_vai_tro.filter(hieu_luc_tu__lte=today)
        .filter(Q(hieu_luc_den__isnull=True) | Q(hieu_luc_den__gte=today))
        .values_list("vai_tro__ma_vai_tro", flat=True)
    )
    roles = set()
    if MaVaiTro.TRUONG_KHOA in role_codes:
        roles.add("dean")
    if MaVaiTro.GIANG_VIEN in role_codes or nd.loai_nguoi_dung == LoaiNguoiDung.GIANG_VIEN:
        roles.add("lecturer")
    if nd.loai_nguoi_dung == LoaiNguoiDung.SINH_VIEN:
        roles.add("student")
    if MaVaiTro.QUAN_TRI in role_codes or nd.loai_nguoi_dung == LoaiNguoiDung.QUAN_TRI:
        roles.add("admin")
    if user.is_staff:
        roles.add("admin")
    return roles


def get_user_role(user: User) -> Optional[str]:
    """
    Xác định vai trò nghiệp vụ chính của người dùng ('dean' | 'lecturer' | 'student').
    """
    roles = get_user_roles(user)
    for role in ("admin", "dean", "lecturer", "student"):
        if role in roles:
            return role
    return None


def lay_danh_sach_nguoi_dung_quan_tri(*, tu_khoa="", trang_thai=""):
    """Return searchable identities and role assignments for UC28 administration."""
    queryset = nguoi_dung.objects.all().prefetch_related(
        "phan_quyen_vai_tro__vai_tro", "phan_quyen_vai_tro__khoa",
    )
    if tu_khoa:
        queryset = queryset.filter(
            Q(ma_dinh_danh_cong__icontains=tu_khoa)
            | Q(ho_ten__icontains=tu_khoa)
            | Q(email__icontains=tu_khoa)
        )
    if trang_thai in NguoiDungTrangThai.values:
        queryset = queryset.filter(trang_thai=trang_thai)
    return queryset.order_by("ho_ten", "id")
