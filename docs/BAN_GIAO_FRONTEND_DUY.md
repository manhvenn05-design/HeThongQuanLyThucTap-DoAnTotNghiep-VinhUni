# Bàn giao giao diện — nhánh `duy`

Ngày 14/12/2026. Phạm vi: Django templates, CSS và JavaScript giao diện. Không đổi model, migration, view, API, phân quyền hoặc dữ liệu nghiệp vụ.

## Môi trường và mã nguồn

- Repo tại `D:\Visual Studio Code\KTPM\HeThongQuanLyThucTap-DoAnTotNghiep-VinhUni`.
- Nhánh `duy` theo dõi `origin/duy`. Khi bắt đầu, working tree sạch. Không merge, commit hoặc push.
- `.venv` có Python 3.14.3 và Django 6.1.4; `manage.py check` sạch.
- Đã tạo riêng `dev.sqlite3` bằng `migrate` và `demo_khoi_tao`, có 7 tài khoản cán bộ/quản trị. `db.sqlite3` không bị dùng. `.env` hiện không khai báo `DATABASE_NAME`, nên phải đặt biến môi trường khi chạy để tránh dùng nhầm database mặc định.
- Chạy localhost bằng PowerShell: `$env:DATABASE_NAME='dev.sqlite3'; $env:PYTHONIOENCODING='utf-8'; .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --insecure`. `--insecure` chỉ phục vụ static trong môi trường local khi `DEBUG=False`.
- Hướng dẫn trong ảnh cũ nói `runserver` tự tạo `.env`, database và tài khoản; mã nguồn hiện tại yêu cầu `migrate` và `demo_khoi_tao` riêng.

## Nhận diện và quyết định thiết kế

- Tên chính xác của đơn vị là Trường Kỹ thuật và Công nghệ **thuộc Trường Đại học Vinh**. Khoa Công nghệ thông tin là đơn vị cấp khoa, không dùng tên khoa như tên trường thành viên. Nguồn: [thông báo thành lập](https://phonghcth.vinhuni.edu.vn/tin-tuc-su-kien/seo/cong-bo-nghi-quyet-thanh-lap-truong-ky-thuat-va-cong-nghe-thuoc-truong-dai-hoc-vinh-va-trao-cac-quyet-dinh-bo-nhiem-ban-giam-hieu-144888), [trang Khoa CNTT](https://fit.vinhuni.edu.vn/contact.html).
- Người dùng bổ sung tệp `1-Logo-Đỏ-không nền.png` (958×958, PNG có alpha). Đã sao chép nguyên bản thành `static/images/logo_cet_vinhuni.png` và dùng trong trang đăng nhập, sidebar, header. Logo có chữ **Trường Kỹ thuật và Công nghệ** nên phù hợp hơn logo cấp đại học 360×360 px trước đó. Không kéo giãn, đổi màu hoặc vẽ lại logo. Logo cấp đại học cũ được giữ nguyên trong repo.
- Thư mục Google Drive bộ logo và fanpage Facebook `cet.vinhuni` chưa truy cập được bằng công cụ nghiên cứu (Facebook chặn robots). Vì thế chưa kiểm chứng tài liệu quy chuẩn về màu HEX, khoảng cách an toàn, bản dùng trên nền tối. Màu đỏ trầm giao diện dựa trên tệp người dùng gửi, **chưa được xác nhận là mã màu chuẩn**.
- Trang đăng nhập dùng nền đỏ trầm phẳng, form trắng và logo mới. Theo yêu cầu bổ sung, họa tiết trống đồng vàng được khôi phục phía sau form với độ mờ 30%, quay chậm 300 giây/vòng, không có glow; sidebar dùng trống đồng mờ 23%. Trên màn hình nhỏ độ mờ giảm thêm. Vẫn giữ toàn bộ form và CSRF.

## Design system và các trang đã tác động

- `static/css/style.css`: token màu đỏ trầm, bán kính, bóng nhẹ, focus, header, bảng/form, menu di động, giảm chuyển động, trang đăng nhập. Màu xanh Tailwind dùng cho thành phần hành động được đổi đồng bộ sang dải đỏ trầm ở layout và login.
- `templates/base.html`: nạp CSS/JS dùng chung, liên kết bỏ qua điều hướng, menu di động, đồng hồ, thời tiết, nút hiệu ứng. Giữ nguyên điều kiện vai trò, URL và cấu trúc form nghiệp vụ.
- `templates/accounts/login.html`: điều chỉnh trình bày và tên đơn vị, giữ nguyên `action`, `method`, input, CSRF và thông báo lỗi.
- `static/js/main.js`: đồng hồ, thời tiết, nhận biết mùa/ngày lễ, tùy chọn hiệu ứng, menu di động.
- `static/images/logo_cet_vinhuni.png`: logo người dùng cung cấp, không chỉnh sửa nội dung ảnh.
- Các trang kế thừa `base.html` được hưởng lớp CSS dùng chung; chưa thiết kế lại từng dashboard, bảng nghiệp vụ và modal.

## Tiện ích

- Đồng hồ chạy tại trình duyệt theo `Asia/Ho_Chi_Minh`, cập nhật mỗi giây, không gọi Django. CSS ẩn trên viewport hẹp để giữ chỗ cho nghiệp vụ.
- Thời tiết Vinh: Open-Meteo, tọa độ tham chiếu 18.68/105.68, lấy nhiệt độ và mã thời tiết thực tế. Cache LocalStorage 15 phút, tối đa một yêu cầu mỗi chu kỳ, timeout 8 giây và thông báo khi không có dữ liệu. Không dùng GPS hay dữ liệu giả. Trên viewport hẹp widget được ẩn.
- Bốn mùa theo quy ước tháng trong yêu cầu, thay đổi khi qua ngày mới. Họa tiết hình học nhỏ ở header, không che chức năng. Các ngày cố định trong yêu cầu được nhận biết để thay kiểu họa tiết. **Tết Nguyên đán chưa tích hợp** vì cần nguồn lịch âm Việt Nam được xác minh; không gán ngày Tết theo lịch dương.
- Nút hiệu ứng lưu LocalStorage, hiện ở cả trang đăng nhập và giao diện sau đăng nhập; khi tắt, họa tiết trống đồng được ẩn. `prefers-reduced-motion` giảm chuyển động. Menu di động mở/đóng bằng nút, backdrop hoặc Escape.

## Khảo sát và kiểm thử

- Đã quan sát trình duyệt trang đăng nhập và trang mở đợt mới với vai trò Trưởng khoa. Trước sửa, trang đăng nhập dùng trống đồng lớn đang quay, nền gradient, form bóng mạnh; header màn hình nghiệp vụ bị nén khi hẹp. Sau sửa, form phẳng hơn, trống đồng vàng được phục hồi theo yêu cầu với độ mờ tiết chế; header có đồng hồ và nút hiệu ứng; CSS menu di động được kiểm tra ở viewport 390×844. Hiệu ứng trống đồng được kiểm tra tại 1366×768, không gây tràn ngang.
- Login demo `CB_TK01` chuyển đến trang mở đợt mới (vì chưa có đợt); route trả HTTP 200. Không tạo đợt hay dữ liệu nghiệp vụ chỉ để chụp dashboard.
- `node --check static/js/main.js`, `manage.py check`, `git diff --check` đều đạt sau khi sửa. Đã bắt đầu `manage.py test` trên database test cô lập; nhiều test đầu chạy qua nhưng bộ đầy đủ quá chậm nên đã dừng trước khi kết thúc, **không coi là pass**. Chưa kiểm tra đủ 7 vai trò hoặc mọi trang Sprint 1–6, chưa đo Lighthouse/FPS. API thời tiết đã trả dữ liệu thực trong trình duyệt; chưa kiểm tra khi trình duyệt chặn mạng.
- Lệnh `demo_khoi_tao` lần đầu lỗi `UnicodeEncodeError` do console PowerShell dùng cp1252; chạy với `PYTHONIOENCODING=utf-8` thành công. Đây là vấn đề môi trường CLI, không sửa Backend.

## Việc còn lại

1. Đối chiếu logo mới và màu giao diện với bộ quy chuẩn chính thức khi nhận được tài liệu, nhất là khoảng cách an toàn và phiên bản nền sáng/tối.
2. Khảo sát và cải tiến riêng từng trang nghiệp vụ, các vai trò, modal, bảng, empty state, dashboard theo dữ liệu thật trên database thử nghiệm cô lập.
3. Tích hợp lịch Tết Nguyên đán Việt Nam từ nguồn đáng tin cậy; hoàn thiện họa tiết riêng cho từng mùa/ngày lễ. Hiệu ứng hiện tại là bước đầu, rất tiết chế.
4. Kiểm thử hồi quy chức năng, responsive nhiều kích thước, accessibility và hiệu năng trước nghiệm thu.

## Trang mở đầu mới — 14/12/2026

- Trước khi sửa đã tạo bản sao lưu tại `C:\Users\Admin\Documents\Codex\2026-12-14\files-mentioned-by-the-user-codex\backups\DUY14\12\2026\project-before-landing.zip` (244 tệp, SHA-256 `43106784537c26397739146650d59108d1e655ab8313aae474d1c86cff5f7c41`, kiểm tra ZIP thành công). Bỏ qua `.git`, `.venv` và cache; bản sao gồm mã nguồn, ảnh và cấu hình local hiện có.
- URL `/` hiển thị trang giới thiệu công khai; `/login/` vẫn hiển thị nguyên form đăng nhập hiện tại. Chỉ thêm view `home_view` và đổi route đầu tiên; không đổi xử lý xác thực.
- Bố cục tham khảo [VinhUni eLearning](https://elearning.vinhuni.edu.vn/): thanh trên, nhận diện, menu ngang và carousel. Không dùng ảnh AI. Ba ảnh bìa lấy từ các slide công khai của eLearning (`11.jpg`, `22.jpg`, `9_giai_phong_mat_bang.jpg`), sao lưu thành `static/images/elearning_slide1–3.jpg` và ghi nguồn ở chân trang. Logo trên trang là logo CET người dùng cung cấp.
- Menu dẫn đến các mục có thật trên chính trang; mọi nút đăng nhập dẫn tới `/login/`. Carousel có điều khiển, tự chuyển khi không bật reduced motion; menu điện thoại có aria-expanded và đóng khi chọn mục hoặc nhấn Escape.
- Đã xem trực quan ở viewport thường và 390×844, thử menu, anchor và luồng vào form đăng nhập. `manage.py check`, `node --check static/js/home.js`, `git diff --check`, HTTP `/`, `/login/` và ba ảnh đều đạt. Chưa chạy lại toàn bộ bộ test Django.

Không có thay đổi model, migration, database nghiệp vụ hay xử lý xác thực trong phiên này.

## Bản tin công khai — 14/12/2026

- Người dùng chỉ làm bản Windows; từ phần tin tức này kiểm tra trực quan trên viewport desktop 1366×768, không nghiệm thu điện thoại.
- Trang chủ thêm khối tin tức ngay dưới carousel, lấy cảm hứng từ bố cục bản tin của [trang chủ Trường Đại học Vinh](https://vinhuni.edu.vn/trang-chu.html). Menu có mục Tin tức dẫn tới `/tin-tuc/`.
- Có 4 bản giới thiệu ngắn, dữ liệu cố định trong `core/public_news.py`: 2 từ [trang Trường Kỹ thuật và Công nghệ](https://vienktcn.vinhuni.edu.vn/tin-tuc-va-su-kien), 2 từ [bảng tin Khoa CNTT](https://fit.vinhuni.edu.vn/news.html). Mỗi bản có trang `/tin-tuc/<slug>/`, liên kết nguồn, bài trước/sau; danh sách phân trang 2 tin/trang.
- Ảnh bài thành lập trường và VinFast lấy từ trang bài gốc của Trường Kỹ thuật và Công nghệ. Hai ảnh Khoa CNTT là ảnh stock Unsplash đang được chính bảng tin Khoa CNTT dùng, có ghi rõ là ảnh minh họa và nguồn trong trang chi tiết. Không dùng ảnh AI. Bảng tin Khoa CNTT chỉ đăng tóm tắt và các liên kết tiêu đề không dẫn tới toàn văn, nên nội dung nội bộ chỉ là bản giới thiệu ngắn và liên kết về bảng tin, không viết thêm dữ kiện chưa xác nhận.
- Đã kiểm tra `manage.py check`, `node --check static/js/home.js`, `git diff --check`; HTTP trang chủ, danh sách, trang 2, chi tiết, login trả 200; slug không có trả 404. Trên browser desktop đã thử menu Tin tức, trang 2, trang chi tiết và link bài trước/nguồn.
- Bản sao lưu `DUY14/12/2026` được tạo trước lượt đổi trang mở đầu; các thay đổi tin tức sau đó chưa nằm trong bản sao lưu này. Chưa commit hoặc push.

## Cổng thông tin mở rộng — 14/12/2026

- Header công khai dùng chung cho trang chủ, danh sách/chi tiết tin và trang đăng nhập; thanh thông tin cùng phần nhận diện giữ ở đầu khi cuộn. Góc phải trên chỉ có một liên kết đăng nhập nhỏ trên trang công khai. Vị trí trống trong thanh nhận diện hiển thị ngày/giờ Việt Nam và tình hình thời tiết Vinh; phía phải menu hiển thị thông điệp học tập, nghiên cứu, thực tập.
- Trang đăng nhập giữ nguyên biểu mẫu, xử lý xác thực, thông báo lỗi và hiệu ứng trống đồng. Đã bổ sung header giống trang chủ và thu gọn khoảng cách để toàn bộ biểu mẫu nằm trong màn hình desktop 1366×768, kể cả khi có thông báo phiên gần nhất.
- Trang chủ có 7 bài trong dữ liệu tin, 6 bài hiển thị ở trang chủ (một bài còn lại trong danh sách), 3 trang danh sách với 3 bài mỗi trang. Thêm ba bài từ [Trường/Viện Kỹ thuật và Công nghệ](https://vienktcn.vinhuni.edu.vn/tin-tuc-va-su-kien): Robolab Championship 2026, tọa đàm nghề nghiệp CNTT với FPT Software Đà Nẵng, hội thi sản phẩm sáng tạo 2023–2024. Ảnh được lấy từ bài nguồn; mỗi trang chi tiết dẫn về bài gốc. Nội dung ở cổng là bản giới thiệu biên tập ngắn, không sao chép toàn văn. Hai bản tin Khoa CNTT vẫn dựa trên bảng tin tóm tắt công khai.
- Thêm mục 6 lĩnh vực kỹ thuật/công nghệ của trường với liên kết về thông tin cơ cấu đơn vị tại nguồn chính thức. Thêm lịch tháng có điều khiển tháng trước/sau và chọn ngày; đồng hồ theo múi giờ Việt Nam; thời tiết hiện tại và dự báo 4 ngày tại Vinh từ Open-Meteo. Weather API có cache 15 phút, timeout 8 giây và trạng thái thay thế khi không có mạng; số liệu được ghi là tham khảo.
- Kiểm tra trực quan trên trình duyệt Windows ở 1366×768: header vẫn ở vị trí đầu sau khi cuộn, trang đăng nhập hiển thị đầy đủ form, trang chủ chỉ có một liên kết `/login/`, lịch chuyển tháng và thời tiết hiển thị. Kiểm tra HTTP trang chủ, login, danh sách các trang và chi tiết tin; `manage.py check`, `node --check static/js/home.js`, `git diff --check` đạt. Chưa chạy toàn bộ bộ test Django hay kiểm tra điện thoại theo phạm vi người dùng yêu cầu.
- Bản sao lưu `DUY14/12/2026` là trạng thái **trước** khi làm trang mở đầu mới. Những thay đổi sau đó chỉ nằm ở working tree hiện tại; chưa commit hoặc push.

## Mở rộng cổng thông tin — 14/12/2026 (lượt tiếp theo)

- Giảm tiêu đề ảnh bìa từ mức tối đa 69 px xuống 56 px để ảnh trường và hoạt động sinh viên hiện rõ hơn; tăng tổng số ảnh trong carousel từ 3 lên 5. Hai ảnh mới là ảnh hoạt động Robolab và hội thi sáng tạo từ trang Trường/Viện Kỹ thuật và Công nghệ; footer đã bổ sung nguồn ảnh. Giảm lớp phủ tối ở phía phải ảnh.
- Header công khai dùng cùng `public_header.html` trên trang chủ, tin và đăng nhập. Trang đăng nhập nạp Tailwind CDN nên `.container` từng bị mở rộng ở desktop; thêm quy tắc giới hạn 1180 px trên trang đăng nhập để căn thẳng với trang chủ. Form được đưa lên trên ở chiều cao màn hình từ 850 px, viền vàng trầm nhẹ hơn và trống đồng bớt đậm.
- Bản tin tăng từ 7 lên 14 bài, mỗi bài có 4 đoạn nội dung biên tập và liên kết nguồn. Có 7 bài mới từ [bảng tin Khoa CNTT](https://fit.vinhuni.edu.vn/news.html), [workshop AI](https://vienktcn.vinhuni.edu.vn/sinh-vien/seo/workshop-ung-dung-ai-trong-hoc-tap-ky-thuat--buoc-tien-moi-cua-sinh-vien-thoi-dai-so-145022) và [giải nghiên cứu khoa học sinh viên](https://vienktcn.vinhuni.edu.vn/tin-tuc-va-su-kien/seo/chuc-mung-cac-cong-trinh-dat-giai-thuong-sinh-vien-nghien-cuu-khoa-hoc-cap-truong-nam-hoc-2025-2026-145028). Bài CNTT nguồn chỉ có tóm tắt nên các đoạn mở rộng là giải thích bối cảnh, không bổ sung dữ kiện sự kiện chưa công bố. Ảnh Unsplash được ghi rõ là ảnh minh họa, không nhận là ảnh sự kiện. Danh sách phân 6 bài/trang, 3 trang, mỗi chi tiết có điều hướng bài trước/sau.
- Trang chủ thêm dải tổng quan số liệu từ cấu trúc cổng (6 lĩnh vực, 4 bước, 3 nhóm vai trò, 14 bài), khối hoạt động học thuật có ảnh, góc chuyên đề, bốn liên kết nguồn chính thức và mục giải đáp nhanh. Cả 14 bài có liên kết từ trang chủ.
- Đã kiểm tra trình duyệt Windows 1919×970: header trang chủ và đăng nhập cùng chiều rộng (sai khác vị trí 7,5 px do thanh cuộn ở trang chủ), tiêu đề bìa 56 px, 5 slide và 14 bài hiện trong trang. Trang tin hiển thị 14 bài trên 3 trang. Django Client xác nhận HTTP 200 cho trang chủ, login, 3 trang danh sách và 14 trang chi tiết; không thiếu ảnh, slug trùng; mỗi bài có 4 đoạn; trên trang chủ có đúng một liên kết đăng nhập. `manage.py check`, `node --check static/js/home.js`, `git diff --check` đạt.
- Hai ảnh thử tải về nhưng không được trang dùng (`news_fit_research.jpg` là ảnh đồ ăn không phù hợp và `news_robotics_photo.jpg`) vẫn ở thư mục static vì thao tác xóa tệp bị kiểm soát tự động từ chối; chúng không được tham chiếu trong giao diện.

## Ảnh của đơn vị và điều hướng đăng xuất — 14/12/2026

- Đã thay toàn bộ ảnh Unsplash/ảnh stock đang được tham chiếu trong `core/public_news.py` bằng ảnh có thật từ các bài đăng của Trường/Viện Kỹ thuật và Công nghệ. Ảnh workshop AI lấy từ [bài workshop](https://vienktcn.vinhuni.edu.vn/sinh-vien/seo/workshop-ung-dung-ai-trong-hoc-tap-ky-thuat--buoc-tien-moi-cua-sinh-vien-thoi-dai-so-145022); ảnh MEIKO lấy từ [bài chuyến thăm MEIKO](https://vienktcn.vinhuni.edu.vn/tin-tuc-va-su-kien/seo/truong-dai-hoc-vinh-tham-va-lam-viec-tai-cong-ty-meiko-electronics-viet-nam-mev-134875). Các ảnh CET đã có trước tiếp tục dùng cho tin có liên quan.
- Một số tin Khoa CNTT trên trang nguồn chỉ có ảnh stock, không có ảnh sự kiện riêng. Cổng dùng ảnh tư liệu của Trường/Viện KTCN cho các tin này và hiện nhãn "Ảnh tư liệu" trên thẻ bài; trang chi tiết ghi rõ ảnh là của hoạt động nào, không phải ảnh sự kiện được kể trong tin. Bài workshop AI dùng ảnh đúng sự kiện nên không có nhãn tư liệu.
- Endpoint `POST /logout/` dùng chung cho mọi vai trò vẫn xóa phiên qua `django.contrib.auth.logout`, sau đó chuyển về route `home` (`/`). `LOGOUT_REDIRECT_URL` được đồng bộ thành `home`. Đã kiểm tra 4 tài khoản đang hoạt động trong database demo, mỗi phiên đều bị xóa và trả redirect `/`; cũng đã bấm Đăng xuất trong trình duyệt và thấy trang chủ công khai.
- Kiểm tra `manage.py check`, `node --check static/js/home.js`, `git diff --check` đạt. Cả 14 bài trả HTTP 200, ảnh đang dùng đều có tệp local, không bài nào còn đường dẫn ảnh `news_fit_`, `news_science` hoặc Unsplash.
- Các tệp stock tải trước đây còn nằm trong thư mục static nhưng không được tham chiếu trên website; công cụ đã từ chối thao tác xóa tệp khi thử dọn ở lượt trước.

## Thiết kế lại hiệu ứng mùa và ngày lễ — 14/12/2026

- **Đã gỡ** bản hiệu ứng trước (canvas/lớp fixed phủ toàn màn hình, tuyết/hoa/lá rơi dày, mặt trời phát sáng, gradient đậm, huy hiệu nổi): xóa `static/js/seasons.js`, `static/css/seasons.css`, khối `.season-mark`/`.login-effects-toggle` trong `style.css`, logic mùa/ngày lễ/nút hiệu ứng cũ trong `main.js`, nút hiệu ứng nổi ở trang đăng nhập.
- **Triết lý**: họa tiết SVG line-art tĩnh là chính (nhận diện mùa không cần animation), chuyển động chỉ là điểm nhấn hiếm. Không có lớp fixed/canvas; mọi họa tiết nằm trong container riêng (`overflow:hidden`, `pointer-events:none`).
- **Vùng cho phép**: (A) trang trí cạnh logo `[data-logo-deco]` (logo gốc không đổi; mũ Noel/đèn lồng/cờ… là lớp SVG độc lập), (B) dải mỏng sát mép dưới header, (C/D/E) banner: hero trang chủ, góc phải trang đăng nhập, khối tiêu đề các dashboard (`data-season-banner` + `.season-art`), (F) nhãn "Mùa …" + countdown trong header. Không đụng bảng, form, sidebar, modal, biểu đồ.
- **Tệp mới**: `static/js/seasonal-core.js` (danh sách sự kiện, âm lịch, mùa, countdown — thuần tính toán, chạy được trong Node), `seasonal-art.js` (SVG 4 mùa + Giáng sinh/Tết/Quốc khánh/Nhà giáo), `seasonal.js` (dựng, lịch xuất hiện, chế độ, bảng xem trước), `static/css/seasonal.css`.
- **Chế độ** (lưu `localStorage` khóa `vinhuni_fx_mode`): Tự động / Tĩnh / Tắt; `prefers-reduced-motion` và màn hình <640px tự về tĩnh. Nút "Hiệu ứng" ở thanh trên cùng trang công khai và ở header trang nghiệp vụ.
- **Lịch chuyển động**: chào một lần mỗi phiên khi mở trang (`sessionStorage`), sau đó 60–180 giây mới có một điểm nhấn (tối đa 1 vật thể), hoãn khi đang nhập liệu/modal/tab ẩn. Mọi vật thể tự gỡ khỏi DOM sau khi chạy.
- **Ngày đặc biệt**: một cấu hình duy nhất `EVENTS` cho cả countdown và trang trí. Âm lịch (Tết Nguyên đán, Giỗ Tổ) tính bằng thuật toán Hồ Ngọc Đức, đã đối chiếu Tết 2025–2028 và Giỗ Tổ 2025–2027. Chưa đưa vào ngày thành lập trường/khai giảng vì chưa có nguồn chính thức xác minh.
- **Xem trước (chỉ localhost/127.0.0.1)**: thêm `?preview=1` để hiện bảng; hoặc `?date=YYYY-MM-DD`, `?season=spring|summer|autumn|winter`, `?theme=xmas|tet|national|teacher|none`; `?preview=off` xóa trạng thái xem trước. Không đổi giờ máy hay dữ liệu nghiệp vụ; môi trường khác localhost bỏ qua các tham số này.

### Visual audit (14/12/2026)
- Họa tiết viết lại theo monoline: mỗi mùa một họa tiết chủ đạo (nhánh đào, lá kép phượng, nhánh lá thu, tinh thể tuyết); bỏ chấm tuyết, sao, đèn lồng, xe tuần lộc, bướm, mây, dải header. Trên nền ảnh/đỏ thẫm họa tiết chỉ còn nét kem mảnh.
- Điểm nhấn chuyển động rút còn 2–3 mỗi chủ đề (đung đưa dấu logo, cánh hoa/lá rơi chậm, tinh thể xoay nhẹ, cờ/mũ Noel).
