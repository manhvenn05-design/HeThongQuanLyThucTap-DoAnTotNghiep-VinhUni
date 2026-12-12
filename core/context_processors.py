"""
Context processor cung cấp thông tin Persona và Vai trò (Trưởng khoa, Giảng viên, Sinh viên)
dựa trên tài khoản đăng nhập thực tế của người dùng.
"""
from django.db.models import Q
from django.utils import timezone
from accounts.selectors import get_nguoi_dung_for_user, get_user_role, get_user_roles
from core.constants import DotTrangThai, MaVaiTro


def persona_context(request):
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return {
            "current_role": None,
            "current_roles": [],
            "persona_name": "",
            "persona_role_display": "",
            "persona_code": "",
            "persona_badge": "",
            "persona_avatar": "",
            "is_authenticated_user": False,
        }

    role = get_user_role(user)
    roles = sorted(get_user_roles(user))
    identity = get_nguoi_dung_for_user(user)
    display = {
        "admin": "Quản trị viên",
        "dean": "Trưởng khoa",
        "lecturer": "Giảng viên",
        "student": "Sinh viên",
    }.get(role, "")
    name = identity.ho_ten if identity else user.get_username()
    code = identity.ma_dinh_danh_cong if identity else user.get_username()
    avatar = "".join(part[0] for part in name.split()[-2:]).upper()

    return {
        "current_role": role,
        "current_roles": roles,
        "persona_name": name,
        "persona_role_display": display,
        "persona_code": code,
        "persona_badge": display,
        "persona_avatar": avatar,
        "is_authenticated_user": True,
    }


def dot_context(request):
    """
    Context processor cung cấp Ngữ cảnh Đợt toàn cục (Global Academic Batch Context).
    Hỗ trợ chuyển đổi đợt qua session và tự động nhận diện chế độ lưu trữ chỉ đọc.
    """
    from dots.models import dot
    from core.constants import DotTrangThai

    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {
            "current_dot": None,
            "all_dots": [],
            "nhom_nam_hoc": {},
            "is_archived_batch": False,
        }

    identity = get_nguoi_dung_for_user(user)
    roles = get_user_roles(user)
    dots = dot.objects.all()
    if not user.is_superuser and "admin" not in roles:
        scope = Q(pk__in=[])
        if identity and "dean" in roles:
            today = timezone.localdate()
            scope |= Q(
                khoa__phan_quyen_vai_tro__nguoi_dung=identity,
                khoa__phan_quyen_vai_tro__vai_tro__ma_vai_tro=MaVaiTro.TRUONG_KHOA,
                khoa__phan_quyen_vai_tro__hieu_luc_tu__lte=today,
            ) & (
                Q(khoa__phan_quyen_vai_tro__hieu_luc_den__isnull=True)
                | Q(khoa__phan_quyen_vai_tro__hieu_luc_den__gte=today)
            )
        if identity and "lecturer" in roles:
            scope |= Q(cac_ho_so__giang_vien_huong_dan__nguoi_dung=identity)
        if identity and "student" in roles:
            scope |= Q(cac_ho_so__sinh_vien__nguoi_dung=identity)
        dots = dots.filter(scope).distinct()

    active_dot_id = request.session.get('active_dot_id') if hasattr(request, 'session') else None
    current_dot = dots.filter(id=active_dot_id).first() if active_dot_id else None
    if not current_dot:
        current_dot = dots.exclude(trang_thai=DotTrangThai.HOAN_TAT).first() or dots.first()

    cac_dot = list(dots.select_related('khoa').order_by('-nam_hoc', '-hoc_ky', '-id'))

    # Nhóm theo năm học: dict { nam_hoc: [dot_objects] }
    nhom_nam_hoc = {}
    for d in cac_dot:
        if d.nam_hoc not in nhom_nam_hoc:
            nhom_nam_hoc[d.nam_hoc] = []
        nhom_nam_hoc[d.nam_hoc].append(d)

    is_archived = (current_dot.trang_thai == DotTrangThai.HOAN_TAT) if current_dot else False

    return {
        "current_dot": current_dot,
        "all_dots": cac_dot,
        "nhom_nam_hoc": nhom_nam_hoc,
        "is_archived_batch": is_archived,
    }



def thong_bao_context(request):
    """Thông báo trong ứng dụng của người dùng đang đăng nhập (chuông ở header)."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"thong_bao_gan_day": [], "so_thong_bao_chua_doc": 0}
    identity = get_nguoi_dung_for_user(user)
    if not identity:
        return {"thong_bao_gan_day": [], "so_thong_bao_chua_doc": 0}
    from hethong.models import thong_bao

    qs = thong_bao.objects.filter(nguoi_nhan=identity)
    return {
        "thong_bao_gan_day": list(qs.order_by("-ngay_tao", "-id")[:8]),
        "so_thong_bao_chua_doc": qs.filter(da_doc=False).count(),
    }
