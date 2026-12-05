# AGENT_CONTEXT — Trạng thái bàn giao

Tài liệu ngắn này ghi trạng thái làm việc gần nhất cho Antigravity và Codex. Roadmap toàn dự án ở [`docs/KE_HOACH_TONG_THE.md`](docs/KE_HOACH_TONG_THE.md); checklist Sprint 5 ở [`docs/Ke_hoach_chot_Sprint5.md`](docs/Ke_hoach_chot_Sprint5.md); kế hoạch Sprint 6 ở [`docs/Ke_hoach_Sprint6.md`](docs/Ke_hoach_Sprint6.md).

## Trạng thái hiện tại

| Mục | Trạng thái |
|---|---|
| Nhánh dùng chung | `feature/sprint4-thuchien` |
| Cập nhật handoff | 2026-12-05 — Codex |
| Tip/working tree | Tip trước lượt code này `193cdba`; thay đổi Sprint 5/6 hiện đang ở working tree, chưa commit |
| Giai đoạn đang làm | Rà nghiệm thu Sprint 5 (`CHAM_DIEM`) và Sprint 6 (`HOAN_TAT`) |
| Sprint 5 | UC19–24/31 đã được đối chiếu; đã nối tab phản biện/hội đồng với phân công thật, siết xác minh nơi thực tập và bổ sung test. Còn rà giao diện trình duyệt với dữ liệu cô lập trước khi đánh dấu nghiệm thu |
| Sprint 6 | Đã có service tính/chốt điểm, snapshot kết quả, dashboard Trưởng khoa và cổng kết quả sinh viên; còn rà giao diện trình duyệt với dữ liệu cô lập |
| Kiểm thử | Toàn bộ hồi quy đạt **129/129** test; sau thay đổi nhỏ siết selector theo đúng chủ hồ sơ, Sprint 6 đạt lại **7/7** test. `manage.py check` sạch; `makemigrations --check --dry-run` báo `No changes detected` |
| Database | Không sửa model/migration; test chạy trên test database cô lập và đã hủy. SQLite nghiệp vụ không được dùng làm test data |

## Tiến độ theo giai đoạn

- **Sprint 1–3:** đã triển khai các luồng UC03–15 theo `GEMINI.md` và tài liệu nghiệp vụ.
- **Sprint 4:** UC16–18 đã qua kiểm thử tự động; kiểm tra trực quan với dữ liệu phù hợp vẫn là bước trước phát hành.
- **Sprint 5:** code và test UC19–24, UC31 đã được gia cố; chưa đánh dấu nghiệm thu cuối cho đến khi rà UI trực quan và review diff.
- **Sprint 6:** UC25–27 đã được nối dữ liệu thật; công thức tính điểm lấy các trọng số dương, trung bình điểm hội đồng, chặn thiếu điểm và giữ snapshot. Chưa đánh dấu nghiệm thu cuối đến khi rà UI trực quan và review diff.
- **Hội đồng:** người dùng chốt mỗi hội đồng một buổi; dùng `hoi_dong.thoi_gian_bao_ve` và `hoi_dong.dia_diem`, không thêm `buoi_bao_ve`.

## Những gì đã có ở Sprint 5

- UC19: nộp báo cáo cuối vào private storage, kiểm tra quyền/mốc/trạng thái, đánh dấu trễ, thông báo GVHD và chọn hồ sơ xác minh ổn định.
- UC20/21/23/24: lưu nháp/gửi phiếu theo người được giao, kiểm tra khoảng điểm và khóa sau khi gửi; chuyển trạng thái hồ sơ qua `core/state.py`.
- UC22: dashboard Trưởng khoa phân công phản biện hoặc tạo hội đồng một buổi, thành viên và hồ sơ; kiểm tra khoa và xung đột GVHD/GVPB.
- UC31: ghi nhận đối chiếu/kết quả xác minh; nghi vấn gắn cờ và báo Trưởng khoa.
- Đã thêm ma trận UC → code/test trong checklist Sprint 5. UI dùng form thật; cần kiểm tra trực quan trên trình duyệt trước khi đóng sprint.

## Những gì đã có ở Sprint 6

- `chamdiem/services/finalization_service.py`: preview tính điểm, giải thích điểm/người chấm còn thiếu, chốt nhiều hồ sơ nguyên tử, snapshot trọng số/điểm/nhận xét và chuyển `ho_so`/`dot` qua `core/state.py`.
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

Rà giao diện Sprint 5/6 trên trình duyệt với dữ liệu cô lập; không kết nối hoặc ghi dữ liệu kiểm thử vào SQLite nghiệp vụ. Review `git diff`, rồi chạy lại hồi quy cuối cùng nếu có sửa thêm. Sau đó cập nhật kết quả handoff, commit và push nhánh dùng chung để Antigravity lấy đúng code.

## Quy trình bàn giao giữa hai AI

1. Đầu phiên: `git status`, pull nhánh dùng chung, đọc file này và roadmap/checklist hiện hành.
2. Giữ nguyên thay đổi chưa rõ chủ sở hữu; xem diff trước mọi thao tác có thể ghi đè.
3. Cuối phiên: chạy kiểm tra phù hợp; cập nhật test, việc còn lại và commit trong file này; commit/push phần đã review để AI tiếp theo pull về.
4. Không chép lại lịch sử cũ vào đầu file; thông tin lịch sử dài hạn thuộc `docs/NHAT_KY_PHIEN_LAM_VIEC.md`.
