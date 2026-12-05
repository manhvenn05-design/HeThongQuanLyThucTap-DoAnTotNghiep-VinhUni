# Kế hoạch hoàn tất Sprint 5 — Chấm điểm

**Trạng thái:** Đang rà soát; chưa nghiệm thu · **Cập nhật:** 2026-12-05 · **Mốc code:** `09e9a27` — `feat: start sprint 5 grading workflows`
**Quyết định hội đồng:** một buổi cho mỗi hội đồng; lịch/địa điểm nằm trên `hoi_dong`.

> Roadmap, thứ tự ưu tiên, quy tắc dữ liệu và quy trình phối hợp chung nằm trong [`KE_HOACH_TONG_THE.md`](KE_HOACH_TONG_THE.md). Yêu cầu nghiệp vụ chi tiết nằm trong [`Mô Tả Dự Án.md`](Mô%20Tả%20Dự%20Án.md).

## Phạm vi nghiệm thu

Sprint 5 gồm UC19–24 và UC31. UC25–27 thuộc Sprint 6, chưa triển khai trong kế hoạch này.

| UC | Tiêu chí cần xác minh trước khi đóng sprint |
|---|---|
| UC19 — Nộp báo cáo cuối | Đúng chủ hồ sơ/trạng thái/mốc; không nộp trùng; tệp riêng tư và tải đúng quyền; cờ trễ chính xác; thông báo GVHD; hồ sơ xác minh chọn ổn định |
| UC20 — Điểm nơi thực tập | Chỉ GVHD; chỉ hồ sơ thực tập; bắt buộc xác nhận và ngày đối chiếu bản gốc; hồ sơ cần xác minh chưa có kết quả thì không gửi được |
| UC21 — Điểm hướng dẫn | Lưu nháp/gửi chính thức; kiểm tra trọng số; điểm đã gửi bị khóa; chỉ chuyển trạng thái khi đủ thành phần GVHD bắt buộc |
| UC22 — Phân công chấm | Trưởng khoa đúng khoa; GVPB khác GVHD; hội đồng/thành viên đúng khoa; một buổi mỗi hội đồng; hồ sơ không bị gán lặp; thông báo đúng người |
| UC23 — Phản biện | Chỉ người phản biện được giao xem/chấm; nháp sửa được; gửi xong khóa |
| UC24 — Hội đồng | Chỉ thành viên của hội đồng được giao chấm; mỗi thành viên có phiếu riêng; lịch hiển thị từ hội đồng |
| UC31 — Xác minh nơi thực tập | Lựa chọn ngẫu nhiên ổn định; lưu ngày/kết quả/ghi chú; nghi vấn gắn cờ và báo Trưởng khoa; kết quả là điều kiện trước khi gửi điểm |

## Trình tự công việc

### 1. Đối chiếu code với nghiệp vụ

- [ ] Lập bảng theo từng UC gồm service, selector, view/URL, template và test tương ứng.
- [ ] Đánh dấu `Đã có bằng chứng`, `Thiếu test`, `Cần sửa` hoặc `Ngoài phạm vi` cho từng yêu cầu.
- [ ] Rà mọi vai trò và ranh giới khoa/hồ sơ; rà các nhánh Thực tập và Đồ án.
- [ ] Tìm dữ liệu giả, nút chưa nối hành động, enum/mã kỹ thuật lộ ra giao diện.

**Cổng qua bước:** không còn yêu cầu UC19–24/31 chưa được phân loại; các sai khác đã được ghi thành việc cụ thể.

### 2. Sửa khoảng trống và viết test

- [ ] Chỉ sửa những khoảng trống có bằng chứng ở bước 1; không viết lại luồng đã đúng.
- [ ] Với mỗi dịch vụ: kiểm tra thành công, sai vai trò, sai hồ sơ/khoa, sai trạng thái, thiếu điều kiện và dữ liệu biên.
- [ ] Kiểm tra thang điểm 0–10, độ chính xác 2 chữ số, cấu hình trọng số và tính bất biến sau gửi.
- [ ] Kiểm tra đối chiếu/xác minh, thông báo nghi vấn, tệp riêng tư và audit log không chứa điểm.
- [ ] Kiểm tra hồ sơ phản biện/hội đồng và nhiều thành viên hội đồng.

**Cổng qua bước:** test mới chứng minh được quy tắc nghiệp vụ và ngăn request giả mạo vượt kiểm tra phía server.

### 3. Kiểm tra giao diện bằng dữ liệu cô lập

- [ ] Dùng test database/fixture riêng; không ghi vào SQLite nghiệp vụ.
- [ ] Rà portal Sinh viên, portal Giảng viên theo vai trò GVHD/GVPB/Hội đồng và dashboard Trưởng khoa.
- [ ] Kiểm tra CSRF, validation, thông báo thành công/lỗi, trạng thái khóa điểm, tải tệp và nhãn tiếng Việt.
- [ ] Xác nhận mọi nút Sprint 5 có hành động thật; không còn dữ liệu minh họa giả.

**Cổng qua bước:** mỗi màn hình/luồng trong phạm vi có kết quả UI kiểm chứng được.

### 4. Regression và nghiệm thu

- [ ] Trong PowerShell, chạy `$env:DEBUG='True'; .\.venv\Scripts\python.exe manage.py check`.
- [ ] Chạy `.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run`; kỳ vọng `No changes detected`.
- [ ] Chạy `.\.venv\Scripts\python.exe manage.py test` và lưu số test/kết quả.
- [ ] Chạy `git diff --check`; xác nhận không sửa schema/migration/SQLite ngoài phương án đã được duyệt.
- [ ] Cập nhật `AGENT_CONTEXT.md`, commit và push phần đã review.

**Đóng Sprint 5 khi:** mọi UC trong phạm vi có kiểm thử và bằng chứng UI; toàn bộ regression đạt; không còn lỗi chặn, dữ liệu giả hoặc vi phạm quyền/liêm chính điểm. Sau đó mới bắt đầu kế hoạch Sprint 6.

## Điểm bắt đầu tiếp theo

Thực hiện bước 1: lập bảng đối chiếu UC19–24/31 với code và test hiện tại. Không sửa code cho tới khi bảng này nêu rõ khoảng trống, trừ lỗi rõ ràng làm hỏng luồng hiện tại.
