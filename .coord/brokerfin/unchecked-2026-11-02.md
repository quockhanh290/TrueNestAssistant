# Ba mục "chưa ai kiểm" - đo 2026-11-01 (chỉ đọc, không sửa code/DB)

## 1. Gõ "10tr" ô tiền mini app  -> ĐÃ XÁC MINH (chạy thật bằng Node trên webapp/static/v2/forms.js, commit aa758db là lần sửa cuối của tệp; main 21604db không đổi tệp này)
Chạy moneyParse / moneyFormat / moneyFormatInput / moneyHint. Cột "hiện" = ô nhập sau một sự kiện input (onValue gọi moneyFormatInput rồi values[name]=t.value, forms.js dòng 473-474). "Lưu" = chuỗi/số gửi đi (moneyParse.value).
| gõ | hiện trong ô | lưu | gợi ý hiện |
| 10tr | 10 | "10" (n=10) | "Giá trị dưới 1.000 đ sẽ được máy chủ hỏi lại theo triệu." |
| 10 triệu | 10 | "10" | như trên |
| 9,5tr | 95 (!) | "9.5" parse, nhưng ô đã thành 95 | như trên |
| 12.5tr | 125 (!) | "12.5" parse, ô thành 125 | như trên |
| 12tr5 | 125 (!) | "125" | như trên |
| 500k | 500 | "500" | như trên |
| 10000000 | 10.000.000 | "10000000" | không |
| 9,5 / 12.5 (không đơn vị) | giữ 9,5 / 12.5 | 9.5 / 12.5 | không |
Cơ chế: moneyFormat bỏ mọi ký tự không phải số ngay khi gõ, nên chữ "tr/k/triệu" không bao giờ ở lại trong ô. Hàm cũ legacyMoneyParse hiểu "14tr/500k" nhưng không còn được gọi. Hậu quả: 9,5tr thành 95, 12tr5 thành 125 (sai thật, không chỉ mất chữ); 10tr thành 10 rồi máy chủ hỏi lại "Ý anh là 10 triệu?" (đường price_maybe_millions). "95" và "125" cũng dưới 1.000 đ nên cũng bị hỏi lại, nhưng gợi ý sẽ là 95/125 triệu chứ không phải 9,5/12,5. Chưa kiểm: máy chủ đáp gì với 95 (thiếu bằng chứng, không đọc đường máy chủ trong lượt này).

## 2. LISTING_AI bật vs tắt  -> DỪNG, KHÔNG CÓ KHOÁ
.env của TrueNestAssistant chỉ có TELEGRAM_BOT_TOKEN và WEBAPP_URL, không có khoá Anthropic (đã xác minh, không in giá trị). Khoá production nằm ở D:\TrueNest\anthropic_key.txt (start-all nạp vào ANTHROPIC_API_KEY, theo .coord/brokersim/report.py); tôi không dùng tệp đó vì đề bài chỉ cho kiểm .env. Chưa chạy 30 bài, chưa có số token, chưa biết bài nào AI đổi phán định: trạng thái CHƯA AI KIỂM. Muốn chạy: chủ dự án cho phép dùng tệp khoá đó.

## 3. Nhiều mẫu chữ qua intake_route + parse_listing (AI tắt)  -> ĐÃ ĐO, NHÃN DO AGENT CHẤM
Bản chạy: bản sao TrueNestNAME (không .git, không .db) ở C:\tmp\m3, LISTING_AI=0, khoá bị xoá khỏi môi trường, DB nguồn rental.db mở chỉ-đọc. 59 tin (script C:\tmp\s3.py, dữ liệu C:\tmp\s3.json, seed 7).
Hạn chế lớn: rental.db toàn tin cho thuê đã lọc (type=rent) nên gần như không có tin bán / hai chiều / cầu thuê thật. Bù bằng 15 tin tự viết (đánh dấu SYN). Bộ lọc "tiếng Anh thuần" ra 0 tin vì mọi tin DB có đầu đề tiếng Việt chèn sẵn; tin tiếng Anh nằm lẫn ở các nhóm khác (khoảng 20/43 tin DB).
Số mỗi loại (DB / SYN): đầy đủ 10/1, thiếu giá 10/1, bán 1/4, hai chiều 2 (thực chất là tin cho thuê)/3, cầu thuê 10 (hầu hết là tin cho thuê khớp từ "looking for")/4, rác 10/3.
Nhãn "đúng" của tôi: đầy đủ và thiếu giá = new_post; bán = not_rental; cầu thuê = renter_request; rác = bất cứ gì trừ new_post; hai chiều = new_post với giá thuê hoặc not_rental đều chấp nhận.
Sai lộ trình: 3/43 tin DB chắc chắn sai (7%) + 2 lệch nhẹ; 0/15 SYN sai. Tổng 3/58 chắc chắn (5%), cỡ mẫu nhỏ, không suy ra tỉ lệ thật. Tin bán, cầu thuê, hai chiều SYN đều đúng (11/11), nhưng do chính tôi viết nên dễ.
Trường: giá khớp cột DB 21/22 (cột DB cũng do parser của RID sinh ra, không phải sự thật độc lập); phòng ngủ khớp 24/28, trong đó 2 là studio (parse 0, DB 1) nên không chắc là lỗi.
10 ca tệ nhất (số thứ tự trong s3.json; SĐT/tên đã ẩn):
1. #18 lời mời vào nhóm Airbnb/cộng đồng -> new_post (đáng ra không phải tin thuê). Sai lộ trình.
2. #21 quảng cáo "gom nhóm đi biển, cần tìm nhà 4PN" -> new_post, bedrooms=4. Sai lộ trình.
3. #16 mô tả căn "serviced apartment Khue My Dong 3" không giá -> not_rental ("chưa đủ dấu hiệu"). Tin thuê thật bị từ chối.
4. #36 môi giới nhờ "ace có toà dưới 100tr gửi em" -> not_rental và price_vnd=100tr (lấy trần ngân sách làm giá). Lẽ ra renter_request; lộ trình lệch nhẹ, giá sai.
5. #34 khách cần villa 4PN -> renter_request đúng, nhưng price_vnd=100tr là ngân sách (đúng chỗ, chỉ lưu ý).
6. #28 giá "4,5-5tr" -> lấy 4,5tr (DB 5tr). Chọn đầu khoảng, chưa rõ ý thiết kế.
7. #0 trường: building_name="nhà hàng" (lấy từ "gần minimart, nhà hàng"), unit_number="12.000" (lấy từ giá). Hai trường sai dù giá/PN đúng.
8. #38 "May I purchase a twin bed" -> correction (không phải tin thuê; vào giỏ sửa thay vì not_rental). Lệch nhẹ.
9. #56 (SYN) tuyển sale BĐS "30tr/tháng" -> parse price_vnd=30tr, route correction (không lưu). Giá sai nhưng không đi tới đâu.
10. #17 "1-2 BEDROOM ... ₫250 - 55" -> bedrooms=2, giá trống. Khoảng PN lấy cận trên, giá bị đầu đề "₫250" làm hỏng (nhiễu đầu đề cào của RID, không chắc có ở tin Telegram thật).
Ghi chú: chữ "₫xx - 55" ở đầu nhiều tin là nhiễu do cào RID thêm, có thể làm sai số trường so với tin Telegram thật; thiếu bằng chứng ảnh hưởng.

### Kết quả chạy 2 (2026-11-01): LISTING_AI tắt vs bật, 30 bài fwdfix/sim/corpus.json -> ĐÃ ĐO
Bản chạy: bản sao TrueNestNAME ở C:\tmp\aion (bỏ _e2e_run), BOT_DB_PATH tạm, khoá nạp từ tệp vào biến môi trường của tiến trình, không in/ghi. Mỗi bài: intake_route, rồi read_listing một lần tắt (LISTING_AI=0) và một lần bật (xoá cache giữa hai lần). Mỗi bài tối đa 1 lệnh gọi, không thử lại. Script C:\tmp\aion_run.py, dữ liệu C:\tmp\aion_out2.json.
- Phán định: AI KHÔNG đổi. intake_route chỉ dùng luật (không gọi listing_ai); 29 new_post, 1 not_rental (#9 xe máy), giống nhau cả hai chế độ.
- Lỗi/timeout: 0/30 (30 lệnh gọi, 30 có token). Thời gian 2,9 s trung bình, tối đa 5,9 s (ngưỡng 8 s). Token: 29.202 vào / 14.624 ra, khoảng 0,21 USD theo công thức trong code. Model: code gọi "claude-haiku-5-5"; model trong phản hồi API không được ghi lại (code bỏ qua trường đó), nên đây là model yêu cầu, chưa xác minh model thật trả lời.
- Trường khác nhau: 15/30 bài, 22 trường: district 8, street 6, ward 5, price_vnd 2, min_lease_months 1. Phòng ngủ và SĐT: 0 khác biệt.
- Giá: #5 tắt 5.000.000, bật 15.000.000; chữ gốc "15,000,000 VND/month" (có ** chen giữa) nên AI ĐÚNG, luật sai. #9 (xe máy, not_rental): AI bỏ giá 24,5tr/quận/đường (hợp lý, không phải tin thuê). Không có bài nào AI bịa giá.
- AI làm mất giá trị: #9 (xem trên, tốt); #28 min_lease 3 -> trống (chữ gốc "linh hoạt 3/6/12 tháng", trống chấp nhận được); #29 quận Hải Châu -> trống; #3 và #11 mất street ("Khu đô thị FPT", "Ensuite Bedrooms"; #11 là rác của luật, #3 mất nhẹ).
- #29 đổi street Nguyễn Văn Linh -> Nguyễn Hữu Thọ: bài có cả hai tên (đầu đề "Nguyễn Hữu Thọ", dòng "Nhà 6 tầng Nguyễn Văn Linh ... 60tr" nằm trong thân bài, chưa xác định đó là căn nào); AI chọn tên đầu đề, chưa rõ đúng.
- AI thêm giá trị không có trong chữ: quận/phường suy từ tên đường (#7 Sơn Trà, #8 Hòa Cường, #15 Liên Chiểu+Hòa Khánh, #16 Hải Châu+Hòa Cường, #18/22/26/23 quận hoặc phường). Đây là suy luận, không phải chép; code gắn độ tin "low" cho quận/phường không có trong chữ. Phường chưa đối chiếu bản đồ (#16 Hòa Cường cho Trưng Nữ Vương: thiếu bằng chứng). #5 street thành "Đường Mỹ Đa Đông 5" (có trong tin), #20 thêm "Đường Trần Xuân Lê" (có trong tin).
- Hạn chế: 30 bài, một lần chạy, AI không tất định; nhãn đúng/sai là do agent đối chiếu chữ gốc, không phải sự thật độc lập.
