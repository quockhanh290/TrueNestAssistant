# CB3 nhiều môi giới: một MG chốt thì lời mời của MG khác cho cùng căn đóng (Khanh 23/11, cách a)

## Luật
1. Khi `renter_schedule.confirm` của MG A thành công, trong CÙNG giao dịch `BEGIN IMMEDIATE` (trước `conn.commit()`):
   với mỗi dòng A nhận (`taken_lines`, khoá thẻ = `renter_ask_prices.card`, rỗng thì `listing_id`), mọi MG khác của
   cùng yêu cầu có dòng `renter_ask_prices` cùng thẻ và lời mời còn `pending` thì dòng đó bị đóng.
2. MG khác chỉ có căn trùng → lời mời chuyển `status='closed'` (trạng thái mới của `renter_contact_intents`).
   MG khác còn căn khác chưa trùng → lời mời vẫn `pending`, chỉ bỏ căn trùng: `broker_lines`, `broker_page`, tin nhắc
   và `confirm` của MG đó không còn thấy căn này; `confirm` không `listing_ids` giữ đúng các căn còn mở.
3. Gợi ý lưu: cột mới `renter_ask_prices.closed_at` (migrate trong `db/renter.py`), `broker_lines` bỏ dòng có
   `closed_at`; dòng `renter_shortlist` của MG đó cho các listing của thẻ bị xoá. Không xoá dòng `renter_ask_prices`.
4. Hai MG bấm chốt cùng lúc: giao dịch sau đọc lại lời mời trong khoá, thấy `closed` → 409 `not_available`, không
   ghi gì, không tin. Khách chỉ nhận đúng một `notice:booked` mỗi căn.
5. Lời mời `closed` không bị nhắc (`renter_viewing_nudge`), `broker_page` trả `"status": "closed"` (đã có nhánh
   `closed` ở `broker_page`, chỉ cần trạng thái mới không phải `pending`), `confirm` trả 409.
6. Chỉ áp cho lời mời qua kho (có dòng `renter_ask_prices`). Luồng shortlist cũ không đổi.
7. Lượt này KHÔNG làm mở lại lời mời khi A huỷ (xem Câu hỏi 1).

8. LỆCH ĐẶC TẢ, điều phối duyệt 24/11: "cùng căn" không chỉ theo khoá thẻ. Hai dòng `renter_ask_prices` còn mở cũng
   coi là cùng căn nếu có ≥ 2 ảnh giống nhau (`same_home.hamming_hex` ≤ `same_home.HAMMING_MAX`). Lý do: khi `card` trống,
   khoá là `listing_id`, mà mỗi MG đăng căn dưới listing_id riêng, nên khoá theo thẻ không bắt được cùng căn. Ngưỡng
   ≥ 2 ảnh trùng với luật kho gộp ≥ 2 ảnh của Khanh (22/11). Chỉ 1 ảnh giống thì KHÔNG khoá.
   Test: `tests/acceptance/kho_a1/test_kho_cb3_photo_match.py`.

## Tin tới MG bị đóng
- `send_queue` kind mới `renter_viewing_closed`, một dòng mỗi (yêu cầu, MG), xếp trong cùng giao dịch (INSERT trực
  tiếp như `cancel_booking`, không gọi `send_queue.enqueue` vì nó mở kết nối riêng), payload
  `{"request_id", "listing_ids", "titles"}`. Không tên, không số khách. Không thêm ngoại lệ giờ yên lặng.
- Câu vi duyệt nguyên văn, khoá mới `BROKER_VIEWING_TEXT["closed_other"]` trong `renter/renter_text.py`:
  "Khách đã chốt lịch với môi giới khác cho căn này". Qua `broker_viewing_text` (đại từ MG như các tin khác).
- KHANH DUYỆT 23/11 (Câu hỏi 2): MỌI tin đóng đều có tên căn ở đầu: `"{tên căn}: "` + câu duyệt + ".", ví dụ
  "Alpha 12tr: Khách đã chốt lịch với môi giới khác cho căn này." Tên căn = nhãn căn mà chính tin "Xin xem" gửi MG đó
  đã dùng (tên toà/tiêu đề + giá của MG, viết như các giá khác của tin). Nhiều căn bị đóng: mỗi căn một dòng như vậy.
  Test: test_the_closed_broker_gets_the_message_in_his_language (dòng `^<nhãn>: <câu duyệt>.$`).
- KHANH 23/11: Câu 1 → mở lại + báo B, C ("Khách lại cần xem căn này") làm LƯỢT SAU, lượt này CHƯA mở lại.
  Câu 3 → giữ tiếng Việt, ngôn ngữ MG là việc riêng để sau.
- Ngôn ngữ MG: hệ thống CHƯA có. Bảng `brokers` chỉ có `pronoun` (db/core.py:31), `with_pronoun` (db/brokers.py:48)
  chỉ đổi anh/chị; mọi khoá `BROKER_VIEWING_TEXT` (renter/renter_text.py:1129) chỉ tiếng Việt. Tin này cũng chỉ vi.
- Gửi: nhánh mới trong `sender` của `renter/feat_renter_dispatch.py:send_tick` (cạnh `renter_viewing_cancelled`), không nút.

## Tệp được sửa
`renter/renter_schedule.py` (confirm, broker_lines, broker_page nếu cần), `renter/renter_text.py` (chỉ thêm khoá
`closed_other` vào `BROKER_VIEWING_TEXT`), `renter/feat_renter_dispatch.py` (nhánh gửi), `db/renter.py` (cột
`closed_at`), nếu tin nhắc đọc thẳng `pending` thì nơi lên lịch nhắc. KHÔNG đụng dòng `offer_shortlist`/`shortlisted`
và khối need-fields. Không sửa gì trong `tests/acceptance/`.

## Cổng test (đều đang đỏ đúng lý do ở b7423869)
- `tests/acceptance/kho_a1/test_kho_cb3_many_brokers.py` (3 test) + `test_kho_cb3_close_edges.py` (a, b×5 vòng, c).
- Tầng nhanh + `tests/acceptance/cb3 tests/acceptance/kho_rule` (sửa tệp dùng chung renter_schedule).

## Câu hỏi cho Khanh
1. A huỷ lịch đã chốt (khách huỷ, hoặc MG A huỷ): lời mời đã đóng của B, C có mở lại không?
   - P1 Không mở lại. Ví dụ: A chốt 15:00, B, C nhận "đã chốt với MG khác"; khách huỷ lịch A → căn không còn ai
     giữ, khách phải bấm "Xin xem" lại từ kho. Đơn giản, B/C không bị nhận tin đóng rồi mở liên tục.
   - P2 Mở lại: lời mời B, C về `pending`, giờ rảnh cũ còn hạn thì giữ, B, C nhận tin "Khách lại cần xem căn này"
     (câu mới cần duyệt). Ví dụ: khách huỷ A lúc 10:00, B chốt được 18:00 cùng ngày mà khách không phải làm lại.
   - Đề xuất P2 (khách không mất công, lịch còn hạn vẫn dùng được), nhưng cần câu chữ mới + cổng chống mở/đóng lặp;
     làm lượt sau. Lượt này theo P1 (không mở lại).
2. MG bị đóng một căn nhưng còn căn khác mở: câu "cho căn này" mơ hồ. Đề xuất thêm tên căn ở đầu
   (vd "Căn Hải Châu 2PN: Khách đã chốt lịch với môi giới khác cho căn này"). Khanh duyệt hay muốn câu khác?
3. Tin MG chỉ tiếng Việt (chưa có ngôn ngữ MG). Có cần thêm ngôn ngữ MG cho bot môi giới không? Nếu có là việc riêng.
