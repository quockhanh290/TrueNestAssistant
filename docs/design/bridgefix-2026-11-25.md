# BRIDGEFIX — hỏi-đáp ngắn trên Zalo/WhatsApp (Khanh quyết 25/11/2026)

Thay quyết định 23/11 "đưa mọi câu sang Zalo". Nguồn: Khanh thử staging 25/11 7:31–7:33 (4 lỗi a–d),
truy nguyên ở ghi chú `bridgefix-nguyen-nhan-25-11.md` + `bridgefix-dinh-dang-zalo-25-11.md`.

## Quyết định của Khanh
- Trên Zalo/WA chỉ còn 3 thứ: **thẻ tóm tắt**, **câu hỏi trường còn thiếu**, **Lưu** (mặc định tự điền
  vẫn giữ). Sửa bài, viết bài đăng, chọn ảnh, mọi chuỗi sau Lưu (Nhập tiếp?, Xong, Xem trong web app…)
  KHÔNG sang Zalo — làm trong mini app.
- Q1: bỏ hẳn "☰ Trang chính" và mọi link mini app/web khỏi tin Zalo/WA.
- Q2: câu còn đi qua cầu mà có "bấm" thì đổi thành "gõ số".
- Q3 "cả hai": mọi tin bot gửi trên Zalo TRÍCH DẪN tin gốc của môi giới mà nó nói tới; môi giới trả lời
  bằng trích dẫn câu hỏi; chỉ một câu đang chờ thì gõ số không trích vẫn nhận; ≥2 câu chờ mà không
  trích → nhắc "hãy trích dẫn câu hỏi". Mỗi tin đánh số lại từ 1 (bỏ đánh số nối tiếp R3 của
  BRIDGEREPLY), không số lồng.
- Q4: ảnh tới sau chữ qua cầu → TỰ GHÉP vào bài mới nhất trong 10 phút + tin báo "Đã ghép N ảnh vào bài …"
  (luật LATEPHOTO 05/11).
- Dùng styles Zalo cho thẻ và câu hỏi (tiêu đề, giá đậm, lựa chọn thành danh sách số).

## F1. Chỉ chép tin được phép (intake/bridge_relay.py)
- `RelayRequest` mặc định KHÔNG chép. Chỉ chép khi tin được đánh dấu bằng
  `bridge_relay.relay_as(kind)` (context manager, ContextVar) ở đúng chỗ gửi:
  - `card`: gửi / sửa thẻ tóm tắt (`_confirm_summary` → sendMessage/editMessageText);
  - `ask_field`: câu hỏi trường thiếu (nhánh cầu ở `feat_intake.py:5091`, từng trường một);
  - `saved`: lưu xong. Cầu gửi đúng một câu ngắn `Đã lưu ✅ {tiêu đề}` (không lựa chọn, không link),
    dù bot Telegram sửa thẻ thành "Đã lưu ✅ … Nhập tiếp?" kèm nút;
  - `photo_merged`: tin báo ghép ảnh (F7);
  - `text_wait`, `review_sent`, `dup_review`: các tin báo ở F10 (Khanh chốt K1–K3 ngày 25/11).
- Lựa chọn trong tin được chép chỉ giữ nút có `callback_data` bắt đầu bằng một tiền tố trong
  `BRIDGE_OPTION_PREFIXES` (Lưu: `cfm:save:`; trả lời trường thiếu: tiền tố nút của `_ask_missing`).
  Nút url/web_app bỏ hết (không còn dòng "nhãn: url"). `menu:*` bỏ.
- Đánh số lại từ 1 trong mỗi tin (bỏ dời số R3). Nhãn có sẵn số đầu ("1. Căn…") bỏ phần số đó.
- Không đánh dấu → không chép, kể cả khi phiên cầu đang mở.

## F2. Trích dẫn tin gốc (Q3 vế 1)
- Lô forward từ cầu mang `src_ref` = mã để trích tin gốc của môi giới:
  Zalo: `quoteData` (JSON) của tin chữ của bài (không có chữ thì tin ảnh đầu); WA: `wamid` tin gốc.
  Đi: `bridge.js`/`core.js` → `pyio.forwardPost` → `save_cli` → `bridge_save.forward_to_bot(..., src_ref=)`
  → payload outbox → `handle_bridge_forward` ghi `bridge_source(broker_id, channel, tg_message_id, src_ref,
  created_at)` cho mọi tin gốc nó đăng lại trong chat Telegram.
- Hàng `bridge_relay_out` thêm cột `quote_ref TEXT`. Lấy theo thứ tự:
  1. tin bot gửi có `reply_to_message_id` / `reply_parameters.message_id` trỏ tới một tin trong
     `bridge_source` → `src_ref` đó;
  2. sửa tin (cùng `tg_message_id`) → `quote_ref` của hàng trước của tin đó;
  3. còn lại → `src_ref` mới nhất của môi giới + kênh trong phiên.
- Zalo `core.tick` gửi `deps.send(z, text, quote, styles)` với `quote = JSON.parse(row.quote_ref)`;
  WA `wa_send_text(phone, text, quote_msg_id=row.quote_ref)`. `quote_ref` không bao giờ ghi log.

## F3. Ghép câu trả lời (bridge_save.answer_to_bot) — thay R4 của BRIDGEREPLY
Kiểm cũ giữ nguyên. "Câu đang mở" giữ định nghĩa R2. "Bản mới nhất" của một hàng = hàng mới nhất cùng
môi giới + kênh + `tg_message_id`.
1. Có trích dẫn khớp `ext_msg_id` → câu được trích = **bản mới nhất** của hàng khớp.
   - Số, bản mới nhất đang mở và có số đó → callback (`why` không có).
   - Số, bản mới nhất đã đóng / không còn lựa chọn → nhắc `Câu hỏi đó đã xong rồi ạ.` (`why=quoted_closed`).
   - Số không thuộc câu → nhắc kèm danh sách lựa chọn của câu đó (`why=number_not_in_quoted`).
   - Chữ → `kind=text`, `tg_message_id` = của câu được trích.
   - Không khớp hàng nào → như không trích (`quote=unmatched`).
2. Không trích, số: đúng 1 câu mở có số đó và chỉ có 1 câu mở → callback. ≥2 câu mở →
   nhắc `Đang có {k} câu hỏi chờ. Anh/chị trả lời bằng cách trích dẫn đúng câu hỏi rồi gõ số nhé.`
   (`why=need_quote`). 1 câu mở mà số không thuộc → nhắc kèm lựa chọn (`why=number_not_in_quoted`).
   0 câu mở → `text`.
3. Chữ không trích → `text` như cũ.
- Nhắc: hàng không lựa chọn, `tg_message_id NULL`, không chép qua Telegram. Kết quả
  `{"ok":True,"kind":"remind","quote":…, "why":…}`. Log cầu: `bridge answer kind= quote= why=`.
- Callback thành công → `answered_at` như cũ.

## F4. Chép editMessageReplyMarkup
Bot đổi/gỡ nút của một tin đã có hàng cầu → ghi hàng thay (chữ của hàng trước, lựa chọn mới đã lọc,
`sent_at` = ngay lúc ghi, KHÔNG gửi sang Zalo). Câu cũ thôi mở; số cũ không còn ăn vào callback chết.

## F5. Câu trả lời chữ có trích dẫn → reply_to_message
`handle_bridge_answer` kind `text` có `tg_message_id` → tin giả có `reply_to_message`
`{message_id: tg_message_id, from: bot (is_bot True), chat}` để đường bổ sung thẻ (`bot.py:1022-1034`)
chạy như vuốt-trả-lời trên Telegram.

## F6. Callback giả không gọi answerCallbackQuery
`RelayRequest.do_request`: endpoint `answerCallbackQuery` có `callback_query_id` bắt đầu `bridge:` →
trả `(200, b'{"ok":true,"result":true}')`, không gọi delegate.

## F7. Ảnh tới muộn qua cầu tự ghép (Q4)
Album/ảnh forward không chữ có `forward_origin.hidden_user.sender_user_name` ∈ nhãn cầu
(`feat_bridge.SOURCE_LABELS`) và phiên cầu đang mở → không hỏi "ghép vào bài nào"; ghép vào **bài mới
nhất ≤ 10 phút** của môi giới (nháp chờ ảnh, thẻ đang chờ Lưu, hoặc căn vừa lưu) theo đường LATEPHOTO
có sẵn; gửi (đánh dấu `photo_merged`) `Đã ghép {N} ảnh vào bài {tiêu đề}.`. Chỉ tự ghép khi đúng 1 ứng viên ≤ 10 phút; ca khác theo ba mức F10 (câu Có/Không hoặc Cần xem), không bao giờ
hỏi danh sách "ghép vào bài nào" trên cầu. Thẻ đang chờ thì cập nhật (sửa thẻ, `card`) để số ảnh mới hiện trên Zalo.

## F8. Câu chữ + styles
- Bộ dựng chữ cho cầu (một hàm, dùng cho Zalo và WA) nhận (chữ đã bóc HTML, lựa chọn) → (chữ, styles):
  bỏ dòng "↗️ (chuyển tiếp từ …)"; đổi câu còn chữ "bấm" (liệt kê trong báo cáo lượt) sang "gõ số";
  bỏ 👆👇; khối lựa chọn = dòng `Gõ số để chọn:` rồi mỗi dòng `{n}. {nhãn}`.
- styles `[start, len, st]`, offset theo **UTF-16 code unit** trên chuỗi NFC: dòng đầu `b`; phần giá trị
  sau "Nhãn: " của dòng thẻ `b`; dòng "💰 Giá" `b` cả dòng; `Gõ số để chọn:` `f_13`+`i`; `{n}.` `b`;
  `<b>/<i>/<u>/<s>` HTML của bot → `b/i/u/s`. Màu chỉ: "còn thiếu" `c_db342e`, "Đã lưu ✅" `c_15a85f`.
- Styles chỉ bật khi `BRIDGE_ZALO_STYLES=1` (mặc định tắt, điều phối duyệt 25/11); tắt thì chữ gửi đi
  vẫn theo F1/F8 (bỏ link, đổi "bấm") nhưng không kèm styles và WA không có `*…*`. Tối đa 2 màu.
- Cột `styles_json`. Zalo gửi `{msg, quote, styles}`; lỗi khi có styles → gửi lại chữ trần một lần,
  log `bridge send styles=fallback`. WA: cùng đoạn `b` → `*…*`, `i` → `_…_`, bỏ màu/cỡ.
- Chữ cuối cùng trên Zalo/WA không có: "bấm", "👆", "👇", "http", "Trang chính", "mini app",
  "web app", "Telegram" (trừ câu `dup_wait`).
  Ngoại lệ (Khanh 26/11, BRIDGEOPEN): câu nhắc "N căn chờ hoàn tất" có chữ "mini app"; khi chỉ còn 1 căn, câu nhắc
  kèm link `t.me/<bot>?startapp=cx` (bridgeopen-2026-11-26.md mục Bổ sung).

## F9. Log
- `bot.on_text`: mỗi tin chữ một dòng `intake route uid=… action=<nhánh>` (nhánh đầu tiên khớp, hoặc
  `route_action`). Không in nội dung.
- Lý do nhắc như F3.

## F2b. Bot trích câu trả lời của môi giới (Khanh làm rõ Q3, 25/11)
Nguyên văn: "Bot trích tin môi giới / Bot trích cho môi giới trả lời". Cả hai chiều trích do BOT làm.
- `answer_to_bot` nhận thêm `src_ref` của chính tin trả lời (Zalo quoteData / WA wamid) và ghi vào
  `bridge_source` như một tin gốc (tg_message_id = id tin giả nếu là chữ, NULL nếu là số → callback).
- Luật F2 bước 3 đổi thành: **tin tới mới nhất của môi giới** trong phiên (bài forward HOẶC câu trả lời)
  → `src_ref` đó. Bước 2 (sửa tin) chỉ kế thừa khi không có tin tới nào mới hơn hàng trước.
  Nghĩa là: "Đã ghi giá 12tr" / câu hỏi kế tiếp / thẻ sửa lại sau câu trả lời đều trích câu trả lời.
- Nhắc ≥2 câu chờ (F3 why=need_quote): gửi **mỗi câu chờ một tin nhắc**, trích chính câu hỏi đó của
  bot (Zalo: quote dựng từ hàng cầu đã gửi — `ext_msg_id`, chữ đã gửi, giờ gửi, uid của tài khoản cầu;
  WA: context = `ext_msg_id`). Tin nhắc: `Câu này đang chờ anh/chị trả lời — trả lời vào đây giúp em nhé.`
  Dựng quote cho tin của chính tài khoản cầu trên Zalo là CHƯA CHỨNG MINH; thiếu dữ liệu dựng quote →
  gửi một tin nhắc trích tin môi giới vừa gửi, liệt kê tiêu đề các câu chờ, log `why=need_quote quote=self_unavailable`.
- Môi giới không bắt buộc trích: luật F3 giữ nguyên.

## F10. Không chắc thuộc bài nào → Cần xem (Khanh 25/11)
Nguyên văn: "Nếu tin nào nhận từ cầu zalo mà ko chắc chắn thì cho vào mục cần xem, tin ở zalo và ở đó cho
môi giới chọn tin/ảnh để ghép lại". "Bài mở" = nháp chữ chờ ảnh, ảnh chờ chữ, thẻ chờ Lưu, hoặc căn vừa
lưu của môi giới, tạo/sửa ≤ 10 phút trước.

Ba mức (Khanh chốt 25/11 sau khi xem mẫu 09; ngưỡng gợi ý Khanh chốt = 10 phút). Hằng:
`BRIDGE_JOIN_SURE_S = 600`, `BRIDGE_JOIN_SUGGEST_S = 600` (hai hằng riêng để đổi sau). Giữ log
`bridge join gap_s=… level=…` để đo lại khoảng cách chữ–ảnh thật sau 1 tuần staging.
- **Chắc**: đúng 1 ứng viên trong 10 phút → tự ghép + báo.
- **Có gợi ý**: ≥2 ứng viên trong 10 phút → gợi ý ứng viên GẦN NHẤT theo giờ nhận; hỏi Có/Không trên cầu
  (đánh dấu `join_ask`, câu hỏi-đáp ngắn: đánh số từ 1, luật trả lời F3), bot trích tin gốc của BÀI ĐƯỢC GỢI Ý:
  vi `Ghép {N} ảnh này vào bài «{tiêu đề ≤ 40 ký tự}…»?` + `1. Có` `2. Không`;
  en `Add these {N} photos to the post «{title}…»?` + `1. Yes` `2. No`.
  Chữ tới sau ≥2 mục ảnh: vi `Ghép tin này vào {N} ảnh nhận lúc {HH:MM}?` / en `Add this message to the {N} photos received at {HH:MM}?`.
  Có → ghép, báo `Đã ghép …`, rồi thẻ (trích câu trả lời của môi giới, F2b). Không → Cần xem + tin báo
  `Dạ, em đã đưa {N} ảnh này vào mục Cần xem trong TrueNest để anh/chị ghép.` (en `OK — I've put these {N} photos in Needs review in TrueNest for you to match.`).
  Câu hỏi chưa trả lời: ảnh/chữ vẫn nằm ở Cần xem (có gợi ý F11); trả lời sau vẫn ghép được trong 24 giờ (hết hạn câu theo R2).
- **Không gợi ý**: không ứng viên nào trong 10 phút (kể cả bài cách 10–60 phút) → Cần xem + 1 tin báo (`review_sent`), không hỏi.
"Ứng viên" của ảnh = bài có chữ (nháp chữ chờ ảnh, thẻ chờ Lưu, căn nháp/vừa lưu) nhận TRƯỚC ảnh; của chữ =
mục ảnh chờ chữ nhận trước chữ. Giờ = `created_at` trong DB.
- Ghi chú mẫu: ảnh `09-…goi-y-co-khong` vẽ chữ 07:09 → ảnh 07:32 (23 phút); theo ngưỡng 10 phút ca đó giờ là
  "không gợi ý" (Cần xem, như 09c). Câu chữ của 09/09d/09e vẫn đúng cho ca ≥2 bài trong 10 phút; không dựng lại ảnh.

| Ca (chỉ tin tới từ cầu) | Mức | Zalo nhận |
|---|---|---|
| Chữ + ảnh cùng một lô forward | chắc | thẻ |
| Ảnh tới, đúng 1 bài chữ ≤10 phút (ca sáng 25/11: 44 giây) | chắc | `Đã ghép N ảnh…` rồi thẻ |
| Chữ tới, đúng 1 mục ảnh ≤10 phút (vd chữ 07:40 sau ảnh 07:32) | chắc | `Đã ghép…` rồi thẻ |
| Ảnh tới, ≥2 bài chữ ≤10 phút | gợi ý (gần nhất) | câu Có/Không |
| Ảnh tới, không bài chữ nào ≤10 phút (kể cả bài cách 10–60 phút) | không | tin báo Cần xem |
| Chữ tới, không ảnh nào (K1) | chờ | NGAY `text_wait`; ảnh ≤10 phút → chắc; quá 10 phút → tin báo Cần xem (chữ); ảnh tới sau đó → Cần xem (ảnh), không hỏi |
| Lưu bị chặn vì trùng căn (K3) | không | tin báo trùng (`dup_review`), mục vào nhóm trùng |
| Tin forward thường từ Telegram (không qua cầu) | — | KHÔNG đổi |

- Ảnh lạc từ cầu luôn vào `paste_photo_holds` với `suggested_listing_id NULL` (để `review_queue.attach`
  ghép được vào căn HOẶC nháp chữ chờ ảnh), không vào nháp ảnh chờ chữ — vì Cần xem hiện chỉ ghép
  ảnh lạc vào bài; nháp ảnh chờ chữ chỉ nhận chữ gõ tay, không ghép được với một nháp chữ có sẵn.
- Tin báo (đánh dấu `review_sent`, không lựa chọn, không link, trích tin gốc):
  - ảnh: vi `Em chưa chắc {N} ảnh này thuộc bài nào, đã đưa vào mục Cần xem trong TrueNest để anh/chị ghép.`
    en `I'm not sure which post these {N} photos belong to, so I've put them in Needs review in TrueNest for you to match.`
  - chữ: vi `Em chưa chắc tin này đi với ảnh nào, đã đưa vào mục Cần xem trong TrueNest để anh/chị ghép.`
    en `I'm not sure which photos go with this message, so I've put it in Needs review in TrueNest for you to match.`
  - nhận chữ chờ ảnh (`text_wait`, K1): vi `Đã nhận tin, anh/chị gửi ảnh trong 10 phút nhé.`
    en `Got your message — please send the photos within 10 minutes.`
  - trùng khi Lưu (`dup_review`, K3): vi `Tin này giống một căn đã có, em đã đưa vào mục Cần xem trong TrueNest để anh/chị chọn giữ hay cập nhật.`
    en `This post looks like a home you already have, so I've put it in Needs review in TrueNest for you to keep or update.`
  - Ngôn ngữ theo ngôn ngữ của môi giới như các tin bot khác. Mọi tin báo trích tin gốc.
- Quá 10 phút không ảnh (K1): một việc chạy theo giờ (job_queue, nhịp ≤ 1 phút) tìm nháp chữ từ cầu đã gửi
  `text_wait`, chưa có ảnh, quá 10 phút, chưa báo → gửi tin báo Cần xem (chữ) đúng 1 lần (đánh dấu đã báo
  trong DB, sống qua khởi động lại). Nháp vẫn nằm ở Cần xem như hôm nay.
- K2 (Khanh xác nhận, rồi sửa 25/11): đúng 1 ứng viên ≤10 phút → tự ghép; còn lại theo ba mức ở trên.
- K3 thay giả định `dup_wait` ở F1: bỏ `dup_wait`, dùng `dup_review`; bỏ ngoại lệ "Telegram" ở F8.
- Phần màn Cần xem (gợi ý ghép theo giờ nhận, chọn sẵn) chờ Khanh duyệt mẫu
  `ui/mock-bridge-canxem-2026-11-25/` — KHÔNG nằm trong lượt code cầu này.

### Cần xem hôm nay đã nhận tin từ cầu chưa (ĐÃ ĐỌC CODE)
- Có, gián tiếp: `feat_bridge.handle_bridge_forward` đăng lại tin cầu thành tin forward trong chat Telegram
  (hidden_user "Zalo"/"WhatsApp"), nên đi đúng đường intake thường; nguồn ghi vào `forward_source`
  (`core/utils.py:461 get_forward_source`).
  - Chữ chưa có ảnh → `db.keep_buffer` (`db/paste_drafts.py:865`) → nháp chờ ảnh → Cần xem mục "hold"
    (`intake/review_queue.py:165-177`, có `source` = "Zalo").
  - Ảnh chưa có chữ → nháp ảnh chờ chữ → mục "photohold" (`review_queue.py:178-183`).
  - Ảnh lạc có căn gợi ý → `_store_stray` → `paste_drafts.store_stray_photos` (`feat_intake.py:773-785`,
    `db/paste_drafts.py:1067`) → mục "stray" (`review_queue.py:184-195`). Hàm này luôn cần `listing_id`
    gợi ý; nhóm "straypick" (không gợi ý) có trong màn nhưng đường cầu chưa ghi vào.
  - Hạn giữ: `PASTE_DRAFT_TTL = 5 ngày` (`db/paste_drafts.py:10`), không phải 3 ngày như ghi nhớ cũ.
- Cái THIẾU hôm nay: ca ảnh tới khi có ≥1 nháp chữ thì bot hỏi trong chat "ghép vào bài nào"
  (`feat_intake.py:2059-2063` → `_ask_forward_text_choice`) — đúng câu đi sang Zalo thành danh sách lồng.

## F11. Màn Cần xem: gợi ý ghép theo giờ nhận (Khanh duyệt mẫu 25/11)
Mẫu: `ui/mock-bridge-canxem-2026-11-25/` (nguồn HTML; ảnh dựng bằng `shoot.py`), ghi duyệt ở
`docs/design/v3-page-map-2026-11-23.md`. Code: `intake/review_queue.py`, `api_canxem.py`,
`webapp/static/v3/pages-canxem.js` (+ `api` v3 nếu cần hàm mới). Đúng luật kiến trúc v3 (màu chỉ token, không fetch ngoài api, 4 trạng thái).
- Mục ảnh lạc (`kind=stray`) và mục ảnh chờ chữ: `list_items` thêm `suggest` =
  `{"target_kind": "hold"|"listing", "target_id": …, "gap_s": int, "label": …}` = ứng viên GẦN NHẤT theo giờ nhận trong
  `BRIDGE_JOIN_SUGGEST_S` (10 phút) TRƯỚC ảnh (cùng hàm chọn ứng viên với F10, một chỗ); không có thì `suggest: null`
  và `no_suggest_reason` = `{"nearest_gap_s": int|None, "count": số bài trong cửa sổ}`. Giờ dùng là giờ
  nhận lưu trong DB (`created_at`), không phải giờ máy khách.
- `get_item` của mục đó thêm `timeline`: các khối chữ/ảnh của môi giới nhận trong 60 phút quanh mục (chỉ để hiển thị dòng thời gian, không phải ngưỡng gợi ý)
  (mới nhất ≤ 10 khối), mỗi khối `{block_kind:"text"|"photos", kind, id, received_at, source, title,
  photo_count, thumbs}`; và `targets`: các bài ghép được (nháp chữ, căn nháp, căn vừa lưu ≤ 24 giờ,
  "bài mới chỉ có ảnh"), mục gợi ý đứng đầu có `suggested: true`.
- Hành động "Ghép vào bài" dùng `review_queue.attach` có sẵn (target hold/listing); "bài mới chỉ có ảnh" →
  hành động mới `new_post` (giữ ảnh thành nháp ảnh chờ chữ). Thành công → trả `{"ok":True,"listing_id"|"hold_id"}`;
  màn hiện thẻ "Đã ghép N ảnh vào …" + nút "Mở căn nháp" (mẫu 03), mục biến khỏi danh sách.
- Danh sách: nhóm "Ảnh chờ chọn bài" đầu tiên; mục từ cầu có nhãn nguồn (`source`) + giờ nhận; mục có
  gợi ý ghi "Bot gợi ý sẵn · sau bài … {gap}" (mẫu 01).
- Màn ghép (mẫu 02/02b/04): dòng thời gian; chạm khối mở bảng chọn bài dưới đáy, bảng có nút "Chọn bài này";
  nút đáy duy nhất "Ghép vào bài", tắt khi chưa chọn (ca không gợi ý, mẫu 04 kèm lý do khoảng cách).
- Ngôn ngữ: chuỗi giao diện theo bộ chuỗi v3 hiện có (vi; en nếu bộ chuỗi có en).

## Ngoài phạm vi
Không đổi giao diện Telegram, không đổi luật intake cho tin forward thường, không đổi nhịp job.

## Cổng
Test chấp nhận lượt này (viết trước, Codex không sửa) + test BRIDGEREPLY đã sửa theo F1/F3 (đánh số từ 1,
luật trích dẫn mới) + test cầu cũ + tầng nhanh + `tests/ -n 4` không thêm đỏ so với main.
Sau deploy staging: Khanh thử lại đúng ca 25/11 trên điện thoại.
