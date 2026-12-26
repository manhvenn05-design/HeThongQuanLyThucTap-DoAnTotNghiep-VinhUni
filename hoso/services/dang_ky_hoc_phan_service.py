"""
Tạo đợt hoàn chỉnh từ file đăng ký học phần của Phòng Đào tạo (UC03 + UC04 + UC05).

Mỗi đợt là một học phần thực tập (tốt nghiệp hoặc chuyên ngành). Sau khi sinh viên đăng ký
học phần, Phòng Đào tạo gửi file Excel có đủ: tên học phần, năm học, học kỳ, tuần học,
ngày bắt đầu/kết thúc và danh sách sinh viên. Trưởng khoa chỉ cần tải file lên:

1. doc_file_dang_ky(): đọc và kiểm tra file, KHÔNG ghi gì vào database.
2. tao_dot_tu_file_dang_ky(): trong một giao dịch, tạo đợt + mốc + trọng số theo loại học phần,
   nạp hồ sơ sinh viên hợp lệ, rồi chuyển đợt sang giai đoạn Phân công (qua core/state.py).

File chấp nhận hai cách trình bày: thông tin học phần ở các dòng đầu file ("Tên học phần: ...")
hoặc lặp lại ở từng dòng sinh viên (mỗi thông tin một cột). Một file chỉ chứa một học phần.
"""
import math
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from io import BytesIO
from typing import Optional

import openpyxl
from django.db import transaction
from django.utils import timezone

from core.constants import DotLoai, DotTrangThai, DongNhapTrangThai, LanNhapTrangThai, ThanhPhanDiem
from core.state import chuyen_trang_thai_dot
from dots.models import dot
from dots.services import (
    PRESETS_CONFIG,
    SO_TUAN_MAU_CHUAN,
    SO_TUAN_TUY_CHINH_MAX,
    SO_TUAN_TUY_CHINH_MIN,
    MAU_TUY_CHINH,
    TRONG_SO_MAC_DINH,
    mau_mac_dinh_cua_loai,
    tinh_moc_theo_so_tuan,
    truong_khoa_mo_dot_moi,
)
from hethong.models import nhat_ky_he_thong
from hoso.models import dong_nhap_danh_sach, lan_nhap_danh_sach
from hoso.services.excel_service import xac_nhan_nhap_danh_sach

SO_DONG_TOI_DA = 3000
SO_DONG_TIM_TIEU_DE = 40


class DangKyHocPhanError(Exception):
    """File đăng ký học phần không dùng được để tạo đợt."""


# ------------------------------------------------------------------ chuẩn hóa chữ
def _khong_dau(gia_tri) -> str:
    s = str(gia_tri or "").strip().lower().replace("đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[\s_]+", " ", s)
    return s.strip(" :.*")


# Nhãn thông tin học phần (so khớp nguyên nhãn sau khi bỏ dấu, chữ thường).
NHAN_HOC_PHAN = {
    "ten_hoc_phan": {"ten hoc phan", "hoc phan", "ten mon hoc"},
    "ma_hoc_phan": {"ma hoc phan", "ma hp", "ma mon hoc"},
    "lop_hoc_phan": {"lop hoc phan", "ma lop hoc phan", "nhom hoc phan"},
    "nam_hoc": {"nam hoc"},
    "hoc_ky": {"hoc ky", "ky hoc"},
    "tuan_bat_dau": {"tu tuan", "tuan bat dau"},
    "tuan_ket_thuc": {"den tuan", "tuan ket thuc"},
    "tuan_hoc": {"tuan hoc", "thoi gian hoc"},
    "ngay_bat_dau": {"ngay bat dau", "tu ngay", "ngay bat dau hoc"},
    "ngay_ket_thuc": {"ngay ket thuc", "den ngay", "ngay ket thuc hoc"},
}

# Tiêu đề cột của bảng sinh viên.
COT_SINH_VIEN = {
    "mssv": {"ma sinh vien", "mssv", "ma sv", "ma so sinh vien"},
    "ho_ten": {"ho va ten", "ho ten", "ho ten sinh vien", "ho va ten sinh vien"},
    "ho_dem": {"ho dem", "ho va dem", "ho va ten dem"},
    "ten": {"ten"},
    "lop": {"lop", "lop sinh hoat", "lop hanh chinh", "lop quan ly"},
    "ngay_sinh": {"ngay sinh"},
    "ngay_dang_ky": {"ngay dang ky", "ngay dk", "thoi gian dang ky"},
    "email": {"email", "thu dien tu"},
    "so_dien_thoai": {"so dien thoai", "dien thoai", "sdt"},
}


def _tim_truong(nhan: str, bang: dict) -> Optional[str]:
    n = _khong_dau(nhan)
    for truong, cac_nhan in bang.items():
        if n in cac_nhan:
            return truong
    return None


# ------------------------------------------------------------------ đọc giá trị
def _doc_ngay(gia_tri) -> Optional[date]:
    if gia_tri is None or gia_tri == "":
        return None
    if isinstance(gia_tri, datetime):
        return gia_tri.date()
    if isinstance(gia_tri, date):
        return gia_tri
    if isinstance(gia_tri, (int, float)) and 20000 < gia_tri < 80000:  # số ngày kiểu Excel
        return date(1899, 12, 30) + timedelta(days=int(gia_tri))
    s = str(gia_tri).strip()
    for dinh_dang in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, dinh_dang).date()
        except ValueError:
            pass
    return None


def _doc_so_nguyen(gia_tri) -> Optional[int]:
    if gia_tri is None:
        return None
    if isinstance(gia_tri, (int, float)):
        return int(gia_tri)
    m = re.search(r"\d+", str(gia_tri))
    return int(m.group()) if m else None


def _doc_nam_hoc(gia_tri) -> Optional[str]:
    m = re.search(r"(\d{4})\s*[-–/]\s*(\d{4})", str(gia_tri or ""))
    if not m or int(m.group(2)) != int(m.group(1)) + 1:
        return None
    return f"{m.group(1)}-{m.group(2)}"


def _doc_hoc_ky(gia_tri) -> Optional[int]:
    s = _khong_dau(gia_tri)
    if "he" in s.split():
        return 3
    so = _doc_so_nguyen(s)
    if so in (1, 2, 3):
        return so
    la_ma = {"i": 1, "ii": 2, "iii": 3}
    for tu in reversed(s.split()):
        if tu in la_ma:
            return la_ma[tu]
    return None


def _doc_loai(ten_hoc_phan) -> Optional[str]:
    s = _khong_dau(ten_hoc_phan)
    tot_nghiep, chuyen_nganh = "tot nghiep" in s, "chuyen nganh" in s
    if tot_nghiep and not chuyen_nganh:
        return DotLoai.DO_AN
    if chuyen_nganh and not tot_nghiep:
        return DotLoai.THUC_TAP
    return None


def _chu(gia_tri) -> str:
    if gia_tri is None:
        return ""
    if isinstance(gia_tri, float) and gia_tri.is_integer():
        gia_tri = int(gia_tri)
    return re.sub(r"\s+", " ", str(gia_tri)).strip()


# ------------------------------------------------------------------ kết quả đọc file
@dataclass
class ThongTinHocPhan:
    ten_hoc_phan: str = ""
    ma_hoc_phan: str = ""
    lop_hoc_phan: str = ""
    loai: Optional[str] = None
    nam_hoc: Optional[str] = None
    hoc_ky: Optional[int] = None
    tuan_bat_dau: Optional[int] = None
    tuan_ket_thuc: Optional[int] = None
    ngay_bat_dau: Optional[date] = None
    ngay_ket_thuc: Optional[date] = None

    @property
    def so_tuan(self) -> Optional[int]:
        if self.tuan_bat_dau is None or self.tuan_ket_thuc is None:
            return None
        return self.tuan_ket_thuc - self.tuan_bat_dau + 1

    @property
    def loai_label(self) -> str:
        return DotLoai(self.loai).label if self.loai else ""

    @property
    def ma_dot(self) -> str:
        tien_to = "TTTN" if self.loai == DotLoai.DO_AN else "TTCN"
        return f"{tien_to}-{self.nam_hoc}-HK{self.hoc_ky}"

    @property
    def ten_dot(self) -> str:
        ten_hk = "Học kỳ hè" if self.hoc_ky == 3 else f"Học kỳ {self.hoc_ky}"
        return f"{self.ten_hoc_phan} – {ten_hk}, năm học {self.nam_hoc}"[:200]

    @property
    def preset_key(self) -> str:
        return mau_mac_dinh_cua_loai(self.loai) if self.so_tuan == SO_TUAN_MAU_CHUAN else MAU_TUY_CHINH


@dataclass
class DongSinhVien:
    so_dong: int
    mssv: str
    ho_ten: str = ""
    lop: str = ""
    ngay_sinh: Optional[date] = None
    ngay_dang_ky: Optional[date] = None
    email: str = ""
    so_dien_thoai: str = ""
    trang_thai: str = DongNhapTrangThai.HOP_LE
    loi: str = ""

    @property
    def hop_le(self) -> bool:
        return self.trang_thai == DongNhapTrangThai.HOP_LE

    @property
    def trang_thai_label(self) -> str:
        return DongNhapTrangThai(self.trang_thai).label


@dataclass
class KetQuaDocFile:
    hoc_phan: ThongTinHocPhan = field(default_factory=ThongTinHocPhan)
    dong: list = field(default_factory=list)
    loi_chung: list = field(default_factory=list)

    @property
    def so_hop_le(self) -> int:
        return sum(1 for d in self.dong if d.hop_le)

    @property
    def so_loi(self) -> int:
        return len(self.dong) - self.so_hop_le

    @property
    def tao_duoc(self) -> bool:
        return not self.loi_chung and self.so_hop_le > 0


def lich_moc_du_kien(hoc_phan: ThongTinHocPhan):
    """Các mốc sẽ được sinh cho đợt (cùng công thức với dots.services._sinh_moc)."""
    if hoc_phan.preset_key in PRESETS_CONFIG:
        mocs = PRESETS_CONFIG[hoc_phan.preset_key]["mocs"]
    else:
        mocs = tinh_moc_theo_so_tuan(hoc_phan.so_tuan)
    bat_dau = datetime.combine(hoc_phan.ngay_bat_dau, time.min)
    ket_qua, mo = [], bat_dau
    for _ma, ten, _loai, tuan in mocs:
        han = bat_dau + timedelta(weeks=tuan)
        ket_qua.append({"ten": ten, "tuan": tuan, "ngay_mo": mo, "han_cuoi": han})
        mo = han
    return ket_qua


def trong_so_du_kien(loai):
    return [{"ten": ThanhPhanDiem(tp).label, "ty_le": ty_le} for tp, ty_le in TRONG_SO_MAC_DINH[loai]]


# ------------------------------------------------------------------ đọc file
def doc_file_dang_ky(nguon) -> KetQuaDocFile:
    """Đọc file .xlsx (đường dẫn hoặc file-like). Không ghi database."""
    kq = KetQuaDocFile()
    try:
        wb = openpyxl.load_workbook(nguon, data_only=True, read_only=True)
    except Exception:
        kq.loi_chung.append("Không đọc được file. Hãy dùng file Excel .xlsx do Phòng Đào tạo gửi.")
        return kq
    try:
        ws = wb.worksheets[0]
        cac_dong = []
        for idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
            if idx > SO_DONG_TOI_DA + SO_DONG_TIM_TIEU_DE:
                kq.loi_chung.append(f"File quá lớn (hơn {SO_DONG_TOI_DA} dòng).")
                return kq
            cac_dong.append(list(row))
    finally:
        wb.close()

    # 1. Dòng tiêu đề bảng sinh viên = dòng đầu tiên có cột "Mã sinh viên".
    dong_tieu_de = None
    for i, row in enumerate(cac_dong[:SO_DONG_TIM_TIEU_DE]):
        if any(_tim_truong(c, {"mssv": COT_SINH_VIEN["mssv"]}) for c in row if c is not None):
            dong_tieu_de = i
            break
    if dong_tieu_de is None:
        kq.loi_chung.append("Không tìm thấy dòng tiêu đề có cột 'Mã sinh viên' trong file.")
        return kq

    # 2. Thông tin học phần ở các dòng phía trên bảng ("Nhãn: giá trị" hoặc nhãn và giá trị ở ô kế bên).
    thong_tin = {}
    for row in cac_dong[:dong_tieu_de]:
        for j, o in enumerate(row):
            if o is None or isinstance(o, (int, float, date)):
                continue
            chu = str(o)
            if ":" in chu:
                nhan, _, gia_tri = chu.partition(":")
                truong = _tim_truong(nhan, NHAN_HOC_PHAN)
                if truong and gia_tri.strip():
                    thong_tin.setdefault(truong, gia_tri.strip())
                    continue
            truong = _tim_truong(chu, NHAN_HOC_PHAN)
            if truong:
                ke_ben = next((v for v in row[j + 1:] if v not in (None, "")), None)
                if ke_ben is not None:
                    thong_tin.setdefault(truong, ke_ben)

    # 3. Cột của bảng sinh viên (và cột học phần nếu file lặp thông tin ở từng dòng).
    cot_sv, cot_hp = {}, {}
    for j, o in enumerate(cac_dong[dong_tieu_de]):
        if o is None:
            continue
        truong = _tim_truong(o, COT_SINH_VIEN)
        if truong:
            cot_sv.setdefault(truong, j)
            continue
        truong = _tim_truong(o, NHAN_HOC_PHAN)
        if truong:
            cot_hp.setdefault(truong, j)

    def lay(row, j):
        return row[j] if j is not None and j < len(row) else None

    gia_tri_hp_theo_dong = {truong: set() for truong in cot_hp}
    da_gap = set()
    for so_dong, row in enumerate(cac_dong[dong_tieu_de + 1:], start=dong_tieu_de + 2):
        mssv = _chu(lay(row, cot_sv.get("mssv"))).upper()
        if not mssv:
            continue
        for truong, j in cot_hp.items():
            v = lay(row, j)
            if v not in (None, ""):
                gia_tri_hp_theo_dong[truong].add(v if isinstance(v, (date, datetime)) else _chu(v))
        ho_ten = _chu(lay(row, cot_sv.get("ho_ten")))
        if not ho_ten:
            ho_ten = " ".join(p for p in (_chu(lay(row, cot_sv.get("ho_dem"))), _chu(lay(row, cot_sv.get("ten")))) if p)
        d = DongSinhVien(
            so_dong=so_dong, mssv=mssv, ho_ten=ho_ten,
            lop=_chu(lay(row, cot_sv.get("lop"))),
            ngay_sinh=_doc_ngay(lay(row, cot_sv.get("ngay_sinh"))),
            ngay_dang_ky=_doc_ngay(lay(row, cot_sv.get("ngay_dang_ky"))),
            email=_chu(lay(row, cot_sv.get("email"))),
            so_dien_thoai=_chu(lay(row, cot_sv.get("so_dien_thoai"))),
        )
        loi = []
        if not re.fullmatch(r"[A-Z0-9]{4,20}", mssv):
            d.trang_thai = DongNhapTrangThai.LOI
            loi.append("Mã sinh viên không đúng định dạng")
        if not ho_ten:
            d.trang_thai = DongNhapTrangThai.LOI
            loi.append("Thiếu họ tên")
        if mssv in da_gap:
            d.trang_thai = DongNhapTrangThai.TRUNG
            loi.append("Trùng mã sinh viên với dòng phía trên")
        da_gap.add(mssv)
        d.loi = "; ".join(loi)
        kq.dong.append(d)

    for truong, cac_gia_tri in gia_tri_hp_theo_dong.items():
        if len(cac_gia_tri) > 1 and truong not in thong_tin:
            kq.loi_chung.append("File có nhiều học phần hoặc thông tin học phần không thống nhất giữa các dòng; "
                                "mỗi file chỉ được chứa một học phần.")
            break
        if len(cac_gia_tri) == 1:
            thong_tin.setdefault(truong, next(iter(cac_gia_tri)))

    _kiem_tra_hoc_phan(kq, thong_tin)
    if not kq.dong:
        kq.loi_chung.append("File không có dòng sinh viên nào.")
    elif kq.so_hop_le == 0:
        kq.loi_chung.append("Không có dòng sinh viên hợp lệ nào.")
    return kq


def _kiem_tra_hoc_phan(kq: KetQuaDocFile, tt: dict):
    hp, loi = kq.hoc_phan, kq.loi_chung
    hp.ten_hoc_phan = _chu(tt.get("ten_hoc_phan"))
    hp.ma_hoc_phan = _chu(tt.get("ma_hoc_phan"))
    hp.lop_hoc_phan = _chu(tt.get("lop_hoc_phan"))

    if not hp.ten_hoc_phan:
        loi.append("Thiếu tên học phần.")
    else:
        hp.loai = _doc_loai(hp.ten_hoc_phan)
        if not hp.loai:
            loi.append(f"Tên học phần '{hp.ten_hoc_phan}' không cho biết là Thực tập tốt nghiệp hay Thực tập chuyên ngành.")

    hp.nam_hoc = _doc_nam_hoc(tt.get("nam_hoc"))
    if not hp.nam_hoc:
        loi.append("Thiếu hoặc sai năm học (dạng 2026-2027).")
    hp.hoc_ky = _doc_hoc_ky(tt.get("hoc_ky"))
    if not hp.hoc_ky:
        loi.append("Thiếu hoặc sai học kỳ (1, 2 hoặc hè).")

    hp.tuan_bat_dau = _doc_so_nguyen(tt.get("tuan_bat_dau"))
    hp.tuan_ket_thuc = _doc_so_nguyen(tt.get("tuan_ket_thuc"))
    if (hp.tuan_bat_dau is None or hp.tuan_ket_thuc is None) and tt.get("tuan_hoc") is not None:
        so = [int(x) for x in re.findall(r"\d+", str(tt["tuan_hoc"]))]
        if len(so) >= 2:
            hp.tuan_bat_dau, hp.tuan_ket_thuc = so[0], so[1]
    hp.ngay_bat_dau = _doc_ngay(tt.get("ngay_bat_dau"))
    hp.ngay_ket_thuc = _doc_ngay(tt.get("ngay_ket_thuc"))

    if hp.tuan_bat_dau is None or hp.tuan_ket_thuc is None:
        loi.append("Thiếu tuần học (từ tuần … đến tuần …).")
    elif hp.tuan_ket_thuc < hp.tuan_bat_dau:
        loi.append("Tuần kết thúc nhỏ hơn tuần bắt đầu.")
    if not hp.ngay_bat_dau or not hp.ngay_ket_thuc:
        loi.append("Thiếu hoặc sai ngày bắt đầu / ngày kết thúc (dạng dd/mm/yyyy).")
    elif hp.ngay_ket_thuc <= hp.ngay_bat_dau:
        loi.append("Ngày kết thúc phải sau ngày bắt đầu.")

    so_tuan = hp.so_tuan
    if so_tuan and so_tuan > 0 and hp.ngay_bat_dau and hp.ngay_ket_thuc and hp.ngay_ket_thuc > hp.ngay_bat_dau:
        so_tuan_theo_ngay = math.ceil(((hp.ngay_ket_thuc - hp.ngay_bat_dau).days + 1) / 7)
        if so_tuan_theo_ngay != so_tuan:
            loi.append(f"Tuần học ({hp.tuan_bat_dau}–{hp.tuan_ket_thuc}: {so_tuan} tuần) không khớp với khoảng ngày "
                       f"{hp.ngay_bat_dau:%d/%m/%Y}–{hp.ngay_ket_thuc:%d/%m/%Y} ({so_tuan_theo_ngay} tuần).")
        elif so_tuan != SO_TUAN_MAU_CHUAN and not SO_TUAN_TUY_CHINH_MIN <= so_tuan <= SO_TUAN_TUY_CHINH_MAX:
            loi.append(f"Học phần kéo dài {so_tuan} tuần; hệ thống hỗ trợ {SO_TUAN_TUY_CHINH_MIN}–{SO_TUAN_TUY_CHINH_MAX} tuần.")

    if hp.loai and hp.nam_hoc and hp.hoc_ky and dot.objects.filter(ma_dot=hp.ma_dot).exists():
        loi.append(f"Đợt {hp.ma_dot} của học phần này đã được tạo trước đó; không tạo trùng.")


# ------------------------------------------------------------------ hạn mức hướng dẫn
HAN_MUC_TOI_DA = 50


@dataclass
class HanMucHuongDan:
    so_sinh_vien: int
    so_giang_vien: int
    han_muc: Optional[int]
    loi: str = ""


def tinh_han_muc_huong_dan(so_sinh_vien: int, khoa_obj) -> HanMucHuongDan:
    """Số giảng viên của khoa là cố định: hạn mức = số sinh viên ÷ số giảng viên, làm tròn lên.

    Đếm cùng tập giảng viên mà phân công dùng (mọi giảng viên thuộc khoa, kể cả Trưởng khoa).
    """
    from organization.models import giang_vien

    so_gv = giang_vien.objects.filter(khoa=khoa_obj).count() if khoa_obj else 0
    if so_gv == 0:
        return HanMucHuongDan(so_sinh_vien, 0, None, "Khoa chưa có giảng viên nào nên chưa chia được sinh viên.")
    han_muc = max(1, math.ceil(so_sinh_vien / so_gv))
    if han_muc > HAN_MUC_TOI_DA:
        return HanMucHuongDan(so_sinh_vien, so_gv, han_muc,
                              f"Mỗi giảng viên phải nhận {han_muc} sinh viên, vượt mức tối đa {HAN_MUC_TOI_DA}.")
    return HanMucHuongDan(so_sinh_vien, so_gv, han_muc)


# ------------------------------------------------------------------ tạo đợt
@transaction.atomic
def tao_dot_tu_file_dang_ky(*, duong_dan, ten_tep, khoa_obj, nguoi_tao, ip_address=None):
    """Tạo đợt hoàn chỉnh từ file và chuyển sang Phân công. Trả về (đợt, số hồ sơ tạo mới).

    Hạn mức sinh viên mỗi GVHD được tính tự động từ số sinh viên hợp lệ và số giảng viên của khoa.
    """
    kq = doc_file_dang_ky(duong_dan)
    if kq.loi_chung:
        raise DangKyHocPhanError(" ".join(kq.loi_chung))
    han_muc = tinh_han_muc_huong_dan(kq.so_hop_le, khoa_obj)
    if han_muc.loi:
        raise DangKyHocPhanError(han_muc.loi)
    hp = kq.hoc_phan
    ngay_bat_dau = timezone.make_aware(datetime.combine(hp.ngay_bat_dau, time.min))

    dot_obj = truong_khoa_mo_dot_moi(
        ma_dot=hp.ma_dot, ten_dot=hp.ten_dot, loai=hp.loai, hoc_ky=hp.hoc_ky, nam_hoc=hp.nam_hoc,
        khoa_obj=khoa_obj, nguoi_tao=nguoi_tao, preset_key=hp.preset_key, ngay_bat_dau=ngay_bat_dau,
        tong_so_tuan=hp.so_tuan, so_sv_toi_da_moi_gv=han_muc.han_muc, ip_address=ip_address,
    )

    lan_nhap = lan_nhap_danh_sach.objects.create(
        dot=dot_obj, nguoi_tai=nguoi_tao, ten_tep=ten_tep[:255], duong_dan=str(duong_dan)[:500],
        tong_dong=len(kq.dong), dong_hop_le=kq.so_hop_le, dong_loi=kq.so_loi,
        trang_thai=LanNhapTrangThai.XEM_TRUOC,
    )
    dong_nhap_danh_sach.objects.bulk_create([
        dong_nhap_danh_sach(
            lan_nhap=lan_nhap, so_dong=d.so_dong, ma_sinh_vien=d.mssv[:20], ho_ten=d.ho_ten[:150] or None,
            lop=d.lop[:50] or None, diem_tb=None, trang_thai_dong=d.trang_thai, loi=d.loi[:300] or None,
        )
        for d in kq.dong
    ])
    so_ho_so = xac_nhan_nhap_danh_sach(lan_nhap, nguoi_tao, ip_address)

    chuyen_trang_thai_dot(
        dot_obj=dot_obj, trang_thai_moi=DotTrangThai.PHAN_CONG, nguoi_thuc_hien=nguoi_tao,
        ly_do=f"Tạo đợt từ file đăng ký học phần {ten_tep}: đủ cấu hình và danh sách, chuyển sang phân công.",
        ip_address=ip_address,
    )
    nhat_ky_he_thong.objects.create(
        nguoi_thuc_hien=nguoi_tao, hanh_dong="TAO_DOT_TU_FILE_DANG_KY", doi_tuong_loai="dot",
        doi_tuong_id=dot_obj.id,
        mo_ta=(f"Tạo đợt {dot_obj.ma_dot} từ file {ten_tep}: học phần {hp.ma_hoc_phan or hp.ten_hoc_phan}, "
               f"tuần {hp.tuan_bat_dau}–{hp.tuan_ket_thuc}, {so_ho_so} hồ sơ, {kq.so_loi} dòng lỗi bị bỏ qua, "
               f"hạn mức {han_muc.han_muc} SV/GVHD ({han_muc.so_sinh_vien} SV ÷ {han_muc.so_giang_vien} GV)."),
        dia_chi_ip=ip_address, thoi_gian=timezone.now(),
    )
    dot_obj.refresh_from_db()
    return dot_obj, so_ho_so


# ------------------------------------------------------------------ file mẫu
_SV_MAU = [
    ("2251061001", "Nguyễn Khánh", "Duy", "12/03/2004", "K63-CNTT1"),
    ("2251061002", "Trần Thu", "Hằng", "25/07/2004", "K63-CNTT1"),
    ("2251061003", "Lê Minh", "Hoàng", "02/11/2004", "K63-CNTT1"),
    ("2251061004", "Phạm Ngọc", "Lan", "19/01/2004", "K63-CNTT1"),
    ("2251061005", "Võ Đức", "Long", "08/05/2004", "K63-CNTT2"),
    ("2251061006", "Đặng Thị", "Mai", "30/09/2004", "K63-CNTT2"),
    ("2251061007", "Bùi Văn", "Nam", "14/02/2004", "K63-CNTT2"),
    ("2251061008", "Ngô Thị", "Oanh", "27/06/2004", "K63-CNTT2"),
    ("2251061009", "Vũ Hoàng", "Phúc", "05/10/2004", "K63-KTPM"),
    ("2251061010", "Dương Minh", "Quân", "21/04/2004", "K63-KTPM"),
    ("2251061011", "Phan Thảo", "Vy", "11/08/2004", "K63-KTPM"),
    ("2251061012", "Hồ Gia", "Bảo", "16/12/2004", "K63-KTPM"),
    ("2251061002", "Trần Thu", "Hằng", "25/07/2004", "K63-CNTT1"),  # cố ý trùng mã
    ("X12", "Dòng sai", "Mã", "01/01/2004", "K63-CNTT1"),  # cố ý sai mã
]


def ngay_bat_dau_demo(hom_nay: date) -> date:
    """Thứ Hai gần nhất trước (hôm nay − 10 tuần): hôm demo rơi vào tuần 11, mốc Nộp báo cáo cuối đang mở."""
    goc = hom_nay - timedelta(weeks=10)
    return goc - timedelta(days=goc.weekday())


def _lich_hoc_phan(ngay_bat_dau: Optional[date]):
    """(năm học, học kỳ, từ tuần, đến tuần, ngày bắt đầu, ngày kết thúc) của học phần 13 tuần."""
    if ngay_bat_dau is None:  # bộ số cố định của file mẫu (dùng trong kiểm thử)
        return "2026-2027", 2, 22, 34, date(2027, 1, 25), date(2027, 4, 25)
    nam = ngay_bat_dau.year if ngay_bat_dau.month >= 8 else ngay_bat_dau.year - 1
    hoc_ky = 1 if ngay_bat_dau.month >= 8 else (2 if ngay_bat_dau.month <= 5 else 3)
    dau_nam_hoc = date(nam, 9, 1)
    dau_nam_hoc += timedelta(days=(7 - dau_nam_hoc.weekday()) % 7)  # thứ Hai đầu tiên của tháng 9
    tu_tuan = max(1, (ngay_bat_dau - dau_nam_hoc).days // 7 + 1)
    ket_thuc = ngay_bat_dau + timedelta(weeks=SO_TUAN_MAU_CHUAN) - timedelta(days=1)
    return f"{nam}-{nam + 1}", hoc_ky, tu_tuan, tu_tuan + SO_TUAN_MAU_CHUAN - 1, ngay_bat_dau, ket_thuc


_HUONG_DAN = [
    ("Mục đích", "File Phòng Đào tạo gửi sau khi sinh viên đăng ký học phần thực tập. Một file = một học phần = một đợt."),
    ("Sheet được đọc", "Chỉ sheet đầu tiên (Danh sách đăng ký). Sheet Hướng dẫn này bị bỏ qua."),
    ("Thông tin học phần", "Ghi ở các dòng phía trên bảng sinh viên: nhãn (có dấu ':') và giá trị ở ô bên phải, "
                           "hoặc 'Nhãn: giá trị' trong cùng một ô. Cũng có thể lặp ở từng dòng sinh viên, mỗi thông tin một cột."),
    ("Tên học phần (bắt buộc)", "Phải chứa 'Thực tập tốt nghiệp' hoặc 'Thực tập chuyên ngành' để xác định loại đợt."),
    ("Năm học (bắt buộc)", "Dạng 2026-2027 (hai năm liên tiếp)."),
    ("Học kỳ (bắt buộc)", "1, 2 hoặc 'hè' (chấp nhận 'Học kỳ 1', 'HK2', 'I', 'II')."),
    ("Từ tuần / Đến tuần (bắt buộc)", "Số tuần học = Đến tuần − Từ tuần + 1. 13 tuần dùng mẫu chuẩn; 6–24 tuần thì 6 mốc co giãn theo."),
    ("Ngày bắt đầu / Ngày kết thúc (bắt buộc)", "Kiểu ngày Excel hoặc dd/mm/yyyy. Khoảng ngày phải khớp số tuần học."),
    ("Mã học phần, Lớp học phần, Số tín chỉ", "Không bắt buộc; được ghi vào nhật ký khi tạo đợt."),
    ("Bảng sinh viên — dòng tiêu đề", "Dòng đầu tiên có cột 'Mã sinh viên' (hoặc 'Mã SV', 'MSSV')."),
    ("Mã sinh viên (bắt buộc)", "4–20 chữ hoặc số, không trùng trong file. Dòng trùng/sai bị bỏ qua và báo ở trang xem trước."),
    ("Họ tên (bắt buộc)", "Một cột 'Họ và tên', hoặc hai cột 'Họ đệm' + 'Tên'."),
    ("Lớp", "Lớp sinh hoạt của sinh viên."),
    ("Ngày sinh, Email, Số điện thoại, Ngày đăng ký", "Không bắt buộc; hiển thị ở trang xem trước."),
    ("Điểm trung bình", "Không có trong file. Lấy bằng nút Đồng bộ USMART sau khi tạo đợt."),
    ("Dữ liệu trong file này", "GIẢ LẬP để demo: 12 dòng hợp lệ và 2 dòng cố ý lỗi (trùng mã, sai mã)."),
]


def tao_file_mau(loai=DotLoai.DO_AN, ngay_bat_dau: Optional[date] = None) -> bytes:
    """File Excel mẫu theo bố cục của Phòng Đào tạo (dữ liệu giả lập để thử hệ thống).

    ngay_bat_dau=None: bộ ngày cố định (25/01–25/04/2027). Truyền ngày (ví dụ ngay_bat_dau_demo(hôm nay))
    để có file demo với năm học, học kỳ, tuần học và ngày tự khớp với lịch đó.
    """
    from openpyxl.styles import Alignment, Font, PatternFill

    tot_nghiep = loai == DotLoai.DO_AN
    nam_hoc, hoc_ky, tu_tuan, den_tuan, bat_dau, ket_thuc = _lich_hoc_phan(ngay_bat_dau)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Danh sách đăng ký"
    dam = Font(bold=True)
    nen_tieu_de = PatternFill("solid", fgColor="DDEBF7")
    ws["A1"], ws["A2"] = "TRƯỜNG ĐẠI HỌC VINH", "PHÒNG ĐÀO TẠO"
    ws["A1"].font = ws["A2"].font = dam
    ws["A3"] = "DANH SÁCH SINH VIÊN ĐĂNG KÝ HỌC PHẦN (FILE MẪU – DỮ LIỆU GIẢ LẬP)"
    ws["A3"].font = Font(bold=True, size=13)
    thong_tin = [
        ("Mã học phần:", "CNTT4901" if tot_nghiep else "CNTT3901",
         "Tên học phần:", "Thực tập tốt nghiệp" if tot_nghiep else "Thực tập chuyên ngành"),
        ("Năm học:", nam_hoc, "Học kỳ:", hoc_ky),
        ("Lớp học phần:", "TTTN.K63-01" if tot_nghiep else "TTCN.K63-01", "Số tín chỉ:", 5 if tot_nghiep else 3),
        ("Từ tuần:", tu_tuan, "Đến tuần:", den_tuan),
        ("Ngày bắt đầu:", bat_dau, "Ngày kết thúc:", ket_thuc),
    ]
    for i, (n1, v1, n2, v2) in enumerate(thong_tin, start=5):
        ws.cell(i, 1, n1).font = dam
        ws.cell(i, 3, v1)
        ws.cell(i, 5, n2).font = dam
        ws.cell(i, 7, v2)
        for c in (3, 7):
            if isinstance(ws.cell(i, c).value, date):
                ws.cell(i, c).number_format = "DD/MM/YYYY"
    tieu_de = ["STT", "Mã sinh viên", "Họ đệm", "Tên", "Ngày sinh", "Lớp", "Email", "Số điện thoại", "Ngày đăng ký"]
    hang_tieu_de = 11
    for j, t in enumerate(tieu_de, start=1):
        o = ws.cell(hang_tieu_de, j, t)
        o.font = dam
        o.fill = nen_tieu_de
        o.alignment = Alignment(horizontal="center")
    dang_ky_tu = bat_dau - timedelta(days=55)  # đăng ký trước khi học phần bắt đầu
    for i, (mssv, ho_dem, ten, ngay_sinh, lop) in enumerate(_SV_MAU, start=1):
        r = hang_tieu_de + i
        gia_tri = [i, mssv, ho_dem, ten, datetime.strptime(ngay_sinh, "%d/%m/%Y").date(), lop,
                   f"{mssv.lower()}@vinhuni.edu.vn", f"09{(int(mssv[-4:]) if mssv[-4:].isdigit() else 0):08d}",
                   dang_ky_tu + timedelta(days=i % 10)]
        for j, v in enumerate(gia_tri, start=1):
            o = ws.cell(r, j, v)
            if isinstance(v, date):
                o.number_format = "DD/MM/YYYY"
    for cot, rong in zip("ABCDEFGHI", (14, 15, 16, 22, 13, 13, 28, 15, 14)):
        ws.column_dimensions[cot].width = rong
    ws.freeze_panes = ws.cell(hang_tieu_de + 1, 1)

    hd = wb.create_sheet("Hướng dẫn")
    hd["A1"] = "ĐỊNH DẠNG FILE ĐĂNG KÝ HỌC PHẦN THỰC TẬP"
    hd["A1"].font = Font(bold=True, size=13)
    for j, t in enumerate(("Mục", "Quy định"), start=1):
        o = hd.cell(3, j, t)
        o.font = dam
        o.fill = nen_tieu_de
    for i, (muc, quy_dinh) in enumerate(_HUONG_DAN, start=4):
        hd.cell(i, 1, muc).font = dam
        hd.cell(i, 2, quy_dinh).alignment = Alignment(wrap_text=True, vertical="top")
        hd.cell(i, 1).alignment = Alignment(wrap_text=True, vertical="top")
    hd.column_dimensions["A"].width = 34
    hd.column_dimensions["B"].width = 95

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
