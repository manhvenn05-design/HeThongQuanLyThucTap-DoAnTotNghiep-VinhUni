# Kế hoạch phát triển tổng thể

**Cập nhật:** 2026-12-06 · **Nhánh hiện tại:** `feature/sprint4-thuchien` · **Mục tiêu:** giữ roadmap, trạng thái dự án và cách chuyển giao giữa Antigravity/Codex thống nhất trong một nơi.

## 1. Thứ tự tài liệu chuẩn

Các tài liệu có vai trò riêng; không sao chép toàn bộ nội dung của nhau:

| Câu hỏi | Tài liệu chuẩn |
|---|---|
| Nghiệp vụ cần làm và quy tắc từng Use Case | [`Mô Tả Dự Án.md`](Mô%20Tả%20Dự%20Án.md) |
| Bảng, cột, quan hệ và ràng buộc dữ liệu | [`CSDL_He_thong_quan_ly_thuc_tap_Markdowfile.md`](CSDL_He_thong_quan_ly_thuc_tap_Markdowfile.md) |
| Quy tắc phát triển, kiến trúc, bảo mật | [`../GEMINI.md`](../GEMINI.md) |
| Roadmap và thứ tự ưu tiên toàn dự án | Tài liệu này |
| Trạng thái code, kết quả kiểm tra, điểm bàn giao gần nhất | [`../AGENT_CONTEXT.md`](../AGENT_CONTEXT.md) |
| Checklist chi tiết để đóng Sprint 5 | [`Ke_hoach_chot_Sprint5.md`](Ke_hoach_chot_Sprint5.md) |
| Kế hoạch UC25–27 Sprint 6 | [`Ke_hoach_Sprint6.md`](Ke_hoach_Sprint6.md) |

Nếu nội dung không khớp nhau: dùng tài liệu nghiệp vụ cho hành vi, tài liệu CSDL cho schema, `GEMINI.md` cho quy tắc phát triển. Roadmap không tự tạo thêm nghiệp vụ hoặc ghi đè quyết định đã được người dùng xác nhận. Ghi quyết định đã chốt vào tài liệu nghiệp vụ và `AGENT_CONTEXT.md` khi có liên quan.

## 2. Phạm vi và lộ trình

Hệ thống có 31 Use Case theo 6 giai đoạn vòng đời; phân nhóm chính thức nằm trong `GEMINI.md` và bảng UC ở tài liệu mô tả dự án.

| Giai đoạn | Trạng thái hiện tại | Điều kiện chuyển tiếp |
|---|---|---|
| Sprint 1 — Chuẩn bị (`CHUAN_BI`) | Đã triển khai; tiếp tục qua regression khi sửa phần dùng chung | Đủ UC thuộc Sprint 1, quyền và kiểm thử không thoái lui |
| Sprint 2 — Phân công (`PHAN_CONG`) | Đã triển khai; tiếp tục qua regression khi sửa phần dùng chung | Đủ UC thuộc Sprint 2, phân công và trạng thái đúng |
| Sprint 3 — Chốt đề tài (`CHOT_DE_TAI`) | Đã triển khai; tiếp tục qua regression khi sửa phần dùng chung | Đủ UC thuộc Sprint 3, quyết định đề tài và chuyển trạng thái đúng |
| Sprint 4 — Thực hiện (`THUC_HIEN`) | Code/regression đạt; trang Sprint 4 được smoke test trên test DB riêng; xem trực quan bằng trình duyệt còn chờ | Nộp minh chứng, nhận xét, theo dõi tiến độ và quyền truy cập được kiểm chứng trên dữ liệu phù hợp |
| Sprint 5 — Chấm điểm (`CHAM_DIEM`) | Code UC19–24/31 đã triển khai; regression và smoke test trang đạt; xem trực quan còn chờ | Đạt checklist và điều kiện đóng tại [`kế hoạch Sprint 5`](Ke_hoach_chot_Sprint5.md) |
| Sprint 6 — Hoàn tất (`HOAN_TAT`) | Code UC25–27 đã triển khai, gia cố dữ liệu điểm/trọng số; regression và smoke test trang đạt; xem trực quan còn chờ | Đạt cổng tại [`kế hoạch Sprint 6`](Ke_hoach_Sprint6.md) |

UC01–02 và UC28–30 là chức năng nền tảng/quản trị dùng xuyên suốt. Khi sửa luồng đăng nhập, phân quyền, thông báo, audit hoặc quản trị, phải kiểm tra regression liên quan dù không thuộc sprint đang làm.

### Quản trị dùng chung UC28–UC30

- Trạng thái: đã triển khai code và kiểm thử tự động; còn rà giao diện trước phát hành. Không cần thay đổi schema hiện tại.
- UC28: tài khoản mới chờ kích hoạt, không cấp mật khẩu mặc định; trạng thái tài khoản phải đồng bộ với Django authentication; vai trò có phạm vi khoa và ngày hiệu lực.
- UC29: sửa hoặc ngừng sử dụng danh mục; không xóa khoa/bộ môn đã có tham chiếu; chỉ ngừng khoa khi các bộ môn trực thuộc đã ngừng.
- UC30: lọc nhật ký theo người, hành động, thời gian; chỉ đọc; không hiển thị mô tả tự do, IP hoặc giá trị điểm.
- Duyệt liên kết Google vẫn là phương án dự phòng trong đặc tả, chưa nằm trong phần đang triển khai.
- Cổng còn lại: rà giao diện bằng dữ liệu cô lập; không dùng SQLite nghiệp vụ làm dữ liệu test. Kết quả test cuối và commit được ghi trong `AGENT_CONTEXT.md`.

## 3. Trạng thái mốc hiện tại

- Commit rà soát code gần nhất đã push là `c3ef949`. Regression hiện tại đạt 144/144; `manage.py check` sạch; `makemigrations --check --dry-run` báo `No changes detected`.
- Thiết lập localhost dùng `DATABASE_NAME` để chọn SQLite dev riêng; giữ nguyên `db.sqlite3` mặc định cho các cấu hình cũ. Fixture không còn Django user/session/logentry cũ, tránh mang xác thực thử nghiệm không liên kết hồ sơ sang database mới.
- Database tạm mới đã migrate và nạp 310 bản ghi fixture; 12 trang login/quản trị/Sprint/cổng vai trò trả 200 bằng Django Client. Django runserver cũng trả 200 cho trang gốc, CSS và logo. Tất cả chỉ dùng database ở thư mục Temp.
- Sprint 5 và Sprint 6 chưa đánh dấu nghiệm thu trực quan cuối; Sprint 4 cũng còn kiểm tra bằng mắt. Browser automation host hiện không khả dụng, nên bằng chứng hiện tại là test/HTTP smoke, không phải kiểm tra giao diện bằng mắt.
- Nghiệp vụ hội đồng đã được người dùng chốt: **mỗi hội đồng có một buổi bảo vệ**. Dùng `hoi_dong.thoi_gian_bao_ve` và `hoi_dong.dia_diem`; không tạo bảng `buoi_bao_ve`.
- Giai đoạn 1 Sprint 5 đã có ma trận code/test tại [`kế hoạch Sprint 5`](Ke_hoach_chot_Sprint5.md). Đợt rà soát đã xác định và xử lý các tab phản biện/hội đồng còn giả lập, dữ liệu điểm cuối chưa nối, cùng điều kiện ghi ngày/ghi chú xác minh.
- Tiếp theo: khi browser host sẵn sàng, rà các portal trên database cô lập; giữ nguyên database nghiệp vụ. Không đánh dấu nghiệm thu trực quan khi chưa có ảnh/bằng chứng trình duyệt.

## 4. Cách triển khai một Use Case

1. Đọc yêu cầu nghiệp vụ, kiểm tra schema/model hiện tại và ghi nhận điều kiện trước/sau, vai trò, dữ liệu nhạy cảm.
2. Đối chiếu code hiện hữu; không viết lại phần đã đáp ứng yêu cầu. Xác định các truy vấn, dịch vụ, màn hình và kiểm thử cần thiết.
3. Triển khai theo kiến trúc trong `GEMINI.md`: selectors truy vấn, services thực thi nghiệp vụ, `core/state.py` chuyển trạng thái, views điều phối mỏng, templates hiển thị.
4. Thêm kiểm thử cho thành công, điều kiện bị chặn, sai quyền và ranh giới dữ liệu.
5. Kiểm tra màn hình bằng dữ liệu cô lập; không dùng DB thật để tạo dữ liệu kiểm thử.
6. Chạy regression phù hợp, cập nhật `AGENT_CONTEXT.md`, rồi commit/push khi diff đã review được.

**Không nhảy sprint:** chỉ chuyển sang giai đoạn kế khi tiêu chí của sprint hiện tại có bằng chứng, các lỗi chặn đã xử lý và handoff nêu rõ giới hạn còn lại.

## 5. Bảo vệ dữ liệu và schema

- Không sửa, xóa, reset, seed hoặc chạy migration lên SQLite dữ liệu nghiệp vụ khi chưa có yêu cầu rõ ràng.
- Mặc định tái sử dụng schema 32 bảng. Chỉ đề xuất thay đổi schema khi nghiệp vụ không thể biểu diễn an toàn bằng cấu trúc hiện có; trước khi áp dụng cần nêu lý do, tác động, migration cộng dồn và cách bảo toàn dữ liệu để người dùng xem xét.
- Dùng test database cô lập cho test tự động. Khi kiểm tra UI cần dùng fixture hoặc môi trường tạm độc lập.
- Không đưa điểm số vào audit log; GPA đầu vào chỉ dành cho Trưởng khoa; Sinh viên không nhập điểm; điểm `DA_GUI` phải bị khóa.

## 6. Quy trình phối hợp Antigravity ↔ Codex

Hai bên tiếp tục làm trên cùng nhánh Git `feature/sprint4-thuchien` cho đến khi người dùng đổi chiến lược nhánh:

1. Đầu phiên: `git status`, đồng bộ `git pull origin feature/sprint4-thuchien`, đọc `AGENT_CONTEXT.md` và kế hoạch sprint hiện tại.
2. Nếu working tree có thay đổi chưa rõ chủ sở hữu, dừng thao tác ghi đè; kiểm tra diff và giữ nguyên thay đổi đó.
3. Khi bàn giao: chạy kiểm tra phù hợp, ghi đúng commit/test/phần chưa làm trong `AGENT_CONTEXT.md`, commit và push các thay đổi đã review.
4. AI tiếp theo pull nhánh chung và đọc handoff; không dựa vào trí nhớ hội thoại hoặc tạo lại phần đã có.

## 7. Điều kiện cập nhật kế hoạch

Chỉ sửa roadmap khi có thay đổi nghiệp vụ được người dùng chốt, thay đổi phạm vi được phê duyệt, hoặc bằng chứng kỹ thuật làm thay đổi thứ tự/phương án. Mỗi cập nhật phải ghi ngày, lý do và ảnh hưởng tới Sprint đang làm. Chi tiết triển khai theo sprint để ở tài liệu sprint tương ứng; kết quả thực thi để ở `AGENT_CONTEXT.md`.
