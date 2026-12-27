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
git clone https://github.com/manhvenn05-design/HeThongQuanLyThucTap-DoAnTotNghiep-VinhUni.git
cd HeThongQuanLyThucTap-DoAnTotNghiep-VinhUni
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

### Bước 4: Chạy hệ thống — database riêng được tạo tự động
```powershell
python manage.py runserver
```
Lần chạy đầu tiên trên máy mới, hệ thống tự làm 3 việc (không cần gõ thêm lệnh nào):
1. Tạo file `.env` từ `.env.example` nếu máy chưa có (kèm `SECRET_KEY` ngẫu nhiên riêng cho máy). File `.env` đã có thì không bao giờ bị sửa.
2. Tạo database riêng `dev.sqlite3` trong thư mục dự án và tạo bảng (`migrate`).
3. Database còn trống thì tạo sẵn tài khoản demo.

Những lần chạy sau, nếu code mới có migration, `runserver` tự cập nhật bảng. Dòng đầu tiên khi chạy luôn in database đang dùng, ví dụ `Database: ...\dev.sqlite3 (phát triển)`.

### Bước 5: Đăng nhập
Mở **`http://127.0.0.1:8000/`** (trang chủ công khai), bấm Đăng nhập hoặc vào thẳng **`http://127.0.0.1:8000/login/`**. Tài khoản demo (mật khẩu chung `Demo@2026`): `CB_TK01` (Trưởng khoa), `CB_GV01`–`CB_GV05` (giảng viên), `QT01` (quản trị). Sinh viên được đưa vào bằng bước nhập Excel trên giao diện Trưởng khoa (file mẫu ở `demo_data/`), xem [`docs/HUONG_DAN_DEMO.md`](docs/HUONG_DAN_DEMO.md).

Đăng nhập cần nhập mã captcha trong ảnh. Nhập sai mật khẩu 6 lần liên tiếp thì tài khoản bị khóa; quản trị viên mở lại ở **Tài khoản & vai trò** (chuyển trạng thái về *Đang hoạt động*). Nếu chính `QT01` bị khóa, chạy `python manage.py mo_khoa_tai_khoan QT01`.

Muốn làm lại database từ đầu: tắt server, xóa `dev.sqlite3`, chạy lại `python manage.py runserver`.

### Quy tắc database (đã được code tự bảo vệ)
- Không khai báo gì thì hệ thống **luôn dùng `dev.sqlite3`**. Database nghiệp vụ `db.sqlite3` chỉ được mở khi đặt rõ `DATABASE_NAME=db.sqlite3`; khi đó dòng đầu in cảnh báo "ĐANG DÙNG DATABASE NGHIỆP VỤ" và `runserver` không tự thay đổi gì.
- Trên `db.sqlite3`, các lệnh `migrate`, `flush`, `loaddata`, `seed_data`, `demo_khoi_tao` bị từ chối. Khi thật sự cần áp migration mới cho dữ liệu thật, người phụ trách đặt `$env:CHO_PHEP_GHI_DB_NGHIEP_VU="1"` trong cùng terminal; hệ thống tự sao lưu vào `local_backups/` trước khi chạy.
- Không gửi file `db.sqlite3` cho người khác. Mọi file `*.sqlite3`, `.env`, `private_media/` đều bị `.gitignore` chặn, không lên GitHub.

---

## 3. TÀI KHOẢN PHÁT TRIỂN

Tài khoản demo (tự tạo ở bước 4 bằng `demo_khoi_tao`) chỉ dùng trên máy phát triển, mật khẩu `Demo@2026`. Không dùng các tài khoản và mật khẩu này cho hệ thống thật.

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
