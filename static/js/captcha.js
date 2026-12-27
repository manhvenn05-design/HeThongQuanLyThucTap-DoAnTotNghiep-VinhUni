// Nút "Đổi mã khác": tải ảnh captcha mới, mã cũ hết hiệu lực ở máy chủ.
document.querySelectorAll('[data-captcha]').forEach((khung) => {
  const anh = khung.querySelector('[data-captcha-image]');
  const o_nhap = khung.querySelector('input[name="ma_captcha"]');
  khung.querySelector('[data-captcha-refresh]').addEventListener('click', () => {
    anh.src = `${anh.src.split('?')[0]}?t=${Date.now()}`;
    o_nhap.value = '';
    o_nhap.focus();
  });
});
