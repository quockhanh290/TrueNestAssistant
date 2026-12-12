# Bản tin thị trường (gói Premium) — đặc tả màn v3 + API + khối tin bot — 11/12/2026

Mẫu chuẩn: `ui/market-bulletin-2026-12-10/` ảnh 01–18 (bố cục), `cau-duyet-11-12.md` (40 câu, **CHƯA duyệt**),
`cau.md` mục «Luật sinh thẻ», «Tab Số liệu». Đường số: `docs/design/market-bulletin-radar-pipeline-2026-12-11.md`
(gọi tắt «thiết kế đường số»). **market.db là giao diện cố định**; phần đọc Radar để dựng market.db KHÔNG thuộc
đặc tả này (còn chờ Khanh chọn đường A/B).

Test chấp nhận (đỏ tới khi có code): `tests/test_market_bulletin_cards.py`, `_api.py`, `_bot.py`, `_static.py`,
bộ dựng DB mẫu `tests/market_bulletin_fixture.py`.

Ba nhãn: **[đã xác minh]** đã đọc code/đo, kèm chỗ; **[thiếu bằng chứng]** có dấu hiệu, chưa đủ; **[chưa kiểm]** chưa ai nhìn.

---

## 0. Quyết định đã có (Khanh 10–11/12) và hệ quả

1. Ba tab «Nên làm» / «Thị trường» / «Số liệu» (Số liệu = Tra giá thước giá kiểu A ở trên + Số liệu tuần ở dưới).
2. Gói Miễn phí thấy việc số 1, phần còn lại khoá. **Cắt ở máy chủ**: thân trả về cho Free không chứa thẻ 2..N,
   không chứa tab Thị trường, Số liệu.
3. **Ngân sách khách = cửa sổ trượt 90 ngày, tính lại mỗi ngày** (11/12). Tham số `budget_window_days`, mặc định 90,
   do lượt dựng market.db áp dụng và ghi vào `meta.budget_window_days`. Thay tên sai `demand_30d` /
   `budget_share_30d` của `data.py` (thật ra tính từ đầu, **[đã xác minh]** `ui/market-bulletin-2026-12-10/data.py`
   hàm `actions`: `m30 = [r for r in per if r["g"] == g and dist in r["dist"]]`, không cắt ngày). Hệ quả câu chữ:
   chân thẻ «{52} khách có ngân sách, từ 11/10» (câu 15) và chân Tra giá «…từ 11/10 (thiếu 18–30/10)…» (câu 31)
   **không còn đúng** → cần câu mới, xem mục 10.
4. **Tin bot sáng tính lúc gửi, app tính khi mở; chấp nhận lệch**, mỗi bên ghi giờ tính: API có `computed_at`,
   khối bot có giờ tính trong dữ liệu trả về và trong chữ.
5. Thẻ «Nên làm» tính khi mở bằng **một hàm thuần dùng chung** app + bot (thiết kế đường số mục 2.4).

## 1. Đường dẫn, startapp, số chạm

| Đường dẫn v3 | Màn | startapp |
|---|---|---|
| `/v3/market` | tab «Nên làm» | `market` |
| `/v3/market/thitruong` | tab «Thị trường» | `market_tt` |
| `/v3/market/solieu` | tab «Số liệu» | `market_sl` |

- Ba đường dẫn là **một màn**, khác tab mở đầu; đổi tab trong màn không thêm chạm, đổi bằng thay đường dẫn
  (không đẩy lịch sử). Dùng đường dẫn thay vì `?tab=` vì startapp không mang được «?» (**[đã xác minh]** chú thích
  `webapp/static/v2/router.js` dòng 785: «startapp không mang được "?"»).
- Thêm 3 khoá vào bảng `fromStartParam` (`webapp/static/v2/router.js` dòng 748, **[đã xác minh]** đây là nơi
  ánh xạ start_param → đường dẫn). Chữ thường + gạch dưới, đúng luật 16.
- **Chạm:** nút tin bot «Xem việc nên làm» / «Bản tin thị trường tuần» = 1 chạm. Từ trang chính: Trang chính ›
  Dashboard › dòng «Bản tin thị trường» = **2 chạm** (không thêm dòng ở trang chính). Dòng mới đặt trong màn
  Dashboard (`webapp/static/v3/pages-hub.js` route `/dashboard`, **[đã xác minh]** dòng 437). Free vẫn thấy dòng
  này (mở ra thấy việc số 1 + khoá) — Dashboard hiện đã khoá thống kê cho Free (`dashboard_locked`, **[đã xác minh]**
  `webapp/api.py` dòng 2590), nên dòng phải nằm **ngoài** khối bị khoá.
- Cập nhật `docs/design/v3-page-map-2026-11-23.md`: thêm hàng `/market` (3 đường dẫn, startapp, chạm 2 qua Dashboard,
  1 qua nút tin bot). Test `test_page_map_lists_market_route_with_two_taps` kiểm.

## 2. Nút của thẻ (màn hiện có, không màn mới)

| Thẻ | Nút | Đích | Căn cứ |
|---|---|---|---|
| price, threshold | Sửa giá | `/listings/<id>/edit?field=price_vnd` | route `/listings/:id/edit` **[đã xác minh]** `pages-forms-listing.js:576`; bot đã dùng `?field=` (`reminders/feat_remind_digests.py` khối DEMANDHOOK). Form v3 có đọc `field` không: **[thiếu bằng chứng]** — chỉ thấy `query.field` trong `webapp/static/v2/forms.js` (v3 nạp tệp này, `index.html` dòng 128) |
| fields | Bổ sung | 1 căn: `/listings/<id>/edit?field=<trường>`; ≥ 2 căn: `/listings?ids=<id1>,<id2>…` (≤ 20) | `ids` **[đã xác minh]** `pages-listings.js:276` đọc `ctx.query.ids`, cắt 20; máy chủ lọc theo `ids`: **[chưa kiểm]** |
| send | Chọn khách | `/listings/<id>/clients` | page-map hàng 20 **[đã xác minh]** |
| post | Bài đăng sẵn | `/tools/marketing` | **[đã xác minh]** `pages-tools3.js:177` |

Mọi đích ≤ 2 chạm từ trang chính theo bản đồ trang hiện có (đếm tới màn bắt đầu hành động).

## 3. Dữ liệu đầu vào

### 3.1 market.db (cố định, thiết kế đường số mục 2.2–2.3) — ràng buộc nội dung mà đặc tả này cần

- Đường dẫn: biến môi trường `MARKET_DB_PATH`; thiếu thì `<thư mục của config.DB_PATH>/market/market.db`
  (**[chưa kiểm]** trên VPS DB env có nằm ngay trong `/var/lib/truenest/<env>/` không). Mở `file:…?mode=ro&immutable=1`.
- `price_lookup.demand_ge` và `price_lookup.week_supply_le`: JSON `{mức: %}`, **mức theo lưới 0,5 tr từ 3 tới 40**,
  khoá viết kiểu `'%g'` (`"8"`, `"8.5"`, `"22"`). Thiết kế đường số ghi «mức 5..40 tr» không nói bước: đặc tả này
  chốt bước 0,5 vì câu thẻ nói đúng giá căn («có ngân sách từ {22} tr») — giá căn lệch lưới thì **không sinh thẻ giá**
  (không nội suy, không làm tròn lên mức có lợi cho kết luận).
- `market_week` thêm hai chỉ số dạng dài (không đổi lược đồ): `foreign_topic_pct` (dim = mã chủ đề, % trên bài khách
  viết tiếng nước ngoài trong tuần) và `field_pct` dùng dim = tên trường Radar (`wifi`, `contract_term`, …).
- `meta.budget_window_days` (mặc định `90`), `meta.data_day`, `meta.status` (`ok` | `thieu_cau`), `meta.week_start`,
  `meta.week_end`, `meta.prev_week_start`, `meta.built_at`.
- Ô «Tất cả» của `price_lookup` (district = `'Tất cả'`) dùng cho mệnh đề «Tính mọi khu» và thẻ mốc giá.

### 3.2 Căn của môi giới (DB env)

`db/market/listings.py::listing_inputs(broker_id, path=None) -> list[dict]` chuẩn hoá căn **đang chào** của chính
môi giới (`AVAILABLE_LISTING_STATUSES = ("submitted", "uncertain", "active")`, **[đã xác minh]**
`db/listing_rules.py:879`):
`{"id", "title", "price_m": giá/1e6, "bed": "studio"|"1"|"2"|"3+", "district": tên tiếng Việt, "fields": {"wifi",
"quiet", "lease_term", "deposit": True|False|None}}`. Căn thiếu giá/số phòng/quận → không vào. Khoá nào trong
`parsed` mang wifi / yên tĩnh / thời hạn / cọc: **[chưa kiểm]** (Codex đọc `db/listing_rules.py`,
`db/listing_supplements.py` trước khi viết, ghi nguồn vào docstring). Hàm thẻ chỉ nhận dict chuẩn hoá này.

## 4. Hàm thuần sinh thẻ — `db/market/cards.py`

```python
PARAMS = {
  "MIN_BUDGET_N": 30,        # thẻ giá / mốc giá chỉ khi ≥ 30 khách có ngân sách cùng loại (cau.md luật 2)
  "PRICE_MAX_SHARE": 50.0,   # thẻ giá khi % khách đủ ngân sách ở giá căn < 50     [đề xuất, chờ Khanh]
  "STEP_BACK": 0.5,          # mốc giá: lùi đúng 0,5 tr (cau.md luật 2)
  "STEP_GAIN_PTS": 5.0,      # … mà % khách đủ ngân sách tăng ≥ 5 điểm (cau.md luật 2)
  "Z_MIN": 2.0,              # thẻ xu hướng khi |z| ≥ 2 và đang TĂNG (cau.md luật 3)
  "LOW_N": 10,               # < 10 bài khách: chân thẻ «ít số» (cau.md luật 4)
  "FIELD_ASK_MIN": 20.0,     # thẻ bổ sung: ≥ 20 % khách nước ngoài hỏi            [đề xuất]
  "FIELD_LIST_MAX": 10.0,    # … và ≤ 10 % tin thị trường ghi (hoặc thị trường không có trường này) [đề xuất]
  "SEND_CHEAPER_MIN": 50.0,  # thẻ gửi khách: căn rẻ hơn ≥ 50 % tin cùng ô tuần này  [đề xuất]
  "SEND_MIN_SUPPLY": 30,     # … trên ≥ 30 tin tuần                                [đề xuất]
  "SEND_MAX_WEEK_DEMAND": 10,# … và khách tự tìm ô đó < 10 bài tuần                 [đề xuất]
  "MAX_CARDS": 5,
}
def cards(listings, market, params=None) -> list[dict]
```

`market` là kết quả `db/market/store.py::load_market(path=None)` (None khi chưa có tệp):
`{"meta": {...}, "cells": {(district, bed): hàng price_lookup, demand_ge / week_supply_le đã đổi thành {float: %}},
"week": {(metric, dim): {"value", "n"}} của meta.week_start, "prev_week": như trên của prev_week_start,
"trends": {topic: hàng topic_trend}, "insights": [{"rank","kind","params"}]}`.

Mỗi thẻ: `{"n": thứ tự 1.., "kind", "listing_ids": [...], "title", "why", "button", "sure", "low_data": bool,
"target": đường dẫn v3, "cell": {"district","bed"} | None, "nums": {...}}`. `nums` giữ số thô để test và để tin bot
dùng lại, không ghép chữ trong test.

Luật (mỗi luật một ca test, kèm ca biên):

| kind | Sinh khi | nums | Câu |
|---|---|---|---|
| `price` | ô (quận, số phòng) của căn có `demand_budget_n ≥ 30` **và** `demand_ge[giá] < PRICE_MAX_SHARE`; giá căn có trong lưới | `share` (ô), `budget_n`, `week_n`, `week_le` (% tin tuần ≤ giá), `share_all` (ô «Tất cả»), `lower_price` = `supply_median` của ô nếu < giá, `share_all_lower` | mk2.act.price (câu 10) |
| `threshold` | ô «Tất cả» cùng số phòng có `demand_budget_n ≥ 30` **và** `demand_ge[giá − 0,5] − demand_ge[giá] ≥ 5` | `price`, `new_price`, `share_old`, `share_new`, `base_n`, `week_median` (ô quận), `week_n` | mk2.act.threshold (câu 11) |
| `fields` | chủ đề t ∈ {wifi, quiet, lease_term, deposit}: `foreign_topic_pct[t] ≥ 20` **và** (`field_pct` của trường tương ứng ≤ 10 **hoặc** không có), có ≥ 1 căn thiếu t (`fields[t]` là False/None). Tiêu đề lấy tối đa 2 chủ đề có % hỏi cao nhất trong các chủ đề có căn thiếu. Trường thị trường: wifi→`wifi`, lease_term→`contract_term`; quiet, deposit: không có | `topics`, `ask_pct`, `field_pct`, `foreign_n` | mk2.act.fields (câu 12) |
| `send` | `week_supply_n ≥ 30` **và** `100 − week_supply_le[giá] ≥ 50` **và** `demand_week_n < 10` | `cheaper_pct`, `week_median`, `week_demand_n` | mk2.act.send (câu 13) |
| `post` | `topic_trend.z ≥ 2` (tăng) và chủ đề có câu thẻ đã có trong bảng câu (hiện chỉ `deposit`) | `topic`, `pct`, `prev_pct`, `z` | mk2.act.post (câu 14) |

- Mỗi căn tối đa **một** thẻ về giá: có `threshold` thì không sinh `price` cho căn đó (mốc giá cụ thể hơn).
  **[đề xuất, chờ Khanh]**.
- `low_data = True` khi cơ sở đếm của thẻ < 10 bài khách (send: `demand_week_n`; fields: `foreign_n`); chân thẻ dùng
  mẫu «chỉ {n} bài khách tuần này: ít số». Thẻ `price`/`threshold` **không bao giờ** sinh từ cơ sở < 30 (nên không
  bao giờ đề nghị sửa giá dựa trên «ít số» — luật 4).
- Thứ tự: price (giá căn giảm dần) → threshold → fields → send → post; cắt `MAX_CARDS`; đánh số `n` từ 1.
- 0 thẻ → `[]`. Không có market (None) → `[]`.
- Hàm **không** đọc DB, không đọc giờ, không ghi gì. Bot và API gọi cùng hàm.

## 5. API (máy chủ cắt Premium/Free)

Tệp `webapp/api_market.py`, route trong `webapp/server.py` (bảng `ROUTES`, **[đã xác minh]** dòng 561). Lớp giao
diện gọi qua `webapp/static/v2/api2.js` (lớp gọi API duy nhất của v3, **[đã xác minh]** `index.html` dòng 118):
thêm `market: function () {…'/api/market'}` và `marketLookup(district, bed)`.

Cổng gói: thêm `"market": "premium"` vào `FEATURE_TIER` và `"market": "Bản tin thị trường"` vào `FEATURE_NAME_VI`
(`db/gate.py` dòng 71/91, **[đã xác minh]**; bảng này tự sinh công tắc Quản trị `TIER_PREMIUM_MARKET`, dòng 108–110).
Kiểm bằng `gate.feature_refusal(broker_id, "market")` (**[đã xác minh]** dòng 403), thân từ chối như `_tier_refusal_body`
(`webapp/api.py:417`). Dùng thử chung/cá nhân → `effective_tier` premium (**[đã xác minh]** `db/gate.py` dòng 164).

### `GET /api/market` → `get_market_api(broker_id, now=None) -> (body, 200)`

```
{ "status": "ok" | "chua_ve",
  "tier": "premium" | "free",
  "computed_at": "2026-11-29T08:05:12+07:00",   # giờ VN lúc tính (quyết định 4)
  "data_day": "2026-11-28" | null, "built_at": …, "budget_window_days": 90,
  "week": {"start","end","prev_start"} | null,
  "todo":   null | {"lead", "stamp", "cards": [thẻ…], "locked_count": int, "foot"},
  "market": null | {"lead", "items": [{"rank","kind","title","why","link_card": n|null}], "foot"},
  "stats":  null | {"lookup": {…như GET /api/market/lookup…}, "weekly": {…}},
  "locked": null | {"error":"tier_required","feature":"market","required_tier":"premium","error_vi":…} }
```
- `status = "chua_ve"` khi không có tệp market.db **hoặc** `meta.data_day` < hôm qua (giờ VN của `now`). Khi đó
  `todo = null` (màn «Số hôm qua chưa về», câu 37). Có tệp cũ thì `market`/`stats` vẫn trả (bản tuần đã có) cho Premium.
- **Free:** `todo.cards` = đúng thẻ số 1, `todo.locked_count` = tổng − 1, `market = null`, `stats = null`,
  `locked` = thân từ chối. Chữ của thẻ 2..N không được xuất hiện ở bất kỳ đâu trong thân.
- `todo.lead` theo câu 8 (`{n}` việc, `{m}` căn = số căn đầu vào); thẻ có chữ đã ghép từ bảng câu.
- `market.items[i].link_card`: phát hiện `gap`→thẻ `price`, `foreign`→`fields`, `trend`→`post`; có thẻ đó thì ghi số
  thẻ, không thì null (câu 23 chỉ hiện khi có).
- `stats.weekly.apt`: mỗi số phòng `{this, prev, n, arrow}`; `arrow` theo mục 7.
- Ghi `market_card_log` (DB env, lược đồ thiết kế đường số mục 2.4) một dòng mỗi thẻ đã trả, `channel='app'`,
  `INSERT OR IGNORE` (khoá chính đã chống trùng trong ngày).
- 401: route không `public` → lớp `_auth` của máy chủ trả `{"error":"unauthorized"}` (**[đã xác minh]**
  `server.py` `_unauthorized`).

### `GET /api/market/lookup?district=&bed=` → `get_market_lookup_api(broker_id, district, bed, now=None)`
Premium; Free → 403 thân từ chối. Quận ngoài danh sách 6 quận + «Tất cả», hoặc bed ngoài studio/1/2/3+ → 400.
Thiếu tham số → ô của căn đầu tiên có thẻ giá, không có thì ô đầu tiên của căn, không có căn thì `("Sơn Trà","2")`.
Trả `{"district","bed","supply_n","supply_median","supply_p25","supply_p75","demand_budget_n","demand_median"
(null nếu < 30 → «ít khách»), "levels": [{"price","pct"}], "compare": [{"district","median","p25","p75",
"demand_median"|null}]}`. `levels` = bảng cố định theo số phòng: 2PN `[14,16,18,20,22,25]` (đúng mẫu ảnh 08);
studio/1/3+ **[đề xuất, chờ Khanh]** `[5,6,7,8,9,10]`, `[7,8,9,10,11,12]`, `[18,20,25,30,35,40]`.

## 6. Khối tin bot — `db/market/bulletin.py`

- `morning_block(broker_id, now, market=None, listings=None) -> dict | None`:
  `{"lines": [...], "button": {"text": "Xem việc nên làm", "web_app": "/market"}, "computed_at": iso, "n": k}`.
  Dòng: mỗi thẻ `price` có ô `demand_day_n ≥ 1` → câu 2; mỗi căn khác (không có thẻ `price`; căn có thẻ mốc giá vẫn được, như ảnh 01) có ô
  `demand_day_n ≥ 1` → câu 3; tiêu đề câu 1 với `{n}` = số dòng; tối đa 3 dòng. **0 dòng → None (không gửi khối)**. `data_day` khác hôm qua, hoặc
  `meta.status = 'thieu_cau'` (dòng dựa vào khách của ngày D) → None. Free: **[chờ Khanh]** (mục 10).
- `monday_block(broker_id, now, …)`: chỉ khi `now` là Thứ Hai giờ VN; câu 5 + mỗi thẻ một dòng «{n}. {tiêu đề thẻ}»
  + câu 6 (từ phát hiện `lease`) + nút «Bản tin thị trường tuần» → `/market/thitruong`. Thứ Hai: khối tuần **thay**
  khối ngày. 0 thẻ → None.
- Ghép vào tin sáng: `db/remind_digests.build_morning_brief(..., market_lines=(), market_buttons=())`
  (**[đã xác minh]** hàm ở `db/remind_digests.py:90`, đã có mẫu `demand_lines`/`funnel_lines`, cắt chữ bằng
  `_fit_morning_sections`). Khối thị trường đặt **cuối**, sau «👀 Người đang tìm thuê»; nút của khối có chỗ giữ như
  `demand_buttons`. Gọi từ `reminders/feat_remind_digests.py::_morning` (**[đã xác minh]** chỗ dựng `demand_lines`).
  Ghi `market_card_log` `channel='bot'`.
- Giờ tính: dòng cuối khối «{hh:mm} … » theo câu mới `mk2.day.computed` (chờ duyệt, mục 10) và `computed_at` trong dict.

## 7. Số liệu tuần: mũi tên giá

`db/market/stats.py::price_arrow(this_prices, prev_prices) -> "up" | "down" | None`: chênh trung bình
`d = mean(this) − mean(prev)`, sai số Welch `se = sqrt(var_this/n_this + var_prev/n_prev)`, KTC 95% `d ± 1,96·se`.
Không chứa 0 → mũi tên theo dấu; chứa 0 hoặc một bên < 30 tin → None (cau.md: «chỉ gắn mũi tên khi KTC 95% của chênh
trung bình không chứa 0»). Dùng công thức đóng thay bootstrap để kết quả cố định giữa hai lần mở. Đọc giá từ
`supply_offer` (căn hộ/condo/studio, `price_m` khác null, `day` trong tuần). Ca thật 2PN 22–28/11 (+0,25 tr, KTC
[−0,51; +1,01] bằng bootstrap, **[đã xác minh]** cau.md) phải ra None. Chủ đề «Khách nhắc gì»: mũi tên khi |z| ≥ 2.

## 8. Giao diện — `webapp/static/v3/pages-market.js` + `market3.css`

- Một `App.route` cho `/market`, `/market/thitruong`, `/market/solieu`; bố cục theo ảnh 02/03 (Nên làm), 06/07
  (Thị trường), 08/09/16/17 (Số liệu), 10 (Free), 11–14 (bốn trạng thái), tối 04/15/18.
- Bốn trạng thái (luật 13): đang tải = khung xám không chữ (câu 40, `UI.skWrap`); rỗng/chưa về = câu 37 + nút
  «Xem bản tuần» (mở `/market/thitruong`); lỗi mạng = câu 38 + «Thử lại»; 401 = câu 39 (dùng nhánh 401 chung của
  `UI.load`, **[thiếu bằng chứng]** chung cho mọi màn v3 — Codex xác nhận khi làm).
- Không nút đáy (màn tra cứu). BackButton qua lớp nền tảng. Không `fetch(`, `window.Telegram`, `location.` trong
  tệp màn (cổng CLAUDE.md). Màu chỉ qua `var(--…)`; nét biểu đồ dùng `--acc-blue-mark` / `--acc-orange-mark`
  (**[đã xác minh]** đã có trong `webapp/static/v3/tokens.css`), chữ dùng token gốc.
- Chữ màn: **một bảng câu duy nhất** `db/market/copy.py::MARKET_TEXT`; JS đọc `webapp/static/v3/market-copy.js`
  do `python -m db.market.copy --js` sinh ra (test so khớp tệp sinh với bảng). Chữ có số do máy chủ ghép sẵn.
- Haptics: đổi tab `selectionChanged` qua lớp gom rung sẵn có.

## 9. Bảng câu `db/market/copy.py`

- `MARKET_TEXT = {mã: mẫu}`; `STATUS = "cho_duyet"` tới khi Khanh duyệt nguyên văn (đổi thành `"da_duyet"` trong
  commit riêng); `SOURCE = "ui/market-bulletin-2026-12-10/cau-duyet-11-12.md"`.
- Chỗ trống đặt tên (`{n}`, `{title}`, `{price}`…), số định dạng Việt: `fmt_m(8.5) == "8,5"`, `fmt_m(20.0) == "20"`,
  `fmt_n(15545) == "15.545"`, `fmt_pct1(5.8) == "5,8"`.
- `render_js()` trả nội dung `webapp/static/v3/market-copy.js` (một object `window.TN_MARKET_TEXT`); `python -m db.market.copy --js`
  ghi tệp; test so tệp với `render_js()`.
- Câu mới chưa có trong tệp duyệt (bắt buộc có mã, chữ là NHÁP mục 10): `mk2.sure.budget` (không còn «từ 11/10»),
  `mk2.sure.week` (tuần là chỗ trống, không viết cứng «22–28/11»), `mk2.day.computed`, `mk2.lk.foot` (bỏ «từ 11/10»).
- Test so «khung câu» (thay mọi `{…}` bằng `{}`) của từng mã với dòng tương ứng trong `cau-duyet-11-12.md`: sửa chữ ở
  bảng mà chưa sửa tệp duyệt là đỏ.
- Mã tối thiểu: `mk2.day.title/price/repost`, `mk2.btn.todo`, `mk2.week.title/market`, `mk2.btn.week`,
  `mk2.todo.lead/stamp/foot`, `mk2.act.{price,threshold,fields,send,post}.{title,why,btn}`, `mk2.sure.{budget,week,low}`,
  `mk2.mk.lead/foot`, `mk2.ins.{lease,gap,area,foreign,trend}.{title,why}`, `mk2.ins.link`, `mk2.lk.*` (câu 25–31),
  `mk2.wk.*` (câu 32–35), `mk2.free.title/body`, `mk2.st.{empty,net,401}.*`.

## 10. Câu hỏi mở cho Khanh

1. Câu 15 / 31 nói «từ 11/10»; cửa sổ mới 90 ngày → đề xuất «{52} khách có ngân sách, 90 ngày qua» và chân Tra giá
   «Khách trả: ngân sách ghi trong bài khách tìm nhà 90 ngày qua, chỉ hiện khi có từ 30 khách ghi ngân sách.» Duyệt?
2. Câu mới giờ tính trong tin bot (`mk2.day.computed`): đề xuất «Tính lúc {08:05} sáng nay.» Duyệt?
3. Ngưỡng đề xuất chưa có trong luật: thẻ giá khi < 50 % khách đủ ngân sách; thẻ bổ sung ≥ 20 % hỏi / ≤ 10 % tin
   ghi; thẻ gửi khách rẻ hơn ≥ 50 % tin, ≥ 30 tin, < 10 bài khách tuần.
4. Một căn vừa đủ thẻ giá vừa đủ mốc giá: chỉ hiện mốc giá?
5. Gói Miễn phí trong tin bot sáng: có khối không, và nếu có thì 1 dòng + «{N} việc» đếm cả việc bị khoá hay không?
6. Bảng mức giá «Đặt giá này…» cho studio / 1PN / 3PN+ (mục 5).
7. Thứ Hai: khối tuần thay khối ngày (cau.md mục 6 câu 2 còn chờ).

### 10b. Khanh trả lời 11/12 chiều (popup qua điều phối)
1. Hai câu 90 ngày: dùng như đề xuất + thêm CHỮ NHỎ về độ phụ thuộc dữ liệu (câu 44, 45 trong cau-duyet, chờ duyệt).
2. «Tính lúc {08:05} sáng nay.»: DUYỆT.
3. Ngưỡng đề xuất: ĐỒNG Ý, giữ là tham số; thẻ có chữ nhỏ (câu 45).
4. Căn đủ cả thẻ giá và thẻ mốc giá: chỉ hiện thẻ mốc giá.
5. Miễn phí, tin sáng: một dòng «{N} việc cho căn của bạn», N đếm cả việc bị khoá; bấm mở app thấy việc 1.
6. Mức giá bảng «% khách đủ»: studio 5–10, 1PN 7–14, 2PN 14–25, 3PN+ 20–35 tr, bước 1–3 tr: ĐỒNG Ý.
7. Thứ Hai: khối tuần THAY khối ngày.

## 11. Lô cho Codex (mỗi lô một commit, danh sách tệp tường minh)

| Lô | Tệp tạo/sửa | Test phải xanh |
|---|---|---|
| L1 bảng câu + định dạng số | tạo `db/market/__init__.py`, `db/market/copy.py`; sinh `webapp/static/v3/market-copy.js` | `test_market_bulletin_static.py::*copy*`, `*fmt*`, `*generated*` |
| L2 đọc market.db + hàm thẻ + mũi tên | tạo `db/market/store.py`, `db/market/cards.py`, `db/market/stats.py`, `db/market/listings.py` | `test_market_bulletin_cards.py` |
| L3 API + cổng gói + nhật ký thẻ | sửa `db/gate.py` (2 dòng bảng), `db/migrate.py` (bảng `market_card_log`, **[chưa kiểm]** đúng chỗ thêm bảng), tạo `webapp/api_market.py`, sửa `webapp/server.py` (2 Route) | `test_market_bulletin_api.py` |
| L4 tin bot | tạo `db/market/bulletin.py`, sửa `db/remind_digests.py` (tham số `market_lines/market_buttons`), `reminders/feat_remind_digests.py` | `test_market_bulletin_bot.py` |
| L5 màn v3 | tạo `webapp/static/v3/pages-market.js`, `market3.css`; sửa `webapp/static/v3/index.html` (2 thẻ script + css), `webapp/static/v2/api2.js` (2 hàm), `webapp/static/v2/router.js` (3 khoá startapp), `webapp/static/v3/pages-hub.js` (dòng Dashboard), `docs/design/v3-page-map-2026-11-23.md` | `test_market_bulletin_static.py` |

Tệp dùng chung (`server.py`, `api2.js`, `router.js`, `db/gate.py`) → trước khi gộp chạy thêm tầng 2 theo CLAUDE.md.

## 12. Cổng kiểm khi nộp (CLAUDE.md)

1. Test lượt + tầng nhanh; L3/L5 thêm `python -m pytest tests --ignore=tests/acceptance -n 4`.
2. Không mã hex ngoài `tokens.css` trong `pages-market.js`, `market3.css`, `market-copy.js` (test tự động).
3. `fetch(` / `window.Telegram` / `location.` không có trong tệp màn (test tự động).
4. Ảnh 390×844 từ code thật: 3 tab sáng + tối, Free, 4 trạng thái, đặt cạnh ảnh mẫu 01–18; Khanh duyệt.
5. Sáng/tối + theme Telegram màu nút khác: app không đổi màu.
6. Thử Telegram thật một máy (iOS hoặc Android): startapp `market`, `market_tt`, `market_sl`, nút tin bot.
7. Đếm chạm: Dashboard › Bản tin thị trường = 2; mọi nút thẻ tới màn hiện có.
8. Số: market.db dựng từ bản chép 28/11 cho ra các số trên ảnh 02 (tới 0,1) — chỉ làm được sau khi có lượt dựng (ngoài phạm vi).

## 13. Bộ dựng market.db (lô L0) — `db/market/build.py`

Nguồn luật: thiết kế đường số mục 0 «CẬP NHẬT 11/12» (chuẩn), 2.2–2.3, 3, 4.3, 5.1; cách tính theo
`ui/market-bulletin-2026-12-10/data.py` (`supply_grid`, `actions`). Test: `tests/test_market_build.py` (35 ca),
bản chụp mini `tests/market_build_fixture.py`. Lược đồ đích = `tests/market_bulletin_fixture.py::SCHEMA` (hợp đồng
với L2, không thêm/bớt bảng hay cột; khoá meta thêm được).

**Lệnh.** `python -m db.market.build --snapshot-dir /root/backup-staging --out /var/lib/truenest/<env>/market/market.db
[--now ISO+07:00] [--force]`; hàm `build(snapshot_dir, out, now=None, force=False) -> int` (mã thoát). `now` mặc định
giờ máy, đổi sang giờ VN (+07:00). Hôm nay = ngày VN của `now`; ngày dữ liệu D = hôm nay − 1.

**Chọn bản chụp.** Tệp `sweep-YYYYMMDD-HHMMSS.db` và `supply-YYYYMMDD-HHMMSS.db`; chọn **từng loại độc lập** tệp có
tem ngày = hôm nay, `mtime ≤ now − 300 s`, tem lớn nhất. Thiếu một trong hai → không tạo/sửa tệp nào cạnh `--out`,
thoát **3**. Bỏ qua mọi tệp khác trong thư mục (analysis-, notify-…). Mở `file:…?mode=ro&immutable=1`; không tạo
`-journal/-wal/-shm`, không đổi cỡ/mtime bản chụp (test đặt tệp chỉ đọc).

**Đã xong thì thôi.** `--out` có sẵn với `meta.data_day = D` và `status='ok'`, không `--force` → thoát 0, không đụng tệp.

**Cửa sổ (D = ngày VN).**
- `supply_offer`: `kind='rent'`, `dup_of IS NULL`, `first_seen_date` ∈ [D−34, D], mọi loại BĐS.
  `k = sha256(post_id)[:16]`; `district` = tên tiếng Việt theo cột `district` (bảng `DIST_VI` của data.py; NULL giữ NULL);
  `bed` = `'studio'` nếu `property_type='studio'`, không thì `bedrooms` 0→studio, 1, 2, ≥3→`'3+'`, NULL→NULL;
  `price_m = price_vnd/1e6` nếu 1–100 tr, ngoài khoảng → NULL; `has_term/has_avail` = cột không NULL/rỗng;
  `pets_ok = pets='allowed'`; `has_includes` = `price_includes` không NULL/''/'[]'; `has_wifi/has_ac/has_kitchen` =
  `amenities` (JSON) chứa `wifi`/`ac`/`kitchen` (từ vựng đã đếm trên bản chép 28/11). Cờ luôn 0/1, không NULL.
- Giá `price_lookup.supply_*`: `supply_offer` có `day` ∈ [D−29, D], `ptype` ∈ apartment/condo/studio, `price_m` không
  NULL, `bed` không NULL. p25/p75 nội suy tuyến tính (`measure.quant`), trung vị `statistics.median`, làm tròn 1 số lẻ;
  `supply_hist` = `hist()` của data.py (19 ô). Ô `Tất cả` gồm cả tin không rõ quận.
  **Khác data.py có chủ ý:** data.py `profiles` coi studio = chỉ `property_type='studio'`; ở đây dùng một định nghĩa
  của `supply_grid` (căn hộ 0 PN cũng là studio) cho cả 30 ngày lẫn tuần.
- `week_supply_*`: như trên nhưng `day` ∈ [week_start, min(week_end, D)]; `week_supply_le` lưới 0,5 tr 3..40, khoá `'%g'`.
- Tuần: `week_start` = thứ Hai của tuần chứa D, `week_end` = +6, `prev_week_start` = −7 (khớp fixture L2).
- Khách: `sweep.stories` `is_demand=1`, qua `is_renter_request`, `creation_time` ≥ `min(runs.started_at)` (giờ VN; bỏ bài
  cuộn ngược trước khi hệ quét chạy — đúng data.py «2026-10-30 16:49:36») **và** ngày VN ∈ [D−89, D] (**cửa sổ trượt
  90 ngày**, Khanh 11/12; thay «từ 11/10» và sửa lỗi đã xác minh: khoá `demand_30d` của data.py thật ra tính từ đầu).
  Bỏ trùng theo `text_key` (140 ký tự đầu đã gập dấu), giữ **giờ sớm nhất**. `demand_post.k = sha1(text_key)` (40 hex),
  `source='sweep'`, `bed` như data.py (`bedrooms` 0→studio…, `property_type='studio'`→studio), `budget_m` =
  `max_price or min_price` /1e6, NULL nếu `per_person` hoặc ngoài 1–100 tr; `districts` = JSON danh sách quận đã sắp
  (gộp `areas[].district` + `district`); `topics` = JSON đã sắp của `rules.topics_in(text,'demand')`; `is_vi`.
- Ô khách `price_lookup` (8 quận của `DIST_VI` + `Tất cả`) × (studio, 1, 2, 3+) = **36 dòng luôn có**, ô rỗng n=0 và số NULL,
  `demand_ge='{}'` khi không ai ghi ngân sách. `demand_n` = bài có `bed` đó và quận nằm trong `districts` (Tất cả: mọi
  bài có `bed` đó); `demand_budget_n`, `demand_median` (1 số lẻ), `demand_ge` lưới 0,5 tr 3..40; `demand_day_n` = ngày D,
  `demand_week_n` = tuần chứa D.
- `market_week` (L0 chỉ cần): `supply_n` (mọi tin `supply_offer` trong tuần), `demand_n`, `foreign_n` (`is_vi=0`),
  `apt_median` dim = bed — cho tuần chứa D và tuần trước. `topic_pct`, `field_pct`, `foreign_topic_pct`, quận %,
  `budget_median`, `topic_trend`, `insight_week`: bảng phải có (lược đồ), nội dung thuộc **L0b** (chờ câu 3 của 13.3).
- `meta`: `schema_version='1'`, `data_day`, `week_start`, `week_end`, `prev_week_start`, `built_at` = `now` ISO giây
  +07:00, `snapshot_stamp` (tem sweep), `snapshot_stamp_supply`, `budget_window_days='90'`, `demand_since` =
  max(D−89, ngày của `min(runs.started_at)`), `supply_from`=D−34, `supply_to`=D, `radar_last_run_at` =
  `max(runs.finished_at)` nguyên văn, `status`, `code_release` (biến môi trường `CODE_RELEASE`, thiếu thì '').
- `status='ok'` khi số bài khách ngày D ≥ 15, dưới thì `'thieu_cau'` (vẫn đặt tệp, mã 0) — mục 4.1 ý 3.

**Riêng tư.** Chữ bài, tên, SĐT, đường, `price_raw`, mã bài/nhóm/người đăng chỉ đi qua bộ nhớ; không cột nào chứa
chúng; không ghi rồi xoá (test quét cả byte thô của tệp). Không log chữ bài.

**Đặt tệp.** Dựng `market.new.db` cùng thư mục (journal DELETE), `integrity_check='ok'` + có dòng, rồi: nếu có
`market.db` cũ thì chép thành `market.<data_day cũ YYYYMMDD>.db`, giữ 3 bản mới nhất theo tên; `os.replace` tệp mới.
Lỗi integrity / 0 dòng → xoá tệp mới, giữ cũ, thoát 5. Chạy lại cùng dữ liệu + cùng `now` → nội dung mọi bảng y hệt.

**Bộ đọc.** Chuyển các hàm cần dùng từ `docs/research/renter-questions-2026-12-10/` (`measure.text_key`, `quant`,
`budget_vnd`; `rules.fold`, `topics_in`, `is_vietnamese`, `TOPIC_IDS` và phần phụ thuộc) vào `db/market/reader.py`,
giữ nguyên hành vi; `broker_clients.client_request` gọi thẳng. Mã nghiên cứu không import lúc chạy.

**Lô L0 cho Codex** (một commit): tạo `db/market/build.py`, `db/market/reader.py`; `db/market/__init__.py` nếu L1 chưa
tạo (không sửa nếu đã có). Không sửa `copy/store/cards/stats/listings.py`, không sửa test/fixture. Test phải xanh:
`python -m pytest tests/test_market_build.py --timeout=120 -q` + tầng nhanh. Unit systemd / timer / `flock` / kiểm
tươi mục 4.1 ý 1–2 / tệp pulse: **L0c**, sau khi Khanh trả lời câu 1–2 của 13.3.

### 13.3 Câu hỏi mở
1. Kiểm tươi 4.1 ý 1–2 (lượt quét cuối sau 23:00 D, tin ngày D ≥ 50 % trung vị 7 ngày) còn cần không, khi bản chụp
   04:19 đã có tem hôm nay? Đề xuất giữ (bản chụp có thể là của Radar đang hỏng) — làm ở L0c.
2. 287 bài pulse 11–18/10: với cửa sổ 90 ngày chúng rơi dần khỏi cửa sổ 09–16/01/2027; còn nhập không (câu 6.5 cũ)?
3. `topic_trend.z`: đề xuất z hai tỉ lệ gộp; `insight_week` cần luật chọn 5 phát hiện — chưa có đặc tả.
4. Tuần = tuần chứa D (dở dang tới D, như fixture L2) hay tuần trọn vừa xong? Thứ Hai D chỉ có 1 ngày.

### 13.4 Chốt 11/12 (phiên tiếp nhận, theo lời Khanh «Cứ làm đi, cần duyệt lại cuối cùng thì ghi lại»; nằm trong danh sách chờ duyệt cuối)
1. Giữ hai bước kiểm «số còn tươi» của mục 4.1 — làm ở lô L0c sau L0.
2. KHÔNG nhập 287 bài pulse cũ: chúng rơi khỏi cửa sổ 90 ngày trong 09–16/01/2027, nhập phải đưa tệp dữ liệu vào repo hoặc chép tay lên VPS. Hệ quả: các ô Tra giá hiện thiếu phần khách 11–18/10 (đo lại số ô ≥ 30 khách khi L0 chạy trên bản chụp thật).
3. topic_trend.z dùng đúng công thức z hai tỉ lệ của mẫu (build.py hàm z2), |z| ≥ 2 mới gọi là đổi. insight_week: lô L0b, luật chọn 5 phát hiện viết sau, tab «Thị trường» dùng 5 mẫu phát hiện của cau-duyet 18–22, mỗi mẫu có điều kiện hiện riêng.
4. «Tuần» = tuần trọn Thứ Hai–Chủ nhật vừa xong (bản Thứ Hai và tab Thị trường nói «Tuần 22–28/11»); không dùng tuần dở dang.
Đã xác minh 11/12: lược đồ stories, runs, supply_items trên bản chụp VPS 20261211-041916 trùng bản chép 28/11 (cùng tên cột, kiểu, NOT NULL, mặc định, khoá; chỉ khác thứ tự cột) — đọc bằng user truenest, immutable=1, chỉ PRAGMA table_info. Tem sweep và supply đêm 11/12 cùng giây (041916).

## 14. Lô L0b + L5b — chỉ số tuần, `topic_trend`, `insight_week`, phần tuần của tab Số liệu (viết 11/12 tối)

Vì sao: đo 11/12 trên code L0–L5: `build.py::_insert_week` chỉ ghi `supply_n`, `demand_n`, `foreign_n`, `apt_median`;
`topic_trend` và `insight_week` rỗng → tab Thị trường không có phát hiện nào, thẻ `fields` và `post` không bao giờ sinh
(chúng đọc `foreign_topic_pct`, `field_pct`, `topic_trend`). Tab Số liệu thiếu nhãn tuần («Tuần  so với ») và 4 khối của
mẫu 16–17. Test: `tests/test_market_build_l0b.py` (bộ dựng + hàm chọn phát hiện), `tests/test_market_bulletin_weekly.py`
(API + màn). Bản chụp mini riêng: `tests/market_build_l0b_fixture.py` (số tính tay ở đầu tệp).
Mọi ngưỡng/luật dưới đây do phiên viết đặc tả tự đặt → nằm trong «CHỜ KHANH DUYỆT CUỐI» của cau-duyet-11-12.md.

### 14.1 Tập đếm của một tuần (tính trong `build.py`, từ chính các dòng đã làm sạch sẽ ghi vào `supply_offer`/`demand_post`)

Với mỗi tuần w ∈ {tuần `week_start` (W), tuần `prev_week_start` (P)}, ngày từ thứ Hai tới Chủ nhật:
- `S_w` = dòng `supply_offer` có `day` ∈ w (mọi loại BĐS, gồm tin không rõ quận) — cùng tập với `supply_n`.
- `D_w` = dòng `demand_post` có `day` ∈ w — cùng tập với `demand_n`. `F_w` = phần của `D_w` có `is_vi=0`.
- `A_w` = phần của `D_w` có `districts` khác `[]` (bài có nêu ít nhất một quận).

Nguồn cột Radar (qua cờ L0 của `supply_offer`, **[đã xác minh]** đọc `build.py::_load_supply` + lược đồ `supply_items`
bản chụp 11/12): `contract_term` → `has_term`; `availability` → `has_avail`; `pets='allowed'` → `pets_ok`;
`price_includes` → `has_includes`; `amenities` chứa `wifi`/`ac`/`kitchen` → `has_wifi`/`has_ac`/`has_kitchen`.
Phía khách: `demand_post.topics` = `reader.topics_in(text,'demand')` (đếm từ khoá, 45 mã `reader.TOPIC_IDS`).
**Radar không có trường tin cho:** yên tĩnh (`quiet`), chỗ làm việc (`workspace`), số tháng cọc (`deposit`: `supply_items`
CÓ cột `deposit` nhưng `supply_offer` — hợp đồng lược đồ L2 — không có cờ nên **không** dùng; thêm cờ = đổi lược đồ, chờ
Khanh), thang máy, ban công, … Khi trường không có thì không ghi dòng `field_pct` và câu/khối không bịa số.
Tỉ lệ điền thật của các cột trên bản chụp 11/12: **[chưa kiểm]** (mẫu 22–28/11 có: hợp đồng 7,9 %, wifi 5,8 %).

### 14.2 Chỉ số `market_week` mới (dạng dài; ghi cho CẢ W và P; với chỉ số %: `n` = **mẫu số**, khớp fixture L2)

| metric | dim | value | n | ghi khi |
|---|---|---|---|---|
| `topic_pct` | mỗi mã của `reader.TOPIC_IDS` (đủ 45, kể cả 0) | % bài `D_w` có mã đó | \|D_w\| | \|D_w\| > 0 |
| `foreign_topic_pct` | như trên | % bài `F_w` có mã đó | \|F_w\| | \|F_w\| > 0 |
| `field_pct` | `contract_term`, `availability`, `pets_allowed`, `price_includes`, `wifi`, `ac`, `kitchen` | % tin `S_w` có cờ = 1 | \|S_w\| | \|S_w\| > 0 |
| `area_pct` | `''` | % bài `D_w` thuộc `A_w` | \|D_w\| | \|D_w\| > 0 |
| `district_demand_pct` | 8 quận `DISTRICTS` (đủ 8, kể cả 0) | % bài `A_w` có quận đó trong `districts` (một bài nêu 2 quận tính cho cả hai; tổng có thể > 100) | \|A_w\| | \|A_w\| > 0 |
| `district_supply_pct` | 8 quận `DISTRICTS` | % tin `S_w` có `district` đó (mẫu số gồm tin không rõ quận) | \|S_w\| | \|S_w\| > 0 |
| `budget_median` | `bed` | trung vị `budget_m` của bài `D_w` cùng `bed`, `budget_m` khác NULL (mọi loại nhà) | số ngân sách | số ngân sách > 0 |
| `budget_ge_apt` | `bed` | % ngân sách ở dòng trên ≥ `apt_median` cùng tuần, cùng `bed` | số ngân sách | có cả `budget_median` và `apt_median` |

Làm tròn: % 1 số lẻ (`round(100*k/N, 1)`), trung vị 1 số lẻ (`statistics.median`). Mẫu số 0 → không ghi dòng (không chia 0,
không ghi NULL). Ánh xạ chủ đề khách ↔ trường tin (dùng cho khối «Khách hỏi, tin đăng có ghi không» và phát hiện):
`lease_term↔contract_term`, `move_in↔availability`, `pets↔pets_allowed`, `utilities↔price_includes`, `wifi↔wifi`,
`aircon↔ac`, `kitchen↔kitchen`. Lưu ý nghĩa (giữ như mẫu đã duyệt hình): `utilities` = khách hỏi giá điện nước, còn
`price_includes` = tin ghi giá đã gồm gì; `pets` phía khách đã bỏ câu phủ định, `pets_allowed` chỉ đếm tin ghi «cho nuôi».

### 14.3 `topic_trend` (chỉ ghi cho `week_start` = W; một dòng cho mỗi mã `reader.TOPIC_IDS`)

`n` = \|D_W\|, `prev_n` = \|D_P\| (mẫu số, khớp fixture L2); `pct`, `prev_pct` như `topic_pct` (1 số lẻ);
`z` = z hai tỉ lệ gộp tính trên **số đếm thô** (không trên % đã làm tròn), làm tròn 2 số lẻ:
`p1 = k_W/n`, `p2 = k_P/prev_n`, `p = (k_W+k_P)/(n+prev_n)`, `se = sqrt(p(1−p)(1/n+1/prev_n))`, `z = (p1−p2)/se`;
`se = 0` (cả hai tuần 0 % hoặc cả hai 100 %) → `z = 0.0`. `n = 0` hoặc `prev_n = 0` → không ghi bảng (không có tuần để so).
Đổi thật khi |z| ≥ `Z_MIN` = 2 (13.4 ý 3). Ca fixture: cọc 10/44 so 1/30 → z = 2,30; thang máy 12/44 so 0/30 → 3,12.

### 14.4 `insight_week` — luật chọn phát hiện (hàm thuần mới `db/market/insights.py`)

```python
PARAMS = {
  "MIN_DEMAND_N": 30,       # tuần W < 30 bài khách: KHÔNG phát hiện nào (cùng mức «ít» của bảng ngân sách)
  "LEASE_ASK_MIN": 30.0,    # (18) ≥ 30 % khách nhắc thời hạn thuê …
  "LEASE_FIELD_MAX": 15.0,  # … và ≤ 15 % tin ghi thời hạn («hầu như không ghi»)
  "LEASE_FOREIGN_MIN_N": 10,# … và ≥ 10 bài tiếng nước ngoài (câu có vế «Khách viết tiếng nước ngoài: x %»)
  "GAP_MIN_N": 30,          # (19) loại căn có ≥ 30 ngân sách tuần VÀ ≥ 30 tin căn hộ tuần
  "GAP_MIN_M": 2.0,         # … giá chào trung vị − khách trả trung vị ≥ 2 tr
  "AREA_MIN_N": 30,         # (20) ≥ 30 bài nêu khu (|A_W|) và ≥ 30 tin tuần
  "AREA_GAP_PTS": 15.0,     # … % khách nêu quận − % tin của quận ≥ 15 điểm
  "FOREIGN_MIN_N": 30,      # (21) ≥ 30 bài tiếng nước ngoài
  "FOREIGN_ASK_MIN": 20.0,  # … ≥ 20 % trong đó hỏi wifi (cùng FIELD_ASK_MIN của thẻ fields)
  "FOREIGN_FIELD_MAX": 10.0,# … và ≤ 10 % tin ghi wifi (cùng FIELD_LIST_MAX)
  "Z_MIN": 2.0,             # (22) chủ đề tăng có z ≥ 2 …
  "TREND_MIN_PREV_N": 30,   # … và tuần trước ≥ 30 bài khách
}
def select_insights(week, prev_week, trends, params=None) -> list[dict]   # [{"rank","kind","params"}]
```
`params` ghi đè từng khoá của `PARAMS` (`{**PARAMS, **(params or {})}`). Đầu vào đúng dạng `store.load_market` (`week`/`prev_week`: `{(metric, dim): {"value","n"}}`, `trends`: `{topic: hàng}`);
không đọc DB/giờ. `build.py` gọi hàm này với dict dựng từ chính số vừa tính rồi ghi `insight_week` (`params` = JSON
`sort_keys`, `ensure_ascii=False`). Chủ đề «có nhãn» = 20 mã có khoá `mk2.topic.<mã>` trong `copy.MARKET_TEXT`
(`copy.TOPIC_LABELED`, mục 14.6). Thứ tự xét = thứ tự hiện = thứ tự dưới; mỗi kiểu tối đa 1; kiểu không đủ điều kiện thì
BỎ, `rank` đánh liền 1..k (k có thể 0); không độn, không lấy kiểu khác bù chỗ.

| rank ưu tiên | kind | câu | hiện khi (tất cả, ngoài `demand_n(W) ≥ MIN_DEMAND_N`) | params |
|---|---|---|---|---|
| 1 | `lease` | 18 | `topic_pct[lease_term] ≥ LEASE_ASK_MIN`; `lease_term` có % cao nhất trong các chủ đề có nhãn (bằng nhau vẫn tính); `field_pct[contract_term]` có và ≤ `LEASE_FIELD_MAX`; `foreign_n ≥ LEASE_FOREIGN_MIN_N` | `ask_pct` = topic_pct, `field_pct`, `foreign_pct` = `foreign_topic_pct[lease_term]` |
| 2 | `gap` | 19 | với `bed` có `budget_median.n ≥ GAP_MIN_N`, `apt_median.n ≥ GAP_MIN_N`, có `budget_ge_apt`: `gap = apt_median − budget_median ≥ GAP_MIN_M`; chọn `bed` có gap lớn nhất, bằng nhau theo thứ tự studio,1,2,3+. Khách trả CAO hơn giá chào → không có câu → bỏ | `bed`, `budget_median`, `supply_median` = apt_median, `gap` = làm tròn tới 0,5 tr gần nhất (`floor(2x+0,5)/2`, «khoảng»), `share_ge` = `budget_ge_apt` |
| 3 | `area` | 20 | `district_demand_pct.n ≥ AREA_MIN_N`, `supply_n ≥ AREA_MIN_N`; quận có `demand_pct − supply_pct ≥ AREA_GAP_PTS`; chọn hiệu lớn nhất, bằng nhau theo thứ tự `DISTRICTS` | `district`, `demand_pct`, `supply_pct` |
| 4 | `foreign` | 21 | `foreign_n ≥ FOREIGN_MIN_N`; `foreign_topic_pct[wifi] ≥ FOREIGN_ASK_MIN`; `field_pct[wifi]` có và ≤ `FOREIGN_FIELD_MAX` | `foreign_pct` = round(100·foreign_n/demand_n, 1), `wifi`, `quiet`, `workspace` (= `foreign_topic_pct`, thiếu → 0), `field_wifi` |
| 5 | `trend` | 22 | trong chủ đề có nhãn có hàng `topic_trend` với `z ≥ Z_MIN` (chỉ TĂNG) và `prev_n ≥ TREND_MIN_PREV_N`: chọn z lớn nhất, bằng nhau theo thứ tự `TOPIC_LABELED`. Chủ đề không nhãn (vd. `elevator`) bỏ qua dù z cao hơn | `topic`, `pct`, `prev_pct`, `z` |

Phát hiện không có chữ bài/tên/SĐT: `params` chỉ gồm số, mã chủ đề, tên quận, mã `bed`.

### 14.5 Hợp đồng API bổ sung (`webapp/api_market.py`, chỉ THÊM khoá; khoá cũ giữ)

Nhãn tuần: hàm `copy.week_label(start_iso, end_iso)`: cùng tháng → `"23–29/11"`, khác tháng → `"30/11–6/12"` (ngày,
tháng không đệm 0; gạch ngang `–`). Dùng cho `mk2.mk.lead`, `mk2.wk.title`, `mk2.mk.none` (thay `_week_label` kiểu
`23/11–29/11`).
- `body.market`: thêm `stamp` = `mk2.mk.sent` với `date` = `week_end + 1 ngày` dạng `"30/11"` (thứ Hai gửi bản tuần).
  `items` rỗng → `lead` = `mk2.mk.none` (không nói «0 điều đáng biết»). `kind='gap'`: `bed_label` dạng câu
  `mk2.bed.<bed>` («2 phòng ngủ», không phải «2PN»). `kind='trend'`: `topic` = nhãn `mk2.topic.<mã>` hạ chữ cái đầu
  («Cọc» → «cọc», «Wifi» → «wifi»); mã không nhãn → bỏ mục.
- `body.stats.weekly` thêm:
  - `title` = `mk2.wk.title` với `week`, `prev_week` từ `week_label` (meta `week_start/week_end`, `prev_week_start/+6`);
    `week_label`, `prev_week_label`.
  - `topics`: `{"rows": [{"topic","label","pct","arrow"}]}` — tối đa 8 chủ đề **có nhãn** có `topic_pct` của W, xếp % giảm
    dần, bằng nhau theo `TOPIC_LABELED`; `label` = `mk2.topic.<mã>`; `arrow` = `"up"`/`"down"` khi hàng `topic_trend` có
    |z| ≥ 2 (dấu theo z), không thì `null`.
  - `budget`: `{"lead", "rows": [{"bed","budget_median","supply_median","n","few"}]}` — mỗi `bed` (studio,1,2,3+) có
    `budget_median` W; `supply_median` = `apt_median` W (thiếu → null); `n` = số ngân sách; `few` = n < 30 (`mk2.wk.budget.few`).
    `lead` = `mk2.wk.budget.lead` cho `bed` của phát hiện `gap` nếu có, không thì `bed` có n lớn nhất trong các `bed` n ≥ 30 có
    `supply_median`; không có → null.
  - `fields`: `{"rows": [{"topic","label","ask_pct","field_pct"}]}` — đúng thứ tự 4 cặp của mẫu 17: `lease_term↔contract_term`,
    `utilities↔price_includes`, `wifi↔wifi`, `pets↔pets_allowed`; thiếu một trong hai số → bỏ cặp; `label` = `mk2.wk.field.<mã>`.
  - `areas`: `{"lead", "rows": [{"district","demand_pct","supply_pct"}]}` — 3 quận có `district_demand_pct` W cao nhất
    (bằng nhau theo `DISTRICTS`), `supply_pct` thiếu → null; `lead` = `mk2.wk.areas.lead` với `area_pct` (thiếu → null).
  - `foot` = `mk2.wk.foot`.
  market.db cũ (chưa có L0b) → các `rows` là `[]`, `lead` null, không lỗi.
- Tên chỗ điền của khoá mới (test so «khung câu»): `mk2.mk.sent` {date}; `mk2.mk.none` {week}; `mk2.wk.budget.lead`
  {bed_label} {budget_median} {supply_median} (số qua `fmt_m`); `mk2.wk.budget.n`, `mk2.wk.budget.few` {n};
  `mk2.wk.areas.lead` {pct}; `mk2.lk.ruler.supply`, `mk2.lk.ruler.demand` {price}; `mk2.lk.ruler.band` {range}.

### 14.6 Bảng câu + giao diện (L5b)

- `copy.py` thêm: `TOPIC_LABELED` (20 mã, thứ tự = `TOPIC_VI` của `ui/market-bulletin-2026-12-10/data.py`), khoá
  `mk2.topic.<mã>`, `mk2.bed.<bed>`, `mk2.mk.sent`, `mk2.mk.none`, `mk2.wk.budget*`, `mk2.wk.fields*`, `mk2.wk.field.<mã>`,
  `mk2.wk.areas*`, `mk2.wk.foot`, `mk2.lk.ruler.*`, `week_label()`; câu nguyên văn ở cau-duyet mục «Thêm 11/12 tối (L0b+L5b)».
  Chạy lại `python -m db.market.copy --js`.
- `pages-market.js` (`weeklyHtml`): sau bảng giá, 4 khối theo mẫu 16–17, mỗi khối một phần tử `data-wk-block="topics|budget|
  fields|areas"`, ẩn khi `rows` rỗng; tiêu đề khối, chú giải, cột lấy từ `market-copy.js` (`copy('mk2.wk.…')`), không viết
  chữ tiếng Việt mới trong JS. Thanh: lớp `mk3-bar` (rãnh) + `<i>` (chuỗi 1: khách, `--acc-blue-mark`) và `<i class="o">`
  (chuỗi 2: tin đăng, `--acc-orange-mark`) như `.bar`/`.legend` của mock.css; % ≥ 10 hiện số nguyên, < 10 một số lẻ (như
  `bar()` của mock). Mũi tên chủ đề: ▲/▼ khi `arrow`. Chân khối tuần = `weekly.foot`.
- Thước giá (mẫu 08): SVG lớp `mk3-ruler`, trục số có vạch mỗi 5 tr, dải nhạt p25–p75, hai chấm có nhãn
  `mk2.lk.ruler.supply` («Giá chào {price} tr») và `mk2.lk.ruler.demand` («Khách {price} tr»; ẩn khi `demand_median` null),
  dòng dưới `mk2.lk.ruler.band` («Phần lớn tin chào {range} tr»). Chấm giá chào `--acc-blue-mark`, chấm khách
  `--acc-orange-mark` (như `.mk3-mark--supply/--demand` sẵn có), dải `--acc-blue-soft`; màu chỉ qua token.
- Ô dẫn tab Thị trường: `lead` + dòng nhỏ `market.stamp` (hàm `lead()` đã có tham số `stamp`).

### 14.7 Lô cho Codex (mỗi lô một commit, danh sách tệp tường minh)

- **L0b**: `db/market/build.py` (ghi chỉ số 14.2, `topic_trend` 14.3, gọi `select_insights`), tạo `db/market/insights.py`,
  `db/market/copy.py` (chỉ `TOPIC_LABELED` + khoá `mk2.topic.*`, `mk2.bed.*`) + `market-copy.js` sinh lại. Xanh:
  `tests/test_market_build_l0b.py`, `tests/test_market_build.py`, `tests/test_market_bulletin_static.py`.
- **L5b**: `webapp/api_market.py`, `db/market/copy.py` (khoá còn lại + `week_label`), `market-copy.js`,
  `webapp/static/v3/pages-market.js`, `market3.css`. Xanh: `tests/test_market_bulletin_weekly.py`,
  `tests/test_market_bulletin_api.py`, `tests/test_market_bulletin_static.py`, `tests/test_market_bulletin_cards.py` + tầng nhanh;
  ảnh 390px tab Số liệu (phần tuần) và Thị trường sáng/tối đặt cạnh mẫu 06/07/16/17.
- Không sửa `cards.py`, `store.py`, test/fixture có sẵn.

### 14.8 Ghi nhận khi viết (chưa sửa, ngoài phạm vi L0b/L5b)
- `api_market.py::_offer_prices` lọc `ptype='apartment'`, KHÔNG lọc `bed`, và chỉ `day >= week_start` không chặn trên: mũi
  tên «2PN» so mọi căn hộ mọi số phòng, tuần trước gồm cả tuần này, bỏ condo/studio — lệch mục 7 («căn hộ/condo/studio, day trong tuần»). **[đã xác minh]** đọc code; chưa có test
  bắt. Đề xuất sửa cùng L5b hoặc lô riêng.

## 15. Quyết định của Khanh 11/12 tối (đã duyệt — thay mọi chỗ «chờ duyệt cuối» ở 13.4 và 14)

Khanh chọn qua popup «Giữ hết 5» sau tệp `ui/market-bulletin-2026-12-10/duyet-nhanh-11-12.html`; cả 60 câu đã «Duyệt hết» chiều cùng ngày.
1. **Lưới giá 0,5 tr** cho bảng «Đặt giá này thì bao nhiêu % khách đủ ngân sách»; giá căn lệch lưới thì không sinh thẻ «Sửa giá».
2. **Nét biểu đồ chế độ tối dịu hơn**: chấm, vạch, dải dùng `--acc-blue-mark` / `--acc-orange-mark` (tối pha nền 88% / 82%); chữ giữ token gốc.
3. **Giờ dựng số 04:40, chạy bù 05:30 và 06:30 giờ VN** (`truenest-market@.timer`). Lịch trên VPS: Khanh chọn «Để sau», CHƯA bật — bật bằng `systemctl enable --now truenest-market@<env>.timer` khi Khanh cho.
4. **Mỗi bản (staging, prod) tự đọc bản chụp đêm của Radar** (`/root/backup-staging`), không dùng chung một lượt đọc.
5. **Không nhập 287 bài khách cũ (pulse)**; ngân sách khách tính 90 ngày gần nhất, từ 30/10.
6. **Kiểu %: một số lẻ mọi chỗ** (71,2% · 57,0% · 5,8%) trên màn, câu phát hiện và tin bot (`copy.fmt_pct1`, `pctBar`); Khanh nhắn thẳng «Để 1 chữ số thập phân có vẻ đáng tin cậy hơn đó», thay lựa chọn «57%» trước đó. Lệch mẫu ảnh 07/08 là chủ ý.
7. **Nạp muộn** (Khanh: «không làm chậm app»): 3 tệp bản tin chỉ tải khi mở `/market` (route ở `pages-hub.js`, `?v=` qua meta `tn-lazy-*`); lần mở đầu mini app không đổi so với trước bản tin (114 yêu cầu, 975 KB so với 974 KB).
