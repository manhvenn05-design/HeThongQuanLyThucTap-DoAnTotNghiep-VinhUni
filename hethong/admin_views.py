"""Thin system administration views for UC28–UC30."""
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from accounts.admin_services import (
    AccountAdministrationError,
    cap_nhat_trang_thai_tai_khoan,
    gan_vai_tro_quan_tri,
    tao_tai_khoan_quan_tri,
)
from accounts.decorators import role_required
from accounts.forms import GanVaiTroForm, TaoNguoiDungForm
from accounts.models import nguoi_dung
from accounts.selectors import get_nguoi_dung_for_user, lay_danh_sach_nguoi_dung_quan_tri
from core.constants import NguoiDungTrangThai
from hethong.selectors import AUDIT_ACTION_LABELS, AUDIT_OBJECT_LABELS, lay_nhat_ky_quan_tri
from organization.forms import BoMonForm, KhoaForm
from organization.models import bo_mon, khoa
from organization.selectors import lay_danh_muc_cho_quan_tri
from organization.services import (
    OrganizationAdministrationError,
    doi_trang_thai_bo_mon,
    doi_trang_thai_khoa,
    luu_bo_mon,
    luu_khoa,
)


def _actor(request):
    return get_nguoi_dung_for_user(request.user)


def _ip_address(request):
    return request.META.get("REMOTE_ADDR")


@role_required("admin")
def danh_sach_tai_khoan_view(request):
    term = request.GET.get("q", "").strip()[:100]
    status = request.GET.get("status", "")
    accounts = lay_danh_sach_nguoi_dung_quan_tri(tu_khoa=term, trang_thai=status)
    page = Paginator(accounts, 25).get_page(request.GET.get("page"))
    return render(request, "quantri/accounts.html", {
        "page_obj": page,
        "search_term": term,
        "selected_status": status,
        "status_choices": NguoiDungTrangThai.choices,
    })


@role_required("admin")
def tao_tai_khoan_view(request):
    form = TaoNguoiDungForm(request.POST or None, session=request.session)
    if request.method == "POST" and form.is_valid():
        try:
            identity = tao_tai_khoan_quan_tri(
                **form.cleaned_data,
                actor=_actor(request),
                ip_address=_ip_address(request),
            )
        except AccountAdministrationError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, f"Đã tạo danh tính {identity.ho_ten}. Tài khoản đang chờ kích hoạt.")
            return redirect("quantri_accounts")
    return render(request, "quantri/account_form.html", {"form": form, "page_title": "Tạo tài khoản"})


@role_required("admin")
@require_POST
def cap_nhat_trang_thai_tai_khoan_view(request, identity_id):
    identity = get_object_or_404(nguoi_dung, pk=identity_id)
    status = request.POST.get("trang_thai", "")
    if status not in NguoiDungTrangThai.values:
        messages.error(request, "Trạng thái tài khoản không hợp lệ.")
    else:
        try:
            cap_nhat_trang_thai_tai_khoan(
                nguoi_dung_obj=identity,
                trang_thai_moi=status,
                actor_user=request.user,
                actor=_actor(request),
                ip_address=_ip_address(request),
            )
        except AccountAdministrationError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Đã cập nhật trạng thái tài khoản.")
    return redirect("quantri_accounts")


@role_required("admin")
def gan_vai_tro_view(request, identity_id):
    identity = get_object_or_404(nguoi_dung, pk=identity_id)
    form = GanVaiTroForm(request.POST or None, nguoi_dung_obj=identity)
    if request.method == "POST" and form.is_valid():
        try:
            gan_vai_tro_quan_tri(
                nguoi_dung_obj=identity,
                ma_vai_tro=form.cleaned_data["ma_vai_tro"],
                khoa_obj=form.cleaned_data["khoa"],
                hieu_luc_tu=form.cleaned_data["hieu_luc_tu"],
                hieu_luc_den=form.cleaned_data["hieu_luc_den"],
                actor=_actor(request),
                ip_address=_ip_address(request),
            )
        except AccountAdministrationError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, f"Đã cập nhật vai trò cho {identity.ho_ten}.")
            return redirect("quantri_accounts")
    return render(request, "quantri/role_form.html", {"form": form, "identity": identity})


@role_required("admin")
def danh_muc_quan_tri_view(request):
    context = lay_danh_muc_cho_quan_tri()
    context["khoa_form"] = KhoaForm()
    context["bo_mon_form"] = BoMonForm()
    return render(request, "quantri/catalogs.html", context)


@role_required("admin")
def luu_khoa_view(request, faculty_id=None):
    item = get_object_or_404(khoa, pk=faculty_id) if faculty_id else None
    form = KhoaForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        cleaned = form.cleaned_data
        try:
            luu_khoa(
                ma_khoa=cleaned["ma_khoa"], ten_khoa=cleaned["ten_khoa"],
                khoa_id=faculty_id, actor=_actor(request), ip_address=_ip_address(request),
            )
        except OrganizationAdministrationError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Đã lưu danh mục khoa.")
            return redirect("quantri_catalogs")
    return render(request, "quantri/catalog_form.html", {
        "form": form, "page_title": "Cập nhật khoa" if item else "Tạo khoa",
    })


@role_required("admin")
@require_POST
def trang_thai_khoa_view(request, faculty_id):
    item = get_object_or_404(khoa, pk=faculty_id)
    active = request.POST.get("dang_hoat_dong") == "1"
    try:
        doi_trang_thai_khoa(
            khoa_id=item.id, dang_hoat_dong=active,
            actor=_actor(request), ip_address=_ip_address(request),
        )
    except OrganizationAdministrationError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Đã cập nhật trạng thái khoa.")
    return redirect("quantri_catalogs")


@role_required("admin")
def luu_bo_mon_view(request, department_id=None):
    item = get_object_or_404(bo_mon, pk=department_id) if department_id else None
    form = BoMonForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        cleaned = form.cleaned_data
        try:
            luu_bo_mon(
                khoa_id=cleaned["khoa"].id,
                ma_bo_mon=cleaned["ma_bo_mon"], ten_bo_mon=cleaned["ten_bo_mon"],
                bo_mon_id=department_id, actor=_actor(request), ip_address=_ip_address(request),
            )
        except OrganizationAdministrationError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Đã lưu danh mục bộ môn.")
            return redirect("quantri_catalogs")
    return render(request, "quantri/catalog_form.html", {
        "form": form, "page_title": "Cập nhật bộ môn" if item else "Tạo bộ môn",
    })


@role_required("admin")
@require_POST
def trang_thai_bo_mon_view(request, department_id):
    item = get_object_or_404(bo_mon, pk=department_id)
    active = request.POST.get("dang_hoat_dong") == "1"
    try:
        doi_trang_thai_bo_mon(
            bo_mon_id=item.id, dang_hoat_dong=active,
            actor=_actor(request), ip_address=_ip_address(request),
        )
    except OrganizationAdministrationError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Đã cập nhật trạng thái bộ môn.")
    return redirect("quantri_catalogs")


@role_required("admin")
@require_GET
def nhat_ky_quan_tri_view(request):
    rows, actors, action_choices = lay_nhat_ky_quan_tri(
        nguoi_dung_id=request.GET.get("actor", ""),
        hanh_dong=request.GET.get("action", ""),
        tu_ngay=request.GET.get("from", ""),
        den_ngay=request.GET.get("to", ""),
    )
    page = Paginator(rows, 50).get_page(request.GET.get("page"))
    page.object_list = [{
        "thoi_gian": row["thoi_gian"],
        "nguoi_thuc_hien": row["nguoi_thuc_hien__ho_ten"] or "Hệ thống",
        "hanh_dong": AUDIT_ACTION_LABELS.get(row["hanh_dong"], "Hoạt động khác"),
        "doi_tuong": AUDIT_OBJECT_LABELS.get(row["doi_tuong_loai"], "Đối tượng nghiệp vụ"),
    } for row in page.object_list]
    return render(request, "quantri/audit.html", {
        "page_obj": page,
        "actors": actors,
        "action_choices": action_choices,
        "selected_actor": request.GET.get("actor", ""),
        "selected_action": request.GET.get("action", ""),
        "start_date": request.GET.get("from", ""),
        "end_date": request.GET.get("to", ""),
    })
