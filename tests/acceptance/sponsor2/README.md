# SPONSOR2 — test chấp nhận «Căn tài trợ đợt 2» (07/12/2026)

ACCEPTANCE FILES: Opus viết trước code. Người code KHÔNG sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
Lệnh: `python -m pytest tests/acceptance/sponsor2 --timeout=120 -p no:cacheprovider -q`

Nguồn (mục số lớn thắng mục số nhỏ):
- `docs/research/sponsored-credit-2026-12-07.md` mục 9, 10 (giữ / trừ khi mở / nhả, công tắc), 11 + 13 (ô tích theo
  khách, nút trên MỌI thẻ nháp), 12 (5.000 ₫, 1 căn/MG/yêu cầu), 14 (MG «quảng cáo», khách «Tài trợ»), 15 (duyệt).
- `docs/research/sponsor-credit-1-spec-07-12.md` (sổ cái, `sponsor_holds`, `hold/spend/release` đợt 1 — đã ở main 22d608b6).
- memory `project-sponsored-listings-decision-13-11.md` các dòng 07/12 (chốt), dòng cuối: Khanh duyệt nguyên văn câu nháp đợt 2.
- Mẫu duyệt `C:/tmp/sponsor2-mock-0707/` (20 màn, README + `html/mock.html`): nhãn «Tài trợ» cam đặc
  (`--b-primary` / `--b-on-primary`), 3 căn mục riêng cuối trang đề xuất, màn chọn 07/07b/10b/11a–d.

## Bảng ca ↔ nguồn

| Tệp :: ca | Nguồn |
|---|---|
| harness_check :: 2 ca (XANH trên main là đúng — tự kiểm harness) | — |
| hold_spend :: `send_holds_one_credit…`, `two_sends_in_a_row_hold_once` | 10.2.1, spec đợt 1 mục 2 (UNIQUE request, broker) |
| hold_spend :: `available_zero_refuses…`, `broker_without_any_credit…` | 10.4 «số dư khả dụng 1, có 1 chỗ giữ → từ chối (SC7)» |
| hold_spend :: `listing_page_alone_never_spends`, `owner_opening…exactly_once`, `opened_home_stays…`, `stranger_gets_404…` | 10.1, 10.2.2, 10.4 |
| hold_spend :: `failed_ledger_write_never_breaks…` | 10.2.2 «lỗi ghi vẫn trả căn, ghi lại lần sau» |
| hold_spend :: `seven_days…idempotent`, `released_home_leaves…`, `spent_hold_is_never_released…` | 10.2.3, 10.4 |
| hold_spend :: `renter_closing…`, `renter_turning_sponsored_off…`, `listing_removed…`, `admin_switch_off…`, `admin_switch_on_again…` | 10.2.3, 10.3, 11.1 |
| hold_spend :: `full_flow_only_appends_ledger_rows` | 4.2 + 10.2.4 (không `refund` ở đường thường) |
| renter_page :: `never_opted_in…`, `hidden_section_leaks_no…key` | 11 (mặc định trống), memory lượt 3 |
| renter_page :: `section_is_separate…untouched`, `label_follows_the_renter_language` | 9 (mục riêng), 2.2.4 (không tính vào trần tự nhiên), SR1/SR4, ảnh 05–06 |
| renter_page :: `at_most_three…`, `one_sponsored_home_per_broker…` | 9, 12 |
| renter_page :: `listing_the_renter_already_has…`, `listing_failing_the_round_1_gate…` | 2.2.5, 3.3 / `sponsor_rules.listing_gaps` đợt 1 |
| renter_page :: `free_natural_slot…natural_open…`, `once_the_round_fills…`; optin_botweb :: `agree[natural_open]` | Khanh 07/12 (H9) |
| renter_page :: `switch_off_hides…`, `switch_defaults_to_off` | 10.3, SA1 |
| optin_botweb :: 6 ca thẻ nháp + bảng `renter_consent` | 11.1, 11.3, 13; đặc tả RENTERCONSENT 1.4 (chỉ thêm dòng) |
| optin_botweb :: 3 ca mini app (`/api/renter/profile`, `/request/:id`, `/api/renter/sponsored`) | 11.1, 11.3 (bot = web), 10.3 |
| optin_botweb :: `full_notice_button…` ×2, `bot_button_and_mini_app_agree` ×4, 5 ca màn chọn / gửi qua HTTP | 2.1.2, 2.1.3, 10.3, 14 (SC1), ảnh 07/07b/10/10b |
| text_ui :: 6 + 7 + 1 câu MG, 5 câu khách, `broker_words_never_say_tai_tro…` | 11.2, 14, 15, memory dòng cuối |
| text_ui :: màn chọn (route, chữ, bốn trạng thái, lớp), nhãn cam, ô tích/công tắc, một module quyết định, bản đồ trang | CLAUDE.md cổng kiểm, mục 11.1, mẫu 05/07/11a–d |

## Hợp đồng (cách hiểu tự chọn — người code làm đúng như dưới, muốn đổi thì báo điều phối)

- **H1 Một module quyết định** `db/sponsor_offers.py` (bot, mini app, job đều gọi; không chép luật):
  - `opted_in(tg_id) -> bool` — dòng mới nhất `renter_consent` doc=`sponsored`; không có dòng = `False`.
  - `set_opt_in(tg_id, on, channel, lang, now)` — thêm MỘT dòng `renter_consent` (doc `sponsored`, value 1/0,
    channel `renter_bot|renter_app`, lang) chỉ khi khác giá trị hiện tại. Hàm miền ghi được cả khi công tắc tắt
    (giữ lựa chọn); chỉ route HTTP từ chối khi tắt. Bảng `renter_consent` theo đặc tả RENTERCONSENT 1.4 (trigger cấm
    UPDATE); nếu nhánh consent chưa gộp thì đợt này tạo bảng idempotent cùng lược đồ.
  - `send(mr_id, broker_id, listing_id, now=None)` → `{"ok": True, "hold_id", "offer_key"}` hoặc
    `{"ok": False, "reason": R}`, R ∈ `off | renter_off | natural_open | cap_full | already_sent | no_credit | duplicate |
    not_eligible | not_found`. Thứ tự kiểm: off → renter_off → natural_open (H9) → already_sent → cap_full → duplicate/not_eligible →
    no_credit. Từ chối thì không ghi gì.
  - `release_due(now=None)` — job (gọi trong `renter_tick`): nhả mọi chỗ `held` khi đủ 7 ngày (≥ 7×86400 s từ
    `held_at`) / yêu cầu đóng-hết hạn / khách tắt / căn không còn ở trạng thái còn trống / công tắc tắt. Chạy lại
    không đổi gì.
  - `full_notice_button(mr_id, broker_id, now)` → `None` hoặc `{"text": SC1 với giá từ cài đặt, "path": "/sponsor/<mr>"}`;
    `None` khi off / renter_off / already_sent / cap_full / MG không có căn đạt. Hết credit vẫn trả nút (2.1.2).
- **H2 `sponsor_holds.request_id` = id `match_requests`** (MG chỉ biết mr). Mỗi `(mr, MG)` gửi đúng một lần mãi
  mãi (UNIQUE đợt 1) — kể cả sau khi chỗ giữ đã nhả.
- **H3 «Khách mở căn»** = `webapp.api_renter.get_offer_home(tg, rid, offer_key)` của chủ yêu cầu trả 200 cho căn có
  chỗ giữ `held` → `sponsor_credit.spend(hold_id)` (đợt 1). Lỗi khi trừ: vẫn trả 200, lần mở sau trừ. Câu trả lời chi
  tiết có `"sponsored": true`. Chỗ giữ `released` → căn không còn (404).
- **H4 Trang khách** `get_offers` thêm khoá `"sponsored"`: `None`/thiếu khi ẩn; ngược lại
  `{"title": SR4, "label": SR1, "homes": [căn công khai + "sponsored": true]}` (≤ 3, chỉ chỗ `held|spent`).
  `homes`, `summary`, `offer_stats().count` KHÔNG đổi vì căn tài trợ. Ẩn khi: công tắc tắt, khách chưa bật/đã tắt.
- **H5 Bot thẻ nháp**: `renter_rules.draft_sponsored_button(tg, lang, now)` → `None` khi công tắc tắt, ngược lại
  `{"text": "☐ Nhận thêm căn tài trợ" | "☑ Nhận thêm căn tài trợ", "callback_data" ≤ 64 byte}`;
  `renter_rules.toggle_draft_sponsored(tg, token, now)` → `{"ok": True, "on": bool}` chỉ đổi nháp; `submit_draft`
  ghi qua `set_opt_in(..., "renter_bot", lang nháp)` khi khác giá trị cũ. Nháp không có giá trị riêng thì lấy lựa
  chọn hiện tại (điền sẵn, mục 13).
- **H6 Mini app khách**: `GET /api/renter/profile` và `GET /api/renter/request/<rid>` có
  `"sponsored": {"show": bool, "on": bool}` (`show` = công tắc bật); `POST /api/renter/sponsored` `{"on": bool}` →
  200 `{"ok": true, "on"}`, 403 `{"error": "sponsor_closed"}` khi tắt, 401 không vé khách.
- **H7 Mini app MG**: `GET /api/sponsor/pick/<mr>` → 200 `{"state": "ok"|R, "available", "listings": [{"id", "ok",
  "missing_text"}]}` (`missing_text` = `sponsor_rules.missing_text_vi`), 403 `sponsor_closed` khi tắt;
  `POST /api/sponsor/send/<mr>` `{"listing_id"}` → 200 `{"ok": true, "available"}`, 403 `sponsor_closed`, 409
  `{"error": R}`, căn không phải của MG → 403/404. Trang `webapp/static/v3/pages-sponsor.js`, route
  `/sponsor/:mr`, `API.sponsorPick/sponsorSend` trong `api2.js`.
- **H8 Câu chữ**: MG ở `account/sponsor_text.py` (SC1, SC2, SC5B, SC6, SC7, SC12, SC13 = CLOSED_BODY, SENT,
  PICK_SCREEN_TITLE, PICK_SEND_BTN, BALANCE_LABEL, TOPUP_BTN, EDIT_BTN, RELEASED + RELEASED_REASONS `{removed, renter_off, closed}`; chỗ trống `{gia}`, `{n}`, `{ten_can}`,
  `{Pn}`); khách ở `renter/renter_text.py` (`sponsored_label|title|optin|note|privacy|what`; chỉ vi ghim nguyên văn,
  en/ru/zh/ko phải có nhưng chưa duyệt).
- **H9 CHỈ gửi khi yêu cầu đã đủ chỗ tự nhiên (Khanh quyết 07/12, popup — thay cách hiểu cũ «không bắt»):**
  vòng hiện tại đã đủ trần (`lead_priority.held_count(mr, include_renter_asked=False) >= round_state(mr)["cap"]`,
  cùng điều kiện khiến `hold_slot`/`propose_refusal` trả `full`). Còn chỗ miễn phí → `send` trả
  `{"ok": False, "reason": "natural_open"}`, không giữ credit, không ghi gì; `full_notice_button` = `None`;
  `GET /api/sponsor/pick/<mr>` → `state = "natural_open"`; `POST /api/sponsor/send/<mr>` → 409 `natural_open`.
  `natural_open` không dính: vòng đầy sau đó thì cùng MG gửi được. Thứ tự kiểm (H1) thành: off → renter_off →
  natural_open → already_sent → cap_full → duplicate/not_eligible → no_credit. Harness: `rw.scene()` mặc định thêm MG
  tự nhiên thứ năm (B6) để vòng đầy; `scene(full=False)` / `ready(full=False)` để thử còn chỗ; `rw.full_request(tg)`
  cho yêu cầu thứ hai đã đầy.

## Mâu thuẫn nguồn (đã chốt theo mục số lớn / memory)
- Mục 2.2.2–2.2.3 (2 căn, chen từ vị trí 4) ↔ mục 9 + memory: **3 căn, mục riêng** — test theo mục 9.
- Mục 2.3 / 9 «trừ lúc gửi, hoàn khi khách chưa thấy» ↔ mục 10.2: **giữ lúc gửi, trừ khi mở, nhả** — test theo 10.2;
  không có dòng `refund` ở đường thường.
- Mục 8 SR2 «câu hỏi Có/Không» ↔ 11, 13: **nút ☐/☑ trên mọi thẻ nháp + ô tích + công tắc** — test theo 13.
- Mục 8 câu «tài trợ» phía MG ↔ 14: **MG «quảng cáo», khách «Tài trợ»** — có ca kiểm chéo.
- SC5 dài (mục 8) ↔ SC5 ngắn «Thiếu …» (14/15, đợt 1 `missing_text_vi`).
- Nhãn: README mẫu cũ ghi «màu nhấn tím, chưa đo tương phản» ↔ memory 07/12 tối: **cam đặc `--b-primary`/`--b-on-primary`**.
  Cặp này chưa có trong số đo `contrast.py` → người code phải chạy lại và ghi số (cổng CLAUDE.md), test không đo.
- Mục 10.3 «khách không được hỏi câu SR2 khi tắt» = nút không hiện (H5); câu trả lời cũ giữ nguyên.
- Tin bot cho MG khi trừ (SC6) / khi nhả 7 ngày (SC12) và tin «đã gửi» (SENT): chỉ ghim câu, CHƯA ghim việc gửi tin
  (nguồn không nói gửi lúc nào, có gộp không) — đợt code tự đề xuất, điều phối duyệt.

## Câu chờ duyệt → Khanh DUYỆT nguyên văn bản vi 07/12 (qua điều phối); test ghim vi, bản en vẫn nháp
- Câu 1 ghim ở `renter_text` kind `sponsored_what` (vi); trang khách hiện qua link «Căn tài trợ là gì?».
- Câu 2 ghim ở `account/sponsor_text.RELEASED` + `RELEASED_REASONS` (vi). Lúc gửi tin (gộp hay từng lần) chưa ghim.
1. Màn «Căn tài trợ là gì?» (link dưới ô tích form + công tắc Riêng tư):
   - vi: «Căn tài trợ là căn môi giới trả phí để giới thiệu tới bạn. Căn vẫn phải hợp nhu cầu bạn đã gửi và đủ thông
     tin như các căn khác, luôn có nhãn «Tài trợ» và nằm ở mục riêng dưới các căn đề xuất, tối đa 3 căn. Căn tài trợ
     không thay hay đẩy xuống các căn đề xuất thường. Bạn bỏ chọn được bất cứ lúc nào ở Riêng tư & hồ sơ.»
   - en: «Sponsored homes are homes a broker pays to show you. They still have to match the request you sent and be
     as complete as any other home. They always carry the «Sponsored» label and sit in their own section below your
     suggestions, at most 3. They never replace or push down your regular suggestions. You can turn them off any
     time in Privacy & profile.»
2. Tin MG khi chỗ giữ bị nhả vì căn bị gỡ hoặc khách tắt nhận tài trợ (không trừ credit):
   - vi: «Căn quảng cáo {tên căn} không còn hiện cho khách ({lý do}) nên em không trừ credit. Số dư khả dụng: {n}.»
     với {lý do} ∈ «căn đã gỡ» / «khách đã tắt nhận căn tài trợ» / «yêu cầu đã đóng».
   - en: «Your promoted home {home} is no longer shown to the renter ({reason}), so no credit was used. Available
     balance: {n}.» với {reason} ∈ «the home was removed» / «the renter turned off sponsored homes» / «the request
     was closed».
