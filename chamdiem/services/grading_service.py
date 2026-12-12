"""Business rules for lecturer scoring workflows (UC20, UC21, UC23, UC24, UC31)."""
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from chamdiem.models import diem_thanh_phan, phan_cong_cham, xac_minh_noi_thuc_tap
from dots.selectors import dot_co_thanh_phan_diem
from core.constants import (
    DiemThanhPhanTrangThai, DotTrangThai, HoSoTrangThai, KetQuaXacMinh,
    LyDoXacMinh, ThanhPhanDiem,
)
from core.state import chuyen_trang_thai_ho_so
from dots.models import dot_trong_so
from hoso.models import ho_so
from hethong.models import nhat_ky_he_thong, thong_bao


class GradingValidationError(Exception):
    """Raised when a grading action violates role, lifecycle, or score rules."""


HD_COMPONENTS = {ThanhPhanDiem.HUONG_DAN, ThanhPhanDiem.NOI_THUC_TAP}
def _authorize_component(dossier, lecturer, component):
    if dossier.dot.trang_thai != DotTrangThai.CHAM_DIEM:
        raise GradingValidationError("Đợt chưa mở giai đoạn chấm điểm.")
    if component in HD_COMPONENTS:
        if dossier.giang_vien_huong_dan_id != lecturer.id:
            raise GradingValidationError("Chỉ giảng viên hướng dẫn của hồ sơ này mới được nhập điểm.")
        if dossier.trang_thai != HoSoTrangThai.CHAM_HUONG_DAN:
            raise GradingValidationError("Hồ sơ chưa đến giai đoạn chấm của giảng viên hướng dẫn.")
        if component == ThanhPhanDiem.NOI_THUC_TAP and not dot_co_thanh_phan_diem(dossier.dot, component):
            raise GradingValidationError("Đợt này không có thành phần điểm đơn vị thực tập.")
        return

    if dossier.trang_thai != HoSoTrangThai.CHO_PHAN_BIEN:
        raise GradingValidationError("Hồ sơ chưa đến giai đoạn phản biện hoặc hội đồng.")
    if component == ThanhPhanDiem.PHAN_BIEN:
        if not phan_cong_cham.objects.filter(
            ho_so=dossier, loai=component, giang_vien=lecturer
        ).exists():
            raise GradingValidationError("Bạn không được phân công phản biện hồ sơ này.")
    elif component == ThanhPhanDiem.HOI_DONG:
        assignments = phan_cong_cham.objects.filter(
            ho_so=dossier, loai=component
        ).values_list("hoi_dong_id", flat=True)
        if not assignments or not lecturer.cac_hoi_dong_tham_gia.filter(
            hoi_dong_id__in=assignments
        ).exists():
            raise GradingValidationError("Bạn không phải thành viên hội đồng được phân công cho hồ sơ này.")
    else:
        raise GradingValidationError("Thành phần điểm không hợp lệ.")


@transaction.atomic
def luu_diem_thanh_phan(
    *, ho_so_obj, giang_vien_obj, thanh_phan, diem, nhan_xet="",
    gui_diem=False, da_doi_chieu_ban_goc=False, ngay_doi_chieu=None,
    ip_address=None,
):
    """Create/update a draft score or submit it permanently after validating gates."""
    try:
        score = Decimal(str(diem)) if diem not in (None, "") else None
    except (InvalidOperation, ValueError):
        raise GradingValidationError("Điểm phải là số từ 0 đến 10.")
    if score is None or score < 0 or score > 10:
        raise GradingValidationError("Điểm phải nằm trong khoảng từ 0 đến 10.")
    if score != score.quantize(Decimal("0.01")):
        raise GradingValidationError("Điểm chỉ được nhập tối đa hai chữ số thập phân.")
    if len(nhan_xet or "") > 10000:
        raise GradingValidationError("Nhận xét quá dài.")

    try:
        dossier = ho_so.objects.select_for_update().select_related("dot", "sinh_vien").get(pk=ho_so_obj.pk)
    except ho_so.DoesNotExist:
        raise GradingValidationError("Không tìm thấy hồ sơ cần chấm.")
    _authorize_component(dossier, giang_vien_obj, thanh_phan)

    verification = None
    if thanh_phan == ThanhPhanDiem.NOI_THUC_TAP:
        verification, _ = xac_minh_noi_thuc_tap.objects.get_or_create(ho_so=dossier)
        if da_doi_chieu_ban_goc:
            if not ngay_doi_chieu and not verification.ngay_doi_chieu:
                raise GradingValidationError("Vui lòng nhập ngày đã đối chiếu bản gốc.")
            verification.da_doi_chieu_ban_goc = True
            verification.ngay_doi_chieu = ngay_doi_chieu or verification.ngay_doi_chieu
            verification.nguoi_doi_chieu = giang_vien_obj
            verification.save(update_fields=["da_doi_chieu_ban_goc", "ngay_doi_chieu", "nguoi_doi_chieu"])
        if not verification.da_doi_chieu_ban_goc:
            raise GradingValidationError("Cần xác nhận đã đối chiếu bản gốc trước khi nhập điểm nơi thực tập.")
        if gui_diem and verification.can_xac_minh and not verification.ket_qua_xac_minh:
            raise GradingValidationError("Hồ sơ được chọn xác minh cần có kết quả xác minh trước khi gửi điểm.")

    weights = {}
    if gui_diem:
        configured_weight = dot_trong_so.objects.filter(
            dot=dossier.dot, thanh_phan=thanh_phan
        ).values_list("trong_so", flat=True).first()
        if configured_weight is None or configured_weight <= 0:
            raise GradingValidationError("Thành phần điểm này chưa có trọng số dương trong cấu hình của đợt.")
    if gui_diem and thanh_phan in HD_COMPONENTS:
        weights = dict(dot_trong_so.objects.filter(dot=dossier.dot).values_list("thanh_phan", "trong_so"))
        if ThanhPhanDiem.HUONG_DAN not in weights or weights[ThanhPhanDiem.HUONG_DAN] <= 0:
            raise GradingValidationError("Đợt chưa có trọng số hợp lệ cho điểm hướng dẫn; chưa thể gửi phiếu.")

    row, _ = diem_thanh_phan.objects.select_for_update().get_or_create(
        ho_so=dossier, thanh_phan=thanh_phan, nguoi_cham=giang_vien_obj,
        defaults={"diem": score, "nhan_xet": nhan_xet or ""},
    )
    if row.trang_thai == DiemThanhPhanTrangThai.DA_GUI:
        raise GradingValidationError("Điểm đã gửi chính thức và đang bị khóa.")
    row.diem = score
    row.nhan_xet = nhan_xet or ""
    if gui_diem:
        row.trang_thai = DiemThanhPhanTrangThai.DA_GUI
        row.ngay_gui = timezone.now()
    row.save()

    if gui_diem and thanh_phan in HD_COMPONENTS:
        required = {key for key, value in weights.items() if key in HD_COMPONENTS and value > 0}
        submitted = set(diem_thanh_phan.objects.filter(
            ho_so=dossier, nguoi_cham=giang_vien_obj,
            thanh_phan__in=required, trang_thai=DiemThanhPhanTrangThai.DA_GUI,
        ).values_list("thanh_phan", flat=True))
        if required.issubset(submitted) and dossier.trang_thai == HoSoTrangThai.CHAM_HUONG_DAN:
            chuyen_trang_thai_ho_so(
                ho_so_obj=dossier,
                trang_thai_moi=HoSoTrangThai.CHO_PHAN_BIEN,
                nguoi_thuc_hien=giang_vien_obj.nguoi_dung,
                ly_do="Giảng viên hướng dẫn đã gửi đủ các thành phần điểm được giao.",
                ip_address=ip_address,
            )

    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=giang_vien_obj.nguoi_dung,
        hanh_dong="GUI_DIEM_THANH_PHAN" if gui_diem else "LUU_NHAP_DIEM_THANH_PHAN",
        doi_tuong_loai="diem_thanh_phan", doi_tuong_id=row.id,
        mo_ta=f"{'Gửi' if gui_diem else 'Lưu nháp'} điểm thành phần {row.get_thanh_phan_display()} cho hồ sơ #{dossier.id}.",
        dia_chi_ip=ip_address, thoi_gian=timezone.now(),
    )
    return row


@transaction.atomic
def ghi_nhan_xac_minh_noi_thuc_tap(*, ho_so_obj, giang_vien_obj, ket_qua, ghi_chu="",
                                   da_doi_chieu_ban_goc=False, ngay_doi_chieu=None, ip_address=None):
    """Record the outcome of the workplace verification (UC31)."""
    if ket_qua not in KetQuaXacMinh.values:
        raise GradingValidationError("Kết quả xác minh không hợp lệ.")
    dossier = ho_so.objects.select_for_update().select_related("dot").get(pk=ho_so_obj.pk)
    _authorize_component(dossier, giang_vien_obj, ThanhPhanDiem.HUONG_DAN)
    if not dot_co_thanh_phan_diem(dossier.dot, ThanhPhanDiem.NOI_THUC_TAP):
        raise GradingValidationError("Xác minh nơi thực tập chỉ áp dụng cho đợt có điểm đơn vị thực tập.")
    note = (ghi_chu or "").strip()
    if not note:
        raise GradingValidationError("Vui lòng ghi chú cách thức hoặc nội dung xác minh.")
    if len(note) > 1000:
        raise GradingValidationError("Ghi chú xác minh không được dài quá 1.000 ký tự.")
    record, _ = xac_minh_noi_thuc_tap.objects.get_or_create(ho_so=dossier)
    notify_dean = (
        ket_qua == KetQuaXacMinh.NGHI_VAN
        and record.ket_qua_xac_minh != KetQuaXacMinh.NGHI_VAN
    )
    if da_doi_chieu_ban_goc:
        if not ngay_doi_chieu and not record.ngay_doi_chieu:
            raise GradingValidationError("Vui lòng nhập ngày đã đối chiếu bản gốc.")
        record.da_doi_chieu_ban_goc = True
        record.ngay_doi_chieu = ngay_doi_chieu or record.ngay_doi_chieu
        record.nguoi_doi_chieu = giang_vien_obj
    if not record.da_doi_chieu_ban_goc:
        raise GradingValidationError("Cần đối chiếu bản gốc trước khi ghi nhận kết quả xác minh.")
    record.can_xac_minh = True
    if ket_qua == KetQuaXacMinh.NGHI_VAN or not record.ly_do_can_xac_minh:
        record.ly_do_can_xac_minh = LyDoXacMinh.NGHI_VAN
    record.ket_qua_xac_minh = ket_qua
    record.ngay_xac_minh = timezone.localdate()
    record.ghi_chu = note
    record.save()
    if notify_dean:
        dean_roles = dossier.dot.khoa  # keep notification scope tied to the owning faculty
        from accounts.models import nguoi_dung_vai_tro
        from core.constants import MaVaiTro
        today = timezone.localdate()
        recipients = nguoi_dung_vai_tro.objects.filter(
            vai_tro__ma_vai_tro=MaVaiTro.TRUONG_KHOA,
            nguoi_dung__trang_thai="HOAT_DONG",
            khoa_id=dean_roles.id,
            hieu_luc_tu__lte=today,
        ).filter(Q(hieu_luc_den__isnull=True) | Q(hieu_luc_den__gte=today))
        recipients = recipients.values_list("nguoi_dung_id", flat=True).distinct()
        for recipient_id in recipients:
            thong_bao.objects.create(
                nguoi_nhan_id=recipient_id, loai="XAC_MINH_NGHI_VAN",
                tieu_de="Cần xem xét kết quả xác minh nơi thực tập",
                noi_dung=f"Hồ sơ sinh viên {dossier.sinh_vien.ma_sinh_vien} có kết quả xác minh cần xem xét.",
                duong_dan_dieu_huong=f"/chamdiem/{dossier.dot_id}/?tab=matrix",
            )
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=giang_vien_obj.nguoi_dung, hanh_dong="XAC_MINH_DIEM_NOI_THUC_TAP",
        doi_tuong_loai="xac_minh_noi_thuc_tap", doi_tuong_id=record.id,
        mo_ta=f"Cập nhật kết quả xác minh nơi thực tập cho hồ sơ #{dossier.id}.",
        dia_chi_ip=ip_address, thoi_gian=timezone.now(),
    )
    return record
