# Kế hoạch nghiệm thu Sprint 5 — Chấm điểm

**Trạng thái:** Code/regression đạt; smoke test trên DB cô lập đạt; xem giao diện bằng mắt còn chờ · **Cập nhật:** 2026-12-06 · **Commit code đã rà:** `c3ef949` · **Nhánh:** `feature/sprint4-thuchien`
**Quyết định hội đồng:** một buổi cho mỗi hội đồng; lịch và địa điểm dùng `hoi_dong.thoi_gian_bao_ve`, `hoi_dong.dia_diem`.

Roadmap chung ở [`KE_HOACH_TONG_THE.md`](KE_HOACH_TONG_THE.md). Quy tắc nghiệp vụ ở [`Mô Tả Dự Án.md`](Mô%20Tả%20Dự%20Án.md); schema ở [`CSDL_He_thong_quan_ly_thuc_tap_Markdowfile.md`](CSDL_He_thong_quan_ly_thuc_tap_Markdowfile.md); kiến trúc/bảo mật ở [`../GEMINI.md`](../GEMINI.md).

## Phạm vi và bằng chứng code

Sprint 5 gồm UC19–24 và UC31. Ma trận dưới đây ghi luồng code chính và kiểm thử tự động đã có; đây không thay cho nghiệm thu trực quan trên trình duyệt.

| UC | Luồng code | Bằng chứng tự động |
|---|---|---|
| UC19 — Nộp báo cáo cuối | Private storage, mốc/trạng thái, quyền chủ hồ sơ, báo trễ, thông báo GVHD, chọn xác minh ổn định | `FinalReportSubmissionTestCase`: private file, mở mốc, chủ hồ sơ, chống nộp trùng, tỷ lệ xác minh cấu hình được |
| UC20 — Điểm nơi thực tập | Phiếu GVHD; đối chiếu bản gốc trước khi gửi; cổng kết quả xác minh | `ChamDiemSecurityTestCase`: vai trò, hồ sơ, thang điểm và ngày đối chiếu bắt buộc |
| UC21 — Điểm hướng dẫn | Lưu nháp/gửi, kiểm tra trọng số, khóa sau gửi, chuyển trạng thái qua `core/state.py` | Test gửi/khóa phiếu và chỉ chuyển trạng thái khi đủ thành phần GVHD có trọng số |
| UC22 — Phân công phản biện/hội đồng | Dashboard Trưởng khoa, một buổi mỗi hội đồng, phân khoa và chống trùng GVHD/GVPB | Test quyền/phân công, khác khoa, khác GVHD và tạo hội đồng |
| UC23 — Điểm phản biện | Tab portal lấy phân công thật; mỗi người chỉ lưu/gửi phiếu được giao | Test người phản biện được giao và kiểm tra tab hiển thị form thật |
| UC24 — Điểm hội đồng | Tab portal lấy lịch/hồ sơ thật; mỗi thành viên có phiếu riêng | Test thành viên được giao, phiếu riêng và form portal thật |
| UC31 — Xác minh nơi thực tập | Ngày/kết quả/ghi chú, gắn cờ nghi vấn và thông báo Trưởng khoa | Test bắt buộc ngày/ghi chú, lý do nghi vấn và tỷ lệ chọn cấu hình được |

Các khoảng trống tìm thấy và đã sửa trong lượt hiện tại: tab phản biện/hội đồng còn dữ liệu/nút giả; cổng kết quả sinh viên chưa nối dữ liệu lưu; ngày đối chiếu tự điền khi người dùng bỏ trống; lý do nghi vấn có thể giữ sai giá trị; tỷ lệ lấy mẫu chưa cấu hình được. Các thay đổi dùng schema hiện tại.

## Rà soát và sửa code

- [x] Đối chiếu UC19–24/31 với service, selector, view/URL, template và test; phân biệt code có bằng chứng với UI còn cần xem trực quan.
- [x] Rà quyền theo vai trò, người chấm được giao, hồ sơ/khoa, trạng thái và trường hợp thiếu dữ liệu chính.
- [x] Thay form phản biện/hội đồng giả bằng form lưu nháp/gửi thật; bỏ dữ liệu minh họa khỏi dashboard Sprint 6 và fallback danh tính sinh viên.
- [x] Bổ sung ngày đối chiếu/ghi chú xác minh có kiểm tra server; đặt tỷ lệ xác minh trong cấu hình; ngăn báo cáo cuối do người khác nộp.
- [x] Chạy kiểm thử quy tắc thành công, thiếu/sai điều kiện, nhiều thành viên hội đồng, khóa điểm, snapshot và giới hạn chủ hồ sơ.

## Kiểm tra giao diện và nghiệm thu

- [x] Chạy Django Client trên test database cô lập; kiểm tra dashboard Trưởng khoa, tab phản biện/hội đồng và kết quả sinh viên.
- [x] Smoke test trên database mới ở thư mục Temp: migration, fixture, Django Client cho login/quản trị/Sprint 1–6/cổng Giảng viên/Sinh viên (12 trang trả 200); runserver và static CSS/logo trả 200.
- [ ] Rà trực quan trên trình duyệt bằng database riêng, gồm portal Sinh viên, Giảng viên (GVHD/GVPB/Hội đồng) và Trưởng khoa. Browser automation host hiện không khả dụng.
- [x] Kiểm tra form có CSRF, hành động route thật, nhãn tiếng Việt và trạng thái điểm đã gửi bị khóa qua render/test.
- [x] `manage.py check`: sạch.
- [x] `manage.py makemigrations --check --dry-run`: `No changes detected`.
- [x] `manage.py test`: hồi quy toàn dự án hiện đạt 144/144.
- [x] `git diff --check`: không có lỗi whitespace; không sửa model/migration; SQLite nghiệp vụ không bị thay đổi.
- [x] Cập nhật `AGENT_CONTEXT.md`; code nghiệp vụ đã review/đẩy lên nhánh dùng chung tại commit `c3ef949`.

**Chỉ đóng Sprint 5 sau khi** rà UI trực quan đạt, toàn bộ regression tiếp tục đạt và review diff không còn lỗi chặn về quyền, trạng thái, dữ liệu giả hoặc liêm chính điểm.

## Việc tiếp theo

Khi browser host sẵn sàng, rà giao diện bằng database cô lập; hiện không còn lỗi chặn từ kiểm tra tự động hoặc HTTP smoke. Không ghi dữ liệu fixture vào SQLite nghiệp vụ.
