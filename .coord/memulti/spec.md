# ME-MULTI — chọn yêu cầu ở trang chính khách /v2/me (đặc tả 07/11/2026)

Quyết định chủ dự án (popup 07/11): khách có từ 2 yêu cầu thuê đang mở thì đầu trang chính /v2/me có một dòng chọn
yêu cầu, mặc định là yêu cầu mới nhất. Chọn yêu cầu khác thì cả trang (Hôm nay, 5 dòng, số trên từng dòng, đường dẫn
các trang con, Riêng tư & hồ sơ) đổi theo yêu cầu đó. Có 1 yêu cầu mở, hoặc chỉ có yêu cầu đã đóng/hết hạn trong 30
ngày (chỉ đọc), thì không có dòng chọn. Lựa chọn là tuỳ chọn giao diện (CLAUDE.md A6), quyền sở hữu luôn kiểm ở máy chủ.

Mốc: main 99da65c, nhánh memulti, cây D:\TrueNest\TrueNestS8. Test chấp nhận: tests/acceptance/memulti/ (R21: người
viết code không sửa, không bỏ qua, không xfail; thấy test sai thì dừng và báo).

Lưu ý đo được (không phải quyết định mới): db/renter.py create_request và renter_rules.start_gate chặn yêu cầu mở thứ
hai, trừ tài khoản không giới hạn (db.gate.is_unlimited = ADMIN_TELEGRAM_ID + Kevin 9119079238, quyết 04/11). Vậy hôm
nay chỉ hai tài khoản thử mới thấy dòng chọn. Lượt này KHÔNG đổi luật một yêu cầu mở. Test đặt RENTER_TG và OTHER_TG
vào config.UNLIMITED_TELEGRAM_IDS bằng fixture.

## 1. Phạm vi

Làm: tham số chọn yêu cầu cho GET /api/renter/me; danh sách yêu cầu đang mở trong cùng thân trả về; dòng chọn ở đầu
/v2/me; nhớ lựa chọn trên máy; trang /me/privacy theo lựa chọn; 2 chuỗi mới ở 5 ngôn ngữ.

Không làm: đổi luật một yêu cầu mở; bot /my (bot vẫn dùng yêu cầu như hôm nay, nút "Trang chính" mở /v2/me, app tự
lấy lựa chọn đã nhớ); trang con (offers, schedule, request, kho, kept, contacts, debrief, history) — chúng đã nhận rid
trong đường dẫn; bảng mới trong DB; lưu lựa chọn ở máy chủ.

"Yêu cầu đang mở" (live) = status open, proposed hoặc chosen — đúng tập mà renter_hub.current_request đang dùng.

## 2. API

GET /api/renter/me?request=<rid> (vai trò renter; tham số không bắt buộc; ?request= rỗng coi như không có).

Thân 200 = thân 2C (lang, texts, request, today, rows, privacy) cộng:
- "requests": [{"id", "summary", "status", "created_at"}] — mọi yêu cầu live của Telegram id đã xác minh, mới nhất
  trước (created_at DESC, rowid DESC như current_request). summary = renter_stock._summary(row, lang) (đã có, chứa khu
  vực + số phòng + giá, nên hai yêu cầu khác nhau đọc ra hai dòng khác nhau). Không có yêu cầu live → [].

Yêu cầu được hiện (khoá "request", và từ đó today, rows, privacy):
1. Không có tham số → luật 2C (yêu cầu live mới nhất, nếu không có thì yêu cầu kết thúc mới nhất trong 30 ngày).
2. Tham số = id có trong "requests" → đúng yêu cầu đó.
3. Tham số = yêu cầu của chính khách nhưng không còn live (closed/expired, kể cả quá 30 ngày) → như (1), mã 200.
4. Mọi giá trị khác (id của khách khác, id không tồn tại, chuỗi rác) → 404 {"error": "not_found"}, thân giống hệt
   nhau ở mọi trường hợp (không phân biệt được "không phải của bạn" với "không có"), không có khoá rows/requests.
5. Không có phiên hợp lệ → 401 như cũ (kiểm phiên trước kiểm tham số).

Hub khi đã chọn yêu cầu X phải bằng đúng hub của X lúc X là yêu cầu live duy nhất (cùng today, rows, privacy, request).
Đọc hub không ghi gì (không mark_seen; "new" của Offers chỉ về 0 khi mở Offers).

Tầng (R24): luật chọn nằm ở renter_hub (không HTTP, không DOM):
- renter_hub.live_requests(tg_id) → list dòng, mới nhất trước;
- renter_hub.chosen_request(tg_id, wanted, now) → (request | None, found: bool); found=False chỉ khi wanted có giá trị
  và không phải yêu cầu của tg_id;
- renter_hub.hub_state(tg_id, now=None, request_id=None) dùng hai hàm trên; tham số mới có mặc định nên lời gọi cũ giữ
  nguyên.
webapp/api_renter.get_me(tg_id, now=None, request_id=None) chỉ chuyển đổi 404; server.py route đọc r.q.get("request").

## 3. Bốn trạng thái và ca biên của dữ liệu

- 0 yêu cầu: request null, requests [], như 2C.
- 1 yêu cầu live: requests [nó]; không dòng chọn.
- 1 live + 1 đã đóng trong 30 ngày: requests chỉ có cái live; hiện cái live; không dòng chọn.
- chỉ yêu cầu đã đóng trong 30 ngày: requests []; hub chỉ đọc như 2C; không dòng chọn.
- 2–3 live: mặc định mới nhất; chọn cái khác đổi cả trang; danh sách không đổi thứ tự khi đổi lựa chọn.
- yêu cầu đã chọn bị đóng/hết hạn: 200 với mặc định; nếu còn 1 live thì hết dòng chọn.

## 4. Giao diện /v2/me (webapp/static/v2/pages-me.js, me.css)

- Khi data.requests.length >= 2: một nhóm bo góc ở ĐẦU trang, trên phần Hôm nay, thay chỗ dòng .me-summary: một dòng
  [data-request-picker] gồm icon nét đơn sắc (UI.ICON.doc), tiêu đề texts.hub_pick_title, dòng phụ = summary của yêu
  cầu đang hiện, cột phải texts.hub_pick_count với {n} = số yêu cầu live, và `›`. Chạm → mở danh sách lựa chọn ngay
  dưới dòng (hoặc bottom sheet theo mẫu bộ lọc Offers), mỗi lựa chọn [data-request-option="<rid>"] ghi summary, mới
  nhất trước; lựa chọn đang hiện có aria-current="true" và dấu ✓ màu nút của palette. Chạm một lựa chọn → rung
  selectionChanged (qua lớp bọc nền tảng), trạng thái loading, gọi API với ?request=<rid>, vẽ lại cả trang.
- Ít hơn 2 yêu cầu live: không có [data-request-picker] trong DOM; trang như 2C.
- [data-me-page][data-me-state="ready"] mang data-request-id="<rid đang hiện>".
- Nhớ lựa chọn: PF.prefSet / PF.prefGet (localStorage, đã có trong platform.js; là tuỳ chọn giao diện, không phải dữ liệu
  nghiệp vụ, A6). Khoá do người code chọn. Lúc mở /v2/me: đọc lựa chọn đã nhớ, gửi kèm ?request=. Nếu máy chủ trả
  request.id khác lựa chọn đã nhớ (yêu cầu đã đóng) hoặc 404 → xoá lựa chọn đã nhớ; 404 thì gọi lại không tham số.
- URL /v2/me?request=<rid> cũng được (đường dẫn sâu): giá trị này đi qua đúng đường như lựa chọn đã nhớ; id không phải
  của khách → 404 → trang hiện hub mặc định của chính khách, không lộ gì.
- /me/privacy: gọi API với cùng lựa chọn đã nhớ, nên Liên hệ/Căn đã giữ/Lịch sử là của yêu cầu đang hiện.
- Back từ trang con về /me giữ lựa chọn (nhờ nhớ trên máy).
- Bốn trạng thái khi đổi lựa chọn: loading (skeleton như 2C), lỗi mạng ([data-retry], thử lại gọi đúng yêu cầu vừa
  chọn), hết phiên 401 (như 2C), rỗng (không xảy ra vì chỉ chọn được yêu cầu live; nếu máy chủ trả request null thì vẽ
  trạng thái rỗng 2C).
- Khổ 390px: summary dài cắt bằng ellipsis một dòng, không tràn ngang (scrollWidth ≤ 390).
- Không hex ngoài tokens.css, không fetch/window.Telegram/location trong pages-me.js (api2.js nhận tham số:
  renterMe(requestId) thêm ?request=); không nút đáy ở trang chính; không thanh tab.
- Đếm chạm: chọn yêu cầu là thao tác trong màn trang chính (0 chạm điều hướng); mọi hành động thường dùng vẫn ≤ 2 chạm.

## 5. Ngôn ngữ (tiếng Anh làm chuẩn, 5 ngôn ngữ)

renter_text.py thêm vào HUB_KINDS (nên có trong texts của /api/renter/me):
- hub_pick_title — en "Your requests" · vi "Yêu cầu của bạn" · ru "Ваши запросы" · zh "你的需求" · ko "내 요청"
- hub_pick_count — en "{n} open" · vi "{n} đang mở" · ru "{n} открыто" · zh "{n} 个进行中" · ko "{n}개 진행 중"
Test chỉ kiểm có, không rỗng, có {n}, và bản dịch khác bản en (G10). Câu chữ chính thức qua vòng soát dịch ngược.

## 6. Tệp được sửa

renter_hub.py; webapp/api_renter.py; webapp/server.py (một route); renter_text.py (2 khoá × 5 ngôn ngữ);
webapp/static/v2/api2.js (renterMe nhận requestId); webapp/static/v2/pages-me.js; webapp/static/v2/me.css;
docs/design/navigation-2026-10-17.md (mục Renter hub: thêm dòng chọn yêu cầu, 0 chạm điều hướng).
Không sửa: db/renter.py, renter_rules.py, feat_renter*.py, các trang con, tokens.css.

## 7. Test cũ được phép đổi

Không test cũ nào được đòi đổi. Nếu đỏ chỉ vì thêm khoá "requests" vào thân /api/renter/me hoặc thêm 2 khoá vào
texts: tests/acceptance/c2/test_c2_hub_api.py, test_c2_decided.py, test_c2_ui.py, test_c2_static.py — chỉ được sửa dòng
so khớp nguyên thân/nguyên tập khoá, ghi lý do trong báo cáo. Chạy lại toàn bộ tests/acceptance/c2/ từng tệp (R26).

## 8. Đột biến cố định (G1) — mỗi cái phải làm đỏ ít nhất test nêu tên

1. chosen_request bỏ kiểm chủ (trả mọi id) → test_another_renters_request_is_404_and_shows_nothing.
2. id lạ trả 403 còn id của người khác trả 404 (hoặc ngược lại) → test_unknown_or_junk_ids_get_the_same_404.
3. requests sắp cũ nhất trước → test_live_requests_come_newest_first_and_the_newest_is_shown.
4. requests gồm cả yêu cầu đã đóng → test_an_ended_request_is_not_a_choice.
5. hub_state lấy rows theo yêu cầu chọn nhưng privacy/today theo mặc định → test_today_follows_the_chosen_request.
6. yêu cầu đã đóng được chọn vẫn hiện (không quay về mặc định) → test_a_chosen_request_that_closed_falls_back_to_the_newest.
7. đọc hub có tham số gọi mark_seen → test_looking_at_a_request_is_not_opening_its_offers.
8. UI hiện dòng chọn khi requests.length == 1 → test_one_live_request_has_no_picker.
9. UI không nhớ lựa chọn → test_the_choice_is_remembered_on_reload, test_back_from_a_sub_page_keeps_the_choice.
10. /me/privacy không gửi lựa chọn → test_privacy_follows_the_choice.
11. Thử lại sau lỗi gọi không tham số → test_a_failed_switch_shows_the_error_state_with_retry.

## 9. Không được xảy ra

- Lộ bất kỳ trường nào của yêu cầu người khác qua tham số (summary, id, khu vực).
- Lưu danh sách yêu cầu, summary hay số liệu ở CloudStorage/localStorage (chỉ được nhớ id đã chọn).
- Đổi luật một yêu cầu mở cho tài khoản thường.

## 10. Cổng kiểm

- tests/acceptance/memulti/ xanh hết, chạy từng tệp; tests/acceptance/c2/ xanh từng tệp; mọi test nhắc tệp đã sửa (R26).
- Tìm #[0-9a-fA-F]{3,6} trong pages-me.js, me.css: không có. window.Telegram / location / fetch( không có trong pages-me.js.
- Ảnh 390px: một yêu cầu, ba yêu cầu (đóng và mở danh sách chọn), lỗi khi đổi, hết phiên.

## Tự áp (chi tiết nhỏ tự quyết theo CLAUDE.md, chủ dự án có thể lật)

1. Tham số tên "request" (?request=<rid>), giống tên khoá "request" sẵn có trong thân.
2. Id không phải của khách (người khác, không tồn tại, rác) → 404 not_found thân giống nhau, không dùng 403, để không lộ
   sự tồn tại.
3. Yêu cầu của chính khách nhưng đã đóng/hết hạn → 200 với mặc định (không 404), để app tự quay về mới nhất.
4. Chỉ yêu cầu live mới là lựa chọn; yêu cầu đã kết thúc trong 30 ngày không vào danh sách (khớp quyết định "không có
   dòng chọn" cho yêu cầu chỉ đọc). Hệ quả: khi còn yêu cầu live, khách không xem lại hub chỉ đọc của yêu cầu cũ từ
   trang chính (vẫn xem lịch sử qua đường dẫn /history/<rid> nếu có).
5. Danh sách mới nhất trước, nhãn = summary sẵn có (khu vực · phòng · giá); không thêm ngày tạo vào nhãn.
6. Nhớ lựa chọn bằng PF.prefGet/prefSet (localStorage) thay vì CloudStorage: đã có trong lớp bọc nền tảng, Kho dùng
   cùng cách; mất khi đổi máy là chấp nhận được với tuỳ chọn giao diện.
7. Dòng chọn thay chỗ dòng summary ở đầu trang (summary vẫn đọc được trong dòng phụ), để trang vẫn vừa một màn hình.
8. Rung selectionChanged khi đổi lựa chọn (luật B10).
9. Bot /my không đổi trong lượt này.
10. 2 chuỗi mới; câu chữ ở mục 5 là nháp, qua soát dịch ngược như TEXTFIX2.
