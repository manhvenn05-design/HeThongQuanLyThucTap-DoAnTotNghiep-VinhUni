"""Transactional UC28 account and role administration services."""
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import nguoi_dung, nguoi_dung_vai_tro, vai_tro
from accounts.selectors import get_django_user_by_identifier
from core.constants import LoaiNguoiDung, MaVaiTro, NguoiDungTrangThai
from hethong.models import nhat_ky_he_thong
from organization.models import khoa


class AccountAdministrationError(ValueError):
    """Raised when an account/role change violates UC28 safety rules."""


ROLE_LABELS = dict(MaVaiTro.choices)


def _write_account_audit(actor, action, identity, description, ip_address):
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=actor,
        hanh_dong=action,
        doi_tuong_loai="nguoi_dung",
        doi_tuong_id=identity.id,
        mo_ta=description,
        dia_chi_ip=ip_address,
        thoi_gian=timezone.now(),
    )


@transaction.atomic
def tao_tai_khoan_quan_tri(
    *, ma_dinh_danh_cong, ho_ten, email, loai_nguoi_dung, actor=None, ip_address=None,
):
    """Create a pending identity and an unusable-password auth record, never a default password."""
    identifier = (ma_dinh_danh_cong or "").strip()
    name = (ho_ten or "").strip()
    email_value = (email or "").strip() or None
    if not identifier or len(identifier) > 50 or not name or len(name) > 150:
        raise AccountAdministrationError("Mã định danh hoặc họ tên không hợp lệ.")
    if loai_nguoi_dung not in LoaiNguoiDung.values:
        raise AccountAdministrationError("Nhóm người dùng không hợp lệ.")
    if nguoi_dung.objects.filter(ma_dinh_danh_cong__iexact=identifier).exists():
        raise AccountAdministrationError("Mã định danh này đã tồn tại.")
    if User.objects.filter(username__iexact=identifier).exists():
        raise AccountAdministrationError("Tên đăng nhập này đã được sử dụng.")
    if email_value and nguoi_dung.objects.filter(email__iexact=email_value).exists():
        raise AccountAdministrationError("Email này đã gắn với một danh tính khác.")
    if email_value and User.objects.filter(email__iexact=email_value).exists():
        raise AccountAdministrationError("Email này đã được sử dụng cho tài khoản đăng nhập.")

    identity = nguoi_dung(
        ma_dinh_danh_cong=identifier,
        ho_ten=name,
        email=email_value,
        loai_nguoi_dung=loai_nguoi_dung,
        trang_thai=NguoiDungTrangThai.CHUA_KICH_HOAT,
    )
    try:
        identity.full_clean()
    except ValidationError as exc:
        raise AccountAdministrationError("Thông tin tài khoản không hợp lệ.") from exc
    identity.save()
    auth_user = User(username=identifier, email=email_value or "", is_active=False)
    auth_user.set_unusable_password()
    try:
        auth_user.full_clean()
        auth_user.save()
    except ValidationError as exc:
        raise AccountAdministrationError("Tên đăng nhập hoặc email không hợp lệ.") from exc
    _write_account_audit(
        actor, "TAO_DANH_TINH_NGUOI_DUNG", identity,
        f"Tạo danh tính {identifier}; tài khoản đang chờ cấp quyền sử dụng.", ip_address,
    )
    return identity


def _active_admin_auth_user_ids(excluding_identity_id=None, excluding_user_id=None):
    today = timezone.localdate()
    identity_query = nguoi_dung.objects.filter(
        trang_thai=NguoiDungTrangThai.HOAT_DONG,
        phan_quyen_vai_tro__vai_tro__ma_vai_tro=MaVaiTro.QUAN_TRI,
        phan_quyen_vai_tro__hieu_luc_tu__lte=today,
    ).filter(
        Q(phan_quyen_vai_tro__hieu_luc_den__isnull=True)
        | Q(phan_quyen_vai_tro__hieu_luc_den__gte=today)
    )
    if excluding_identity_id:
        identity_query = identity_query.exclude(id=excluding_identity_id)
    identifiers = list(identity_query.values_list("ma_dinh_danh_cong", flat=True).distinct())
    active_admins = User.objects.filter(is_active=True).filter(
        Q(is_superuser=True) | Q(is_staff=True) | Q(username__in=identifiers)
    )
    if excluding_user_id:
        active_admins = active_admins.exclude(id=excluding_user_id)
    return set(active_admins.values_list("id", flat=True))


@transaction.atomic
def cap_nhat_trang_thai_tai_khoan(
    *, nguoi_dung_obj, trang_thai_moi, actor_user=None, actor=None, ip_address=None,
):
    """Keep the business identity and Django authentication switch in sync."""
    if trang_thai_moi not in NguoiDungTrangThai.values:
        raise AccountAdministrationError("Trạng thái tài khoản không hợp lệ.")
    linked_user = get_django_user_by_identifier(nguoi_dung_obj.ma_dinh_danh_cong)
    if actor_user:
        self_match = linked_user and actor_user.id == linked_user.id
        if self_match and trang_thai_moi != NguoiDungTrangThai.HOAT_DONG:
            raise AccountAdministrationError("Bạn không thể tự khóa tài khoản quản trị đang sử dụng.")

    if trang_thai_moi != NguoiDungTrangThai.HOAT_DONG:
        if linked_user and linked_user.is_superuser:
            raise AccountAdministrationError("Không thể khóa tài khoản quản trị hệ thống cấp cao tại đây.")
        if nguoi_dung_obj.trang_thai == NguoiDungTrangThai.HOAT_DONG and (
            nguoi_dung_obj.phan_quyen_vai_tro.filter(
                vai_tro__ma_vai_tro=MaVaiTro.QUAN_TRI,
                hieu_luc_tu__lte=timezone.localdate(),
            ).filter(
                Q(hieu_luc_den__isnull=True)
                | Q(hieu_luc_den__gte=timezone.localdate())
            ).exists()
        ) and len(_active_admin_auth_user_ids(nguoi_dung_obj.id, linked_user.id if linked_user else None)) == 0:
            raise AccountAdministrationError("Không thể khóa quản trị viên cuối cùng đang hoạt động.")

    old_status = nguoi_dung_obj.trang_thai
    if old_status == trang_thai_moi:
        return nguoi_dung_obj
    nguoi_dung_obj.trang_thai = trang_thai_moi
    nguoi_dung_obj.save(update_fields=["trang_thai"])
    linked_user = User.objects.filter(username__iexact=nguoi_dung_obj.ma_dinh_danh_cong).first()
    # Không khóa superuser tại đây, nhưng phải mở lại được khi superuser bị khóa do nhập sai mật khẩu.
    if linked_user and (not linked_user.is_superuser or trang_thai_moi == NguoiDungTrangThai.HOAT_DONG):
        linked_user.is_active = trang_thai_moi == NguoiDungTrangThai.HOAT_DONG
        linked_user.save(update_fields=["is_active"])
    action = (
        "MO_KHOA_TAI_KHOAN" if trang_thai_moi == NguoiDungTrangThai.HOAT_DONG
        else "CAP_NHAT_TRANG_THAI_TAI_KHOAN"
    )
    _write_account_audit(
        actor, action, nguoi_dung_obj,
        f"Cập nhật trạng thái tài khoản {nguoi_dung_obj.ma_dinh_danh_cong}.", ip_address,
    )
    return nguoi_dung_obj


@transaction.atomic
def gan_vai_tro_quan_tri(
    *, nguoi_dung_obj, ma_vai_tro, khoa_obj, hieu_luc_tu, hieu_luc_den=None,
    actor=None, ip_address=None,
):
    """Create or update the unique faculty-scoped role row defined by the existing schema."""
    if ma_vai_tro not in MaVaiTro.values:
        raise AccountAdministrationError("Vai trò không hợp lệ.")
    if ma_vai_tro == MaVaiTro.QUAN_TRI and nguoi_dung_obj.loai_nguoi_dung != LoaiNguoiDung.QUAN_TRI:
        raise AccountAdministrationError("Vai trò quản trị chỉ dành cho tài khoản quản trị hệ thống.")
    if ma_vai_tro in {MaVaiTro.TRUONG_KHOA, MaVaiTro.GIANG_VIEN} and (
        nguoi_dung_obj.loai_nguoi_dung != LoaiNguoiDung.GIANG_VIEN
    ):
        raise AccountAdministrationError("Vai trò này chỉ dành cho tài khoản giảng viên.")
    if not hieu_luc_tu or (hieu_luc_den and hieu_luc_den < hieu_luc_tu):
        raise AccountAdministrationError("Khoảng hiệu lực vai trò không hợp lệ.")
    if ma_vai_tro == MaVaiTro.QUAN_TRI and khoa_obj is not None:
        raise AccountAdministrationError("Vai trò quản trị có phạm vi toàn trường.")
    if ma_vai_tro in {MaVaiTro.TRUONG_KHOA, MaVaiTro.GIANG_VIEN}:
        if not khoa_obj or not khoa_obj.dang_hoat_dong:
            raise AccountAdministrationError("Vai trò này cần một khoa đang hoạt động.")
    role, _ = vai_tro.objects.get_or_create(
        ma_vai_tro=ma_vai_tro,
        defaults={"ten_vai_tro": ROLE_LABELS[ma_vai_tro]},
    )
    assignment = nguoi_dung_vai_tro.objects.filter(
        nguoi_dung=nguoi_dung_obj, vai_tro=role, khoa=khoa_obj,
    ).first()
    is_new = assignment is None
    if assignment is None:
        assignment = nguoi_dung_vai_tro(
            nguoi_dung=nguoi_dung_obj, vai_tro=role, khoa=khoa_obj,
        )
    assignment.hieu_luc_tu = hieu_luc_tu
    assignment.hieu_luc_den = hieu_luc_den
    try:
        assignment.full_clean()
        assignment.save()
    except ValidationError as exc:
        raise AccountAdministrationError("Không thể lưu vai trò với thông tin đã nhập.") from exc
    faculty_name = khoa_obj.ten_khoa if khoa_obj else "toàn trường"
    action = "GAN_VAI_TRO" if is_new else "CAP_NHAT_HIEU_LUC_VAI_TRO"
    _write_account_audit(
        actor, action, nguoi_dung_obj,
        f"Cập nhật vai trò {role.ten_vai_tro} trong phạm vi {faculty_name}.", ip_address,
    )
    return assignment
