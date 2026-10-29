# Đặc tả kiểm E1–E10, S1–S12 (cho Codex dựng)

Nguồn: kế hoạch `docs/reviews/e2e-sim-plan-2026-10-25.md` mục 2.3, 2.5, 1, 4, 8; mã sản phẩm trong repo này. Các "mục x.y" trong kế hoạch trỏ tới `TrueNestAssistant/docs/reviews/bot-ux-review-2026-10-24.md` (tệp đó không nằm trong repo E2E).

## 0. Luật chung (áp cho mọi mục bên dưới)

- Mã HTTP chỉ là MỘT số. Cấm `status in (200, 409)`, cấm "có phản hồi", cấm `>= 1` khi kế hoạch nêu số cụ thể. Mỗi mã kịch bản có kiểm riêng, không dùng chung một hàm kiểm giữa hai mã.
- Mọi kịch bản tự dựng trạng thái trước (căn đã thuê, hai lịch cùng giờ, căn 15 ngày...) bằng hàm `db.*` và đổi `confirmed_at/updated_at/created_at`; không dựa vào dữ liệu tình cờ của căn `seed["listings"][0]`.
- Đường bot: gọi qua `bot.on_callback`, `bot.on_text`, `feat_intake.on_photo` (BotLayer). Nhãn nút lấy NGUYÊN VĂN từ mã (kèm tệp:dòng). Đường app: `webapp.server.Server` thật, initData ký bằng token giả, mọi POST/PUT kèm `Idempotency-Key` khác nhau cho mỗi lần gọi (hiện `scenario_support.api_json` dùng `abs(hash(path))`: hai lần gọi cùng đường dẫn trùng khoá, phải sửa thành khoá duy nhất mỗi lần).
- Đếm chạm: `len(sim.bot.taps)`; tin gõ đếm riêng (`on_text`), không cộng vào chạm. Đường app đếm bằng số bước người dùng trong kế hoạch (không đếm cuộn).
- Selfcheck: đột biến trong tiến trình (monkeypatch) lên HÀM MIỀN ghi ở mục "Đột biến", giữ nguyên hình dạng giao vận để bot/API vẫn trả lời; kiểm chính phải đỏ bằng AssertionError, và kiểm khác của cùng mã không được đỏ vì lý do khác. Hiện `scripts/e2e/selfcheck.py` bẻ hàm đầu vào (`api.set_status`, `api.update_listing`, `api.send_listings`...) trả 400 nên đỏ do lỗi giả, không chứng minh gì: PHẢI thay bằng bảng dưới. Mỗi mã E/S một đột biến riêng (CASES hiện dồn E1,E2,E4,E5,E9,E10 vào cùng `api.update_listing` và S3,S4,S6... vào cùng `api.send_listings`).
- Không in số điện thoại, tên thật, token. Tên khách giả dạng "Khách Thử 01".
- Ba nhãn kết quả: ĐẠT / CHƯA ĐẠT / THIẾU SẢN PHẨM (kiểm viết theo kỳ vọng kế hoạch, đỏ là đúng, ghi `known_gap`, không được sửa kiểm cho xanh). MÂU THUẪN: ghi bằng chứng, không chọn thay chủ dự án; kiểm chạy theo cả hai vế khi có thể.

## Hạt giống chung (seed S0)

- MG-A: môi giới gói Pro, `broker_pronoun`="anh", đã chọn xưng hô. MG-F: gói Free. MG-C: môi giới có xưng hô "chị" (xem S12). Kiểm `db.brokers.broker_pronoun(MG-A)=="anh"` trước khi chạy.
- 15 căn của MG-A (cho S10, S8, S2): 10 `submitted`, 2 `uncertain`, 1 `rented`, 1 `deleted`, 1 `active`; trong đó 3 căn cùng tòa + cùng giá (cặp so sánh), 2 căn không có tên tòa. Căn có ảnh >= 1 (luật bắt buộc ảnh). Ghi lại id từng nhóm vào `sim.seed["groups"]`.
- 3 khách của MG-A: K1 (tiếng Việt, có tiêu chí, khớp >= 3 căn), K2 (tiếng Anh: dùng cột/trường ngôn ngữ nếu có, xem S5), K3 (không tiêu chí). Chưa xác minh: cách đặt ngôn ngữ khách trong DB; đọc `db/clients.py` trước khi dựng seed.

---

## E1 — Bot sửa giá

Setup: căn L (status `submitted`, giá 9.500.000, có ảnh) của MG-A; gõ giá mới "10tr".
Bước (bot): menu `Quản lý căn` (menu:listings, feat_menu.py) → `Danh sách căn` (menu:list:0:s:a) → thẻ căn → nút Sửa → chọn trường giá (`EDIT_FIELDS` feat_listings.py:833, câu hỏi `_EDIT_QUESTION` :968) → gõ "10tr" (`_validate_edit` :1042, `_finish_edit` :1192).
Kiểm bắt buộc:
1. `len(taps)` từ thẻ căn tới tin xác nhận `<= 3`; số tin gõ `== 1`.
2. DB: `db.get_listing(L)["parsed"]["price_vnd"] == 10000000` (trước 9500000).
3. Tin xác nhận cuối: đúng một dòng, chứa giá cũ và giá mới theo định dạng 6.3 ("9,5tr" -> "10tr"); số dòng của tin xác nhận `== 1`.
4. Tin xác nhận không chứa thẻ 15 dòng (nhãn thẻ căn `_detail_content` feat_listings.py:367-466).
MÂU THUẪN/THIẾU SẢN PHẨM: `_edit_confirm_text` (feat_listings.py:1166-1168) không có giá cũ→mới và gửi lại cả thẻ; `utils.fmt_price` (utils.py:679) in "9.5tr" thay vì "9,5tr" (mục 6.3). Kiểm 3 và 4 sẽ đỏ: ghi THIẾU SẢN PHẨM, kiểm vẫn viết theo kế hoạch.
Đột biến: `db.listing_rules.edit_listing_field` thành hàm trả `{"ok": True}` mà không ghi DB. Kiểm 2 phải đỏ (bot vẫn trả tin "đã lưu").

## E2 — Mini app sửa 2 trường

Setup: căn L (giá 9.500.000, diện tích 40) của MG-A.
Bước (app): GET `/api/listing/<id>` (webapp/api.py:406) → trang chi tiết (pages-listings.js) → nút Sửa ở khung đầu → đổi giá 10.000.000 và diện tích 45 → "Lưu thay đổi" → PUT `/api/listing/<id>` (api.py:419).
Kiểm bắt buộc:
1. PUT trả HTTP `200`, body `updated` là tập đúng `{"price_vnd","area_m2"}` (so sánh bằng, không `>=`).
2. DB sau: `parsed.price_vnd == 10000000` và `parsed.area_m2 == 45`; các trường khác không đổi (so snapshot trước/sau).
3. Khung đầu chi tiết (JS render, kiểm bằng tệp `pages-listings.js`, hoặc payload GET): có giá + nút Gọi (quyết định 19/10).
4. Nút "Lưu thay đổi" tắt khi chưa đổi: PUT với body không đổi gì không được gọi từ UI; kiểm bằng cờ `disabled` trong mã `forms.js` (chưa xác minh dòng; Codex đọc forms.js tìm "Lưu thay đổi"). Nếu chỉ kiểm được ở trình duyệt thì ghi `không_đo_được` thay vì cho xanh.
5. GET sau lưu trả giá mới.
Đột biến: `db.listing_rules.edit_listing_field` bỏ qua trường `area_m2` (trả ok nhưng không ghi). Kiểm 2 đỏ.

## E3 — Đổi sang "Đã cho thuê"

Setup: căn L (`submitted`) của MG-A; K1 khớp L; trước đó `db.client_matches(K1)` chứa L.
Bước bot: thẻ căn → nút trạng thái (`set_status_cb` feat_listings.py:481, `mark_rented` :522). Bước app: PUT `/api/listing/<id>/status` {"status":"rented"} (api.py:617).
Kiểm bắt buộc:
1. Bot: số lần hỏi lại trước khi đổi `== 1`. App: gọi PUT lần đầu chưa đổi DB cho tới khi có xác nhận (chưa xác minh cơ chế xác nhận phía app).
2. Có bước "Ghi deal" ngay sau (nút/lời mời ghi deal ở tin sau khi đổi).
3. DB: `listings.status == "rented"`; HTTP `200`.
4. Căn rời danh sách gợi ý: `L not in [m.id for m in db.client_matches(K1)]` và payload `/api/send/listings` (api.py:795) không chứa L; `db.matching.is_sendable(L)` là False.
MÂU THUẪN/THIẾU SẢN PHẨM: bot đổi ngay không hỏi lại và không có bước "Ghi deal" (feat_listings.py:481-499); API không có xác nhận (api.py:617). Kiểm 1 và 2 đỏ -> THIẾU SẢN PHẨM.
Đột biến: `db.listing_rules.change_listing_status` ghi `status` nhưng đặt lại `submitted` sau đó (hoặc trả ok mà không đổi). Kiểm 3 đỏ; bot vẫn trả tin. Đột biến thứ hai: `db.matching.is_sendable` luôn True -> kiểm 4 đỏ.

## E4 — Xác nhận còn trống từ tin nhắc

Setup: 3 căn `submitted` của MG-A có `confirmed_at` cách đây 15 ngày (> `REFRESH_AFTER_DAYS=14`, db/today.py); 1 căn 10 ngày (đối chứng, không được vào).
Bước bot: tin nhắc (db/remind_digests.py:94, nút "Xử lý tin cũ", callback `stale:more:0`) → mỗi căn một màn (feat_stale.py `_build_stale_item` :255, `stale_action_cb` :297-476), nút "k ✅/❌/❓" (feat_stale.py:255-272).
Kiểm bắt buộc:
1. Tin nhắc liệt kê đúng 3 căn (không phải 4): `db.today.stale_listing_count(MG-A) == 3`.
2. Số chạm cho mỗi căn xác nhận `== 1` và nút xác nhận nằm TRONG tin nhắc (kế hoạch). 
3. Sau bấm xác nhận: `confirmed_at` căn đó mới hơn "bây giờ" (đồng hồ giả) và `stale_listing_count` giảm đúng 1.
MÂU THUẪN: xác nhận không nằm trong tin nhắc; mở màn mất 1 chạm "Xử lý tin cũ" rồi mỗi căn một màn (mục 2.4). Kiểm 2 đỏ -> THIẾU SẢN PHẨM.
Đột biến: `db.listing_rules.refresh_listing` trả ok mà không đổi `confirmed_at`. Kiểm 3 đỏ.

## E5 — Thêm ảnh, xoá một ảnh

Setup: căn L có 3 ảnh.
Bước bot: `feat_listings.py` mục ảnh (612-835): thêm ảnh qua `feat_intake.on_photo`; xoá bằng cách gõ số (feat_listings.py:658-704).
Bước app: DELETE ảnh (`delete_listing_photo` api.py:523).
Kiểm bắt buộc:
1. Thêm: số ảnh `3 -> 4` (bảng ảnh, bằng `listing_photos` helper).
2. Xoá: bot phải có bước xác nhận trước khi xoá (mục 3.2): số xác nhận `== 1`, số ảnh vẫn 4 cho tới khi xác nhận, rồi `3`.
3. Bot không cho xoá ảnh cuối (luật bắt buộc ảnh): với căn 1 ảnh, xoá -> số ảnh vẫn `1`. App: DELETE ảnh cuối trả HTTP `409` hoặc `400` đúng một mã theo api.py:531 (Codex đọc dòng 523-537, ghi đúng mã, không tập).
4. Thông báo ảnh bị xoá không bị hiểu nhầm là tin dán (bot dòng 684 "paste sau Xem ảnh").
MÂU THUẪN/THIẾU SẢN PHẨM: gõ số là xoá luôn không hỏi (feat_listings.py:658-704); bot cho xoá tới 0 ảnh còn web chặn ảnh cuối (feat_listings.py:693-704 so với api.py:531). Kiểm 2 và 3 (bot) đỏ.
Đột biến: `listing_photos.delete_entry` không xoá (trả ok). Kiểm 2 đỏ (số ảnh không giảm).

## E6 — Xoá căn

Setup: căn L (`submitted`), một lịch xem chờ trên L, một deal nháp/yêu cầu liên môi giới trỏ L (chưa xác minh đích liên môi giới).
Bước bot: `delete_listing` (feat_listings.py:540) → hộp "✅ Xoá luôn" / "❌ Giữ lại" (`delete_confirm_cb`, `delete_cancel_cb` :540-595). Bước app: PUT `/api/listing/<id>/status` {"status":"deleted"} (không có DELETE route).
Kiểm bắt buộc:
1. Bot: bấm xoá lần 1 -> DB status chưa đổi; bấm "❌ Giữ lại" -> vẫn giữ; bấm "✅ Xoá luôn" -> `status == "deleted"`. Số hộp hỏi `== 1`.
2. App: PUT trả HTTP `200`; GET `/api/listing/<id>` sau xoá trả `404`.
3. Căn xoá không còn là đích: `write_core.schedule_viewing` với L trả `kind=="not_found"` (write_core.py:261) và POST `/api/viewings` trả `404` với body `error=="not_found"` (api_clients_deals.py:482-485); `write_core.record_deal` với L trả not_found (write_core.py:434), POST `/api/deals` `404`.
4. Căn không nằm trong `/api/send/listings` và `db.client_matches`.
5. Liên môi giới: không còn đích mới tới L (chưa xác minh hàm; Codex tìm trong `db/xbroker*`).
Ghi chú: kế hoạch nói "hộp xác nhận" áp cho app, nhưng app không có xác nhận ở API -> THIẾU SẢN PHẨM phía API (api.py:617).
Đột biến: `db.gate.usable_listing` luôn trả True (liệt kê căn xoá là dùng được). Kiểm 3 đỏ.

## E7 — Sửa căn có bài đăng -> nhãn -> Tạo lại

Setup: căn L có bài đăng tiếng Việt và tiếng Anh (hai ngôn ngữ đã có); bài vi đã sửa tay (`hand_edited`).
Bước: sửa giá L (E1) → bài cũ có nhãn "bài cũ" → nút Tạo lại (feat_write.py:557-590, `regenerate_posts` db/listing_rules.py). App: POST tạo lại (api.py:653-726).
Kiểm bắt buộc:
1. Sau sửa giá, post.meta `outdated == True` cho cả hai ngôn ngữ (`post_meta` listing_rules.py:410-579).
2. Tạo lại không xác nhận khi bài sửa tay: bot hỏi trước (1 hộp), app trả HTTP `409` đúng một mã (body `hand_edited`), chưa ghi đè; có xác nhận -> `200` và ghi đè.
3. Sau tạo lại: số bài tạo lại `== 2` (cả vi và en), cả hai chứa giá mới; `outdated == False`.
4. Nhãn thường: "nội thất đầy đủ" (REGEN 23/10).
Đột biến: `db.listing_rules.regenerate_posts` chỉ tạo lại ngôn ngữ vi. Kiểm 3 đỏ (còn en cũ).

## E8 — "Dùng làm mô tả"

Setup: bài đăng của L có mô tả tự do "Gần biển, yên tĩnh" và dòng mẫu (giá, địa chỉ).
Bước bot: feat_write.py:525-554 (nút "Dùng làm mô tả" + xác nhận). App: `use_post_as_description` (api.py, nhóm get_post 653-726; pages-tools.js).
Kiểm bắt buộc:
1. Có đúng một bước xác nhận trước ghi: `description` DB chưa đổi trước xác nhận.
2. Sau xác nhận: `parsed.description == "Gần biển, yên tĩnh"` (chỉ chữ tự do, KHÔNG chứa dòng giá/địa chỉ mẫu).
3. Bot có nút tương đương; app trả HTTP `200`.
4. Chỉ tiếng Việt (REGEN 23/10): với bài tiếng Anh nút không có hoặc trả lỗi `400`.
Đột biến: `db.listing_rules.use_post_as_description` ghi cả bài (gồm dòng mẫu). Kiểm 2 đỏ.

## E9 — Sửa 9 căn thiếu thông tin

Setup: 9 căn thiếu lần lượt một trường trong `REQUIRED_LISTING_FIELDS` (db/listing_rules.py:44) (kết hợp cổng a–e mục 1.4); mỗi căn thiếu đúng một.
Bước bot: Hôm nay -> "Căn thiếu thông tin" (db/today.py:230-236, `incomplete_listings_for` :112; nhãn nút bot chưa xác minh, Codex đọc feat_today*). Từng căn: sửa trường thiếu.
Kiểm bắt buộc:
1. Trước: `len(incomplete_listings_for(MG-A)) == 9`; sau 9 lần sửa `== 0`.
2. Mỗi căn: số chạm `<= 3` (kế hoạch mục 1.4: chưa xác minh con số) + DB trường có giá trị.
3. Chỉ có một cách vào danh sách: dòng Hôm nay dẫn đúng tới danh sách đó.
Đột biến: `db.today.incomplete_listings_for` luôn trả danh sách rỗng. Kiểm 1 đỏ.
Ghi chú: `e.py` hiện chỉ gửi 2 trường lên một căn rồi kiểm `updated >= {...}`, giả.

## E10 — Hai nơi sửa cùng căn

Setup: căn L (giá 9.500.000, diện tích 40). Đồng hồ giả: app mở lúc T0 với bản L cũ (đã GET).
Bước: bot sửa giá -> 10.000.000 (T0+0). App (còn mang bản cũ) PUT chỉ `area_m2=45` lúc T0+10s (api.py:419).
Kiểm bắt buộc:
1. Sau lần PUT thứ hai: `price_vnd == 10000000` (không bị xoá) VÀ `area_m2 == 45`; hoặc PUT trả HTTP `409` với body nêu rõ xung đột và DB còn `price_vnd == 10000000`, `area_m2 == 40`. Hai nhánh loại trừ nhau theo đúng một kết quả; Codex ghi nhánh thực tế đo được, không cho chấp nhận cả hai.
2. Nếu PUT gửi cả hai trường (giá cũ 9.500.000 kèm diện tích) thì giá phải không bị ghi lại 9.500.000 mà không cảnh báo.
THIẾU SẢN PHẨM: `update_listing` không có phiên bản hay khoá (api.py:419); gửi cả hai trường sẽ ghi đè giá. Kiểm 2 có thể đỏ.
Đột biến: `db.listing_rules.edit_listing_field` ghi cả đối tượng cũ (lưu lại toàn bộ `parsed` đã đọc trước). Kiểm 1 đỏ.

---

## S1 — Bot: thẻ khách -> căn hợp -> chọn 1 -> gửi

Setup: K1 (đã có ngôn ngữ, nếu có trường) khớp >= 3 căn.
Bước bot: thẻ khách (`_client_detail_kb` feat_clients.py:1147) → nút xem căn hợp (feat_clients.py:1653-1680, `client_match` :2080) → chọn căn (`client_send_listing` :2096) → ngôn ngữ (`s2c_lang`, feat_sendclient.py:365) → gửi/sao chép (`s2c_done` :331, `s2c_copy` :421, `s2c_sent` :527).
Kiểm bắt buộc:
1. Số chạm từ thẻ khách tới tin gửi `<= 3` khi khách đã có ngôn ngữ (mục 4.3).
2. Không có màn chọn ngôn ngữ khi khách đã có ngôn ngữ.
3. DB: `clients.sent_listings` có đúng 1 dòng mới (id căn, `sent_at`) (`db/clients.py record_sent_listings` :610).
4. Tin soạn chứa link `/s/` của L và đúng ngôn ngữ khách.
MÂU THUẪN/THIẾU SẢN PHẨM: không có trường ngôn ngữ khách trong DB; luồng thực tế > 3 chạm. Kiểm 1 và 2 đỏ.
Đột biến: `db.send_rules.record_sent_to_client` không ghi. Kiểm 3 đỏ.

## S2 — App lối B: Chọn 3 căn hợp nhất

Setup: K1 khớp >= 5 căn với điểm khác nhau; 3 căn điểm cao nhất xác định (ghi id vào seed).
Bước app: trang khách → "Gửi căn" (pages-lists.js:216) → "Chọn 3 căn hợp nhất" → "Xem lại" → "Gửi cho khách" (pages-more.js:60-275; `send_clients`/`send_preview`/`create_share` api.py:795-891).
Kiểm bắt buộc:
1. Số chạm `== 6` chính xác.
2. Căn tick sẵn: `selected_ids == top3(K1)` bằng so sánh tập với `db.matching.client_matches(K1)[:3]`.
3. `send_preview` trả HTTP `200`; tin soạn sẵn chứa `/s/<token>`.
4. Share tạo: HTTP `200`; DB `shares` +1 dòng; `sent_listings` +3.
Đột biến: `db.send_rules.send_listing_options` đảo thứ tự (hợp nhất cuối). Kiểm 2 đỏ.

## S3 — App lối A: Chia sẻ trên thẻ

Setup: L sendable, K1.
Bước app: Quản lý căn → "Chia sẻ trên thẻ" → "Tiếp" → chọn khách K1 → "Gửi".
Kiểm bắt buộc: số chạm `== 5`; share `200`; `sent_listings` của K1 +1; link `/s/` đúng L.
Đột biến: `db.send_rules.prepare_send` trả ok với danh sách rỗng. Kiểm "link đúng L" đỏ.

## S4 — App lối C: gửi 1 căn không chọn khách

Setup: L sendable.
Bước app: trang chính → ... → gửi 1 căn không chọn khách.
Kiểm bắt buộc: số chạm `== 4` từ trang chính; tin chào KHÔNG có tên khách (không chứa "Chị"/"Anh" + tên); `sent_listings` mọi khách không đổi (so snapshot trước/sau, đếm hàng `== 0` mới).
Đột biến: `db.send_rules.record_sent_to_client` ghi vào khách mặc định. Kiểm "không ghi" đỏ.

## S5 — Gửi khách tiếng Anh

Setup: K2 đã ghi ngôn ngữ en.
Bước: bot hoặc app gửi 1 căn.
Kiểm bắt buộc: tin tiếng Anh (khớp mẫu tiếng Anh của `db/send_message.py`); không có màn hỏi ngôn ngữ (số màn hỏi `== 0`); `/s/<token>` mở trả HTML có `lang="en"` hoặc chữ tiếng Anh theo token.
MÂU THUẪN/THIẾU SẢN PHẨM: không có trường ngôn ngữ khách; trang review hardcode lang 'vi' (pages-more.js:119). Kiểm đỏ -> THIẾU SẢN PHẨM.
Đột biến: `db.send_message.fill_template` luôn dùng mẫu vi. Kiểm "tiếng Anh" đỏ.

## S6 — MG-F gửi bị khoá

Setup: MG-F gói Free, L, K1.
Bước: bot bấm gửi tin cho khách; app POST `/api/send/listings`.
Kiểm bắt buộc:
1. Bot: `db.gate.feature_refusal("send2client")` có kind `tier_required`; tin có đúng "Gửi tin cho khách cần gói Pro." (db/gate.py:270).
2. App: HTTP `402` (một mã), body `error=="tier_required"`; `/api/client/<id>/matches` cho Free trả `403` (một mã).
3. Có đúng một nút "Nâng cấp" (feat_sendclient.py:210-213, chưa xác minh nhãn); tin nói gói nào mở (Pro).
4. Vẫn sao chép tay được: nút sao chép tay hiện trong cùng màn (chưa xác minh Free dùng được `s2c_copy`).
Đột biến: `db.send_rules.send_refusal` trả None. Kiểm 1 và 2 đỏ.

## S7 — Khách không có căn hợp

Setup: K4 với tiêu chí không căn nào khớp (ví dụ 6PN, 2 triệu).
Bước bot: `_nomatch_content` (feat_clients.py:1524); app: trang matches (pages-more.js).
Kiểm bắt buộc:
1. Màn rỗng có nút "Nới tiêu chí" và nút "Xem tất cả căn còn trống" (kế hoạch); không có câu "Khách chưa có tiêu chí" cho K4 (khách này CÓ tiêu chí).
2. Số nút bước tiếp `>= 1` là sai; đúng là `== 2` nút bước tiếp.
MÂU THUẪN: hai nhãn trên không tồn tại; bot không nút nào ngoài đăng nhóm; web có "Sửa nhu cầu" và h2 "Tất cả căn còn trống". Kiểm 1 đỏ -> THIẾU SẢN PHẨM.
Đột biến: `db.matching.client_matches` trả danh sách căn bất kỳ cho K4. Kiểm "màn rỗng" đỏ.

## S8 — Căn mới khớp 2 khách cũ

Setup: K1, K2 đều khớp căn sắp tạo L2; tạo L2 bằng bot hoặc POST `/api/listing`.
Kiểm bắt buộc: bot gửi MỘT tin gom cả hai khách, mỗi khách một nút gửi (số tin báo `== 1`, số nút gửi `== 2`); sửa L2 lần nữa không gửi thêm tin (số tin báo vẫn `1`).
THIẾU SẢN PHẨM: không có thông báo khớp căn mới trong sản phẩm (tìm `notify`/`new listing match` trong `db/remind*`; chưa xác minh). Kiểm đỏ.
Đột biến: không áp (chưa có hàm); sau khi sản phẩm thêm, bẻ hàm gom tin.

## S9 — Gửi lại căn đã gửi hôm qua

Setup: `sent_listings` của K1 có L với `sent_at` = hôm qua (đồng hồ giả).
Kiểm bắt buộc: màn chọn căn ghi "đã gửi ngày <dd/mm>" cho L; gửi lại KHÔNG bị chặn (HTTP `200`, `sent_listings` +1).
THIẾU SẢN PHẨM: không có chữ "đã gửi ngày" ở đâu (`sent_at` có ở clients.sent_listings). Kiểm đỏ.
Đột biến: `db.send_rules.send_listing_options` bỏ dấu "đã gửi". Kiểm đỏ ngay khi tính năng có.

## S10 — Thứ tự căn ở ba chỗ

Setup: seed S0 (15 căn).
Kiểm bắt buộc: thứ tự id căn ở (a) chọn gửi, (b) chọn đặt lịch, (c) chọn ghi deal, cả bot và API (`forms.js:408 API.listings({limit:30})`), so với thứ tự tham chiếu mục 4.5 (xếp: căn của khách/hợp trước, gần đây sau; chưa xác minh quy tắc chính xác -> Codex đọc mục 4.5). Cặp cùng tòa + cùng giá có gợi ý "cùng toà". Căn thiếu tên tòa vẫn có tên hiển thị.
MÂU THUẪN: lựa chọn đặt lịch và deal đưa căn mới nhất lên đầu (mục 4.5). Vị trí bot cho viewing/deal chưa xác minh.
Đột biến: `db.matching.is_sendable` thêm căn `rented`. Kiểm "chỉ căn sendable" đỏ.

## S11 — Bài đăng sẵn: sao chép bài tiếng Việt

Setup: L có bài vi.
Bước app: trang chính → ... → Bài đăng sẵn (pages-listings.js:99 trỏ `/tools/templates`) → sao chép.
Kiểm bắt buộc: số chạm `== 2` từ trang chính; clipboard (thay bằng cầu fake) nhận đúng nội dung bài vi; haptic thành công gọi 1 lần.
MÂU THUẪN: thực tế 3–4 chạm; hàng "Bài đăng sẵn" dẫn tới `/tools/templates`. Kiểm số chạm đỏ.
Đột biến: `db.listing_rules.read_post` trả bài en. Kiểm clipboard đỏ.

## S12 — Soạn tin cho "Chị Lan" (MG-C)

Setup: hai nhánh. (i) MG-C xưng "chị": soạn tin cho khách "Chị Lan". (ii) MG-A xưng "anh" soạn cho "Chị Lan".
Kiểm bắt buộc: tin soạn dùng `db.send_message.client_pronoun` cho khách (không dùng xưng hô của môi giới cho khách); (i) không xuất hiện "Chị Lan" lặp "chị chị"; (ii) không xuất hiện "anh Lan"/"Chị chị"; chuỗi cuối khớp mẫu mục 4.4.
MÂU THUẪN: kế hoạch dùng MG-C với "Chị Lan" nên lỗi khác giới không thể xuất hiện; ví dụ mục 4.4 là môi giới xưng "anh". Q5 chỉ là đề xuất trong rà soát, chưa là quyết định chủ dự án: ghi MG-C và MG-A, hỏi chủ dự án.
Đột biến: `db.send_message.client_pronoun` trả "anh" cố định. Kiểm đỏ.

---

## Chưa xác minh (Codex phải mở mã trước khi dựng)

- Trường ngôn ngữ khách; nhãn nút bot "Căn thiếu thông tin" (E9); đích liên môi giới sau xoá (E6); thứ tự căn ở chọn lịch/deal của bot (S10); nút "Nâng cấp" trong màn khoá (S6); API `fake_clock`; cách dựng 15 căn mục S0.
## SIMFIX overrides (26/10/2026)

- E3: đổi trạng thái căn sang `rented` là một chạm, không hiện confirm; kiểm app/DB cũ vẫn giữ nguyên.
- S1: giới hạn chạm mới là `<= 6` theo MULTI 23/10; vẫn giữ phép kiểm đỏ khi khách đã có ngôn ngữ mà bot còn hỏi lại.
- O5: mô phỏng đặt `BOT_USERNAME=linh_sim_bot` trong env để kiểm màn chào và đúng một nút mở bot.
