# AGENT_CONTEXT — Trạng thái bàn giao

Tài liệu ngắn này ghi trạng thái làm việc gần nhất cho Antigravity và Codex. Roadmap toàn dự án ở [`docs/KE_HOACH_TONG_THE.md`](docs/KE_HOACH_TONG_THE.md); checklist Sprint 5 ở [`docs/Ke_hoach_chot_Sprint5.md`](docs/Ke_hoach_chot_Sprint5.md); kế hoạch Sprint 6 ở [`docs/Ke_hoach_Sprint6.md`](docs/Ke_hoach_Sprint6.md).

## Trạng thái hiện tại

| Mục | Trạng thái |
|---|---|
| Nhánh dùng chung | `feature/sprint4-thuchien` |
| Cập nhật handoff | 2026-12-11 — Codex |
| Tip/working tree | Chuẩn bị nghiệm thu localhost đã commit; nhánh `feature/sprint4-thuchien` sạch và được đồng bộ lên GitHub. Chỉ đồng bộ mã nguồn/tài liệu, chưa triển khai lên server |
| Giai đoạn đang làm | UC01–31 đã có code; bản local qua check/test/smoke test. Còn xem giao diện trực quan khi browser khả dụng |
| Sprint 5 | UC19–24/31 đã được đối chiếu và triển khai bằng dữ liệu thật: báo cáo cuối, phiếu chấm, phân công phản biện/hội đồng và xác minh nơi thực tập. Regression mới nhất toàn dự án đạt 144/144 |
| Sprint 6 | UC25–27 đã có preview, chốt nguyên tử, snapshot, dashboard Trưởng khoa và cổng kết quả đúng chủ hồ sơ. Chặn điểm/trọng số không hợp lệ và không hiện điểm cuối một phần |
| Kiểm thử | Toàn bộ hồi quy đạt **144/144** test; `manage.py check` sạch; `makemigrations --check --dry-run` báo `No changes detected` |
| Database | Không sửa model/migration; test chạy trên test database cô lập và đã hủy. SQLite nghiệp vụ không được dùng làm test data |

## Hoàn thiện localhost 2026-12-06

- `config/settings.py` nhận `DATABASE_NAME`; mặc định cũ vẫn là `db.sqlite3`, còn `.env.example` chọn `dev.sqlite3` để database local mới tách riêng.
- Đã bỏ 4 `auth.user`, 39 `sessions.session` và 1 `admin.logentry` rời rạc khỏi `fixtures/seed_data.json`; fixture còn 310 bản ghi nghiệp vụ mẫu và không mang session/password.
- README giải thích cách chọn SQLite dev và tạo tài khoản Django liên kết bằng mã định danh nghiệp vụ; không có mật khẩu mẫu mặc định.
- Database Temp sạch đã migrate, nạp fixture và chạy 12 trang login/quản trị/Sprint 1–6/portal giảng viên/sinh viên qua Django Client (đều 200). Runserver HTTP: `/`, CSS và logo đều 200. Không dùng `db.sqlite3` nghiệp vụ.
- Browser automation host hiện báo không khả dụng; chưa xác nhận giao diện bằng mắt. Không ghi nhận đây là nghiệm thu trực quan.

## Bàn giao tiếp tục — 2026-12-11

- Commit `da5f0a5` chuẩn bị cấu hình nghiệm thu localhost và làm sạch fixture đã được đẩy lên GitHub trên nhánh `feature/sprint4-thuchien`.
- Xác minh trước bàn giao: 144/144 test pass; `manage.py check` sạch; `makemigrations --check --dry-run` không phát sinh thay đổi; 12 route smoke test trả HTTP 200 trên SQLite tạm cô lập.
- Chưa hoàn tất nghiệm thu trực quan trên trình duyệt vì browser automation host không khả dụng. Việc tiếp theo là chạy local bằng database `dev.sqlite3` riêng và kiểm tra luồng/trang cho Trưởng khoa, giảng viên, sinh viên; không dùng `db.sqlite3` nghiệp vụ.
- Không có database, thông tin xác thực hay dữ liệu người dùng nào được đẩy lên GitHub; chưa triển khai server.

## Rà soát chất lượng 2026-12-06

- Cổng giảng viên/sinh viên yêu cầu đúng vai trò; bỏ fallback danh tính mẫu khi selector không có người dùng đăng nhập.
- Gỡ tài khoản/mật khẩu mẫu khỏi trang đăng nhập; bỏ dữ liệu hồ sơ, tiến độ, điểm và số liệu KPI viết cứng. Các KPI còn lại lấy từ selector/đợt hiện hành.
- Nút duyệt đề tài trên cổng giảng viên gửi POST tới UC15 thật; bỏ các thao tác chỉ hiện thông báo thành công nhưng không lưu, gồm xuất Excel/nhắc việc/ban hành yêu cầu mẫu.
- Bỏ số hiệu/ngày thông báo giả; nội dung định hướng còn lại được ghi rõ là gợi ý tham khảo. Nhãn nhật ký bổ sung cho các hành động chuyển trạng thái và lưu nháp điểm.
- Thêm kiểm thử không dùng fallback danh tính và chặn truy cập chéo cổng; fixture chấm điểm gán vai trò giảng viên đúng theo cơ chế UC28.
- Xác nhận: 144/144 test pass; `manage.py check` sạch; `makemigrations --check --dry-run` không phát sinh thay đổi. Không sửa model, migration hay SQLite nghiệp vụ.

## UC28–UC30 — Quản trị dùng chung

- UC28: trang tìm kiếm/tạo tài khoản, khóa/mở và gán vai trò theo khoa/thời hạn; tài khoản mới chờ kích hoạt, không có mật khẩu mặc định. Muốn đăng nhập bằng mật khẩu, quản trị viên thiết lập thông tin xác thực an toàn qua Django Admin.
- UC29: tạo/sửa/ngừng hoạt động khoa và bộ môn; không có thao tác xóa; không cho ngừng khoa khi còn bộ môn hoạt động.
- UC30: nhật ký có lọc người thực hiện/hoạt động/thời gian, phân trang và chỉ đọc; selector chỉ lấy trường cần hiển thị, không trả mô tả tự do hoặc IP.
- Đã sửa audit cấu hình trọng số ở `dots.services`: mô tả ghi hành vi cập nhật cấu hình, không chứa tỷ lệ điểm.
- Không thêm model/migration. Duyệt liên kết Google là phương án dự phòng trong đặc tả và chưa triển khai.
- Kiểm thử cuối sau triển khai đạt 144/144; `check` sạch; `makemigrations --check --dry-run` không phát sinh thay đổi.
- Còn rà giao diện thực tế trước phát hành; không kiểm tra bằng ứng dụng máy tính trong lượt này.

## Tiến độ theo giai đoạn

- **Sprint 1–3:** đã triển khai các luồng UC03–15 theo `GEMINI.md` và tài liệu nghiệp vụ.
- **Sprint 4:** UC16–18 đã qua kiểm thử tự động; kiểm tra trực quan với dữ liệu phù hợp vẫn là bước trước phát hành.
- **Sprint 5:** code và test UC19–24, UC31 đã được gia cố; regression pass. Kiểm tra trực quan vẫn là bước nghiệm thu trước phát hành, chưa thực hiện theo chỉ đạo hiện tại.
- **Sprint 6:** UC25–27 đã được nối dữ liệu thật; tổng kết dùng trọng số dương, trung bình điểm hội đồng, chặn thiếu/ngoài thang điểm và cấu hình âm, giữ snapshot. Regression pass; kiểm tra trực quan để lại trước phát hành.
- **Hội đồng:** người dùng chốt mỗi hội đồng một buổi; dùng `hoi_dong.thoi_gian_bao_ve` và `hoi_dong.dia_diem`, không thêm `buoi_bao_ve`.

## Những gì đã có ở Sprint 5

- UC19: nộp báo cáo cuối vào private storage, kiểm tra quyền/mốc/trạng thái, đánh dấu trễ, thông báo GVHD và chọn hồ sơ xác minh ổn định.
- UC20/21/23/24: lưu nháp/gửi phiếu theo người được giao, kiểm tra khoảng điểm và khóa sau khi gửi; chuyển trạng thái hồ sơ qua `core/state.py`.
- UC22: dashboard Trưởng khoa phân công phản biện hoặc tạo hội đồng một buổi, thành viên và hồ sơ; kiểm tra khoa và xung đột GVHD/GVPB.
- UC31: ghi nhận đối chiếu/kết quả xác minh; nghi vấn gắn cờ và báo Trưởng khoa.
- Đã thêm ma trận UC → code/test trong checklist Sprint 5. UI dùng form thật; cần kiểm tra trực quan trên trình duyệt trước khi đóng sprint.

## Những gì đã có ở Sprint 6

- `chamdiem/services/finalization_service.py`: preview chỉ trả điểm cuối khi đủ mọi điều kiện; giải thích điểm/người chấm còn thiếu, từ chối trọng số âm và điểm ngoài 0–10; chốt nhiều hồ sơ nguyên tử, snapshot trọng số/điểm/nhận xét và chuyển `ho_so`/`dot` qua `core/state.py`.
- `hethong/selectors.py` và dashboard UC25/26: ma trận dùng dữ liệu thật; chỉ hồ sơ đủ điều kiện được chọn chốt.
- Cổng sinh viên UC27 chỉ trả kết quả đã lưu cho đúng sinh viên sở hữu; test xác nhận tài khoản khác không đọc được kết quả.
- Không thêm schema/migration. Kế hoạch chi tiết và cổng nghiệm thu ở [`docs/Ke_hoach_Sprint6.md`](docs/Ke_hoach_Sprint6.md).

## Quyết định và ràng buộc phải giữ

- Nguồn nghiệp vụ: [`docs/Mô Tả Dự Án.md`](docs/Mô%20Tả%20Dự%20Án.md). Schema chuẩn: [`docs/CSDL_He_thong_quan_ly_thuc_tap_Markdowfile.md`](docs/CSDL_He_thong_quan_ly_thuc_tap_Markdowfile.md). Quy tắc kiến trúc/bảo mật: [`GEMINI.md`](GEMINI.md).
- Không sửa, reset, seed hoặc chạy migration trên SQLite dữ liệu nghiệp vụ nếu chưa được người dùng yêu cầu rõ ràng. Dùng test database cô lập.
- Tái sử dụng schema hiện hữu; mọi đề xuất thay đổi schema cần nêu lý do nghiệp vụ, tác động và phương án bảo toàn dữ liệu trước khi áp dụng.
- Mọi chuyển trạng thái `dot`/`ho_so` phải gọi qua `core/state.py`.
- GPA đầu vào chỉ Trưởng khoa xem; Sinh viên không nhập điểm; GVPB khác GVHD; điểm `DA_GUI` bị khóa; audit log không ghi giá trị điểm; UI không hiển thị mã enum cho người dùng.
- Không dùng dữ liệu giả hoặc fallback danh tính để cho thấy một nghiệp vụ đã hoàn tất.

## Việc tiếp theo

Trước phát hành cần rà giao diện Sprint 4–6 và quản trị trên trình duyệt bằng dữ liệu cô lập; không dùng SQLite nghiệp vụ làm dữ liệu kiểm thử.

## Quy trình bàn giao giữa hai AI

1. Đầu phiên: `git status`, pull nhánh dùng chung, đọc file này và roadmap/checklist hiện hành.
2. Giữ nguyên thay đổi chưa rõ chủ sở hữu; xem diff trước mọi thao tác có thể ghi đè.
3. Cuối phiên: chạy kiểm tra phù hợp; cập nhật test, việc còn lại và commit trong file này; commit/push phần đã review để AI tiếp theo pull về.
4. Không chép lại lịch sử cũ vào đầu file; thông tin lịch sử dài hạn thuộc `docs/NHAT_KY_PHIEN_LAM_VIEC.md`.
