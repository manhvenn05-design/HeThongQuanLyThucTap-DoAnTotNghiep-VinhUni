"""
Khóa tài khoản khi nhập sai mật khẩu nhiều lần liên tiếp (UC01, UC28).

Số lần sai được đếm từ nhật ký hệ thống nên không cần thêm cột, không mất khi khởi động lại máy chủ và không
phụ thuộc trình duyệt hay địa chỉ IP. Bộ đếm về 0 khi đăng nhập đúng hoặc khi tài khoản được mở khóa.
Tài khoản đã khóa không tự mở: quản trị viên mở ở trang Tài khoản & vai trò.
"""
from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from accounts.admin_services import AccountAdministrationError, cap_nhat_trang_thai_tai_khoan
from accounts.models import nguoi_dung
from accounts.selectors import get_django_user_by_identifier
from core.constants import NguoiDungTrangThai
from hethong.models import nhat_ky_he_thong

DANG_NHAP_SAI = "DANG_NHAP_SAI"
KHOA_DO_DANG_NHAP_SAI = "KHOA_DO_DANG_NHAP_SAI"
MO_KHOA = "MO_KHOA_TAI_KHOAN"


def _danh_tinh(user):
    """Danh tính nghiệp vụ gắn với tài khoản, cùng cách khớp với trang quản trị tài khoản."""
    return nguoi_dung.objects.filter(ma_dinh_danh_cong__iexact=user.username).first()


def _nhat_ky(user, nd):
    loai, ma = ("nguoi_dung", nd.id) if nd else ("auth_user", user.id)
    return nhat_ky_he_thong.objects.filter(doi_tuong_loai=loai, doi_tuong_id=ma)


def _ghi_nhat_ky(user, nd, hanh_dong, mo_ta, ip_address):
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=None,  # chưa xác thực được ai đang thao tác
        hanh_dong=hanh_dong,
        doi_tuong_loai="nguoi_dung" if nd else "auth_user",
        doi_tuong_id=nd.id if nd else user.id,
        mo_ta=mo_ta,
        dia_chi_ip=ip_address,
        thoi_gian=timezone.now(),
    )


def _so_lan_sai_lien_tiep(user, nd) -> int:
    nhat_ky = _nhat_ky(user, nd)
    moc = nhat_ky.filter(hanh_dong__in=(KHOA_DO_DANG_NHAP_SAI, MO_KHOA)).order_by("-id").values_list("id", flat=True).first()
    lan_sai = nhat_ky.filter(hanh_dong=DANG_NHAP_SAI, id__gt=moc or 0)
    if user.last_login:
        lan_sai = lan_sai.filter(thoi_gian__gt=user.last_login)
    return lan_sai.count()


@transaction.atomic
def xu_ly_dang_nhap_sai(ten_dang_nhap: str, *, ip_address=None) -> bool:
    """Ghi nhận một lần nhập sai mật khẩu; trả về True nếu tài khoản đang (hoặc vừa) bị khóa."""
    user = get_django_user_by_identifier(ten_dang_nhap)
    if user is None:
        return False
    user = User.objects.select_for_update().get(pk=user.pk)
    nd = _danh_tinh(user)
    if nd and nd.trang_thai == NguoiDungTrangThai.KHOA:
        return True
    if not user.is_active:
        # Có danh tính nhưng chưa kích hoạt thì không phải bị khóa.
        return nd is None
    if nd and nd.trang_thai != NguoiDungTrangThai.HOAT_DONG:
        return False

    ten = nd.ma_dinh_danh_cong if nd else user.username
    _ghi_nhat_ky(user, nd, DANG_NHAP_SAI, f"Nhập sai mật khẩu tài khoản {ten}.", ip_address)
    so_lan = _so_lan_sai_lien_tiep(user, nd)
    if so_lan < settings.SO_LAN_DANG_NHAP_SAI_TOI_DA:
        return False

    user.is_active = False  # các phiên đang mở của tài khoản cũng mất hiệu lực
    user.save(update_fields=["is_active"])
    if nd:
        nd.trang_thai = NguoiDungTrangThai.KHOA
        nd.save(update_fields=["trang_thai"])
    _ghi_nhat_ky(
        user, nd, KHOA_DO_DANG_NHAP_SAI, f"Khóa tài khoản {ten} do nhập sai mật khẩu {so_lan} lần liên tiếp.", ip_address,
    )
    return True


@transaction.atomic
def mo_khoa_tu_may_chu(ten_dang_nhap: str) -> User:
    """Mở khóa bằng dòng lệnh, dùng khi chính quản trị viên cuối cùng bị khóa."""
    user = get_django_user_by_identifier(ten_dang_nhap)
    if user is None:
        raise AccountAdministrationError(f"Không tìm thấy tài khoản '{ten_dang_nhap}'.")
    nd = _danh_tinh(user)
    if nd is None:
        if user.is_active:
            raise AccountAdministrationError(f"Tài khoản {user.username} không bị khóa.")
        user.is_active = True
        user.save(update_fields=["is_active"])
        _ghi_nhat_ky(user, None, MO_KHOA, f"Mở khóa tài khoản {user.username} từ máy chủ.", None)
        return user
    if nd.trang_thai != NguoiDungTrangThai.KHOA:
        raise AccountAdministrationError(
            f"Tài khoản {nd.ma_dinh_danh_cong} không bị khóa (trạng thái: {nd.get_trang_thai_display()})."
        )
    cap_nhat_trang_thai_tai_khoan(nguoi_dung_obj=nd, trang_thai_moi=NguoiDungTrangThai.HOAT_DONG)
    return user
