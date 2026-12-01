# FEEBLOCK — môi giới nợ phí quá hạn và môi giới chưa đồng ý điều khoản thì không nhận khách TrueNest mới

Ngày 01/12/2026. Đo trên `main` 536daeb9. Hàm đo nợ quá hạn `db.deals.overdue_fees` hiện chỉ có trên nhánh
`claude/debtgate-01-12` (commit 52effc52, chưa gộp), nên FEEBLOCK phải gộp sau DEBTGATE.
Test chấp nhận: `tests/acceptance/feeblock/` (25 test: 18 đỏ, 7 xanh giữ hành vi đã đúng).
Khanh quyết Q1–Q7 ngày 01/12/2026; điều khoản mục 5.4 viết lại theo yêu cầu, chờ duyệt lần 2.

Nhãn dùng trong tài liệu: **QUYẾT** = Khanh đã quyết; **ĐỀ XUẤT** = chưa ai quyết, chờ Khanh;
**ĐO** = đọc trong code, có tệp:dòng.

---

## 0. Phát hiện quan trọng nhất: chặn theo nợ đã có sẵn, và đang chặt hơn quyết định

**ĐO.** Hầu hết các đường tới môi giới đã đi qua một chốt chung, `db.match._broker_refusal`
(db/match.py:1303). Chốt này chặn môi giới có **bất kỳ** khoản phí chưa trả (`has_unpaid_debt`,
db/deals.py:583), tính **từ ngày 0**, không có 7 ngày ân hạn, không miễn cho Premium.

- **Hệ quả.** Nếu bật thu phí, môi giới vừa ghi giao dịch xong là mất khách TrueNest ngay, trước cả khi kịp trả.
  Trong khi đó DEBTGATE chỉ chặn đăng tin từ ngày thứ 8. Hai cổng đang lệch nhau 7 ngày.
- **Vì sao hôm nay chưa ai thấy.** Công tắc `TRUENEST_FEE_ENABLED` mặc định tắt (db/settings.py:72). Đang thử
  nghiệm thì phí lưu bằng 0. Cơ sở dữ liệu trên Windows đo được 0 khoản phí đang nợ.
- **Vậy FEEBLOCK thực chất là gì.** (1) **Nới** chốt chung từ "nợ bất kỳ" sang "nợ quá 7 ngày". (2) **Vá 2 chỗ hở**
  chưa có chốt (mục 2.1 và 2.4). (3) Thêm luật điều khoản (mục 5).
- **QUYẾT (Q1, Q4).** Ngưỡng là nợ quá 7 ngày, áp cho **mọi** đường, kể cả liên MG. Chốt chung `_broker_refusal` đổi ngưỡng một lần là đủ.

## 1. Luật

1. **QUYẾT.** Môi giới có khoản phí chốt thuê chưa trả quá 7 ngày thì không nhận khách TrueNest mới.
   "Quá 7 ngày" đo bằng `overdue_fees(broker_id)["count"] > 0`:
   - tính theo **ngày tròn** từ `closed_at`;
   - chặn khi số ngày > 7, tức từ ngày tròn thứ 8;
   - khoản đã gửi bill mà chưa duyệt vẫn tính là nợ.
2. **QUYẾT.** Premium còn hạn vẫn bị chặn nhận khách TrueNest; Premium chỉ được miễn cổng đăng tin.
   **QUYẾT (Q2).** Môi giới Free nợ quá hạn cũng bị chặn như vậy.
3. **QUYẾT (Q3).** Khách đã đặt lịch, hoặc đã được gửi lời mời xem với môi giới **trước khi** nợ quá hạn, thì
   không bị cắt ngang. Lời mời đang chờ trả lời thì môi giới vẫn xác nhận được. Lịch đã chốt vẫn giữ.
4. **ĐỀ XUẤT.** Dùng **một hàm duy nhất** cho cả luật nợ và luật điều khoản:
   `db.broker_terms.can_receive_truenest_clients(broker_id) -> (bool, lý_do)`, với lý do là `None`,
   `"fee_overdue"` hoặc `"terms_missing"`. Báo nợ trước, vì đó là việc môi giới tự gỡ được bằng cách trả tiền.
   `_broker_refusal` và `renter_schedule.save_schedule` gọi hàm này, không tự đọc nợ.

## 2. Mọi đường khách TrueNest tới được môi giới

| # | Đường | Chỗ trong code (ĐO) | Hôm nay | Chỗ chặn ít xâm lấn nhất | Khách thấy gì |
|---|---|---|---|---|---|
| 2.1 | Trang **Đề xuất** của khách: căn môi giới đã gửi trước khi nợ | `renter/renter_offers.py:445` `_broker_rows` đọc mọi đề xuất, không kiểm nợ; `save_shortlist` :895 chỉ chặn `banned` | **HỞ**: căn vẫn hiện, khách tích chọn được. Tới bước gửi giờ (`renter_schedule.py:474-479`) thì môi giới bị bỏ qua mà không báo gì. Nếu chỉ chọn môi giới nợ thì khách nhận lỗi 409 «Không còn môi giới đã chọn nào khả dụng» | Trong `_broker_rows`: bỏ môi giới bị chặn, **trừ** khi khách đã có lời mời `pending` hoặc `booked` với người đó. `save_shortlist` tự từ chối theo, vì khoá căn không còn trong danh sách | **Căn ẩn** khỏi trang, không hiện ô xám. Khoá căn cũ từ tab còn mở bị trả 404 |
| 2.2 | **Kho** theo yêu cầu (`/v2/kho/<rid>`, nút «Xin xem» trên bot) | `renter/renter_stock.py:48, 89, 115` có kiểm `_broker_refusal` | Đã chặn (nợ bất kỳ) | Không thêm gì. Đổi ngưỡng ở `_broker_refusal` là đủ | Thẻ chỉ có bản của môi giới nợ thì biến mất. Thẻ có bản của người khác thì vẫn còn, lời mời đi tới người khác |
| 2.3 | **Lời mời đặt lịch** gửi môi giới | `renter/renter_schedule.py:474-479` (`has_unpaid_debt`), dòng 530 ghi `renter_viewing_ask` | Đã chặn (nợ bất kỳ) | Thay `has_unpaid_debt` bằng hàm chung | Nhờ 2.1, khách không còn chọn được căn của môi giới bị chặn, nên không còn bị bỏ qua lặng lẽ |
| 2.4 | **Kho công khai `/kho`** và thẻ kho trong bot khách | `db/public_stock.py:90` `kho_copies` và :170 `public_stock`: chỉ lọc tuổi tin và thẻ bị cấm. `renter_kho_ask.send_from_kho` :34-39 lọc lại qua `stock_units` | **HỞ**: thẻ chỉ có bản của môi giới nợ vẫn hiện. Bấm «Xin xem» thì nhận câu `kho_a1_no_broker` «chưa môi giới nào của căn này nhận lịch xem» | Lọc trong `public_stock` và `stock_index_only` (lớp cho người xem). **Không** lọc ở `kho_copies`, vì Quản trị (KHOREVIEW) cần thấy mọi bản | **QUYẾT (Q5).** Căn ẩn khỏi `/kho` |
| 2.5 | **Lead** của yêu cầu thuê (bot môi giới, vòng ưu tiên, lời mời căn gần khớp) | `db/renter_scan.py:127-129` `_lead_refusal` gửi bản rút gọn `limited="debt"` (:115-118). `lead_priority.py:104, 278`, `near_match.py:171` bỏ qua môi giới. `match.hold_slot` :1398 và `propose_refusal` :1464 chặn gửi căn | Đã chặn (nợ bất kỳ) | Không thêm gì ngoài đổi ngưỡng. Thay câu báo, xem mục 6 | Khách không thấy gì. Môi giới nợ không còn trong vòng gửi, slot đi cho người khác |
| 2.6 | **Liên MG** (yêu cầu của môi giới khác) | `match.propose_refusal` :1484 nhánh `is_x2`, qua `_broker_refusal` :1464 | Đã chặn (nợ bất kỳ) | Đây **không phải khách TrueNest**, mà là khách riêng của môi giới khác | **QUYẾT (Q4).** Dùng cùng ngưỡng quá 7 ngày |
| 2.7 | **Mở lại lời mời** khi lịch của môi giới khác bị huỷ | `renter_schedule.py:684` `reopen_closed_by`; `reinvite_cancelled` :658 | Không kiểm nợ | **ĐỀ XUẤT:** để nguyên. Đây là khách đã mời môi giới này từ trước, tức khách đang dở luồng | Khách không thấy gì khác |
| 2.8 | Môi giới **xác nhận / từ chối** lời mời | `renter_schedule.py:924` `confirm`, :1070 `decline` | Không kiểm nợ | Để nguyên (luật 1.3) | Lịch được chốt bình thường |
| 2.9 | **Căn tài trợ** | Không có dòng code nào (tìm `sponsor`, `tai_tro`: 0 kết quả). Chỉ có quyết định 13/11 | Chưa làm | Khi làm thì gọi hàm chung | — |
| 2.10 | Trang `/s/` chia sẻ cho khách, Guest, Thư ký, cầu Zalo/WA | `renter/feat_share_guest.py`, `db/secretary.py`, `zalo_bridge/` | Không kiểm nợ | **Ngoài phạm vi**: đó là khách riêng của môi giới, không phải khách TrueNest | — |

Tóm lại, mã sản phẩm cần sửa đúng 5 chỗ:
- `match._broker_refusal`: đổi ngưỡng nợ sang hàm chung;
- `renter_schedule.save_schedule:475`: thay `has_unpaid_debt` bằng hàm chung;
- `renter_offers._broker_rows`: ẩn môi giới bị chặn khi khách không đang dở luồng;
- `public_stock.public_stock` và `stock_index_only`: ẩn thẻ không còn bản nào nhận khách;
- module mới `db/broker_terms.py`.

## 3. Hàm chung

```
can_receive_truenest_clients(broker_id, now=None, path=None) -> (bool, reason)
  overdue_fees(broker_id, now)["count"] > 0          -> (False, "fee_overdue")
  not has_accepted(broker_id, CURRENT_VERSION)        -> (False, "terms_missing")   # chỗ dùng: mục 5.4
  else                                                -> (True, None)
```

- Hàm không đọc `is_premium`. Test ghim điều này: một môi giới Premium nợ 8 ngày vẫn nhận `(False, "fee_overdue")`.
- `_broker_refusal` trả `_refusal("debt")` khi lý do là `fee_overdue`. Mã lý do giữ nguyên, nên web vẫn trả
  403 `debt` (webapp/api.py:1535, 1805) và các test cũ đọc `kind == "debt"` vẫn chạy.

## 4. Trường hợp biên

1. **Trả xong thì mở lại ngay.** Không có bảng trạng thái chặn nào cả. Mỗi lần cần, hàm đọc `deals.paid` trực tiếp.
   Duyệt bill xong (`mark_deal_paid`) thì lần đọc kế tiếp đã cho qua. Môi giới không phải chờ job nào chạy.
   Test: `test_paying_reopens_at_once`.
2. **Khoản đúng 7 ngày.** Đo bằng ngày tròn:
   - 7 ngày 23 giờ vẫn **chưa** bị chặn;
   - đủ 8 ngày thì bị chặn.
   - Test: `..._seven_days_and_some_hours_old_does_not_block` và `..._eight_days_old_blocks`.
   - **Lệch đã đo.** Tín hiệu ops `fee_overdue` (account/ops_signals_money.py:80) báo khi `days >= 7`, tức sớm hơn
     cổng chặn 1 ngày, và bỏ qua khoản đã gửi bill. **ĐỀ XUẤT:** cho tín hiệu đọc `overdue_fees`, để ops được báo đúng
     ngày môi giới bắt đầu bị chặn.
3. **Khách đang dở luồng** (luật 1.3, QUYẾT Q3):
   - lời mời `pending` hoặc `booked` vẫn còn hiệu lực;
   - trang Đề xuất của khách đó vẫn hiện môi giới này;
   - môi giới vẫn xác nhận được lời mời.
   - Khách mới chọn căn của môi giới này thì không được.
   - Khách mới **tích chọn** nhưng chưa gửi giờ thì **chưa** tính là dở luồng, nên bị cắt.
   - Test: `test_a_booked_viewing_is_not_cut`, `test_an_invitation_sent_before_the_debt_can_still_be_confirmed`.
   - **Khanh hỏi: «đã chặn trước đó thì làm sao khách chọn được?».** Ca này xảy ra khi khách tích chọn lúc môi giới
     còn trong hạn (khoản phí chưa quá 7 ngày, hoặc chưa có khoản nào), rồi môi giới qua mốc 7 ngày **trước khi** khách
     gửi giờ. Tích chọn và gửi giờ là hai bước tách nhau; giữa hai bước không có hạn nào ngoài hạn của yêu cầu thuê.
   - **Đo với code hiện tại: ca này có thật.**
     - Tích chọn (`save_shortlist`, renter_offers.py:895) không kiểm nợ.
     - Trang Đề xuất (`_broker_rows`) vẫn hiện căn sau mốc.
     - Lúc gửi giờ, `save_schedule` (renter_schedule.py:474-479) bỏ môi giới này **lặng lẽ**: trả 200, khách không
       được báo căn nào bị bỏ. Nếu chỉ chọn môi giới này thì khách nhận lỗi 409 «Không còn môi giới đã chọn nào khả dụng».
     - Test `test_ticked_inside_the_grace_then_crossed_the_mark_is_cut` dựng đúng ca (7 ngày 23 giờ, tích chọn, +2 giờ):
       đỏ hôm nay vì căn vẫn hiện.
   - **Kết luận: chưa gửi giờ thì cắt và căn ẩn đi; đã gửi lời mời hoặc đã chốt lịch thì giữ.** Khi căn ẩn, dòng
     `renter_shortlist` của môi giới đó không còn tác dụng: `save_schedule` đã bỏ qua nó.
4. **Nợ quá hạn đúng lúc lead đang chờ trong hàng gửi.** `refresh_leads` (renter_scan.py:257) viết lại tin chưa gửi
   thành bản rút gọn. Không cần thêm gì.
5. **Nhiều khoản nợ.** Chỉ cần một khoản quá hạn là bị chặn. Phải trả hết các khoản quá hạn mới mở lại.

## 5. Điều khoản và điều kiện (bổ sung 01/12)

**ĐO.** Hôm nay môi giới chỉ được nhắc tới phí đúng một lần: khi ghi giao dịch
(broker_clients/feat_viewings.py:1267, câu «Ghi giao dịch luôn để TrueNest tính phí nhé?»). Lúc nhận khách TrueNest
đầu tiên thì không có câu nào về phí. Số đang dùng (db/settings.py:72-81):
- phí bằng 0,30 × hoa hồng;
- thời hạn tính phí 90 ngày;
- công tắc thu phí mặc định tắt.

### 5.1 Bảng `broker_terms_acceptance` (ĐỀ XUẤT về chi tiết)

```
broker_id INTEGER NOT NULL, terms_version TEXT NOT NULL, accepted_at REAL NOT NULL
```

- Bảng chỉ thêm dòng. Không có UPDATE, không có DELETE.
- Đồng ý lần nữa thì thêm một dòng mới.
- Bảng được tạo lười khi ghi lần đầu, giống `debt_held_drafts`. Đọc bảng chưa tồn tại thì coi như chưa đồng ý.
- Phiên bản hiện hành là `db.broker_terms.CURRENT_VERSION`, một hằng số trong code. **ĐỀ XUẤT:** dạng `"2026-12-01"`.
  Đổi điều khoản thì đổi hằng số, và mọi môi giới phải đồng ý lại.
- `has_accepted(broker_id, version=None)` đúng khi có ít nhất một dòng đúng phiên bản đó.
- `accept()` không ghi dòng cho môi giới không tồn tại hoặc phiên bản rỗng.

### 5.2 Hợp đồng hàm cho test (ĐO trong `test_feeblock_terms.py`)

`CURRENT_VERSION`, `accept(broker_id, version)`, `has_accepted(broker_id, version=None)`,
`can_receive_truenest_clients(broker_id) -> (bool, reason)`.

### 5.3 Thời điểm hỏi đồng ý — **QUYẾT (Q6): phương án (a)**, `terms_missing` chỉ chặn hành động của môi giới

**Câu hỏi bị đặt lệch hướng một chỗ.** Nếu chọn (a), luật điều khoản **không thể** dùng đúng các chỗ chặn của luật nợ.
- Các chỗ chặn nợ (2.1, 2.2, 2.4, 2.5) làm môi giới **biến khỏi mắt khách**.
- Môi giới chưa đồng ý mà biến khỏi mắt khách thì sẽ không bao giờ có "khách TrueNest đầu tiên" để được hỏi.
- Vậy với (a), hàm chung vẫn là một hàm, nhưng nơi gọi đọc lý do khác nhau:
  - `fee_overdue` thì ẩn môi giới khỏi khách;
  - `terms_missing` thì vẫn cho khách thấy, chỉ chặn **hành động của môi giới**: gửi căn (`propose_refusal`), giữ slot
    (`hold_slot`), xác nhận lời mời (`renter_schedule.confirm`).
- Với (b) thì dùng chung được mọi chỗ chặn.

**(a) Hỏi đúng lúc khách đầu tiên tới — QUYẾT (Q6), làm theo dạng không giữ khách chờ.**
- Không tạo trạng thái "giữ khách chờ" mới. Lời mời xem căn và lead vẫn gửi y như hôm nay.
- Riêng nút «Gửi căn» / «Xác nhận» của môi giới chưa đồng ý thì mở `/v3/terms` trước. Đồng ý xong thì quay lại
  đúng màn đang làm, chạm tiếp như cũ.
- Thời gian khách phải chờ **không thêm hạn mới**. Các hạn hiện có:
  - lời mời hết hạn sau 48 giờ (`INVITE_TTL_S`, renter_schedule.py:67), có nhắc sau 12 giờ;
  - vòng ưu tiên lead 30 phút (db/lead_priority.py:13).
- Môi giới không đồng ý thì sau 48 giờ khách nhận câu "hết hạn, xem môi giới khác" (FLOWFIX-A F3, đã có).
  Lead thì slot chuyển cho người khác.
- **Mất khách**: chỉ mất khi khách chỉ có đúng một môi giới hợp và người đó không đồng ý. Khi đó khách mất đúng như
  hôm nay lúc môi giới im lặng.
- **Thiếu bằng chứng:** chưa đo được môi giới thường trả lời lời mời sau bao lâu. Cơ sở dữ liệu Windows chỉ có 7 lời
  mời, 1 môi giới (6 lịch chốt, trung vị 1 phút), n quá nhỏ. Dữ liệu bản thử trên VPS chưa đọc. Cần đo trên VPS trước
  khi tin rằng "thêm một màn không làm chậm".

**(b) Hỏi lúc đăng ký hoặc trên trang chính.**
- Ưu: dùng chung được mọi chỗ chặn; khách không bao giờ gặp môi giới chưa đồng ý.
- Nhược:
  - bắt mọi môi giới thêm thao tác, kể cả người không bao giờ có khách TrueNest (trái luật «ít thao tác nhất» 28/11);
  - môi giới chưa đồng ý bị ẩn khỏi khách nên kho khách TrueNest mỏng đi ngay khi bật.

**Môi giới cũ đang có khách (ĐỀ XUẤT):**
- lời mời đã gửi **trước** khi bật luật điều khoản thì xác nhận được, không cần đồng ý;
- khách mới thì phải đồng ý mới nhận.

### 5.4 Điều khoản — **chờ Khanh duyệt lần 2**

Viết lại theo yêu cầu của Khanh ngày 01/12.
- Ba số trong ngoặc nhọn đọc từ cài đặt lúc hiện, không viết cứng:
  - `{tỉ_lệ}` = `TRUENEST_FEE_RATE`, hôm nay 30%;
  - `{thời_hạn}` = `TRUENEST_FEE_WINDOW_DAYS`, hôm nay 90 ngày;
  - `{hạn_trả}` = `DEBT_GRACE_DAYS` của DEBTGATE, hôm nay 7 ngày.
- Màn `/v3/terms` có mẫu riêng. Đổi bất kỳ chữ nào dưới đây phải đổi `CURRENT_VERSION`.

> **ĐIỀU KHOẢN NHẬN KHÁCH TRUENEST**
> Phiên bản {phiên_bản}
>
> **Điều 1. Định nghĩa**
> 1.1. «Khách TrueNest» là khách tìm đến môi giới qua hệ thống TrueNest.
> 1.2. «Ngày giới thiệu» là ngày đầu tiên hệ thống TrueNest đưa khách tới anh/chị.
> 1.3. «Giao dịch» là hợp đồng thuê mà anh/chị chốt với khách TrueNest, cho bất kỳ căn nào.
>
> **Điều 2. Phí và cách tính**
> 2.1. Mỗi giao dịch với khách TrueNest chốt trong vòng {thời_hạn} ngày kể từ Ngày giới thiệu: anh/chị trả TrueNest
> phí bằng {tỉ_lệ} hoa hồng anh/chị nhận được.
> 2.2. Giao dịch chốt sau {thời_hạn} ngày thì không tính phí.
> 2.3. Phí áp dụng cho **mọi gói**, gồm Miễn phí và Premium. Gói Premium hiện tại **không bao gồm** việc giới thiệu
> khách từ hệ thống TrueNest.
>
> **Điều 3. Ghi giao dịch trung thực**
> 3.1. Anh/chị ghi giao dịch trong app ngay khi chốt, đúng khách, đúng căn, đúng hoa hồng.
> 3.2. Không ghi, hoặc ghi sai để giảm phí, là vi phạm điều khoản này.
>
> **Điều 4. Thời hạn và cách thanh toán**
> 4.1. Anh/chị trả phí trong {hạn_trả} ngày kể từ ngày chốt giao dịch.
> 4.2. Anh/chị chuyển khoản tới tài khoản TrueNest ghi trong app, rồi gửi ảnh bill ở mục «Phí cần thanh toán».
> 4.3. Khoản phí được tính là đã trả khi TrueNest xác nhận bill.
>
> **Điều 5. Khi quá hạn**
> 5.1. Quá {hạn_trả} ngày chưa trả: anh/chị tạm ngừng nhận khách TrueNest mới.
> 5.2. Khách đã được gửi lời mời xem hoặc đã chốt lịch với anh/chị vẫn giữ nguyên.
> 5.3. Trả xong và được xác nhận bill: anh/chị nhận khách TrueNest lại ngay.
>
> **Điều 6. Thay đổi điều khoản**
> 6.1. TrueNest có thể thay đổi điều khoản này. Mỗi lần thay đổi là một phiên bản mới.
> 6.2. Anh/chị cần đồng ý phiên bản mới thì mới tiếp tục nhận khách TrueNest mới. Khách đang dở luồng không bị ảnh hưởng.
>
> **Điều 7. Hiệu lực**
> 7.1. Điều khoản có hiệu lực từ lúc anh/chị bấm «Tôi đồng ý», và áp dụng cho khách TrueNest giới thiệu từ thời điểm đó.
> 7.2. Anh/chị xem lại điều khoản bất cứ lúc nào trong Cài đặt.
>
> [ Tôi đồng ý ]

**Việc code đi kèm: ghi rõ Premium không bao gồm khách TrueNest (QUYẾT 01/12).**
- **Nơi sửa: một chỗ.** `db/brokers.py:537` `plan_cards()` là danh mục gói duy nhất. Các dòng 548-549 hiện chỉ có
  `benefits_vi`.
- Thêm trường `note_vi` cho **mọi** thẻ gói, không đặt câu này làm một dòng lợi ích, vì nó không phải lợi ích:
  > Gói Premium không bao gồm việc giới thiệu khách từ hệ thống TrueNest. Phí khách TrueNest ({tỉ_lệ} hoa hồng) áp
  > dụng cho mọi gói.
  - Câu trên là nháp, chờ duyệt cùng điều khoản. Số đọc từ cài đặt.
  - Test `test_every_plan_card_says_premium_does_not_include_truenest_clients` kiểm câu chứa «không bao gồm»,
    «TrueNest» và «mọi gói».
- **Các màn gói đọc `plan_cards`, đều phải hiện `note_vi`** (ĐO, tìm hết):
  - bot `/premium`: `account/feat_premium.py:140-145`, in `benefits_vi` từng dòng;
  - mini app v2: `webapp/static/v2/pages-more.js:591-640`, màn «Nâng cấp gói»;
  - mini app v3: `webapp/static/v3/pages-settings.js:840-848`, màn gói trong Cài đặt;
  - API `/api/premium/status`: `webapp/api_clients_deals.py:98`, trả nguyên `plans`, nên có `note_vi` sẵn.
- `db/gate.py:369` `premium_gate_text` (lời mời nâng cấp khi chạm tính năng khoá) chỉ đọc giá, không đọc lợi ích.
  **ĐỀ XUẤT:** không sửa chỗ này.
- `account/feat_payment.py` và `help_commands.py:68` không liệt kê lợi ích gói, nên không cần sửa.

## 6. Câu chữ cho môi giới — **QUYẾT (Q7): Khanh duyệt cả 3 câu**

1. **Lead bị rút gọn** (thay câu ở renter_scan.py:116-118):
   > Có khách TrueNest mới hợp với căn của anh/chị, nhưng em chưa gửi được chi tiết: khoản phí {số tiền} đã quá hạn
   > {n} ngày. Thanh toán xong là anh/chị nhận khách lại ngay.
   > [ Thanh toán phí ] (mở `/v3/pay` của DEBTGATE)
2. **Lần đầu bị chặn, gửi một lần mỗi đợt nợ** (gửi qua `admin_action_notice` có sẵn):
   > Từ hôm nay anh/chị tạm ngừng nhận khách TrueNest mới vì khoản phí {số tiền} đã quá 7 ngày. Khách đang hẹn xem
   > vẫn giữ nguyên. Thanh toán xong là nhận lại ngay.
3. **Chưa đồng ý điều khoản** (phương án a, khi bấm Gửi căn / Xác nhận):
   > Để nhận khách TrueNest, anh/chị xem và đồng ý điều khoản (1 phút).
   > [ Xem điều khoản ]

Trong câu 2, «7 ngày» cũng đọc từ cài đặt.

## 7. Ops có cần tín hiệu không

**ĐỀ XUẤT:** không thêm tín hiệu mới, chỉ sửa tín hiệu cũ.
- Tín hiệu `fee_overdue` đã có, đủ dùng. Chỉ cần (1) đếm ngày bằng `overdue_fees` (mục 4.2) và (2) thêm vào tin một
  dòng «đang ngừng nhận khách TrueNest; {k} lead bị rút gọn từ ngày chặn». Con số k đếm được từ các dòng
  `send_queue` có `kind='renter_lead'` và payload `limited='debt'`.
- Luật điều khoản thì ops không cần tín hiệu.

## 8. Test chấp nhận (`tests/acceptance/feeblock/`)

| Tệp | Số test | Đỏ hôm nay | Xanh (giữ hành vi) |
|---|---|---|---|
| `test_feeblock_offers.py` | 10 | 5: trang Đề xuất ẩn môi giới nợ, khoá căn cũ bị từ chối, Premium, ân hạn 7 ngày 23 giờ, tích chọn rồi qua mốc thì bị cắt (Q3) | 5: lời mời không tới, trả xong mở lại, 8 ngày chặn, lịch đã chốt giữ, lời mời trước nợ vẫn xác nhận được |
| `test_feeblock_stock_leads.py` | 6 | 4: kho có ân hạn, `/kho` công khai ẩn thẻ, liên MG cùng ngưỡng (Q4), lead đầy đủ trong ân hạn | 2: kho bỏ môi giới nợ, lead rút gọn |
| `test_feeblock_terms.py` | 9 | 9: bảng đồng ý và hàm chung (module chưa có); `note_vi` của thẻ gói | 0 |

- Nợ được dựng bằng `db.create_deal` rồi ghi điều khoản phí như một deal TrueNest thật. Harness kiểm
  `unpaid_deals` thấy khoản đó.
- Test không gọi `overdue_fees`, nên chạy được trên `main`.
- Lệnh chạy: `python -m pytest tests/acceptance/feeblock -q --timeout=120`. Đo: 25 test, 70 giây.
- **Chưa có test:** nơi gọi `terms_missing` ở phía môi giới (gửi căn, giữ slot, xác nhận) và màn `/v3/terms`. Hai việc
  này viết sau khi có mẫu màn.

## 9. Quyết định của Khanh (01/12/2026)

| | Quyết định |
|---|---|
| Q1 | Ngưỡng là nợ quá 7 ngày, ngày tròn, chặn từ ngày thứ 8 |
| Q2 | Môi giới Free nợ quá hạn cũng bị ngừng nhận khách |
| Q3 | Chưa gửi giờ thì cắt, căn ẩn; đã gửi lời mời hoặc đã chốt lịch thì giữ |
| Q4 | Liên MG dùng cùng ngưỡng |
| Q5 | `/kho` công khai ẩn thẻ chỉ còn bản của môi giới bị ngừng |
| Q6 | Hỏi điều khoản theo (a); `terms_missing` chỉ chặn hành động của môi giới |
| Q7 | Duyệt 3 câu bot ở mục 6 |

**Còn chờ:**
- Khanh duyệt lần 2 nội dung điều khoản (mục 5.4) và câu `note_vi` của thẻ gói.
- **ĐỀ XUẤT** chưa ai quyết:
  - tín hiệu ops (mục 7);
  - lời mời gửi trước khi bật luật điều khoản thì miễn đồng ý (mục 5.3);
  - không sửa `premium_gate_text`.
