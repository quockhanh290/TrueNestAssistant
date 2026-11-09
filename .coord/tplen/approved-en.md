# Ban nhap tieng Anh 8 mau tin nhan moi gioi (TPLFIX a7eb968)
Nguon vi: D:\TrueNest\TrueNestAssistant\templates_core.py (BUILTINS). Cho trong: broker_name, client_name, bedrooms, district, price, time, date; "[tien coc]" la cho trong nhap tay.
Luat ten: vi "Em là {broker_name}, " bo khi khong co ten -> en "I'm {broker_name}, " bo thanh "I'm a rental agent in Da Nang." (code render() hien chi thay chuoi vi, can them chuoi en).

## chao
VI: Chào {client_name}! Em là {broker_name}, môi giới nhà cho thuê ở Đà Nẵng. {client_name} đang tìm căn như thế nào ạ? Cho em xin số phòng ngủ, khu vực và ngân sách khoảng bao nhiêu để em lọc căn hợp nhé.
EN: Hi {client_name}! I'm {broker_name}, a rental agent in Da Nang. What kind of place are you looking for? Could you tell me the number of bedrooms, the area and your approximate budget so I can shortlist suitable apartments?
Dich nguoc: Chào {client_name}! Tôi là {broker_name}, môi giới cho thuê ở Đà Nẵng. Bạn đang tìm căn kiểu gì? Bạn cho tôi biết số phòng ngủ, khu vực và ngân sách khoảng bao nhiêu để tôi chọn các căn phù hợp nhé?
Lech: khong dang ke. "lọc" -> "shortlist" (nhe hon, chap nhan). Khi khong ten: "I'm a rental agent in Da Nang."

## baogia
VI: Dạ căn {bedrooms} ở {district} giá {price}/tháng ạ. {client_name} muốn đi xem lúc nào để em hẹn chủ nhà ạ?
EN: The {bedrooms} apartment in {district} is {price}/month. When would you like to view it, {client_name}? I'll arrange it with the landlord.
Dich nguoc: Căn {bedrooms} ở {district} giá {price}/tháng. {client_name} muốn đi xem lúc nào? Tôi sẽ hẹn với chủ nhà.
Lech: nhe. Vi hoi "de em hen chu nha" (muc dich), en tach thanh cau khang dinh "I'll arrange" - nghia tuong duong. "apartment" la them loai nha (vi noi "can"); chap nhan.

## hen
VI: Dạ em dẫn {client_name} đi xem căn ở {district} vào {time} ngày {date} được không ạ? Nếu giờ này chưa tiện, {client_name} cho em xin giờ khác nhé.
EN: Would {time} on {date} work for me to show you the apartment in {district}, {client_name}? If that time isn't convenient, please let me know another time.
Dich nguoc: {time} ngày {date} có được không để tôi dẫn {client_name} đi xem căn ở {district}? Nếu giờ này không tiện, xin cho tôi biết giờ khác.
Lech: khong. (Cach noi "Would ... work for me to show you" hoi cung; goi y "Could I show you the apartment in {district} at {time} on {date}? If that time isn't convenient, please let me know another time." - dung ban nay.)
EN (chot): Could I show you the apartment in {district} at {time} on {date}, {client_name}? If that time isn't convenient, please let me know another time.

## thuongluong
VI: Dạ giá chủ nhà đang đưa ra là {price}/tháng ạ. Em sẽ trao đổi lại với chủ để xin mức tốt hơn cho {client_name}, có kết quả em báo ngay nhé.
EN: The landlord's current price is {price}/month. I'll talk to the landlord to try for a better rate for you, {client_name}, and let you know as soon as I hear back.
Dich nguoc: Giá hiện tại của chủ nhà là {price}/tháng. Tôi sẽ trao đổi với chủ nhà để cố xin mức tốt hơn cho {client_name} và báo ngay khi có phản hồi.
Lech: nhe. "xin mức tốt hơn" -> "try for a better rate" (them sac thai "co gang", khong hua chac - hop ly). "co ket qua" -> "hear back" (phan hoi); chap nhan.

## sauxem
VI: Dạ {client_name} thấy căn {bedrooms} ở {district} hôm trước thế nào ạ? Nếu chưa ưng điểm nào, {client_name} nói em biết để em tìm căn sát hơn nhé.
EN: How did you find the {bedrooms} apartment in {district} you viewed the other day, {client_name}? If anything wasn't quite right, let me know and I'll look for something closer to what you want.
Dich nguoc: Bạn thấy căn {bedrooms} ở {district} đã xem hôm trước thế nào, {client_name}? Nếu có điểm nào chưa ổn, hãy cho tôi biết, tôi sẽ tìm căn sát với mong muốn của bạn hơn.
Lech: khong. "chua ung diem nao" ~ "anything wasn't quite right" tuong duong.

## chot
VI: Dạ để giữ căn {bedrooms} ở {district} giá {price}/tháng, {client_name} đặt cọc [tiền cọc] và cho em xin ngày dọn vào dự kiến ạ. Hôm ký hợp đồng {client_name} mang theo CCCD/hộ chiếu giúp em nhé.
EN: To hold the {bedrooms} apartment in {district} at {price}/month, please pay a deposit of [deposit amount] and tell me your expected move-in date, {client_name}. On the day we sign the contract, please bring your ID card or passport.
Dich nguoc: Để giữ căn {bedrooms} ở {district} giá {price}/tháng, {client_name} vui lòng đặt cọc [số tiền cọc] và cho tôi biết ngày dọn vào dự kiến. Hôm ký hợp đồng, vui lòng mang theo CCCD hoặc hộ chiếu.
Lech: (1) cho trong "[tiền cọc]" doi thanh "[deposit amount]" - code blanks() chi bat [..] nen van chay, nhung can xac nhan ten cho trong dich theo ngon ngu; (2) CCCD (can cuoc cong dan) -> "ID card": dung nghia cho khach nuoc ngoai nhung nguoi nuoc ngoai khong co CCCD; giu "ID card or passport" va hoi Khanh co muon doi thanh "passport or residence card" khong. Muc (2) la cau hoi cho chu du an, khong phai loi dich.

## dathue
VI: Dạ căn {bedrooms} ở {district} vừa có người thuê rồi ạ, em xin lỗi {client_name}. Em đang có vài căn tương tự, em gửi {client_name} xem thử nhé?
EN: I'm sorry {client_name}, the {bedrooms} apartment in {district} has just been rented. I have a few similar ones - shall I send them over for you to look at?
Dich nguoc: Tôi xin lỗi {client_name}, căn {bedrooms} ở {district} vừa có người thuê. Tôi có vài căn tương tự - tôi gửi cho bạn xem nhé?
Lech: khong.

## imlang
VI: Dạ em chào {client_name}, {client_name} còn đang tìm căn không ạ? Nếu nhu cầu có thay đổi (khu vực, ngân sách, ngày dọn vào), {client_name} nhắn em để em lọc lại căn mới nhé.
EN: Hi {client_name}, are you still looking for a place? If your needs have changed (area, budget, move-in date), message me and I'll find you new options.
Dich nguoc: Chào {client_name}, bạn còn đang tìm căn không? Nếu nhu cầu thay đổi (khu vực, ngân sách, ngày dọn vào), hãy nhắn cho tôi, tôi sẽ tìm các lựa chọn mới cho bạn.
Lech: nhe. "lọc lại căn mới" -> "find new options" (mat y "loc lai"; chap nhan, hoac "filter new listings again" kho doc).

## Chủ dự án duyệt 08/11 (popup)
- Duyệt cả 8 bản EN ở trên; mẫu `hen` dùng dòng "EN (chot)".
- "căn" trong bản en theo loại nhà đã lưu của căn: apartment / house / villa / studio / room; không rõ → "place".
- Mẫu `chot`: "please bring your passport" (bỏ "ID card or").
- Chỗ điền phải theo ngôn ngữ mẫu: {bedrooms} "2-bedroom"/"studio", giá dạng en, chỗ trống "[price]" "[deposit amount]"..., quận bỏ dấu (luật bài đăng ngoại ngữ 30/10).
