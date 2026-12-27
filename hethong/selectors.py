"""Permission-scoped read models for Sprint 6 and system audit administration."""
from django.utils.dateparse import parse_date

from chamdiem.models import ket_qua_ho_so
from chamdiem.services.finalization_service import danh_gia_ket_qua_ho_so
from accounts.selectors import get_nguoi_dung_for_user
from accounts.models import nguoi_dung
from core.constants import HoSoTrangThai
from hethong.models import nhat_ky_he_thong
from hoso.models import ho_so


AUDIT_ACTION_LABELS = {
    "CAP_NHAT_CAU_HINH_DOT": "Cập nhật cấu hình đợt",
    "XAC_NHAN_DANH_SACH_SINH_VIEN": "Xác nhận danh sách sinh viên",
    "DONG_BO_DIEM_USMART": "Đồng bộ dữ liệu học tập",
    "CHAY_THUAT_TOAN_SNAKE_DRAFT": "Tạo bản phân công dự thảo",
    "GAN_GVHD_THU_CONG": "Phân công giảng viên hướng dẫn",
    "GUI_BAN_PHAN_CONG_CHO_GV": "Gửi phân công để xác nhận",
    "TAO_DE_TAI_GOI_Y": "Tạo đề tài gợi ý",
    "DOI_TRANG_THAI_DE_TAI_GOI_Y": "Cập nhật đề tài gợi ý",
    "CHON_DE_TAI_GOI_Y": "Chọn đề tài gợi ý",
    "DE_XUAT_DE_TAI": "Đề xuất đề tài",
    "TRA_LAI_DE_TAI": "Yêu cầu chỉnh sửa đề tài",
    "NOP_MINH_CHUNG": "Nộp minh chứng tiến độ",
    "CAP_NHAT_NOI_THUC_TAP": "Cập nhật thông tin nơi thực tập",
    "NHAN_XET_MINH_CHUNG": "Nhận xét minh chứng",
    "NHAC_TIEN_DO_HANG_LOAT": "Gửi nhắc nhở tiến độ",
    "CHOT_KET_QUA_HO_SO": "Tổng hợp kết quả hồ sơ",
    "GUI_DIEM_THANH_PHAN": "Gửi phiếu đánh giá",
    "XAC_MINH_DIEM_NOI_THUC_TAP": "Xác minh kết quả thực tập",
    "NOP_BAO_CAO_CUOI": "Nộp báo cáo cuối",
    "TAO_DANH_TINH_NGUOI_DUNG": "Tạo tài khoản",
    "MO_KHOA_TAI_KHOAN": "Mở khóa tài khoản",
    "DANG_NHAP_SAI": "Nhập sai mật khẩu",
    "KHOA_DO_DANG_NHAP_SAI": "Tự khóa do nhập sai mật khẩu",
    "CAP_NHAT_TRANG_THAI_TAI_KHOAN": "Cập nhật trạng thái tài khoản",
    "GAN_VAI_TRO": "Gán vai trò",
    "CAP_NHAT_HIEU_LUC_VAI_TRO": "Cập nhật thời hạn vai trò",
    "TAO_KHOA": "Tạo khoa",
    "CAP_NHAT_KHOA": "Cập nhật khoa",
    "MO_HOAT_DONG_KHOA": "Kích hoạt khoa",
    "NGUNG_HOAT_DONG_KHOA": "Ngừng hoạt động khoa",
    "TAO_BO_MON": "Tạo bộ môn",
    "CAP_NHAT_BO_MON": "Cập nhật bộ môn",
    "MO_HOAT_DONG_BO_MON": "Kích hoạt bộ môn",
    "NGUNG_HOAT_DONG_BO_MON": "Ngừng hoạt động bộ môn",
    "CAP_NHAT_TRONG_SO_DIEM": "Cập nhật cấu hình đợt",
    "CHUYEN_TRANG_THAI_DOT": "Chuyển giai đoạn đợt",
    "CHUYEN_TRANG_THAI_HO_SO": "Cập nhật giai đoạn hồ sơ",
    "LUU_NHAP_DIEM_THANH_PHAN": "Lưu nháp phiếu đánh giá",
}
AUDIT_OBJECT_LABELS = {
    "nguoi_dung": "Tài khoản",
    "auth_user": "Tài khoản",
    "khoa": "Khoa",
    "bo_mon": "Bộ môn",
    "dot": "Đợt thực tập",
    "ho_so": "Hồ sơ sinh viên",
    "ban_phan_cong": "Bản phân công",
    "phan_cong_huong_dan": "Phân công hướng dẫn",
    "de_tai": "Đề tài",
    "minh_chung": "Minh chứng",
    "diem_thanh_phan": "Phiếu đánh giá",
    "hoi_dong": "Hội đồng",
    "lan_nhap_danh_sach": "Lần nhập danh sách",
    "thong_tin_noi_thuc_tap": "Thông tin nơi thực tập",
    "nhan_xet_minh_chung": "Nhận xét minh chứng",
    "de_tai_goi_y": "Đề tài gợi ý",
    "xac_minh_noi_thuc_tap": "Xác minh nơi thực tập",
    "ket_qua_ho_so": "Kết quả hồ sơ",
}


def lay_nhat_ky_quan_tri(*, nguoi_dung_id="", hanh_dong="", tu_ngay="", den_ngay=""):
    """Return sanitized audit rows. Free-form descriptions/IPs are deliberately omitted."""
    queryset = nhat_ky_he_thong.objects.select_related("nguoi_thuc_hien")
    actors = nguoi_dung.objects.filter(cac_nhat_ky_da_ghi__isnull=False).distinct().order_by("ho_ten")
    action_choices = []
    seen_actions = set()
    for action in nhat_ky_he_thong.objects.order_by().values_list("hanh_dong", flat=True).distinct():
        if action in AUDIT_ACTION_LABELS and action not in seen_actions:
            action_choices.append((action, AUDIT_ACTION_LABELS[action]))
            seen_actions.add(action)
    if nguoi_dung_id and str(nguoi_dung_id).isdigit():
        queryset = queryset.filter(nguoi_thuc_hien_id=int(nguoi_dung_id))
    if hanh_dong in AUDIT_ACTION_LABELS:
        queryset = queryset.filter(hanh_dong=hanh_dong)
    start_date = parse_date(tu_ngay) if tu_ngay else None
    end_date = parse_date(den_ngay) if den_ngay else None
    if start_date:
        queryset = queryset.filter(thoi_gian__date__gte=start_date)
    if end_date:
        queryset = queryset.filter(thoi_gian__date__lte=end_date)
    rows = queryset.order_by("-thoi_gian", "-id").values(
        "thoi_gian", "nguoi_thuc_hien__ho_ten", "hanh_dong", "doi_tuong_loai",
    )
    return rows, actors, action_choices


def lay_du_lieu_tong_hop_dot(dot_obj):
    """Build the dean's score matrix from actual dossiers and persisted results."""
    dossiers = ho_so.objects.filter(dot=dot_obj).select_related(
        "sinh_vien__nguoi_dung", "giang_vien_huong_dan__nguoi_dung", "de_tai_hien_tai",
    ).prefetch_related("cac_diem_thanh_phan__nguoi_cham__nguoi_dung").order_by(
        "sinh_vien__ma_sinh_vien"
    )
    rows = []
    for index, dossier in enumerate(dossiers, start=1):
        saved = ket_qua_ho_so.objects.filter(ho_so=dossier).first()
        if saved:
            components = saved.trong_so_su_dung.get("thanh_phan", [])
            preview = {
                "du_dieu_kien": True,
                "diem_cuoi": saved.diem_cuoi,
                "thanh_phan": components,
                "errors": [],
            }
        else:
            preview = danh_gia_ket_qua_ho_so(dossier)
        rows.append({
            "stt": index,
            "ho_so": dossier,
            "sinh_vien": dossier.sinh_vien,
            "ket_qua": saved,
            "thanh_phan": preview["thanh_phan"],
            "diem_cuoi": preview["diem_cuoi"],
            "loi_chua_du": preview["errors"],
            "du_dieu_kien": bool(
                not saved
                and dossier.trang_thai == HoSoTrangThai.CHO_PHAN_BIEN
                and preview["du_dieu_kien"]
            ),
            "da_chot": bool(saved),
        })

    total = len(rows)
    eligible = sum(row["du_dieu_kien"] for row in rows)
    archived = sum(row["da_chot"] for row in rows)
    return {
        "danh_sach_ket_qua": rows,
        "kpi": {
            "tong_ho_so": total,
            "du_dieu_kien": eligible,
            "da_luu": archived,
            "can_hoan_thien": total - eligible - archived,
        },
    }


def lay_ket_qua_sinh_vien(user, ho_so_obj):
    """Expose only the logged-in student's already finalized result."""
    identity = get_nguoi_dung_for_user(user)
    if (
        not identity
        or not ho_so_obj
        or ho_so_obj.sinh_vien.nguoi_dung_id != identity.id
        or ho_so_obj.trang_thai != HoSoTrangThai.HOAN_TAT
    ):
        return None
    result = ket_qua_ho_so.objects.filter(
        ho_so_id=ho_so_obj.id,
        ho_so__sinh_vien__nguoi_dung_id=identity.id,
        ho_so__trang_thai=HoSoTrangThai.HOAN_TAT,
        da_luu_tru=True,
    ).first()
    if not result:
        return None
    return {
        "diem_cuoi": result.diem_cuoi,
        "ngay_chot": result.ngay_chot,
        "thanh_phan": result.trong_so_su_dung.get("thanh_phan", []),
    }
