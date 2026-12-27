"""
Mở khóa một tài khoản ngay trên máy chủ.

Bình thường quản trị viên mở khóa ở trang Tài khoản & vai trò. Lệnh này dành cho trường hợp chính quản trị viên
bị khóa và không còn quản trị viên nào khác đăng nhập được:
    .\\.venv\\Scripts\\python.exe manage.py mo_khoa_tai_khoan QT01
"""
from django.core.management.base import BaseCommand, CommandError

from accounts.admin_services import AccountAdministrationError
from accounts.khoa_dang_nhap_services import mo_khoa_tu_may_chu


class Command(BaseCommand):
    help = "Mở khóa tài khoản bị khóa do nhập sai mật khẩu nhiều lần (dùng khi quản trị viên bị khóa)."

    def add_arguments(self, parser):
        parser.add_argument("ma_tai_khoan", help="Mã định danh hoặc tên đăng nhập, ví dụ QT01")

    def handle(self, *args, **options):
        try:
            user = mo_khoa_tu_may_chu(options["ma_tai_khoan"])
        except AccountAdministrationError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Đã mở khóa tài khoản {user.username}."))
