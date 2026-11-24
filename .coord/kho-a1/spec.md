# KHO-A1 — "Xin xem" trên /kho gửi luôn tới môi giới (Khanh chọn A1, 23/11/2026)

Test chấp nhận: `tests/acceptance/kho_a1/` (người viết code KHÔNG sửa thư mục này).
Chạy: `python -m pytest tests/acceptance/kho_a1 -q`

## 1. Hiện trạng (đã đọc code, main 86f56eae)
- `/start k_<code>` → `feat_renter._start_from_home` → `_kho_draft`: nháp điền từ căn, bước `confirm`, nút Đăng `rb:ok:<token>`.
- Đăng → `renter_rules.submit_draft`: tạo yêu cầu + `renter_stock.pin_home`. KHÔNG gửi gì cho môi giới.
- Đường web hiện có: `renter_stock.ask(row, keys, now)` (cần match request đã bridge, ghi match_responses,
  renter_shortlist, renter_ask_prices) rồi `renter_schedule.save_schedule(tg, rid, {"slots","channel","contact"})`
  (lọc MG nợ/cooldown, ghi availability, request `chosen`, intent `pending`, send_queue `renter_viewing_ask`).
- `rb:kp:<code>` (khách đã có yêu cầu mở) chỉ ghim căn.

## 2. Luật mới
1. Nháp đi từ /kho (có `kho_home` trong parsed_fields) có thêm 2 bước sau khi đủ ngân sách/phòng/khu và TRƯỚC thẻ
   xác nhận: `kho_when` rồi `kho_contact` (+ `kho_contact_text` khi khách chọn kênh phải gõ số).
   Nháp thường (không từ /kho) KHÔNG có hai bước này, Đăng như cũ, không gửi gì.
2. `kho_when` — ngày + buổi như trang /s/ (luật chung `db/viewing_bands.py`: BANDS, MIN_NOTICE_S 4 giờ, 7 ngày từ ngày VN
   hôm nay). Mỗi ngày còn ít nhất một buổi hợp lệ là một hàng, tối đa 3 nút (sáng/chiều/tối); buổi không còn giờ
   hợp lệ thì không hiện nút. Bấm = bật/tắt (có dấu ✓), chọn được nhiều buổi nhiều ngày. Nút Xong (`btn_done`).
   Xong mà chưa chọn gì → báo `kho_a1_when_none`, ở lại bước. Nút giả (ngày ngoài 7 ngày, buổi quá gần, mã sai) →
   không đổi gì, báo `kho_a1_when_too_soon`.
3. Lịch lưu trong nháp dạng cặp (ngày, buổi). Giờ gửi đi = MỌI giờ hợp lệ của các buổi đã chọn, tính lại LÚC BẤM
   ĐĂNG (`slots_for_bands`). Buổi hết hạn lúc Đăng bị bỏ; nếu không còn buổi nào → KHÔNG tạo gì, quay về `kho_when`
   kèm `kho_a1_when_expired`.
4. `kho_contact` — mặc định Telegram của khách: nếu `clean_contact("telegram","",username)` hợp lệ thì có nút
   `kho_a1_btn_telegram` ({handle}), một chạm là xong bước. Ngoài ra 3 nút Điện thoại / Zalo / WhatsApp → bước
   `kho_contact_text` hỏi gõ số (`kho_a1_contact_type`, {channel}); số qua `renter_rules.clean_contact`, sai →
   `kho_a1_contact_bad`, hỏi lại, không tạo gì. Không có username → không có nút Telegram.
5. Thẻ xác nhận như cũ + 2 dòng `kho_a1_confirm_times` ({times}) và `kho_a1_confirm_contact` ({contact}); nút Đăng
   `rb:ok:<token>` (Sửa, Huỷ giữ nguyên).
6. Bấm Đăng (nháp mới) = trong một lần: `submit_draft` (giữ mọi chặn: start_gate một yêu cầu mở + hạn tuần) → ghim →
   gọi hàm dùng chung (mục 4) → khách nhận `kho_a1_sent` ({n} = số MG được xếp tin). Bấm Đăng lần hai: không tạo
   yêu cầu thứ hai, không thêm tin.
7. Nhánh "Gắn vào yêu cầu cũ" (`rb:kp:<code>`): ghim ngay như cũ, cùng tin nhắn đó hiện bước `kho_when`; sau đó
   `kho_contact` → thẻ xác nhận gắn (`kho_a1_btn_send`, callback `rb:ok:<token>`) → hàm dùng chung với yêu cầu cũ.
   Trạng thái giữ trong `renter_drafts` (parsed_fields có `kho_home` + `kho_attach`=rid).
8. Không có MG nhận được (tất cả nợ/cooldown/bị cấm, hoặc card không còn thành viên) → yêu cầu VẪN tạo + ghim, không
   có intent/tin `renter_viewing_ask` nào, khách nhận `kho_a1_no_broker`. MG nợ trong 2 MG → chỉ MG kia nhận.
9. Các khoá `kho_*` của nháp (kho_home, kho_attach, lịch, liên hệ) KHÔNG BAO GIỜ nằm trong parsed_fields của yêu cầu.
10. Giữ CB3: MG chỉ nhận tin hỏi lịch; số/thông tin khách chỉ mở khi MG chốt giờ (không đổi `renter_schedule.confirm`).

## 3. Callback (≤ 64 byte, token 8 hex)
- `rb:kw:<token>:<YYYYMMDD>:<m|a|e>` bật/tắt buổi; `rb:kw:<token>:done` xong bước giờ.
- `rb:kx:<token>:tg` Telegram một chạm; `rb:kx:<token>:phone|zalo|whatsapp` chọn kênh gõ số.
- `on_callback`: `expected["kw"]=("kho_when",)`, `expected["kx"]=("kho_contact","kho_contact_text")`; token sai → stale.
- Nhãn nút vừa khung theo `tgkit.keyboard_policy.ROW_LABEL_LIMIT` (3 nút/hàng ≤ 12 ký tự, kể cả dấu ✓), ở cả 5
  ngôn ngữ, nên KHÔNG cần gợi ý mở mini app (lúc này chưa có yêu cầu để mở). Ví dụ "04/11 chiều", "✓ 4/11 sáng".

## 4. Hàm dùng chung (bot = web)
- `db/viewing_bands.py`: `slots_for_bands(pairs, now) -> list[float]` — pairs `[(date_iso, band)]`; trả giờ hợp lệ
  (cùng lưới `renter_schedule._grid` / `_valid_slots`), sắp xếp, không trùng.
- `renter/renter_kho_ask.py` (mới): `send_from_kho(tg_id, request_id, listing_id, pairs, channel, contact, now,
  username=None) -> dict` `{"ok": bool, "reason": None|"no_broker"|"bad_slots"|"bad_contact"|"read_only"|
  "not_found", "sent_to": int, "rebook_refused": int}`. Thứ tự: kiểm slots + contact TRƯỚC khi ghi gì →
  `renter_scan.bridge_request` nếu chưa có match request → tìm card của listing_id trong `renter_stock.stock_units`
  → `renter_stock._key` → `renter_stock.ask(row, [key], now)` → `renter_schedule.save_schedule(tg_id, rid,
  {"slots","channel","contact"}, now, username=username)`. Ánh xạ 404 card không còn MG / `no_shortlist` /
  `no_broker` → `no_broker`. KHÔNG tự viết SQL send_queue/shortlist/intent: chỉ gọi hai hàm web.
- `feat_renter.py` chỉ dựng bước + gọi `send_from_kho`; không chứa chuỗi `renter_viewing_ask` hay
  `INSERT INTO renter_shortlist`.

## 5. Câu chữ (tiếng Anh chuẩn, vi theo luật [[You]]; ko/zh/ru coder dịch, phải khác bản en)
`renter_text.KHO_A1_KINDS` (đăng ký qua `_add_texts`) phải gồm ít nhất:
| khoá | en | vi |
|---|---|---|
| kho_a1_when_ask | When are you free to view this home? Pick one or more times, then tap Done. The agent will confirm the exact hour. | [[You]] rảnh xem căn lúc nào? Chọn một hoặc nhiều buổi rồi bấm Xong. Môi giới sẽ chốt giờ cụ thể. |
| kho_a1_band_morning / _afternoon / _evening | morning / afternoon / evening (chữ ngắn trên nút) | sáng / chiều / tối |
| kho_a1_when_none | Pick at least one time first. | Chọn ít nhất một buổi trước đã. |
| kho_a1_when_too_soon | That time is too soon or no longer available. Please pick another. | Buổi đó quá gần hoặc không còn. Chọn buổi khác nhé. |
| kho_a1_when_expired | The times you picked have passed. Please pick new times. | Các buổi đã chọn đã qua. Chọn lại buổi mới nhé. |
| kho_a1_contact_ask | How should the agent contact you? | Môi giới liên hệ [[you]] qua đâu? |
| kho_a1_btn_telegram | Telegram {handle} | Telegram {handle} |
| kho_a1_btn_phone / _zalo / _whatsapp | Phone / Zalo / WhatsApp | Điện thoại / Zalo / WhatsApp |
| kho_a1_contact_type | Type your {channel} number. | Gõ số {channel} của [[you]]. |
| kho_a1_contact_bad | That number does not look right. Please type it again. | Số này chưa đúng. Gõ lại giúp mình nhé. |
| kho_a1_confirm_times | Free times: {times} | Giờ rảnh: {times} |
| kho_a1_confirm_contact | Contact: {contact} | Liên hệ: {contact} |
| kho_a1_btn_send | Send to the agent | Gửi môi giới |
| kho_a1_sent | Sent to {n} agent(s). They will pick an exact hour; you will get their contact once they confirm. | Đã gửi {n} môi giới. Môi giới chốt giờ xong [[you]] sẽ nhận liên hệ. |
| kho_a1_no_broker | Your request is saved, but no agent of this home can take viewings right now. We will show you other homes. | Đã lưu yêu cầu, nhưng hiện chưa môi giới nào của căn này nhận lịch xem. Chúng tôi sẽ gửi [[you]] căn khác. |
Thêm tên chỗ trống mới vào `SLOTS_EXAMPLE` (handle, channel, times, contact, n nếu chưa có).

## 6. Tệp sản phẩm được sửa
- `renter/feat_renter.py` (bước mới, callback kw/kx, Đăng, nhánh kp)
- `renter/renter_rules.py` (`submit_draft` bỏ mọi khoá `kho_*`; `missing_steps` KHÔNG đổi)
- `renter/renter_kho_ask.py` (mới), `db/viewing_bands.py` (`slots_for_bands`)
- `renter/renter_text.py` (KHO_A1_KINDS, 5 ngôn ngữ)
Không sửa `renter_stock.ask`, `renter_schedule.save_schedule`, `send_queue.py`, webapp.

## 7. Cổng kiểm
- `python -m pytest tests/acceptance/kho_a1 -q` xanh hết; mỗi test < 30 giây.
- Tầng nhanh theo CLAUDE.md + `tests/acceptance/kho_public tests/acceptance/kho_rule tests/acceptance/cb3`.
- 3 test cũ trong `tests/acceptance/kho_public/test_kho_start.py` giả định /start k_ vào thẳng `confirm` + `rb:ok`
  tạo yêu cầu (prefills_and_one_tap…, close_old_and_create_new…, a_late_close_tap…) sẽ ĐỎ đúng theo quyết định
  A1: điều phối cập nhật test đó (đi qua 2 bước mới), coder không sửa.
- Bot = web: `test_kho_a1_parity.py` so cùng dữ liệu DB (shortlist, ask price, match_responses, intent, send_queue,
  availability, request) giữa đường bot và đường web ask + save_schedule.

## 8. S12 (Khanh OK 23/11)
- Lỗi: `feat_renter.on_callback` dòng 1035 chuyển MỌI `rb:kp:` sang `_kho_callback` (từ 2eb46f72, 18/11), nên nút Giữ/Bỏ S12 `rb:kp:<tail>:k|d` trả "căn không còn", không tới `renter_kept.answer`.
- Sửa (cách 1): dòng 1035 chỉ vào `_kho_callback` khi phần sau `rb:kp:` khớp `KHO_START_RE`; còn lại rơi xuống nhánh S12 (dòng 1057). `rb:kn:` giữ như cũ.
- Test: `tests/acceptance/kho_a1/test_kho_a1_s12_keep.py` (Giữ, Bỏ phải ghi keep_choice qua renter_kept.answer; `rb:kp:k_<mã>` vẫn ghim căn).
