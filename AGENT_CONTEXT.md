# AGENT_CONTEXT — Trạng thái bàn giao

Tài liệu ngắn này ghi trạng thái làm việc gần nhất cho Antigravity và Codex. Roadmap toàn dự án ở [`docs/KE_HOACH_TONG_THE.md`](docs/KE_HOACH_TONG_THE.md); checklist Sprint 5 ở [`docs/Ke_hoach_chot_Sprint5.md`](docs/Ke_hoach_chot_Sprint5.md); kế hoạch Sprint 6 ở [`docs/Ke_hoach_Sprint6.md`](docs/Ke_hoach_Sprint6.md).

## Trạng thái hiện tại

| Mục | Trạng thái |
|---|---|
| Nhánh chính | `main` — đầu code duy nhất; `feature/sprint4-thuchien` (cùng các nhánh sprint1–3) đã được gộp vào `main` ngày 2026-12-12 |
| Cập nhật handoff | 2026-12-12 (tối) — Claude Code |
| Tip/working tree | Các thay đổi của phiên demo 2026-12-11 và rà soát 2026-12-12 đã commit trong `69b1b92`. Chưa triển khai server |
| Nhánh thành viên | `duy` và `duc`, tách từ `main`; mỗi người làm trên nhánh của mình, mở PR vào `main`, nhóm duyệt rồi mới merge |
| `dev.sqlite3` | 2026-12-12: đã xóa toàn bộ dữ liệu mẫu (đợt, sinh viên, hồ sơ, đề tài, minh chứng, điểm, thông báo, nhật ký, phiên) và 11 tệp tải lên chỉ dữ liệu mẫu dùng. Chỉ còn khoa, 4 bộ môn, vai trò và 7 tài khoản `CB_TK01`, `CB_GV01–05`, `QT01` (mật khẩu `Demo@2026`). Bản sao lưu trước khi xóa ở `local_backups/` (bị `.gitignore`). `db.sqlite3` không bị động tới |
| Chọn database | Từ 2026-12-12: không đặt `DATABASE_NAME` → mặc định `dev.sqlite3` (trước đây là `db.sqlite3`). `manage.py` tự tạo `.env` từ `.env.example` nếu máy chưa có (không ghi đè `.env` đã có). `core/management/commands/runserver.py` in database đang dùng; với database dev tự `migrate` và tự `demo_khoi_tao` khi chưa có người dùng; với `db.sqlite3` chỉ cảnh báo. `core/db_an_toan.py` chặn `migrate`/`flush`/`loaddata`/`seed_data` trên `db.sqlite3` trừ khi `CHO_PHEP_GHI_DB_NGHIEP_VU=1` (tự sao lưu vào `local_backups/` trước). `core` đứng trước `staticfiles` trong `INSTALLED_APPS` để `runserver` của core được dùng. Test: `core/tests_db_an_toan.py` |
| Tạo đợt từ file đăng ký học phần | Từ 2026-12-14 (nhánh `manh`), theo yêu cầu của thầy: Trưởng khoa tải file đăng ký học phần của Phòng Đào tạo (một file = một học phần) → `/dot/tao-tu-file/` lưu file vào `PRIVATE_MEDIA_ROOT/excel_imports/`, trang xem trước không ghi DB → xác nhận tạo đợt + 6 mốc + trọng số + hồ sơ rồi chuyển `PHAN_CONG` qua `core/state.py`, trong một giao dịch. Bộ đọc `hoso/services/dang_ky_hoc_phan_service.py` nhận cả bố cục "thông tin học phần ở đầu file" lẫn "lặp ở từng dòng"; loại đợt suy từ tên học phần; số tuần từ tuần học phải khớp khoảng ngày; 13 tuần → mẫu của loại, 6–24 → CUSTOM; mã đợt `TTTN|TTCN-<năm học>-HK<n>`, chặn tạo trùng. Hạn mức SV/GVHD tự tính = ⌈số SV hợp lệ ÷ số giảng viên của khoa⌉ (cùng tập GV mà phân công dùng, kể cả Trưởng khoa), không nhập tay. Phân công lại sinh viên bị từ chối (tự động hoặc gán tay) được vượt hạn mức, ghi nhật ký; sinh viên không bị từ chối vẫn bị chặn khi GV đầy (người dùng chốt 2026-12-14; test `phancong/tests_vuot_han_muc.py`). File không có điểm TB: trang Phân công nhắc và có nút Đồng bộ USMART. Tạo đợt thủ công giữ làm dự phòng. File mẫu: `demo_data/mau_dang_ky_thuc_tap_*.xlsx` (ngày cố định 25/01–25/04/2027), `/dot/file-mau-dang-ky/`; file demo `demo_data/demo_dang_ky_thuc_tap_*.xlsx` và `?demo=1` (2026-12-26): `ngay_bat_dau_demo(hôm nay)` = thứ Hai của (hôm nay − 10 tuần), nên hôm demo rơi vào tuần 11, mốc Nộp báo cáo cuối đang mở. Năm học, học kỳ và tuần học tính từ ngày đó. Cả hai loại file đều có sheet "Hướng dẫn" mô tả định dạng; bộ đọc chỉ đọc sheet đầu tiên. Bố cục file do agent tự đặt, chưa đối chiếu file thật của Phòng Đào tạo. Không đổi schema. Test: `hoso/tests_dang_ky_hoc_phan.py` |
| Giai đoạn đang làm | UC01–31 đã có code; bản local qua check/test/smoke test. Còn xem giao diện trực quan khi browser khả dụng |
| Sprint 5 | UC19–24/31 đã được đối chiếu và triển khai bằng dữ liệu thật: báo cáo cuối, phiếu chấm, phân công phản biện/hội đồng và xác minh nơi thực tập. Regression mới nhất toàn dự án đạt 144/144 |
| Sprint 6 | UC25–27 đã có preview, chốt nguyên tử, snapshot, dashboard Trưởng khoa và cổng kết quả đúng chủ hồ sơ. Chặn điểm/trọng số không hợp lệ và không hiện điểm cuối một phần |
| Kiểm thử | Toàn bộ hồi quy đạt **273/273** test (2027-01-02, sau gộp bảo mật của Đức, database test cô lập); `manage.py check` sạch; `makemigrations --check --dry-run` báo `No changes detected` |
| Database | Một migration `dots/0004_doi_nhan_loai_dot` chỉ đổi nhãn choices (sqlmigrate: no-op, không đổi dữ liệu). SQLite nghiệp vụ không được dùng làm test data |

## Captcha và sửa lỗi bảo mật — 2026-12-26 (Đức, commit `6db06a3`, gộp vào `main` 2027-01-02)

- `accounts/captcha_services.py`: ảnh PNG nhiễu 5 ký tự (Pillow), đáp án nằm trong session máy chủ, hạn 5 phút, dùng một lần. Route `/captcha/`; mẫu dùng chung `templates/accounts/_captcha.html`.
- Áp dụng cho `/login/` và `/quantri/tai-khoan/tao/`. `/admin/login/` chuyển về `/login/` để không còn lối đăng nhập thứ hai thiếu captcha; form đăng nhập giữ lại `?next=`.
- Thêm phụ thuộc `Pillow`: sau khi lấy code phải chạy lại `pip install -r requirements.txt`. Không có migration.
- Test đăng nhập qua `/login/` cần gửi `ma_captcha`, dùng `accounts.tests_captcha.lay_ma_captcha(client)`.
- **Khóa tài khoản (người dùng chốt):** sai mật khẩu 6 lần liên tiếp (`SO_LAN_DANG_NHAP_SAI_TOI_DA`) → `KHOA`, chỉ quản trị viên mở được. `accounts/khoa_dang_nhap_services.py` đếm từ `nhat_ky_he_thong`, không có migration. Áp dụng cả quản trị viên và superuser; cứu hộ bằng `manage.py mo_khoa_tai_khoan <mã>`. `/admin/login/` không nhận POST.
- **XSS:** biến trong `onclick`/`onsubmit` phải qua `|escapejs` (HTML-escape không đủ); `core/tests_bao_mat.py` quét mọi template và báo lỗi nếu thiếu.
- **File Excel danh sách sinh viên** lưu ở `PRIVATE_MEDIA_ROOT/excel_imports/` thay cho `media/excel_imports/`, tối đa 5 MB. Máy nào còn file cũ trong `media/excel_imports/` thì nên xóa.
- **`SECRET_KEY`** mẫu trong `.env.example` bị từ chối khi `DEBUG=False`.
- Chưa làm (mức thấp): CSP, rút ngắn thời hạn phiên, chặn công thức trong file Excel xuất ra.
- 2027-01-02: người dùng chọn giữ captcha ảnh của Đức. Bản Cloudflare Turnstile của agent (commit `9577c1a`, chưa từng push) bị bỏ, chỉ còn ở nhánh cục bộ `luu/captcha-turnstile` để tham khảo. Agent rà PR #3 và chạy lại 273/273 test trên venv riêng; bỏ `my.txt` (ghi chú cá nhân lọt vào commit). Còn tồn: khóa tài khoản là vĩnh viễn nên có thể bị cố ý khóa người khác (mỗi lần thử phải qua captcha); thông báo "đã bị khóa" cho biết tài khoản tồn tại.

## Chuẩn bị demo localhost — 2026-12-11 (Claude Code, chưa commit)

Lỗi đã sửa (phát hiện bằng E2E Sprint 1→6 qua Django Client trên SQLite tạm, cả luồng thực tập/phản biện và đồ án/hội đồng):
- Cổng giảng viên/sinh viên lỗi 500 do fallback template không hợp lệ (`default:dt.ma`...) và thiếu import `DeTaiNguon` ở `organization/selectors.py`.
- Báo cáo cuối bị chặn khi đợt đã ở `CHAM_DIEM` (trái đặc tả 5.1): `report_service`/`chamdiem.selectors` nhận cả `THUC_HIEN` và `CHAM_DIEM`.
- Đồ án có cả PB và HĐ không xếp được hội đồng sau khi đã có GVPB: `assignment_service` chỉ chặn trùng cùng loại; dashboard Sprint 5 tách danh sách theo trọng số và thêm bảng tình trạng phân công.
- Chọn đợt: thêm `dots.selectors.lay_dot_cho_truong_khoa` (URL → session đúng khoa → đợt ưu tiên theo giai đoạn → đợt mới nhất) cho dashboard Sprint 1–6; cổng giảng viên chọn đợt giảng viên tham gia (vẫn thấy ở `CHAM_DIEM`/`HOAN_TAT`); thao tác sinh viên dùng hồ sơ của chính sinh viên (`lay_ho_so_cua_sinh_vien`) và vẫn kiểm tra giai đoạn đợt của hồ sơ.
- `/phancong/`, `/detai/`, `/thuchien/` không còn 404/500 khi chưa có đợt: chuyển về Sprint 1 → trang mở đợt.
- UC03 có giao diện: `/dot/tao-moi/` (`dots.views.tao_dot_view`, service `truong_khoa_mo_dot_moi` kiểm tra mã/năm học/mẫu/khoa, ghi nhật ký `TAO_DOT`). Liên kết ở thanh bên và header Sprint 1.

Database demo:
- Lệnh `manage.py demo_khoi_tao` (chỉ cho database dev; từ chối nếu thiếu `DATABASE_NAME` hoặc tên file là `db.sqlite3`, kiểm tra trước mọi kết nối): dựng vai trò, khoa CNTT, 4 bộ môn, Trưởng khoa `CB_TK01`, 5 giảng viên `CB_GV01–05`, quản trị `QT01`, mật khẩu demo `Demo@2026`. `--cap-mat-khau` cấp mật khẩu cho tài khoản đã kích hoạt chưa có mật khẩu (sinh viên sau khi nhập Excel). `--xuat-excel` ghi file mẫu.
- Đã dựng `dev.sqlite3` (bị `.gitignore`) và `demo_data/danh_sach_sinh_vien_demo.xlsx` (12 dòng hợp lệ + 2 dòng cố ý lỗi). Kịch bản trình bày: [`docs/HUONG_DAN_DEMO.md`](docs/HUONG_DAN_DEMO.md).
- `db.sqlite3` không bị đọc/ghi bởi các lệnh trên (hash trước/sau trùng nhau).

Chưa xác minh: giao diện trực quan trên trình duyệt; nhánh xác minh nơi thực tập ngẫu nhiên trong E2E (không hồ sơ nào trúng mẫu).
Còn tồn: UC02 chưa có giao diện thông báo; mock USMART ghi `nguon=USMART`; superuser bỏ qua phạm vi khoa; tab thanh bên Sprint 5/6 chưa lọc; lệch tên trạng thái/cột so với tài liệu CSDL.

## Rà soát cùng người dùng — 2026-12-12 (chưa commit)

- **Loại đợt (người dùng chốt):** chỉ có *Thực tập tốt nghiệp* và *Thực tập chuyên ngành*. Giữ mã CSDL, đổi nhãn: `DO_AN` = Thực tập tốt nghiệp (chấm hội đồng), `THUC_TAP` = Thực tập chuyên ngành. Migration `dots/0004` chỉ đổi choices (no-op). Đặc tả `docs/Mô Tả Dự Án.md` đã cập nhật (UC03, bảng `dot`, BR23a).
- **Mẫu đợt:** `TT_TOT_NGHIEP_13_TUAN`, `TT_CHUYEN_NGANH_13_TUAN` (13 tuần, 6 mốc: tuần 2/3/6/9/12/13) và `CUSTOM` (6–24 tuần, co giãn 6 mốc). Đã bỏ mẫu 15/10/8 tuần cũ. Mẫu phải đúng loại đợt.
- **Trọng số mặc định:** TTTN = HĐ 50 + Đơn vị TT 25 + GVHD 25; TTCN = GVHD 50 + Đơn vị TT 50; vẫn chỉnh được.
- **Đơn vị thực tập:** thông tin DN/giấy xác nhận áp dụng cho mọi đợt; điểm và xác minh nơi thực tập áp dụng khi trọng số `NOI_THUC_TAP` > 0 (`dots.selectors.dot_co_thanh_phan_diem`).
- **Điều chỉnh từng mốc:** `/dot/<id>/cap-nhat-moc/` (`dots.services.cap_nhat_lich_moc`), cho đến trước HOAN_TAT; kiểm tra ngày mở < hạn chót và hạn chót không lùi; ghi nhật ký `CAP_NHAT_MOC_THOI_GIAN`.
- **Giao diện:** nhãn "Đồ án/Khóa luận" đổi thành "Thực tập"; nhóm menu *Hệ thống* chỉ hiện cho vai trò quản trị (trước đây Trưởng khoa thấy và bị 403, còn `QT01` có thanh bên trống); link Django Admin chỉ cho staff; thêm `templates/403.html`.
- **Phân công lại sau khi GV từ chối (Sprint 2):** GV từ chối → dòng `TU_CHOI`, hồ sơ về `TRONG_DANH_SACH` (qua `core/state.py`), SV biến khỏi danh sách của GV đó (trang xác nhận và cổng GV chỉ hiện `CHO_XAC_NHAN`/`DONG_Y`), Trưởng khoa nhận `thong_bao` + khung cảnh báo trên bảng phân công. Khi bản phân công đã `DA_GUI`: gán tay → dòng mới `CHO_XAC_NHAN` + thông báo GV mới (cấm gán lại đúng GV đã từ chối); "Gợi ý phân bổ" chỉ chia SV chưa có GV (giữ nguyên dòng đang chờ/đã đồng ý, tránh GV đã từ chối) và gửi ngay; gỡ phân công trả hồ sơ về `TRONG_DANH_SACH`; nút "Gửi phân công bổ sung (n)" đẩy các dòng `NHAP` còn sót, không reset dòng `DONG_Y`. GV không phản hồi được dòng không còn chờ xác nhận.
- **Chuông thông báo** ở header cho mọi vai trò (`core.context_processors.thong_bao_context`, `hethong/thong_bao_views.py`: `/thong-bao/<id>/mo/`, `/thong-bao/doc-tat-ca/`, chỉ POST, chỉ thông báo của chính mình, chỉ chuyển hướng URL nội bộ). Trước đây bảng `thong_bao` được ghi nhưng không hiển thị ở đâu.
- **Tài khoản sinh viên sau công bố (người dùng chốt 2026-12-12):** nút *Tải tài khoản sinh viên* (POST `phancong:xuat_tai_khoan_sinh_vien`, chỉ Trưởng khoa, chỉ khi `DA_CONG_BO`) → `accounts/mat_khau_services.cap_mat_khau_tam` cấp mật khẩu tạm ngẫu nhiên (secrets, 10 ký tự) cho SV đang hoạt động chưa tự đặt mật khẩu (không có mật khẩu / cờ đang bật / chưa từng đăng nhập), đặt `nguoi_dung.phai_doi_mat_khau=True`; `phancong/services/tai_khoan_export.py` xuất Excel mỗi GVHD một sheet. `accounts.middleware.BatBuocDoiMatKhauMiddleware` chặn mọi trang trừ `/doi-mat-khau/` và đăng xuất khi cờ bật; `doi_mat_khau_view` (mọi vai trò, link chìa khóa ở chân thanh bên) tắt cờ và ghi `DOI_MAT_KHAU`. Migration `accounts/0003` thêm cột (mặc định False, dữ liệu cũ giữ nguyên) — đã áp `dev.sqlite3` (sao lưu ở scratchpad), **chưa áp `db.sqlite3`**.
- **Sprint 3 – sinh viên:** nút *Hủy đăng ký / đề xuất* khi đề tài `CHO_CHOT` (`detai.services.topic_service.sinh_vien_huy_dang_ky_de_tai`, POST `detai:sinh_vien_huy_dang_ky`): xóa dòng `de_tai` chờ duyệt để trả chỗ đề tài gợi ý, thông báo GVHD, nhật ký `HUY_DANG_KY_DE_TAI`; đề tài `DA_CHOT` không hủy được. Khai báo đơn vị thực tập mở từ giai đoạn Chốt đề tài đến hết Thực hiện (`TRANG_THAI_*_CAP_NHAT_NOI_THUC_TAP` trong `progress_service`, cờ `co_the_cap_nhat_noi_thuc_tap`); nộp minh chứng vẫn chỉ ở Thực hiện, giao diện có dòng giải thích.
- **Tệp minh họa đề tài (người dùng duyệt 2026-12-12):** bảng mới `tep_minh_hoa_de_tai` (migration `detai/0003`, chỉ thêm bảng; đã áp `dev.sqlite3`, chưa áp `db.sqlite3`). SV gửi kèm tối đa 5 tệp/liên kết (ảnh, PDF, Word, PowerPoint, mp4 ≤ 25 MB; liên kết HTTPS) khi đề xuất (`detai/services/tep_minh_hoa_service.gui_de_xuat_kem_tep`, kiểm tra trước, rollback thì xóa tệp đã ghi), thêm/xóa khi đề tài `CHO_CHOT`/`TRA_LAI` và đợt `CHOT_DE_TAI`; đã chốt thì khóa. Nộp lại sau trả lại mang theo tệp cũ; hủy đề xuất xóa tệp trên đĩa (on_commit). Xem: `detai:xem_tep_minh_hoa` — chỉ SV chủ, GVHD, Trưởng khoa của khoa; ảnh/PDF/mp4 inline (MIME theo đuôi, nosniff, CSP sandbox), còn lại tải về. Giao diện: `templates/detai/_tep_minh_hoa.html`, `_o_nhap_tep_minh_hoa.html`, hiện ở cổng SV và hàng đợi duyệt của GVHD.
- `dev.sqlite3` đã áp migration `dots/0004` (no-op; bản sao lưu trước đó ở scratchpad). `db.sqlite3` không động tới.
- Còn để nguyên: nhãn `MinhChungLoai.BAO_CAO_CUOI` "Báo cáo / Khóa luận cuối đợt" (đổi sẽ cần migration choices của `thuchien`).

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

## Bàn giao giao diện nhánh `duy` (15/12/2026)

- Trang `/` là cổng thông tin công khai; `/login/` giữ biểu mẫu đăng nhập; đăng xuất trở về trang chủ. Tin tức ở `/tin-tuc/` có danh sách, trang chi tiết và phân trang.
- Giao diện dùng logo CET do người dùng cung cấp, ảnh thật từ nguồn trường/khoa, hiệu ứng bốn mùa và ngày lễ; lịch và countdown dùng chung `static/js/seasonal-core.js`. Nền vùng làm việc có họa tiết SVG rất nhẹ tại `static/images/workspace-pattern.svg`.
- Menu con, thông báo và bộ chọn đợt có chuyển động đóng mở ngắn; thanh bên giữ họa tiết trống đồng khi thu gọn. Tùy chọn tắt hiệu ứng trang trí không tắt lịch/countdown.
- Đã kiểm tra `manage.py check` và cú pháp JavaScript, cùng các thao tác chính trên localhost. Chưa chạy toàn bộ bộ test Django hoặc đo FPS trên máy khác. Không thay đổi model, migration hoặc dữ liệu SQLite.
- 2026-12-26: đã gộp nhánh `duy` (fork, `f3543f7`) cùng nhánh `manh` (tạo đợt từ file) trên `tich-hop/manh-duy`; mục README “Xem bản giao diện của Duy” được bỏ vì không còn đúng sau khi gộp.
- 2026-12-26: sau gộp, toàn bộ 241/241 test đạt; người dùng đã tự xem giao diện trên trình duyệt. Người dùng chốt: dùng ảnh tin tức lấy từ trang của trường/khoa là chấp nhận được (có ghi nguồn).
- 2026-12-26: rà lại sau gộp: JS của Duy bọc IIFE, không trùng tên toàn cục với template; lịch sinh viên khớp mã loại mốc và tham số step/sub. Sửa thanh 6 bước ở `sprint1/dashboard.html` (trước viết cứng "Chuẩn bị – Đang tiến hành") thành tính từ trạng thái đợt qua `hoso.views._cac_buoc_vong_doi`. Còn tồn (UX): trang chủ không có lối vào hệ thống cho người đã đăng nhập; bảng màu Tailwind `blue` bị đổi sang đỏ trầm nên nút chính và thông báo lỗi `red` cùng tông.
- Repo nhóm từ chối quyền push của tài khoản `ToiLaNguyenDuyz` (HTTP 403). Đã push nhánh `duy` lên fork `ToiLaNguyenDuyz/HeThongQuanLyThucTap-DoAnTotNghiep-VinhUni` và mở pull request nháp #1 về `manhvenn05-design:main`; chưa merge.

## Quy trình bàn giao giữa hai AI

1. Đầu phiên: `git status`, pull nhánh dùng chung, đọc file này và roadmap/checklist hiện hành.
2. Giữ nguyên thay đổi chưa rõ chủ sở hữu; xem diff trước mọi thao tác có thể ghi đè.
3. Cuối phiên: chạy kiểm tra phù hợp; cập nhật test, việc còn lại và commit trong file này; commit/push phần đã review để AI tiếp theo pull về.
4. Không chép lại lịch sử cũ vào đầu file; thông tin lịch sử dài hạn thuộc `docs/NHAT_KY_PHIEN_LAM_VIEC.md`.
