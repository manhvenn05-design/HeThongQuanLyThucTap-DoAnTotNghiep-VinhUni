"""
Tầng Views cho app dots (Quản lý Đợt).
Tuân thủ mô hình View mỏng: nhận request, gọi selector/service, xử lý thông báo và redirect.
"""
from datetime import datetime
from django.shortcuts import redirect, render
from django.http import Http404
from django.contrib import messages
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from accounts.decorators import role_required
from accounts.permissions import require_dean_for_dot, require_user_access_to_dot
from dots.selectors import get_dot_by_id
from dots.services import (
    DotConfigurationError,
    SO_TUAN_MAU_CHUAN,
    danh_sach_mau_dot,
    mau_mac_dinh_cua_loai,
    TrongSoValidationError,
    cap_nhat_cau_hinh_dot_preset,
    cap_nhat_lich_moc,
    cap_nhat_trong_so_dot,
    truong_khoa_mo_dot_moi,
)
from core.constants import DotLoai, MaVaiTro, ThanhPhanDiem


def _khoa_truong_khoa_phu_trach(user):
    """Các khoa đang hoạt động mà người dùng giữ vai trò Trưởng khoa còn hiệu lực."""
    from django.db.models import Q
    from accounts.selectors import get_nguoi_dung_for_user
    from organization.models import khoa

    qs = khoa.objects.filter(dang_hoat_dong=True).order_by("ten_khoa")
    if user.is_superuser:
        return qs
    identity = get_nguoi_dung_for_user(user)
    if not identity:
        return qs.none()
    today = timezone.localdate()
    khoa_ids = identity.phan_quyen_vai_tro.filter(
        vai_tro__ma_vai_tro=MaVaiTro.TRUONG_KHOA, hieu_luc_tu__lte=today,
    ).filter(Q(hieu_luc_den__isnull=True) | Q(hieu_luc_den__gte=today)).values_list("khoa_id", flat=True)
    return qs.filter(id__in=list(khoa_ids))


@role_required("dean")
def tao_dot_view(request):
    """UC03: Trưởng khoa mở đợt thực tập/đồ án mới cho khoa mình phụ trách."""
    from accounts.selectors import get_nguoi_dung_for_user

    cac_khoa = list(_khoa_truong_khoa_phu_trach(request.user))
    identity = get_nguoi_dung_for_user(request.user)
    today = timezone.localdate()
    nam_bat_dau = today.year if today.month >= 8 else today.year - 1
    form = {
        "ma_dot": "", "ten_dot": "", "loai": DotLoai.DO_AN, "hoc_ky": "1",
        "nam_hoc": f"{nam_bat_dau}-{nam_bat_dau + 1}", "khoa_id": str(cac_khoa[0].id) if cac_khoa else "",
        "preset_option": mau_mac_dinh_cua_loai(DotLoai.DO_AN), "start_date": today.isoformat(),
        "total_weeks": str(SO_TUAN_MAU_CHUAN), "so_sv_toi_da_moi_gv": "5",
    }

    if request.method == "POST":
        form.update({k: request.POST.get(k, "").strip() for k in form})
        khoa_obj = next((k for k in cac_khoa if str(k.id) == form["khoa_id"]), None)
        try:
            if not identity:
                raise DotConfigurationError("Không xác định được danh tính Trưởng khoa của tài khoản này.")
            if not khoa_obj:
                raise DotConfigurationError("Bạn chỉ được mở đợt cho khoa mình đang phụ trách.")
            try:
                start = timezone.make_aware(datetime.strptime(form["start_date"], "%Y-%m-%d"))
            except ValueError:
                raise DotConfigurationError("Ngày bắt đầu không hợp lệ.")
            dot_obj = truong_khoa_mo_dot_moi(
                ma_dot=form["ma_dot"], ten_dot=form["ten_dot"], loai=form["loai"],
                hoc_ky=form["hoc_ky"], nam_hoc=form["nam_hoc"], khoa_obj=khoa_obj,
                nguoi_tao=identity, preset_key=form["preset_option"], ngay_bat_dau=start,
                tong_so_tuan=form["total_weeks"] or SO_TUAN_MAU_CHUAN,
                so_sv_toi_da_moi_gv=form["so_sv_toi_da_moi_gv"] or 5,
                ip_address=request.META.get("REMOTE_ADDR"),
            )
        except DotConfigurationError as exc:
            messages.error(request, str(exc))
        else:
            request.session["active_dot_id"] = dot_obj.id
            messages.success(
                request,
                f"Đã mở đợt {dot_obj.ten_dot} ({dot_obj.ma_dot}) ở giai đoạn Chuẩn bị. "
                "Bước tiếp theo: kiểm tra mốc thời gian, trọng số rồi nhập danh sách sinh viên.",
            )
            return redirect("sprint1_dashboard_dot", dot_id=dot_obj.id)

    return render(request, "sprint1/tao_dot.html", {
        "active_sprint": 1, "form": form, "cac_khoa": cac_khoa, "presets": danh_sach_mau_dot(),
        "loai_choices": [(DotLoai.DO_AN, DotLoai.DO_AN.label), (DotLoai.THUC_TAP, DotLoai.THUC_TAP.label)],
        "hoc_ky_choices": [("1", "Học kỳ 1"), ("2", "Học kỳ 2"), ("3", "Học kỳ hè")],
    })


@role_required("dean", "lecturer", "student", "admin")
def switch_dot_view(request, dot_id):
    """
    Chuyển đổi đợt làm việc trong session của người dùng (UC01, UC03).
    Ghi nhớ đợt được chọn và tự động tải lại đúng trang hiện tại.
    """
    dot_obj = get_dot_by_id(dot_id)
    if not dot_obj:
        raise Http404("Không tìm thấy đợt được yêu cầu.")

    require_user_access_to_dot(request.user, dot_obj)

    request.session['active_dot_id'] = dot_obj.id

    trang_thai_str = dot_obj.get_trang_thai_display()
    messages.success(
        request,
        f"Đã chuyển sang làm việc với: {dot_obj.ten_dot} ({dot_obj.nam_hoc}) - [{trang_thai_str}]"
    )

    referer = request.META.get('HTTP_REFERER')
    if referer and url_has_allowed_host_and_scheme(
        referer, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(referer)
    return redirect('/')


@role_required("dean")
def update_batch_preset_view(request, dot_id):
    """
    Xử lý lưu cấu hình thời lượng đợt và tự động sinh mốc tiến độ (UC03).
    Hỗ trợ mẫu 13 tuần theo loại đợt và mẫu tùy chỉnh số tuần.
    """
    if request.method != 'POST':
        return redirect('sprint1_dashboard_dot', dot_id=dot_id)

    dot_obj = get_dot_by_id(dot_id)
    if not dot_obj:
        raise Http404("Không tìm thấy đợt.")
    current_user = require_dean_for_dot(request.user, dot_obj)

    preset_option = request.POST.get('preset_option') or mau_mac_dinh_cua_loai(dot_obj.loai)
    raw_start_date = request.POST.get('start_date', '')
    raw_weeks = request.POST.get('total_weeks', str(SO_TUAN_MAU_CHUAN))

    try:
        total_weeks = int(raw_weeks)
    except (ValueError, TypeError):
        total_weeks = SO_TUAN_MAU_CHUAN

    if raw_start_date:
        try:
            start_date = timezone.make_aware(datetime.strptime(raw_start_date, '%Y-%m-%d'))
        except ValueError:
            start_date = timezone.now()
    else:
        start_date = timezone.now()

    # Lấy tài khoản người thực hiện (Trưởng khoa)
    # Gọi service nghiệp vụ tập trung
    try:
        _, ten_preset, so_tuan = cap_nhat_cau_hinh_dot_preset(
            dot_obj=dot_obj,
            preset_key=preset_option,
            ngay_bat_dau=start_date,
            tong_so_tuan=total_weeks,
            nguoi_thuc_hien=current_user,
            ip_address=request.META.get('REMOTE_ADDR')
        )
    except DotConfigurationError as exc:
        messages.error(request, str(exc))
        return redirect('sprint1_dashboard_dot', dot_id=dot_id)

    messages.success(
        request,
        f"Đã áp dụng mẫu: {ten_preset}. Mốc thời gian và trọng số điểm đã được sinh lại; có thể điều chỉnh từng mốc ở danh sách mốc."
    )

    return redirect(f"/sprint1/?section=milestones")


@role_required("dean")
def update_dot_weights_view(request, dot_id):
    """
    Trưởng khoa lưu cấu hình tùy biến phân phối trọng số điểm cho đợt (UC03).
    Hỗ trợ validate tổng 100%, không âm và ghi nhật ký hệ thống.
    """
    if request.method != 'POST':
        return redirect(f"/sprint1/?section=milestones")

    dot_obj = get_dot_by_id(dot_id)
    if not dot_obj:
        raise Http404("Không tìm thấy đợt.")
    current_user = require_dean_for_dot(request.user, dot_obj)

    raw_weights = {}
    for tp in [ThanhPhanDiem.HUONG_DAN, ThanhPhanDiem.NOI_THUC_TAP, ThanhPhanDiem.PHAN_BIEN, ThanhPhanDiem.HOI_DONG]:
        val_str = request.POST.get(f'weight_{tp}', '0').strip()
        try:
            val = float(val_str) if val_str else 0.0
        except ValueError:
            val = 0.0
        raw_weights[tp] = val

    try:
        cap_nhat_trong_so_dot(
            dot_obj=dot_obj,
            trong_so_dict=raw_weights,
            nguoi_thuc_hien=current_user,
            ip_address=request.META.get('REMOTE_ADDR')
        )
        messages.success(
            request,
            f"Đã lưu thành công cấu hình phân phối điểm cho đợt {dot_obj.ten_dot}! Tỷ lệ đã được cập nhật chính thức vào CSDL."
        )
    except TrongSoValidationError as e:
        messages.error(request, f"Không thể lưu phân bổ điểm: {str(e)}")
    except Exception as e:
        messages.error(request, f"Lỗi hệ thống khi cập nhật trọng số điểm: {str(e)}")

    return redirect(f"/sprint1/?section=milestones")



def _doc_thoi_gian(raw):
    raw = (raw or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            return timezone.make_aware(datetime.strptime(raw, fmt))
        except ValueError:
            continue
    raise DotConfigurationError("Thời gian không hợp lệ.")


@role_required("dean")
def cap_nhat_lich_moc_view(request, dot_id):
    """UC03: Trưởng khoa điều chỉnh từng mốc thời gian của đợt."""
    if request.method != "POST":
        return redirect("sprint1_dashboard_dot", dot_id=dot_id)
    dot_obj = get_dot_by_id(dot_id)
    if not dot_obj:
        raise Http404("Không tìm thấy đợt.")
    current_user = require_dean_for_dot(request.user, dot_obj)

    du_lieu = {}
    try:
        for moc in dot_obj.cac_moc_thoi_gian.all():
            if f"han_cuoi_{moc.id}" not in request.POST:
                continue
            du_lieu[moc.id] = {
                "ten_moc": request.POST.get(f"ten_moc_{moc.id}", ""),
                "ngay_mo": _doc_thoi_gian(request.POST.get(f"ngay_mo_{moc.id}")),
                "han_cuoi": _doc_thoi_gian(request.POST.get(f"han_cuoi_{moc.id}")),
            }
        da_doi = cap_nhat_lich_moc(
            dot_obj=dot_obj, du_lieu=du_lieu, nguoi_thuc_hien=current_user,
            ip_address=request.META.get("REMOTE_ADDR"),
        )
    except DotConfigurationError as exc:
        messages.error(request, str(exc))
    else:
        if da_doi:
            messages.success(request, f"Đã cập nhật {len(da_doi)} mốc thời gian.")
        else:
            messages.info(request, "Không có mốc nào thay đổi.")
    return redirect(f"/dot/{dot_obj.id}/?section=milestones")
