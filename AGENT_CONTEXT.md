# AGENT_CONTEXT — Trạng thái bàn giao

Tài liệu ngắn này ghi trạng thái làm việc gần nhất cho Antigravity và Codex. Roadmap toàn dự án ở [`docs/KE_HOACH_TONG_THE.md`](docs/KE_HOACH_TONG_THE.md); checklist Sprint 5 ở [`docs/Ke_hoach_chot_Sprint5.md`](docs/Ke_hoach_chot_Sprint5.md).

## Trạng thái hiện tại

| Mục | Trạng thái |
|---|---|
| Nhánh dùng chung | `feature/sprint4-thuchien` |
| Cập nhật handoff | 2026-12-05 — Codex |
| Mốc code đã kiểm chứng | `09e9a27`; các thay đổi sau mốc kiểm thử chỉ là tài liệu. Dùng `git log -1` để xem tip hiện tại |
| Giai đoạn đang làm | Hoàn thiện và nghiệm thu Sprint 5 (`CHAM_DIEM`) |
| Sprint 5 | UC19–24 và UC31 có bản triển khai đầu; chưa đóng do còn phải đối chiếu yêu cầu, kiểm thử giao diện và các nhánh nghiệp vụ |
| Kiểm thử gần nhất | 117/117 test đạt; `manage.py check` sạch; `makemigrations --check --dry-run` báo `No changes detected` tại code commit `09e9a27` |
| Thay đổi sau lần kiểm thử code | Chỉ rà soát/tinh gọn tài liệu kế hoạch và handoff; chưa có thay đổi code sau mốc test nói trên |
| Database | Không sửa model, migration hay SQLite trong lượt cập nhật tài liệu |

## Tiến độ theo giai đoạn

- **Sprint 1–3:** đã triển khai các luồng UC03–15 theo `GEMINI.md` và tài liệu nghiệp vụ.
- **Sprint 4:** UC16–18 đã qua kiểm thử tự động; kiểm tra trực quan với dữ liệu phù hợp vẫn là bước trước phát hành.
- **Sprint 5:** đang rà soát/hoàn thiện UC19–24, UC31. Không đánh dấu hoàn tất chỉ dựa vào số lượng test.
- **Sprint 6:** chưa bắt đầu; phạm vi UC25–27.
- **Hội đồng:** người dùng chốt mỗi hội đồng một buổi; dùng `hoi_dong.thoi_gian_bao_ve` và `hoi_dong.dia_diem`, không thêm `buoi_bao_ve`.

## Những gì đã có ở Sprint 5

- UC19: nộp báo cáo cuối vào private storage, kiểm tra quyền/mốc/trạng thái, đánh dấu trễ, thông báo GVHD và chọn hồ sơ xác minh ổn định.
- UC20/21/23/24: lưu nháp/gửi phiếu theo người được giao, kiểm tra khoảng điểm và khóa sau khi gửi; chuyển trạng thái hồ sơ qua `core/state.py`.
- UC22: dashboard Trưởng khoa phân công phản biện hoặc tạo hội đồng một buổi, thành viên và hồ sơ; kiểm tra khoa và xung đột GVHD/GVPB.
- UC31: ghi nhận đối chiếu/kết quả xác minh; nghi vấn gắn cờ và báo Trưởng khoa.
- Chưa nghiệm thu đầy đủ các nhánh quyền, trạng thái, UI và dữ liệu thật; xem checklist Sprint 5 để tiếp tục kiểm chứng.

## Quyết định và ràng buộc phải giữ

- Nguồn nghiệp vụ: [`docs/Mô Tả Dự Án.md`](docs/Mô%20Tả%20Dự%20Án.md). Schema chuẩn: [`docs/CSDL_He_thong_quan_ly_thuc_tap_Markdowfile.md`](docs/CSDL_He_thong_quan_ly_thuc_tap_Markdowfile.md). Quy tắc kiến trúc/bảo mật: [`GEMINI.md`](GEMINI.md).
- Không sửa, reset, seed hoặc chạy migration trên SQLite dữ liệu nghiệp vụ nếu chưa được người dùng yêu cầu rõ ràng. Dùng test database cô lập.
- Tái sử dụng schema hiện hữu; mọi đề xuất thay đổi schema cần nêu lý do nghiệp vụ, tác động và phương án bảo toàn dữ liệu trước khi áp dụng.
- Mọi chuyển trạng thái `dot`/`ho_so` phải gọi qua `core/state.py`.
- GPA đầu vào chỉ Trưởng khoa xem; Sinh viên không nhập điểm; GVPB khác GVHD; điểm `DA_GUI` bị khóa; audit log không ghi giá trị điểm; UI không hiển thị mã enum cho người dùng.
- Không dùng dữ liệu giả hoặc fallback danh tính để cho thấy một nghiệp vụ đã hoàn tất.

## Việc tiếp theo

Thực hiện **Giai đoạn 1** trong [`docs/Ke_hoach_chot_Sprint5.md`](docs/Ke_hoach_chot_Sprint5.md): lập bảng đối chiếu từng yêu cầu UC19–24/31 với service, selector, view/URL, template và test; phân loại điểm đã có bằng chứng, thiếu test, cần sửa hoặc ngoài phạm vi. Sau đó mới sửa các khoảng trống đã chứng minh.

## Quy trình bàn giao giữa hai AI

1. Đầu phiên: `git status`, pull nhánh dùng chung, đọc file này và roadmap/checklist hiện hành.
2. Giữ nguyên thay đổi chưa rõ chủ sở hữu; xem diff trước mọi thao tác có thể ghi đè.
3. Cuối phiên: chạy kiểm tra phù hợp; cập nhật test, việc còn lại và commit trong file này; commit/push phần đã review để AI tiếp theo pull về.
4. Không chép lại lịch sử cũ vào đầu file; thông tin lịch sử dài hạn thuộc `docs/NHAT_KY_PHIEN_LAM_VIEC.md`.
