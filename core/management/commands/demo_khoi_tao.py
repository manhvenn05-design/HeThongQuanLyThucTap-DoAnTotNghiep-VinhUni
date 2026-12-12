"""
Dựng dữ liệu nền cho database DEMO/PHÁT TRIỂN (không dùng cho database nghiệp vụ).

Chỉ tạo phần nền mà giao diện chưa có chỗ nhập: vai trò, khoa, bộ môn, Trưởng khoa,
giảng viên, quản trị viên và tài khoản đăng nhập. Đợt, sinh viên, phân công, đề tài,
minh chứng, điểm... được nhập qua giao diện trong lúc trình bày.

An toàn: từ chối chạy nếu biến môi trường DATABASE_NAME chưa được đặt hoặc database
đang trỏ tới file db.sqlite3.

Ví dụ (PowerShell, cùng một terminal):
    $env:DATABASE_NAME = "dev.sqlite3"
    .\\.venv\\Scripts\\python.exe manage.py demo_khoi_tao
    .\\.venv\\Scripts\\python.exe manage.py demo_khoi_tao --xuat-excel demo_data\\danh_sach_sinh_vien_demo.xlsx
    .\\.venv\\Scripts\\python.exe manage.py demo_khoi_tao --cap-mat-khau
"""
import os
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import nguoi_dung, nguoi_dung_vai_tro, vai_tro
from core.constants import LoaiNguoiDung, MaVaiTro, NguoiDungTrangThai
from organization.models import bo_mon, giang_vien, khoa

MAT_KHAU_MAC_DINH = "Demo@2026"

BO_MON = [
    ("KTPM", "Kỹ thuật phần mềm"),
    ("HTTT", "Hệ thống thông tin"),
    ("KHMT", "Khoa học máy tính"),
    ("MMT", "Mạng máy tính và truyền thông"),
]

# (mã cán bộ, họ tên, học vị, bộ môn, là Trưởng khoa)
GIANG_VIEN = [
    ("CB_TK01", "Nguyễn Văn An", "PGS.TS.", "KTPM", True),
    ("CB_GV01", "Trần Thị Bình", "TS.", "KTPM", False),
    ("CB_GV02", "Lê Quốc Cường", "TS.", "HTTT", False),
    ("CB_GV03", "Phạm Minh Đức", "ThS.", "HTTT", False),
    ("CB_GV04", "Hoàng Thu Hà", "TS.", "KHMT", False),
    ("CB_GV05", "Đỗ Thanh Hải", "ThS.", "MMT", False),
]

# Danh sách sinh viên mẫu cho file Excel (2 dòng cuối cố ý sai để minh họa kiểm tra dữ liệu).
SINH_VIEN_EXCEL = [
    ("2251061001", "Nguyễn Khánh Duy", "K63-CNTT1"),
    ("2251061002", "Trần Thu Hằng", "K63-CNTT1"),
    ("2251061003", "Lê Minh Hoàng", "K63-CNTT1"),
    ("2251061004", "Phạm Ngọc Lan", "K63-CNTT1"),
    ("2251061005", "Võ Đức Long", "K63-CNTT2"),
    ("2251061006", "Đặng Thị Mai", "K63-CNTT2"),
    ("2251061007", "Bùi Văn Nam", "K63-CNTT2"),
    ("2251061008", "Ngô Thị Oanh", "K63-CNTT2"),
    ("2251061009", "Vũ Hoàng Phúc", "K63-KTPM"),
    ("2251061010", "Dương Minh Quân", "K63-KTPM"),
    ("2251061011", "Phan Thảo Vy", "K63-KTPM"),
    ("2251061012", "Hồ Gia Bảo", "K63-KTPM"),
    ("2251061002", "Trần Thu Hằng", "K63-CNTT1"),  # trùng mã với dòng 2
    ("X12", "Dòng sai mã", "K63-CNTT1"),  # mã quá ngắn
]


class Command(BaseCommand):
    help = "Dựng dữ liệu nền cho database demo (từ chối chạy trên db.sqlite3)."
    # Không chạy system check trước handle(): kiểm tra an toàn database phải đi trước mọi kết nối.
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("--mat-khau", default=MAT_KHAU_MAC_DINH,
                            help=f"Mật khẩu cho tài khoản demo (mặc định {MAT_KHAU_MAC_DINH}).")
        parser.add_argument("--cap-mat-khau", action="store_true",
                            help="Chỉ cấp mật khẩu demo cho các tài khoản đang hoạt động chưa có mật khẩu "
                                 "(ví dụ sinh viên vừa nhập Excel và đã được kích hoạt).")
        parser.add_argument("--xuat-excel", metavar="DUONG_DAN",
                            help="Chỉ ghi file Excel danh sách sinh viên mẫu ra đường dẫn này.")

    # ------------------------------------------------------------------ an toàn
    def _kiem_tra_database(self):
        env_name = os.environ.get("DATABASE_NAME", "").strip()
        db_name = Path(str(settings.DATABASES["default"]["NAME"])).name.lower()
        if not env_name:
            raise CommandError(
                "Chưa đặt DATABASE_NAME. Hãy chạy: $env:DATABASE_NAME = \"dev.sqlite3\" trong cùng terminal."
            )
        if db_name == "db.sqlite3":
            raise CommandError("Từ chối chạy: database đang trỏ tới db.sqlite3 (database nghiệp vụ).")
        return settings.DATABASES["default"]["NAME"]

    def handle(self, *args, **options):
        if options["xuat_excel"]:
            self._xuat_excel(Path(options["xuat_excel"]))
            return

        db_path = self._kiem_tra_database()
        self.stdout.write(f"Database: {db_path}")
        call_command("migrate", verbosity=0)

        if options["cap_mat_khau"]:
            self._cap_mat_khau(options["mat_khau"])
            return

        self._dung_du_lieu_nen(options["mat_khau"])

    # ------------------------------------------------------------------ nghiệp vụ
    @transaction.atomic
    def _dung_du_lieu_nen(self, mat_khau):
        today = timezone.localdate()
        roles = {}
        for ma, ten, mo_ta in [
            (MaVaiTro.TRUONG_KHOA, "Trưởng khoa", "Điều phối các đợt thực tập của khoa"),
            (MaVaiTro.GIANG_VIEN, "Giảng viên", "Hướng dẫn, phản biện và chấm điểm"),
            (MaVaiTro.QUAN_TRI, "Quản trị viên", "Quản trị tài khoản và danh mục hệ thống"),
        ]:
            roles[ma], _ = vai_tro.objects.get_or_create(
                ma_vai_tro=ma, defaults={"ten_vai_tro": ten, "mo_ta": mo_ta}
            )

        cntt, _ = khoa.objects.get_or_create(
            ma_khoa="CNTT", defaults={"ten_khoa": "Khoa Công nghệ Thông tin"}
        )
        cac_bo_mon = {}
        for ma, ten in BO_MON:
            cac_bo_mon[ma], _ = bo_mon.objects.get_or_create(
                khoa=cntt, ma_bo_mon=ma, defaults={"ten_bo_mon": ten}
            )

        tai_khoan = []
        for ma, ho_ten, hoc_vi, ma_bm, la_tk in GIANG_VIEN:
            nd, _ = nguoi_dung.objects.get_or_create(
                ma_dinh_danh_cong=ma,
                defaults={
                    "ho_ten": ho_ten,
                    "email": f"{ma.lower()}@example.edu.vn",
                    "loai_nguoi_dung": LoaiNguoiDung.GIANG_VIEN,
                    "trang_thai": NguoiDungTrangThai.HOAT_DONG,
                },
            )
            giang_vien.objects.get_or_create(
                nguoi_dung=nd,
                defaults={"ma_can_bo": ma, "khoa": cntt, "bo_mon": cac_bo_mon[ma_bm], "hoc_vi": hoc_vi},
            )
            nguoi_dung_vai_tro.objects.get_or_create(
                nguoi_dung=nd, vai_tro=roles[MaVaiTro.GIANG_VIEN], khoa=cntt,
                defaults={"hieu_luc_tu": today},
            )
            if la_tk:
                nguoi_dung_vai_tro.objects.get_or_create(
                    nguoi_dung=nd, vai_tro=roles[MaVaiTro.TRUONG_KHOA], khoa=cntt,
                    defaults={"hieu_luc_tu": today},
                )
            tai_khoan.append((ma, f"{hoc_vi} {ho_ten}", "Trưởng khoa + Giảng viên" if la_tk else "Giảng viên"))

        qt, _ = nguoi_dung.objects.get_or_create(
            ma_dinh_danh_cong="QT01",
            defaults={
                "ho_ten": "Quản trị hệ thống",
                "email": "qt01@example.edu.vn",
                "loai_nguoi_dung": LoaiNguoiDung.QUAN_TRI,
                "trang_thai": NguoiDungTrangThai.HOAT_DONG,
            },
        )
        nguoi_dung_vai_tro.objects.get_or_create(
            nguoi_dung=qt, vai_tro=roles[MaVaiTro.QUAN_TRI], khoa=None,
            defaults={"hieu_luc_tu": today},
        )
        tai_khoan.append(("QT01", "Quản trị hệ thống", "Quản trị viên"))

        for ma, _ten, _vt in tai_khoan:
            self._dat_mat_khau(ma, mat_khau)

        self.stdout.write(self.style.SUCCESS("Đã dựng dữ liệu nền demo."))
        self.stdout.write(f"Mật khẩu chung: {mat_khau}")
        for ma, ten, vt in tai_khoan:
            self.stdout.write(f"  {ma:<8} {ten:<28} {vt}")

    def _dat_mat_khau(self, username, mat_khau):
        user, _ = User.objects.get_or_create(username=username)
        user.is_active = True
        user.set_password(mat_khau)
        user.save()

    def _cap_mat_khau(self, mat_khau):
        cap = []
        for nd in nguoi_dung.objects.filter(trang_thai=NguoiDungTrangThai.HOAT_DONG).order_by("ma_dinh_danh_cong"):
            user = User.objects.filter(username=nd.ma_dinh_danh_cong).first()
            if user and user.has_usable_password() and user.is_active:
                continue
            self._dat_mat_khau(nd.ma_dinh_danh_cong, mat_khau)
            cap.append(f"{nd.ma_dinh_danh_cong} ({nd.ho_ten})")
        chua_kich_hoat = nguoi_dung.objects.filter(trang_thai=NguoiDungTrangThai.CHUA_KICH_HOAT).count()
        if cap:
            self.stdout.write(self.style.SUCCESS(f"Đã cấp mật khẩu {mat_khau} cho {len(cap)} tài khoản:"))
            for line in cap:
                self.stdout.write(f"  {line}")
        else:
            self.stdout.write("Không có tài khoản đang hoạt động nào thiếu mật khẩu.")
        if chua_kich_hoat:
            self.stdout.write(
                f"Còn {chua_kich_hoat} tài khoản chưa kích hoạt: kích hoạt ở trang Quản trị > Tài khoản rồi chạy lại lệnh."
            )

    def _xuat_excel(self, path: Path):
        import openpyxl
        from openpyxl.styles import Font

        path.parent.mkdir(parents=True, exist_ok=True)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Danh sách"
        ws.append(["STT", "Mã sinh viên", "Họ và tên", "Lớp"])
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for i, (mssv, ten, lop) in enumerate(SINH_VIEN_EXCEL, start=1):
            ws.append([i, mssv, ten, lop])
        for col, width in zip("ABCD", (6, 16, 26, 14)):
            ws.column_dimensions[col].width = width
        wb.save(path)
        self.stdout.write(self.style.SUCCESS(
            f"Đã ghi {path} ({len(SINH_VIEN_EXCEL) - 2} dòng hợp lệ, 2 dòng cố ý sai để minh họa kiểm tra)."
        ))
