# FEERENT — phí giới thiệu tính theo tiền nhà (đặc tả, 11/12/2026)

Khanh chốt 11/12: «Ok vậy để trần 30tr», «25%». Nguồn số: `docs/research/fee-model-2026-12-11.md` Lượt 11–13
(nhánh `claude/fee-model-research-1112`). Popup 11/12: deal không có giá niêm yết → tiền nhà môi giới nhập
(bắt buộc cho ca này); ô số tháng bỏ trống = đủ phí.

## 0. Lượt này làm gì, không làm gì

- Làm: hàm tính, nhánh «tiền nhà» trong `fee_terms`, cột đóng băng trên deal, sửa deal tính lại, 2 ô Quản trị
  (sàn, trần) đi qua cơ chế 7 ngày của TERMSYNC, cờ «giá tự khai» cho Quản trị, lỗi «thiếu tiền nhà» ở API.
- **(Đã thay ở mục 9: công tắc là ô Quản trị `TRUENEST_FEE_ON_RENT`.)** Bản đầu: công tắc `FEE_BASIS` (hằng số). Lượt này để `"commission"`:
  mọi deal vẫn tính như cũ, không câu chữ nào tới môi giới đổi. Đổi sang `"rent"` là một commit riêng, làm SAU KHI
  Khanh duyệt nguyên văn câu chữ (mục 6) và có ý kiến luật sư về Điều 63 Luật KDBĐS. Commit đó đồng thời: nâng
  `broker_terms.CURRENT_VERSION` (mọi môi giới đồng ý lại), thay câu Điều khoản/landing, đổi mặc định
  `TRUENEST_FEE_RATE` 0.30 → 0.25.
- Test chấp nhận chạy nhánh `"rent"` bằng cách vá `deal_source.FEE_BASIS` trong test.

## 1. Công thức (hàm thuần `deal_source.rent_fee_vnd`)

```
rent_fee_vnd(rent_vnd, lease_months, rate, floor_vnd, cap_vnd) -> int
  rent_vnd <= 0 hoặc None        -> 0
  phi   = rate × rent_vnd
  san   = min(floor_vnd, FEE_MAX_SHARE × rent_vnd)        # FEE_MAX_SHARE = 0.25, hằng số
  phi   = max(phi, san)
  phi   = min(phi, cap_vnd)                                # cap_vnd <= 0 nghĩa là không trần
  lease_months là số và < 6      -> phi = phi / 2           # None = đủ phí (popup 11/12)
  x     = phi (số thực trước khi làm tròn)
  r     = làm tròn x tới 100.000 ₫ gần nhất, nửa lên (Khanh 11/12)
  r > x và r > FEE_MAX_SHARE × rent_vnd -> r = làm tròn XUỐNG x tới 100.000 ₫   # giữ lời hứa «không quá 25%»
  trả r (số nguyên, tính bằng số nguyên, không dùng round() của Python)
```

Ví dụ phải đúng (rate 0,25, sàn 1 tr, trần 30 tr):

| Tiền nhà | Số tháng | Phí |
|---|---|---|
| 8.000.000 | None | 2.000.000 |
| 8.000.000 | 12 | 2.000.000 |
| 8.000.000 | 5 | 1.000.000 |
| 8.000.000 | 6 | 2.000.000 |
| 3.000.000 | None | 700.000 (750k; làm tròn lên 800k vượt 25% nên làm tròn xuống) |
| 3.000.000 | 3 | 400.000 (375k → 400k, không vượt 25% tiền nhà) |
| 7.500.000 | 3 | 900.000 (937.500 → 900k) |
| 9.500.000 | None | 2.300.000 (2.375.000; 2,4 tr vượt 25% → xuống) |
| 9.500.000 | 3 | 1.200.000 |
| 200.000.000 | None | 30.000.000 (trần) |
| 200.000.000 | 2 | 15.000.000 (nửa sau trần) |
| 0 / None | bất kỳ | 0 |

Rate 0,20 (Quản trị hạ): 4.000.000 → max(800k; min(1 tr; 1 tr)) = 1.000.000; 3.000.000 → max(600k; 750k) = 750k → 700.000.

**Ghi chú số học:** khi rate = 0,25 thì sàn không bao giờ có tác dụng (25% tiền nhà ≥ min(1 tr; 25% tiền nhà)).
Sàn chỉ có nghĩa khi rate < 25%. Trần 30 tr chỉ chạm ở căn từ 120 tr/tháng.

## 2. Gốc tính phí (tiền nhà nào)

Theo thứ tự:
1. Deal gắn căn (`listing_id`) và căn có `parsed.price_vnd` > 0 → gốc = giá đó, `fee_base_source = "listing"`.
   Môi giới nhập ô tiền nhà khác giá niêm yết thì vẫn lấy giá niêm yết (ô tiền nhà vẫn lưu như ghi chép).
2. Không có (1) → gốc = `rent_price_vnd` môi giới nhập trên phiếu, nhưng không thấp hơn `budget_min` của khách
   TrueNest gắn với deal (`clients.budget_min` của `link["client_id"]`, nếu > 0): gốc = max(nhập, budget_min).
   `fee_base_source = "declared"`.
3. Không có cả hai:
   - lý do `charged` → `create_deal` từ chối: `FieldError("rent_price_vnd", "required")`, không ghi deal.
   - lý do `pilot` → không chặn; phí bóng = 0, `fee_base_source = "missing"`.
   - lý do `switch_off` hoặc khách riêng (`own`) → không cần gốc, phí 0 như nay.

Giá căn đổi sau khi ghi deal không đổi phí (gốc đã đóng băng).

**Ghi chú làm tròn:** ở đúng 25%, mọi số không chẵn 100k đều bị làm tròn xuống (làm tròn lên luôn vượt 25%).

Hạ giá sau khi khách mở căn: không khoá giá, chỉ gắn cờ (mục 8).

## 3. Cột mới trên `deals` (migration trong `db/core.py` `_migrate_deal_terms`, ALTER ADD nếu thiếu)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `fee_basis` | TEXT | `"rent"` hoặc `"commission"`; NULL = deal cũ = `"commission"` |
| `fee_base_vnd` | INTEGER | tiền nhà dùng làm gốc |
| `fee_base_source` | TEXT | `"listing"` / `"declared"` / `"missing"` |
| `fee_floor_vnd` | INTEGER | sàn lúc ghi deal |
| `fee_cap_vnd` | INTEGER | trần lúc ghi deal |

`fee_rate` vẫn là tỉ lệ lúc ghi. `fee_vnd` (charged) và `fee_shadow_vnd` (pilot) tính bằng `rent_fee_vnd` với các số
đóng băng. Deal `own` / `switch_off` ghi `fee_basis` theo `FEE_BASIS` hiện hành, phí 0.

## 4. `fee_terms` và sửa deal

- `fee_terms(broker_id, client_id, listing_id, commission_vnd, path=None, *, rent_price_vnd=None,
  lease_months=None)`: tham số mới chỉ theo tên, mặc định None để các nơi gọi cũ không vỡ.
  `FEE_BASIS == "commission"` → trả đúng như hiện nay, thêm `fee_basis="commission"` (các cột khác None).
  `FEE_BASIS == "rent"` → theo mục 1–2; dict trả thêm 5 khoá ở mục 3.
- `create_deal` truyền `rent_price_vnd`, `lease_months` vào `fee_terms` và ghi 5 cột mới.
- `update_deal`, deal `fee_basis == "rent"`:
  - đổi `lease_months` → tính lại `fee_vnd` (charged) hoặc `fee_shadow_vnd` (pilot) bằng số đóng băng trên deal.
  - đổi `rent_price_vnd` khi `fee_base_source in ("declared", "missing")` → gốc mới = max(nhập, budget_min) như
    mục 2, cập nhật `fee_base_vnd`, `fee_base_source = "declared"`, tính lại phí. Khi `"listing"`: không đổi phí.
  - đổi `commission_vnd` → KHÔNG đổi phí.
  - audit `fee_old` / `fee_new` ghi cho mọi trường làm phí đổi.
  - deal đã trả / đang có hoá đơn: giữ nguyên các chốt `_EDIT_GUARDS` hiện có.
- Deal `fee_basis` NULL hoặc `"commission"`: hành vi cũ giữ nguyên từng chữ (đổi hoa hồng thì tính lại theo tỉ lệ
  đã lưu). `deal_fee_vnd(deal, commission_vnd)` với deal `"rent"` trả `fee_vnd` đã lưu, không nhân hoa hồng.
- `shadow_fee_vnd(commission_vnd, path)` giữ cho deal cũ; deal mới ở `"rent"` không gọi nó.

## 5. Quản trị

- `db/settings.py`: thêm `TRUENEST_FEE_FLOOR_VND` (int, mặc định 1.000.000, 0–5.000.000, đơn vị ₫) và
  `TRUENEST_FEE_CAP_VND` (int, mặc định 30.000.000, 0–200.000.000; 0 = không trần), nhóm `money`, `money=True`,
  `MENU_OF` = `"money"`, đặt ngay sau `TRUENEST_FEE_RATE`.
- `db/terms_sync.py` `KEYS` thêm 2 khoá → lưu ở Quản trị = chờ 7 ngày như 4 số kia; `change_text` có nhãn cho 2 khoá
  (câu tới môi giới, NHÁP, mục 6).
- `webapp/static/v3/pages-admin3.js` `APPLY_NOTE` cho 2 khoá: «Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi
  giữ số cũ.» Icon: dùng icon sẵn có trong bảng Lucide của trang.
- Danh sách deal ở Quản trị: deal `fee_base_source == "declared"` hiện nhãn «giá tự khai»; `"missing"` hiện
  «thiếu tiền nhà». (Câu cho Khanh, không tới môi giới.)

## 9. FEERENT 4 — mọi mức lên Quản trị, công tắc trong Quản trị (Khanh 11/12 tối, popup)

Thay hằng số `FEE_BASIS` bằng ô Quản trị. **Bỏ `deal_source.FEE_BASIS`**; mọi chỗ đọc qua
`deal_source.fee_basis(path=None)` → `"rent"` khi `TRUENEST_FEE_ON_RENT` bật, ngược lại `"commission"`.

Ô mới trong `db/settings.py` (nhóm `money`, `money=True`, `MENU_OF` `"money"`, đặt cạnh các ô phí), và trong
`terms_sync.KEYS` (đổi ở Quản trị = chờ 7 ngày + tin báo + môi giới đồng ý lại):

| Khoá | Kiểu | Mặc định | Khoảng | Nhãn Quản trị |
|---|---|---|---|---|
| `TRUENEST_FEE_ON_RENT` | bool | False | | «Tính phí theo tiền nhà» |
| `TRUENEST_FEE_SHORT_LEASE_MONTHS` | int | 6 | 1–24 | «Hợp đồng ngắn được nửa phí (dưới N tháng)» |
| `TRUENEST_FEE_ROUND_VND` | int | 100.000 | 1.000–1.000.000 | «Làm tròn phí tới» |
| `TRUENEST_FEE_MAX_SHARE` | float, scale 100, «%» | 0,25 | 0,05–1 | «Phí tối thiểu không quá (% tiền nhà)» |

Nhãn tin đổi số (Khanh duyệt nguyên văn 11/12) — `terms_sync.change_text`:
- vi: «cách tính phí giới thiệu: theo hoa hồng → theo một tháng tiền nhà» (và chiều ngược: «theo một tháng tiền nhà →
  theo hoa hồng»); «hợp đồng ngắn được nửa phí: dưới {cũ} → dưới {mới} tháng»; «làm tròn phí tới {cũ ₫} → {mới ₫}»;
  «phí tối thiểu không quá {cũ%} → {mới%} tiền nhà».
- en: «fee basis: commission → one month's rent»; «half fee for leases under {old} → {new} months»; «fee rounded to
  {old ₫} → {new ₫}»; «minimum fee at most {old%} → {new%} of rent».

`rent_fee_vnd(rent, lease, rate, floor, cap, *, short_months=6, round_vnd=100_000, max_share=FEE_MAX_SHARE)`:
nửa phí khi `lease < short_months`; làm tròn theo `round_vnd`; `max_share` thay 25% ở cả sàn và luật làm tròn xuống.
Ba cột đóng băng mới trên deal: `fee_short_months INTEGER`, `fee_round_vnd INTEGER`, `fee_max_share REAL` (ghi lúc
tạo deal `"rent"`; sửa deal tính lại bằng số đóng băng; NULL → mặc định).

Quản trị `pages-admin3.js`: ICON + APPLY_NOTE cho 4 khoá («Số mới áp dụng sau 7 ngày kể từ lúc lưu. Deal đã ghi giữ
số cũ.»; công tắc: «Áp dụng sau 7 ngày; mọi môi giới phải đồng ý lại Điều khoản. Deal đã ghi giữ cách tính cũ.»).
Câu hỏi xác nhận khi gạt công tắc đi qua `termsAsk` như các số Điều khoản. Câu Quản trị chỉ tới Khanh.

## 10. FEERENT 5 — câu chữ landing, app, bot theo công tắc (Khanh duyệt nguyên văn 11/12)

Nguồn câu: bảng A và B của `docs/design/feerent-cau-chu-nhap-2026-12-11.md` (Khanh duyệt nguyên văn). Không thêm,
không bớt chữ. Luật chung:
- Công tắc TẮT (`fee_basis() == "commission"`): mọi câu GIỮ NGUYÊN từng ký tự như hiện nay (test cũ phải xanh).
- Công tắc BẬT: dùng câu mới. Số đọc từ Quản trị: `{rate}` = tỉ lệ, `{floor}` = sàn, `{cap}` = trần (₫, dấu chấm
  nghìn), «không quá {max_share} tiền nhà» = `TRUENEST_FEE_MAX_SHARE`, «dưới {short} tháng» =
  `TRUENEST_FEE_SHORT_LEASE_MONTHS`. Câu duyệt viết «25%» ở «không quá … tiền nhà» và «6 tháng»: đó là hai ô này.
- Điều khoản của một phiên bản chờ (TERMSYNC) đọc công tắc và số của CHÍNH phiên bản đó (`numbers_for_values` /
  `numbers_for_version`), không đọc giá trị hiện hành.
- Câu theo từng deal (hướng dẫn trả phí A9) đọc `fee_basis` ĐÃ LƯU trên deal, không đọc công tắc hiện hành.

`broker_terms.numbers()` (và `numbers_for_values`, `numbers_for_version`) trả thêm: `on_rent` (bool), `floor_text`,
`cap_text` («1.000.000 ₫»), `max_share_text` («25%»), `short_months` (int).

Danh sách chỗ (bảng A/B): A1 Điều 8 (`broker_terms.articles`), A2 `docs/legal/current/tos.vi.md` + `account/legal_docs.py`,
A3 `plan_note_vi` + `webapp/premium_page.py`, A4 ô tick đồng ý (`webapp/broker_text.py`, `pages-terms.js`,
`i18n-en.js`), A5 `FEETOGGLE_TEXT notice_on_vi/en`, A6 `terms_sync.change_text` cho `TRUENEST_FEE_RATE` (tham số tên
`on_rent`, mặc định = công tắc hiện hành; `changes_text` truyền công tắc của phiên bản đích), A8 `consent.fee_notice_text`
dòng dự phòng, A9 `account/feat_payment.payment_instructions_text`, A10 `core/hints.py` mục deals (khi bật;
khi tắt giữ nguyên), A11–A12 landing (`landing/src/strings.json`, `landing/lib/logic.mjs`, `db/landing_public.py`
trả thêm `fee_on_rent`, `fee_floor_vnd`, `fee_cap_vnd`, `fee_max_share_pct`, `fee_short_months`), A13 bản tiếng Anh
của từng chỗ trên («of one month's rent»).
B1 lỗi phiếu ghi deal (API trả `text_vi` khi `FieldError rent_price_vnd required`), B2/B3 dòng nhỏ dưới ô số tháng
trong `pages-forms-more.js` (khi bật thay chú thích «chỉ để ghi…»), B4 bot ghi deal (`broker_clients/feat_deals.py`):
deal khách TrueNest bị từ chối vì thiếu tiền nhà → bot trả câu B1 kèm nút web_app «Mở phiếu đầy đủ» trỏ màn ghi
deal của mini app.

Câu nguyên văn khi BẬT (số mặc định), để test so:
- A1: «phí bằng 25% một tháng tiền nhà niêm yết của căn trên TrueNest, tối thiểu 1.000.000 ₫ nhưng không quá 25% tiền
  nhà, tối đa 30.000.000 ₫. Hợp đồng dưới 6 tháng: nửa phí. Gia hạn không tính thêm.»
- A3: «Phí khách TrueNest (25% một tháng tiền nhà) áp dụng cho mọi gói.»
- A4: «Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách 25% một tháng tiền nhà, chỉ áp dụng cho …» (phần sau
  giữ nguyên).
- A5: «…TrueNest bắt đầu thu phí giới thiệu khách: 25% một tháng tiền nhà cho giao dịch với khách…»
- A6: «phí giới thiệu khách 25% → 23% một tháng tiền nhà»; en «client introduction fee 25% → 23% of one month's rent».
- A9: «chuyển phí giới thiệu (25% một tháng tiền nhà)».
- A10: «có phí 25% một tháng tiền nhà».
- A11: «Bạn trả TrueNest 25% một tháng tiền nhà của căn, tối thiểu 1.000.000 ₫, tối đa 30.000.000 ₫; hợp đồng dưới 6
  tháng chỉ một nửa.»
- B1: «Nhập tiền nhà mỗi tháng để tính phí giới thiệu.» B2: «Hợp đồng dưới 6 tháng: phí còn một nửa. Bỏ trống = tính đủ
  phí.»

## 8. Cờ hạ giá sau khi khách TrueNest mở căn (Khanh 11/12, lượt FEERENT 3)

Khách mặc cả xuống là chuyện thật nên giá tính phí vẫn là giá niêm yết LÚC GHI DEAL. Nhưng giá bị hạ sau khi khách
TrueNest đã mở căn thì gắn cờ cho Quản trị và bot ops, hiện cả hai giá. Lúc đầu gắn cờ MỌI lần hạ (không ngưỡng);
ngưỡng đặt sau khi có số cờ thật. Chạy với cả hai giá trị `FEE_BASIS` (cần số cờ thật từ staging).

Mô-đun mới `db/deal_price_flags.py`:
- `opened_at(request_id, listing_id, path=None)`: lúc khách mở căn = nhỏ nhất của
  `renter_shortlist.created_at` (request, listing) và `renter_page_events.created_at` với `kind IN
  ('click_listing','open_photo')`, `listing_id` = căn, trang thuộc request (`renter_suggestion_pages.request_id`).
  Không có → None.
- `price_at(listing_id, ts, path=None)`: theo `listing_history.price_history`: giá của điểm cuối có `at <= ts`
  (điểm `at` None tính là sớm nhất); không có điểm nào ≤ ts → giá điểm đầu tiên; không có điểm → None.
- `check_deal(deal_id, path=None)`: deal `source == "truenest"`, có `listing_id` và `renter_request_id`;
  `p_open = price_at(listing, opened_at)`, `p_deal = price_at(listing, deal.created_at)`; cả hai có và
  `p_deal < p_open` → ghi một dòng (INSERT OR IGNORE) vào bảng mới `deal_price_flags(deal_id TEXT PRIMARY KEY,
  broker_id, listing_id, request_id, opened_at REAL, price_open_vnd INTEGER, price_deal_vnd INTEGER, at REAL)`;
  trả dict dòng đó, ngược lại None. Bảng tạo lười trong mô-đun (CREATE IF NOT EXISTS), không đụng `db/core.py`.
- `flags(since_ts=0, path=None)`: list dict các dòng, cũ trước.
- `create_deal` gọi `check_deal` SAU commit, bọc try/except: lỗi không bao giờ chặn ghi deal.

Bot ops: tín hiệu mới `price_drop` trong `account/ops_signals_deal.py`, theo đúng khuôn `deal_gap` (đăng ký ở mọi chỗ
`deal_gap` được đăng ký, mốc `_since` riêng, một cảnh báo mỗi deal). Reader `price_drop(now, path=None)` trả list dict
có ít nhất `deal_id`, `listing_id`, `broker_id`, `request_id`, `price_open_vnd`, `price_deal_vnd`. Câu (NHÁP, chỉ tới
Khanh, chờ duyệt): «Giá hạ sau khi khách mở căn: {căn} của {môi giới}, {khách}. Lúc khách mở: {giá mở} · lúc ghi
deal: {giá deal}.» Không có nút hành động nào ngoài nút xem cặp (`timeline_url`) như `deal_gap`.

## 6. Câu chữ — NHÁP, chờ Khanh duyệt nguyên văn (không ship tới môi giới lượt này)

Xem `docs/design/feerent-cau-chu-nhap-2026-12-11.md`.

## 7. Cổng kiểm

- `tests/test_feerent_11_12.py` (test chấp nhận, Opus viết) xanh.
- Tầng nhanh xanh; sửa `db/deals.py`, `db/settings.py`, `db/core.py` là tệp dùng chung → thêm tầng 2.
- Với `FEE_BASIS = "commission"`: mọi test phí cũ xanh, không sửa test cũ nào (nếu phải sửa → dừng, báo).
