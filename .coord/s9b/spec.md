# S9B — sau buổi xem: hỏi "tới đâu rồi", ngày vào ở, đóng nhu cầu, nhắc, "đã nhận nhà chưa": đặc tả vòng 0 (08/11/2026)

Nhánh `s9b` tách từ main 5fa8616. Vòng này chỉ có đặc tả + bài kiểm chấp nhận, không có code sản phẩm.
Nguồn: câu chữ chủ dự án duyệt `.coord/s9b/texts-draft.md` (T1–T5, en + vi, 08/11); quyết định Đ3, Đ4, Đ5, Đ6, Đ7
(mục 1 và mục 3 "S9b" của `.coord/clientbot/decisions-s9b-4-4c-2026-11-07.md` ở cây TrueNestAssistant, popup 07/11);
đặc tả S9 (`.coord/clientbot/s9-spec.md`), S9ONE (`.coord/s9one/spec.md`), DEAL30 (`.coord/deal30/spec.md`), S5/S12.
Luật: `D:\TrueNest\codex_rules.md` R1–R26, `D:\TrueNest\gate_rules.md` G1–G12, CLAUDE.md của repo.
Bài kiểm: `tests/acceptance/s9b/` (đỏ trên main vì AssertionError), danh sách đột biến `tests/acceptance/s9b/MUTATIONS.md`.

## 0. Main đang làm gì (đã xác minh bằng đọc code, 5fa8616)
- Chấm buổi xem trong bot: `feat_renter.debrief_ask_content` (feat_renter.py:197) vẽ 4 nút `rb:dv:{tail}:{home}:{l|d|m|n}`.
  Chạm Ưng / Không ưng / Có thể chốt → `renter_debrief.record` rồi `_debrief_optional` (feat_renter.py:227): 7 nút tag
  `rb:dt:` + hàng [Gõ thêm ghi chú] (web_app) và [Xong] `rb:dx:` (căn cuối) hoặc [Căn tiếp ›] `rb:dn:`.
- Đóng buổi xem (S9ONE): `renter_debrief.close_due` (renter_debrief.py:259): tự đóng 120 giây sau
  `MAX(renter_debrief.updated_at)` khi đủ verdict, đóng dở sau 7200 giây; `_close` ghi `renter_debrief_closed`, xếp tin
  tóm tắt cho môi giới (`send_queue` kind `renter_debrief_summary`) và `notice:debrief_done` cho khách.
- `renter_notify.plan` (renter_notify.py:97) bỏ qua yêu cầu `closed`/`expired` (dòng 110–125: chỉ lo câu hỏi giữ căn
  S12 rồi `continue`), nên `close_due` không chạy cho yêu cầu đã đóng. `outbox_batch` (dòng 364) đánh hỏng mọi tin
  không thuộc `ENDED_KINDS` (dòng 246) của yêu cầu đã đóng, và chỉ gửi nhóm ưu tiên thấp nhất của từng yêu cầu
  (`NOTICE_PRIORITY`, dòng 237).
- Giờ yên lặng: `renter_notify.quiet_until` (dòng 17) đọc `db.settings.quiet_bounds` (RENTER_QUIET_START mặc định
  22:00, RENTER_QUIET_END 07:00, db/settings.py:124–126).
- DEAL30: `db.deal_outcome.record_listing_outcome` (closed/closing) → `renter_notify.queue_deal_check(request, listing)`
  (dòng 249) xếp một `notice:deal_check` duy nhất (ref = listing_id). `outbox_batch` giữ nó qua giờ yên lặng và cách tin
  đã gửi gần nhất 3 giờ (`DEAL_CHECK_GAP_S`). `feat_renter_outbox._content` vẽ 3 nút `rb:dc:{tail}:{d|n|x}:{listing}`;
  `feat_renter.on_callback` (dòng 458) gọi `renter_deal_check.record_answer`, ghi đè `renter_deal_checks` (khoá
  request+listing).
- Đóng nhu cầu S12: `renter_rules.close_request_for(tg_id, rid, now)` (renter_rules.py:668): huỷ lịch xem tương lai,
  báo môi giới, `renter.close_request`, `renter_owner.sync_closed`. Trả `closed | already_closed | not_yours | not_found`.
- Chưa có gì sau buổi xem: không có trạng thái từng căn, không có ngày vào ở, không có nhắc tiến triển.

## 1. Phạm vi
Làm (chỉ bot khách thuê): T1 thay bước tag của căn "Có thể chốt"; T2 ngày vào ở gần đúng; T3 hỏi dừng gửi căn, đồng ý
thì đóng theo S12; T4 nhắc +24 giờ và +3 ngày; T5 hỏi "đã nhận nhà chưa" đúng ngày vào ở; luật không hỏi trùng với
deal_check của DEAL30; 5 ngôn ngữ.
Không làm: hỏi giá (Đ4); đổi 4 nút chấm S9; đổi tin môi giới; tạo deal hay phí từ câu trả lời của khách; màn mini app
(mục 11); review, hồ sơ thuê nhà (4C).

## 2. Từ ngữ
- **Câu hỏi tiến triển** của một căn = T1, T4, T5 hoặc deal_check (DEAL30).
- **Trạng thái cuối** của một căn: `progress=dropped`, `moved=moved_in`, `moved=fell_through`. `progress=deposited` là
  cuối đối với T4 (không nhắc nữa) nhưng vẫn chờ T5 nếu có ngày.
- **Ngày VN**: ngày lịch theo Asia/Ho_Chi_Minh, lấy từ đồng hồ chung (`vntime` / `_now`), không phải ngày của máy.

## 3. Dữ liệu: dòng thêm vào, có mốc giờ, không ghi đè
Bảng mới trong `db/renter.py` migrate:
`renter_home_states(id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT NOT NULL, listing_id TEXT NOT NULL,
viewing_id TEXT, kind TEXT NOT NULL CHECK(kind IN ('progress','move_in','close','moved')), value TEXT NOT NULL,
move_in_date TEXT, source TEXT NOT NULL CHECK(source IN ('t1','t2','t3','t4','t5','deal_check')), created_at REAL NOT NULL)`
+ chỉ mục (request_id, listing_id, id).
- Giá trị: progress = deposited | negotiating | thinking | dropped; move_in = this_week | next_week | this_month | unsure;
  close = yes | no; moved = moved_in | not_yet | fell_through.
- `move_in_date` chỉ có ở dòng move_in, dạng `YYYY-MM-DD` (ngày VN), NULL khi unsure.
- Mỗi lần trả lời = một INSERT. Không UPDATE, không DELETE, không ON CONFLICT. Trạng thái hiện tại của một căn = dòng
  mới nhất của mỗi kind. Bảng `renter_debrief` của S9 và `renter_deal_checks` của DEAL30 giữ nguyên như cũ.
- Bài kiểm: test_s9b_chain.py::test_rows_are_appended_with_their_own_time_and_never_overwritten.

## 4. T1 nằm ở đâu trong luồng chấm
- Khách chạm [Có thể chốt] (`rb:dv:…:m`): `record` lưu verdict như cũ, rồi tin được sửa thành **T1** thay cho bước tag:
  thân `followup_progress_ask` với {home} = tên căn như trang chấm (`renter_offers.safe_title`, cùng tên trong tin hỏi),
  3 nút một hàng mỗi nút: [Đã đặt cọc/ký] [Đang thương lượng] [Chưa, còn nghĩ], rồi hàng cuối **giữ y S9ONE**:
  [Gõ thêm ghi chú] + [Xong] (căn cuối) hoặc [Căn tiếp ›]. Không có nút tag trên T1.
- Ưng / Không ưng / Không xem được: giữ nguyên S9 / S9ONE (vẫn có tag).
- [Xong] / [Căn tiếp ›] trên T1, T2, T3 chạy y như trên bước tag (S9ONE 2.2, 2.3a). Bỏ qua T1 bằng [Xong] là được;
  căn "Có thể chốt" không có dòng progress **được tính là "còn nghĩ"** và nhận T4 (+24 giờ, +3 ngày) (chủ dự án Q4,
  08/11, đổi so với bản đầu). Bài kiểm: test_s9b_followup.py::test_skipping_t1_with_done_counts_as_thinking_and_gets_t4.
- **Mốc 2 phút và 2 giờ của S9ONE**: "lần chạm cuối" của một buổi = max(`MAX(renter_debrief.updated_at)`,
  `MAX(renter_home_states.created_at)` các dòng có viewing_id của buổi). Chạm T1/T2/T3 dời mốc.
  Bài kiểm: test_s9b_chain.py::test_t1_and_t2_taps_move_the_two_minute_mark.
- Hàm vẽ ở `feat_renter.py` (lớp bot); luật chọn bước tiếp theo nằm trong hàm miền `renter_followup.next_step(...)`
  (mục 12), bot chỉ vẽ.

## 5. T2 rồi T3 trong chuỗi
- Sau T1 = deposited hoặc negotiating → sửa tin thành **T2**: `followup_movein_ask` + 4 nút [Tuần này] [Tuần sau]
  [Trong tháng] [Chưa rõ] + hàng [Gõ thêm ghi chú] [Xong|Căn tiếp ›].
- Sau T1 = thinking → không hỏi T2; sửa tin thành màn kết căn: `debrief_thanks` + hàng [Xong|Căn tiếp ›] (giống
  `debrief_ask_content` khi mọi căn đã có verdict).
- Sau T2: nếu progress mới nhất là deposited → **T3**; ngược lại → màn kết căn.
- **T3** (Đ7): `followup_close_ask` {home} + [Ừ, mình xong rồi] [Chưa, tìm tiếp] + hàng [Xong|Căn tiếp ›].
  - Chỉ hỏi khi yêu cầu còn mở (`status` không phải closed/expired). Yêu cầu đã đóng thì bỏ T3, đi thẳng màn kết căn.
  - [Ừ, mình xong rồi] → ghi dòng close=yes rồi gọi đúng `renter_rules.close_request_for(uid, rid, now)` (S12: huỷ lịch
    tương lai, báo môi giới, đóng, `renter_owner.sync_closed`). Không tự viết lại luật đóng.
  - [Chưa, tìm tiếp] → ghi close=no, không đổi gì khác.
  - Sau T3 → màn kết căn.
  - Yêu cầu đóng bằng T3 khi buổi xem chưa đóng: buổi xem vẫn phải đóng theo S9ONE ([Xong] hoặc 120 giây) và tin tóm
    tắt cho môi giới vẫn đi đúng một lần. Vì vậy `renter_debrief.close_due` phải chạy cả cho yêu cầu đã đóng có buổi
    xem chưa đóng (đổi nhánh `continue` ở renter_notify.py:110–125). Khách **không** nhận tin kết buổi xem
    (`notice:debrief_done`), chỉ nhận câu hỏi S12 (chủ dự án Q5, 08/11); tin tóm tắt cho môi giới vẫn đi đúng một lần.
  - Bài kiểm: test_s9b_chain.py::test_t3_yes_closes_the_request_through_s12_once_and_the_broker_summary_still_goes.
- T4 trả lời deposited/negotiating cũng đi tiếp T2 (rồi T3 nếu deposited) **trên chính tin T4**, cùng luật; màn kết căn
  ở đây chỉ là `deal_check_thanks`, không có [Xong]/[Căn tiếp ›] (không còn buổi chấm).

## 6. T2 → ngày gần đúng
Hàm miền thuần `renter_followup.move_in_date(choice, answered_at) -> datetime.date | None`, ngày VN, tuần Thứ Hai–Chủ Nhật:
- this_week → Chủ Nhật của tuần chứa ngày trả lời;
- next_week → Chủ Nhật tuần sau;
- this_month → ngày cuối tháng của ngày trả lời;
- ngày luôn **sau** ngày trả lời (chủ dự án Q3, 08/11): ngày tính ra trùng ngày trả lời thì lùi sang hôm sau (chọn
  "Tuần này" hôm Chủ Nhật → Thứ Hai; "Trong tháng" ngày cuối tháng → ngày 1 tháng sau);
- unsure → None (không có T5);
- giá trị khác → ValueError.
Bài kiểm: test_s9b_dates.py (có ca giờ máy UTC khác ngày VN, R12).

## 7. T4 nhắc +24 giờ và +3 ngày
- Mốc gốc = `renter_debrief_closed.closed_at` của buổi xem chứa căn (Đ5: chỉ sau khi buổi xem đã đóng). Không tính từ
  lúc trả lời. Bài kiểm: test_s9b_followup.py::test_t4_counts_from_the_close_not_from_the_answer.
- Điều kiện mỗi mốc: progress mới nhất của căn là negotiating hoặc thinking (căn "Có thể chốt" chưa có dòng progress
  tính là thinking, Q4), và yêu cầu còn mở (chủ dự án Q2, 08/11: đóng hoặc hết hạn thì dừng). Căn Ưng / Không ưng
  / Không xem được / deposited / dropped: không nhắc.
- Hai mốc: `closed_at + 86400` (step "24h") và `closed_at + 3*86400` (step "3d"). Mỗi (căn, step) đúng một lần:
  `renter_notify._add(conn, request, "notice:followup_remind", f"{listing_id}:{step}", {"listing_id", "viewing_id",
  "step"}, now, next_try_at=quiet_until(due))`. Sau "3d" không còn gì.
- Lúc gửi (`_still_due`): kiểm lại điều kiện; câu trả lời cuối (dropped, deposited) trong lúc chờ → không gửi.
- Một tin cho mỗi căn: `followup_remind_ask` {home} + [Đã đặt cọc/ký] [Đang thương lượng] [Bỏ căn này].
- Nhóm ưu tiên: `NOTICE_PRIORITY["notice:followup_remind"] = 0`.
- Bài kiểm: test_s9b_followup.py (…at_24h_and_3_days…, thinking, dropped, deposit, quiet, closed request, old button).

## 8. T5 đúng ngày vào ở
- Căn có dòng move_in với `move_in_date` khác NULL và progress mới nhất là deposited hoặc negotiating; dòng move_in mới
  nhất quyết định ngày. Một lần mỗi căn: `_add(conn, request, "notice:followup_movein", listing_id, {"listing_id"},
  now, next_try_at=quiet_until(giờ cố định))`.
- Giờ cố định: `FOLLOWUP_T5_HOUR = 9` (09:00 VN của `move_in_date`, chủ dự án Q3 08/11), rồi qua `quiet_until` (giờ yên lặng của
  db/settings; RENTER_QUIET_END muộn hơn 09:00 thì chờ tới giờ đó).
- Đ6: gửi cả khi yêu cầu đã đóng hoặc hết hạn → `plan` phải lập T5 cho yêu cầu closed/expired, và
  `"notice:followup_movein"` vào `ENDED_KINDS`; `NOTICE_PRIORITY` = 0.
- Không gửi nếu căn đã ở trạng thái cuối (dropped, moved_*).
- Tin: `followup_moved_ask` {home} + [Rồi, đã vào ở] [Chưa] [Không thành]. Trả lời ghi dòng moved (source t5), sửa tin
  thành `deal_check_thanks`.
- "Chưa" (chủ dự án Q6, 08/11): hỏi T5 **thêm một lần** lúc 09:00 VN ngày (ngày trả lời "Chưa" + 3), ref
  `{listing_id}:again`, vẫn theo luật một câu hỏi mỗi căn mỗi ngày và giờ yên lặng; sau lần thứ hai thì im, dù trả lời
  gì. Bài kiểm: test_s9b_followup.py::test_t5_not_yet_asks_once_more_after_three_days_then_never,
  ::test_t5_goes_at_nine_not_earlier.
- Bài kiểm: test_s9b_followup.py::test_t5_on_the_move_in_date_once, …after_the_request_was_closed,
  …waits_for_a_late_quiet_end, …unsure_and_dropped_never_get_t5.

## 9. Với deal_check của DEAL30: không hỏi trùng
1. Luật: **một căn nhận tối đa một câu hỏi tiến triển trong một ngày VN** (T1, T4, T5, deal_check).
   "Đã hỏi hôm nay" = có tin T1 hiện ra (lần sửa tin T1 → có dòng progress source t1, hoặc lần chạm Có thể chốt hôm đó),
   hoặc một `notice:followup_remind` / `notice:followup_movein` / `notice:deal_check` của căn đó có `sent_at` trong ngày
   VN hiện tại. Hàm miền chung: `renter_followup.asked_today(conn, request_id, listing_id, now) -> bool`.
2. Lúc `outbox_batch` sắp gửi một tin trong bốn loại trên mà `asked_today` đúng → không gửi, dời `next_try_at` sang
   `quiet_until(07:00 ngày VN kế tiếp)` (ngày mới, cùng mọi luật cũ: giờ yên lặng, 3 giờ của deal_check). T1 không bị
   chặn (khách đang chấm, tin là bản sửa ngay lúc chạm).
3. Câu trả lời deal_check vẫn ghi `renter_deal_checks` như DEAL30 (không đổi deal, không đổi phí), **và thêm một dòng**
   `renter_home_states` kind progress, source deal_check: deposited→deposited, negotiating→negotiating,
   not_renting→dropped; T4/T5 đọc dòng này như mọi dòng khác (chủ dự án Q1, 08/11). Dòng S9B cũ không bị sửa.
3b. deal_check đang chờ (kể cả bị dời theo 9.2) lúc tới hạn: progress mới nhất của căn là deposited hoặc dropped →
   **bỏ hẳn** (failed_at, không gửi); ngược lại vẫn gửi (hôm sau nếu bị dời) (chủ dự án Q1, 08/11).
4. Không đổi luật "hỏi một lần" của DEAL30: deal_check vẫn tối đa một lần cho mỗi (yêu cầu, căn).
- Bài kiểm: test_s9b_dealcheck.py (ba chiều T1→deal_check, deal_check→T4, deal_check→T5; bỏ khi deposited/dropped;
  gửi hôm sau khi negotiating; câu trả lời thêm dòng và dừng T4).

## 10. Câu chữ, 5 ngôn ngữ
- Khoá mới (thêm vào `renter_text.KINDS` qua một bộ `FOLLOWUP_KINDS`, đủ 5 bảng en, vi, ru, zh, ko):
  followup_progress_ask{home}, followup_deposited, followup_negotiating, followup_thinking, followup_dropped,
  followup_movein_ask, followup_movein_this_week, followup_movein_next_week, followup_movein_this_month,
  followup_movein_unsure, followup_close_ask{home}, followup_close_yes, followup_close_no, followup_remind_ask{home},
  followup_moved_ask{home}, followup_moved_yes, followup_moved_not_yet, followup_moved_fell_through.
- en, vi: đúng bản duyệt 08/11 (texts-draft.md). Màn kết dùng lại `debrief_thanks` và `deal_check_thanks` đã duyệt.
- ru/zh/ko: dịch từ bản en, rồi dịch ngược để soát (như CB3); bài kiểm chỉ đòi chữ đúng hệ chữ của ngôn ngữ, không trùng
  bản en, không có chữ "môi giới"/giá.
- Bài kiểm theo nghĩa (G10): test_s9b_texts.py.

## 11. Môi giới thấy gì; mini app
- Môi giới: **không có gì mới**. Tin tóm tắt S9 giữ nguyên (vẫn "Có thể chốt"), không có câu trả lời T1–T5, không có
  hàng `send_queue` loại mới, không tạo deal. Phía môi giới chỉ có câu hỏi DEAL30 như hiện nay. Riêng T3 = có: S12 đóng
  nhu cầu và môi giới nhận tin S12 sẵn có. Bài kiểm: test_s9b_chain.py::test_the_broker_sees_nothing_new.
- Mini app: lượt này chỉ bot. Trang `/debrief/` không đổi (POST `may_close` vẫn nhận tag như cũ). Màn trạng thái căn
  trong mini app chờ mẫu RENTERUI được duyệt.

## 12. Lớp (R24)
- Miền (mới) `renter_followup.py`, không import telegram: `move_in_date`, `record(tg_id, request_id, home_key, kind,
  code, seen, source, now=None, path=None) -> (body, status)` (kiểm chủ, kiểm `seen`, ghi dòng, gọi
  `renter_rules.close_request_for` cho close=yes), `next_step(...)` (bước tiếp: T2 / T3 / kết căn), `history`,
  `current`, `asked_today`, `plan_followups(conn, request, now)` (gọi từ `renter_notify.plan` cho mọi yêu cầu, kể cả
  đã đóng cho T5).
- `db/renter.py`: migrate bảng mục 3. `renter_notify.py`: gọi plan_followups, `_still_due` cho hai kind mới,
  `ENDED_KINDS`, `NOTICE_PRIORITY`, luật mục 9.2. `renter_debrief.py`: mốc chạm cuối mục 4, `close_due` cho yêu cầu đã
  đóng. `renter_text.py`: mục 10.
- Bot: `feat_renter.py` (T1/T2/T3 trong chuỗi chấm, callback `rb:f*`), `feat_renter_outbox.py` (vẽ T4, T5).

## 13. Dữ liệu nút (callback, ≤ 64 byte)
`{tail}` = mã yêu cầu bỏ "rr:" (12 ký tự), `{home}` = `renter.offer_code(request, "home", listing)` (12 ký tự),
`{n}` = số dòng `renter_home_states` của căn đó lúc vẽ tin.
- `rb:fp:{tail}:{home}:{d|n|t|x}:{n}:{1|4}` progress: d deposited, n negotiating, t thinking, x dropped; nguồn 1 = T1, 4 = T4.
- `rb:fm:{tail}:{home}:{w|x|m|u}:{n}` move_in: w this_week, x next_week, m this_month, u unsure.
- `rb:fc:{tail}:{home}:{y|n}:{n}` close.
- `rb:fv:{tail}:{home}:{y|n|f}:{n}` moved: y moved_in, n not_yet, f fell_through.
- **Chạm muộn trên tin cũ**: `{n}` khác số dòng hiện tại → `_stale` (toast "Nút này không còn hiệu lực."), không ghi,
  không sửa tin. Cùng nút bấm hai lần → lần hai cũ. Người khác bấm → `_stale`. Mã lạ → `_stale`.
  Bài kiểm: test_s9b_chain.py (old T1, twice, another person, T3 twice), test_s9b_followup.py (old T4, T5 twice).

## 14. Không được xảy ra
- Hỏi giá ở bất kỳ bước nào. Ghi đè hay xoá dòng `renter_home_states`. Câu trả lời của khách tạo/đổi deal, phí, hay tới
  môi giới. T4 trước khi buổi xem đóng, sau mốc +3 ngày, hay cho căn không ở negotiating/thinking. T5 cho căn unsure hay
  đã bỏ. Hai câu hỏi tiến triển về cùng một căn trong cùng ngày VN. Tin S9B giữa giờ yên lặng. Bấm nút cũ mà ghi thêm.

## 15. Bài kiểm cũ sẽ đổi (chỉ liệt kê, không sửa; brief của Codex phải nêu tên theo R2)
- `tests/acceptance/s9one/test_s9one_bot.py::test_liked_then_could_not_view_on_the_last_home_ends_at_the_reason`
  (dòng 231): bấm [Có thể chốt] rồi `press_tag(sess, "bright")`; sau S9B bước đó là T1, không còn nút "Sáng" → đỏ.
  Đề xuất: đổi sang [Ưng] (tên test đã nói "liked") hoặc bỏ phần tag.
- Đã soát, không đổi: `test_s9one_bot.py::test_may_close_and_disliked_end_the_same_way_as_liked` (dòng 247, chỉ cần
  [Xong] có trên màn sau Có thể chốt — T1 giữ [Xong]); `tests/acceptance/s9/*` và `viewdone*` (đi qua POST web, web
  không đổi); `tests/test_staleq.py` (patch `_debrief_optional`, nhánh Ưng vẫn gọi hàm này);
  `tests/acceptance/deal30/test_deal30_renter_check.py` (không có dòng S9B nào trong thế giới của nó nên luật 9 không
  chặn). Lệnh soát: `grep -rn -E "Có thể chốt|may_close|rb:dv|_debrief_optional|ENDED_KINDS|NOTICE_PRIORITY" tests`.

## 16. Chủ dự án trả lời (popup 08/11)
- Q1: deal_check bỏ khi trạng thái mới nhất là cuối (Đã đặt cọc/ký hoặc Bỏ căn này), còn lại vẫn gửi; câu trả lời
  deal_check thêm dòng trạng thái (mục 9.3, 9.3b).
- Q2: T4 dừng khi yêu cầu đóng hoặc hết hạn (giữ, mục 7).
- Q3: T5 lúc 09:00 VN; ngày vào ở luôn sau ngày trả lời (mục 6, 8).
- Q4: ĐỔI: căn "Có thể chốt" bỏ qua T1 bằng [Xong] tính là "còn nghĩ", có T4 (mục 4, 7).
- Q5: [Ừ, mình xong rồi] khi buổi xem còn mở: khách không nhận tin kết, chỉ câu hỏi S12; tin môi giới vẫn một lần (mục 5).
- Q6: T5 "Chưa" → hỏi thêm một lần sau 3 ngày rồi im (mục 8).
- Q7: mỗi căn một tin T4 (giữ, mục 7).
