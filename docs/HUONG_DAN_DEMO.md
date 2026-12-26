# Hướng dẫn chạy và trình bày demo (localhost)

Tài liệu dùng cho buổi báo cáo ngày 12/12/2026. Mọi thao tác dưới đây dùng database demo riêng `dev.sqlite3`; **không dùng `db.sqlite3`** (database nghiệp vụ).

## 0. Chuẩn bị trước giờ trình bày (khoảng 5 phút)

1. Tắt mọi server cũ: vào từng cửa sổ terminal đang chạy `runserver` và bấm `Ctrl+C`. Server cũ chạy trên `db.sqlite3`, không phải database demo.
2. Mở **PowerShell** tại thư mục dự án và chạy server bằng Python trong `.venv`:

   ```powershell
   cd C:\Users\Admin\Documents\ProjectA
   $env:DATABASE_NAME = "dev.sqlite3"
   .\.venv\Scripts\python.exe manage.py runserver
   ```

   Không cần `Activate.ps1`. Phải đặt `DATABASE_NAME` trong **cùng terminal** với lệnh `runserver`.
3. Mở terminal thứ hai, chuẩn bị sẵn để cấp mật khẩu cho sinh viên (bước 2.2):

   ```powershell
   cd C:\Users\Admin\Documents\ProjectA
   $env:DATABASE_NAME = "dev.sqlite3"
   ```

4. Trình duyệt: mở `http://127.0.0.1:8000/`. Nên dùng cửa sổ ẩn danh cho từng vai trò (Trưởng khoa / giảng viên / sinh viên / quản trị) để không phải đăng xuất liên tục.

### Muốn làm lại database demo từ đầu

Tắt server, rồi chạy:

```powershell
$env:DATABASE_NAME = "dev.sqlite3"
Remove-Item .\dev.sqlite3
.\.venv\Scripts\python.exe manage.py demo_khoi_tao
```

Lệnh `demo_khoi_tao` từ chối chạy nếu database là `db.sqlite3`. Không đặt `DATABASE_NAME` thì hệ thống mặc định dùng `dev.sqlite3`; `runserver` cũng tự dựng lại tài khoản demo khi `dev.sqlite3` còn trống.

## 1. Tài khoản có sẵn trong `dev.sqlite3`

Mật khẩu chung: `Demo@2026`

| Tài khoản | Họ tên | Vai trò |
|---|---|---|
| `CB_TK01` | PGS.TS. Nguyễn Văn An | Trưởng khoa (đồng thời là giảng viên) |
| `CB_GV01` | TS. Trần Thị Bình | Giảng viên – BM Kỹ thuật phần mềm |
| `CB_GV02` | TS. Lê Quốc Cường | Giảng viên – BM Hệ thống thông tin |
| `CB_GV03` | ThS. Phạm Minh Đức | Giảng viên – BM Hệ thống thông tin |
| `CB_GV04` | TS. Hoàng Thu Hà | Giảng viên – BM Khoa học máy tính |
| `CB_GV05` | ThS. Đỗ Thanh Hải | Giảng viên – BM Mạng máy tính |
| `QT01` | Quản trị hệ thống | Quản trị viên |

Database chỉ có dữ liệu nền: khoa CNTT, 4 bộ môn, tài khoản và vai trò. Chưa có đợt, sinh viên hay điểm; các dữ liệu này được nhập trực tiếp trong lúc trình bày.

File sinh viên mẫu: `demo_data\danh_sach_sinh_vien_demo.xlsx`, gồm 12 sinh viên hợp lệ và 2 dòng cố ý lỗi (trùng mã, mã quá ngắn) để minh họa bước kiểm tra. Muốn trình bày nhanh hơn, có thể xóa bớt dòng trong file.

## 2. Kịch bản trình bày

Hệ thống có hai loại đợt, mỗi loại có mẫu 13 tuần (1 học kỳ) và một mẫu tùy chỉnh số tuần:

| Loại đợt | Chấm | Trọng số mặc định (chỉnh được) |
|---|---|---|
| **Thực tập tốt nghiệp** | Hội đồng | Hội đồng 50 · Đơn vị thực tập 25 · GVHD 25 |
| **Thực tập chuyên ngành** | GVHD + đơn vị | GVHD 50 · Đơn vị thực tập 50 |

Mẫu 13 tuần có 6 mốc, ghi theo tuần hạn chót:

| Tuần | Mốc |
|---|---|
| 2 | Tiếp nhận và phân công |
| 3 | Chốt đề tài |
| 6 | Tiến độ lần 1 |
| 9 | Tiến độ lần 2 |
| 12 | Nộp báo cáo cuối và giấy xác nhận |
| 13 | Chấm điểm |

Mỗi mốc mở từ hạn chót của mốc trước.

### 2.1. Sprint 1 – Mở đợt từ file đăng ký học phần (Trưởng khoa `CB_TK01`)

Mỗi đợt là một học phần 13 tuần (Thực tập tốt nghiệp hoặc Thực tập chuyên ngành). Phòng Đào tạo gửi file đăng ký học phần có đủ tên học phần, năm học, học kỳ, tuần học, ngày bắt đầu/kết thúc và danh sách sinh viên; một file là một học phần.

1. Đăng nhập `CB_TK01`. Khi khoa chưa có đợt, hệ thống tự mở trang **Mở đợt mới**.
2. Ở khung **Tạo đợt từ file đăng ký học phần**, chọn file demo `demo_data/demo_dang_ky_thuc_tap_tot_nghiep.xlsx` (hoặc bấm link **File demo** ngay trên trang để tải bản tính theo ngày hôm nay), bấm **Đọc file và xem trước**.
3. Trang xem trước cho thấy, chưa lưu gì vào database:
   - Thông tin học phần đọc từ file và đợt sẽ tạo: mã `TTTN-2026-2027-HK2`, loại, hình thức đánh giá, trọng số mặc định.
   - 6 mốc tự sinh theo ngày bắt đầu học phần.
   - 12 sinh viên hợp lệ, 2 dòng lỗi (trùng mã, sai mã) sẽ bị bỏ qua.
4. Hạn mức sinh viên mỗi GVHD được tính tự động: số sinh viên hợp lệ ÷ số giảng viên của khoa, làm tròn lên (12 ÷ 6 = 2). Bấm **Tạo đợt & chuyển sang Phân công**. Hệ thống tạo đợt, mốc, trọng số, 12 hồ sơ và chuyển thẳng sang *Phân công hướng dẫn*.
5. Trang Phân công nhắc *"12/12 sinh viên chưa có điểm đầu vào"* (file đăng ký không có điểm TB). Bấm **Đồng bộ USMART** ngay tại đó để lấy GPA (dịch vụ giả lập). Chỉ Trưởng khoa xem được GPA.
6. Nếu giảng viên từ chối một sinh viên, Trưởng khoa phân công lại bình thường (nút gợi ý phân bổ hoặc gán tay). Vì hạn mức chia sát, sinh viên bị từ chối được giao cho giảng viên đang ít sinh viên nhất dù vượt hạn mức; hệ thống ghi nhật ký phần vượt.
7. Mốc thời gian và trọng số vẫn chỉnh được ở trang **Chuẩn bị đợt** (Điều chỉnh mốc, Tùy chỉnh phân bổ điểm).

Có hai loại file: **file demo** (`demo_data/demo_dang_ky_thuc_tap_*.xlsx`, hoặc link *File demo* trên trang) đặt lịch học sao cho hôm demo rơi vào tuần 11, đúng lúc mốc *Nộp báo cáo cuối* đang mở, nên demo được trọn Sprint 4–5. Năm học, học kỳ, tuần học và ngày trong file tự khớp nhau. Bản trong `demo_data` sinh ngày 26/12/2026 (học từ 12/10/2026 đến 10/01/2027, tuần 6–18, HK1 2026-2027). Nếu demo vào ngày khác, tải lại bằng link trên trang. **File mẫu** (`demo_data/mau_dang_ky_thuc_tap_*.xlsx`) có ngày học cố định trong tương lai (25/01–25/04/2027), dùng để minh họa định dạng. Mỗi file có thêm sheet **Hướng dẫn** mô tả định dạng (bộ đọc chỉ đọc sheet đầu tiên), có thể gửi kèm cho thầy hoặc Phòng Đào tạo. Hệ thống không cho tạo trùng đợt của cùng học phần, năm học, học kỳ.

### 2.2. Kích hoạt tài khoản sinh viên (Quản trị `QT01`)

Có thể làm bất cứ lúc nào trước bước sinh viên đăng ký đề tài.

1. Đăng nhập `QT01` → **Tài khoản & vai trò**. Sinh viên vừa nhập đang ở trạng thái *Chưa kích hoạt*.
2. Chuyển sang *Đang hoạt động* cho những sinh viên sẽ dùng khi demo (ví dụ 2–3 em đầu danh sách).
3. Ở terminal thứ hai, chạy:

   ```powershell
   .\.venv\Scripts\python.exe manage.py demo_khoi_tao --cap-mat-khau
   ```

   Sau lệnh này, sinh viên đăng nhập bằng **mã sinh viên** (ví dụ `2251061001`) với mật khẩu `Demo@2026`.

   Đây chỉ là tiện ích cho localhost. Hệ thống thật không cấp mật khẩu mặc định; tài khoản tạo qua UC28 ở trạng thái chờ kích hoạt.

   **Cách cấp tài khoản dùng khi vận hành thật** (trình bày trong buổi báo cáo): sau khi *Công bố chính thức* ở Sprint 2, Trưởng khoa bấm **Tải tài khoản sinh viên**. File Excel có mỗi GVHD một sheet, mỗi sinh viên một mật khẩu tạm ngẫu nhiên. Sinh viên đăng nhập bằng mã sinh viên + mật khẩu tạm và bị bắt buộc đổi mật khẩu ngay. Sinh viên chưa từng đăng nhập (kể cả đang có mật khẩu demo) cũng được cấp mật khẩu tạm mới khi tải file.

### 2.3. Sprint 2 – Phân công hướng dẫn

1. Đăng nhập `CB_TK01` → **Phân công Hướng dẫn**:
   - **Phân bổ cân bằng GPA**: chia rắn (snake-draft) để phân sinh viên đều cho các giảng viên.
   - **Bảng phân công cán bộ**: xem kết quả; có thể xuất Excel.
   - Bấm **Gửi bản phân công** cho giảng viên.
2. Đăng nhập từng giảng viên có sinh viên (`CB_GV01`… và cả `CB_TK01` nếu được phân). Vào cổng giảng viên → xác nhận phân công → **Đồng ý tất cả**.
3. Quay lại `CB_TK01` → **Kiểm tra & Công bố chính thức**. Hệ thống chỉ cho công bố khi mọi giảng viên đã đồng ý. Sau khi công bố, đợt tự chuyển sang *Chốt đề tài*.

### 2.4. Sprint 3 – Đề tài

1. Giảng viên (ví dụ `CB_GV01`): cổng giảng viên → **Hướng dẫn Thực tập** → thêm **đề tài gợi ý**.
2. Sinh viên (đăng nhập bằng mã sinh viên): **Đề tài Thực tập** → chọn đề tài gợi ý hoặc tự đề xuất.
3. Giảng viên hướng dẫn: **duyệt** hoặc **trả lại kèm góp ý**. Sinh viên sửa và gửi lại, rồi giảng viên duyệt.
4. `CB_TK01` → **Quản lý Đề tài** → **Danh sách đề tài đã chốt** → chuyển sang giai đoạn *Thực hiện*. Sinh viên chưa chốt đề tài vẫn nằm trong danh sách theo dõi.

### 2.5. Sprint 4 – Tiến độ và minh chứng

1. Sinh viên → **Thực tập & Tiến độ**:
   - Nhập **Hồ sơ đơn vị thực tập** (tên công ty, người xác nhận, …). Áp dụng cho cả hai loại đợt.
   - **Nộp minh chứng tiến độ** dạng file hoặc đường link. Minh chứng sẽ được gắn *trễ hạn* vì mốc tiến độ đã qua (xem mục 3). Đây là tính năng ghi nhận nộp muộn của hệ thống.
2. Giảng viên hướng dẫn: nhận xét minh chứng.
3. `CB_TK01` → **Giám sát Tiến độ & Minh chứng**:
   - Bảng theo dõi nộp, danh sách nộp chậm.
   - **Nhắc nhở** sinh viên.
   - Chuyển sang giai đoạn *Chấm điểm*.

### 2.6. Sprint 5 – Báo cáo cuối và chấm điểm

1. Sinh viên → **Báo cáo & Điểm số** → nộp **báo cáo cuối** (PDF). Hồ sơ chuyển sang *Chấm hướng dẫn*.
2. Giảng viên hướng dẫn gửi điểm **Đơn vị thực tập** và điểm **Hướng dẫn** (thang 0–10). Phiếu đã gửi bị khóa.
   - Nếu hồ sơ bị chọn **xác minh nơi thực tập**, giảng viên phải ghi nhận kết quả xác minh trước. Hồ sơ được chọn ngẫu nhiên theo tỷ lệ; có thể không hồ sơ nào bị chọn.
3. Với **Thực tập tốt nghiệp**: `CB_TK01` → **Lập Hội đồng & Lịch bảo vệ**. Nhập tên, thời gian, địa điểm, chọn thành viên và hồ sơ. Từng thành viên vào **Hội đồng Bảo vệ** để chấm. Điểm hội đồng là trung bình của các thành viên.
4. Với **Thực tập chuyên ngành** theo trọng số mặc định: không có phản biện hay hội đồng. Hồ sơ đủ điểm GVHD và đơn vị thì sang thẳng bước tổng kết.
5. Nếu Trưởng khoa cấu hình thêm trọng số **phản biện**: vào **Phân công cán bộ phản biện**. Hệ thống không cho chọn trùng GVHD.

### 2.7. Sprint 6 – Tổng kết và khóa sổ

1. `CB_TK01` → **Tổng kết & Khóa sổ**:
   - Ma trận điểm cho biết hồ sơ nào đủ điều kiện và hồ sơ nào còn thiếu điểm.
   - Chọn hồ sơ đủ điều kiện rồi bấm **chốt kết quả**. Khi mọi hồ sơ trong đợt đã chốt, đợt tự chuyển sang *Hoàn tất*.
2. Sinh viên xem **kết quả cuối** của chính mình. Kết quả chỉ hiện sau khi đã chốt.
3. `QT01` → **Nhật ký hoạt động**: xem lịch sử thao tác. Nhật ký không lưu giá trị điểm.

## 3. Vì sao chọn ngày bắt đầu lùi về quá khứ?

Báo cáo cuối chỉ nộp được khi mốc *Nộp báo cáo cuối* đã mở. Với mẫu 13 tuần, mốc này mở từ **tuần 9** đến **tuần 12**.

- **Ngày bắt đầu `03/10/2026`:** hôm nay rơi vào tuần 10, mốc báo cáo cuối đang mở, nên trình bày trọn luồng trong một buổi được. Đổi lại, các mốc tiến độ đã qua, nên minh chứng tiến độ được gắn *trễ hạn*. Có thể giới thiệu đây là tính năng.
- **Cách khác:** mở đợt với ngày bắt đầu là hôm nay, rồi dùng **Điều chỉnh mốc** để mở sớm mốc cần trình bày, ví dụ đặt ngày mở của mốc nộp báo cáo cuối về hôm nay.
- **Nếu đổi ngày demo:** chọn ngày bắt đầu = ngày demo − 10 tuần.

## 4. Quy tắc nghiệp vụ nên nhấn mạnh khi trình bày

- GPA đầu vào chỉ Trưởng khoa xem được.
- Sinh viên không nhập hoặc sửa điểm.
- Giảng viên phản biện phải khác giảng viên hướng dẫn.
- Phiếu điểm đã gửi bị khóa.
- Mọi chuyển giai đoạn của đợt và hồ sơ đều có kiểm tra điều kiện và ghi nhật ký.
- Trưởng khoa chỉ thao tác trên đợt của khoa mình.

## 5. Giới hạn hiện tại (nên biết trước khi bị hỏi)

- USMART đang là dịch vụ giả lập.
- Quên mật khẩu chưa có luồng tự phục hồi; Trưởng khoa tải lại file chỉ cấp lại cho người chưa tự đặt mật khẩu.
- Một số mục con trên thanh bên của Sprint 5/6 cùng mở một trang tổng hợp, chưa lọc riêng.
