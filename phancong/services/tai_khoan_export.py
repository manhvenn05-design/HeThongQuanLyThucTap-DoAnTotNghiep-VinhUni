"""
Xuất danh sách tài khoản sinh viên kèm mật khẩu tạm sau khi công bố phân công chính thức.
Mỗi GVHD một sheet để Trưởng khoa gửi GVHD phát cho nhóm sinh viên của mình.
"""
import re
from io import BytesIO

import openpyxl
from django.http import HttpResponse
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from accounts.mat_khau_services import cap_mat_khau_tam
from core.constants import BanPhanCongTrangThai
from hoso.models import ho_so

_COT = ["STT", "Tên đăng nhập (Mã SV)", "Họ và tên", "Lớp", "Mật khẩu tạm", "Ghi chú"]
_DO_RONG = [6, 22, 28, 14, 18, 46]


def _ten_sheet(gv, da_dung: set) -> str:
    ten = f"{gv.ma_can_bo} {gv.nguoi_dung.ho_ten}"
    ten = re.sub(r"[\[\]:*?/\\]", " ", ten)[:31].strip()
    goc, i = ten, 2
    while ten in da_dung:
        ten = f"{goc[:28]} {i}"
        i += 1
    da_dung.add(ten)
    return ten


def _ghi_bang(ws, tieu_de, dong_phu, cac_dong):
    vien = Side(style="thin", color="CBD5E1")
    ws.append([tieu_de])
    ws["A1"].font = Font(size=13, bold=True, color="0F172A")
    ws.append([dong_phu])
    ws["A2"].font = Font(size=10, italic=True, color="475569")
    ws.append([])
    ws.append(_COT)
    for o in ws[4]:
        o.font = Font(bold=True, color="FFFFFF")
        o.fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        o.alignment = Alignment(horizontal="center", vertical="center")
    for i, dong in enumerate(cac_dong, start=1):
        ws.append([i, *dong])
        for o in ws[ws.max_row]:
            o.border = Border(left=vien, right=vien, top=vien, bottom=vien)
        ws.cell(row=ws.max_row, column=5).font = Font(name="Consolas", bold=True)
    for idx, w in enumerate(_DO_RONG, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(idx)].width = w


def xuat_tai_khoan_sinh_vien(ban_phan_cong_obj, *, nguoi_thuc_hien, ip_address=None):
    """Cấp mật khẩu tạm (nếu cần) cho sinh viên của đợt và trả về file Excel. Chỉ sau khi công bố."""
    if ban_phan_cong_obj.trang_thai != BanPhanCongTrangThai.DA_CONG_BO:
        raise ValueError("Chỉ tải được tài khoản sinh viên sau khi công bố phân công chính thức.")
    dot_obj = ban_phan_cong_obj.dot

    cac_ho_so = list(
        ho_so.objects.filter(dot=dot_obj)
        .select_related("sinh_vien__nguoi_dung", "giang_vien_huong_dan__nguoi_dung")
        .order_by("giang_vien_huong_dan__ma_can_bo", "sinh_vien__ma_sinh_vien")
    )
    ket_qua = cap_mat_khau_tam(
        [hs.sinh_vien.nguoi_dung for hs in cac_ho_so],
        nguoi_thuc_hien=nguoi_thuc_hien,
        ip_address=ip_address,
        ly_do=f"Tải danh sách tài khoản sinh viên đợt {dot_obj.ma_dot}.",
    )
    theo_nd = {kq.nguoi_dung.id: kq for kq in ket_qua}

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Hướng dẫn"
    so_cap = sum(1 for kq in ket_qua if kq.mat_khau_tam)
    for dong in [
        [f"TÀI KHOẢN SINH VIÊN — {dot_obj.ten_dot} ({dot_obj.ma_dot})"],
        [],
        [f"Số tài khoản được cấp mật khẩu tạm trong lần tải này: {so_cap}/{len(ket_qua)}."],
        ["1. Mỗi sheet là nhóm sinh viên của một giảng viên hướng dẫn; gửi từng sheet cho đúng giảng viên."],
        ["2. Sinh viên đăng nhập bằng mã sinh viên và mật khẩu tạm, hệ thống bắt buộc đổi mật khẩu ngay."],
        ["3. Mỗi lần tải lại file, mật khẩu tạm của người chưa đổi sẽ được cấp mới; file cũ hết hiệu lực."],
        ["4. Không chia sẻ file này công khai. Xóa file sau khi đã phát xong."],
        ["5. Sinh viên đã tự đặt mật khẩu không bị cấp lại; quên mật khẩu thì liên hệ Quản trị hệ thống."],
    ]:
        ws.append(dong)
    ws["A1"].font = Font(size=13, bold=True)
    ws.column_dimensions["A"].width = 110

    def dong_cua(hs):
        kq = theo_nd[hs.sinh_vien.nguoi_dung.id]
        return [
            hs.sinh_vien.ma_sinh_vien,
            hs.sinh_vien.nguoi_dung.ho_ten,
            hs.sinh_vien.lop or "",
            kq.mat_khau_tam or "—",
            kq.ghi_chu,
        ]

    nhom = {}
    for hs in cac_ho_so:
        nhom.setdefault(hs.giang_vien_huong_dan_id, []).append(hs)
    da_dung = {"Hướng dẫn"}
    for gv_id, ds in nhom.items():
        gv = ds[0].giang_vien_huong_dan
        if gv is None:
            ws_gv = wb.create_sheet("Chưa có GVHD")
            tieu_de = "Sinh viên chưa có giảng viên hướng dẫn"
        else:
            ws_gv = wb.create_sheet(_ten_sheet(gv, da_dung))
            tieu_de = f"GVHD: {gv.hoc_vi or ''} {gv.nguoi_dung.ho_ten} ({gv.ma_can_bo})".replace("  ", " ")
        _ghi_bang(ws_gv, tieu_de, f"{dot_obj.ten_dot} — {len(ds)} sinh viên", [dong_cua(hs) for hs in ds])

    buf = BytesIO()
    wb.save(buf)
    resp = HttpResponse(
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = f'attachment; filename="Tai_khoan_sinh_vien_{dot_obj.ma_dot}.xlsx"'
    resp["Cache-Control"] = "no-store"
    return resp
