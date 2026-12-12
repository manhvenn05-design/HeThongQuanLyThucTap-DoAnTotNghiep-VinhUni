"""
Tầng Views cho app accounts.
Tuân thủ mô hình View mỏng: chỉ tiếp nhận request, gọi Selector/Service và render template.
"""
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from accounts.mat_khau_services import hoan_tat_doi_mat_khau
from accounts.selectors import get_nguoi_dung_for_user
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from accounts.selectors import get_user_role
from accounts.services import xac_thuc_nguoi_dung_da_nang, ghi_nhan_dang_nhap_thanh_cong


def login_view(request):
    """
    Trang đăng nhập tối giản, trang trọng và chuẩn mực học thuật.
    Hỗ trợ đăng nhập đa năng (username, mã cán bộ, MSSV, email).
    Luôn hiển thị màn hình đăng nhập để người dùng chủ động chọn vai trò khi khởi động.
    """
    error_message = None

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = xac_thuc_nguoi_dung_da_nang(request, identifier, password)

        if user is not None:
            if not user.is_active:
                error_message = "Tài khoản của bạn hiện đang bị tạm khóa."
            else:
                role = get_user_role(user)
                if not role:
                    error_message = "Tài khoản chưa được cấp vai trò sử dụng hệ thống. Vui lòng liên hệ quản trị viên."
                    return render(request, 'accounts/login.html', {'error_message': error_message})
                login(request, user)
                ghi_nhan_dang_nhap_thanh_cong(user)
                request.session['current_role'] = role

                nd = get_nguoi_dung_for_user(user)
                if nd and nd.phai_doi_mat_khau:
                    return redirect('doi_mat_khau')

                # Điều hướng theo vai trò thực tế
                next_url = request.GET.get('next')
                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)

                if role == 'lecturer':
                    return redirect('giangvien_portal')
                elif role == 'student':
                    return redirect('sinhvien_portal')
                elif role == 'admin':
                    return redirect('quantri')
                else:
                    return redirect('sprint1_dashboard')
        else:
            error_message = "Mã tài khoản hoặc mật khẩu không chính xác. Vui lòng kiểm tra lại."

    return render(request, 'accounts/login.html', {
        'error_message': error_message,
    })


@require_POST
def logout_view(request):
    """Đăng xuất khỏi hệ thống và xóa phiên làm việc."""
    logout(request)
    return redirect('login')


class _FormDoiMatKhau(PasswordChangeForm):
    """Form đổi mật khẩu với nhãn tiếng Việt; mật khẩu mới phải khác mật khẩu hiện tại."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Mật khẩu hiện tại (mật khẩu tạm nếu mới được cấp)"
        self.fields["new_password1"].label = "Mật khẩu mới"
        self.fields["new_password2"].label = "Nhập lại mật khẩu mới"
        for f in self.fields.values():
            f.help_text = ""

    def clean(self):
        cleaned = super().clean()
        mk = cleaned.get("new_password1")
        if mk and "new_password2" not in self.errors and self.user.check_password(mk):
            self.add_error("new_password2", "Mật khẩu mới phải khác mật khẩu hiện tại.")
        return cleaned


def _trang_chu_theo_vai_tro(user):
    role = get_user_role(user)
    return {
        'lecturer': 'giangvien_portal',
        'student': 'sinhvien_portal',
        'admin': 'quantri',
    }.get(role, 'sprint1_dashboard')


@login_required
def doi_mat_khau_view(request):
    """Đổi mật khẩu cho mọi vai trò; bắt buộc ở lần đăng nhập đầu với mật khẩu tạm."""
    nd = get_nguoi_dung_for_user(request.user)
    bat_buoc = bool(nd and nd.phai_doi_mat_khau)
    if request.method == 'POST':
        form = _FormDoiMatKhau(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            hoan_tat_doi_mat_khau(nd, ip_address=request.META.get('REMOTE_ADDR'))
            messages.success(request, "Đã đổi mật khẩu thành công. Từ nay hãy đăng nhập bằng mật khẩu mới.")
            return redirect(_trang_chu_theo_vai_tro(user))
    else:
        form = _FormDoiMatKhau(request.user)
    return render(request, 'accounts/doi_mat_khau.html', {'form': form, 'bat_buoc': bat_buoc})
