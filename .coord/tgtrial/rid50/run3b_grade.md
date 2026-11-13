# Chấm lượt RID50 tự động

- log: .coord/tgtrial/rid50/run3b.jsonl  | db: broker_bot.db  | since: 1793980520.0  | broker: 9119079238
- Ca trong tệp: 50; ca có trong log: 26
- Độ phân giải thời gian log: GIÂY NGUYÊN (message.date), sai số +-1 s; dhash ngưỡng Hamming <= 10
- OK đạt | X trượt | ? chưa chấm được | - không áp dụng

| # | ca | nhãn | chế độ | ảnh gửi/DB | đối tượng | 1 | 2 | 3 | 4 | 5 | 6 | trả lời đầu (s) | ack (s) | kết quả | ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 3b951f03f2 | duplicate,studio,pair-1 | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 2 | f53773ddc7 | duplicate,studio,pair-1 | album_with_caption | 5/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 3 | 778e6782cc | duplicate,pair-2 | text_then_album | 2/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 4 | 982355f9dd | duplicate,pair-2 | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 5 | af0d824975 | duplicate,usd,pair-3 | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 6 | d14fd836ee | duplicate,pair-3 | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 7 | f896aa0c05 | duplicate,pair-4 | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 8 | a4dc647f38 | duplicate,pair-4 | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 9 | 622e2e1461 | multi_price | album_with_caption | 4/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 10 | b7b068bf0c | multi_price | album_with_caption | 5/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 11 | 3bd274da8f | multi_price | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 12 | cbecea0cd5 | multi_price | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 13 | da6011c0f1 | multi_price,usd | text_then_album | 4/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 14 | fae1ea63de | multi_price | text_then_album | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 15 | d626c35919 | studio | album_with_caption | 2/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 16 | 834ff565b3 | studio | text_then_album | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 17 | 9de9f415d4 | studio | text_then_album | 5/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 18 | 3d1ac9176c | usd | album_with_caption | 5/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 19 | 1b038dfbf3 | usd | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 20 | 7cb43b73a4 | old_ward | album_with_caption | 5/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 21 | 1608b219da | old_ward | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 22 | 024a80a009 | old_ward | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 23 | 28eb0221bd | old_ward | text_only | 0/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 24 | 43407cb81a | daily,multi_price,old_ward,usd | text_only | 0/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 25 | 11f024a4a4 | daily | text_only | 0/- | - | - | - | OK | - | OK | X | 2.0 | None | khác | bài cho thuê nhưng ra 'khác' |
| 26 | ca5fbb787d | daily | text_only | 0/- | pd:43b8 | - | ? | OK | - | OK | ? | 1.0 | None | chờ ảnh | không so được dhash (chỉ có file_id); nhãn daily: chưa có luật đo |
| 27 | b0cc6fd4bb | daily,multi_price | text_only | 0/- | pd:40cd | - | ? | OK | - | OK | ? | 1.0 | None | chờ ảnh | không so được dhash (chỉ có file_id); nhãn daily/multi_price: chưa có luật đo |
| 28 | 5e6ea958d3 | non_rental | album_with_caption | 6/6 | tg:0123 | OK | OK | OK | OK | OK | X | 1.0 | 1.0 | căn | nhãn non_rental nhưng ra 'căn' |
| 29 | f357592772 | non_rental | text_then_album | 4/0 | - | X | - | OK | X | OK | OK | 2.0 | None | từ chối | không có căn/nháp/bài giữ nào cho ca này; không thấy câu báo ảnh |
| 30 | 67ed894dfa | non_rental | album_with_caption | 6/6 | tg:8ac4 | OK | OK | OK | OK | OK | X | 2.0 | 1.0 | căn | nhãn non_rental nhưng ra 'căn' |
| 31 | f996f6f38d | non_rental | text_only | 0/- | - | - | - | OK | - | OK | OK | 2.0 | None | từ chối |  |
| 32 | 6e42a757fd |  | album_then_text | 6/6 | tg:4bde | OK | OK | OK | OK | OK | OK | 1.0 | 2.0 | căn |  |
| 33 | 3e6b8db19d |  | album_with_caption | 6/6 | tg:df1b | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 34 | a96e892cce |  | album_with_caption | 6/6 | tg:3731 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 35 | 379a4d239c |  | album_with_caption | 5/5 | tg:82ba | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 36 | 46fdcbeb9b |  | album_with_caption | 2/2 | tg:5f34 | OK | OK | OK | X | OK | OK | 4.0 | 4.0 | căn |  |
| 37 | 969bf1562a |  | album_then_text | 6/6 | tg:690e | OK | OK | OK | OK | OK | OK | 1.0 | 2.0 | căn |  |
| 38 | 855387484c |  | album_then_text | 3/3 | tg:e404 | OK | OK | OK | OK | OK | OK | 1.0 | 2.0 | căn |  |
| 39 | c5572bb5b7 |  | album_with_caption | 6/6 | tg:14dd | OK | OK | OK | X | OK | OK | 2.0 | 3.0 | căn |  |
| 40 | e76c27f2bd |  | album_then_text | 6/6 | tg:0246 | OK | OK | OK | X | OK | OK | 2.0 | 3.0 | căn |  |
| 41 | ab69ceb8b1 |  | album_with_caption | 6/6 | tg:dca6 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 42 | 3fba5ee3c3 |  | album_then_text | 6/6 | tg:31c8 | OK | OK | OK | OK | OK | OK | 1.0 | 2.0 | căn |  |
| 43 | 36ab9f0f6a |  | album_with_caption | 6/6 | tg:e15e | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 44 | da1f8f9dc4 |  | album_with_caption | 6/6 | tg:de52 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 45 | 1157154232 |  | album_then_text | 6/6 | tg:f25a | OK | OK | OK | X | OK | OK | 2.0 | 3.0 | căn |  |
| 46 | e6ddc3a764 |  | album_with_caption | 6/6 | tg:01d0 | OK | OK | OK | OK | OK | OK | 2.0 | 2.0 | căn |  |
| 47 | 68e476de58 |  | album_then_text | 6/6 | tg:75b0 | OK | OK | OK | OK | OK | OK | 1.0 | 2.0 | căn |  |
| 48 | cd9e7ec313 |  | album_then_text | 6/6 | tg:25e5 | OK | OK | OK | OK | OK | OK | 1.0 | 2.0 | căn |  |
| 49 | 1b08e0ab18 |  | album_with_caption | 6/6 | tg:6211 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 50 | 52d3f91f3a |  | album_with_caption | 6/6 | tg:4254 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |

**Tổng** (đạt/áp dụng; X trượt, ? chưa chấm): 1 mất ảnh: 21/26 (X1, ?0) | 2 ghép nhầm: 21/26 (X0, ?2) | 3 trả lời đầu <=5s: 26/26 (X0, ?0) | 4 câu báo ảnh <=2s: 17/26 (X5, ?0) | 5 không 'trục trặc': 26/26 (X0, ?0) | 6 kết quả khớp nhãn: 21/26 (X3, ?2)
