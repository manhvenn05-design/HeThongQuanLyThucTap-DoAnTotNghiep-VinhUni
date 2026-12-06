# Kế hoạch triển khai và nghiệm thu Sprint 6 — Hoàn tất

**Phạm vi:** UC25, UC26, UC27 · **Quyết định schema:** tái sử dụng `ket_qua_ho_so`, không thêm bảng/cột · **Điều kiện đầu vào:** Sprint 5 qua kiểm thử nghiệp vụ và hồi quy.

Roadmap chung ở [`KE_HOACH_TONG_THE.md`](KE_HOACH_TONG_THE.md); yêu cầu nghiệp vụ chuẩn ở [`Mô Tả Dự Án.md`](Mô%20Tả%20Dự%20Án.md); kiến trúc và nguyên tắc dữ liệu ở [`../GEMINI.md`](../GEMINI.md).

## Quy tắc nghiệp vụ

- Chỉ Trưởng khoa được chốt hồ sơ thuộc khoa mình; đợt phải ở trạng thái `CHAM_DIEM`, hồ sơ phải ở `CHO_PHAN_BIEN`.
- Chỉ thành phần có trọng số lớn hơn 0 được tính; tổng trọng số phải đúng 100%.
- Điểm thành phần thường lấy từ phiếu `DA_GUI` của người được giao. Điểm hội đồng là trung bình các phiếu `DA_GUI` của **tất cả** thành viên hội đồng đã phân công.
- Thiếu người chấm/điểm, trùng phân công bất thường hoặc tổng trọng số sai thì không được chốt; lỗi cần nêu rõ thành phần/người chấm.
- Trọng số âm và điểm đã gửi nằm ngoài thang 0–10 phải bị chặn; khi còn bất kỳ lỗi dữ liệu/điều kiện nào, không hiển thị tổng điểm tạm như điểm cuối.
- Công thức: tổng của `điểm thành phần × trọng số / 100`; làm tròn 2 chữ số thập phân theo `ROUND_HALF_UP` (quy tắc làm tròn đang là giả định ghi trong đặc tả).
- Mỗi hồ sơ chỉ được lưu kết quả một lần. Lưu điểm, snapshot trọng số/điểm/nhận xét, trạng thái hồ sơ và audit trong cùng transaction. Audit không chứa điểm.
- Chỉ khi mọi hồ sơ trong đợt đã hoàn tất mới chuyển trạng thái đợt sang `HOAN_TAT` qua `core/state.py`.
- Sinh viên chỉ xem được kết quả đã lưu của hồ sơ thuộc chính mình; dữ liệu gồm điểm từng phần, trọng số, điểm cuối và nhận xét.

## Kế hoạch theo giai đoạn

| Giai đoạn | Công việc | Cổng hoàn tất |
|---|---|---|
| 1. Rà schema và nền hiện tại | Đối chiếu UC25–27, model `ket_qua_ho_so`, state service, điểm `DA_GUI`, quyền theo khoa/sinh viên | Không phát sinh yêu cầu đổi schema; rõ nguồn của từng điểm |
| 2. Tính và chốt kết quả | Tạo preview, báo thiếu điểm, tính trọng số, snapshot, chốt nhiều hồ sơ nguyên tử và chuyển trạng thái qua `core/state.py` | Có test đủ/thiếu điểm, hội đồng nhiều thành viên, tổng trọng số sai, giao dịch không ghi dở |
| 3. Giao diện Trưởng khoa | Ma trận dữ liệu thật, lựa chọn hồ sơ đủ điều kiện, phản hồi lỗi/thành công | Không có số liệu minh họa hoặc nút giả; chỉ hồ sơ đạt điều kiện mới chọn được |
| 4. Giao diện Sinh viên | Kết quả chỉ xuất hiện sau khi lưu; lọc đúng hồ sơ của tài khoản đăng nhập | Test che kết quả trước khi chốt và hiện đúng điểm/nhận xét sau khi chốt |
| 5. Nghiệm thu | Rà UI bằng test database/fixture riêng, check, toàn bộ test, kiểm tra migration và diff, cập nhật `AGENT_CONTEXT.md` | Không lỗi chặn; không sửa SQLite nghiệp vụ; bàn giao rõ các bước kiểm tra trực quan còn cần |

## Trạng thái triển khai hiện tại

- Đã có dịch vụ preview/chốt, ma trận Trưởng khoa và kết quả sinh viên nối dữ liệu thật.
- Đã bổ sung test cho trung bình hội đồng, tổng trọng số, thiếu thành viên, snapshot và chuyển trạng thái.
- Toàn bộ regression đạt 144/144 test. `manage.py check` sạch và `makemigrations --check --dry-run` không phát hiện thay đổi.
- Dashboard Sprint 6 trả 200 trong smoke test trên database tạm mới cùng với các trang chính còn lại; runserver và tài nguyên tĩnh hoạt động. Kiểm tra trực quan trên trình duyệt vẫn còn chờ vì browser automation host không khả dụng.
- Đã sửa preview để không trả tổng điểm một phần khi thiếu điểm hoặc cấu hình trọng số sai; không sửa schema hoặc SQLite nghiệp vụ.
