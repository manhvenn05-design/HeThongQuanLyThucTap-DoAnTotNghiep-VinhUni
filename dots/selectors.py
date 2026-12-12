"""
Tầng Selectors cho app dots (Quản lý Đợt thực tập / Đồ án tốt nghiệp - UC03).
Chứa toàn bộ các hàm truy vấn dữ liệu đợt và mốc thời gian, trọng số điểm.
"""
from typing import Optional
from django.db.models import QuerySet
from dots.models import dot, dot_moc_thoi_gian, dot_trong_so


def get_all_dots() -> QuerySet:
    """Lấy danh sách tất cả các đợt, sắp xếp mới nhất lên đầu."""
    return dot.objects.select_related('khoa', 'nguoi_tao').order_by('-ngay_tao')


def get_dot_by_id(dot_id: int) -> Optional[dot]:
    """Lấy thông tin một đợt cụ thể theo ID."""
    return dot.objects.select_related('khoa', 'nguoi_tao').filter(id=dot_id).first()


def get_active_dot(session_dot_id: Optional[int] = None) -> Optional[dot]:
    """
    Xác định đợt làm việc hiện tại:
    1. Ưu tiên đợt được lưu trong session (nếu hợp lệ).
    2. Nếu không có, lấy đợt đầu tiên đang ở giai đoạn gần nhất.
    """
    if session_dot_id:
        active = dot.objects.filter(id=session_dot_id).first()
        if active:
            return active
    return dot.objects.order_by('-ngay_tao').first()


def dot_co_thanh_phan_diem(dot_obj, thanh_phan) -> bool:
    """Đợt có cấu hình trọng số dương cho thành phần điểm này hay không."""
    if not dot_obj:
        return False
    return dot_trong_so.objects.filter(dot=dot_obj, thanh_phan=thanh_phan, trong_so__gt=0).exists()


def lay_dot_cho_truong_khoa(request, dot_id: Optional[int] = None, uu_tien_trang_thai=()) -> Optional[dot]:
    """
    Chọn đợt hiển thị trên dashboard Trưởng khoa, thống nhất với bộ chọn đợt ở thanh trên:
    1. dot_id trên URL (nếu có);
    2. đợt đang chọn trong session, nếu thuộc khoa người dùng phụ trách;
    3. đợt mới nhất thuộc khoa phụ trách ở giai đoạn ưu tiên của màn hình;
    4. đợt mới nhất thuộc khoa phụ trách.
    Quyền thao tác vẫn được kiểm tra lại bằng require_dean_for_dot ở view.
    """
    from django.db.models import Q
    from django.utils import timezone
    from accounts.selectors import get_nguoi_dung_for_user
    from core.constants import MaVaiTro

    if dot_id:
        return dot.objects.select_related("khoa").filter(id=dot_id).first()

    user = getattr(request, "user", None)
    qs = dot.objects.select_related("khoa")
    if not (user and user.is_superuser):
        identity = get_nguoi_dung_for_user(user)
        if not identity:
            return None
        today = timezone.localdate()
        khoa_ids = identity.phan_quyen_vai_tro.filter(
            vai_tro__ma_vai_tro=MaVaiTro.TRUONG_KHOA,
            hieu_luc_tu__lte=today,
        ).filter(
            Q(hieu_luc_den__isnull=True) | Q(hieu_luc_den__gte=today)
        ).values_list("khoa_id", flat=True)
        qs = qs.filter(khoa_id__in=list(khoa_ids))

    session = getattr(request, "session", None)
    session_dot_id = session.get("active_dot_id") if session is not None else None
    if session_dot_id:
        selected = qs.filter(id=session_dot_id).first()
        if selected:
            return selected

    if uu_tien_trang_thai:
        preferred = qs.filter(trang_thai__in=list(uu_tien_trang_thai)).order_by("-id").first()
        if preferred:
            return preferred
    return qs.order_by("-id").first()


def get_dot_milestones(dot_obj: dot) -> QuerySet:
    """Lấy danh sách các mốc thời gian của đợt theo thứ tự tuần tự."""
    return dot_moc_thoi_gian.objects.filter(dot=dot_obj).order_by('thu_tu', 'han_cuoi')


def get_dot_weights(dot_obj: dot) -> QuerySet:
    """Lấy cấu hình trọng số điểm của đợt; tự động khởi tạo mặc định nếu chưa có."""
    qs = dot_trong_so.objects.filter(dot=dot_obj).order_by('thanh_phan')
    if not qs.exists():
        from dots.services import khoi_tao_trong_so_mac_dinh
        khoi_tao_trong_so_mac_dinh(dot_obj)
        qs = dot_trong_so.objects.filter(dot=dot_obj).order_by('thanh_phan')
    return qs
