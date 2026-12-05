# Kế hoạch phát triển tổng thể

**Cập nhật:** 2026-12-05  
**Nhánh làm việc hiện tại:** `feature/sprint4-thuchien`  
**Mục tiêu:** giữ roadmap, trạng thái dự án và cách chuyển giao giữa Antigravity/Codex thống nhất trong một nơi.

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

Nếu nội dung không khớp nhau: dùng tài liệu nghiệp vụ cho hành vi, tài liệu CSDL cho schema, `GEMINI.md` cho quy tắc phát triển. Roadmap không tự tạo thêm nghiệp vụ hoặc ghi đè quyết định đã được người dùng xác nhận. Ghi quyết định đã chốt vào tài liệu nghiệp vụ và `AGENT_CONTEXT.md` khi có liên quan.

## 2. Phạm vi và lộ trình

Hệ thống có 31 Use Case theo 6 giai đoạn vòng đời; phân nhóm chính thức nằm trong `GEMINI.md` và bảng UC ở tài liệu mô tả dự án.

| Giai đoạn | Trạng thái hiện tại | Điều kiện chuyển tiếp |
|---|---|---|
| Sprint 1 — Chuẩn bị (`CHUAN_BI`) | Đã triển khai; tiếp tục qua regression khi sửa phần dùng chung | Đủ UC thuộc Sprint 1, quyền và kiểm thử không thoái lui |
| Sprint 2 — Phân công (`PHAN_CONG`) | Đã triển khai; tiếp tục qua regression khi sửa phần dùng chung | Đủ UC thuộc Sprint 2, phân công và trạng thái đúng |
| Sprint 3 — Chốt đề tài (`CHOT_DE_TAI`) | Đã triển khai; tiếp tục qua regression khi sửa phần dùng chung | Đủ UC thuộc Sprint 3, quyết định đề tài và chuyển trạng thái đúng |
| Sprint 4 — Thực hiện (`THUC_HIEN`) | Code và kiểm thử tự động đã hoàn tất; kiểm tra trình duyệt với dữ liệu phù hợp còn là điều kiện trước phát hành | Nộp minh chứng, nhận xét, theo dõi tiến độ và quyền truy cập đã được kiểm chứng |
| Sprint 5 — Chấm điểm (`CHAM_DIEM`) | Đang hoàn thiện; UC19–24 và UC31 có bản triển khai đầu, chưa đóng Sprint | Đạt checklist và điều kiện đóng tại [`kế hoạch Sprint 5`](Ke_hoach_chot_Sprint5.md) |
| Sprint 6 — Hoàn tất (`HOAN_TAT`) | Chưa bắt đầu | Chỉ bắt đầu sau khi Sprint 5 được nghiệm thu; xử lý UC25–27 |

UC01–02 và UC28–30 là chức năng nền tảng/quản trị dùng xuyên suốt. Khi sửa luồng đăng nhập, phân quyền, thông báo, audit hoặc quản trị, phải kiểm tra regression liên quan dù không thuộc sprint đang làm.

## 3. Trạng thái mốc hiện tại

- Code Sprint 5 gần nhất được kiểm chứng ở commit `09e9a27`: 117/117 test đạt, `manage.py check` sạch, `makemigrations --check --dry-run` không phát hiện thay đổi.
- Sau mốc kiểm thử đó, công việc hiện tại chỉ tinh gọn tài liệu; chưa thay đổi code và chưa chạy lại test.
- Sprint 5 chưa được xác nhận đóng; chưa rà UI toàn bộ trên trình duyệt.
- Nghiệp vụ hội đồng đã được người dùng chốt: **mỗi hội đồng có một buổi bảo vệ**. Dùng `hoi_dong.thoi_gian_bao_ve` và `hoi_dong.dia_diem`; không tạo bảng `buoi_bao_ve`.
- Bước kế tiếp: thực hiện giai đoạn 1 trong kế hoạch Sprint 5 — lập bảng đối chiếu UC với code/test và ghi rõ khoảng trống trước khi sửa.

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
