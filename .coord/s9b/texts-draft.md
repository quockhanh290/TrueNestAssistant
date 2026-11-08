# S9b — bản nháp câu chữ bot khách thuê (en trước, vi sau), 08/11/2026

Theo các quyết định Đ3, Đ4, Đ5, Đ6, Đ7 trong project-s9b-4-4c-decisions-07-11 (không hỏi giá; nhắc +24 giờ và +3 ngày; hỏi "đã nhận nhà" theo ngày vào ở).

## T1. Ngay sau khi khách chạm "Có thể chốt" ở một căn (thay cho bước tag của căn đó)
en: "{home}: where are you with it?"
  [Paid deposit / signed] [Still negotiating] [Not yet, still thinking]
vi: "{căn}: bạn đang tới đâu rồi?"
  [Đã đặt cọc/ký] [Đang thương lượng] [Chưa, còn nghĩ]

## T2. Sau "Đã đặt cọc/ký" hoặc "Đang thương lượng": hỏi ngày vào ở
en: "When do you plan to move in?"  [This week] [Next week] [This month] [Not sure yet]
vi: "Bạn định vào ở khi nào?"  [Tuần này] [Tuần sau] [Trong tháng] [Chưa rõ]
(Một chạm, không gõ ngày. Lưu mốc gần đúng: cuối tuần này / cuối tuần sau / cuối tháng.)

## T3. Một căn "Đã đặt cọc/ký": hỏi đóng nhu cầu (Đ7, đóng thì theo luật S12)
en: "Congrats on {home}! Should we stop sending you new homes?"  [Yes, I'm done] [No, keep looking]
vi: "Chúc mừng bạn với {căn}! Mình dừng gửi căn mới cho bạn nhé?"  [Ừ, mình xong rồi] [Chưa, tìm tiếp]

## T4. Nhắc +24 giờ và +3 ngày, chỉ khi còn căn ở "Đang thương lượng" hoặc "Chưa, còn nghĩ", chỉ sau khi buổi xem đã đóng
en: "Any news on {home}?"  [Paid deposit / signed] [Still negotiating] [Dropped it]
vi: "Căn {căn} có tin gì mới chưa bạn?"  [Đã đặt cọc/ký] [Đang thương lượng] [Bỏ căn này]
(Sau lần +3 ngày thì không nhắc nữa.)

## T5. Đến ngày vào ở (Đ6, kể cả khi nhu cầu đã đóng)
en: "Have you moved into {home}?"  [Yes, moved in] [Not yet] [It fell through]
vi: "Bạn đã nhận nhà {căn} chưa?"  [Rồi, đã vào ở] [Chưa] [Không thành]

Ghi chú:
- Mọi câu trả lời lưu thêm dòng có mốc giờ, không ghi đè.
- Môi giới không thấy các câu trả lời này. Phía môi giới chỉ có tin hỏi của DEAL30.
- Câu chữ ru/zh/ko dịch từ bản en sau khi duyệt, rồi dịch ngược để soát.
