"""Test hồi quy cho các lỗi bảo mật đã sửa: XSS trong thuộc tính onclick, SECRET_KEY mẫu."""
import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase
from django.urls import reverse

from accounts.models import nguoi_dung
from phancong.tests import _Sprint2DuLieuMau


class BienTrongThuocTinhSuKienTests(SimpleTestCase):
    """
    HTML-escape không đủ bên trong onclick="ham('{{ ten }}')": trình duyệt giải mã &#x27; thành ' trước khi chạy JS.
    Mọi biến trong thuộc tính on* phải qua |escapejs, trừ ID/số đếm/mã cố định do hệ thống sinh ra.
    """
    AN_TOAN = re.compile(r"\|escapejs$|(\.|^)id$|_id\|default:''$|(\.|_)(count|cho_gui|cho_xac_nhan|dong_hop_le|so_hop_le)$|^p\.key$")

    def test_moi_bien_trong_onclick_deu_duoc_escapejs(self):
        loi = []
        for tep in (Path(settings.BASE_DIR) / "templates").rglob("*.html"):
            noi_dung = tep.read_text(encoding="utf-8")
            for m in re.finditer(r'\son[a-z]+="([^"]*)"', noi_dung):
                for bien in re.findall(r"\{\{\s*(.*?)\s*\}\}", m[1]):
                    if not self.AN_TOAN.search(bien):
                        loi.append(f"{tep.name}:{noi_dung[:m.start()].count(chr(10)) + 1} {{{{ {bien} }}}}")
        self.assertEqual(loi, [])


class TenSinhVienChuaMaDocTests(_Sprint2DuLieuMau):
    def test_ten_doc_hai_khong_thoat_khoi_chuoi_js(self):
        nguoi_dung.objects.filter(loai_nguoi_dung="SINH_VIEN").update(ho_ten="x');alert(1);//")
        resp = self.client.get(reverse("phancong:dashboard_dot", kwargs={"dot_id": self.dot_test.id}))
        su_kien = []

        class Doc(HTMLParser):
            def handle_starttag(self, tag, attrs):
                su_kien.extend(v for k, v in attrs if k == "onclick" and "openAssignModal" in v)

        Doc().feed(resp.content.decode())
        self.assertTrue(su_kien)
        for js in su_kien:
            self.assertIn("alert", js)          # tên vẫn được truyền vào hàm
            self.assertNotIn("x');", js)        # nhưng không đóng được chuỗi JS


class SecretKeyMauTests(SimpleTestCase):
    def _nap_settings(self, key, debug):
        return subprocess.run(
            [sys.executable, "-c", "import config.settings as s; print(s.SECRET_KEY)"],
            cwd=settings.BASE_DIR, capture_output=True, text=True,
            env={**os.environ, "SECRET_KEY": key, "DEBUG": debug, "ALLOWED_HOSTS": "example.test"},
        )

    def test_khoa_trong_env_example_bi_tu_choi_khi_trien_khai(self):
        mau = re.search(r"^SECRET_KEY=(.*)$", (Path(settings.BASE_DIR) / ".env.example").read_text(encoding="utf-8"), re.M)[1].strip()
        kq = self._nap_settings(mau, "False")
        self.assertNotEqual(kq.returncode, 0)
        self.assertIn("SECRET_KEY must be set", kq.stderr)

    def test_khoa_rieng_duoc_chap_nhan(self):
        kq = self._nap_settings("khoa-rieng-dai-va-ngau-nhien-0123456789", "False")
        self.assertEqual(kq.returncode, 0, kq.stderr)
