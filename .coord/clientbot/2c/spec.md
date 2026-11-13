# 2C — Trang chính khách thuê /v2/me, Riêng tư & hồ sơ, Lịch sử căn đã xem, màn Đề xuất mới (đặc tả 06/11/2026)

Quyết định: chủ dự án 06/11/2026 (memory project-2c-renter-hub-decisions-06-11, gồm phần duyệt mẫu
UI/mock-2c-renter-2026-11-06/). Quyết định cũ vẫn áp: COMPARE 31/10 (So sánh, x/5, tên căn), CB3 1/11, CONTACTLOG 3/11
(tên môi giới khách thấy = renter_offers.public_broker_name), S5/S12 4-5/11 (huỷ lịch đã chốt thì môi giới mất số ngay; đã
xem thì giữ tới khi nhu cầu đóng/hết hạn; /kept chỉ có hàng khi nhu cầu đã kết thúc), KHO 5/11.
Luật chung: CLAUDE.md repo (A.3 không tab dưới, hub → con → chi tiết, BackButton, ≤ 2 chạm; A.5 quyền ở máy chủ; B.8 bốn
tầng; B.13 bốn trạng thái; B.16 URL + startapp), D:\TrueNest\codex_rules.md (R1–R26, đặc biệt R2, R21, R24, R25),
bot = web một hàm chung (memory feedback-bot-web-parity), tiếng Anh là bản chuẩn câu chữ, đủ vi/en/ru/zh/ko.
Mốc: main 9b63a87. Test chấp nhận: tests/acceptance/c2/ (nhánh c2spec, commit 110195a + 962216e + 7aae47f) — Codex không sửa (R21).
Chạy trên main (sau vòng soát G12, 7aae47f): 84 test, 81 đỏ, 3 xanh (hai test giữ hành vi: khớp nhất trước; nút đáy chỉ hiện sau shortlist; cộng tự kiểm bộ quét màu).
Route mới chưa có thì máy chủ trả 401 (đường /api lạ rơi về kiểm quyền môi giới), nên phần lớn test API đỏ ở 401;
test_the_hub_needs_a_session có bước kiểm đối chứng 200 trước để khỏi xanh giả.

## 1. API gộp trạng thái: GET /api/renter/me

- Route mới trong webapp/server.py: Route("GET", "/api/renter/me", ..., role="renter"). Không có id trong đường dẫn.
  Danh tính = Telegram ID đã kiểm chữ ký bằng RENTER_BOT_TOKEN (server._auth role renter). Không session → 401.
- Lớp vỏ webapp/api_renter.py get_me(tg_id, now) chỉ gọi hàm miền renter_hub.hub_state(tg_id, now) và trả JSON.
- Module miền mới renter_hub.py (không import telegram, không import webapp HTTP; R24):
  - current_request(tg_id, now): yêu cầu mới nhất (created_at, rồi rowid) của khách có status open/proposed/chosen.
    Không có → yêu cầu đã kết thúc (closed/expired) mới nhất có ended_at trong 30 ngày (MY_DAYS của renter_kept).
    Không có nữa → None. (Đã quyết 06/11 mục 1, 2.)
  - doors(request, now) → {"edit", "offers", "contacts", "debrief", "home"} (bool; "home" theo Đã quyết 3). Đây là luật DUY NHẤT cho "nút/dòng nào
    hiện". Điều kiện phải in y hệt feat_renter._open_view trên main: edit = status không thuộc chosen/closed/expired;
    offers = status không thuộc closed/expired; contacts = availability_sent_at có giá trị và status không thuộc
    closed/expired; debrief = renter_debrief.has_due(tg_id, request_id, now).
  - hub_state(tg_id, now) → dict theo hợp đồng dưới.
- feat_renter._open_view (và chỗ gọi on_my) đổi sang đọc renter_hub.doors; đầu ra bot phải giống từng byte main (R25).
  Tham số debrief= hiện có giữ nguyên chữ ký, chỉ lấy giá trị từ doors.
- Hợp đồng (tests/acceptance/c2/c2_harness.py đầu tệp ghi y hệt):
  - 200 {"lang", "texts", "request", "today", "rows", "privacy"}.
  - Không có yêu cầu: request null, today [], rows [], privacy null (vẫn 200, có lang + texts theo ngôn ngữ Telegram,
    mặc định en).
  - request = {"id", "status", "ended", "summary"}; summary = dòng tóm tắt yêu cầu (dùng hàm tóm tắt sẵn có của
    renter_stock._summary hoặc renter_rules, không viết hàm mới trùng; R15).
  - lang = request.language (trang khách theo ngôn ngữ yêu cầu).
- today: tối đa 3 mục, thứ tự ưu tiên cố định, mỗi mục {"kind", "path", "title", "sub"}:
  1. viewing — có lịch đã chốt (renter_contact_intents.status='booked', slot_at > now). Một mục cho ngày gần nhất
     (ngày theo giờ Việt Nam, db.vntime), sub ghi số căn ngày đó + giờ; path /schedule/<rid>.
  2. debrief — doors.debrief; path /debrief/<rid>.
  3. keep — renter_kept.ask_due(conn, request); path /kept/<rid>.
  4. new_offers — số căn mới > 0; path /offers/<rid>.
  5. kho — renter_stock.has_stock(request) và yêu cầu chưa có căn đề xuất còn sống; path /kho/<rid>.
- rows: thứ tự offers, schedule, request, kho, privacy; mỗi dòng {"kind", "path", "count", "new", "sub"}.
  - offers: hiện khi doors.offers; count = số căn còn sống chưa Bỏ qua (cùng tập summary.homes của trang Đề xuất trừ
    căn đã bỏ qua); new = số căn còn sống, chưa bỏ qua, có proposal created_at > lần mở Đề xuất gần nhất.
  - schedule: hiện khi doors.offers; count = số lịch đã chốt chưa tới giờ.
  - request: luôn hiện khi có yêu cầu; sub = trạng thái (Đang tìm / Đã đóng / Hết hạn); path /request/<rid>.
  - kho: CHỈ hiện khi renter_stock.has_stock(request) đúng (cùng hàm tin 2 giờ dùng); count =
    len(renter_stock.stock_units(request)) — phải bằng số items của GET /api/renter/stock/<rid>.
  - privacy: luôn hiện khi có yêu cầu; path /me/privacy.
- "Lần mở Đề xuất": bảng mới renter_page_seen(request_id TEXT, page TEXT, seen_at REAL, PRIMARY KEY(request_id, page)),
  migrate trong db/renter.py. GET /api/renter/offers/<rid> (chủ sở hữu, 200) ghi page='offers', seen_at=now qua hàm miền
  renter_hub.mark_seen. GET /api/renter/me không ghi gì.
- privacy = {"contacts": {"open", "path", "count"}, "kept": {"path", "count"}, "history": {"path", "count"}, "note"}.
  - contacts.open = doors.contacts; path /contacts/<rid> khi open, ngược lại null; count = số môi giới đã mở liên hệ
    (renter_schedule.contacts_page items có released_at) — gọi contacts_page, không viết lại truy vấn.
  - kept.path /kept/<rid>; count = len(renter_kept.page(...)["homes"]) (0 khi yêu cầu còn mở, đúng S12).
  - history.path /history/<rid>; count = số căn của GET history.
  - note = renter_text.get("contacts_hint", lang) — câu S5 đang dùng ở trang Ai giữ số (renter_text.py dòng ~752-795).
    KHÔNG dùng câu "Huỷ lịch hẹn không thu hồi liên hệ đã mở" của mẫu (chủ dự án: sai).
- Kiểm chủ: mọi dữ liệu theo tg_id đã xác thực; không có id do client gửi. Người khác không bao giờ thấy yêu cầu của khách.

## 2. Trang /v2/me (trang chính khách)

- Tệp mới webapp/static/v2/pages-me.js (route /me, /me/privacy, /history/:id) và webapp/static/v2/me.css; index.html nạp
  hai tệp. Gọi API qua api2.js (thêm renterMe(), renterHistory(id)); không fetch trực tiếp (B.8).
- startapp: "me" → /me, "mp" → /me/privacy (router.fromStartParam). Mã chỉ chữ thường.
- Bố cục theo mẫu me.html đã duyệt: Hôm nay (≤ 3 dòng, dòng chạm mở trang con), 5 dòng điều hướng dạng danh sách gom nhóm
  bo góc, icon nét đơn sắc + "›", số đếm ở cột phải. Không nút đáy, không tab dưới, BackButton ẩn.
- Bốn trạng thái + thuộc tính để test bám: [data-me-page] với data-me-state = loading | ready | empty | error | expired.
  - loading: khung xương khi chưa có trả lời.
  - ready: [data-today-row][data-kind=<kind>], [data-me-row=<kind>] (chạm mở path của dòng).
  - empty (request null): theo me-empty.html, nút [data-open-bot] mở bot khách; hai dòng tĩnh "Yêu cầu của tôi · Chưa có"
    (mở bot) và "Riêng tư & hồ sơ".
  - error (mạng lỗi): câu lỗi + [data-retry].
  - expired (401): câu hết phiên + nút mở lại từ bot (dùng mẫu hết phiên các trang khách đang có).
- /me/privacy theo privacy.html: [data-privacy-page], [data-privacy-row="contacts|kept|history"], [data-privacy-note].
  Dòng contacts khi open=false: hiện chữ "Chưa ai nhận số" (renter_text), có thuộc tính data-disabled, không data-go, chạm không mở gì. Dòng kept luôn chạm được.
- /history/<rid>: [data-history-page] có data-history-state = loading | ready | empty | error | expired, danh sách kiểu dòng chat (ảnh trái, ba hàng chữ: tên căn, ngày xem, ghi chú;
  cột phải nhãn verdict); đủ bốn trạng thái như trên.
- Màu chỉ qua token (không mã hex trong pages-me.js, me.css), phông theo tokens, rộng 390 không cuộn ngang.

## 3. BackButton và router

- Danh sách trang khách dùng chung một hằng trong router.js (RENTER_PAGES = ['/me', '/offers/', '/schedule/',
  '/contacts/', '/request/', '/debrief/', '/kept/', '/kho/', '/history/']), thay mảng renterPath (router.js:314; mảng hiện
  thiếu '/kho/' nên /kho gọi /api/profile và nhận 401 — điều phối đã xác minh). Trang khách không gọi /api/profile.
- Mở thẳng một trang khách từ tin bot (ngăn xếp 1 trang): BackButton hiện, bấm → thay bằng /me (App.replace, như goBack
  đang về '/' cho môi giới). Tại /me (ngăn xếp 1) BackButton ẩn. Đi từ /me vào trang con: Back = lùi lịch sử.
- Bỏ noBack: true ở pages-offers.js (trang /offers/:id), pages-kho.js, pages-request.js để Back hiện. Trang có
  confirmLeave (form yêu cầu) vẫn hỏi trước khi rời.
- Router không đọc window.Telegram/location; startParam, BackButton qua platform.js như hiện nay.
- Trang môi giới /pick/:id và /xbroker không đổi (không phải trang khách).

## 4. Riêng tư & hồ sơ, Lịch sử căn đã xem

- Ba lối: Ai giữ số (/contacts/<rid>, trang CONTACTLOG có sẵn), Căn đã giữ (/kept/<rid>, trang S12 có sẵn — đây là lối
  vào đầu tiên của nó: /me → Riêng tư → Căn đã giữ = 2 chạm), Lịch sử căn đã xem (/history/<rid>, mới).
- GET /api/renter/history/<rid> (role renter) → 200 {"lang", "texts", "homes": [{"key", "title", "viewed_at", "verdict",
  "note"}]}; 404 khi không phải chủ hoặc id lạ; 401 không phiên.
- Nguồn dữ liệu lịch sử: renter_contact_intents (status='booked', viewing_id có, slot_at + 3600 <= now) nối
  renter_shortlist (cùng request_id, broker_id) nối tg_listings, cộng renter_debrief (verdict, note) theo (viewing_id,
  listing_id). Đúng tập renter_debrief._home_rows đang dùng → hàm miền renter_hub.history(tg_id, request_id, now) gọi lại
  _home_rows/_answers của renter_debrief (đưa thành hàm công khai nếu cần, giữ hành vi cũ), không viết truy vấn thứ hai.
  key = mã căn mờ như trang debrief; title = renter_offers.safe_title; không có tên/số môi giới, không có số khách.
  Lịch đã huỷ không vào lịch sử. Căn chưa trả lời debrief: verdict null, note null. Không có tên, số, id hay username môi giới ở bất kỳ trường nào. Yêu cầu đã đóng vẫn xem được (chỉ đọc).
- Câu chữ: note của Riêng tư = contacts_hint S5 (mục 1). Câu khác mới đều qua renter_text (mục 7).

## 5. Màn Đề xuất mới (/v2/offers/<rid>)

- Danh sách phẳng thay khung gom theo môi giới: data-view="list" là mặc định, thứ tự = mảng homes của offers_page
  (renter_offers._home_order: còn sống trước, khớp nhiều trước, rồi giá). Mỗi thẻ kiểu dòng chat: ảnh trái; hàng 1 tên căn;
  hàng 2 giá · số PN/WC · diện tích · ngày trống; hàng 3 "Khu · MG <tên>" ([data-home-broker] = broker_name); cột phải
  Khớp x/5 (kèm lý do như 31/10), nhãn vị thế giá, nhãn lịch xem.
- Mỗi home trong GET offers thêm "broker_name" (= tên public_broker_name của môi giới đó, cùng tên trong brokers[]) và
  "skipped" (bool). summary thêm "skipped" (số căn đã bỏ qua) và "shown" (số căn sau lọc, không tính căn bỏ qua).
  summary.homes giữ nghĩa cũ (số căn còn sống nhận được).
- Lọc khu và giá: GET /api/renter/offers/<rid>?area=<key>&price_max=<vnd>. Hàm miền renter_offers.filter_homes(homes,
  area, price_max) (R24: chọn hàng là luật → ở máy chủ). Body thêm "filters": {"areas": [{"key", "label", "count"}],
  "price_max": số đang lọc hoặc null}; areas lấy từ quận của các căn còn sống, count = số căn mỗi khu. area lạ hoặc
  price_max không phải số nguyên dương (0, âm, chữ) → 400 kèm lý do tiếng Việt (R14). price_max tính cả biên: giá <= price_max được giữ. Lọc áp cho cả list và So sánh; không đổi
  shortlist. UI: [data-filter-open] mở bottom sheet theo offers-filter.html (chip khu, ô giá tới, Xoá lọc, nút "Xem N căn"
  trong sheet). DOM: [data-filter-sheet], chip [data-filter-area=<key>], ô giá [data-filter-price], [data-filter-clear], nút [data-filter-apply] ghi số căn sẽ hiện (gọi GET offers có tham số để lấy summary.shown). Lưu bộ lọc cuối được phép bằng tuỳ chọn giao diện (A.6), không bắt buộc.
- Shortlist và Bỏ qua trên thẻ: [data-select-home=<key>] (giữ nguyên hành vi CB3) và [data-skip-home=<key>]. Đây là ngoại
  lệ "dòng không có hàng nút" của CLAUDE.md (màn chọn), chủ dự án duyệt 06/11.
- Bỏ qua:
  - POST /api/renter/offers/<rid>/skip {"key"} và POST /api/renter/offers/<rid>/unskip {"key"} → 200 {"ok": true,
    "skipped": bool}; idempotent; 404 key lạ/không phải chủ; 400 body sai; 409 {"error": "read_only"} khi đóng/hết hạn.
  - Bảng mới renter_offer_skips(request_id TEXT NOT NULL REFERENCES renter_requests(id), listing_id TEXT NOT NULL,
    broker_id INTEGER NOT NULL, created_at REAL NOT NULL, PRIMARY KEY(request_id, listing_id, broker_id)), migrate trong
    db/renter.py. Hàm miền renter_offers.skip_home(row, key, now) / unskip_home(row, key, now).
  - Chỉ ẩn phía khách: không ghi send_queue, không gửi tin môi giới, không đổi renter_contact_intents, match_responses,
    lead_rounds, lead_priority.held_count hay can_request_more (không trả chỗ trong 5 chỗ).
  - UI: căn bỏ qua biến khỏi list, hiện thanh nhỏ "Đã bỏ qua N căn · Hoàn tác" ([data-undo]); Hoàn tác gọi unskip căn vừa
    bỏ. Căn đã bỏ qua không tính vào số ở hub, không hiện trong So sánh.
- Chế độ So sánh giữ nguyên (data-view="compare", [data-view-switch="compare"]); nút chuyển list|compare.
- Nút đáy "Đặt lịch xem N căn" giữ hành vi hiện có: chỉ hiện khi đã shortlist ≥ 1 căn (ngoại lệ màn chọn của CLAUDE.md).

## 6. Bot = web

- Gọi qua module (import renter_hub; renter_hub.doors(...)), không import tên trần (from renter_hub import doors), để một chỗ thay được cho cả hai phía (test thay renter_hub.doors bằng monkeypatch).
- Một luật cửa: renter_hub.doors dùng cho cả /my của bot (feat_renter._open_view) và hub web. Test
  test_bot_my_and_hub_read_one_shared_door_function thay doors bằng hàm trả False và đòi cả hai phía cùng mất cửa.
- Kho: hub dùng renter_stock.has_stock, cùng hàm tin 2 giờ. Ai giữ số: dùng renter_schedule.contacts_page.
  Căn đã giữ: renter_kept.page. Lịch sử: renter_debrief _home_rows/_answers.
- Bỏ qua và lọc chỉ có ở web (bot không có danh sách căn): lệch có chủ đích, tin bot đếm căn không đổi (Đã quyết 06/11).

## 7. Ngôn ngữ

- Câu mới (tiêu đề hub, nhãn 5 dòng, câu Hôm nay, trạng thái, Riêng tư, Lịch sử, Bỏ qua/Hoàn tác, lọc, rỗng/lỗi/hết phiên)
  thêm vào renter_text dưới nhóm HUB_KINDS: viết en trước, rồi vi, ru, zh, ko; mọi khoá có đủ 5 bản, cùng placeholder.
  Đếm số tiếng Nga theo kiểu "объектов: {n}" như TEXTFIX. vi dùng [[you]] theo luật xưng hô có sẵn.
- GET /api/renter/me trả texts theo lang; bộ khoá giống nhau ở 5 ngôn ngữ. Soát dịch ngược bản en (quy trình 4/11).

## 8. Không làm (mục 3 cũ "lượt này không đổi bot" đã bị thay bởi Đã quyết 3) (chủ dự án gác 06/11)

- Màn Book dùng chung khách + môi giới (giữ /schedule và /pick riêng).
- Deal, hạn hợp đồng, gia hạn (S13); trạng thái "đang đàm phán".
- Tạm dừng / Đóng yêu cầu trong app.
- Nút báo lạm dụng (CONTACTLOG: chưa); Hỗ trợ; itinerary theo block; đồng hồ vòng book.
- Không đổi tin S12 (vẫn hai nút callback), không đổi câu tin bot hiện có.

## 9. Tệp được sửa (Codex)

Mới: renter_hub.py; webapp/static/v2/pages-me.js; webapp/static/v2/me.css; test riêng của Codex nếu cần dưới tests/
(không trong tests/acceptance/).
Sửa: webapp/server.py (route /api/renter/me, /api/renter/history/{request}, /api/renter/offers/{request}/skip|unskip;
chuyển query area/price_max cho get_offers); webapp/api_renter.py (get_me, get_history, post_skip, post_unskip, get_offers
nhận lọc); renter_offers.py (broker_name, skipped, filters, filter_homes, skip_home, unskip_home, mark_seen gọi từ GET);
db/renter.py (migrate renter_offer_skips, renter_page_seen); renter_text.py (HUB_KINDS 5 ngôn ngữ); feat_renter.py
(_open_view đọc renter_hub.doors, đầu ra y main); renter_debrief.py (chỉ mở hàm đọc dùng chung nếu cần, không đổi hành
vi); webapp/static/v2/router.js (RENTER_PAGES, startapp me/mp, Back về /me); webapp/static/v2/api2.js (renterMe,
renterHistory, renterSkip, renterUnskip, renterOffers nhận lọc — giữ nguyên chữ ký cũ, thêm tham số tuỳ chọn);
webapp/static/v2/pages-offers.js (list phẳng, Bỏ qua/Hoàn tác, lọc, bỏ noBack); webapp/static/v2/offers.css;
webapp/static/v2/pages-kho.js và pages-request.js (bỏ noBack); webapp/static/v2/index.html (nạp tệp mới);
docs/design/navigation-2026-10-17.md (mục 10); CLAUDE.md (mục 10).
Test cũ có thể phải chỉnh (chỉ những tệp này, ghi lý do trong báo cáo; R2):
- tests/acceptance/compare/test_compare_ui.py — đòi data-view="brokers" mặc định (dòng 27, 28, 41, 51, 52, 139, 184,
  207) và Back từ chi tiết về data-view="brokers".
- tests/acceptance/cb3/test_cb3_gate_r4.py — chọn [data-view="brokers"] (dòng 435, 685, 706).
- tests/acceptance/compare/test_compare_round4.py, tests/acceptance/compare/test_compare_text_bot.py — nhắc
  view brokers / khoá offer_view_brokers.
- tests/acceptance/salefix/test_salefix_c2_no_profile_call.py — danh sách trang khách không gọi /api/profile (đổi
  renterPath thành RENTER_PAGES).
- tests/acceptance/contactlog/test_contactlog_notice_entry.py:154 và tests/acceptance/compare/test_compare_ui.py:137 —
  BackButton trên trang khách (hành vi Back đổi đích về /me).
- tests/test_miniapp_nav_header_swipe.py — Back/vuốt cạnh ở ngăn xếp 1 trang (đích về /me cho trang khách).
- tests/acceptance/uistates/uis_harness.py, tests/acceptance/uifix/test_uifix.py, tests/acceptance/multi/test_multi_ui.py,
  tests/acceptance/multi/mt_harness.py — có đọc BackButton/startParam; chạy lại, chỉ sửa nếu đỏ vì Back đổi đích.
Tầng (R24): renter_hub.py, renter_offers.py, db/renter.py = miền; api_renter.py, server.py = vỏ HTTP; feat_renter.py =
vỏ bot; pages-*.js = DOM (không luật đếm/lọc trong JS, chỉ vẽ dữ liệu máy chủ trả).

## 10. Tài liệu (Codex làm, nằm trong danh sách tệp)

- docs/design/navigation-2026-10-17.md: thêm mục "Renter hub (2C, 06/11/2026)": cây /v2/me → offers / schedule / request /
  kho / me/privacy → contacts / kept / history; startapp me, mp; bảng đếm chạm (xem đề xuất 1, đặt lịch 2, huỷ lịch 1,
  ai giữ số 2, căn đã giữ 2, lịch sử 2, sửa yêu cầu 1, kho 1); Back từ trang mở bằng tin bot về /me.
- CLAUDE.md mục A.3, câu ngoại lệ màn chọn: thêm "màn Đề xuất phía khách được hàng nút Shortlist / Bỏ qua dưới mỗi căn
  (màn chọn, chủ dự án duyệt 06/11/2026)" — một câu, có chữ "Đề xuất" và "Bỏ qua".

## 11. Cổng kiểm

- tests/acceptance/c2/ xanh hết; test cũ trong mục 9 xanh (chỉ chỉnh những dòng nêu tên).
- pregate.py (R20); chạy gần (R26) cho feat_renter, renter_offers, renter_stock, renter_kept, renter_debrief, router.js,
  pages-offers.js, api2.js.
- Ảnh 390px sáng + tối: /me bốn trạng thái, /me/privacy, /history, /offers (list, lọc, đã bỏ qua) đặt cạnh mẫu
  UI/mock-2c-renter-2026-11-06/shots/. Thử máy thật trước khi báo xong (CLAUDE.md).

## Đã quyết 06/11 (chủ dự án, popup)

1. /me khi yêu cầu đã đóng/hết hạn: hiện yêu cầu kết thúc gần nhất, chỉ đọc, khi ended_at trong 30 ngày (renter_kept.MY_DAYS);
   quá 30 ngày (hoặc ended_at chưa có) = trạng thái rỗng (request null, rows [], today []). Dòng: request (chỉ đọc) và
   privacy; offers/schedule/kho ẩn theo doors; Hôm nay chỉ có "keep" nếu đến hạn.
2. Nhiều yêu cầu mở (tài khoản không giới hạn): lấy yêu cầu mới nhất (created_at, rồi rowid). Không bộ chọn.
3. ĐỔI: /my của bot có thêm nút web_app "Trang chính" mở /v2/me NGAY lượt này. doors(request, now) thêm khoá "home"
   (true khi current_request của khách có giá trị; false khi không có yêu cầu). feat_renter._open_view thêm một hàng nút
   cuối, nhãn renter_text kind "btn_hub" (en chuẩn đúng chữ "Home"; nút nằm một mình ở HÀNG CUỐI của bàn phím; đủ vi/ru/zh/ko; thêm "btn_hub" vào renter_text.KINDS), chỉ khi
   doors["home"]. Mọi nút cũ của /my giữ nguyên thứ tự và chữ; test cũ đếm số nút /my có thể phải chỉnh (mục 9).
4. Bỏ qua căn đã shortlist: bỏ tick luôn (xoá hàng renter_shortlist của căn đó, cùng giao dịch với ghi renter_offer_skips);
   căn của môi giới đã chốt lịch (renter_contact_intents.status='booked') → 409 {"error": "home_booked"}, không ghi gì.
5. Cuối danh sách phẳng có dòng [data-skipped-row] "Đã bỏ qua N căn"; chạm mở các căn đã bỏ qua (mờ), mỗi căn nút
   [data-unskip-home=<key>] "Hiện lại" (gọi unskip). Thanh Hoàn tác tức thời vẫn giữ.
6. Hôm nay KHÔNG có mục "chờ môi giới chốt giờ" (giữ 5 loại ở mục 1).
7. "Đề xuất mới" đếm từ lần mở trang Đề xuất gần nhất (renter_page_seen, ghi ở GET /api/renter/offers/<rid>); mở bằng
   đường nào cũng tính, kể cả nút trong tin bot.
8. MỚI: thẻ căn trang kho (/kho, GET /api/renter/stock/<rid>) thêm "price_position" = market_cells.home_position(cells,
   price_vnd, district, bedrooms, lang, property_type) — đúng hàm thẻ Đề xuất dùng (renter_offers._add_price_positions,
   S6); cells = market_cells.area_cells(parsed_fields của yêu cầu). Không có bảng số thị trường → state "unknown", text
   renter_text "market_none" ("chưa đủ dữ liệu"). UI pages-kho.js vẽ dòng vị thế giá có [data-price-position=<state>]
   trên mỗi thẻ (giống pages-offers.js). Tệp sửa thêm: renter_stock.py (stock_page), webapp/static/v2/pages-kho.js,
   webapp/static/v2/kho.css. Test cũ có thể phải chỉnh: tests/acceptance/kho/test_market_lines.py, tests/acceptance/kho/
   test_kho.py (hợp đồng item của trang kho có thêm trường).
Test cũ có thể phải chỉnh thêm vì nút "Trang chính" ở /my: tests/acceptance/contactlog/test_contactlog_notice_entry.py,
tests/acceptance/reqedit/test_reqedit_extra.py, tests/acceptance/s5s12/test_s12.py, tests/acceptance/s9/test_s9_messages.py
(chỉ chỗ đếm/so đúng danh sách nút của /my).
Test cho các quyết định này: tests/acceptance/c2/test_c2_decided.py.
