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
        "file_cho": _file_cho_trong_phien(request), "mo_thu_cong": request.method == "POST",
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


# ==============================================================================
# TẠO ĐỢT TỪ FILE ĐĂNG KÝ HỌC PHẦN (UC03 + UC04 + UC05)
# ==============================================================================
_KHOA_PHIEN_TAO_TU_FILE = "tao_dot_tu_file"
_FILE_DANG_KY_TOI_DA = 5 * 1024 * 1024


def _thu_muc_file_dang_ky():
    from pathlib import Path
    from django.conf import settings
    return Path(settings.PRIVATE_MEDIA_ROOT) / "excel_imports"


def _file_cho_trong_phien(request):
    """File đang chờ xác nhận của phiên này; chỉ chấp nhận đường dẫn nằm trong thư mục riêng."""
    from pathlib import Path
    du_lieu = request.session.get(_KHOA_PHIEN_TAO_TU_FILE)
    if not du_lieu:
        return None
    duong_dan = Path(du_lieu.get("duong_dan", "")).resolve()
    if not duong_dan.is_relative_to(_thu_muc_file_dang_ky().resolve()) or not duong_dan.is_file():
        request.session.pop(_KHOA_PHIEN_TAO_TU_FILE, None)
        return None
    return {**du_lieu, "duong_dan": duong_dan}


def _xoa_file_cho(request):
    du_lieu = _file_cho_trong_phien(request)
    if du_lieu:
        du_lieu["duong_dan"].unlink(missing_ok=True)
    request.session.pop(_KHOA_PHIEN_TAO_TU_FILE, None)


@role_required("dean")
def tao_dot_tu_file_view(request):
    """Bước 1: nhận file đăng ký học phần, lưu vào vùng riêng tư rồi chuyển sang trang xem trước."""
    import uuid
    from django.utils.text import get_valid_filename

    if request.method != "POST":
        return redirect("tao_dot")
    cac_khoa = list(_khoa_truong_khoa_phu_trach(request.user))
    khoa_obj = next((k for k in cac_khoa if str(k.id) == request.POST.get("khoa_id", "")), None)
    if khoa_obj is None and len(cac_khoa) == 1:
        khoa_obj = cac_khoa[0]
    tep = request.FILES.get("file_dang_ky")
    if not khoa_obj:
        messages.error(request, "Bạn chỉ được tạo đợt cho khoa mình đang phụ trách.")
        return redirect("tao_dot")
    if not tep:
        messages.error(request, "Vui lòng chọn file Excel đăng ký học phần.")
        return redirect("tao_dot")
    if not tep.name.lower().endswith(".xlsx"):
        messages.error(request, "Chỉ nhận file Excel .xlsx.")
        return redirect("tao_dot")
    if tep.size > _FILE_DANG_KY_TOI_DA:
        messages.error(request, "File quá lớn (tối đa 5 MB).")
        return redirect("tao_dot")

    _xoa_file_cho(request)
    thu_muc = _thu_muc_file_dang_ky()
    thu_muc.mkdir(parents=True, exist_ok=True)
    duong_dan = thu_muc / f"{timezone.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:8]}_{get_valid_filename(tep.name)}"
    with open(duong_dan, "wb") as f:
        for khoi in tep.chunks():
            f.write(khoi)
    request.session[_KHOA_PHIEN_TAO_TU_FILE] = {
        "duong_dan": str(duong_dan), "ten_tep": tep.name, "khoa_id": khoa_obj.id,
    }
    return redirect("tao_dot_tu_file_xem_truoc")


@role_required("dean")
def tao_dot_tu_file_xem_truoc_view(request):
    """Bước 2: xem trước cấu hình đợt và danh sách sinh viên đọc được; chưa ghi database."""
    from hoso.services.dang_ky_hoc_phan_service import (
        doc_file_dang_ky, lich_moc_du_kien, tinh_han_muc_huong_dan, trong_so_du_kien,
    )

    du_lieu = _file_cho_trong_phien(request)
    if not du_lieu:
        messages.info(request, "Chưa có file nào đang chờ. Hãy tải file đăng ký học phần lên.")
        return redirect("tao_dot")
    kq = doc_file_dang_ky(du_lieu["duong_dan"])
    hp = kq.hoc_phan
    khoa_obj = next((k for k in _khoa_truong_khoa_phu_trach(request.user) if k.id == du_lieu["khoa_id"]), None)
    return render(request, "sprint1/tao_dot_tu_file.html", {
        "active_sprint": 1, "kq": kq, "hp": hp, "ten_tep": du_lieu["ten_tep"], "khoa_obj": khoa_obj,
        "lich_moc": lich_moc_du_kien(hp) if kq.tao_duoc else [],
        "trong_so": trong_so_du_kien(hp.loai) if hp.loai else [],
        "dong_loi": [d for d in kq.dong if not d.hop_le],
        "han_muc": tinh_han_muc_huong_dan(kq.so_hop_le, khoa_obj) if kq.tao_duoc else None,
    })


@role_required("dean")
def tao_dot_tu_file_xac_nhan_view(request):
    """Bước 3: tạo đợt hoàn chỉnh và chuyển sang Phân công."""
    from accounts.selectors import get_nguoi_dung_for_user
    from hoso.services.dang_ky_hoc_phan_service import DangKyHocPhanError, tao_dot_tu_file_dang_ky

    if request.method != "POST":
        return redirect("tao_dot_tu_file_xem_truoc")
    du_lieu = _file_cho_trong_phien(request)
    if not du_lieu:
        messages.error(request, "File đã hết hạn hoặc đã được dùng. Hãy tải lại file.")
        return redirect("tao_dot")
    identity = get_nguoi_dung_for_user(request.user)
    khoa_obj = next((k for k in _khoa_truong_khoa_phu_trach(request.user) if k.id == du_lieu["khoa_id"]), None)
    try:
        if not identity or not khoa_obj:
            raise DotConfigurationError("Bạn chỉ được tạo đợt cho khoa mình đang phụ trách.")
        dot_obj, so_ho_so = tao_dot_tu_file_dang_ky(
            duong_dan=du_lieu["duong_dan"], ten_tep=du_lieu["ten_tep"], khoa_obj=khoa_obj,
            nguoi_tao=identity, ip_address=request.META.get("REMOTE_ADDR"),
        )
    except (DangKyHocPhanError, DotConfigurationError) as exc:
        messages.error(request, str(exc))
        return redirect("tao_dot_tu_file_xem_truoc")
    request.session.pop(_KHOA_PHIEN_TAO_TU_FILE, None)
    request.session["active_dot_id"] = dot_obj.id
    messages.success(
        request,
        f"Đã tạo đợt {dot_obj.ten_dot} ({dot_obj.ma_dot}) với {so_ho_so} sinh viên và chuyển sang giai đoạn "
        "Phân công hướng dẫn. Điểm đầu vào lấy bằng nút Đồng bộ USMART ở trang Chuẩn bị đợt khi cần.",
    )
    return redirect("phancong:dashboard_dot", dot_id=dot_obj.id)


@role_required("dean")
def tao_dot_tu_file_huy_view(request):
    if request.method == "POST":
        _xoa_file_cho(request)
        messages.info(request, "Đã hủy file đang chờ.")
    return redirect("tao_dot")


@role_required("dean")
def file_mau_dang_ky_view(request):
    """Tải file Excel mẫu theo bố cục của Phòng Đào tạo."""
    from django.http import HttpResponse
    from hoso.services.dang_ky_hoc_phan_service import ngay_bat_dau_demo, tao_file_mau

    loai = DotLoai.THUC_TAP if request.GET.get("loai") == "chuyen-nganh" else DotLoai.DO_AN
    demo = request.GET.get("demo") == "1"
    # demo=1: lịch học tính theo hôm nay (đang ở tuần 11, mốc Nộp báo cáo cuối đang mở) để demo trọn luồng.
    ngay_bd = ngay_bat_dau_demo(timezone.localdate()) if demo else None
    ten = ("demo" if demo else "mau") + "_dang_ky_thuc_tap_" + (
        "chuyen_nganh" if loai == DotLoai.THUC_TAP else "tot_nghiep") + ".xlsx"
    resp = HttpResponse(
        tao_file_mau(loai, ngay_bat_dau=ngay_bd),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = f'attachment; filename="{ten}"'
    return resp
