# AGENT_CONTEXT.md — Bộ Nhớ Chung Cho AI
> **Mục đích**: File này là "não chung" giữa Antigravity và VS Code Codex.
> **Quy tắc bắt buộc**: AI nào làm việc PHẢI đọc file này trước, cập nhật trước khi kết thúc phiên.
> **Vị trí**: Project root (luôn commit lên Git cùng code)

---

## 🔴 TRẠNG THÁI HIỆN TẠI (Đọc đây trước tiên)

| Mục | Giá trị |
| :--- | :--- |
| **Giai đoạn hiện tại** | Sprint 4 đã hoàn tất; đang triển khai Sprint 5 (`CHAM_DIEM`). UC19–24 và UC31 đã có luồng đầu tiên; UC25–27 (Sprint 6) chưa triển khai. Cần tiếp tục rà soát và kiểm thử nghiệp vụ trước khi tuyên bố đóng Sprint 5 |
| **Nhánh Git hiện tại** | `feature/sprint4-thuchien` |
| **Lần cập nhật cuối** | 2026-12-05 — Codex |
| **Người cập nhật** | Codex, theo đặc tả `docs/Mô Tả Dự Án.md` và xác nhận của người dùng |
| **Trạng thái server** | Sẵn sàng chạy (`python manage.py runserver`) |
| **Test suite** | Sau lượt Sprint 5 hiện tại: **117/117 PASS** (`manage.py test`); `manage.py check` sạch; `makemigrations --check --dry-run`: không có thay đổi |

**Tình trạng Git:** Rà soát và sửa lỗi ở commit `6afbac6`; handoff ở commit `f0a9a5c`. Cả hai đã được push lên `origin/feature/sprint4-thuchien` ngày 2026-12-04. Không cherry-pick hoặc làm lại các commit này.

---

## ✅ ĐÃ HOÀN THÀNH (Không cần làm lại)

### 1. Bổ sung: Cấu hình phân phối điểm thành phần (UC03) ✅ 100%
- **Yêu cầu từ Thầy hướng dẫn**: Cho phép Trưởng khoa cấu hình linh hoạt phân phối điểm thành phần (% trọng số) cho từng đợt, tổng bắt buộc bằng 100%.
- **Bảng CSDL**: Table 11 (`dot_trong_so` trong `dots/models.py`)
- **Tỷ lệ chuẩn hóa mặc định**:
  - **Đồ án (`DO_AN`)**: GVHD Hướng dẫn **40%** + Phản biện **20%** + Hội đồng **40%** = 100%.
  - **Thực tập (`THUC_TAP`)**: GVHD Hướng dẫn **40%** + Đơn vị thực tập **30%** + Phản biện **30%** = 100%.
- **Files triển khai**:
  - `dots/services.py`: `TrongSoValidationError`, `lay_trong_so_mac_dinh`, `khoi_tao_trong_so_mac_dinh`, `cap_nhat_trong_so_dot` (validate tổng = 100%, không âm, ghi `nhat_ky_he_thong`).
  - `dots/selectors.py`: `get_dot_weights` (tự động khởi tạo mặc định nếu đợt chưa có).
  - `dots/views.py`: `update_dot_weights_view` (POST `/dot/<id>/update-weights/`).
  - `config/urls.py`: path `update_dot_weights`.
  - `templates/sprint1/dashboard.html`: Khối hiển thị thẻ trọng số điểm + Modal `#updateWeightsModal` tính tổng realtime bằng Javascript, cảnh báo lỗi và chặn submit nếu tổng != 100%.
  - `dots/tests.py`: **10/10 unit tests PASS** (Validation tổng, số âm, đợt hoàn tất, selector, HTTP POST).

### 2. Sprint 1 — `CHUAN_BI` (UC03–UC06) ✅ 100%
- Nhánh: `feature/sprint1-backend`
- Mô hình: `accounts`, `organization`, `dots`, `hoso`, `hethong`
- Tiếp nhận Excel danh sách, đồng bộ điểm GPA USMART
- Tests: `hoso` 6/6, `organization` 7/7, `dots` 10/10

### 3. Sprint 2 — `PHAN_CONG` (UC07–UC11) ✅ 100%
- Nhánh: `feature/sprint2-phancong`
- Thuật toán Snake Draft ziczac chia đều sinh viên theo GPA
- Views: Dashboard Sprint 2, GVHD xác nhận phân công, Cổng Sinh viên Bước 1
- Tests: `phancong` 7/7

### 4. Sprint 3 — `CHOT_DE_TAI` (UC12–UC15) ✅ 100%
- Nhánh: `feature/sprint3-detai`
- Table 19 (`de_tai_goi_y`), Table 20 (`de_tai`)
- GVHD đưa đề tài gợi ý, SV chọn hoặc đề xuất, GVHD phê duyệt (Chốt / Góp ý trả lại / Duyệt tất cả)
- Tests: `detai` 17/17

---

## 🚧 SPRINT 4 (`THUC_HIEN`) — TRẠNG THÁI TRIỂN KHAI

**Đặc tả chuẩn:** `docs/Mô Tả Dự Án.md`, đã được người dùng xác nhận. Không dùng ghi chú handoff cũ nếu trái đặc tả.

- **UC16:** Sinh viên nộp minh chứng theo mốc; quá hạn vẫn được nộp và gắn `tre_han`. Hồ sơ thực tập có thông tin đơn vị và giấy xác nhận.
- **UC17:** GVHD nhận xét minh chứng; minh chứng chuyển `CO_NHAN_XET`, sinh viên nhận thông báo.
- **UC18:** Trưởng khoa theo dõi toàn khoa, lọc hồ sơ, thấy cờ quá mốc/nộp trễ và nhắc hàng loạt.
- **UC19:** Nộp báo cáo cuối thuộc Sprint 5 (`chamdiem`), không mở trong form nộp tiến độ Sprint 4.
- **UC31:** Theo bảng UC trong tài liệu hiện tại là xác minh điểm với nơi thực tập, thuộc luồng UC20/UC31 ở Sprint chấm điểm; không đồng nhất với chức năng giám sát khoa của UC18.

**Code Sprint 4 hiện có:** dùng 4 bảng thực hiện/minh chứng đã có; bổ sung có chủ đích cột `dots.dot_moc_thoi_gian.ngay_mo` (migration cộng dồn, không thêm bảng) để UC16 biết thời điểm nhận bài. Services ở `thuchien/services/progress_service.py`; selectors ở `thuchien/selectors.py`; view/routes ở `thuchien/views.py` và `thuchien/urls.py`; giao diện dashboard và portal nằm trong `templates/sprint4/dashboard.html`, `templates/portals/student_portal.html`, `templates/portals/lecturer_portal.html`.

**Các chốt nghiệp vụ/bảo mật đã xử lý:**
- Sinh viên chỉ nộp cho hồ sơ của mình trong đợt `THUC_HIEN`; loại minh chứng giới hạn `TIEN_DO` và `GIAY_XAC_NHAN` (không thay UC19).
- Cổng GVHD/SV ưu tiên đợt `THUC_HIEN`; không hiển thị hồ sơ của đợt cũ thay cho hồ sơ đang thực hiện.
- Nơi thực tập và giấy xác nhận chỉ dùng cho đợt `THUC_TAP`; form bị ẩn với đồ án. Cổng SV chỉ hiện thao tác nộp khi hồ sơ và đợt đều đang thực hiện.
- File lưu ở `PRIVATE_MEDIA_ROOT`, không nằm trong public media; giới hạn dung lượng/đuôi file; tải qua view có xác thực quyền SV sở hữu, GVHD phụ trách, Trưởng khoa cùng khoa hoặc superuser.
- Không dùng demo identity cho tài khoản đăng nhập không liên kết hồ sơ; hành động Sprint 4 yêu cầu login và vai trò phù hợp.
- Quyền Trưởng khoa được kiểm tra theo khoa của đợt và thời gian hiệu lực vai trò.
- Nhắc tự động mặc định nhắm hồ sơ thiếu minh chứng ở mốc `NOP_TIEN_DO` đã quá hạn; có thể chọn hồ sơ cụ thể trên dashboard.

**Logic đối chiếu mốc quá hạn:** dashboard và nhắc mặc định dùng chung selector để đối chiếu từng mốc `NOP_TIEN_DO` đã hết hạn với minh chứng gắn đúng mốc; chỉ hồ sơ `DANG_THUC_HIEN` bị xét thiếu mốc. Minh chứng của mốc khác không che lấp mốc bị bỏ lỡ. Dashboard hiển thị tên các mốc đang thiếu.

**Kết quả rà soát phiên Codex 2026-11-28:** `manage.py check` sạch; `makemigrations --check --dry-run` không phát hiện thay đổi model; `migrate --check` và toàn bộ migration đang áp dụng; 74/74 test pass. Smoke test runserver: `/` trả 200; `/thuchien/`, `/sinhvien/`, `/giangvien/` chuyển hướng khi chưa đăng nhập. SQLite cục bộ có 2 đợt (`PHAN_CONG`, `HOAN_TAT`), 20 hồ sơ, 0 minh chứng và không có đợt `THUC_HIEN`, nên chưa thể xác minh trực quan dữ liệu Sprint 4 thật.

**Đã xử lý trong lượt code sau rà soát:** selector không còn fallback sang đợt mới nhất; service nộp minh chứng và cập nhật nơi thực tập kiểm tra cả `ho_so.DANG_THUC_HIEN` lẫn `dot.THUC_HIEN`; minh chứng tiến độ bắt buộc gắn mốc `NOP_TIEN_DO`; giấy xác nhận thực tập có thể nộp riêng nhưng không gắn vào mốc `NOP_BAO_CAO` của UC19. BR15 vẫn cho phép nộp trễ, được đánh dấu theo `han_cuoi`. Không thêm bảng; có một migration cộng dồn bổ sung ngày mở mốc.

**Quy tắc mở mốc:** mốc mới được sinh có `ngay_mo` và `han_cuoi`; mốc đầu mở từ ngày bắt đầu đợt, mốc sau mở khi hạn mốc trước đến. Trước ngày mở thì chưa nhận; sau hạn vẫn nhận và gắn cờ trễ theo BR15. `ngay_mo=NULL` chỉ để tương thích với dữ liệu cũ chưa xác định được ngày mở.

**Rà soát portal trong lượt này:** dashboard yêu cầu vai trò Trưởng khoa đúng khoa; thao tác GVHD giới hạn theo hồ sơ được hướng dẫn; tải file giới hạn theo chủ hồ sơ, GVHD, Trưởng khoa cùng khoa hoặc superuser; cổng SV chỉ ánh xạ tài khoản vào hồ sơ của chính SV. Có test cho SV/GVHD, dean khác khoa, tài khoản sai vai trò và cổng đăng nhập. Các bộ dữ liệu mẫu không còn dùng đã được xóa khỏi `organization/views.py`.

**Trạng thái đóng Sprint 4:** luồng chính, quyền truy cập, selector/dashboard, form, trạng thái, thông báo, mốc thời gian và private file download đã được kiểm tra tự động; dashboard đã render qua test client với fixture `THUC_HIEN`. SQLite làm việc hiện không có đợt `THUC_HIEN`, vì vậy kiểm tra trực quan bằng trình duyệt trên dữ liệu thật còn để trước phát hành. Rà soát này không bao quát mọi route của các Sprint khác.

### Checklist Sprint 4
- [x] Tạo nhánh `feature/sprint4-thuchien` từ Sprint 3
- [x] Tái sử dụng 32 bảng; bổ sung cột ngày mở mốc bằng migration cộng dồn, không tạo bảng mới
- [x] Viết services, selectors, views và routes Sprint 4
- [x] Tích hợp form nộp minh chứng, nhận xét GVHD, dashboard Trưởng khoa
- [x] Bảo vệ tệp minh chứng bằng private storage và quyền tải tệp
- [x] Chạy full suite: 96/96 pass; `manage.py check` sạch; migration hiện hành, không còn thay đổi model chưa tạo migration
- [x] Đối chiếu trạng thái dashboard và nhắc mặc định theo từng mốc quá hạn, chỉ tính hồ sơ đang thực hiện
- [x] Rà phân quyền cho các luồng Sprint 4 (SV, GVHD, Trưởng khoa, tải tệp)
- [x] Render dashboard Sprint 4 qua test client với fixture `THUC_HIEN`, xác nhận template, đợt và danh sách mốc
- [ ] Kiểm tra trực quan bằng trình duyệt trên dữ liệu thật có đợt `THUC_HIEN` trước khi phát hành

---

## 📐 KIẾN TRÚC DỰ ÁN

```
ProjectA/
├── accounts/       # Bảng nguoi_dung (đăng nhập, vai trò)
├── organization/   # khoa, bo_mon, giang_vien, sinh_vien
├── dots/           # dot, dot_moc_thoi_gian, dot_trong_so (Cấu hình điểm UC03)
├── hoso/           # ho_so, diem_dau_vao (BÍ MẬT chỉ Trưởng khoa xem)
├── phancong/       # ban_phan_cong, phan_cong_huong_dan (Sprint 2)
├── detai/          # de_tai_goi_y, de_tai (Sprint 3)
├── hethong/        # thong_bao, nhat_ky_he_thong
├── core/
│   ├── constants.py    # Tất cả enum/constants (DotTrangThai, HoSoTrangThai, ThanhPhanDiem...)
│   └── state.py        # Dịch vụ chuyển trạng thái duy nhất (BẮT BUỘC dùng)
└── templates/
    ├── base.html
    ├── portals/        # student_portal.html, lecturer_portal.html
    ├── sprint1/ → sprint6/   # Dashboard Trưởng khoa theo sprint
    └── components/     # navbar, sidebar, modal...
```

### Luồng Trạng Thái Đợt (`dot.trang_thai`)
```
CHUAN_BI → PHAN_CONG → CHOT_DE_TAI → THUC_HIEN → CHAM_DIEM → HOAN_TAT
  (S1)        (S2)         (S3)          (S4)         (S5)        (S6)
```

---

## 🔒 QUY TẮC BẤT DI BẤT DỊCH (AI PHẢI TUÂN THỦ)

1. **Schema 32 bảng**: Không tự ý đổi/xóa bảng, cột hoặc enum. Chỉ bổ sung cột khi đặc tả yêu cầu và schema hiện tại không thể biểu diễn an toàn; cập nhật tài liệu, tạo migration cộng dồn và bảo vệ dữ liệu trước khi áp dụng.
2. **Single State Transition**: Mọi thay đổi trạng thái `dot` và `ho_so` **BẮT BUỘC** gọi qua `core.state.chuyen_trang_thai_dot` / `chuyen_trang_thai_ho_so`.
3. **Bảo mật `diem_dau_vao`**: Chỉ Trưởng khoa thấy GPA đầu vào.
4. **Sinh viên không nhập điểm**: Điểm chỉ do GVHD, GVPB, Hội đồng nhập.
5. **Cấu hình trọng số điểm**: Tổng trọng số các thành phần bắt buộc = 100%.
6. **Nhật ký hệ thống**: Chỉ ghi hành vi tác động, không ghi giá trị điểm số.
7. **Giảng viên phản biện ≠ GVHD** của cùng một hồ sơ.
8. **UI tiếng Việt trang trọng**: Không để lộ tên enum/mã kỹ thuật (`CHO_CHOT`, `PHAN_CONG`...) ra giao diện người dùng thực.
9. **Logo**: Dùng `{% static 'images/logo_vinhuni.png' %}` cho mọi màn hình.

---

## 🔄 HANDOFF PROTOCOL (Bắt buộc trước khi kết thúc phiên)

### Khi kết thúc phiên Antigravity → chuyển sang VS Code Codex:
```
1. git add . && git commit -m "session: [mô tả ngắn gọn những gì đã làm]"
2. git push origin [tên-nhánh-hiện-tại]
3. Cập nhật AGENT_CONTEXT.md
4. git add AGENT_CONTEXT.md && git commit -m "context: update handoff notes"
5. git push
```

### Khi bắt đầu phiên mới (dù là AI nào):
```
1. git pull origin [tên-nhánh]
2. Đọc AGENT_CONTEXT.md từ đầu đến cuối
3. Kiểm tra: python manage.py check (phải 0 lỗi)
4. Bắt đầu làm việc từ checklist còn lại
```

---

## 📝 GHI CHÚ PHIÊN LÀM VIỆC CUỐI

**Phiên**: 2026-12-04 | **Nền tảng**: VS Code Codex
**Đã làm:** Rà soát các luồng xác thực, phân quyền, trạng thái, điều hướng và seed; bỏ fallback vai trò/persona giả; bảo vệ thao tác theo vai trò/khoa/hồ sơ; sửa chuyển trạng thái hồ sơ để chỉ chấp nhận luồng hợp lệ; chuyển đăng xuất sang POST; chặn redirect ngoài trang; bỏ mật khẩu quản trị mặc định; đặt cấu hình production an toàn hơn. Dashboard Sprint 2 không còn tạo bản phân công trên GET. Sprint 5/6 không còn hiển thị điểm, hội đồng và KPI dữ liệu mẫu như dữ liệu thật. Không sửa schema hay thao tác dữ liệu SQLite.

**Xác minh lại ngày 2026-12-04:** `manage.py check` sạch; `makemigrations --check --dry-run` báo `No changes detected`; `migrate --check` thành công; chạy lại `manage.py test` — 107/107 PASS. Working tree sạch trước khi cập nhật handoff này. Không phát sinh thay đổi DB/schema. Lần kiểm tra vẫn chưa bao gồm kiểm tra trực quan với dữ liệu Sprint 4 thực tế.

**Tóm tắt cho Antigravity — commit `6afbac6`:**
- Thay đổi tập trung vào xác thực/phân quyền, chuyển trạng thái và tính trung thực của dashboard; không sửa model, migration hoặc dữ liệu SQLite.
- `accounts/selectors.py`, `accounts/decorators.py`, `accounts/permissions.py`: vai trò chỉ dựa trên tài khoản và danh tính nghiệp vụ đang hoạt động; kiểm tra quyền Trưởng khoa theo khoa/hiệu lực; ràng buộc Giảng viên/Sinh viên đúng danh tính.
- Các views Sprint 1–6: thêm kiểm tra vai trò/phạm vi trước khi xem hoặc thay đổi dữ liệu; bỏ một số demo identity/fallback; kiểm tra URL quay lại an toàn. Logout dùng POST có CSRF. Cấu hình môi trường production không còn secret mặc định và yêu cầu hosts cụ thể.
- `core/state.py`: khóa bản ghi khi chuyển trạng thái và chỉ cho phép các bước trạng thái hồ sơ đã khai báo. Dashboard phân công Sprint 2 chỉ đọc khi mở trang, không tự tạo bản phân công.
- Seed không còn mật khẩu `admin123456`; tạo tài khoản admin cục bộ chỉ khi có `DJANGO_SUPERUSER_PASSWORD` tường minh và liên kết danh tính nghiệp vụ.
- Dashboard Sprint 5/6 đã bỏ điểm, hội đồng và KPI dữ liệu giả. Đây vẫn là màn hình khung, chưa phải nghiệp vụ chấm điểm/khóa sổ thật.
- Kiểm thử liên quan được cập nhật với tài khoản/danh tính thật hơn; toàn bộ 107 test PASS.

**Việc tiếp theo:** Antigravity có thể pull nhánh `feature/sprint4-thuchien` và đọc file này để tiếp tục Sprint 5 theo `docs/Mô Tả Dự Án.md`. Trước phát hành, kiểm tra trực quan Sprint 4 trên đợt `THUC_HIEN` thật. Không tự ý sửa schema SQLite; chỉ đề xuất migration khi có yêu cầu nghiệp vụ và đánh giá tương thích rõ ràng.

### Sprint 5 — ghi chú phiên đang triển khai (2026-12-04)
- Người dùng xác nhận: một buổi bảo vệ cho mỗi hội đồng. Schema chuẩn 32 bảng và model hiện hữu đã có `hoi_dong.thoi_gian_bao_ve`, `hoi_dong.dia_diem`; không tạo `buoi_bao_ve`, không thêm migration/cột, không chỉnh dữ liệu SQLite. `docs/Mô Tả Dự Án.md` đã được đồng bộ với quyết định và danh mục 32 bảng.
- Đã triển khai UC19 ở mức đầu: SV nộp một báo cáo cuối dạng PDF/DOC/DOCX vào private storage; kiểm tra trạng thái/mốc mở/size/đuôi file; đánh dấu trễ; chuyển hồ sơ qua `core.state`; thông báo GVHD; chọn hồ sơ xác minh ổn định theo `ho_so.id`.
- Đã thêm service chấm điểm cho UC20/21/23/24 và UC31: kiểm tra danh tính GVHD, phân công GVPB, membership hội đồng; lưu nháp; gửi chính thức khóa bản ghi; điểm 0–10; xác nhận bản gốc và kết quả xác minh trước khi gửi điểm nơi thực tập; chuyển hồ sơ sau khi đủ các thành phần chấm của GVHD; audit log không chứa giá trị điểm.
- UC22 có dashboard Trưởng khoa dùng hồ sơ chưa phân công thật; giao phản biện hoặc tạo hội đồng một buổi, thành viên, gán hồ sơ; kiểm tra khoa, xung đột GVHD/GVPB; gửi thông báo và audit log. Lịch/địa điểm lưu trên `hoi_dong`. Portal giảng viên gom phiếu GVHD/GVPB/HĐ vào một danh sách và có form thật lưu nháp/gửi khóa.
- UC25–27 (Sprint 6) vẫn chưa triển khai. Các trang cổng GVHD ngoài phiếu chấm và các thao tác sinh viên cần tiếp tục rà lại để bỏ mọi khối giao diện mẫu cũ.
- Kế hoạch rà soát/chốt Sprint 5 theo từng giai đoạn và điều kiện nghiệm thu: `docs/Ke_hoach_chot_Sprint5.md`.
- Kiểm tra lượt này: `DEBUG=True .venv\\Scripts\\python.exe manage.py check` sạch; `manage.py makemigrations --check --dry-run` báo `No changes detected`; `manage.py test` đạt 117/117 (170 giây). Không sửa model/migration; test chạy trên test database cô lập. Chưa rà UI bằng trình duyệt hoặc có dữ liệu thật.
- Chú ý an toàn: các thao tác nộp báo cáo/điểm có test DB cô lập; không áp dụng migration và không ghi vào DB nghiệp vụ trong lượt này.
