# S4 đo lại sau TRANSFIX — 12/11/2026 (code main 3c8538c, claude-haiku-5-5 thật)

Cách đo như lần trước (d21c-measure-2026-11-12.md): prepare_send(MG 9119079238, ids, None, lang) -> schedule_listings_translation (luồng nền), join; 4 ngôn ngữ x (1 | 5 căn) x 3 lượt = 24 lượt; bản sao DB ở C:\tmp\s4re_1 (đã xoá). Mô tả = tin gốc đã lọc SĐT/link.
Lưu ý: 5 căn đo lần này = ba1330ebbef2, b0669a3581f1, 9261f3af3dd2, e6d28179b59c, f479aafb2392 (ba căn đầu trùng lần trước; hai căn sau tôi tự chọn theo cùng tiêu chí, có thể khác lần trước).
Lần chạy đầu vô hiệu: thiếu header anthropic-workspace-id (khoá không gắn workspace) nên 75 lời gọi đều HTTP 400, 0 USD; đã bỏ, chạy lại có đọc anthropic_workspace.txt như start-all.

## Trước / sau (min/trung vị/max, giây)
| Ca | gửi trả về TRƯỚC | gửi trả về SAU | bản dịch lưu xong TRƯỚC | SAU |
|---|---|---|---|---|
| 1 căn (4 ngôn ngữ) | 0,16-0,26 | 0,07-0,09 | 1,91-11,14 | 2,12-4,85 (trung vị 2,25-2,39) |
| 5 căn en | 0,93/1,31/1,37 | 0,39/0,47/0,49 | 5,16-5,86 | 4,72/5,20/6,26 |
| 5 căn ko | 1,07/1,13/1,35 | 0,37/0,43/0,54 | 6,07-9,17 | 5,44/6,02/6,34 |
| 5 căn ru | 0,96/1,05/1,07 | 0,37/0,54/0,56 | 6,58-9,07 | 3,76/5,40/5,93 |
| 5 căn zh | 1,23/1,29/1,31 | 0,39/0,47/0,50 | 5,55-10,12 | 6,30/6,36/7,68 |
Mốc "gửi < 1 s": ĐẠT (max 0,56 s ở 5 căn; lần trước KHÔNG đạt, 0,93-1,37 s). Thời gian "lưu xong" tính từ lúc bấm gửi tới bản dịch căn cuối ghi vào DB.

## Bản hỏng và chất lượng
| | TRƯỚC | SAU |
|---|---|---|
| bản không lưu được (cả 2 lần gọi) | 6/72 | 8/72 (en5 2, ko5 2, zh5 3, ru5 1; 1 căn: 0/12) |
| bản còn chữ Việt (dấu) | 14 | 0 (quét dấu tiếng Việt trên 64 bản đã lưu; "(Mặt tiền)" và tên người không còn dấu) |
| sai chữ viết đích / lọt SĐT | 1 / 0 | 0 / 0 |
- 6 trong 8 bản hỏng là cùng một căn tg:e6d28179b59c (có dòng "Phone/Zalo/WhatsApp: 0377146255 (Tấn Thiện)"), hỏng gần như mọi lượt ko/zh/ru 5 căn,. Chưa đào nguyên nhân (nghi bước kiểm hình/số sau khi lọc SĐT); chưa chứng minh. 2 bản hỏng còn lại rải rác (bef2, 2392), mỗi cái 1 lần.
- Giá kiểu bản địa: ĐẠT trong các bản đã lưu (lần trước KHÔNG): 25 triệu -> ko "2,500만 ₫/월", zh "2500万 ₫/月", ru "25 млн ₫/мес"; 10,500,000 VND -> en "10.5M ₫/month", ko "1,050만 ₫/월", ru "10,5 млн ₫/мес"; 18 triệu -> "18M ₫/month", "1,800만", "1800万"; 40 triệu -> "40M ₫/month". Căn b0669: "$2,000 USD / month (50M ₫ VND / month)".
- Số lệch giá gốc: 0 (đối chiếu tay các dòng giá ở trên với nguồn; kể cả lỗi "thêm số 10" ở 9261f3af3dd2 lần trước không còn: 10.5M/1,050만 đúng). Chưa chấm tay ý nghĩa/văn phong.

## Chi phí
77 lời gọi AI hợp lệ (<= 90) + 75 lời gọi 400 của lần chạy vô hiệu (0 USD). Token vào/ra 50.175/41.304 -> 0,0257 USD (giá trong code). 1 căn ~0,0006-0,0010 USD/lượt; 5 căn ~0,0046-0,0064 USD/lượt (trước 0,0049-0,0076).
Khoá không in/không ghi. Không sửa code, không commit. Bản sao DB đã xoá; kết quả thô còn ở C:\tmp\s4re_1\out.json (+ bản chép C:\tmp\s4re_1_out_keep.json), script measure.py/score.py cùng thư mục.
