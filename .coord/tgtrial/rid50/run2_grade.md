# Chấm lượt RID50 tự động

- log: .coord/tgtrial/rid50/run2.jsonl  | db: broker_bot.db  | since: 1793963310.0  | broker: 9119079238
- Ca trong tệp: 50; ca có trong log: 50
- Độ phân giải thời gian log: GIÂY NGUYÊN (message.date), sai số +-1 s; dhash ngưỡng Hamming <= 10
- OK đạt | X trượt | ? chưa chấm được | - không áp dụng

| # | ca | nhãn | chế độ | ảnh gửi/DB | đối tượng | 1 | 2 | 3 | 4 | 5 | 6 | trả lời đầu (s) | ack (s) | kết quả | ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 3b951f03f2 | duplicate,studio,pair-1 | album_with_caption | 6/6 | tg:e167 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 2 | f53773ddc7 | duplicate,studio,pair-1 | album_with_caption | 5/5 | tg:49b7 | OK | OK | OK | OK | OK | ? | 2.0 | 2.0 | căn | ca trùng nhưng chưa thấy dấu trùng (có thể chỉ hiện lúc xác nhận) |
| 3 | 778e6782cc | duplicate,pair-2 | text_then_album | 2/2 | tg:76fd | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 4 | 982355f9dd | duplicate,pair-2 | album_with_caption | 6/6 | tg:20f4 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | ca trùng nhưng chưa thấy dấu trùng (có thể chỉ hiện lúc xác nhận) |
| 5 | af0d824975 | duplicate,usd,pair-3 | album_with_caption | 6/6 | tg:1d6a | OK | OK | OK | OK | OK | OK | 2.0 | 2.0 | căn |  |
| 6 | d14fd836ee | duplicate,pair-3 | album_with_caption | 6/6 | tg:a0ff | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | ca trùng nhưng chưa thấy dấu trùng (có thể chỉ hiện lúc xác nhận) |
| 7 | f896aa0c05 | duplicate,pair-4 | album_with_caption | 6/6 | tg:240d | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 8 | a4dc647f38 | duplicate,pair-4 | album_with_caption | 6/6 | tg:3e7c | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | ca trùng nhưng chưa thấy dấu trùng (có thể chỉ hiện lúc xác nhận) |
| 9 | 622e2e1461 | multi_price | album_with_caption | 4/4 | tg:1256 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn multi_price: chưa có luật đo |
| 10 | b7b068bf0c | multi_price | album_with_caption | 5/5 | tg:1ec8 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn multi_price: chưa có luật đo |
| 11 | 3bd274da8f | multi_price | album_with_caption | 6/6 | tg:4424 | OK | OK | OK | OK | OK | ? | 2.0 | 2.0 | căn | nhãn multi_price: chưa có luật đo |
| 12 | cbecea0cd5 | multi_price | album_with_caption | 6/6 | tg:0f78 | OK | OK | OK | OK | OK | ? | 2.0 | 2.0 | căn | nhãn multi_price: chưa có luật đo |
| 13 | da6011c0f1 | multi_price,usd | text_then_album | 4/4 | tg:0816 | OK | OK | OK | OK | OK | ? | 1.0 | 0.0 | căn | nhãn multi_price: chưa có luật đo |
| 14 | fae1ea63de | multi_price | text_then_album | 6/6 | tg:42ae | OK | OK | OK | OK | OK | ? | 2.0 | 0.0 | căn | nhãn multi_price: chưa có luật đo |
| 15 | d626c35919 | studio | album_with_caption | 2/2 | tg:36bb | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 16 | 834ff565b3 | studio | text_then_album | 6/6 | tg:3d69 | OK | OK | OK | OK | OK | OK | 2.0 | 1.0 | căn |  |
| 17 | 9de9f415d4 | studio | text_then_album | 5/5 | tg:88b5 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 18 | 3d1ac9176c | usd | album_with_caption | 5/5 | tg:9fba | OK | OK | OK | OK | OK | OK | 2.0 | 2.0 | căn |  |
| 19 | 1b038dfbf3 | usd | album_with_caption | 6/6 | tg:22af | OK | OK | OK | OK | OK | OK | 2.0 | 2.0 | căn |  |
| 20 | 7cb43b73a4 | old_ward | album_with_caption | 5/5 | tg:3a76 | OK | OK | OK | OK | OK | ? | 2.0 | 2.0 | căn | nhãn old_ward: chưa có luật đo |
| 21 | 1608b219da | old_ward | album_with_caption | 6/6 | tg:c1a5 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn old_ward: chưa có luật đo |
| 22 | 024a80a009 | old_ward | album_with_caption | 6/6 | tg:086b | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn old_ward: chưa có luật đo |
| 23 | 28eb0221bd | old_ward | text_only | 0/- | pd:4737 | - | ? | OK | - | OK | ? | 1.0 | None | chờ ảnh | không so được dhash (chỉ có file_id); nhãn old_ward: chưa có luật đo |
| 24 | 43407cb81a | daily,multi_price,old_ward,usd | text_only | 0/- | pd:4882 | - | ? | OK | - | OK | ? | 1.0 | None | chờ ảnh | không so được dhash (chỉ có file_id); usd: chưa có dữ liệu parse |
| 25 | 11f024a4a4 | daily | text_only | 0/- | pd:4292 | - | ? | OK | - | OK | ? | 1.0 | None | chờ ảnh | không so được dhash (chỉ có file_id); nhãn daily: chưa có luật đo |
| 26 | ca5fbb787d | daily | text_only | 0/- | pd:425d | - | ? | OK | - | OK | ? | 2.0 | None | chờ ảnh | không so được dhash (chỉ có file_id); nhãn daily: chưa có luật đo |
| 27 | b0cc6fd4bb | daily,multi_price | text_only | 0/- | pd:4b49 | - | ? | OK | - | OK | ? | 1.0 | None | chờ ảnh | không so được dhash (chỉ có file_id); nhãn daily/multi_price: chưa có luật đo |
| 28 | 5e6ea958d3 | non_rental | album_with_caption | 6/6 | tg:b7f8 | OK | OK | OK | OK | OK | X | 2.0 | 2.0 | căn | nhãn non_rental nhưng ra 'căn' |
| 29 | f357592772 | non_rental | text_then_album | 4/0 | - | X | - | OK | X | OK | OK | 2.0 | None | từ chối | không có căn/nháp/bài giữ nào cho ca này; không thấy câu báo ảnh |
| 30 | 67ed894dfa | non_rental | album_with_caption | 6/6 | tg:270e | OK | OK | OK | OK | OK | X | 2.0 | 0.0 | căn | nhãn non_rental nhưng ra 'căn' |
| 31 | f996f6f38d | non_rental | text_only | 0/- | - | - | - | OK | - | OK | OK | 1.0 | None | từ chối |  |
| 32 | 6e42a757fd |  | album_then_text | 6/6 | tg:e574 | OK | OK | OK | OK | OK | OK | 0.0 | 1.0 | căn |  |
| 33 | 3e6b8db19d |  | album_with_caption | 6/6 | tg:032c | OK | OK | OK | OK | OK | OK | 1.0 | 2.0 | căn |  |
| 34 | a96e892cce |  | album_with_caption | 6/6 | tg:7fad | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 35 | 379a4d239c |  | album_with_caption | 5/5 | tg:78f8 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 36 | 46fdcbeb9b |  | album_with_caption | 2/2 | tg:3d05 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 37 | 969bf1562a |  | album_then_text | 6/6 | tg:48ca | OK | OK | X | X | OK | OK | 14.0 | 15.0 | căn |  |
| 38 | 855387484c |  | album_then_text | 3/3 | tg:9993 | OK | OK | X | X | OK | OK | 14.0 | 15.0 | căn |  |
| 39 | c5572bb5b7 |  | album_with_caption | 6/6 | tg:ec5d | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 40 | e76c27f2bd |  | album_then_text | 6/6 | tg:7f2b | OK | OK | X | X | OK | OK | 14.0 | 15.0 | căn |  |
| 41 | ab69ceb8b1 |  | album_with_caption | 6/6 | tg:ae53 | OK | OK | OK | OK | OK | OK | 2.0 | 2.0 | căn |  |
| 42 | 3fba5ee3c3 |  | album_then_text | 6/6 | tg:c422 | OK | OK | X | X | OK | OK | 12.0 | 14.0 | căn |  |
| 43 | 36ab9f0f6a |  | album_with_caption | 6/6 | tg:a7f1 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 44 | da1f8f9dc4 |  | album_with_caption | 6/6 | tg:d530 | OK | OK | OK | OK | OK | OK | 2.0 | 2.0 | căn |  |
| 45 | 1157154232 |  | album_then_text | 6/6 | tg:22e2 | OK | OK | X | X | OK | OK | 12.0 | 13.0 | căn |  |
| 46 | e6ddc3a764 |  | album_with_caption | 6/6 | tg:f791 | OK | OK | OK | OK | OK | OK | 2.0 | 2.0 | căn |  |
| 47 | 68e476de58 |  | album_then_text | 6/6 | tg:3d34 | OK | OK | X | X | OK | OK | 13.0 | 14.0 | căn |  |
| 48 | cd9e7ec313 |  | album_then_text | 6/6 | tg:98bf | OK | OK | X | X | OK | OK | 11.0 | 13.0 | căn |  |
| 49 | 1b08e0ab18 |  | album_with_caption | 6/6 | tg:167f | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 50 | 52d3f91f3a |  | album_with_caption | 6/6 | tg:b946 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |

**Tổng** (đạt/áp dụng; X trượt, ? chưa chấm): 1 mất ảnh: 43/50 (X1, ?0) | 2 ghép nhầm: 43/50 (X0, ?5) | 3 trả lời đầu <=5s: 43/50 (X7, ?0) | 4 câu báo ảnh <=2s: 36/50 (X8, ?0) | 5 không 'trục trặc': 50/50 (X0, ?0) | 6 kết quả khớp nhãn: 30/50 (X2, ?18)
