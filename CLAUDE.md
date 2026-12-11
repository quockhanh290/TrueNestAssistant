# TrueNest Assistant — quy tắc cho mọi phiên làm việc

## Thiết kế giao diện: BẮT BUỘC tuân thủ nghiên cứu Telegram Mini App

Từ 17/10/2026, mọi việc thiết kế hoặc dựng giao diện (mini app trong `webapp/static/`,
trang chia sẻ cho khách, mẫu mới trong `UI/`) phải tuân thủ
`docs/research/tma-design-2026-10-17.md`. Trước khi làm, đọc mục 0, 1, 2, 3 của tài liệu đó.

### Thiết kế v3 (chủ dự án quyết 19/11 và 23/11/2026) — thay các chỗ mâu thuẫn bên dưới trong mini app môi giới
Mẫu duyệt: `ui/mock-v3-broker-2026-11-23/` (45 ảnh 390×844), nguồn `ui/mock-v3-hybrid-2026-11-16/` + `ui/mock-v3-all-2026-11-19/`. Bản đồ trang: `docs/design/v3-page-map-2026-11-23.md`. Code v3 ở `webapp/static/v3/`, đường dẫn `/v3/...`, chạy song song v2 tới khi chuyển hẳn; mỗi nhóm màn một commit.
- **Bộ màu:** mặc định bộ Claude `cl` (kem ấm + cam đất sét). Môi giới chọn trong Cài đặt một trong 4 bộ `cl`, `clm` (kem mực), `clo` (olive), `clb` (xanh khói), mỗi bộ có sáng/tối theo `colorScheme` của Telegram. Thay luật "palette cố định giống BotFather" (18/10) cho v3; v2 vẫn dùng palette BotFather tới khi bỏ. Màu vẫn chỉ đi qua token (`webapp/static/v3/tokens.css`), vẫn không dùng màu theme Telegram của người dùng.
- **Độ tương phản đã đo** (`ui/mock-v3-hybrid-2026-11-16/contrast.py`, 58 cặp mỗi bộ mỗi chế độ, 0 cặp trượt ngưỡng 4,5): sáng cả 4 bộ thấp nhất 4,86; tối `cl` 4,50 (sát ngưỡng), `clm`/`clo`/`clb` 4,58. Đổi màu bộ nào phải chạy lại và ghi số mới.
- **Kiểu danh sách căn:** 4 kiểu, môi giới chọn trong Cài đặt: `chat` (dòng ảnh nhỏ, mặc định), `dense` (dày hơn), `luoi` (lưới 2 cột), `anh` (thẻ ảnh lớn). Bỏ kiểu `bang`. Luật "một kiểu dòng giống danh sách chat" nới: hai kiểu `luoi` và `anh` được dùng lưới 2 cột và thẻ ảnh lớn đúng như mẫu; mọi màn khác (khách, lịch xem, chốt...) vẫn dùng kiểu dòng chung.
- **Lưu lựa chọn:** bộ màu + kiểu danh sách là tuỳ chọn giao diện, lưu CloudStorage (mục A.6), không phải dữ liệu nghiệp vụ; ngoài Telegram lưu localStorage trong lớp bọc nền tảng.
- **Dashboard:** phương án A (ô số liệu + vành trạng thái), Khanh chọn 23/11/2026.
- **Trang chính môi giới, HUBSLIM (Khanh duyệt 10/12/2026, mẫu `ui/mock-hubslim-2026-12-10/` ảnh 21–32, code ảnh ở `ui/hubslim-code-2026-12-10/`):** thay luật «Hôm nay tối đa 3 dòng» và «Khách cần căn 3 khách» của v2/v3 cũ. Đầu trang là **dải thương hiệu màu đất sét** (`--b-hero-bg`), 2 hàng: logo + «TrueNest» + ngày; «Chào {tên}» + chip «Dùng thử x/y» (chỉ khi đang thử); cao 106 px không tính vùng an toàn. **Hôm nay tối đa 3 ô + «Xem tất cả N việc»:** mỗi ô là MỘT loại việc (canxem, pending_viewings, stale, missing_info, xbroker hiện số đếm; viewing, followup hiện một việc cụ thể, buổi xem gần nhất); N loại = 0 một dòng nhẹ «Hôm nay không có việc gấp», 1 một ô ngang, 2 hai ô, 3 ba ô, ≥4 ba ô + dòng «Xem tất cả N việc» (dòng phụ nêu các loại bị ẩn) trỏ màn `/today` «Việc hôm nay» (liệt kê đủ mọi việc, nhóm Lịch xem / Tin và yêu cầu / Danh mục căn, startapp `today`). **Khách cần căn: 2 khách.** Dữ liệu: `GET /api/today` thêm `today_all`, `today_kinds`, `today_total` (`db/today_all.py`); `today_items` vẫn tối đa 3 cho bot.
- **Phạm vi launch môi giới:** toàn bộ 40 route môi giới; 7 route chưa có mẫu (`/canxem`, `/canxem/:kind/:id`, `/send/clients`, `/clients`, `/clients/:id`, `/clients/:id/matches`, `/listings/:id/clients`) làm theo khung dòng v3 chung, bố cục từ mẫu cũ; ảnh 390px của chúng phải được Khanh duyệt trước khi coi là xong.
- Mọi luật kiến trúc, bốn trạng thái, nút đáy tự vẽ, BackButton, ≤ 2 chạm, ba phông tự lưu, cổng kiểm bên dưới vẫn áp dụng cho v3; cổng "không mã hex ngoài tokens.css" tính trên `v3/`.

Chuẩn thiết kế (chủ dự án quyết 17/10/2026): **khung như mini app BotFather, nội dung trang
làm đầy đủ.**
- **Khung** (theo BotFather): màu nền/chữ/nút lấy từ bộ màu cố định giống BotFather trong
  `tokens.css` (chủ dự án quyết 18/10/2026), sáng/tối theo `colorScheme` của Telegram; không dùng
  màu theme Telegram của người dùng; ba phông tự lưu **Be Vietnam Pro** cho
  chữ, **Space Grotesk** cho giá và số, **JetBrains Mono** cho số mono nhỏ, đều trong
  `webapp/static/v2/fonts/` với giấy phép OFL; phông hệ thống chỉ làm dự phòng, số dùng
  `tabular-nums`; thanh đầu và nút gốc do Telegram vẽ;
  trang chính và Cài đặt là danh sách gom nhóm bo góc, dòng có icon + `›`; nút đặc màu nút của
  palette, nút nguy hiểm màu destructive của palette.
  Trang chính = Hôm nay (tối đa 3 ô + Xem tất cả; mỗi ô là một loại việc), nhóm "Khách cần căn" (2 khách, chạm cả dòng mở màn Căn hợp với khách đó) và năm dòng điều hướng Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt, trang chính không còn bắt vừa một màn hình: khung đầu 390×844 (trừ vùng an toàn) phải thấy đủ dải thương hiệu, ô Hôm nay (gồm dòng «Xem tất cả» nếu có) và nhóm Khách cần căn, nhóm Quản lý được phép cuộn (Khanh đổi 10/12/2026, thay luật vừa một màn hình duyệt 05/11/2026); dòng dùng icon nét đơn sắc, cùng loại cùng icon, không có ô màu trong dòng; bộ 6 màu nhấn vẫn dành cho avatar, biểu đồ, ô số liệu (chủ dự án quyết 18/10/2026).
  Mọi danh sách (căn, khách) dùng một kiểu dòng giống danh sách chat của Telegram: ảnh hoặc avatar bên trái, ba hàng chữ, cột phải ghi giá/số ngày, trạng thái/huy hiệu, nhãn cảnh báo; dòng không có hàng nút (chủ dự án duyệt 05/11/2026, mẫu `UI/mock-redesign-2026-11-05/`).
  Ngoại lệ: màn Đề xuất phía khách được hàng nút Shortlist / Bỏ qua dưới mỗi căn (màn chọn, chủ dự án duyệt 06/11/2026).
  Hướng thiết kế đã cố định (chủ dự án quyết 18/10/2026): khung BotFather tối giản cho broker mini app, nội dung phong phú (ảnh, số, biểu đồ) chỉ ở nơi trả lời câu hỏi chính như chi tiết căn và Dashboard, còn trang khách công khai `/s/` có diện mạo riêng ở vòng khác; muốn đổi hướng này cần lý do đo được.
- **Nội dung từng trang làm đầy đủ**, không rút gọn thành danh sách cài đặt: thẻ căn có ảnh (bố
  cục theo `UI/Main.dc.html`), ô số liệu lớn, ảnh đại diện chữ cái đầu, lưới thông số có icon,
  biểu đồ, nhãn trạng thái. Đầy đủ không có nghĩa là nhồi: câu hỏi chính của mỗi màn (ví dụ
  giá + liên hệ của căn) phải trả lời được trên khung nhìn đầu tiên, không cần cuộn, và mỗi màn
  vẫn chỉ một hành động chính.
- **Màu ngoài theme** chỉ có hai bộ cố định, mỗi màu có biến thể sáng-tối: bộ nhỏ màu trạng
  thái (còn trống, đã thuê, gấp...) và **bộ 6 màu nhấn** kiểu trang Cài đặt Telegram (xanh dương,
  cam, tím, đỏ, xanh lá, xanh ngọc) cho icon nền màu, biểu đồ, ảnh đại diện. Không màu nào khác.
- Tệp token của v2 là nơi duy nhất ánh xạ các màu này (hiện là `webapp/static/v2/tokens.css`,
  gộp về `tokens.css` khi bỏ trang cũ). `UI/Main.dc.html` chỉ dùng để tham khảo bố cục thẻ căn
  và phông, không còn là chuẩn màu.
Điều hướng theo `docs/design/navigation-2026-10-17.md` (chủ dự án duyệt 17/10/2026). Tài liệu
này thay các chỗ về tab dưới/FAB trong tài liệu nghiên cứu (mục 0 ý 4, 1.3, 2.1, 2.5).
`stitch_ui/DESIGN.md` đã lỗi thời (mâu thuẫn phông chữ với mẫu mới), không dùng làm chuẩn.

### A. Bắt buộc (có nguồn tài liệu chính thức của Telegram)
1. **Màu chỉ đi qua token** trong `tokens.css`, không viết mã hex trong giao diện. Màu dùng bộ
   palette cố định giống BotFather (chủ dự án quyết 18/10/2026), sáng/tối theo `colorScheme` của
   Telegram, không dùng màu theme của người dùng; theo `themeChanged` của Telegram;
   `setHeaderColor` / `setBackgroundColor` gọi lại mỗi khi theme đổi.
2. **Vùng an toàn và ghim đáy:** dùng `--tg-safe-area-inset-*` và `--tg-content-safe-area-inset-*`;
   phần tử ghim đáy dựa trên `viewportStableHeight`, không dựa trên `viewportHeight`.
3. **Điều hướng và nút gốc của Telegram:**
   - Cấu trúc **trang chính (hub) → trang con → trang chi tiết**, không có thanh tab dưới.
     Trang chính gồm phần "Hôm nay", vài lối tắt, và các mục dạng dòng có mũi tên `›`.
   - Màn con dùng BackButton, luôn ẩn ở trang chính. Không tự vẽ nút Quay lại/Đóng khi chạy
     trong Telegram (bỏ khỏi mã, không chỉ ẩn).
   - Hành động chính của trang chi tiết/form (đúng **một**, động từ + đối tượng) là **nút đáy tự
     vẽ** (chủ dự án quyết 19/10/2026, thay MainButton/SecondaryButton của Telegram vì Telegram vẽ
     nút gốc bằng phông hệ thống, không đổi được): phông Be Vietnam Pro, màu nút và màu chữ nút
     của palette, tối đa 2 nút (chính + phụ), ghim đáy theo `viewportStableHeight` và chừa
     `--tg-safe-area-inset-bottom` + `--tg-content-safe-area-inset-bottom`, nội dung trang chừa
     chỗ để không bị nút che. Nút rộng hết khung (hai nút chia đều) và ẩn khi ô nhập văn bản đang
     focus (chủ dự án quyết 30/10/2026 sau khi thử máy thật). Trang chính và trang danh sách tra
     cứu không có nút đáy; nút thêm đặt trong nội dung. Ngoại lệ: màn chọn để gửi (Căn hợp với
     khách, chế độ Chọn để gửi ở Quản lý căn) được có nút đáy, chỉ hiện khi đã chọn ít nhất một
     mục (chủ dự án duyệt 05/11/2026, P2).
     Ngoại lệ thứ hai: màn chấm cặp kho của Quản trị có 3 nút đáy Bỏ qua / Khác căn / Cùng căn
     (chủ dự án duyệt 21/11/2026, mẫu `ui/mock-admin-dash-2026-11-21/`); ba nút này không chia đều:
     Bỏ qua (nút phụ) hẹp hơn, Khác căn và Cùng căn rộng bằng nhau (chủ dự án giữ 21/11/2026).
   - SettingsButton phải qua `isVersionAtLeast`, thiếu thì có nút thay trong nội dung.
   - Không có thanh tab dưới hay nút nổi/FAB tự vẽ; ngoài nút đáy hành động chính ở trên thì
     không có thanh đáy nào khác. Ngoại lệ: trang công khai /m/ có nút nổi liên hệ (Khanh 10/12/2026).
   - Mọi hành động thường dùng đạt được trong **≤ 2 chạm** từ trang chính, đếm tới màn bắt đầu
     hành động (ví dụ Gọi: Quản lý căn → dòng căn → chi tiết có nút Gọi = 2 chạm), không đếm chạm
     thao tác trong chính màn đó (chủ dự án quyết 05/11/2026, P1); thêm màn mới thì cập nhật bản
     đồ trang trong `docs/design/`.
4. **Mọi tính năng Telegram mới** phải kiểm `isVersionAtLeast` và có đường lùi.
5. **Xác thực:** gửi `initData` qua header `X-Telegram-Init-Data`; máy chủ kiểm chữ ký và
   `auth_date`. Không dùng `tg_user_id`, không tin `initDataUnsafe` hay `start_param` để phân
   quyền — quyền sở hữu luôn kiểm ở máy chủ. `?demo=1` chỉ chạy khi máy chủ bật `WEBAPP_DEV=1`.
6. **Dữ liệu nghiệp vụ** (căn, khách, deal) không lưu ở CloudStorage/DeviceStorage; chỉ lưu
   tuỳ chọn giao diện (bộ lọc, tab cuối).
7. **Không nhúng mini app trong iframe** của tên miền khác (Bot API 10.2 chặn gọi khác origin).

### B. Mặc định (ý kiến có căn cứ trong tài liệu — muốn làm khác phải ghi lý do vào commit)
8. **Kiến trúc bốn tầng:**
   - `tokens.css` giữ màu, chữ, khoảng cách.
   - `api.js` là lớp gọi API duy nhất, không đụng DOM.
   - Lớp bọc nền tảng (Telegram / trình duyệt / native) là nơi duy nhất được đọc
     `window.Telegram` và `location`.
   - Lớp giao diện không gọi `fetch` trực tiếp.

   Trang mới không được tự viết hàm `apiUrl`/`fetch` riêng.
9. **Toàn màn hình trên điện thoại; máy tính/web chỉ expand, cửa sổ kéo được** (Khanh quyết 10/12/2026, sửa luật 18/10):
   `requestFullscreen` chỉ khi platform là ios/android/android_x và `isVersionAtLeast('8.0')`; mọi platform khác
   (tdesktop, macos, weba, webk, web, unigram...) và máy cũ chỉ `expand()`. Khung rộng chỉ theo cỡ khung thật (≥ 744px); nội dung luôn chừa
   `--tg-safe-area-inset-*` + `--tg-content-safe-area-inset-*` để không nằm dưới nút của Telegram.
10. **Rung (haptics):**
    - `selectionChanged` khi đổi tab hoặc đổi lựa chọn;
    - `impactOccurred` khi chạm nút;
    - `notificationOccurred` báo kết quả thành công/lỗi.

    Gom mọi lời gọi rung vào một chỗ; ngoài Telegram thì không làm gì.
11. **Không chặn chọn chữ toàn trang.** `user-select:none` chỉ đặt cho nút, tab, icon, để môi
    giới vẫn sao chép được số điện thoại và giá.
12. **Chống thao tác nhầm:**
    - Tắt vuốt-dọc-đóng-app trên mọi màn từ lúc khởi động khi `isVersionAtLeast('7.7')` (chủ dự án
      quyết 30/10/2026 sau khi thử máy thật, thay luật cũ "chỉ tắt lúc bottom sheet mở").
    - Bật xác nhận khi đóng app nếu form có thay đổi chưa lưu.
    - Thao tác không hoàn tác được thì hỏi lại bằng `showConfirm`.
13. **Mỗi màn mới phải có đủ bốn trạng thái:** đang tải, rỗng, lỗi mạng, hết phiên (401).
14. **Chia sẻ căn cho khách:** `savePreparedInlineMessage` (máy chủ) + `shareMessage` (app),
    đích là trang công khai `/s/<token>`.
15. **Ba phông tự lưu: Be Vietnam Pro cho chữ, Space Grotesk cho giá và số, JetBrains Mono cho số
    mono nhỏ** (woff2 + giấy phép OFL trong `v2/fonts/`), ảnh tự lưu, không nạp Google Fonts hay
    CDN nào ngoài `telegram-web-app.js`. Ngoại lệ: ảnh bản đồ Google Maps Static từ
    maps.googleapis.com (chủ dự án quyết 08/11/2026) — URL ký ở máy chủ, không tải về lưu.
    Và Google Maps JavaScript API cho ô ghim của khách thuê (chủ dự án quyết 08/12/2026) và tab bản đồ trang /m/
    (chủ dự án quyết 10/12/2026), chung bộ đếm lượt ở máy chủ, quá 9.000/tháng thì rơi về ảnh tĩnh.
16. **Mỗi trang có đường dẫn URL** (`/v2/...`) và, nếu mở trực tiếp được, một mã `startapp`
    ngắn chỉ gồm chữ thường, số, gạch dưới. Router không đọc `window.Telegram`/`location` ngoài
    lớp bọc nền tảng. `start_param` chỉ để chọn màn mở; quyền kiểm ở máy chủ.

### C. Chưa có nguồn — phải thử trên máy thật trước khi dựa vào
- Công thức cộng safe-area với content-safe-area (iPhone có tai thỏ).
- Hành vi bàn phím che ô nhập trên iOS / Android / Desktop.
- `tel:` trong WebView của Telegram.
- Giới hạn độ dài của `startapp`.
- Thời hạn của PreparedInlineMessage.
- Cử chỉ vuốt cạnh để quay lại và hành vi BackButton trên iOS / Android / Desktop.
- Telegram có cấp `initData` mới khi mở lại app hay không (ảnh hưởng màn hết phiên 401).

### Cổng kiểm khi nộp một màn giao diện
- Đổi Telegram sang sáng rồi tối: app theo scheme với palette cố định, thanh đầu/đáy khớp. Thử thêm
  một theme có màu nút khác xanh: app không đổi màu.
- Tìm `#[0-9a-fA-F]{3,6}` trong tệp giao diện: không có kết quả nào ngoài `tokens.css`.
- Tìm `window.Telegram`, `location.search`, `fetch(`: chỉ có trong lớp bọc nền tảng và `api.js`.
- Chụp ảnh khổ 390px cả bốn trạng thái, đặt cạnh `UI/Main.dc.html`.
- Mở trong Telegram thật (ít nhất một máy iOS hoặc Android) trước khi báo xong.
- Cập nhật bản đồ trang; đếm chạm từ trang chính tới màn bắt đầu mọi hành động thường dùng: không cái nào > 2.
- Không còn thanh tab dưới hay nút nổi tự vẽ trong tệp giao diện; nút đáy hành động chính
  không bị bàn phím che và không che nội dung cuối trang (chụp 390px có bàn phím mở).
- Ảnh 390px khung đầu tiên của mỗi màn: thấy được câu trả lời cho câu hỏi chính của màn mà
  không cuộn; màu ngoài theme chỉ thuộc bộ trạng thái hoặc bộ 6 màu nhấn.

## Quy trình sửa code → bản thử VPS (chủ dự án quyết 15/11/2026) — mọi phiên làm theo, không cần hỏi lại
1. **Sửa ở Windows trong worktree + nhánh riêng**, không sửa thẳng main. Chạy test theo mục "Chạy test" dưới đây
   (không chạy cả bộ mỗi lần sửa, không chạy test trên VPS chung Radar).
2. **Gộp vào main, push GitHub**, rồi xoá ngay worktree + nhánh tạm (không để rác).
3. **Bot Windows** (còn chạy song song tới khi chuyển hẳn VPS): `git pull --ff-only` ở `D:\TrueNest\TrueNestAssistant`
   rồi `.\run-bots.ps1` (luật deploy sau mỗi commit, không hỏi; phiên Claude không gọi thẳng `.\start-all.ps1`, xem mục «Vận hành»).
4. **Bản thử VPS: một lệnh** `.\deploy\vps\deploy-staging.ps1` (mặc định commit mới nhất của origin/main;
   hoặc truyền hash). Lệnh tự chép code sang VPS, cài lại `deploy.sh` nếu repo đổi, deploy, rồi in 4 dịch vụ,
   health, số dòng lỗi CHỈ trong log ghi thêm sau deploy. Thoát khác 0 = có vấn đề, đọc các dòng in ra.
   Lùi bản: chạy lại với hash cũ (VPS giữ 5 bản). Chi tiết: `deploy/vps/README.md` mục "Deploy bản thử".
5. **Khanh thử** trên @truenest_assistant_stagingbot (môi giới) và @truenest_sale_stagingbot (khách).
- **Rác VPS không được phình:** chạy test trên VPS thì script tự dọn cây chép + /tmp khi xong; bảng dung lượng
  in sau mỗi deploy, có CANH BAO thì báo Khanh. Lưới an toàn: `truenest-disk-guard.timer` 04:15 mỗi đêm
  (`deploy/vps/README.md` mục "Rác trên VPS").
- **Không bao giờ sửa code trực tiếp trên VPS.** GitHub main là bản chuẩn; VPS chỉ nhận từ đó.
  Chỉ cấu hình/bí mật (`/etc/truenest/*.env`) và dữ liệu (DB, log) sống riêng trên VPS.
- Bản thật (prod) dùng cùng `deploy.sh` đích `prod`, chỉ commit Khanh đã duyệt trên bản thử; chưa cắt chuyển.

## Chạy test (chủ dự án quyết 15/11/2026) — mọi phiên làm theo
Số đo 15/11 (`.coord/test-timing-2026-11-15/`): cả bộ ~8,5 giờ một luồng; 30 test chậm nhất chiếm 28%;
test trình duyệt ≤26%. Chạy cả bộ mỗi lần sửa làm mất cả buổi, nên chia tầng:
1. **Mỗi lần sửa:** test của chính lượt + **tầng nhanh** (57 tệp, ~1.180 test, ~3,5 phút):
   `python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ })`.
2. **Trước khi gộp mà sửa tệp dùng chung** (db.py, server.py, api2.js, ui2.js, conftest...): thêm
   `python -m pytest tests --ignore=tests/acceptance -n 4` (~7 phút).
3. **Cả bộ chạy đêm trên Windows, 2–3 luồng**, trong worktree riêng (không đụng `D:\TrueNest\TrueNestAssistant`);
   sáng đọc tóm tắt, đỏ thì sửa trong ngày. Không ai phải ngồi chờ cả bộ trước khi gộp.
- Test mới mà chạy > 30 giây thì phải chia nhỏ hoặc đánh dấu để chỉ chạy đêm.

## Vận hành
- Khởi động/restart từ phiên Claude: `.\run-bots.ps1`. Script gọi Scheduled Task `TrueNest-run` (đăng ký một lần bằng
  `deploy\windows\register-run-task.ps1`), task chạy `start-all.ps1` ngoài Claude, rồi in PID, giờ khởi động, tiến
  trình cha của các pythonw mới; thoát khác 0 = có vấn đề. Lý do: tiến trình mở thẳng từ phiên Claude nằm trong job
  object của Claude desktop, Claude tự cập nhật là giết luôn bot (05/12/2026 01:20 Calgary mất cả 3).
- `.\start-all.ps1` chạy tay vẫn được (người gõ trong PowerShell riêng, hoặc cứu nhanh khi `run-bots.ps1` hỏng).
  Script tự tắt bản cũ; luôn chỉ có 1 bot + 1 renter bot + 1 webapp.
- Không chạy thẳng `python bot.py` song song với bản đang chạy (bot có khoá, bản thứ hai sẽ tự thoát).
