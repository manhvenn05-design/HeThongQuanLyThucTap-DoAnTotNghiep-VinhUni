"""Xem và đánh dấu đã đọc thông báo trong ứng dụng (chuông thông báo ở header)."""
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.selectors import get_nguoi_dung_for_user
from hethong.models import thong_bao


def _duong_dan_an_toan(request, url):
    if url and url.startswith("/") and url_has_allowed_host_and_scheme(
        url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return url
    return None


def _quay_lai(request):
    return _duong_dan_an_toan(request, request.POST.get("next")) or "/"


@login_required
@require_POST
def mo_thong_bao_view(request, thong_bao_id):
    """Đánh dấu một thông báo của chính người dùng là đã đọc rồi chuyển tới trang liên quan."""
    identity = get_nguoi_dung_for_user(request.user)
    if not identity:
        raise Http404
    tb = get_object_or_404(thong_bao, id=thong_bao_id, nguoi_nhan=identity)
    if not tb.da_doc:
        tb.da_doc = True
        tb.save(update_fields=["da_doc"])
    return redirect(_duong_dan_an_toan(request, tb.duong_dan_dieu_huong) or _quay_lai(request))


@login_required
@require_POST
def doc_tat_ca_thong_bao_view(request):
    identity = get_nguoi_dung_for_user(request.user)
    if identity:
        thong_bao.objects.filter(nguoi_nhan=identity, da_doc=False).update(da_doc=True)
    return redirect(_quay_lai(request))
