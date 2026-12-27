"""
Mã captcha dạng ảnh cho biểu mẫu đăng nhập và tạo tài khoản.

Đáp án chỉ nằm trong session phía máy chủ, có hạn dùng và chỉ dùng được một lần: mỗi lần gửi biểu mẫu
(đúng hay sai) đều hủy mã cũ, nên không thể giải một ảnh rồi dùng lại để dò nhiều mật khẩu.
"""
import math
import random
import secrets
import time
from io import BytesIO

from django.utils.crypto import constant_time_compare
from PIL import Image, ImageDraw, ImageFont

KHOA_PHIEN = "captcha"
DO_DAI_MA = 5
HAN_DUNG_GIAY = 5 * 60

# Bỏ các ký tự dễ nhầm khi ảnh bị méo: 0/O, 1/I/L, 2/Z, 5/S, 6/G, 8/B, U/V.
_CHU_CAI = "ACDEFHJKMNPQRTUWXY"
_CHU_SO = "34679"

_RONG, _CAO = 200, 64
_ngau_nhien = random.SystemRandom()


def sinh_ma_captcha() -> str:
    """Mã ngẫu nhiên luôn có cả chữ cái và chữ số."""
    while True:
        ma = "".join(secrets.choice(_CHU_CAI + _CHU_SO) for _ in range(DO_DAI_MA))
        if any(c in _CHU_CAI for c in ma) and any(c in _CHU_SO for c in ma):
            return ma


def _mau(thap: int, cao: int) -> tuple[int, int, int]:
    return tuple(_ngau_nhien.randint(thap, cao) for _ in range(3))


def _lam_meo(anh: Image.Image, nen: tuple[int, int, int]) -> Image.Image:
    """Xô lệch từng cột điểm ảnh theo hình sin."""
    bien_do = _ngau_nhien.uniform(2.5, 4.5)
    chu_ky = _ngau_nhien.uniform(55, 90)
    pha = _ngau_nhien.uniform(0, 2 * math.pi)
    ket_qua = Image.new("RGB", anh.size, nen)
    for x in range(anh.width):
        lech = round(bien_do * math.sin(2 * math.pi * x / chu_ky + pha))
        ket_qua.paste(anh.crop((x, 0, x + 1, anh.height)), (x, lech))
    return ket_qua


def ve_anh_captcha(ma: str) -> bytes:
    """Vẽ mã thành ảnh PNG có chữ xoay, méo, đường gạch và chấm nhiễu."""
    nen = _mau(232, 250)
    anh = Image.new("RGB", (_RONG, _CAO), nen)
    but = ImageDraw.Draw(anh)
    for _ in range(6):
        but.line(
            [(_ngau_nhien.randint(0, _RONG), _ngau_nhien.randint(0, _CAO)) for _ in range(2)],
            fill=_mau(165, 210), width=2,
        )

    o_rong = (_RONG - 20) / len(ma)
    for i, ky_tu in enumerate(ma):
        font = ImageFont.load_default(size=_ngau_nhien.randint(36, 43))
        o_chu = Image.new("L", (60, 60), 0)
        ImageDraw.Draw(o_chu).text((30, 30), ky_tu, font=font, fill=255, anchor="mm", stroke_width=1)
        o_chu = o_chu.rotate(_ngau_nhien.uniform(-24, 24), resample=Image.Resampling.BICUBIC)
        x = round(10 + o_rong * (i + 0.5) - 30 + _ngau_nhien.randint(-3, 3))
        y = round(_CAO / 2 - 30 + _ngau_nhien.randint(-5, 5))
        anh.paste(Image.new("RGB", o_chu.size, _mau(20, 120)), (x, y), o_chu)

    anh = _lam_meo(anh, nen)
    but = ImageDraw.Draw(anh)
    for _ in range(3):
        but.line(
            [(0, _ngau_nhien.randint(8, _CAO - 8)),
             (_RONG // 2, _ngau_nhien.randint(8, _CAO - 8)),
             (_RONG, _ngau_nhien.randint(8, _CAO - 8))],
            fill=_mau(70, 150), width=1,
        )
    for _ in range(420):
        but.point((_ngau_nhien.randrange(_RONG), _ngau_nhien.randrange(_CAO)), fill=_mau(60, 190))

    dem = BytesIO()
    anh.save(dem, format="PNG")
    return dem.getvalue()


def tao_captcha(session) -> bytes:
    """Sinh mã mới, thay mã cũ trong session và trả về ảnh PNG."""
    ma = sinh_ma_captcha()
    session[KHOA_PHIEN] = {"ma": ma, "het_han": time.time() + HAN_DUNG_GIAY}
    return ve_anh_captcha(ma)


def kiem_tra_captcha(session, gia_tri: str) -> bool:
    """So khớp không phân biệt hoa thường. Luôn hủy mã sau khi kiểm tra, kể cả khi nhập sai."""
    du_lieu = session.pop(KHOA_PHIEN, None)
    if not du_lieu or time.time() > du_lieu["het_han"]:
        return False
    return constant_time_compare((gia_tri or "").strip().upper(), du_lieu["ma"])
