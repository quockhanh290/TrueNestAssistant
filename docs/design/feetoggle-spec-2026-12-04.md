# FEETOGGLE — đặc tả (Khanh chốt Q1–Q5 ngày 04/12/2026)

Nền: `docs/research/fee-toggle-2026-12-04.md`. Câu chữ: `docs/research/fee-toggle-copy-2026-12-04.md`
(**CHỜ DUYỆT** — code chỉ đặt chỗ, xem mục 6).

Công tắc: `TRUENEST_FEE_ENABLED` (`db/settings.py:74`). Không thêm cài đặt mới.

**Cấm đụng:** `bot.py`, `webapp/server.py`, `account/consent_gate.py`, `docs/legal/**`, v2 (`webapp/static/v2/**`).

**Nhánh pháp lý (CONSENTGATE) đang làm lại `pages-terms.js` và GET `/api/terms` trong `webapp/api.py`:**
- C2: chỉ thêm khoá `fee_status` vào `db/broker_terms.terms_payload` + **đúng một dòng hiển thị** trong
  `pages-terms.js`; không đổi cấu trúc trang đó.
- `webapp/api.py`: chỉ thêm khoá `"enforced"` vào dict trả về của `get_pay` (một dòng), không chạm hàm nào khác.

## 1. Hai hàm đọc mới — `db/deal_source.py`

- `fee_enforced(path=None) -> bool`: `bool(settings.get("TRUENEST_FEE_ENABLED", path))`. **Chỉ công tắc**, không
  xét chế độ dùng thử (dùng thử không đổi luật nợ hôm nay).
- `fee_started_at(path=None) -> float | None`: khi công tắc đang bật, thời điểm (epoch) của dòng
  `settings_audit` mới nhất có `key='TRUENEST_FEE_ENABLED'` và giá trị mới là true; không có dòng nào (bật bằng
  env) → `None`. Công tắc tắt → `None`.

## 2. Q1 «Treo»: tắt thì không nhắc, không chặn; nợ vẫn hiện, vẫn trả được

`db.deals.overdue_fees` / `unpaid_deals` **giữ nguyên** (là số liệu hiển thị và trả tiền). Chỉ các chỗ *chặn* và
*nhắc* đọc thêm `fee_enforced()`:

| # | Chỗ | Khi `fee_enforced()` là False |
|---|---|---|
| G1 | `listings/write_core.py:79-92` (cửa đăng tin duy nhất, giữ nháp) | Không giữ, không gọi `debtgate.hold`, đăng như người không nợ |
| G2 | `db/listing_rules.py:1101 debt_refusal` (đăng lại căn; dùng ở `review_queue`, `feat_listings`, `feat_stale`) | Trả `None` |
| G3 | `db/broker_terms.py:75 fee_overdue` (điểm đọc nợ duy nhất của FEEBLOCK: không nhận khách TrueNest, câu báo lần đầu, `terms_payload.fee_overdue`) | Trả `{"count": 0, "total_vnd": 0, "oldest_overdue_days": 0, "deal_ids": []}` |
| G4 | `account/ops_signals_money.py:67 fee_overdue` (tín hiệu ops + nút Nhắc nợ) | Trả `[]` |
| G5 | `/api/pay` payload (`webapp/api.py:2207` vùng hàm đó) | Thêm `"enforced": bool`. Trang `/v3/pay` (`pages-pay.js:83`, `:90`) **không** hiện mệnh đề «tin mới vẫn được giữ ở nháp…» / «Tin vẫn giữ ở nháp,» khi `enforced` false (bỏ mệnh đề, không câu mới) |

Không đổi: dòng «Phí cần thanh toán» ở trang chính (`fee_due`), màn Hoa hồng, tải bill, duyệt bill.
Nháp đã bị giữ trước khi tắt: **không tự đăng**; vì G1 không chặn nữa, môi giới bấm Lưu/Đăng là đăng được.
Bật lại: mọi chỗ trên chạy lại như cũ; `feeblock_debt_state` tự đặt lại nên câu báo lần đầu FEEBLOCK được gửi
lại một lần — chấp nhận.

## 3. Q5 + trạng thái: câu phí theo công tắc

Dùng `fee_charging_now()` (đã có, = công tắc bật **và** không dùng thử) cho câu *hứa phí*:
- `db/broker_terms.py:131 plan_note_vi`: chỉ thêm câu «Phí khách TrueNest (… hoa hồng) áp dụng cho mọi gói.»
  khi `fee_charging_now()`; câu «Gói Premium không bao gồm…» luôn giữ.
- `terms_payload` thêm `"fee_status": {"charging": fee_charging_now(), "since": fee_started_at()}`.
  `webapp/static/v3/pages-terms.js` vẽ một dòng trạng thái (C2) trên đầu trang, chữ lấy từ bảng chữ (mục 6),
  ngày định dạng dd/mm/yyyy giờ Việt Nam; bản en qua `webapp/static/v3/i18n-en.js` như các chuỗi khác.

## 4. Q4: tin báo khi bật

Trong `db/settings.set` (và `reset`) — **cùng giao dịch** ghi `settings` + `settings_audit`, trước `commit` —
khi `key == "TRUENEST_FEE_ENABLED"` và giá trị cũ false, mới true:
- với mỗi `broker_id` phân biệt trong `broker_terms_acceptance`: `INSERT OR IGNORE INTO outbox_notifications`
  id `fee-on:{int(at)}:{broker_id}`, ntype `broker_text`, payload
  `{"broker_id", "text": fee_on_text(broker_id, at), "parse_mode": None, "reply_markup": <nút web_app mở /v3/terms>}`.
  Mẫu: `db/gate.py:288-299` (pilot_ended). `broker_text` đã nằm trong giờ yên lặng (`db/notify.py:217`) và chặn
  khi môi giới chặn bot (`db/outbox_block.py:38`).
- `fee_on_text(broker_id, at)` đặt ở `db/broker_terms.py` cạnh các câu phí khác, đọc `{rate}`, `{window}` từ
  cài đặt, `{pn}` từ `broker_pronoun`.
- Tắt → không gửi gì. Bật khi đã bật → không gửi.
- `broker_clients/feat_match.py:1231` (xử lý `broker_text`): nếu payload có `reply_markup` dạng dict thì gửi kèm
  (`InlineKeyboardMarkup.de_json`); không có thì như cũ. Theo mẫu `debt_text.pay_markup_dict`.

## 5. Q2: màn Quản trị

- `db/settings.py` REGISTRY: `help_` của `TRUENEST_FEE_ENABLED` và `PILOT_MODE` lấy từ bảng chữ (C4).
- `webapp/static/v3/pages-admin3.js confirmText`: nhánh riêng cho `TRUENEST_FEE_ENABLED` (bật / tắt), chữ C4.

## 6. Câu chữ (ĐÃ DUYỆT 04/12 — dán nguyên văn)

Nguồn duy nhất: `docs/research/fee-toggle-copy-2026-12-04.md` mục C2, C3, C4 (C1 không thuộc nhánh này).
Python: một dict `FEETOGGLE_TEXT` trong `db/broker_terms.py` (C3 vi + nút, C2 vi/en nếu máy chủ dựng).
JS: C2 trong `pages-terms.js` (en qua `i18n-en.js`), C4 trong `pages-admin3.js`; `help_` của REGISTRY lấy C4.
Chỗ trống: `{date}` dd/mm/yyyy giờ Việt Nam, `{rate}` như `numbers()['rate_text']` (vd «30%»), `{window}` số
ngày, `{pn}` `broker_pronoun`. Test so **nguyên văn** sau khi điền chỗ trống.

## 7. Cổng kiểm

Test chấp nhận: `tests/acceptance/feetoggle/` (viết trước, đỏ đúng lý do). Nộp khi: test đó xanh + tầng nhanh
xanh + `tests/acceptance/deal30`, `tests/acceptance/admincfg`, `tests/test_feeblock_01_12.py`,
`tests/test_commrec_*.py` xanh; mọi lệnh `--timeout=120`. Đột biến (mục MUTATIONS.md trong thư mục test) phải
làm đỏ ít nhất một test.

## 8. Chốt các chỗ mơ hồ (theo test chấp nhận)

- `{date}` của C3 = ngày giờ Việt Nam của `at` dòng nhật ký bật.
- Nút C3: đúng 1 nút, chữ «Xem điều khoản phí», đường dẫn chứa `/v3/terms`.
- `fee_started_at` = `at` dòng nhật ký bật mới nhất; bật chỉ bằng env → `None`.
- C2 en: thêm vào `webapp/broker_text.py` rồi chạy `python tools/gen_broker_i18n.py` để sinh lại `i18n-en.js`
  (không sửa tay `i18n-en.js`).
- `pages-pay.js`: mỗi dòng chứa «giữ ở nháp» phải đọc `enforced` ngay trên dòng đó.
- Tin báo gửi mọi môi giới có dòng trong `broker_terms_acceptance` (không lọc phiên bản), mỗi người một tin.
