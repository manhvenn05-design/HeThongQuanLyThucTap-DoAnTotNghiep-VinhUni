"""Bắt buộc đổi mật khẩu khi tài khoản đang dùng mật khẩu tạm do hệ thống cấp."""
from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse

from accounts.selectors import get_nguoi_dung_for_user


class BatBuocDoiMatKhauMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            duong_dan_cho_phep = (reverse("doi_mat_khau"), reverse("logout"))
            path = request.path
            la_tai_nguyen = any(
                prefix and path.startswith(prefix)
                for prefix in (settings.STATIC_URL, getattr(settings, "MEDIA_URL", None))
                if prefix and prefix != "/"
            )
            if path not in duong_dan_cho_phep and not la_tai_nguyen:
                nd = get_nguoi_dung_for_user(user)
                if nd is not None and nd.phai_doi_mat_khau:
                    return redirect("doi_mat_khau")
        return self.get_response(request)
