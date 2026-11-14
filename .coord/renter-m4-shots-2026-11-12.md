# M4 chụp 390px mini app khách (màn hỏi sau xem = s11) so mẫu — 12/11/2026
Chụp bằng 1 lệnh pytest (7 test đạt, 1 hỏng do khung), cây worktree distracted-jang-579fc4 (636a4928), DB/TEMP ở C:\tmp\m4db. Khung chụp: C:\tmp\m4\test_m4_shots.py (ngoài repo). Ảnh: C:\tmp\m4shots\ (kèm .json số đo).
Mẫu so: UI\mock-renter-2026-11-08\shots\s11-debrief-A-light-ok*.png (s11 chỉ có một hướng A; không có B).

ĐÃ CHỤP: s11-ask-light/dark, s11-optional-light/dark, s11-t1-light, s11-missed-light, s11-empty-light.
KHÔNG CHỤP ĐƯỢC: error (khung mở hai phone trong một test -> Playwright sync lồng nhau); loading, expired, done; sáng/tối của t1/missed; ảnh thật của căn (thế giới thử không có ảnh -> khung ảnh xám).

KẾT QUẢ (so mắt, ĐÃ XÁC MINH trên ảnh):
- Câu hỏi chính trả lời được trong khung đầu (4 nút Ưng/Không ưng/Có thể chốt/Không xem được kết thúc y~660 < 844): ĐẠT. Không cuộn ngang (scrollW=390). Nền sáng/tối đổi đúng.
- Chip "Có thể chốt" ở T1: CÓ (màu ngọc), không còn thiếu như ghi chú cũ.
- Chip phòng + chip môi giới trong thẻ: CÓ ("2 PN · 68 m²", "Linh Trần" có icon người; mẫu không có icon người, chữ "Môi giới Kevin Do").
LỆCH MẪU:
1. Khoảng cách giữa thẻ căn và dòng câu hỏi: mẫu ~28px thoáng, app ~8-16px, chữ câu hỏi gần như dính đáy thẻ (rõ ở T1 và missed). ĐÃ XÁC MINH.
2. Khoảng cách từ dòng "Căn 1 trên N" tới thẻ: mẫu thẻ bắt đầu y=56, app y=44 (chặt hơn 12px). ĐÃ XÁC MINH.
3. Thẻ căn mẫu có bóng đổ nhẹ, app viền mảnh không bóng rõ. ĐÃ XÁC MINH (mức nhỏ, nhìn mắt).
4. Bước optional: mẫu "Đã ghi: Ưng" in đậm + dòng phụ xám nhỏ bên dưới; app một khối chữ xám nhạt cùng cỡ, không đậm. App thêm ô ghi chú ngay trong khung đầu (mẫu không có, mẫu dùng nút "Gõ ghi chú"); app chỉ một nút Xong (vì chỉ 1 căn), mẫu hai nút (Gõ ghi chú / Căn tiếp) — khác theo số căn, chưa chụp ca 2 căn nên THIẾU BẰNG CHỨNG.
5. T1: icon "Chưa, còn nghĩ" của app màu xanh dương, mẫu màu xám trung tính (d-ic mặc định). App có nút Xong đáy ở T1, mẫu T1 không có nút đáy. ĐÃ XÁC MINH.
6. Ask: app có thêm khối "Căn tiếp ›" + dòng "Căn hộ 2PN Sơn Trà / Trả lời ngay" dưới câu gợi ý; mẫu không có. ĐÃ XÁC MINH (có thể chủ ý, chưa kiểm spec).
7. Tiêu đề căn trong thẻ app là tên toà ("The Monarchy") thay vì "Căn hộ 2PN · khu" như mẫu: THIẾU BẰNG CHỨNG là lỗi (có thể do dữ liệu thử).
8. Giá: app "11 triệu" (ngôn ngữ vi), mẫu "12.5M" (en): do ngôn ngữ, không phải lệch.
CHƯA KIỂM: hex ngoài tokens (không quét trong lượt này; test renterui6 đã có phép kiểm riêng), phông giá Space Grotesk (đã ghi nhận trong .json nhưng không đọc kỹ), 4 trạng thái đầy đủ.
