# KHO-REINVITE: khách gửi lại giờ / xin xem lại sau khi lịch đã chốt bị huỷ thì mời lại môi giới khác

Nền: `.coord/kho-reopen/reopen-spec.md` (KHO-REOPEN, main d3a666b9). Khanh duyệt 24/11 Câu hỏi 3 = P2, làm lượt sau:
"dòng đóng bởi lịch đã huỷ được mở khi khách gửi giờ mới, B, C nhận tin 'Xin xem' thường". Lượt này làm phần đó.

## Đo trước (HEAD 1137a1a6, tệp đo tạm, không commit). Ba MG A, B, C cùng một căn; khách xin xem, gửi 15:00 và 18:00 ngày mai; A chốt 15:00 → B, C `closed` (đã nhận "đã chốt với môi giới khác").

| Ca | Hiện nay | Đúng chưa |
|---|---|---|
| Việc 1: khách huỷ lịch A lúc 08:00 hôm nay (còn giờ rảnh) | B, C `pending`, mỗi người 1 tin "Secret Tower 12tr: Khách lại cần xem căn này." (KHO-REOPEN) | đúng, đã có ở main |
| p1: khách huỷ A lúc 14:30 ngày mai (hết giờ rảnh) → gửi giờ mới 09:00, 15:00 ngày kia | Chỉ A được hỏi lại (đường `reopen_count`). B, C vẫn `closed`, 0 tin, dòng căn vẫn đóng | **thiếu** (Việc 2) |
| p7: như p1 nhưng khách bấm "Xin xem" lại đúng căn đó rồi gửi giờ | Bảng chọn có lại B, C (`renter_shortlist`) nhưng dòng giá vẫn đóng → B, C `closed`, /pick của B `closed`, 0 tin | **thiếu** |
| p6: **MG A** huỷ lúc 14:30 → khách gửi giờ mới | A bị từ chối (`rebook_refused=1`), B, C `closed` → **không MG nào được hỏi**, khách vẫn nhận 200 ok | **thiếu, ngõ cụt** |
| p2: B đã từ chối trước khi A chốt → khách huỷ A | B giữ `declined`, 0 tin; C mở lại | đúng |
| p3: khách huỷ lúc 16:00, sau giờ xem 15:00 | Được huỷ (200); không giờ rảnh (18:00 < 20:00) → không mở lại; tin A không có câu "số khách đã ẩn" (S12: sau giờ xem giữ số) | đúng theo luật hiện có |
| p4: B báo căn đã thuê lúc lời mời đang đóng → khách huỷ A lúc 08:00 | B vẫn nhận "Khách lại cần xem căn này", /pick của B hiện căn, nhưng B bấm chốt bị từ chối (quyết định 49) | **lỗ, chờ Câu hỏi 1** |
| p5: mở lại bình thường rồi khách gửi giờ mới | B, C đang `pending` không nhận tin mới (như mọi MG đang chờ) | giữ nguyên |
| "B hết hạn" | Lời mời không có trạng thái hết hạn; chỉ nhu cầu hết hạn (đã có R5a: không mở) | không áp dụng |
| Khách đóng cả nhu cầu | KHO-REOPEN R6: không mở; gửi giờ sau đó bị 409 `read_only` | đúng |
| Luồng shortlist cũ (không qua kho) | Chốt không đóng lời mời người khác → không có gì để mở | đúng |

Nguyên nhân p1/p6/p7: `renter_schedule.save_schedule` chỉ mời MG trong `renter_shortlist`, và với lời mời `closed` thì
`continue` không làm gì (`renter_schedule.py:448-453`). `renter_stock.ask` thêm lại shortlist nhưng `INSERT OR IGNORE`
giữ nguyên `closed_at` của dòng giá.

## Luật
1. **Chỗ chạy.** Trong `save_schedule` (dùng chung cho web `/api/renter/schedule/<rid>` và bot `renter_kho_ask.send_from_kho`),
   cùng giao dịch, sau khi kiểm `status` nhu cầu và TRƯỚC khi đọc `renter_shortlist` (`:396`): gọi hàm mới
   `renter_schedule.reinvite_cancelled(conn, request_id, now)`.
2. **Dòng được mở.** `renter_ask_prices` của nhu cầu có `closed_at IS NOT NULL`, `closed_by_viewing` khác NULL, và lịch
   đó KHÔNG còn được giữ: không có lời mời nào của nhu cầu có `viewing_id = closed_by_viewing` và `status='booked'`.
   Dòng đóng bởi một lịch còn đang `booked` giữ đóng. Dòng `closed_by_viewing` NULL (trước KHO-REOPEN) giữ đóng.
3. **MG được mở.** Chỉ MG có lời mời `closed` hoặc `pending` (giống KHO-REOPEN R5c). `declined`, `booked`, `cancelled`
   không đổi (MG bị huỷ đi đường `reopen_count` sẵn có, không đổi).
4. **Mở = ** `closed_at=NULL, closed_by_viewing=NULL` (giữ giá khoá cũ) + `INSERT OR IGNORE renter_shortlist`.
5. **Mời.** Vòng `eligible` sẵn có: lời mời `closed` mà nay có dòng mở → `pending`, `listing_count`, `notified_at=now`,
   `reminded_at=NULL`, `updated_at=now`, xếp `renter_viewing_ask` như lời mời mới (tin "Xin xem" thường, có nút /pick).
   Không gửi "Khách lại cần xem căn này" ở đường này. MG đang khoá (nợ phí / thời gian chờ) bỏ qua như mọi MG.
   Lời mời `closed` mà không có dòng mở nào → giữ `closed`, không tin (như hôm nay).
6. **[Chờ Câu hỏi 1]** dòng mà MG đã báo căn đã thuê (`broker_lines(...)["reported_rented"]`).
7. Không đụng: đường `reopen_count` (`:439-447`), `cancel_booking`, `reopen_closed_by` (trừ khi Câu hỏi 1 = P1),
   tin, câu chữ, trang khách.

## Tệp được sửa
`renter/renter_schedule.py` (chỉ `save_schedule` + hàm mới `reinvite_cancelled`; nếu Câu hỏi 1 = P1 thêm `reopen_closed_by`).
Lưu ý: worktree `codex-need-fields` có sửa chưa commit trong `renter_schedule.py` (vùng `confirm`/ghi chú khách), không trùng vùng.

## Cổng test
`tests/acceptance/kho_reopen/test_kho_reinvite.py` (mới) + `tests/acceptance/kho_reopen` + `tests/acceptance/kho_a1`
+ `tests/acceptance/cb3` + `tests/acceptance/s9one` (nếu có ở main lúc gộp) + tầng nhanh + `tests --ignore=tests/acceptance -n 4`
(`renter_schedule.py` dùng chung).

## Câu hỏi 1 (gửi điều phối)
B báo căn Secret Tower đã thuê trong lúc lời mời của B đang đóng (A đã chốt). Khách huỷ lịch A lúc 08:00 (còn giờ rảnh),
hoặc khách gửi giờ mới sau khi huỷ muộn. Hiện nay (đo p4): B nhận "Secret Tower 12tr: Khách lại cần xem căn này.",
/pick hiện căn, B bấm chốt thì bị từ chối "không còn" (quyết định 49).
- P1 (đề xuất): không mở lại dòng B đã báo thuê; B không còn dòng mở nào thì giữ `closed`, không tin. Áp cho cả hai đường
  (huỷ lịch = KHO-REOPEN, gửi giờ mới = lượt này).
- P2: giữ như hiện nay (B nhận tin, tự thấy căn đã thuê trên /pick).
