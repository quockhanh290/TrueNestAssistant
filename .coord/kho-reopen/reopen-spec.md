# KHO-REOPEN: lịch đã chốt bị huỷ thì lời mời đã đóng của MG khác mở lại (Khanh duyệt 23/11, phương án P2)

Nền: `.coord/kho-a1/cb3-close-spec.md` (lượt đóng, đã ở main 9637fb7b). Lượt này làm Câu hỏi 1 của đặc tả đó theo P2.
Câu duyệt nguyên văn (chỉ tiếng Việt): "Khách lại cần xem căn này", có tên căn ở đầu như tin đóng:
`"{tên căn}: Khách lại cần xem căn này."`

## Đo trước: mọi đường huỷ lịch đã chốt (main 9637fb7b)
Mọi đường huỷ một lịch xem khách đã chốt đều đi qua MỘT chỗ ghi trạng thái lời mời:
`listings/write_core.py:376 close_viewing(outcome="cancelled")` → `:403-405` gọi `_renter_viewing_changed(cancelled=True)` →
`:281-283` ghi `renter_contact_intents.status='cancelled', cancelled_by=<origin>, slot_at=NULL` trong kết nối riêng,
`:284-288` thu số (S5), commit `:290` (origin renter) hoặc `:307`.

| Đường | Lối vào | Gọi | Lúc gọi, yêu cầu ở trạng thái |
|---|---|---|---|
| Khách huỷ 1 lịch | `webapp/server.py:524` → `webapp/api_renter.py:251-253` → `renter/renter_schedule.py:845 cancel_booking` | `:861 close_viewing(origin="renter")`, rồi `:868` xếp `renter_viewing_cancelled` cho MG A (giao dịch thứ hai) | `chosen` |
| MG A huỷ trên web | `webapp/server.py:700-703` → `webapp/api_clients_deals.py:688/703 close_viewing_api` | `close_viewing(origin="broker")` | `chosen` |
| MG A huỷ trong bot | `broker_clients/feat_viewings.py:595, 767, 781` | `close_viewing(..., "cancelled")` | `chosen` |
| Khách đóng nhu cầu (nút "Đóng nhu cầu", K4 "đóng cũ tạo mới", xoá hồ sơ) | `renter/feat_renter.py:1398`, `:1077`; `renter/renter_profile.py:110` | `renter/renter_rules.py:825 close_request_for`: `:842 close_viewing(origin="renter")` cho mọi lịch tương lai, RỒI `:845 renter.close_request` | **vẫn `chosen`** lúc huỷ lịch (đóng sau) |
| Nhu cầu hết hạn / đã đóng, dọn sau | `db/renter.py:550 expire_requests` / `:577 _finish` → `:567 _settle_ended` → `db/renter_ended.py:119 settle` → `:84 _cancel_future_visits` | `:97 close_viewing(origin="renter")` | đã `closed`/`expired` |

Không phải đường huỷ lịch đã chốt (đã kiểm): `write_core.py:588-597 decline_viewing` (chỉ lịch chưa `scheduled`);
`close_viewing("no_show")` không gọi `_renter_viewing_changed` (lịch đã qua); `renter/renter_offers.py:906` (khách lưu lại
danh sách, huỷ lời mời `pending`, không huỷ lịch `booked`); đổi giờ `write_core.py:556, 580`. Không có tác vụ tự huỷ lịch đã chốt theo giờ.

Mọi chỗ ghi trạng thái lời mời liên quan: `write_core.py:281` (cancelled), `renter_schedule.py:606` (closed, trong `confirm`),
`renter_schedule.py:438` (cancelled→pending khi khách gửi lại giờ, `reopen_count`), `renter_schedule.py:750` (booked),
`renter_schedule.py:835` (declined), `renter_offers.py:906` (pending→cancelled).

Hệ quả thiết kế: chỗ mở lại duy nhất đúng là `_renter_viewing_changed` (cùng giao dịch ghi `cancelled`). Nhưng đường
"khách đóng nhu cầu" đi qua đó khi yêu cầu còn `chosen` → phải có cờ tắt mở lại (R6), không thì B, C nhận "Khách lại cần
xem" ngay trước khi nhu cầu đóng.

## Luật
1. **Khi nào chạy.** Trong `_renter_viewing_changed(viewing_id, ..., cancelled=True, reopen=True)`, trên CÙNG kết nối,
   sau khi ghi `status='cancelled'` và trước `conn.commit()`, gọi hàm mới `renter_schedule.reopen_closed_by(conn,
   viewing_id, now)`. Mọi đường huỷ (khách, MG web, MG bot) đều tự có. Gọi `renter_schedule` bằng import trong hàm (như
   `renter_ended` ở `:287`) để tránh vòng import.
2. **Mở đúng dòng nào.** Chỉ những dòng `renter_ask_prices` mà CHÍNH lịch bị huỷ đã đóng. Lưu tối thiểu: cột mới
   `renter_ask_prices.closed_by_viewing TEXT` (migrate trong `db/renter.py` cạnh `closed_at` `:371-372`).
   `_close_other_stock_invitations` nhận thêm `viewing_id` (đã có ở `confirm` `:805` trước lời gọi `:809`) và ghi
   `closed_at=?, closed_by_viewing=?` mỗi lần đóng (đóng lại lần sau ghi đè viewing mới). Mở lại = các dòng
   `request_id` của lịch, `closed_by_viewing=<viewing bị huỷ>`, `closed_at IS NOT NULL`, `broker_id != MG của lịch`.
   Dòng đóng trước khi có cột (NULL) hoặc do lịch khác đóng thì KHÔNG mở.
   Ví dụ (test c2): B được hỏi X (cùng A) và W (cùng C). A chốt X 15:00 → X của B đóng bởi lịch A; C chốt W 18:00 → W
   của B đóng bởi lịch C, lời mời B `closed`. Khách huỷ A → chỉ X của B mở, W vẫn đóng, lời mời B về `pending` với 1 căn.
3. **Trạng thái sau khi mở lại** (mỗi MG khác X có dòng mở):
   - dòng `renter_ask_prices`: `closed_at=NULL, closed_by_viewing=NULL` (giá khoá cũ giữ nguyên, không xoá dòng);
   - `renter_shortlist`: `INSERT OR IGNORE (request_id, X, listing_id, now)` cho `listing_id` của từng dòng mở lại;
   - lời mời: `closed` → `pending`; đã `pending` (còn căn khác mở, test c) thì giữ `pending`. Đặt `notified_at=now,
     reminded_at=NULL, updated_at=now` để tin nhắc (`renter_viewing_nudge`) tính lại từ lúc mở như một lời mời mới;
   - giờ rảnh: không đụng `renter_availability`; giờ còn hạn tự hiện `free` trên `/pick` (`broker_page` `:663-667`),
     kể cả giờ của lịch vừa huỷ (A không còn `booked`). Ví dụ (test a): A chốt 15:00 ngày mai, khách huỷ lúc 08:00 hôm
     nay → /pick của B thấy 15:00 và 18:00 đều `free`, B chốt 18:00 được (200).
4. **MG của lịch bị huỷ không được mở lại, không nhận tin mở lại.** Lời mời của A là `cancelled`; khách muốn A lại thì đi
   đường gửi lại giờ có sẵn (`renter_schedule.py:436-441`, `reopen_count`). Không đổi đường đó.
5. **Khi nào KHÔNG mở lại** (không ghi gì, không tin):
   a. Yêu cầu không còn `chosen` (đã `closed`/`expired`). Ví dụ: nhu cầu hết hạn 10/11, dọn `settle` huỷ lịch A 15:00
      11/11 → B, C giữ `closed`.
   b. Không còn giờ rảnh tương lai: không có dòng `renter_availability` với `slot_at >= now + MIN_NOTICE` (4 giờ,
      `db/viewing_bands.py:17`) mà không trùng trong 1 giờ với lời mời `booked` khác của yêu cầu (cùng luật `free` của
      `broker_page`). Ví dụ (test d1): giờ 15:00 và 18:00 ngày mai, A chốt 15:00; khách huỷ lúc 14:30 ngày mai → 15:00 đã
      quá hạn, 18:00 < 14:30 + 4h = 18:30 → không mở, B, C giữ `closed`, 0 tin.
   c. Lời mời của MG khác không ở `closed` hoặc `pending` (đã `booked` căn khác, `declined`, `cancelled`). Ví dụ (test d3):
      B được hỏi X và Y; A chốt X 15:00, B chốt Y 18:00 → khách huỷ A: B đang `booked`, dòng X của B giữ đóng, B 0 tin;
      C (chỉ có X) mở lại, 1 tin.
   d. Dòng không do lịch này đóng (R2).
   e. Gọi với `reopen=False` (R6).
6. **Đóng nhu cầu không mở lại.** `close_viewing` và `_renter_viewing_changed` nhận thêm tham số từ khoá `reopen=True`.
   `renter_rules.close_request_for` (`:842`) và `renter_ended._cancel_future_visits` (`:97`) truyền `reopen=False`.
   Ví dụ (test d2): A chốt 15:00, khách bấm "Đóng nhu cầu" → lịch A huỷ, nhu cầu `closed`, B, C không `pending`, 0 tin "lại cần xem".
7. **Chống mở/đóng lặp.** Mỗi lần đóng/mở là một sự kiện, mỗi MG nhận đúng 1 tin cho mỗi sự kiện chạm tới mình.
   `send_queue` có UNIQUE(request_id, broker_id, kind) (`db/renter.py:288-289`), nên một (yêu cầu, MG) chỉ có 1 dòng
   mỗi kind; xếp tin bằng INSERT trực tiếp trên kết nối đang mở (như `renter_viewing_closed` `:610-615`):
   `ON CONFLICT(request_id,broker_id,kind) DO UPDATE SET payload=excluded.payload, status='queued', attempts=0,
   next_try_at=excluded.next_try_at, sent_at=NULL, attempted_at=NULL`. Dòng đã `sent` được dùng lại cho lần sau.
   Ví dụ (test e, gửi sau mỗi bước): A chốt → khách huỷ A → B chốt → khách huỷ B. Tin (đóng, mở): A 0/0; B 1/1 (B bị A
   đóng rồi mở, sau đó B là người chốt); C 2/2. Cuối: A `cancelled`, B `cancelled`, C `pending`; `send_queue` có đúng
   1 dòng `renter_viewing_reopened` của C, `sent`.
   Hai chiều chưa gửi triệt nhau (Câu hỏi 1, theo đề xuất): khi xếp tin mở lại cho X mà X đang có dòng
   `renter_viewing_closed` `status='queued'` với cùng tập `listing_ids` → đặt dòng đó `status='failed'` (CHECK của bảng
   chỉ cho queued/sent/failed) và KHÔNG xếp tin mở lại. Đối xứng trong `_close_other_stock_invitations`: dòng
   `renter_viewing_reopened` còn `queued` cùng tập `listing_ids` → `failed`, không xếp tin đóng. Tập khác nhau thì xếp
   bình thường. Ví dụ (test e2): A chốt, 5 giây sau khách huỷ, sender chưa chạy → B, C `pending`, 0 tin đóng, 0 tin mở.
8. **Chỉ lời mời qua kho.** Không có dòng `renter_ask_prices` đóng bởi lịch này (luồng shortlist cũ) → không ghi gì,
   không tin. Ví dụ (test g): Linh chốt 09:00 qua luồng cũ, khách huỷ → lời mời và shortlist của Tuấn y nguyên.
9. **"Cùng căn" theo ảnh** (rule 8 của lượt đóng) không cần luật riêng: dòng đóng theo ảnh cũng mang `closed_by_viewing`,
   nên mở lại như dòng cùng thẻ (test f).

## Tin tới MG được mở lại
- `send_queue` kind mới `renter_viewing_reopened`, một dòng mỗi (yêu cầu, MG), xếp trong cùng giao dịch huỷ (R1, R7),
  payload `{"request_id", "listing_ids", "titles"}`; không tên, không số khách.
- `titles`: cùng công thức tin đóng (`renter_schedule.py:594`): `f'{line["title"]} {db_money.format_vnd(line["price_vnd"])}'`
  cho các dòng `broker_lines` (đọc SAU khi mở) thuộc thẻ vừa mở. Cùng căn, cùng giá thì tên y hệt tin đóng (test a so khớp).
- Câu: khoá mới `BROKER_VIEWING_TEXT["reopened"] = "Khách lại cần xem căn này"` trong `renter/renter_text.py`
  (cạnh `closed_other`), qua `broker_viewing_text`. Chỉ tiếng Việt (Khanh 23/11 Câu 3 lượt trước).
- Gửi: nhánh mới trong `sender` của `renter/feat_renter_dispatch.py:send_tick`, đặt ngay sau nhánh `renter_viewing_closed`
  (`:58-62`): `"\n".join(f"{title}: {sentence}." for title in titles)`. Theo đề xuất Câu hỏi 2: kèm đúng hàng nút mở
  /pick như tin "Xin xem" (nút `broker_viewing_text("button")`, web_app `/viewings` tab `pending`).
- Không thêm ngoại lệ giờ yên lặng.

## Tệp được sửa
`listings/write_core.py` (tham số `reopen` ở `close_viewing`/`_renter_viewing_changed`, gọi `reopen_closed_by`),
`renter/renter_schedule.py` (`reopen_closed_by`; `_close_other_stock_invitations` nhận `viewing_id`, ghi
`closed_by_viewing`, triệt tin mở chưa gửi; `confirm` truyền `viewing_id`), `renter/renter_rules.py` (chỉ thêm
`reopen=False` ở `:842`), `db/renter_ended.py` (chỉ thêm `reopen=False` ở `:97`), `db/renter.py` (cột `closed_by_viewing`),
`renter/renter_text.py` (chỉ thêm khoá `reopened`), `renter/feat_renter_dispatch.py` (nhánh gửi).
KHÔNG đụng đường gửi lại giờ (`renter_schedule.py:431-461`), `cancel_booking` (`:845-875`) ngoài việc nó tự hưởng R1,
và không sửa gì trong `tests/acceptance/`.

## Cổng test
- `tests/acceptance/kho_reopen/test_kho_reopen.py` (11 test; 8 đỏ đúng lý do, 3 xanh = chặn hồi quy: d1, d2, g).
- `tests/acceptance/kho_a1` (bộ cũ phải giữ xanh), `tests/acceptance/cb3`, `tests/acceptance/kho_rule`,
  `tests/acceptance/s5s12`, `tests/acceptance/viewdone` (sửa `write_core.close_viewing` dùng chung) + tầng nhanh +
  `python -m pytest tests --ignore=tests/acceptance -n 4` (tệp dùng chung).

## KHANH ĐÃ DUYỆT 24/11 (popup qua điều phối): chọn đúng cả 3 đề xuất dưới đây
1. Đóng rồi mở lại khi tin đóng chưa gửi → không gửi gì cho MG khác (P1, test e2).
2. Tin "Khách lại cần xem căn này" CÓ nút mở màn chọn giờ, giống tin "Xin xem" (bắt buộc làm, dù test chưa kiểm nút).
3. Khách gửi giờ mới sau khi huỷ lúc đã hết giờ rảnh → mời lại MG khác, nhưng LƯỢT SAU, không làm trong KHO-REOPEN.

## Câu hỏi cho Khanh (lượt này theo đề xuất)
1. Đóng rồi mở trong vài giây, tin đóng chưa kịp gửi: gửi gì cho B?
   - P1 Không gửi gì: tin đóng chưa gửi bị huỷ cùng tin mở. Ví dụ: A chốt 15:00 lúc 09:00:00, khách huỷ 09:00:05, sender
     chạy 09:00:06 → B không nhận tin nào, /pick của B vẫn mở như cũ.
   - P2 Gửi cả hai theo thứ tự: B nhận "Alpha 12tr: Khách đã chốt lịch với môi giới khác cho căn này." rồi ngay sau đó
     "Alpha 12tr: Khách lại cần xem căn này." Rủi ro: dòng cũ được dùng lại (UNIQUE) nên thứ tự id có thể đảo, B đọc tin
     cuối "đã chốt" trong khi lời mời đang mở.
   - Đề xuất P1 (B không thấy gì thay đổi vì thật sự không có gì đổi). Test e2 theo P1.
2. Tin "Khách lại cần xem căn này" có nút không?
   - P1 Có hàng nút mở /pick như tin "Xin xem". Ví dụ: B bấm nút, thấy căn Alpha và giờ 15:00, 18:00 trống, chốt luôn.
   - P2 Chỉ chữ như tin đóng; B tự vào mini app → Lịch xem → Chờ xác nhận (2 chạm).
   - Đề xuất P1 (tin này mời làm việc, khác tin đóng chỉ báo). Test không kiểm nút.
3. Không còn giờ rảnh lúc huỷ (R5b) rồi khách gửi giờ mới ("Đặt lịch khác"): B, C có được mời lại không?
   - P1 Không: đường gửi giờ chỉ mời MG còn trong shortlist; B, C đã bị xoá shortlist nên không được hỏi. Ví dụ: huỷ lúc
     14:30, khách gửi giờ 09:00 ngày kia → chỉ A (đường `reopen_count`) được hỏi lại.
   - P2 Có: dòng đóng bởi lịch đã huỷ được mở khi khách gửi giờ mới, B, C nhận tin "Xin xem" thường.
   - Đề xuất P2 nhưng làm LƯỢT SAU (đụng đường gửi giờ `renter_schedule.py:431-461`). Lượt này theo P1, không test.

## Ngoài phạm vi
MG đang khoá vì nợ phí/thời gian chờ vẫn được mở lại (lượt đóng cũng không xét); ngôn ngữ MG; trang khách.
