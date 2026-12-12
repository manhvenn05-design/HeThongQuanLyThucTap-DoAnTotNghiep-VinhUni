"""
Cấp mật khẩu tạm và đổi mật khẩu cho tài khoản nội bộ.

Phương án vận hành khi chưa tích hợp USMART: sau khi công bố phân công, Trưởng khoa tải danh sách
tài khoản sinh viên kèm mật khẩu tạm ngẫu nhiên (mỗi người một mật khẩu). Hệ thống chỉ lưu bản băm;
người dùng bắt buộc đổi mật khẩu ở lần đăng nhập đầu. Mật khẩu cổng USMART không bao giờ được lưu (BR29).
"""
import secrets
from dataclasses import dataclass
from typing import Optional

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from accounts.models import nguoi_dung
from core.constants import NguoiDungTrangThai
from hethong.models import nhat_ky_he_thong

# Bỏ các ký tự dễ nhầm (0/O, 1/l/I) để sinh viên gõ lại không sai.
_CHU_HOA = "ABCDEFGHJKMNPQRSTUVWXYZ"
_CHU_THUONG = "abcdefghjkmnpqrstuvwxyz"
_CHU_SO = "23456789"
DO_DAI_MAT_KHAU_TAM = 10


def sinh_mat_khau_tam(do_dai: int = DO_DAI_MAT_KHAU_TAM) -> str:
    """Mật khẩu tạm ngẫu nhiên an toàn (secrets), luôn có chữ hoa, chữ thường và chữ số."""
    bang_chu = _CHU_HOA + _CHU_THUONG + _CHU_SO
    while True:
        mk = "".join(secrets.choice(bang_chu) for _ in range(do_dai))
        if any(c in _CHU_HOA for c in mk) and any(c in _CHU_THUONG for c in mk) and any(c in _CHU_SO for c in mk):
            return mk


@dataclass
class KetQuaCapTaiKhoan:
    nguoi_dung: nguoi_dung
    mat_khau_tam: Optional[str]
    ghi_chu: str


def _can_cap_lai(nd: nguoi_dung, user: Optional[User]) -> bool:
    """Chỉ cấp (lại) khi người dùng chưa tự đặt mật khẩu của mình."""
    if user is None or not user.has_usable_password():
        return True
    if nd.phai_doi_mat_khau:
        return True
    # Chưa từng đăng nhập: mật khẩu hiện có chưa thuộc về sinh viên, cấp lại an toàn.
    return user.last_login is None


@transaction.atomic
def cap_mat_khau_tam(danh_sach_nguoi_dung, *, nguoi_thuc_hien, ip_address=None, ly_do="") -> list[KetQuaCapTaiKhoan]:
    """
    Cấp mật khẩu tạm cho các tài khoản đang hoạt động chưa tự đặt mật khẩu.
    Trả về mật khẩu gốc đúng một lần để đưa vào file; CSDL chỉ lưu bản băm. Nhật ký không ghi mật khẩu.
    """
    ket_qua = []
    so_cap = 0
    for nd in danh_sach_nguoi_dung:
        if nd.trang_thai == NguoiDungTrangThai.CHUA_KICH_HOAT:
            ket_qua.append(KetQuaCapTaiKhoan(nd, None, "Chưa kích hoạt — liên hệ Quản trị hệ thống"))
            continue
        if nd.trang_thai == NguoiDungTrangThai.KHOA:
            ket_qua.append(KetQuaCapTaiKhoan(nd, None, "Tài khoản đang bị khóa"))
            continue

        user = User.objects.select_for_update().filter(username=nd.ma_dinh_danh_cong).first()
        if not _can_cap_lai(nd, user):
            ket_qua.append(KetQuaCapTaiKhoan(nd, None, "Đã tự đặt mật khẩu — dùng mật khẩu hiện tại"))
            continue

        if user is None:
            user = User(username=nd.ma_dinh_danh_cong, email=nd.email or "")
        mat_khau = sinh_mat_khau_tam()
        user.is_active = True
        user.set_password(mat_khau)
        user.save()
        if not nd.phai_doi_mat_khau:
            nd.phai_doi_mat_khau = True
            nd.save(update_fields=["phai_doi_mat_khau"])
        so_cap += 1
        ket_qua.append(KetQuaCapTaiKhoan(nd, mat_khau, "Đổi mật khẩu ở lần đăng nhập đầu"))

    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=nguoi_thuc_hien,
        hanh_dong="CAP_MAT_KHAU_TAM",
        doi_tuong_loai="nguoi_dung",
        doi_tuong_id=None,
        mo_ta=f"Cấp mật khẩu tạm cho {so_cap}/{len(ket_qua)} tài khoản. {ly_do}".strip(),
        dia_chi_ip=ip_address,
        thoi_gian=timezone.now(),
    )
    return ket_qua


@transaction.atomic
def hoan_tat_doi_mat_khau(nd: Optional[nguoi_dung], *, ip_address=None):
    """Tắt cờ bắt buộc đổi mật khẩu và ghi nhật ký (không ghi mật khẩu)."""
    if nd is None:
        return
    if nd.phai_doi_mat_khau:
        nd.phai_doi_mat_khau = False
        nd.save(update_fields=["phai_doi_mat_khau"])
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=nd,
        hanh_dong="DOI_MAT_KHAU",
        doi_tuong_loai="nguoi_dung",
        doi_tuong_id=nd.id,
        mo_ta="Người dùng tự đổi mật khẩu.",
        dia_chi_ip=ip_address,
        thoi_gian=timezone.now(),
    )
