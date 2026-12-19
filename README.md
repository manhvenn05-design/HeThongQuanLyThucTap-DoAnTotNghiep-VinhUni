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

### Xem bản giao diện của Duy

Bản giao diện công khai và các hiệu ứng đang ở nhánh `duy` trong [fork của Duy](https://github.com/ToiLaNguyenDuyz/HeThongQuanLyThucTap-DoAnTotNghiep-VinhUni/tree/duy), chưa gộp vào `main` của repo nhóm. Nhóm trưởng có thể xem [pull request nháp #1](https://github.com/manhvenn05-design/HeThongQuanLyThucTap-DoAnTotNghiep-VinhUni/pull/1) hoặc lấy bản này bằng:

```powershell
git clone --branch duy https://github.com/ToiLaNguyenDuyz/HeThongQuanLyThucTap-DoAnTotNghiep-VinhUni.git
cd HeThongQuanLyThucTap-DoAnTotNghiep-VinhUni
```

Sau khi thực hiện các bước cài đặt bên dưới, mở `http://127.0.0.1:8000/` để xem trang chủ công khai, hoặc `/login/` để vào hệ thống. Pull request chỉ để xem và thảo luận; nhóm trưởng quyết định khi nào gộp vào `main`.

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

### Bước 5: Tạo database phát triển và tài khoản demo
Hai lệnh dưới đây tạo file `dev.sqlite3` mới (mỗi máy một file riêng, không đưa lên GitHub) rồi dựng khoa, 4 bộ môn, Trưởng khoa, 5 giảng viên và tài khoản quản trị:
```powershell
python manage.py migrate
python manage.py demo_khoi_tao
```
Tài khoản sau khi chạy (mật khẩu chung `Demo@2026`): `CB_TK01` (Trưởng khoa), `CB_GV01`–`CB_GV05` (giảng viên), `QT01` (quản trị). Sinh viên được đưa vào bằng bước nhập Excel trên giao diện Trưởng khoa (file mẫu ở `demo_data/`), xem [`docs/HUONG_DAN_DEMO.md`](docs/HUONG_DAN_DEMO.md).

`demo_khoi_tao` tự từ chối chạy nếu `DATABASE_NAME` trống hoặc trỏ vào `db.sqlite3`. Không chạy `migrate`, `loaddata`, reset hoặc seed lên SQLite đang có dữ liệu nghiệp vụ. Muốn làm lại từ đầu: tắt server, xóa `dev.sqlite3`, chạy lại hai lệnh trên.

### Bước 6: Khởi chạy máy chủ phát triển
```bash
python manage.py runserver
```
👉 Mở trình duyệt truy cập: **`http://127.0.0.1:8000/`** (trang chủ công khai); biểu mẫu đăng nhập ở **`/login/`**.

---

## 3. TÀI KHOẢN PHÁT TRIỂN

Tài khoản demo do `demo_khoi_tao` tạo (bước 5) chỉ dùng trên máy phát triển, mật khẩu `Demo@2026`. Không dùng các tài khoản và mật khẩu này cho hệ thống thật.

## 4. QUY TRÌNH LÀM VIỆC & GIT

`main` là đầu code duy nhất của dự án. Mỗi thành viên làm trên nhánh mang tên mình (`duy`, `duc`), không ai push thẳng lên `main`. Roadmap ở `docs/KE_HOACH_TONG_THE.md`; trạng thái bàn giao ở `AGENT_CONTEXT.md`.

### Bắt đầu phiên

```powershell
git checkout <nhanh-cua-ban>      # duy hoặc duc
git pull origin main              # lấy code mới nhất đã được duyệt
```

Nếu code mới có migration, chạy `python manage.py migrate` (trên `dev.sqlite3` của máy mình) trước khi `runserver`.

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
