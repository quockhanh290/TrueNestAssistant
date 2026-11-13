# GMAP — ảnh bản đồ căn chuyển sang Google Maps Static (chủ dự án quyết 08/11/2026)

## Vì sao
- 08/11: mạng FPT chặn *.openstreetmap.org (đo: reset theo SNI; bật VPN thì vào được). Đang chạy nguồn dự phòng tile.openstreetmap.de (TILEFALLBACK 35adef8).
- Khanh xem ảnh so 3 căn thật (scratchpad gmap/so-sanh-*.png): Google chữ to, tên đường tiếng Việt đúng dấu, đọc được ở khổ điện thoại; OSM chữ nhỏ dày, tên lặp. Popup 08/11: **Đổi sang Google**.

## Ràng buộc từ điều khoản Google (Sonnet đọc 08/11, Terms sửa 28/10/2026)
- CẤM tải ảnh Static về lưu/phát lại (No Caching / No Scraping). → Không lưu ảnh nữa; `<img src>` trỏ thẳng maps.googleapis.com, mỗi lượt xem là một lượt tính tiền.
- CẤM dùng cùng bản đồ không phải Google trong app (No Use With Non-Google Maps). → Bỏ hẳn OSM: không còn ảnh OSM, không còn dự phòng OSM ở bất kỳ màn nào.
- Giữ nguyên logo + "Map data ©… Google" trong ảnh; không phủ gì che chúng.
- Giá: 10.000 lượt/tháng miễn phí, sau đó $2/1.000. Cần billing. Khoá phải giới hạn (chỉ Maps Static API) + **ký URL** ở máy chủ (secret không bao giờ ra trình duyệt).

## Thiết kế
1. Máy chủ dựng URL ký (hàm thuần trong một module, vd `map_google.py`, test được không cần mạng):
   - `center=<lat>,<lon>` của target (map_geo.resolve_map_target giữ nguyên, toạ độ đã làm tròn như hiện nay)
   - `zoom` = building 17 / street 16 / ward 14 (cùng vùng phủ ảnh OSM hiện tại); `size=640x320&scale=2` (ra 1280×640, 2:1)
   - `language` = vi trong mini app; trang /s/ theo ngôn ngữ trang; `region=VN`
   - Vòng "vị trí gần đúng" vẽ bằng `path=fillcolor:0x1c6fb024|color:0x1c6fb0ff|weight:2|enc:<đa giác ~48 điểm bán kính radius_m>` (màu = --acc-blue sáng). Không còn vòng CSS phủ ảnh.
   - Tắt icon thừa: `style=feature:poi.business|visibility:off`, `style=feature:transit|element:labels.icon|visibility:off` (giữ tên đường, mốc lớn như ga, bệnh viện).
   - Bản tối: thêm bộ `style=` tối (nền tối, chữ sáng) → trả `url_dark`; không dùng filter brightness.
   - Ký: HMAC-SHA1 trên path+query bằng secret base64-url, thêm `&signature=`. Khoá + secret đọc từ biến môi trường `GOOGLE_MAPS_KEY`, `GOOGLE_MAPS_SIGNING_SECRET` (.env, KHÔNG commit). Thiếu một trong hai → không có thẻ bản đồ (payload None), không lỗi.
2. API chi tiết căn (`broker_map_payload`) và /s/ (`public_map_payload`) trả `{url, url_dark, level, label, maps_url}`; bỏ `attribution` OSM.
3. Mini app (pages-listings.js): `<img>` chọn url/url_dark theo scheme (đổi khi themeChanged); giữ chip "Vị trí gần đúng · <đường>", cả ảnh bấm được, dòng "Mở Google Maps"; bỏ `.tn-map__ring`, `.tn-map__credit`, filter tối. Vị trí chip không được che logo Google (góc dưới trái) và dòng Map data (góc dưới phải).
4. /s/ (webapp/share.py): như trên; `<picture>` với `prefers-color-scheme: dark` cho url_dark.
5. Bỏ phần vẽ/lưu: job map_tick + map_nightly, map_render.py (tile, cache photos/_tiles), trường parsed.map lưu ảnh. Tệp ảnh cũ trong photos/ và photos/_tiles: KHÔNG xoá trong lượt này (dọn sau khi chạy ổn 1 tuần).
6. CLAUDE.md luật 15: thêm ngoại lệ "ảnh bản đồ Google Maps Static từ maps.googleapis.com (chủ dự án quyết 08/11/2026)" — điều phối sửa, không giao Codex.
7. Bot không gửi ảnh bản đồ (Q7 19/10) — giữ nguyên.

## Test chấp nhận (phiên mới viết TRƯỚC code)
- URL: đúng zoom theo mức, size 640x320 scale 2, region VN, language; chữ ký kiểm lại được bằng secret thử; không chứa secret.
- path enc giải mã ra đa giác tâm đúng, bán kính lệch ≤3% radius_m mọi mức.
- Thiếu key hoặc secret → payload None, chi tiết căn không có thẻ, không lỗi 500.
- Mini app 390px: ảnh src maps.googleapis.com, 2:1, không có .tn-map__ring / OpenStreetMap trong DOM; tối dùng url_dark, không filter; chip không đè 2 góc dưới.
- /s/: picture có nguồn tối; không còn chữ OpenStreetMap; không ảnh /media/ bản đồ.
- Không còn job map_tick/map_nightly đăng ký; grep runtime không còn tile.openstreetmap.
- Sửa/bỏ test cũ b12map, test_tile_fallback, phần map trong test_redesign_hubmap theo thiết kế mới (điều phối quyết từng test, ghi lý do).

## Khanh cần làm trước khi deploy
- Tạo KHOÁ MỚI (khoá cũ đã dán vào chat): giới hạn API = Maps Static API.
- Lấy URL signing secret (Google Cloud → Google Maps Platform → Credentials → URL signing secret).
- Đặt trần ngân sách/cảnh báo trong Billing (vd 5 USD/tháng).
- Đặt hai biến vào .env của cây chính và TrueNestProd (điều phối hướng dẫn, không đọc to secret).

## Sửa 08/11 (đo): khoá đi vào tiến trình thế nào
- Không tiến trình nào đọc .env; start-all.ps1 đặt biến môi trường từ tệp riêng rồi chạy bot + webapp (webapp chạy từ D:\TrueNest\TrueNestProd, bản sao main, không có .env).
- Khanh đã đặt GOOGLE_MAPS_KEY + GOOGLE_MAPS_SIGNING_SECRET vào D:\TrueNest\TrueNestAssistant\.env (khoá mới, khác khoá thử).
- Việc thêm: start-all.ps1 đọc hai dòng đó từ .env của $PSScriptRoot, đặt $env:, không in giá trị; thiếu thì in cảnh báo "bản đồ tắt" và vẫn chạy.
