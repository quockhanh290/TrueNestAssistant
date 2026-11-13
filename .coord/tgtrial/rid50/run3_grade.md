# Chấm lượt RID50 tự động

- log: .coord/tgtrial/rid50/run3.jsonl  | db: broker_bot.db  | since: 1793977827.0  | broker: 9119079238
- Ca trong tệp: 50; ca có trong log: 24
- Độ phân giải thời gian log: GIÂY NGUYÊN (message.date), sai số +-1 s; dhash ngưỡng Hamming <= 10
- OK đạt | X trượt | ? chưa chấm được | - không áp dụng

| # | ca | nhãn | chế độ | ảnh gửi/DB | đối tượng | 1 | 2 | 3 | 4 | 5 | 6 | trả lời đầu (s) | ack (s) | kết quả | ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 3b951f03f2 | duplicate,studio,pair-1 | album_with_caption | 6/6 | tg:99dd | OK | OK | OK | OK | OK | OK | 2.0 | 2.0 | căn |  |
| 2 | f53773ddc7 | duplicate,studio,pair-1 | album_with_caption | 5/5 | tg:afef | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | ca trùng nhưng chưa thấy dấu trùng (có thể chỉ hiện lúc xác nhận) |
| 3 | 778e6782cc | duplicate,pair-2 | text_then_album | 2/2 | tg:3785 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 4 | 982355f9dd | duplicate,pair-2 | album_with_caption | 6/6 | tg:8503 | OK | OK | OK | OK | OK | ? | 2.0 | 2.0 | căn | ca trùng nhưng chưa thấy dấu trùng (có thể chỉ hiện lúc xác nhận) |
| 5 | af0d824975 | duplicate,usd,pair-3 | album_with_caption | 6/6 | tg:ea6b | OK | OK | OK | OK | OK | OK | 1.0 | 2.0 | căn |  |
| 6 | d14fd836ee | duplicate,pair-3 | album_with_caption | 6/6 | tg:4375 | OK | OK | OK | OK | OK | ? | 2.0 | 2.0 | căn | ca trùng nhưng chưa thấy dấu trùng (có thể chỉ hiện lúc xác nhận) |
| 7 | f896aa0c05 | duplicate,pair-4 | album_with_caption | 6/6 | tg:e449 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 8 | a4dc647f38 | duplicate,pair-4 | album_with_caption | 6/6 | tg:eef2 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | ca trùng nhưng chưa thấy dấu trùng (có thể chỉ hiện lúc xác nhận) |
| 9 | 622e2e1461 | multi_price | album_with_caption | 4/4 | tg:b222 | OK | OK | OK | OK | OK | ? | 2.0 | 2.0 | căn | nhãn multi_price: chưa có luật đo |
| 10 | b7b068bf0c | multi_price | album_with_caption | 5/5 | tg:57e9 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn multi_price: chưa có luật đo |
| 11 | 3bd274da8f | multi_price | album_with_caption | 6/6 | tg:bbe4 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn multi_price: chưa có luật đo |
| 12 | cbecea0cd5 | multi_price | album_with_caption | 6/6 | tg:ceb8 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn multi_price: chưa có luật đo |
| 13 | da6011c0f1 | multi_price,usd | text_then_album | 4/4 | tg:10ba | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn multi_price: chưa có luật đo |
| 14 | fae1ea63de | multi_price | text_then_album | 6/6 | tg:c5d7 | OK | OK | OK | OK | OK | ? | 2.0 | 1.0 | căn | nhãn multi_price: chưa có luật đo |
| 15 | d626c35919 | studio | album_with_caption | 2/2 | tg:c472 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 16 | 834ff565b3 | studio | text_then_album | 6/6 | tg:f3d8 | OK | OK | OK | OK | OK | OK | 2.0 | 1.0 | căn |  |
| 17 | 9de9f415d4 | studio | text_then_album | 5/5 | tg:5095 | OK | OK | OK | OK | OK | OK | 2.0 | 1.0 | căn |  |
| 18 | 3d1ac9176c | usd | album_with_caption | 5/5 | tg:78a0 | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 19 | 1b038dfbf3 | usd | album_with_caption | 6/6 | tg:a21b | OK | OK | OK | OK | OK | OK | 1.0 | 1.0 | căn |  |
| 20 | 7cb43b73a4 | old_ward | album_with_caption | 5/5 | tg:580c | OK | OK | OK | OK | OK | ? | 2.0 | 2.0 | căn | nhãn old_ward: chưa có luật đo |
| 21 | 1608b219da | old_ward | album_with_caption | 6/6 | tg:4b83 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn old_ward: chưa có luật đo |
| 22 | 024a80a009 | old_ward | album_with_caption | 6/6 | tg:cd50 | OK | OK | OK | OK | OK | ? | 1.0 | 1.0 | căn | nhãn old_ward: chưa có luật đo |
| 23 | 28eb0221bd | old_ward | text_only | 0/- | pd:4d18 | - | ? | OK | - | OK | ? | 2.0 | None | chờ ảnh | không so được dhash (chỉ có file_id); nhãn old_ward: chưa có luật đo |
| 24 | 43407cb81a | daily,multi_price,old_ward,usd | text_only | 0/- | pd:4f9d | - | ? | OK | - | OK | ? | 1.0 | None | chờ ảnh | không so được dhash (chỉ có file_id); usd: chưa có dữ liệu parse |
| 25 | 11f024a4a4 | daily | text_only | 0/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 26 | ca5fbb787d | daily | text_only | 0/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 27 | b0cc6fd4bb | daily,multi_price | text_only | 0/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 28 | 5e6ea958d3 | non_rental | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 29 | f357592772 | non_rental | text_then_album | 4/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 30 | 67ed894dfa | non_rental | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 31 | f996f6f38d | non_rental | text_only | 0/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 32 | 6e42a757fd |  | album_then_text | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 33 | 3e6b8db19d |  | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 34 | a96e892cce |  | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 35 | 379a4d239c |  | album_with_caption | 5/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 36 | 46fdcbeb9b |  | album_with_caption | 2/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 37 | 969bf1562a |  | album_then_text | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 38 | 855387484c |  | album_then_text | 3/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 39 | c5572bb5b7 |  | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 40 | e76c27f2bd |  | album_then_text | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 41 | ab69ceb8b1 |  | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 42 | 3fba5ee3c3 |  | album_then_text | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 43 | 36ab9f0f6a |  | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 44 | da1f8f9dc4 |  | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 45 | 1157154232 |  | album_then_text | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 46 | e6ddc3a764 |  | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 47 | 68e476de58 |  | album_then_text | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 48 | cd9e7ec313 |  | album_then_text | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 49 | 1b08e0ab18 |  | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |
| 50 | 52d3f91f3a |  | album_with_caption | 6/- | - | - | - | - | - | - | - | - | - | không chạy | ca không có trong log |

**Tổng** (đạt/áp dụng; X trượt, ? chưa chấm): 1 mất ảnh: 22/24 (X0, ?0) | 2 ghép nhầm: 22/24 (X0, ?2) | 3 trả lời đầu <=5s: 24/24 (X0, ?0) | 4 câu báo ảnh <=2s: 22/24 (X0, ?0) | 5 không 'trục trặc': 24/24 (X0, ?0) | 6 kết quả khớp nhãn: 9/24 (X0, ?15)

Đối tượng DB không gán được ca nào (ngoài cửa sổ thời gian, không khớp dhash): pd:671cfc18c46f4e1d(nháp,0 ảnh)
