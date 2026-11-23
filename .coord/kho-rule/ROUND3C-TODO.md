# HẾT DÙNG từ 64–67: đọc `ROUND3C-OPEN.md`. Phần dưới chỉ để tra lịch sử, có chỗ trái luật mới.

Nguồn: cuối tệp quyết định `project-kholabel-scope-decision-22-11.md`. Lượt 3B **không** viết test cho 55–62.
58–62 có trong tệp quyết định sau khi điều phối gửi 55–57. **60 hết dùng theo 63, 58 dùng lại.** Chỗ nào khác `ROUND3C-OPEN.md` thì tệp đó thắng.

## Đã gỡ khỏi 3B vì trái 55

- `test_kr_b54_table.py::test_b_decision_54_every_broker_is_invited_at_the_main_price` (12 ca, bản nháp của 3B, chưa commit): đổi tên thành
  `test_b_decision_54_every_broker_is_invited_and_who_asks_the_main_price_or_more_at_it`. Người rao thấp hơn giá chính chỉ còn được kiểm là **có được mời**,
  không kiểm giá, /pick hay chữ.
- Trong 214 ca soát lại: đọc từng hàm có giá mời, **không thấy ca nào trái 55**. Các ca đó đều kiểm người rao bằng hoặc cao hơn giá khách xin,
  hoặc người tự nâng giá sau khi khách bấm. min ra đúng giá khách xin nên giữ nguyên. Đây là kết luận khi đọc, chưa chạy trên bản tham chiếu có 55.

## Phải viết ở 3C

1. Rao 5, khách xin 12: nhận ở 5. Không thấy 12 ở tin bot, tin nhắc, /pick và mọi trường trong thân API gửi người đó.
2. Đổi giá trước khi bấm Nhận: 5 thành 12 thì nhận 12; 5 thành 15 thì nhận 12, hỏi bằng **câu 59** đúng chữ vi, chỉ khi giá mới vượt giá xin (lúc đó mới được thấy 12); 12 xuống 5 thì nhận 5.
3. Đổi giá sau khi mở màn, trước khi bấm: máy chủ tính lại lúc bấm, hai bấm cùng lúc chỉ ghi một giá.
4. **63 + 58:** A1–B–A2 một thẻ đủ giá; A1, A2 không có B hai thẻ; Y có 5 và 12, khách xin 12 thì Y được hỏi một lần, nhận ở 5.
5. Nhiều căn: mỗi căn một min riêng. Căn không nhận thì không ghi giá.
6. Câu 56 đúng chữ vi. Câu 57 đúng chữ vi, chỉ khi giá nhận thấp hơn giá xin, nằm trong tin đã đặt, đi cùng được câu 39.
7. Bot = web: một hàm tính min dùng chung.
8. Giá khách xin đã lưu không đổi khi môi giới nhận thấp hơn.
9. Ca đầu-cuối bằng tin và ảnh RID thật (`khorule_rid_harness.py`): dòng 5 và 12 của bảng 54.

## Phải hỏi trước khi ghim

- Đã được trả lời: dòng tin nhiều căn (61), tin nhắc cho người rao thấp hơn (62). Tin nhắc ở ca 59 cũng dùng 62 (điều phối 22/11).
- Chưa duyệt: bản en/ru/zh/ko của 56–62, màn /pick, chữ trên nút.
- Ranh giới 38 / 59: đã trả lời, xem spec 2.M.
- Hợp đồng kỹ thuật chưa đặt: người rao thấp hơn gửi gì khi xác nhận, và cột nào lưu giá nhận của họ.
