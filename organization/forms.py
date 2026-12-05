"""Validated catalog forms for UC29."""
from django import forms
from django.db.models import Q

from organization.models import bo_mon, khoa


class KhoaForm(forms.ModelForm):
    class Meta:
        model = khoa
        fields = ("ma_khoa", "ten_khoa")
        labels = {"ma_khoa": "Mã khoa", "ten_khoa": "Tên khoa"}
        widgets = {
            "ma_khoa": forms.TextInput(attrs={"maxlength": 20}),
            "ten_khoa": forms.TextInput(attrs={"maxlength": 200}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm")

    def clean_ma_khoa(self):
        value = self.cleaned_data["ma_khoa"].strip().upper()
        duplicates = khoa.objects.filter(ma_khoa__iexact=value)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("Mã khoa đã được sử dụng.")
        return value

    def clean_ten_khoa(self):
        value = self.cleaned_data["ten_khoa"].strip()
        if not value:
            raise forms.ValidationError("Vui lòng nhập tên khoa.")
        return value


class BoMonForm(forms.ModelForm):
    class Meta:
        model = bo_mon
        fields = ("khoa", "ma_bo_mon", "ten_bo_mon")
        labels = {
            "khoa": "Khoa chủ quản",
            "ma_bo_mon": "Mã bộ môn",
            "ten_bo_mon": "Tên bộ môn",
        }
        widgets = {
            "ma_bo_mon": forms.TextInput(attrs={"maxlength": 20}),
            "ten_bo_mon": forms.TextInput(attrs={"maxlength": 200}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm")
        faculty_queryset = khoa.objects.filter(dang_hoat_dong=True)
        if self.instance.pk and self.instance.khoa_id:
            faculty_queryset = khoa.objects.filter(
                Q(dang_hoat_dong=True) | Q(pk=self.instance.khoa_id)
            )
        self.fields["khoa"].queryset = faculty_queryset.order_by("ten_khoa")

    def clean_ma_bo_mon(self):
        value = self.cleaned_data["ma_bo_mon"].strip().upper()
        faculty = self.cleaned_data.get("khoa")
        duplicates = bo_mon.objects.filter(khoa=faculty, ma_bo_mon__iexact=value)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("Mã bộ môn đã được sử dụng trong khoa này.")
        return value

    def clean_ten_bo_mon(self):
        value = self.cleaned_data["ten_bo_mon"].strip()
        if not value:
            raise forms.ValidationError("Vui lòng nhập tên bộ môn.")
        return value
