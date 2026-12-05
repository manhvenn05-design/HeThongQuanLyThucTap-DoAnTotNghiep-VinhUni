# Kế hoạch rà soát và chốt Sprint 5

**Cập nhật:** 2026-12-05  
**Nhánh:** `feature/sprint4-thuchien`  
**Mốc làm việc:** commit `09e9a27` — `feat: start sprint 5 grading workflows`

## Mục tiêu

Hoàn tất Sprint 5 (`CHAM_DIEM`) theo các UC19–24 và UC31 trong `docs/Mô Tả Dự Án.md`, bảo đảm đúng vai trò, đúng tiến trình hồ sơ, không lộ điểm và không làm thay đổi schema/dữ liệu SQLite. Chỉ chuyển sang Sprint 6 sau khi các tiêu chí nghiệm thu dưới đây có bằng chứng.

## Trạng thái đầu vào

- Đã có bản triển khai đầu cho nộp báo cáo cuối, nhập/gửi điểm, xác minh nơi thực tập và phân công phản biện/hội đồng.
- Đã chốt nghiệp vụ: **mỗi hội đồng có một buổi bảo vệ**; lịch và địa điểm thuộc `hoi_dong`.
- Kiểm chứng gần nhất tại commit `09e9a27`: 117/117 test đạt, `manage.py check` sạch, `makemigrations --check --dry-run` không phát hiện thay đổi.
- Chưa kiểm thử trực quan trên trình duyệt; test hiện có chưa được xem là bằng chứng bao phủ mọi nhánh nghiệp vụ.
- UC25–27 thuộc Sprint 6, không nằm trong mục tiêu chốt Sprint 5.

## Nguyên tắc làm việc

1. Đọc `AGENT_CONTEXT.md`, `GEMINI.md`, tài liệu nghiệp vụ và schema chuẩn trước khi sửa.
2. Không sửa trực tiếp SQLite thật; không thêm/xóa bảng, cột, enum hoặc migration trong kế hoạch này.
3. Mọi chuyển trạng thái hồ sơ đi qua `core/state.py`; nghiệp vụ nằm trong services, truy vấn có kiểm soát quyền nằm trong selectors.
4. Không ghi điểm vào audit log; không đưa GPA đầu vào cho Giảng viên/Sinh viên; Sinh viên không được nhập điểm.
5. Mỗi thay đổi phải có kiểm thử cho trường hợp hợp lệ, không đủ điều kiện và sai quyền.
6. Không đánh dấu hoàn tất nếu chỉ có test xanh mà chưa rà lại toàn bộ yêu cầu và giao diện.

## Các giai đoạn

### Giai đoạn 1 — Lập bản đồ yêu cầu và code hiện tại

- Đối chiếu UC19–24, UC31 với service, selector, view, URL, template và test.
- Tìm dữ liệu giả, nút không có hành động thật, trạng thái/nhãn kỹ thuật còn lộ ra UI.
- Ghi rõ mỗi yêu cầu: đã có bằng chứng, thiếu kiểm thử, hoặc cần sửa.
- **Điều kiện qua:** không có Use Case nào bị bỏ sót; mọi khoảng trống đều có cách xử lý được nêu trước khi code.

### Giai đoạn 2 — Kiểm tra và hoàn thiện nghiệp vụ, phân quyền

- **UC19:** chỉ chủ hồ sơ nộp được; đúng trạng thái và mốc; chặn nộp trùng; tệp ở private storage; có quyền tải phù hợp; báo cáo nộp trễ được ghi nhận.
- **UC20:** chỉ GVHD phụ trách nhập điểm nơi thực tập; phải xác nhận đã đối chiếu bản gốc và ngày đối chiếu; không cho gửi nếu hồ sơ cần xác minh chưa có kết quả.
- **UC21:** GVHD lưu nháp và gửi điểm; điểm đã gửi bị khóa; hồ sơ chỉ chuyển bước khi đủ các thành phần GVHD có trọng số cần thiết.
- **UC22:** chỉ Trưởng khoa đúng khoa phân công; GVPB khác GVHD; hội đồng và thành viên cùng khoa; một buổi/hội đồng; không phân công chồng hoặc lặp ngoài quy tắc.
- **UC23:** chỉ GVPB được giao hồ sơ mới xem/chấm; nháp có thể sửa; gửi xong thì khóa.
- **UC24:** chỉ thành viên của đúng hội đồng được chấm; mỗi người chấm lưu một phiếu riêng; lịch hiển thị từ hội đồng.
- **UC31:** lựa chọn ngẫu nhiên không bị đổi khi tải lại; ghi ngày/kết quả/ghi chú; nghi vấn thông báo Trưởng khoa; kết quả xác minh là điều kiện trước khi gửi điểm nơi thực tập.
- Rà lại dữ liệu nhạy cảm và audit log trên tất cả các luồng chấm.
- **Điều kiện qua:** mỗi hành động được kiểm tra quyền ở phía server; gửi điểm không thể vượt qua điều kiện nghiệp vụ bằng cách tự sửa request.

### Giai đoạn 3 — Ma trận kiểm thử và bổ sung test

Viết/bổ sung test theo ma trận sau, ưu tiên test dịch vụ và test client:

| Nhóm | Trường hợp cần có bằng chứng |
|---|---|
| Danh tính và quyền | SV khác hồ sơ; GVHD khác người phụ trách; GVPB chưa được giao; giảng viên ngoài hội đồng; Trưởng khoa khác khoa |
| Trạng thái và thời điểm | Mốc chưa mở; sai trạng thái hồ sơ/đợt; thiếu trọng số; hồ sơ đã có kết quả hoặc đã gửi điểm |
| Điểm và xác minh | Điểm ngoài 0–10; quá hai chữ số thập phân; chưa đối chiếu; chưa có kết quả xác minh; kết quả nghi vấn gửi cảnh báo |
| Phân công | GVPB trùng GVHD; giảng viên/hồ sơ khác khoa; chọn trùng hồ sơ; thành viên hội đồng không hợp lệ; lịch một buổi được lưu đúng trên hội đồng |
| Bảo mật | Tệp báo cáo không truy cập công khai; GPA không xuất hiện ở portal giảng viên/SV; audit log không chứa giá trị điểm |
| UI | Trang render dữ liệu thật/fixture; form có CSRF; thao tác lỗi hiển thị thông báo; không còn nút giả ở luồng Sprint 5 |

- **Điều kiện qua:** toàn bộ test mới và test hồi quy đều đạt; kiểm tra các ràng buộc cho cả Thực tập và Đồ án.

### Giai đoạn 4 — Rà giao diện trên dữ liệu cô lập

- Dùng fixture/test database riêng hoặc cấu hình database tạm; không dùng SQLite nghiệp vụ thật.
- Rà portal Sinh viên, portal Giảng viên theo cả GVHD/GVPB/Hội đồng và dashboard Trưởng khoa.
- Xác nhận nhãn tiếng Việt, thời gian/địa điểm hội đồng, trạng thái khóa điểm, lỗi validation và thông báo.
- **Điều kiện qua:** mọi màn hình của UC19–24/31 dùng dữ liệu thật từ test setup, không có nút xác nhận thành công giả.

### Giai đoạn 5 — Regression, handoff và quyết định đóng Sprint

- Trong PowerShell, chạy `$env:DEBUG='True'; .\.venv\Scripts\python.exe manage.py check`.
- Chạy `.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run`; kết quả mong đợi: `No changes detected`.
- Chạy toàn bộ `.\.venv\Scripts\python.exe manage.py test`.
- Rà `git diff --check`, xác nhận không có model/migration hay thay đổi dữ liệu SQLite ngoài dự kiến.
- Cập nhật `AGENT_CONTEXT.md` bằng những gì đã làm, test đã chạy, điều chưa xác minh; commit/push khi điểm dừng đã review được.
- **Điều kiện đóng Sprint 5:** UC19–24/31 có test và bằng chứng UI; toàn bộ kiểm tra sạch; không còn luồng giả; không vi phạm quy tắc dữ liệu/phân quyền.

## Sau khi Sprint 5 được chốt

Chuyển sang Sprint 6 và lập kế hoạch riêng cho UC25–27: kiểm tra đủ điểm, tính điểm theo snapshot trọng số, chốt/lưu kết quả, hiển thị kết quả cho đúng Sinh viên. Không bắt đầu triển khai Sprint 6 trước khi điều kiện đóng Sprint 5 đạt.

## Mẫu cập nhật sau mỗi phiên

- Giai đoạn/UC đã xử lý:
- Files và quy tắc nghiệp vụ đã thay đổi:
- Test đã chạy và kết quả:
- Schema/SQLite: xác nhận không thay đổi:
- Vấn đề còn lại và bước tiếp theo:
- Commit/remote:
