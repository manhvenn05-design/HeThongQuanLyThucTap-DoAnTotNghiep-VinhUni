"""Validated input forms for system account and role administration (UC28)."""
from django import forms
from django.contrib.auth.models import User

from accounts.captcha_services import kiem_tra_captcha
from accounts.models import nguoi_dung
from core.constants import LoaiNguoiDung, MaVaiTro, NguoiDungTrangThai
from organization.models import khoa


class TaoNguoiDungForm(forms.Form):
    ma_dinh_danh_cong = forms.CharField(label="Mã định danh", max_length=50)
    ho_ten = forms.CharField(label="Họ và tên", max_length=150)
    email = forms.EmailField(label="Email", max_length=150, required=False)
    loai_nguoi_dung = forms.ChoiceField(
        label="Nhóm người dùng", choices=LoaiNguoiDung.choices,
    )
    ma_captcha = forms.CharField(label="Mã xác nhận", max_length=10)

    def __init__(self, *args, session, **kwargs):
        super().__init__(*args, **kwargs)
        self.session = session

    def clean_ma_captcha(self):
        if not kiem_tra_captcha(self.session, self.cleaned_data["ma_captcha"]):
            raise forms.ValidationError("Mã xác nhận không đúng hoặc đã hết hạn. Vui lòng nhập mã trong ảnh mới.")
        return ""

    def clean(self):
        cleaned = super().clean()
        cleaned.pop("ma_captcha", None)  # chỉ để xác nhận, không phải dữ liệu tài khoản
        return cleaned

    def clean_ma_dinh_danh_cong(self):
        value = self.cleaned_data["ma_dinh_danh_cong"].strip()
        if not value:
            raise forms.ValidationError("Mã định danh không được để trống.")
        if nguoi_dung.objects.filter(ma_dinh_danh_cong__iexact=value).exists():
            raise forms.ValidationError("Mã định danh này đã tồn tại.")
        if User.objects.filter(username__iexact=value).exists():
            raise forms.ValidationError("Tên đăng nhập này đã được sử dụng.")
        return value

    def clean_ho_ten(self):
        value = self.cleaned_data["ho_ten"].strip()
        if not value:
            raise forms.ValidationError("Vui lòng nhập họ tên.")
        return value

    def clean_email(self):
        value = self.cleaned_data.get("email", "").strip()
        if value and nguoi_dung.objects.filter(email__iexact=value).exists():
            raise forms.ValidationError("Email này đã gắn với một danh tính khác.")
        if value and User.objects.filter(email__iexact=value).exists():
            raise forms.ValidationError("Email này đã được sử dụng cho tài khoản đăng nhập.")
        return value


class GanVaiTroForm(forms.Form):
    ma_vai_tro = forms.ChoiceField(label="Vai trò", choices=MaVaiTro.choices)
    khoa = forms.ModelChoiceField(
        label="Khoa áp dụng", queryset=khoa.objects.filter(dang_hoat_dong=True),
        required=False, empty_label="Toàn trường / không giới hạn khoa",
    )
    hieu_luc_tu = forms.DateField(
        label="Có hiệu lực từ", widget=forms.DateInput(attrs={"type": "date"}),
    )
    hieu_luc_den = forms.DateField(
        label="Có hiệu lực đến", required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def __init__(self, *args, nguoi_dung_obj=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.nguoi_dung_obj = nguoi_dung_obj
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm")

    def clean(self):
        cleaned = super().clean()
        role_code = cleaned.get("ma_vai_tro")
        faculty = cleaned.get("khoa")
        starts = cleaned.get("hieu_luc_tu")
        ends = cleaned.get("hieu_luc_den")
        if role_code == MaVaiTro.QUAN_TRI and faculty:
            self.add_error("khoa", "Vai trò quản trị có phạm vi toàn trường.")
        elif role_code in {MaVaiTro.TRUONG_KHOA, MaVaiTro.GIANG_VIEN} and not faculty:
            self.add_error("khoa", "Vai trò này cần được giới hạn theo một khoa.")
        if role_code == MaVaiTro.QUAN_TRI and self.nguoi_dung_obj and (
            self.nguoi_dung_obj.loai_nguoi_dung != LoaiNguoiDung.QUAN_TRI
        ):
            self.add_error("ma_vai_tro", "Vai trò quản trị chỉ dành cho tài khoản quản trị hệ thống.")
        if role_code in {MaVaiTro.TRUONG_KHOA, MaVaiTro.GIANG_VIEN} and self.nguoi_dung_obj and (
            self.nguoi_dung_obj.loai_nguoi_dung != LoaiNguoiDung.GIANG_VIEN
        ):
            self.add_error("ma_vai_tro", "Vai trò này chỉ dành cho tài khoản giảng viên.")
        if starts and ends and ends < starts:
            self.add_error("hieu_luc_den", "Ngày kết thúc không được trước ngày bắt đầu.")
        return cleaned
