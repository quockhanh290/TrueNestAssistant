# Chấm văn phong bản dịch ko/zh/ru + phân loại cột Viet + chạy bù zh (12/11/2026)
Nguồn: C:\tmp\s4re_5\out.json (78 bản lưu, 63 bản ko/zh/ru) + lượt bù C:\tmp\s4re_6. Chấm bằng mắt của một người đọc (Sonnet), KHÔNG phải người bản ngữ: mọi nhận xét văn phong = THIẾU BẰNG CHỨNG cho tới khi người bản ngữ xem.

## (b) Cột "Viet" của score.py -- ĐÃ XÁC MINH là báo động giả
- Biểu thức VI trong score.py bị mojibake (nằm trong tệp, không phải lỗi hiển thị). Đếm ký tự khớp trên cả 78 bản: 57 lần "²" + 9 lần "•", 0 chữ có dấu tiếng Việt.
- Quét lại bằng bảng chữ Việt đúng: 0/63 bản ko/zh/ru (và 0/5 bản bù) còn ký tự dấu Việt. Địa danh/tên riêng có dấu: 0. Lỗi chưa dịch có dấu: 0. (Máy bỏ dấu địa danh và tên người theo thiết kế POSTLANG.)
- Còn chữ Việt KHÔNG dấu (63 bản ko/zh/ru): "LH/" (liên hệ) 7 bản (ru4 zh2 ko1) = lỗi chưa dịch; "Khu" 2 bản zh, "KIET" 3 bản (ko2 zh1) = lỗi chưa dịch từ thường (khu/kiệt); "Mat tien" 12 bản = chú thích trong ngoặc, chấp nhận được; tên đường/phường (Le Do, Phan Huy Chu, Son Thuy...) = hợp lệ.
- Sửa đề xuất cho tool: dùng khối Unicode U+1EA0-1EF9 + đ/ơ/ư/ă/â/ê/ô, bỏ ² và •.

## (c) Chạy bù 5 căn zh -- ĐÃ XÁC MINH
measure.py bản chép (C:\tmp\s4re_6), chỉ plan zh n=5, trần 12 lời gọi: 5/5 bản lưu, 5 lời gọi, 0,0018 USD, trả về 0,177 s, lưu xong 2,2-5,8 s, 0 log từ chối, 0 dấu Việt. Tổng đợt 93 lời gọi / 0,0358 USD. Khoá không in/ghi.

## (a) Lỗi cụ thể (trích 1 câu; sửa)
### ko
1. LỖI RÕ: "🏡 우리 말로 바꾸면 3층 주택 임대 – 레도 골목" (ba1330 v1): "우리 말로 바꾸면" nghĩa "nói theo cách của ta", cụm rò từ lời nhắc, vô nghĩa ở tiêu đề. Sửa: bộ kiểm chặn cụm lạ ở dòng tiêu đề.
2. "보증금 2 / 결제 2" (f479): đọc không ra. Sửa: "보증금 2개월, 선납 2개월" (cọc 2 trả 2).
3. "Phone/Zalo/ (Tan Thien)" nhãn không dịch, số bị gỡ còn dấu "/" treo. Sửa: "연락처 (Tan Thien)".
4. "구조: 4 Bedrooms | 4 Bathrooms" (b0669, 3/4 bản): dòng nguồn tiếng Anh giữ nguyên, không dịch. Sửa: "침실 4 | 욕실 4".
5. "$2,000 USD / month (5,000만 ₫ VND / month)": month không dịch, "₫ VND" thừa. Sửa: "$2,000 / 월 (5,000만 ₫ / 월)".
6. "전문가에게 적합" (khách gia đình hoặc chuyên gia): nên "직장인/전문직 거주자에게".
7. Thẻ hashtag dịch nửa vời giữa các lần (#다낭빌라 vs #VillaDaNang) - không nhất quán.
8. "연락 LH/ (Trong Nguyen)": "LH/" còn nguyên (1 bản).
9. Tên riêng lúc phiên âm (레도), lúc để Latin (Le Do) trong cùng một văn bản: không nhất quán.
10. "KIET LE DO" giữ "kiệt" không dịch (2 bản): nên "골목".
### zh
1. "1. 出租3层住宅 ... 11. ☎️ LH/" (f479 v2): AI chèn số thứ tự 1-11 vào đầu mỗi dòng (rò đánh số dòng của tiền xử lý). Sửa: bộ kiểm loại bản có tiền tố "^\d+\. " mà nguồn không có.
2. "适合家庭居住、开办办公室、经营" (ba1330): "开办" sai nghĩa. Sửa: "适合家庭居住、办公或经营".
3. "汽车可入的小巷" / "汽车小巷": gượng. Sửa: "可通汽车的小巷".
4. "全部家具" (b0669 v2): thiếu tự nhiên. Sửa: "家具齐全".
5. Cùng một bản lẫn "高层一居室" với "1卧室" và "45平方米" với "45m²" (9261 v1).
6. "位置优越,小巷可通汽车," dùng dấu phẩy nửa rộng giữa bản toàn dấu rộng (ba1330 v2).
7. "Khu Son Thuy, NGU HANH SON" (e6d281 v1): "khu" chưa dịch. Sửa: "Son Thuy 区".
8. "联系/ (Trong Nguyen)": "LH/" bị cụt (2 bản). Sửa: "联系人".
9. "租金: $2,000 USD / month (5000万 ₫ VND / month)" (b0669 v3, cả bản chép): dòng giá không dịch month và nhiều dòng giữ tiếng Anh.
10. "黄金临街面" hơi cứng; "临街/主街面" tự nhiên hơn.
### ru
1. "КЙЕТ ЛЕ ДО" (ba1330 v2): phiên âm "kiệt" sai, vô nghĩa. Sửa: "ПЕРЕУЛОК ЛЕ ДО" (bản v3 đúng).
2. "ЗДАЧА В АРЕНДУ ДОМ" (f479 v2) sai ngữ pháp; "ЗДАЮ В АРЕНДУ" (v3) ngôi thứ nhất. Sửa: "СДАЁТСЯ ДОМ" (v1).
3. "залог 2 платёж 2" (f479 v2/v3): rối. Sửa: "залог 2 месяца, оплата за 2 месяца вперёд".
4. "Интерьер: Полная красивая мебель": dịch từng chữ. Sửa: "Полностью меблирован, красивый ремонт".
5. "5 спален – есть Master": "Master" còn Latin 3 bản. Sửa: "есть мастер-спальня" (v3 đúng).
6. "Фан Хуй Чу / Чонг Нгуен" vs "Phan Huy Chu": lẫn kiểu phiên âm cyrillic và Latin, thậm chí cùng một câu có cả hai (f479 v2); "Фан Хуй Чу" và "Фан Хуй Чю" lệch nhau giữa lần.
7. "ПРАЙМ-ФРОНТАЖ 4-СПАЛЬНЫЙ ДОМ" (b0669 v2): calque. Sửa: "ДОМ С 4 СПАЛЬНЯМИ НА ГЛАВНОЙ УЛИЦЕ".
8. "всего 20m" / "20м" lẫn m Latin và м Cyrillic.
9. "☎️ LH/ (Чонг Нгуен)": "LH/" còn nguyên (4 bản). Sửa: "Контакт".
10. "квартал Hoa Xuan, округ Cam Le": quận/phường dịch lệch nhau giữa lần (район/округ).
Đã biết, không tính: ru động từ giống đực on_time/late, ko pushy_deposit, zh helpful, ko "집 보기", zh "表现".

## Kết luận cho điều phối
- Máy qua được cổng giá/số/SĐT nhưng để lọt: rò lời nhắc ("우리 말로"), đánh số dòng (zh), "LH/" và "kiệt" chưa dịch (~10/63 bản), phiên âm sai (ru). Tần suất lỗi nặng (1-2) khoảng 2/63 bản: ĐÃ ĐẾM, nhưng mẫu chỉ 5 căn nên THIẾU BẰNG CHỨNG về tỷ lệ thật.
- Độ lệch giữa các lần chạy lớn (cùng căn 3-5 phiên bản khác nhau, có bản đúng, bản sai): chọn thử lại + bộ kiểm "tiền tố số / cụm lạ / LH/" rẻ hơn sửa lời nhắc.
- CHƯA KIỂM: người bản ngữ ko/zh/ru đọc; không thay đổi code repo.
