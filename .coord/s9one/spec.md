# S9ONE — kết buổi xem bằng [Xong] hoặc 2 phút sau lần chạm cuối: đặc tả (07/11/2026)

Nguồn: popup chủ dự án 07/11 sau lần thử máy thật run7-s9 (`.coord/clientbot/tgtrial-renter/run7-s9/report.md` ở cây
TrueNestAssistant); đặc tả S9 gốc `.coord/clientbot/s9-spec.md`; câu chữ duyệt `s9-wording-draft.md`; memory
project-s9-debrief-decisions-04-11. Luật repo: CLAUDE.md, `D:\TrueNest\codex_rules.md` (R1–R26), bot = web một hàm chung.
Nhánh `s9one` tách từ main 99da65c.

## 0. Lỗi đã thấy trên máy thật (đã xác minh, 07/11)
Buổi xem 1 căn. Khách bấm [Ưng] → tin hỏi sửa thành bước tuỳ chọn có [Căn tiếp ›]. Cùng lúc `record()` thấy mọi căn
của buổi đã có verdict nên xếp ngay tin môi giới (môi giới nhận sau 2 giây), và tick 30 giây sau gửi tin kết cho khách
(27 giây). Điểm cộng/trừ (tag, ví dụ "Đúng như ảnh") khách chạm sau đó vẫn lưu vào `renter_debrief` nhưng không còn
tới môi giới; nút [Căn tiếp ›] vẫn nằm trên tin dù không còn căn nào. (Ghi chú tự do vẫn không bao giờ tới môi giới, S9.)
Cơ chế trong code: `renter_debrief.record()` gọi `_broker_summary()` ngay khi đủ verdict; `renter_notify.plan()` xếp
`notice:debrief_done` ngay khi `done_state()` đúng; `feat_renter._debrief_optional()` luôn vẽ [Căn tiếp ›].

## 1. Phạm vi
Làm: nút [Xong] ở căn cuối của buổi xem (bot + mini app); "đóng buổi xem" là sự kiện duy nhất xếp tin môi giới và (khi
đủ điều kiện S9) tin kết cho khách; tự đóng sau 2 phút kể từ lần chạm cuối; mỗi tin đúng một lần.
Không làm: đổi câu chữ cũ, đổi luật hỏi/nhắc, đổi luật `done` của trang, đổi tin môi giới ngoài thời điểm gửi, phạt
độ tin cậy, đàm phán, giá thị trường.

## 2. Luật
1. **Căn cuối của buổi xem** = căn vừa được trả lời mà sau đó mọi căn khác của cùng buổi (cùng viewing_id) đều đã có
   verdict. Buổi 1 căn thì căn đó luôn là căn cuối.
2. **Bước tuỳ chọn** (sau Ưng / Không ưng / Có thể chốt): căn chưa phải căn cuối giữ nguyên [Căn tiếp ›]; căn cuối thay
   [Căn tiếp ›] bằng [Xong] ở đúng chỗ đó (cùng hàng với [Gõ thêm ghi chú]). Nút tag và [Gõ thêm ghi chú] giữ nguyên.
3. **Đóng buổi xem** xảy ra ở lần đầu tiên của một trong ba việc:
   - (a) khách bấm [Xong] (bot) hoặc nút đáy [Xong] (mini app);
   - (b) khách chọn lý do "Không xem được" cho căn cuối (Tự áp 5);
   - (c) tick thấy mọi căn của buổi đã có verdict và `now >= lần chạm cuối + 120 giây`.
   **Lần chạm cuối** = `MAX(renter_debrief.updated_at)` của buổi đó. Mọi lần ghi qua `record()` (verdict, bật/tắt tag,
   ghi chú, lưu từ mini app) đều dời mốc, vì `record()` đã đặt `updated_at = now`.
   - (d) **buổi trả lời dở** (ít nhất một căn có verdict, còn căn chưa có): tick thấy `now >= lần chạm cuối + 7200
     giây` (2 giờ) → đóng với how='partial' (chủ dự án quyết popup 07/11, câu 2).
   Buổi chưa có căn nào được trả lời thì không tự đóng (không có lần chạm; luật hỏi/nhắc S9 cũ áp dụng).
4. **Khi đóng** (một lần duy nhất mỗi viewing_id, trong một giao dịch):
   - ghi dòng đóng (mục 3);
   - xếp tin môi giới `renter_debrief_summary` cho môi giới của buổi đó, dựng nội dung **lúc đóng** từ verdict + tag
     hiện tại (vì vậy tag chạm trước khi đóng có mặt); `next_try_at = now`. Đóng dở (2.3d): mỗi căn của buổi vẫn một
     dòng; căn chưa trả lời ghi `• <tên căn> — khách chưa trả lời` (khoá mục 7) thay cho nhãn verdict;
   - nếu `finished(request)` (mục 4) đúng thì xếp `notice:debrief_done` qua `renter_notify._add` (ref = request_id như
     cũ, chống trùng bằng `renter_notice_log`), `next_try_at = now`.
5. **Sau khi đã đóng**: bấm [Xong] lần nữa (tin cũ vẫn còn nút) → không xếp gì, sửa tin thành `debrief_thanks`, bỏ hết
   nút. Chạm tag sau khi đóng vẫn lưu vào `renter_debrief` (như hiện nay) nhưng không gửi lại tin nào.
6. Người khác bấm [Xong] → `_stale`, không đổi gì.

## 3. Dữ liệu (migration trong db/renter.py)
Bảng mới `renter_debrief_closed(viewing_id TEXT PRIMARY KEY, request_id TEXT NOT NULL, broker_id INTEGER NOT NULL,
closed_at REAL NOT NULL, how TEXT NOT NULL CHECK (how IN ('done','reason','auto','partial','none')))`.
Đóng how='none' không xếp tin môi giới.
Đóng = `INSERT OR IGNORE`; chỉ lời gọi có `rowcount = 1` mới xếp tin (chống bấm đúp, chống tick và Xong cùng lúc).
Không dùng `renter_message_queue.next_try_at` làm mốc 2 phút (lý do ở Tự áp 1).

## 4. Hàm chung (renter_debrief.py — bot, web và tick chỉ gọi các hàm này)
- `record(..., finish=False)`: như cũ nhưng **bỏ lời gọi `_broker_summary()` ở cuối**. Sau khi ghi: nếu verdict là
  `not_viewed` và căn này là căn cuối → đóng với how='reason'; nếu `finish=True` và mọi căn của buổi đã có verdict →
  đóng với how='done'; `finish=True` khi buổi còn căn chưa trả lời thì không đóng (vẫn trả 200 và lưu câu trả lời).
- `finish(tg_id, request_id, home_key, now, path=None) -> (body, status)`: kiểm chủ (404 như record), tìm buổi của căn,
  đóng với how='done' nếu đủ verdict. Trả `{"ok": True, "closed": bool, "already": bool}`.
- `close_due(conn, request_id, now) -> int`: tự đóng các buổi đủ điều kiện 2(c) hoặc 2(d); gọi trong `renter_notify.plan()` cho
  mọi yêu cầu có buổi booked, **trước** đoạn xếp `notice:debrief_done`.
- `is_last(conn, viewing_id, listing_id)`: luật 2.1, dùng chung cho bot (chọn nút) và web (trường `last` nếu cần).
- `finished(conn, request_id, now)` = mọi buổi đã tới giờ hỏi đều **đã đóng (kể cả đóng dở) hoặc đã hết lượt nhắc**,
  **và** không còn buổi booked nào có slot_at > now. (Không đòi đủ verdict nữa, để tin kết của khách đi được sau khi
  đóng dở.)
  **Buổi chưa trả lời căn nào** (chủ dự án quyết popup 07/11, sau soát chéo G12): không chặn tin kết của khách sau khi
  đã hết lượt nhắc S9 (đúng 1 lần nhắc). "Hết lượt nhắc" = tin `notice:debrief_remind` của buổi đã gửi (`sent_at`) và đã
  qua 2 giờ mà buổi vẫn chưa có câu trả lời nào (Tự áp 14). Lúc đó ghi dòng đóng how='none'. Tin kết chỉ liệt kê căn
  đã trả lời (của các buổi khác); môi giới của buổi chưa trả lời KHÔNG nhận tin (như luật cũ). Nếu khách trả lời sau
  lần nhắc trong 2 giờ đó thì buổi theo luật thường (2 phút / 2 giờ).
  `done` của trang giữ nguyên nghĩa cũ (đủ verdict, không còn buổi tương lai) để màn tóm tắt mini app không đổi.
- `page()` thêm `viewings[].closed: bool` và `finished: bool`.
- `_broker_summary()` giữ luật INSERT OR IGNORE; chỉ được gọi từ hàm đóng; bỏ điều kiện "đủ mọi căn" và thêm dòng
  "khách chưa trả lời" cho căn chưa có verdict. Câu mở đầu theo salefix B8: `seen` = số căn đã trả lời khác
  not_viewed, `total` = mọi căn của buổi; seen = total → câu thường, 0 < seen < total → câu partial, seen = 0 → câu none.
- `summary_lines()` (tin kết của khách) không đổi: chỉ liệt kê căn đã trả lời.

## 5. Bot (feat_renter.py)
- `_debrief_optional()`: nút cuối hàng là [Xong] (`debrief_finish`, callback `rb:dx:<tail>:<home_key>`, ≤ 64 byte) khi
  `is_last`, ngược lại [Căn tiếp ›] như cũ. Buổi đã đóng thì vẫn hiện [Xong] (bấm vào chỉ dọn nút, luật 2.5).
- Nhánh mới `dx`: kiểm chủ như `dv`; gọi `renter_debrief.finish`; luôn sửa tin thành `debrief_thanks`, không nút.
- `dr` ở căn cuối: `record` tự đóng (luật 2.3b); tin sửa thành `debrief_thanks` không nút (như hiện nay).
- `dn` khi mọi căn đã có verdict (khách đã trả lời nốt trên web): sửa thành `debrief_thanks` + [Xong] nếu buổi chưa
  đóng, không nút nếu đã đóng.
- Tin kết cho khách vẫn do `feat_renter_outbox` dựng (`notice:debrief_done`, không đổi nội dung, 2 nút). Được phép sửa
  tại chỗ tin đang bấm thành tin kết thay vì gửi tin mới, miễn mỗi yêu cầu chỉ một tin kết (test đếm cả hai đường).
- `renter_notify._still_due` của `notice:debrief_done`: dùng `finished` thay `done`.
- Giờ yên lặng: `notice:debrief_done` xếp do đóng kiểu done / reason / auto mang payload `{"tap": true}` và được miễn
  dời 22:00–07:00 giống `renter_prep.SOON_KIND` ở hai chỗ (`outbox_batch` quiet_due và retry) — Tự áp 7; đóng dở
  (partial) không mang cờ này, theo giờ yên lặng thường — Tự áp 13.

## 6. Mini app
- API: `POST /api/renter/debrief/{request}` nhận thêm `finish`: chỉ JSON `true`/`false` hoặc không có trường; mọi kiểu
  khác (`"true"`, `1`, `"yes"`) → 400 bad_field, kiểm **trước** khi ghi (không ghi gì, buổi không đóng) →
  `record(..., finish=...)`. `finish: true` ở căn chưa phải căn cuối vẫn là một lần lưu bình thường (200, câu trả lời
  được lưu, buổi không đóng). Không thêm route mới (allowlist tests/test_backend_hardening.py không đổi).
- `pages-debrief.js`: ở bước detail, nếu căn đang mở là căn cuối của buổi (mọi căn khác cùng `view` đã có verdict) thì
  nút đáy duy nhất đọc `t('debrief_finish')` và `saveAndAdvance` gửi `finish: true`; còn lại đọc `t('debrief_next')`
  như cũ. Lý do "Không xem được" ở căn cuối không cần cờ (máy chủ tự đóng). Không viết chữ "Xong"/"Done" trong mã.
- Mọi luật CLAUDE.md cũ của trang giữ nguyên (token màu, api.js, lớp bọc, 4 trạng thái, 390px).

## 7. Câu chữ
Một khoá mới trong `renter_text.DEBRIEF_KINDS`: `debrief_finish` — en **"Done"**, vi **"Xong"** (chủ dự án đặt tên
nút). ru/zh/ko: Codex dịch theo luật 5 ngôn ngữ (en là chuẩn), không chỗ trống.
Một khoá mới trong `BROKER_VIEWING_TEXT` (tin môi giới chỉ tiếng Việt như các khoá cùng bảng): `debrief_no_answer` —
en nháp **"no answer yet"**, vi **"khách chưa trả lời"**. Dòng: `• {tên căn} — khách chưa trả lời`.
Không đổi khoá nào khác.

## 8. Tệp được sửa
renter_debrief.py, db/renter.py, renter_notify.py, feat_renter.py, webapp/api_renter.py,
webapp/static/v2/pages-debrief.js, renter_text.py. `feat_renter_outbox.py` chỉ khi cần cho việc sửa tại chỗ.
Không đụng: tests/acceptance/s9one/ (test chấp nhận, Codex không sửa), feat_renter_dispatch.py, tin môi giới khác.

## 9. Test cũ được phép đổi (chỉ thêm bước đóng, không đổi điều được kiểm)
Đo trên code hiện tại: các test này giả định tin môi giới / tin kết đi ngay khi đủ verdict.
- `tests/acceptance/s9/test_s9_messages.py::test_the_end_message_comes_once_with_more_homes_and_stop` — đổi
  `+60` thành ≥ `+125` giây (hoặc lần POST cuối gửi `finish: true`).
- `tests/acceptance/s9/test_s9_messages.py::test_the_broker_gets_one_summary_of_their_own_homes_when_all_are_answered`
  — sau `answer_all(... "disliked" ...)` thêm bước đóng (POST `finish: true` hoặc tick sau 125 giây) trước khi đếm.
- `tests/acceptance/s9/test_s9_noname.py::test_nameless_request_records_answers_and_summary` — thêm bước đóng.
- `tests/acceptance/salefix/test_salefix_b8_debrief_summary.py` — các test có căn cuối không phải not_viewed
  (`test_everything_seen_keeps_the_plain_sentence`, `test_a_renter_without_a_name_is_not_a_dash`, và test nào khác
  đỏ vì lý do này): thêm bước đóng vào `answer()` dùng chung.
Mọi test khác nhắc `debrief` (s9, salefix a2/b8, c2, cb3_gate_r4) phải xanh không sửa. R26: chạy từng tệp.

## 10. Test chấp nhận (tests/acceptance/s9one/, coordinator viết 07/11, Codex không sửa)
- `s9one_harness.py`: `booked_one` (buổi 1 căn), `booked_two` (buổi 2 căn), `Session` đếm mọi tin khách thấy (gửi mới
  và sửa tại chỗ) và mọi tin môi giới nhận; đồng hồ giả `rw.clock.t`, không ngủ thật; nút tìm theo nhãn hiển thị.
- `test_s9one_bot.py` (22 test): 1 căn Ưng → có Xong, không Căn tiếp; chưa gửi gì trước Xong; tag + Xong → đúng 1 tin
  kết + 1 tin môi giới có tag; Xong dọn nút; tin kết vẫn 2 nút; ghi chú tự do không tới môi giới; tự gửi sau 2 phút
  đúng 1 lần; mỗi lần chạm tag (cả bỏ chọn) và lưu từ web dời mốc; Xong / tag sau khi tự gửi không gửi lại; người khác
  bấm Xong không đổi gì; 2 căn: Căn tiếp ở căn 1, Xong ở căn 2, đủ verdict chưa phải kết; buổi còn căn chưa trả lời
  không tự đóng; Không xem được ở căn duy nhất / căn cuối kết ngay, ở căn đầu sang căn tiếp; Có thể chốt và Không ưng
  kết như Ưng; hai buổi hai môi giới: mỗi môi giới đúng 1 tin khi buổi của họ đóng, khách 1 tin kết sau cả hai; 22:30
  bấm Xong hoặc tự đóng vẫn có tin kết ngay.
- `test_s9one_bot.py` thêm 4 test luật 2 giờ (popup 07/11): 1/2 căn trả lời → 1h59 chưa gửi, 2h01 gửi đúng 1 lần, mỗi căn
  một dòng, căn chưa trả lời có "chưa trả lời", tin kết khách đúng 1 lần; chạm tag lúc 1h dời mốc; trả lời nốt sau khi
  đã đóng 2 giờ không gửi lại; buổi chưa trả lời căn nào không tự đóng (test canh).
- `test_s9one_web.py` (10 test): POST không `finish` chờ như bot, `closed` trong GET; `finish: true` đóng ngay kèm tag;
  finish hai lần + Xong bot sau finish web không gửi lại; finish ở căn chưa phải cuối không đóng; Không xem được ở căn
  cuối đóng; người lạ không finish được; `debrief_finish` đủ 5 ngôn ngữ (vi "Xong", en "Done"); Playwright: căn duy
  nhất nút đáy "Xong" và bấm thì đóng, căn 1/2 "Căn tiếp ›" rồi căn 2/2 "Xong"; mã trang không viết cứng nhãn.
- Vá theo soát chéo G12 (07/11): Xong cùng hàng "Gõ thêm ghi chú"; callback Xong ≤ 64 byte; Xong bấm 2 lần; Xong trùng
  tick tự đóng (hai thứ tự); dn sau khi làm nốt trên web = `debrief_thanks` + Xong; màn cũ sau đóng tra theo khoá
  `debrief_thanks`; bỏ chọn tag ở thời điểm riêng dời mốc; trả lời nốt trước 2 giờ → mốc 2 phút; hai buổi, đồng hồ giữa
  hai slot; đóng dở 22:31 → môi giới ngay, khách 07:00; các test 22:30 kiểm thời điểm nằm trong giờ yên lặng bằng
  `renter_notify.quiet_until`; web `finish` sai kiểu → 400 không ghi; finish ở căn chưa cuối → 200 + lưu; `done` giữ
  trong 2 phút chờ, `finished` theo dòng đóng; khoá `debrief_no_answer`; buổi 0 câu trả lời + hết nhắc (popup 07/11).
- Không viết thêm test Playwright "căn cuối khi căn kia đã trả lời qua bot": trang tính "căn cuối" từ chính dữ liệu GET
  (`verdict` của các căn cùng buổi) mà test 2 căn trên trang đã đi qua; ca bot ↔ web đã khoá ở tầng bot (dn sau khi
  làm nốt trên web) và API. Thêm một phiên trình duyệt (~10 giây) không phủ thêm đường code nào.
- Đo trên code 99da65c (07/11, từng tệp, BOT_DB_PATH riêng trong _e2e_run): bot 36 test = 30 đỏ, 6 xanh; web 14 test =
  13 đỏ, 1 xanh (sau vá G12). 3 test 2 giờ đỏ vì chưa có đóng dở (tới 2h01 không có tin môi giới nào). Mọi chỗ đỏ là thiếu tính năng (không có nút Xong, tin kết/tin môi giới đi ngay, thiếu `closed`, thiếu
  khoá `debrief_finish`, tin kết bị giữ qua giờ yên lặng), không có lỗi harness. 6 test xanh là test canh hành vi đã
  đúng và phải giữ: tag sau khi đã gửi không gửi lại; buổi còn căn chưa trả lời không kết; ba ca "Không xem được"
  (căn duy nhất, căn đầu của hai, căn cuối) ở bot và một ở web; thêm "buổi chưa trả lời căn nào không tự đóng". Kiểm
  bằng đột biến ở vòng cổng.

## 11. Tự áp (chi tiết nhỏ coordinator tự quyết theo S9 cũ)
1. **Mốc 2 phút là trạng thái của buổi, không phải một dòng hàng đợi.** `notice:debrief_done` là một tin cho cả yêu cầu
   (ref = request_id, chờ mọi buổi), còn tin môi giới nằm ở `send_queue` và được dựng sẵn chữ lúc xếp; dời
   `next_try_at` của một trong hai không dời được cái kia. Mốc tính từ `MAX(updated_at)` + bảng đóng, tick 30 giây sẵn
   có kiểm. Tự gửi vì vậy rơi trong khoảng 120–150 giây sau lần chạm cuối; test kiểm 115 giây chưa, 125 giây đã.
2. "Lần chạm" = mọi lần ghi qua `record()` (verdict, tag bật/tắt, lưu từ mini app). Mở trang, bấm [Gõ thêm ghi chú]
   không tính.
3. Tin môi giới vẫn một tin mỗi buổi, chỉ đổi thời điểm; nội dung (S9 §6, salefix B8 ba câu mở đầu) giữ nguyên.
4. Tin kết cho khách vẫn một tin mỗi yêu cầu và vẫn chờ mọi buổi đã tới giờ hỏi + không còn buổi tương lai (S9 §3).
   Hai buổi: đóng buổi đầu chỉ gửi môi giới của buổi đó.
5. **"Không xem được" ở căn cuối: chạm lý do là lần chạm đóng buổi**, không cần [Xong], vì sau "Không xem được" không
   có bước tuỳ chọn nào (không tag, không ghi chú — đúng mẫu S9 "missed"). **Chủ dự án duyệt popup 07/11.**
6. Sau khi đóng, tin đang bấm sửa thành câu cảm ơn có sẵn (`debrief_thanks`), bỏ mọi nút — sửa luôn chỗ nút
   [Căn tiếp ›] còn sót trên máy thật.
7. Tin kết sau [Xong] hoặc tự đóng được miễn giờ yên lặng: nó trả lời một lần chạm của chính khách trong 2 phút trước
   đó (cùng lý do `prep_soon` được miễn). Tin hỏi, tin nhắc giữ luật giờ yên lặng cũ.
8. Mini app giữ `done` cũ cho màn tóm tắt: tải lại trang trong 2 phút chờ vẫn thấy tóm tắt; tự đóng vẫn chạy.
9. Câu chữ mới chỉ nhãn nút Xong và dòng "khách chưa trả lời"; không thêm câu "đã gửi môi giới".
10. Mốc 2 giờ đo từ cùng "lần chạm cuối" như mốc 2 phút (`MAX(updated_at)` của buổi); buổi đủ verdict dùng 2 phút, buổi
    dở dùng 2 giờ. Trả lời nốt căn còn lại trước 2 giờ thì buổi thành đủ verdict và mốc 2 phút áp từ lần chạm đó.
11. Sau khi đóng dở, khách vẫn trả lời nốt được (lưu vào renter_debrief), không gửi lại tin nào (luật 2.5).
12. Đóng dở: tin kết khách chỉ liệt kê căn đã trả lời (summary_lines cũ); câu mở đầu tin môi giới dùng câu partial/none
    sẵn có của salefix B8, không thêm câu mới.
13. Tin kết khách sau đóng dở KHÔNG miễn giờ yên lặng: nó đi 2 giờ sau lần chạm cuối, lúc khách không còn đang bấm, nên
    theo luật thường (dời tới 07:00). Tin môi giới vốn không có giờ yên lặng, nên đóng dở lúc 22:30 thì môi giới nhận
    ngay, khách nhận lúc 07:00 sáng sau (test khoá đúng hành vi này).
14. "Hết lượt nhắc" tính sau lần nhắc 2 giờ (cùng khung 2 giờ của đóng dở), để lần nhắc còn tác dụng; không gửi tin kết
    ngay sau tin nhắc. Tin kết lúc đó theo giờ yên lặng thường như Tự áp 13.
15. Bấm Xong hai lần hoặc Xong trùng lúc tick tự đóng: dòng đóng INSERT OR IGNORE quyết định ai đóng; mỗi tin đúng một.
16. `dn` khi mọi căn đã có verdict (khách làm nốt trên web): tin sửa thành đúng câu `debrief_thanks` + [Xong]; sau khi
    đóng, tin cũ là `debrief_thanks` không nút (hoặc là chính tin kết nếu sửa tại chỗ).

## 12. Câu hỏi đã trả lời (popup 07/11)
1. "Không xem được" ở căn cuối: chọn lý do là kết luôn — giữ Tự áp 5.
2. Trả lời dở rồi bỏ: tự đóng sau 2 giờ kể từ lần chạm cuối; môi giới nhận phần đã trả lời, căn chưa trả lời ghi
   "khách chưa trả lời" — luật 2.3d, mục 7.
3. Sửa tại chỗ hay xếp hàng: điều phối chấp nhận cả hai, miễn đúng một tin kết (test đếm cả hai đường).
4. Buổi chưa trả lời căn nào không chặn tin kết của khách sau khi hết lượt nhắc; tin kết chỉ liệt kê căn đã trả lời;
   môi giới buổi đó không nhận tin — mục 4, Tự áp 14.
