"""
Selectors cho app organization (Cổng Giảng viên và Cổng Sinh viên).
Tuân thủ phân tầng kiến trúc Django MVT và Quy tắc bảo mật GEMINI.md:
- Giảng viên và Sinh viên KHÔNG ĐƯỢC xem điểm trung bình đầu vào (diem_dau_vao).
- Truy vấn tập trung, kiểm tra quyền theo user đăng nhập.
"""
from typing import Optional, Dict, Any, List
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth.models import User
from organization.models import giang_vien, sinh_vien
from organization.models import bo_mon, khoa
from hoso.models import ho_so
from phancong.models import ban_phan_cong, phan_cong_huong_dan
from detai.models import de_tai, de_tai_goi_y
from core.constants import (
    DotTrangThai,
    BanPhanCongTrangThai,
    PhanCongHuongDanTrangThai,
    HoSoTrangThai,
    DeTaiTrangThai,
    DeTaiNguon,
)
from phancong.selectors import lay_dot_phan_cong
from detai.selectors import (
    lay_danh_sach_de_tai_goi_y_cua_gv,
    lay_hang_doi_duyet_de_tai_cho_gv,
    lay_de_tai_goi_y_cho_sinh_vien,
)
from thuchien.selectors import (
    lay_dot_thuc_hien,
    lay_tien_do_sinh_vien_cho_gvhd,
    lay_danh_sach_minh_chung_cua_ho_so,
    lay_thong_tin_noi_thuc_tap_cua_ho_so,
    lay_mocs_tien_do_cua_dot,
)


def lay_danh_muc_cho_quan_tri():
    """Return the real faculty and department catalog for UC29 administration."""
    faculties = khoa.objects.prefetch_related("cac_bo_mon").order_by("ten_khoa", "id")
    departments = bo_mon.objects.select_related("khoa").order_by("khoa__ten_khoa", "ten_bo_mon", "id")
    return {"danh_sach_khoa": faculties, "danh_sach_bo_mon": departments}


def get_current_lecturer(user: Optional[User]) -> Optional[giang_vien]:
    """Tìm bản ghi giang_vien tương ứng với user đang đăng nhập."""
    if user and user.is_authenticated:
        # 1. Tìm theo ma_can_bo hoặc username
        gv = giang_vien.objects.filter(
            Q(ma_can_bo__iexact=user.username) |
            Q(nguoi_dung__ma_dinh_danh_cong__iexact=user.username)
        ).select_related("nguoi_dung", "khoa", "bo_mon").first()
        if gv:
            return gv

        # 2. Tìm theo email
        if user.email:
            gv = giang_vien.objects.filter(
                nguoi_dung__email__iexact=user.email
            ).select_related("nguoi_dung", "khoa", "bo_mon").first()
            if gv:
                return gv

        # Tài khoản đã xác thực nhưng chưa liên kết hồ sơ giảng viên thì không
        # được mượn danh tính mẫu của chế độ preview.
        return None

    return None


def get_current_student(user: Optional[User]) -> Optional[sinh_vien]:
    """Tìm bản ghi sinh_vien tương ứng với user đang đăng nhập."""
    if user and user.is_authenticated:
        # 1. Tìm theo ma_sinh_vien hoặc username
        sv = sinh_vien.objects.filter(
            Q(ma_sinh_vien__iexact=user.username) |
            Q(nguoi_dung__ma_dinh_danh_cong__iexact=user.username)
        ).select_related("nguoi_dung", "khoa").first()
        if sv:
            return sv

        # 2. Tìm theo email
        if user.email:
            sv = sinh_vien.objects.filter(
                nguoi_dung__email__iexact=user.email
            ).select_related("nguoi_dung", "khoa").first()
            if sv:
                return sv

        # Tài khoản đã xác thực nhưng chưa liên kết hồ sơ sinh viên thì không
        # được mượn danh tính mẫu của chế độ preview.
        return None

    return None


def lay_ho_so_cua_sinh_vien(sv: Optional[sinh_vien], trang_thai_ho_so=None) -> Optional[ho_so]:
    """
    Lấy hồ sơ của chính sinh viên: ưu tiên hồ sơ ở trạng thái cần cho thao tác,
    nếu không có thì trả hồ sơ mới nhất để tầng service báo lý do cụ thể.
    """
    if not sv:
        return None
    qs = ho_so.objects.filter(sinh_vien=sv).select_related("dot").order_by("-dot_id", "-id")
    if trang_thai_ho_so:
        matched = qs.filter(trang_thai=trang_thai_ho_so).first()
        if matched:
            return matched
    return qs.first()


def _lay_dot_cho_giang_vien(gv, dot_id=None, session_dot_id=None):
    """Đợt hiển thị ở cổng giảng viên: đợt chỉ định, đợt đang chọn, rồi đợt giảng viên đang hướng dẫn."""
    if dot_id:
        return lay_dot_phan_cong(dot_id)
    if gv:
        from dots.models import dot as dot_model
        involved = dot_model.objects.filter(
            Q(cac_ho_so__giang_vien_huong_dan=gv)
            | Q(cac_ho_so__cac_phan_cong_huong_dan__giang_vien=gv,
                cac_ho_so__cac_phan_cong_huong_dan__trang_thai__in=[
                    PhanCongHuongDanTrangThai.CHO_XAC_NHAN, PhanCongHuongDanTrangThai.DONG_Y,
                ])
        ).distinct()
        if session_dot_id:
            selected = involved.filter(id=session_dot_id).first()
            if selected:
                return selected
        current = involved.exclude(trang_thai=DotTrangThai.HOAN_TAT).order_by("-id").first()
        if current:
            return current
        latest = involved.order_by("-id").first()
        if latest:
            return latest
    return lay_dot_thuc_hien() or lay_dot_phan_cong()


def lay_du_lieu_cong_giang_vien(user: Optional[User], dot_id: Optional[int] = None,
                                session_dot_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Chuẩn bị toàn bộ dữ liệu thực tế cho Cổng Tác nghiệp Giảng viên (UC10, UC12, UC15, UC18...).
    BẢO MẬT: TUYỆT ĐỐI KHÔNG TRẢ VỀ diem_dau_vao (Rule 3).
    """
    gv = get_current_lecturer(user)
    current_dot = _lay_dot_cho_giang_vien(gv, dot_id, session_dot_id)

    bpc = None
    danh_sach_huong_dan = []
    cho_xac_nhan_count = 0
    da_tiep_nhan_count = 0
    da_tu_choi_count = 0
    can_xac_nhan = False

    so_sv_toi_da = current_dot.so_sv_toi_da_moi_gv if current_dot else None

    if current_dot and gv:
        bpc = ban_phan_cong.objects.filter(dot=current_dot).order_by("-id").first()
        if bpc:
            qs_pc = phan_cong_huong_dan.objects.filter(
                ban_phan_cong=bpc,
                giang_vien=gv
            ).select_related(
                "ho_so__sinh_vien__nguoi_dung",
                "ho_so__sinh_vien"
            ).order_by("ho_so__sinh_vien__ma_sinh_vien")

            for pc in qs_pc:
                hs = pc.ho_so
                sv = hs.sinh_vien

                if pc.trang_thai == PhanCongHuongDanTrangThai.CHO_XAC_NHAN:
                    trang_thai_text = "Chờ thầy xác nhận tiếp nhận"
                    cho_xac_nhan_count += 1
                elif pc.trang_thai == PhanCongHuongDanTrangThai.DONG_Y:
                    trang_thai_text = "Đã đồng ý tiếp nhận"
                    da_tiep_nhan_count += 1
                elif pc.trang_thai == PhanCongHuongDanTrangThai.TU_CHOI:
                    # Sinh viên đã từ chối được hoàn trả về Trưởng khoa, không còn trong danh sách của giảng viên.
                    da_tu_choi_count += 1
                    continue
                else:
                    # Dự thảo chưa gửi: giảng viên chưa cần thấy.
                    continue

                # Đề tài (Sprint 3)
                dt_obj = de_tai.objects.filter(ho_so=hs).order_by("-id").first()
                if dt_obj:
                    de_tai_ten = dt_obj.ten_de_tai
                    de_tai_id = dt_obj.id
                    trang_thai_dt = dt_obj.trang_thai
                    mo_ta_dt = dt_obj.mo_ta
                    gop_y_dt = dt_obj.gop_y_cua_gv
                else:
                    de_tai_ten = "Chưa đăng ký đề tài"
                    de_tai_id = None
                    trang_thai_dt = "CHUA_GUI"
                    mo_ta_dt = ""
                    gop_y_dt = ""

                danh_sach_huong_dan.append({
                    "id": hs.id,
                    "pc_id": pc.id,
                    "ma_sv": sv.ma_sinh_vien,
                    "ten_sv": sv.nguoi_dung.ho_ten,
                    "lop": sv.lop or "--",
                    "de_tai": de_tai_ten,
                    "de_tai_id": de_tai_id,
                    "mo_ta_de_tai": mo_ta_dt,
                    "gop_y_cua_gv": gop_y_dt,
                    "trang_thai_de_tai": trang_thai_dt,
                    "trang_thai_ho_so": hs.trang_thai,
                    "trang_thai_text": trang_thai_text,
                    "trang_thai_pc": pc.trang_thai,
                })

            if bpc.trang_thai == BanPhanCongTrangThai.DA_GUI and cho_xac_nhan_count > 0:
                can_xac_nhan = True

    # Ngân hàng đề tài gợi ý & Hàng đợi đề tài của GV (Sprint 3)
    de_tai_goi_y_list = lay_danh_sach_de_tai_goi_y_cua_gv(gv, current_dot) if (gv and current_dot) else []
    hang_doi_dt = lay_hang_doi_duyet_de_tai_cho_gv(gv, current_dot) if (gv and current_dot) else {}
    de_tai_cho_duyet_count = hang_doi_dt.get("cho_duyet_count", 0)

    # Tiến độ & Minh chứng của sinh viên hướng dẫn (Sprint 4 - UC17, UC18)
    tien_do_sinh_vien_list = lay_tien_do_sinh_vien_cho_gvhd(gv, current_dot) if (gv and current_dot) else []

    # Nếu chưa có phân công trong CSDL (trước khi Snake draft chạy), hiển thị danh sách rỗng hoặc mẫu thông báo
    so_sv_huong_dan = len([d for d in danh_sach_huong_dan if d.get("trang_thai_pc") != PhanCongHuongDanTrangThai.TU_CHOI])

    persona_name = f"{gv.hoc_vi or ''} {gv.nguoi_dung.ho_ten}".strip() if gv else ""
    persona_code = gv.ma_can_bo if gv else ""
    words = gv.nguoi_dung.ho_ten.split() if gv and gv.nguoi_dung.ho_ten else []
    persona_avatar = "".join([w[0].upper() for w in words[-2:]]) if len(words) >= 2 else (words[0][:2].upper() if words else "GV")

    return {
        "giang_vien": gv,
        "current_dot": current_dot,
        "ban_phan_cong": bpc,
        "danh_sach_huong_dan": danh_sach_huong_dan,
        "de_tai_goi_y_list": de_tai_goi_y_list,
        "hang_doi_dt": hang_doi_dt,
        "de_tai_cho_duyet_count": de_tai_cho_duyet_count,
        "tien_do_sinh_vien_list": tien_do_sinh_vien_list,
        "so_sv_huong_dan": so_sv_huong_dan,
        "so_sv_toi_da": so_sv_toi_da,
        "cho_xac_nhan_count": cho_xac_nhan_count,
        "da_tiep_nhan_count": da_tiep_nhan_count,
        "da_tu_choi_count": da_tu_choi_count,
        "can_xac_nhan": can_xac_nhan,
        "persona_name": persona_name,
        "persona_code": persona_code,
        "persona_avatar": persona_avatar,
        "persona_role_display": "Giảng viên",
        "persona_bomon": gv.bo_mon.ten_bo_mon if (gv and gv.bo_mon) else "Chưa cập nhật bộ môn",
        "persona_hocvi": gv.hoc_vi if (gv and gv.hoc_vi) else "Chưa cập nhật",
        "persona_khoa": gv.khoa.ten_khoa if (gv and gv.khoa) else "Chưa cập nhật khoa",
    }


def lay_du_lieu_cong_sinh_vien(user: Optional[User], dot_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Chuẩn bị dữ liệu thực tế cho Cổng Học tập & Tốt nghiệp Sinh viên (UC11, UC13, UC14...).
    Tuân thủ UC11: Nếu chưa công bố chính thức, hiển thị thông báo chờ.
    """
    sv = get_current_student(user)
    if dot_id:
        current_dot = lay_dot_phan_cong(dot_id)
    elif sv:
        latest_dossier = ho_so.objects.filter(sinh_vien=sv).select_related("dot").order_by("-dot_id").first()
        current_dot = latest_dossier.dot if latest_dossier else (
            lay_dot_thuc_hien() or lay_dot_phan_cong()
        )
    else:
        current_dot = lay_dot_thuc_hien() or lay_dot_phan_cong()

    hs = None
    if sv:
        if current_dot:
            hs = ho_so.objects.filter(sinh_vien=sv, dot=current_dot).select_related(
                "dot",
                "giang_vien_huong_dan__nguoi_dung",
                "giang_vien_huong_dan__bo_mon",
                "giang_vien_huong_dan__khoa"
            ).first()
        if not hs and current_dot is None and dot_id is None:
            hs = ho_so.objects.filter(sinh_vien=sv).select_related(
                "dot",
                "giang_vien_huong_dan__nguoi_dung",
                "giang_vien_huong_dan__bo_mon",
                "giang_vien_huong_dan__khoa"
            ).order_by("-id").first()

    # Kiểm tra GVHD chính thức (UC11)
    da_co_gvhd = False
    gvhd_ho_ten = None
    gvhd_ma_cb = None
    gvhd_bo_mon = None
    gvhd_email = None
    gvhd_sdt = None

    if hs and hs.giang_vien_huong_dan:
        gv = hs.giang_vien_huong_dan
        da_co_gvhd = True
        gvhd_ho_ten = f"{gv.hoc_vi or ''} {gv.nguoi_dung.ho_ten}".strip()
        gvhd_ma_cb = gv.ma_can_bo
        gvhd_bo_mon = gv.bo_mon.ten_bo_mon if gv.bo_mon else "Chưa cập nhật bộ môn"
        gvhd_email = gv.nguoi_dung.email or ""
        gvhd_sdt = gv.nguoi_dung.so_dien_thoai or ""

    trang_thai_text = hs.get_trang_thai_display() if hs else "Chưa có hồ sơ"

    thong_tin_sv = {
        "ho_ten": sv.nguoi_dung.ho_ten if sv else "",
        "ma_sv": sv.ma_sinh_vien if sv else "",
        "lop": (sv.lop or "Chưa cập nhật lớp") if sv else "",
        "khoa": sv.khoa.ten_khoa if (sv and sv.khoa) else "Chưa cập nhật khoa",
        "da_co_gvhd": da_co_gvhd,
        "gvhd_ho_ten": gvhd_ho_ten,
        "gvhd_ma_cb": gvhd_ma_cb,
        "gvhd_bo_mon": gvhd_bo_mon,
        "gvhd_email": gvhd_email,
        "gvhd_sdt": gvhd_sdt,
        "trang_thai_ho_so": hs.trang_thai if hs else None,
        "trang_thai_text": trang_thai_text,
    }

    persona_name = thong_tin_sv["ho_ten"]
    persona_code = thong_tin_sv["ma_sv"]
    words = persona_name.split()
    persona_avatar = "".join([w[0].upper() for w in words[-2:]]) if len(words) >= 2 else (words[0][:2].upper() if words else "SV")

    # Đề tài hiện tại của sinh viên (Sprint 3)
    dt_obj = de_tai.objects.filter(ho_so=hs).order_by("-id").first() if hs else None
    if dt_obj:
        de_tai_cua_toi = {
            "id": dt_obj.id,
            "ten_de_tai": dt_obj.ten_de_tai,
            "mo_ta": dt_obj.mo_ta,
            "nguon": dt_obj.nguon,
            "nguon_text": "Sinh viên tự đề xuất" if dt_obj.nguon == DeTaiNguon.SV_DE_XUAT else "Chọn từ gợi ý của GVHD",
            "trang_thai": dt_obj.trang_thai,
            "trang_thai_text": dt_obj.get_trang_thai_display(),
            "gop_y": dt_obj.gop_y_cua_gv,
            "ngay_nop": dt_obj.ngay_gui.strftime("%d/%m/%Y") if dt_obj.ngay_gui else "--",
            "ngay_chot": dt_obj.ngay_chot.strftime("%d/%m/%Y") if dt_obj.ngay_chot else None,
            "tep_minh_hoa": list(dt_obj.cac_tep_minh_hoa.all()),
        }
    else:
        de_tai_cua_toi = None

    # Ngân hàng đề tài gợi ý của GVHD phụ trách sinh viên này (UC13)
    de_tai_goi_y_list = lay_de_tai_goi_y_cho_sinh_vien(hs) if hs else []

    # Thông tin nơi thực tập & Lịch sử nộp minh chứng (Sprint 4 - UC16)
    noi_thuc_tap_obj = lay_thong_tin_noi_thuc_tap_cua_ho_so(hs) if hs else None
    danh_sach_minh_chung = lay_danh_sach_minh_chung_cua_ho_so(hs) if hs else []
    dot_target = current_dot or (hs.dot if hs else None)
    mocs_tien_do = list(lay_mocs_tien_do_cua_dot(dot_target)) if dot_target else []
    _bay_gio = timezone.now()
    for _moc in mocs_tien_do:
        # Mốc chưa đến ngày mở thì không cho chọn trong form nộp minh chứng.
        _moc.chua_mo = bool(_moc.ngay_mo and _moc.ngay_mo > _bay_gio)

    return {
        "sinh_vien": sv,
        "ho_so": hs,
        "current_dot": current_dot or (hs.dot if hs else None),
        "thong_tin_sv": thong_tin_sv,
        "de_tai_cua_toi": de_tai_cua_toi,
        "de_tai_goi_y_list": de_tai_goi_y_list,
        "noi_thuc_tap_obj": noi_thuc_tap_obj,
        "danh_sach_minh_chung": danh_sach_minh_chung,
        "mocs_tien_do": mocs_tien_do,
        # Cả Thực tập tốt nghiệp và Thực tập chuyên ngành đều có đơn vị thực tập.
        "la_dot_thuc_tap": bool(dot_target),
        "co_the_nop_minh_chung": bool(
            hs
            and hs.trang_thai == HoSoTrangThai.DANG_THUC_HIEN
            and hs.dot.trang_thai == DotTrangThai.THUC_HIEN
        ),
        # Khai báo đơn vị thực tập mở từ giai đoạn Chốt đề tài (xem thuchien.services.progress_service).
        "co_the_cap_nhat_noi_thuc_tap": bool(
            hs
            and hs.trang_thai in (HoSoTrangThai.CHO_CHOT_DE_TAI, HoSoTrangThai.DANG_THUC_HIEN)
            and hs.dot.trang_thai in (DotTrangThai.CHOT_DE_TAI, DotTrangThai.THUC_HIEN)
        ),
        "co_the_dang_ky_de_tai": bool(
            hs
            and hs.trang_thai == HoSoTrangThai.CHO_CHOT_DE_TAI
            and hs.dot.trang_thai == DotTrangThai.CHOT_DE_TAI
        ),
        "persona_name": persona_name,
        "persona_code": persona_code,
        "persona_avatar": persona_avatar,
        "persona_role_display": "Sinh viên",
    }
