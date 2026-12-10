# Đặc tả WIDE-SHELL lượt 1 — mini app môi giới v3 ở màn lớn (07/12/2026)

Nguồn quyết định:
- Khanh 07/12: bản chỉ-CSS bị loại («như mobile phóng to»); Telegram máy tính mở mini app TO; Khanh DUYỆT hướng
  mẫu `ui/wide-2026-12-07/mock-that/anh/01–06` (khung mẫu `mock-that/shell.css`, `m1–m3*.html`).
- Điều phối 07/12: lượt 1 CHỈ phía môi giới; không sửa `pages-r3-*`, `renter3.*`, `pages-schedule3.js`;
  giữ hành vi router TGFIX 33a394dc (so cả chuỗi truy vấn); khung phải tự nhận trang mới (phiên «Căn tài trợ»
  đang thêm màn nạp credit, số dư ở Hồ sơ, mục Quản trị).
- CLAUDE.md: luật A (token màu, vùng an toàn, BackButton, nút đáy tự vẽ, ≤ 2 chạm, bốn trạng thái), B8 (bốn tầng),
  B16 (router không đọc `window.Telegram`/`location` ngoài lớp bọc nền tảng).

## 0. Bất biến (vi phạm = trượt cả lượt)
- **Khổ < 900px (từ §15: < 744px) không đổi một điểm ảnh** so với commit gốc 0e0bb488 (44 màn môi giới × sáng/tối, 390×844, cả trang).
- **Màn khách không đổi ở mọi khổ**: đường khách (`RENTER_PATHS` index.html:166, `/me`, `/offers`… ) không có khung màn lớn.
- Không màu ngoài `tokens.css`; không mã hex trong tệp giao diện; `window.Telegram`/`location`/`matchMedia` chỉ trong `v2/platform.js`.
- Không thêm thanh tab dưới hay nút nổi.

## 1. Khi nào bật «màn lớn»
- Lớp nền tảng thêm `PF.isWide()` = `matchMedia('(min-width: 744px)').matches` (900px tới §15) và `PF.onWideChange(cb)` (nghe sự kiện `change`).
  Đây là chỗ DUY NHẤT đọc khổ màn. Không dùng `PF.isDesktop()` (Telegram máy tính trả true cả khi cửa sổ hẹp).
- Router bật khung khi: `PF.isWide()` VÀ không ở chế độ khách (đường không khớp `RENTER_PAGES` router.js:16 / `renterMode`)
  VÀ không ở nhóm đường «cổng» không có menu: `/welcome`, `/terms`, `/groupgate`, `/accountblocked`, `/trial`,
  chế độ ops. (ADMINWIDE 07/12: `/admin*` ĐÃ vào khung, với menu cấp hai riêng, xem `v3-page-map-2026-11-23.md` mục «Quản trị ở màn lớn».) Ở các đường đó giữ nguyên bố cục hiện tại.
- Khi khung bật: `<html data-shell="wide">`; tắt: bỏ thuộc tính. Đổi khổ khi đang chạy (xoay iPad, kéo cửa sổ) thì bật/tắt
  ngay, KHÔNG dựng lại các `.view` (giữ cuộn, giữ dữ liệu đã nhập).

## 2. Cấu trúc DOM khi khung bật
```
main#app.app
  aside.dk-rail            ← vẽ bởi v3/shell3.js (tệp MỚI, chỉ môi giới, nằm trong BROKER_ONLY)
  section.view [data-pane="list"]    ← mục ngăn xếp làm «danh sách» (xem §3), có thể không có
  section.view [data-pane="detail"]  ← mục trên cùng
  div.dk-empty [data-pane="detail"]  ← chỗ trống khi danh sách đứng một mình (§3.3)
```
- `.view` vẫn do router tạo như cũ (router.js:58-70); router chỉ gắn thêm `data-pane` và quyết định ẩn/hiện.
- `#app` ở khung rộng là lưới: `rail | list | detail` (1440: 240px · 400px · phần còn lại) hoặc `rail | main` khi không có
  danh sách. 900–1199px: rail 88px, biểu tượng có chữ nhỏ bên dưới (ẩn khối Hôm nay), danh sách 372px (đổi ở §14).
- Mỗi `.view` cuộn riêng (`overflow:auto`, cao bằng `viewportStableHeight`), đầu trang `tn-page-header` dính trên cùng của ô.

## 3. Luật chia ô (CHUNG cho mọi trang, không khai từng trang)
### 3.1 Trang «gốc mục»
Một mục ngăn xếp là **gốc mục** khi route khớp của nó KHÔNG có tham số `:xxx` (ví dụ `/listings`, `/clients`,
`/viewings`, `/deals`, `/shares`, `/canxem`, `/xbroker`, `/support`, `/tools/templates`, `/profile`, `/settings`…).
### 3.2 Chọn ô
Gọi T là mục trên cùng. Tìm L = mục SÂU NHẤT bên dưới T trong ngăn xếp sao cho L là gốc mục và `T.path` bắt đầu bằng
`L.path + '/'`.
- Có L → L hiện ở ô `list`, T ở ô `detail`, mọi mục khác ẩn (`hidden` như hiện nay).
- Không có L → T chiếm cả vùng chính (`data-pane="main"`), mọi mục khác ẩn.
Ví dụ: `/listings` → `/listings/12` (chia ô); `/listings/12` → `/listings/12/edit` (ô list vẫn `/listings`, ô detail là form);
`/clients/5` → `/clients/5/matches` (list `/clients`); `/dashboard` (main); `/profile/credit` (trang mới của phiên tài trợ):
nếu vào từ `/profile` thì chia ô list `/profile` | detail `/profile/credit` mà không cần sửa trang nào.
### 3.3 Danh sách đứng một mình
T là gốc mục và route của T có một route con dạng `T.path + '/:xxx'` (ví dụ `/listings` có `/listings/:id`) → T ở ô `list`,
ô `detail` hiện `.dk-empty`: biểu tượng + câu «Chọn một mục trong danh sách để xem chi tiết.» Gốc mục không có route con
`/:xxx` (ví dụ `/dashboard`, `/settings`) → chiếm cả vùng chính.
### 3.4 Điều hướng từ ô danh sách
Khi `App.go(p)` được gọi do bấm trong ô `list` (sự kiện xuất phát trong `.view[data-pane=list]`) và đang có ô `detail`:
bỏ (drop) mọi mục phía trên L rồi mở p; lịch sử dùng `PF.replace` cho mục detail cũ (Back từ chi tiết mới về thẳng danh sách,
không qua chi tiết trước). Bấm lại đúng dòng đang mở: không làm gì (giữ luật `queryKey` của TGFIX: cùng path + cùng
chuỗi truy vấn = không mở lại).
### 3.5 Menu trái
- Bấm mục menu = vào gốc mục đó với ngăn xếp mới: drop toàn bộ, mount gốc, `PF.replace` (không chồng lịch sử).
- Mục đang ở (gốc mục của ô list hoặc main) tô nền `var(--c-accent-soft)`, chữ đậm 600.

## 4. Menu trái (`v3/shell3.js`)
- Danh sách mục lấy từ MỘT nguồn chung: tách `navRows` của `pages-hub.js:101-113` thành hàm dữ liệu
  `TrueNestV3Nav.items(today, profile)` trả mảng `{to, icon, label, val, admin?}`; hub và rail cùng dùng
  (hub điện thoại giữ y nguyên hiển thị). **Trang mới muốn có mục menu chỉ thêm một phần tử vào mảng này.**
- Tên phần tử (test dựa vào): mỗi mục là `a.dk-rail__item[data-go="<to>"]` (vẫn đi qua bộ bắt `[data-go]` chung của router,
  router.js:451-478), chữ trong `.dk-rail__label`, mục đang ở có `aria-current="page"`. Khối menu của hub bọc trong
  phần tử có thuộc tính `data-nav`.
- Rail gồm: thương hiệu (ô chữ T + «TrueNest» + tên môi giới), các mục menu (biểu tượng + chữ + giá trị phải),
  khối Hôm nay ở đáy (dùng lại `todayBlock`, tối đa 3 dòng, dòng một hàng cắt `…`).
- Dữ liệu: `API.today()` + `API.profile()` như hub; làm mới khi `UI.reloadStale` chạy; lỗi mạng thì rail vẫn hiện mục menu
  (không số), không chặn trang.
- Trang `/` khi khung bật: hub vẫn vẽ ở vùng chính nhưng ẩn khối `[data-nav]` (đã ở rail).

## 5. Nút hành động chính
- Router vẫn lấy `buttons()` như cũ (router.js:178-185). Khi khung bật, `paintFallback` gắn `.actionbar[data-chrome]` vào
  CUỐI `tn-page-header` của view trên cùng (không gắn cuối view), CSS đặt `position:static`, các nút rộng theo chữ, cao 40px,
  thứ tự trái→phải: phụ, chính. View không thêm `view--has-actionbar` padding đáy.
- Ở khổ < 900 giữ nguyên thanh đáy (bất biến §0). Luật ẩn khi bàn phím mở (router.js:149-171) chỉ áp dụng khổ < 900.
- Ô `list` không bao giờ có nút (nút của trang danh sách — ví dụ chế độ chọn «Tiếp (n)» — chỉ hiện khi danh sách là T).

## 6. BackButton và quay lại
- Khi khung bật, BackButton Telegram ẩn khi T là gốc mục và ngăn xếp chỉ còn mục đó (menu trái thay vai trò quay lại);
  ngược lại hiện như cũ. Back từ ô detail = đóng chi tiết (về danh sách + `.dk-empty`).
- Vuốt cạnh trái (router.js:249-331) tắt khi khung bật.
- `paintFallback` không vẽ `.crumb` «Trang trước» khi khung bật (rail + Back đủ).

## 7. CSS
- Tệp MỚI `v3/shell3.css`, nạp sau `wide3.css` trong `v3/index.html`. Mọi luật bắt đầu bằng `html[data-shell="wide"]`
  (nên không thể chạm khổ < 900 hay màn khách). Chỉ dùng biến token.
- `wide3.css`: XOÁ toàn bộ phần mini app môi giới (mọi luật không thuộc khối `.r3`), GIỮ khối khách `.r3` (lượt 2 sẽ thay).
  `wide-m.css`, `wide-share.css` và 2 dòng `<link>` của `/m/` `/s/` giữ nguyên.
- Chi tiết căn ở ô detail (Khanh sửa 07/12, mẫu `ui/wide-2026-12-07/mock-that/anh-r2/m1-quan-ly-can-1440-sang.png` + `-1024-sang.png`,
  CSS `mock-that/shell.css` mục «Chi tiết căn ở khổ rộng»): ≥ 1200 lưới 2 cột 1,15fr | 1fr; cột trái = ảnh tỉ lệ 4:3
  (hàng 1–3) + lưới thông số `.tn-facts` NGAY DƯỚI ảnh (hàng 4–5); cột phải = giá `.tn-dh` (1), chủ nhà `.v3-who` (2),
  liên hệ `.tn-detail-contact` (3), việc `.tn-detail-work` (4–5); phần sau (Hoạt động, Tiện ích…) trải cả hai cột.
  900–1199 một cột, ảnh cao cố định 260px (object-fit cover) để giá + chủ nhà + thông số lên khung đầu. Chi tiết khách: hai cột cân như mẫu 02. Dashboard: 4 ô một hàng,
  phần sau 2 cột như mẫu 03.

## 8. Tệp được sửa (Codex chỉ sửa các tệp này)
- `webapp/static/v2/platform.js` (isWide/onWideChange), `webapp/static/v2/router.js` (pane, §3, §5, §6),
  `webapp/static/v2/app2.css` CHỈ nếu bắt buộc (ưu tiên shell3.css),
- `webapp/static/v3/index.html` (nạp shell3.js + shell3.css, thêm shell3.js vào BROKER_ONLY),
- MỚI `webapp/static/v3/shell3.js`, `webapp/static/v3/shell3.css`,
- `webapp/static/v3/pages-hub.js` (tách `TrueNestV3Nav.items`), `webapp/static/v3/wide3.css` (xoá phần môi giới),
- `docs/design/v3-page-map-2026-11-23.md` (thêm mục «Màn lớn» + đếm chạm).
Không sửa: `pages-r3-*`, `renter3.*`, `pages-schedule3.js`, mọi tệp `v2/pages-*`, `share.py`, `broker_page.py`, `static/m/*`,
mọi test có sẵn, `tests/test_wide_shell_07_12.py` (test chấp nhận do Opus viết).

## 9. Chạm (≤ 2 từ trang chính, màn lớn)
- Gọi chủ nhà: menu Quản lý căn (1) → dòng căn (2) → nút gọi ở ô detail.
- Gửi căn cho khách: Quản lý căn (1) → dòng (2) → «Gửi khách» ở đầu ô detail.
- Xem khách + đặt lịch: Quản lý khách (1) → dòng khách (2) → «Đặt lịch xem».
- Dashboard: 1 chạm. Lịch xem: 1 chạm.

## 10. Bốn trạng thái
Rail và `.dk-empty` có: đang tải (khung xương rail), rỗng (`.dk-empty`), lỗi mạng (rail vẫn hiện mục, không số),
hết phiên 401 (giữ màn 401 hiện có của trang, rail ẩn). Trang trong ô giữ bốn trạng thái của chính nó.

## 11. Cổng kiểm (test chấp nhận: `tests/test_wide_shell_07_12.py`, ảnh: `ui/wide-2026-12-07/shoot.py`)
1. 390 so pixel từng cặp với máy chủ chạy commit gốc 0e0bb488 (chụp liền nhau, cả trang): 0 khác ở 88 ảnh.
   Lệnh: `python ui/wide-2026-12-07/shoot.py --out .coord/wide-0712/pix390 --widths 390 --schemes light,dark --only 0,1,2,3,4 --base-commit 0e0bb488 --port 8096`
   (dòng cuối phải là «khác pixel: 0»). Đã thử đột biến: thêm 1px vào `.v3-lr` thì bộ so báo khác.
2. Test trình duyệt 1024/1440 (danh sách tên test trong tệp test).
3. Tầng nhanh, `tests/test_v3_*`, `tests --ignore=tests/acceptance -n 4` xanh; cổng grep CLAUDE.md sạch.
4. Ảnh 1024 + 1440 sáng/tối các màn chính + bốn trạng thái → Khanh duyệt.

## 12. Bổ sung 07/12 tối (rà 88 ảnh 1440/1024 + Khanh quyết) — THAY các chỗ mâu thuẫn ở §3, §6, §10
Ảnh rà: `.coord/wide-0712/audit/`. Lỗi thấy: mở thẳng chi tiết thì chiếm cả vùng chính (ảnh căn 1170×820, giá dưới nếp
cuộn); ô phải trống «Chọn một mục» như điện thoại lọt giữa khung to; form/cài đặt trải 1170px; tiêu đề ô chi tiết ghi
«TrueNest»; lưới/thẻ ảnh chật trong ô danh sách 400px; trang chính/lịch xem 1440 còn khung xương lúc chụp.
1. **Tự dựng danh sách cha** (thay §3.2 «Không có L»): T có tham số và tồn tại route gốc mục P = tiền tố dài nhất của
   `T.path` không có tham số (ví dụ `/listings` cho `/listings/12`, `/clients` cho `/clients/5/edit`) mà ngăn xếp chưa có
   → router mount P BÊN DƯỚI T (không thêm lịch sử, không đổi URL) rồi chia ô như §3.2. Áp cho mở thẳng URL/startapp
   và mọi đường vào. Chỉ khi không có P mới chiếm cả vùng chính.
2. **Tự mở dòng đầu** (Khanh chọn 07/12, thay §3.3 `.dk-empty`): danh sách đứng một mình ở khung rộng → sau khi trang
   danh sách vẽ xong, router mở phần tử `[data-go]` ĐẦU TIÊN trong ô list có đích khớp route con `L.path + '/:xxx'`,
   bằng replace (URL đổi sang chi tiết, không thêm lịch sử). Danh sách rỗng (không có phần tử như thế) → `.dk-empty`
   như cũ. Không tự mở lại khi người dùng vừa đóng chi tiết bằng Back (§12.3 khiến việc này không xảy ra) và không bao
   giờ tự mở ở khổ < 900.
3. **BackButton khung rộng** (thay §6): ẩn khi ngăn xếp chỉ còn L + một chi tiết con trực tiếp `L.path/:xxx` (trạng thái
   mặc định), hoặc chỉ còn gốc mục; hiện khi sâu hơn (ví dụ `/listings/12/edit`), Back về mục ngay dưới.
4. **Độ rộng nội dung**: ô `main` và ô `detail` giới hạn nội dung `max-width: 880px` (căn trái theo lề ô 24px);
   ngoại lệ chi tiết căn (§7) và Dashboard 1120px. Form, cài đặt, hồ sơ, lệnh, hỗ trợ đều theo 880px. Nút trong nội dung
   (ví dụ «Lấy mã liên kết», «Xem như khách») không trải quá 360px.
5. **Tiêu đề ô**: `tn-page-header` của ô detail/main hiện tiêu đề route của chính view đó (như điện thoại), không phải
   tên app.
6. **Ô danh sách rộng hơn cho lưới/thẻ ảnh**: khi kiểu danh sách là `luoi` hoặc `anh`, ô list rộng 560px ở ≥ 1200
   (900–1199 giữ 388px và `luoi` về 1 cột). Kiểu `chat`/`dense` giữ 400/388px.
7. **Dashboard 900–1199**: 4 ô số liệu về lưới 2×2 (nhãn không xuống quá 2 dòng).
8. **Trang chính 1440 không kẹt khung xương**: rail và hub gọi `API.today()`/`API.profile()` dùng chung một lời gọi
   (không gọi đôi); test chờ tối đa 5 giây phải hết `[aria-label="Đang tải"]` trong ô main.

## 13. Bổ sung sau vòng ảnh r4 (Khanh: «Sửa đi», 07/12)

1. **Dashboard ở ≥1200** dùng cột rộng tới 1120px. Luật 880px của §12.4 không áp cho Dashboard. Ở 900–1199 giữ lưới 2×2.
2. **Hai cột chi tiết căn tính theo bề rộng ô chi tiết**, không theo cửa sổ: dùng container query trên ô chi tiết.
   - Ô từ 760px trở lên: hai cột như §7.
   - Ô hẹp hơn: một cột, ảnh cao 260px, khối giá nằm dưới ảnh.
   - Ví dụ: kiểu `luoi` ở 1440 làm ô chi tiết còn khoảng 640px, nên chi tiết chuyển sang một cột.
3. **Dòng đang mở được đánh dấu.**
   - Trong ô danh sách, dòng `[data-go]` có đường dẫn (bỏ query) trùng `data-path` của ô chi tiết mang `aria-current="true"`, nền là token chọn (cùng màu nền mục đang chọn của rail).
   - Chỉ một dòng được đánh dấu. Đổi chi tiết thì dấu chuyển theo, đóng chi tiết thì bỏ dấu.
   - Khung tự làm việc này, trang không phải sửa.
4. **Tiêu đề không lặp.**
   - Đầu ô danh sách của một gốc mục ghi đúng nhãn của mục đó trên rail («Quản lý căn», «Quản lý khách»…).
   - Đầu ô chi tiết ghi «Chi tiết» + tên mục viết thường chữ đầu, ví dụ «Chi tiết căn», «Chi tiết khách»; nếu route có tiêu đề riêng khác «TrueNest» thì dùng tiêu đề đó.
   - Khi khung wide bật, `h1`/`h2` trong view có chữ trùng đầu ô thì bị ẩn (chỉ CSS/thuộc tính dưới `html[data-shell="wide"]`; 390px không đổi).
5. **Nút của trang đi lên đầu ô.**
   - Trang chi tiết nào có cụm nút hành động trong thân thì gắn thuộc tính `data-head-actions` cho khối đó.
   - Khi khung wide bật, khung chuyển khối đó vào `.tn-page-header` của view. Thu nhỏ dưới ngưỡng khung (744px, §15) thì trả khối về đúng chỗ cũ trong thân.
   - Lượt này áp cho chi tiết buổi xem (`pages-viewings.js`, khối `.v3-vw__act`). Thuộc tính không đổi gì ở 390px.

## 14. Sửa sau khi Khanh thử máy thật (07/12, main 5bf6a0ac)
Khanh báo: «cắt 2 nút menu của telegram. Thanh navigation bar ko có chữ đọc ko biết là gì. Dàn trang bị dồn bên trái».
1. **Vùng an toàn trên**: `#app` ở khung rộng chừa `--safe-top` (= thanh trạng thái + hàng nút gốc Close/⋯ của Telegram,
   luật A.2) và `--safe-left/right`; rail và các ô cao 100% phần còn lại, không tự lấy chiều cao khung nhìn.
   Ngoài chế độ toàn màn hình các biến này bằng 0 nên Telegram máy tính dạng cửa sổ không đổi.
2. **Rail 900–1199px có chữ**: rộng 88px, mỗi mục là biểu tượng + nhãn 11px bên dưới (cho xuống 2 dòng, ví dụ «Quản lý
   khách»); danh sách 372px. ≥1200px giữ rail 240px như cũ.
3. **Không dồn trái**: nội dung ô một cột (Cài đặt, Hồ sơ…) tối đa 880px **căn giữa** ô; chi tiết tối đa 1000px căn giữa;
   tiêu đề đầu ô chính thẳng mép trái nội dung (Dashboard thẳng mép khối 1120px).
Test: `test_shell_clears_telegram_top_buttons`, `test_rail_narrows_at_1024_keeps_labels_and_expands_at_1440`,
`test_single_pane_content_centered_at_1440` (cả ba đỏ trên 5bf6a0ac, xanh sau sửa).

## 15. iPad dọc 744–899px: menu ở thanh đáy (Khanh duyệt 07/12, mẫu `wide-fix-1207/mau-ipad-doc-thanh-duoi`)
- Ngưỡng khung màn lớn hạ từ 900px xuống **744px** (`platform.js` `isWide`). Dưới 744 giữ nguyên giao diện điện thoại;
  390px không đổi từng điểm ảnh.
- 744–899px: rail chuyển thành **thanh đáy** rộng hết khung, 6 mục biểu tượng + nhãn chữ, chừa `--safe-bottom`.
  Đây là ngoại lệ của luật A.3 «không thanh tab dưới», chỉ cho khổ iPad dọc trong khung màn lớn.
- Phía trên thanh: danh sách **340px** + chi tiết phần còn lại (hoặc một ô chính).
- Nút hành động chính nằm ở đầu ô như khổ ngang, không chồng thanh đáy. Ô nhập đang focus thì thanh đáy ẩn.
- ≥900px giữ như §12–§14 (rail trái; 900–1199 rail 88px có chữ).
Test: `test_portrait_ipad_has_bottom_menu_and_list_detail[744,820]`, `test_portrait_bottom_menu_hides_while_typing`,
`test_portrait_rail_back_to_side_at_1024`, `test_no_shell_below_744[390,743]`.


> DESKWIN 10/12/2026: Telegram may tinh/web khong con tu phong toan man hinh (chi expand, cua so keo duoc); khung rong chi bat khi khung that >= 744px va tu bat/tat khi keo qua moc. Toan man hinh chi tren dien thoai.
