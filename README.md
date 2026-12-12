# HỆ THỐNG QUẢN LÝ THỰC TẬP & ĐỒ ÁN TỐT NGHIỆP
> **Đơn vị đào tạo**: Trường Kỹ thuật và Công nghệ – Đại học Vinh (Vinh University 1959)  
> **Kiến trúc phát triển**: Django MVT Phân tầng (Layered Architecture: `models` - `services` - `selectors` - `views` - `templates`)  
> **Cơ sở dữ liệu**: SQLite (Môi trường Dev) $\rightarrow$ PostgreSQL (Môi trường Production)

---

## 1. GIỚI THIỆU TỔNG QUAN

Hệ thống được xây dựng nhằm số hóa toàn diện quy trình tổ chức, theo dõi và đánh giá thực tập & đồ án tốt nghiệp cho sinh viên:
- **Phạm vi nghiệp vụ**: 31 Use Case cốt lõi (UC01 – UC31), trải qua 6 giai đoạn vòng đời (Sprint 1 đến Sprint 6).
- **Mô hình CSDL**: Chuẩn hóa 32 bảng liên kết chặt chẽ theo đặc tả đào tạo của nhà trường.
- **Phân quyền vai trò (Role-Based Access Control)**:
  - 🎓 **Trưởng khoa**: Mở đợt, cấu hình thời lượng đợt, duyệt danh sách, giám sát toàn khóa.
  - 👨‍🏫 **Giảng viên**: Ba vai trò độc lập (Hướng dẫn, Phản biện, Hội đồng bảo vệ).
  - 👨‍🎓 **Sinh viên**: Đăng ký đề tài, nộp minh chứng, theo dõi tiến độ và điểm số.

---

## 2. HƯỚNG DẪN CÀI ĐẶT NHANH CHO THÀNH VIÊN TRONG NHÓM (GETTING STARTED)

Dành cho các thành viên trong nhóm khi vừa tải (clone) mã nguồn về máy:

### Bước 1: Tải mã nguồn về máy
```bash
git clone https://github.com/<tai-khoan>/<ten-repo>.git
cd <ten-repo>
```

### Bước 2: Khởi tạo & Kích hoạt Môi trường ảo (Python Virtual Environment)
* **Trên hệ điều hành Windows (PowerShell / Git Bash)**:
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\activate
  ```
* **Trên hệ điều hành macOS / Linux**:
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

### Bước 3: Cài đặt danh sách thư viện bắt buộc
```bash
pip install -r requirements.txt
```

### Bước 4: Thiết lập file cấu hình môi trường (.env)
Tạo file `.env` từ mẫu `.env.example`:
* **Windows**:
  ```powershell
  copy .env.example .env
  ```
* **macOS / Linux**:
  ```bash
  cp .env.example .env
  ```
Mẫu này chọn `dev.sqlite3` để phát triển riêng, không tự dùng `db.sqlite3` có thể đã chứa dữ liệu. Nếu cần mở một database SQLite khác, đổi `DATABASE_NAME` trong `.env` (đường dẫn tương đối tính từ thư mục dự án; đường dẫn tuyệt đối cũng được).

### Bước 5: Đồng bộ Cơ sở dữ liệu & Nạp dữ liệu mẫu (Seed Data)
Chạy lần lượt 2 lệnh sau để tạo bảng CSDL và nạp sẵn 26 tài khoản người dùng cùng 4 đợt mẫu:
```bash
python manage.py migrate
python manage.py loaddata fixtures/seed_data.json
```
Chỉ chạy trên database phát triển mới/trống được chọn bởi `DATABASE_NAME`. Không chạy `migrate`, `loaddata`, reset hoặc seed lên SQLite đang có dữ liệu nghiệp vụ; xem quy tắc trong `docs/KE_HOACH_TONG_THE.md` trước khi thao tác với database hiện hữu. Fixture có danh tính nghiệp vụ mẫu; hãy tự tạo superuser bằng `python manage.py createsuperuser` để đăng nhập quản trị, không giả định fixture cung cấp mật khẩu dùng được.

Fixture chỉ chứa danh tính và dữ liệu nghiệp vụ mẫu, không chứa tài khoản Django, session hay mật khẩu. Để mở các dashboard nghiệp vụ sau khi nạp fixture, tạo superuser với username trùng `ma_dinh_danh_cong` của hồ sơ Trưởng khoa được nạp; để thử cổng giảng viên/sinh viên, tạo tài khoản Django có username trùng mã định danh của hồ sơ tương ứng rồi đặt mật khẩu riêng trong Django Admin. Không dùng chung mật khẩu mẫu.

### Bước 6: Khởi chạy máy chủ phát triển
```bash
python manage.py runserver
```
👉 Mở trình duyệt truy cập: **`http://127.0.0.1:8000/`** (Hệ thống sẽ hiển thị ngay màn hình Đăng nhập học thuật).

---

## 3. TÀI KHOẢN PHÁT TRIỂN

Tài khoản đăng nhập phụ thuộc dữ liệu fixture và cấu hình từng môi trường. Không có mật khẩu mặc định được bảo đảm trong README; không dùng mật khẩu thử nghiệm cho hệ thống thật. Chỉ nạp fixture vào database phát triển trống, không nạp vào SQLite đang có dữ liệu nghiệp vụ.

## 4. QUY TRÌNH LÀM VIỆC & GIT

`main` là đầu code duy nhất của dự án. Mỗi thành viên làm trên nhánh mang tên mình (`duy`, `duc`), không ai push thẳng lên `main`. Roadmap ở `docs/KE_HOACH_TONG_THE.md`; trạng thái bàn giao ở `AGENT_CONTEXT.md`.

### Bắt đầu phiên

```powershell
git checkout <nhanh-cua-ban>      # duy hoặc duc
git pull origin main              # lấy code mới nhất đã được duyệt
```

Đọc `AGENT_CONTEXT.md` và checklist sprint hiện tại. Nếu working tree có thay đổi chưa rõ chủ sở hữu, xem diff và giữ nguyên; không ghi đè.

### Kết thúc phiên

1. Chạy kiểm tra phù hợp; chỉ ghi kết quả thực sự vừa chạy.
2. Cập nhật `AGENT_CONTEXT.md` với việc đã làm, test, điều chưa xác minh và bước kế tiếp.
3. Rà `git status`/diff; chỉ stage file thuộc công việc. Không thêm `.env`, `.venv`, SQLite, media riêng tư hoặc dữ liệu định danh thật.
4. Commit và push lên nhánh của mình: `git push origin <nhanh-cua-ban>`.
5. Mở Pull Request vào `main`, báo nhóm vào xem. Trưởng nhóm duyệt và merge; việc cần đồng thuận thì cả nhóm cùng duyệt.

## 5. NGUYÊN TẮC VÀNG TRÁNH XUNG ĐỘT CODE (MERGE CONFLICT)

1. **Phân chia theo App / File rõ ràng**:
   - Người làm việc với app `dots` thì chỉ sửa các file trong thư mục `dots/`.
   - Người làm việc với app `hoso` thì chỉ sửa các file trong `hoso/`.
   - Tránh việc 2 người cùng sửa chung 1 file template hoặc 1 file view cùng một lúc.
2. **Kỷ luật kiến trúc MVT phân tầng**:
   - Luôn đặt logic nghiệp vụ vào `services.py`.
   - Luôn đặt câu lệnh truy vấn vào `selectors.py`.
   - View (`views.py`) phải giữ thật mỏng, chỉ nhận request và trả về kết quả.
3. **Tuyệt đối không đẩy file rác lên GitHub**:
   - Không đẩy `.env` (chứa khóa bí mật).
   - Không đẩy thư mục ảo `.venv/`, file SQLite nghiệp vụ, media riêng tư hoặc dữ liệu định danh thật.
   - Chỉ cập nhật fixture khi là dữ liệu giả lập đã rà soát, không chứa thông tin cá nhân hoặc mật khẩu thật.
