# AGENT_CONTEXT — Trạng thái bàn giao

Tài liệu ngắn này ghi trạng thái làm việc gần nhất cho Antigravity và Codex. Roadmap toàn dự án ở [`docs/KE_HOACH_TONG_THE.md`](docs/KE_HOACH_TONG_THE.md); checklist Sprint 5 ở [`docs/Ke_hoach_chot_Sprint5.md`](docs/Ke_hoach_chot_Sprint5.md); kế hoạch Sprint 6 ở [`docs/Ke_hoach_Sprint6.md`](docs/Ke_hoach_Sprint6.md).

## Trạng thái hiện tại

| Mục | Trạng thái |
|---|---|
| Nhánh dùng chung | `feature/sprint4-thuchien` |
| Cập nhật handoff | 2026-12-05 — Codex |
| Tip/working tree | Code Sprint 5/6 và rà soát gia cố đã được commit trên `feature/sprint4-thuchien`; xem `git log -1` để lấy mã commit mới nhất |
| Giai đoạn đang làm | Hoàn tất code Sprint 5 (`CHAM_DIEM`) và Sprint 6 (`HOAN_TAT`); rà giao diện trình duyệt được để lại cho bước nghiệm thu trước phát hành |
| Sprint 5 | UC19–24/31 đã được đối chiếu và triển khai bằng dữ liệu thật: báo cáo cuối, phiếu chấm, phân công phản biện/hội đồng và xác minh nơi thực tập. Regression toàn dự án đạt 131/131 |
| Sprint 6 | UC25–27 đã có preview, chốt nguyên tử, snapshot, dashboard Trưởng khoa và cổng kết quả đúng chủ hồ sơ. Chặn điểm/trọng số không hợp lệ và không hiện điểm cuối một phần |
| Kiểm thử | Toàn bộ hồi quy đạt **131/131** test; nhóm tổng kết đạt **9/9**. `manage.py check` sạch; `makemigrations --check --dry-run` báo `No changes detected` |
| Database | Không sửa model/migration; test chạy trên test database cô lập và đã hủy. SQLite nghiệp vụ không được dùng làm test data |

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

Code Sprint 5/6 và hồi quy tự động đã hoàn tất. Trước phát hành, rà giao diện trên trình duyệt bằng dữ liệu cô lập; không ghi dữ liệu kiểm thử vào SQLite nghiệp vụ. Mục tiêu hiện tại không yêu cầu dùng giao diện máy tính để kiểm thử.

## Quy trình bàn giao giữa hai AI

1. Đầu phiên: `git status`, pull nhánh dùng chung, đọc file này và roadmap/checklist hiện hành.
2. Giữ nguyên thay đổi chưa rõ chủ sở hữu; xem diff trước mọi thao tác có thể ghi đè.
3. Cuối phiên: chạy kiểm tra phù hợp; cập nhật test, việc còn lại và commit trong file này; commit/push phần đã review để AI tiếp theo pull về.
4. Không chép lại lịch sử cũ vào đầu file; thông tin lịch sử dài hạn thuộc `docs/NHAT_KY_PHIEN_LAM_VIEC.md`.
