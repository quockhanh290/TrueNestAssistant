# Rà soát trải nghiệm bot môi giới — 24/10/2026

Người viết: phiên rà soát (chỉ đọc). Mã nguồn: main `f646ef8`.
Cách làm: chạy thật các hàm xử lý của bot trong máy, với Telegram giả và một cơ sở dữ liệu tạm,
đóng vai một môi giới ở Đà Nẵng có khoảng 15 căn và 10 khách. Không mở Telegram thật, không chạm
cơ sở dữ liệu thật. Kho bài RentInDanang chỉ mở ở chế độ đọc.

Nhãn dùng trong tài liệu:
- **đã xác minh**: chạy ra đúng màn đó, đếm được số dòng, số nút, số lần chạm;
- **nghi ngờ có căn cứ**: đọc mã hoặc đo trên dữ liệu gần giống, chưa thấy trên máy thật;
- **chưa kiểm**: không đo được trong lượt này.

Loại vấn đề:
- **lỗi hiện tại**: mã đang chạy khác với điều đã quyết hoặc khác với chính chữ trên màn;
- **do quyết định**: mã đúng theo một quyết định của chủ dự án, nhưng quyết định đó gây vướng (ghi rõ quyết định);
- **đã có lượt**: việc đã nằm trong một lượt đang chạy (WARDFORM, READERFIX / READER-EN / READER-EN2,
  CLIENTBR-WEB, PRONOUN, FURN-UI).

Mỗi mục bên dưới đứng riêng, chủ dự án có thể chọn từng mục. Bằng chứng (tệp:dòng) nằm ở chú thích cuối mỗi mục.

---

## 0. Tóm tắt một màn hình

Bot hiện giống **một người báo việc** hơn là một trợ lý:
1. Mỗi ngày bot tự gửi **3 tin** (sáng, trưa, tối), ngày có lịch xem là **6 tin**. Phần lớn là cùng một
   danh sách việc lặp lại, và phần lớn dòng trong đó **không có nút để làm ngay**.
2. Nhắc "căn thiếu thông tin" chỉ là một dòng **"9 căn thiếu thông tin"**. Bấm vào thì bot hỏi một câu
   mà **không nói là căn nào**. Sửa xong một căn, bot không chuyển sang căn kế tiếp. Muốn sửa hết 9 căn
   thì phải đi lại từ menu **9 vòng**.
3. Dán một bài đăng Facebook bình thường để nhập căn: trên 3.000 bài thật, **99%** sẽ bị bot đẩy sang
   form mini app, vì bài thiếu từ 3 nhóm câu hỏi trở lên (gần như bài nào cũng thiếu cọc và thuê tối thiểu).
4. Có những chỗ chạm là **mất dữ liệu**. Ví dụ: vừa bấm "Xem ảnh" rồi dán bài mới, bot không nhận bài
   mà hỏi "gửi số thứ tự ảnh cần xoá"; gõ tiếp "2" là **xoá mất ảnh số 2**.
5. Nhiều nút **không trả lời**, nên vòng quay chờ cứ quay mãi. Có những màn chỉ bằng chữ một nút
   **không tồn tại** ("Bấm ✍️ Viết bài đăng", "Bấm 📝 Gửi tin mới").
6. Danh sách căn và màn sửa căn **vượt xa giới hạn 6 nút / tin** đã quyết ngày 18/10 (13 nút, 20 nút).
   Các căn cùng toà, cùng giá hiện ra **giống hệt nhau** ở mọi danh sách.

---

## 1. Mục chính: nhắc "căn thiếu thông tin"

### 1.1 Tái hiện
Dữ liệu dựng: 15 căn của một môi giới, đủ ảnh. Trong đó có 4 căn cùng toà The Monarchy (3 căn cùng giá 12tr),
2 căn Hiyori cùng giá 15tr, 2 căn Sun Cosmo cùng giá 11tr, 2 căn không có tên toà ở Sơn Trà cùng giá 8tr,
2 căn không có tên toà ở Ngũ Hành Sơn cùng giá 9tr. 9 căn thiếu ít nhất một trường bắt buộc
(cọc, thuê tối thiểu, thú cưng, nội thất hoặc ngày trống).

**Môi giới thấy gì** (đã xác minh):
- Ở /start, /menu và tin sáng, việc này chỉ là **một dòng**: `9 căn thiếu thông tin`. Dòng phụ bên dưới để trống.
- Menu có thêm một nút cùng chữ. Bấm vào thì bot mở **trường thiếu đầu tiên của căn thiếu đầu tiên**.
  Dòng đầu của màn trống, rồi tới câu `Anh muốn đổi số tháng cọc thành bao nhiêu?`. Không có tên toà,
  không có giá, không có ảnh: môi giới **không biết đang sửa căn nào**.
- Trả lời xong, bot hiện chi tiết đầy đủ của căn đó (**15 dòng, 10 nút**). Bot không nói "còn 8 căn",
  cũng không đưa sang căn kế. Muốn sửa căn thứ hai thì phải gõ /menu lại, lúc này menu ghi `8 căn thiếu thông tin`.
- Sửa hết 9 căn, mỗi căn thiếu một trường: **9 × (mở menu + 1 chạm + 1 câu trả lời) = 27 thao tác**,
  và mỗi vòng có thêm một màn chi tiết 15 dòng. Căn thiếu 2 trường thì bot chỉ hỏi trường đầu.
- Trong tin sáng, dòng "9 căn thiếu thông tin" **không có nút nào**.

### 1.2 Mỗi dòng nhận diện được gì
| Chỗ hiện | Dòng nhận diện căn | Phân biệt được 3 căn Monarchy 12tr? |
|---|---|---|
| Menu / Hôm nay / tin sáng | Chỉ con số "9 căn" | Không: không có căn nào được nêu tên |
| Câu hỏi sau khi bấm | Không có gì (dòng đầu trống) | Không |
| Danh sách căn, /edit, màn căn cũ | `2PN The Monarchy, 12tr` (không có toà thì `2PN Sơn Trà, 8tr`), kèm số ngày | Không: 3 dòng giống hệt |
| Chi tiết căn | Đủ thông tin nhưng không có số căn hay tầng nếu bài không ghi; ảnh phải bấm "Xem ảnh" | Chỉ khi đã mở từng căn |

### 1.3 Bao lâu hiện một lần
Đọc mã bộ nhắc (nghi ngờ có căn cứ, đã chạy thử một ngày giả lập):
- Bộ nhắc chạy **5 phút một lần**. Nó không gửi tin riêng cho căn thiếu thông tin: dòng này nằm trong
  **tin sáng mỗi ngày** và trong phần **Hôm nay** của mỗi lần mở /start hoặc /menu.
- Hai bộ nhắc riêng cho căn (báo căn tụt điểm, quét căn cũ) **có trong mã nhưng không nơi nào gọi**.
  Vậy nên ngoài một dòng chung, căn thiếu thông tin **không bao giờ được nhắc kèm tên căn**.
- Căn đã quá 14 ngày chưa cập nhật lại nhắc ở chỗ khác ("Xử lý tin cũ", "Cập nhật giá"; xem 2.3).
  Một căn vừa thiếu thông tin vừa cũ sẽ bị **nhắc hai lần, bằng hai câu khác nhau, ở hai chỗ**.

### 1.4 Môi giới cần thấy gì (đề xuất trải nghiệm)
Bấm "Căn thiếu thông tin" → một tin liệt kê từng căn, mỗi căn một dòng có đủ thứ để nhận ra ngay:
- **toà + số căn/tầng** (nếu có), không có toà thì ghi đường hoặc phường;
- **giá**, **diện tích**, **số ngày từ lúc thêm**;
- **trường còn thiếu** ("thiếu cọc, thuê tối thiểu");
- **ảnh bìa**, nếu Telegram cho phép (ảnh đại diện trong tin chọn, hoặc gửi album nhỏ).

Mỗi dòng có **một nút** mở thẳng câu hỏi của trường thiếu. Câu hỏi phải nhắc lại tên căn. Trả lời xong,
bot **tự chuyển sang trường hoặc căn kế** ("Còn 7 căn — tiếp?"), không trả về chi tiết 15 dòng.
Mục tiêu: **tối đa 2 chạm** từ menu tới câu hỏi của một căn cụ thể, và không phải quay lại menu giữa các căn.

**Cổng kiểm**:
- (a) Với 9 căn dựng như trên, gồm 3 căn cùng toà cùng giá: từ menu tới câu hỏi của căn thứ k là ≤ 2 chạm, với mọi k.
- (b) Câu hỏi có tên toà và giá của căn.
- (c) Sửa xong 9 căn, mỗi căn thiếu 1 trường: tổng số thao tác ≤ 9 câu trả lời + 2 chạm.
- (d) Không có hai dòng nào trong danh sách giống hệt nhau khi hai căn khác số căn hoặc khác diện tích.
- (e) Tin sáng có nút cho dòng này.

Loại: **lỗi hiện tại** (luật "≤ 2 chạm" và "danh sách làm được việc" là chuẩn đã có). Ảnh bìa là lựa chọn,
xem câu hỏi Q1.

*Bằng chứng: db/today.py:107 (mục missing_info, nhãn "N căn thiếu thông tin", đích là trường đầu của căn đầu);
feat_menu.py (nút missing_info); feat_listings.py:401-410; feat_reminders.reminder_tick gọi mỗi 5 phút ở bot.py:113;
feat_notify.notify_quality_drop và sweep_stale_listings không có nơi gọi. Kịch bản: C:\tmp\botux_s6.out, botux_s7.out.*

---

## 2. Tin bot tự gửi mỗi ngày

Môi giới dựng: 15 căn, 10 khách (2 khách gấp), một lịch xem chiều nay lúc 15:00, một lịch xem hôm qua chưa có phản hồi.
Chạy bộ nhắc 5 phút một lần, từ 07:00 tới 23:55 giờ Việt Nam. Đã xác minh.

| Giờ | Tin | Dòng | Nút |
|---|---|---|---|
| 08:00 | Hỏi phản hồi lịch xem hôm qua | — | có |
| 08:00 | Tin sáng | 18 | 6 |
| 12:00 | Tin trưa | ~6 | 1 (chỉ "Tắt") |
| 13:55 | Nhắc trước lịch xem | — | có |
| 17:00 | Hỏi phản hồi lịch xem hôm nay | — | có |
| 21:00 | Tin tối | 16 | có |

- Ngày có lịch xem: **6 tin**. Ngày không có lịch xem: **3 tin** (sáng, trưa, tối).
- **Sáng ngày thứ hai: 28 dòng, 740 ký tự**, dài hơn một màn điện thoại, vì có thêm phần "Việc để lại từ hôm qua".

### 2.1 Tin sáng: 10 dòng khách, chỉ 3 nút
**Thấy gì**:
- 10 dòng gần giống hệt nhau, dạng `Khách mới … chưa được gửi tin`, nhưng chỉ có **3 nút** "Gửi …". 7 khách còn lại không làm gì được từ tin này.
- Hàng nút gồm: Xử lý tin cũ · Gửi ×3 · Tắt nhắc follow-up · Dashboard.
- Dòng "9 căn thiếu thông tin" không có nút.

Nhãn: đã xác minh. Tần suất: mỗi sáng. Loại: **lỗi hiện tại**, một phần **do quyết định**: giới hạn
≤ 6 nút/tin (18/10) cộng với việc gộp 3 tin sáng làm một (18/10). Hai quyết định cùng đúng, nhưng
gộp mà vẫn liệt kê đủ 10 khách thì 7 dòng thành "danh sách không làm được".

**Nên thấy**: chỉ liệt kê đúng số việc có nút. Phần còn lại gom thành một dòng có nút
("+7 khách chưa gửi căn → mở danh sách"), mở ra danh sách có phân trang.
**Cổng**: mọi dòng việc trong tin sáng hoặc có nút riêng, hoặc thuộc một dòng gom có nút; tin ≤ 6 nút; tin ≤ 15 dòng.

### 2.2 Tin trưa và tin tối lặp lại tin sáng
**Thấy gì**:
- Tin trưa: `Đăng 0 tin mới`, `10 khách cần gọi`. Nút duy nhất là "Tắt".
- Tin tối liệt kê "Chưa xong", gồm cùng 8 việc của buổi sáng. Sáng hôm sau 8 việc này lại hiện thêm lần nữa dưới "Việc để lại từ hôm qua".
- Một việc không làm sẽ được nhắc **3 lần/ngày và kéo sang ngày sau**, không bao giờ tự tắt.

Nhãn: đã xác minh. Loại: **do quyết định** "nhắc việc" ngày 17/10 (giữ 3 bản tin, 3 công tắc). Quyết định
18/10 chỉ gộp các tin buổi sáng. Bằng chứng gây phiền: với 15 căn và 10 khách, tuần đầu là
**21 tin tự gửi/tuần**, và tin tối không chứa việc nào mới so với buổi sáng.

**Nên thấy**:
- Tin trưa chỉ gửi khi có việc mới phát sinh sau buổi sáng. Nếu không có, không gửi.
- Một việc đã nhắc 2 lần mà không ai làm thì hạ xuống một dòng gom, không liệt kê lại.

**Cổng**: một ngày không có sự kiện mới sau 08:00 thì chỉ có 1 tin tự gửi. Một việc không hiện ở quá 2 tin liên tiếp. Xem Q2.

### 2.3 "Cập nhật giá" ba lần giống hệt nhau
**Thấy gì**:
- Tin tối có `Cập nhật giá: 2PN The Monarchy 12tr` **ba dòng giống hệt**, vì có 3 căn cùng toà cùng giá.
- Việc này thực chất là hỏi "căn còn trống không", không phải đổi giá.
- Bấm "Làm luôn" thì chữ bị lặp: `💬 Feedback: Feedback …`, `💰 Cập nhật giá: Cập nhật giá: 2PN The Monarchy`.

Nhãn: đã xác minh. Loại: lỗi hiện tại.
**Nên thấy**: gọi đúng tên việc ("Xác nhận còn trống"); mỗi dòng nhận ra được căn (như 1.4); tiền tố không lặp.
**Cổng**: với 3 căn cùng toà cùng giá, ba dòng khác nhau; không chuỗi nào chứa cùng một tiền tố hai lần.

### 2.4 Màn "Xử lý tin cũ"
**Thấy gì**:
- Mỗi màn chỉ một căn ("1/8"), nhận diện bằng `2PN The Monarchy, 12tr — 30 ngày chưa update`.
- Nút là `1 ✅ | 1 ❌ | 1 ❓`: con số "1" không giải thích được.
- 8 căn cần 8 màn.

Nhãn: đã xác minh. Loại: lỗi hiện tại.
**Nên thấy**: một tin liệt kê các căn cũ, mỗi dòng có hai nút chữ rõ ("Còn trống" / "Đã cho thuê"); không có số vô nghĩa.
**Cổng**: 8 căn cũ xử lý được trong ≤ 8 chạm, không cần mở màn mới cho mỗi căn; nhãn nút có chữ.

*Bằng chứng: feat_remind_digests.py (sáng/trưa/tối), feat_remind_backlog.py, feat_remind_viewings.py,
remindlog.active_broker_ids (chỉ môi giới hoạt động trong 30 ngày). Kịch bản: C:\tmp\botux_s6.out.*

---

## 3. Nhập căn

### 3.1 Dán bài Facebook gần như luôn bị đẩy sang mini app
**Thấy gì** (đã xác minh trên một bài):
- Dán bài thiếu thuê tối thiểu, cọc, thú cưng → bấm "✅ Đúng rồi, lưu tin".
- Bot trả `em lưu nháp rồi nhé` kèm nút "Mở form bổ sung", tức là môi giới **phải rời bot**.

**Đo trên kho** (nghi ngờ có căn cứ):
- Lấy ngẫu nhiên 3.000 bài RentInDanang (không trùng), đọc bằng đúng bộ đọc của bot.
- Trường hay thiếu nhất: thuê tối thiểu 99%, cọc 99%, nội thất 88%, thú cưng 86%, phòng tắm 80%, ngày trống 70%.
- Áp đúng luật xếp câu hỏi của bot (mỗi tin ≤ 6 nút, tối đa 2 tin hỏi): **2.978/3.000 bài = 99%** bị đẩy sang mini app.
- Lý do bằng số: cọc, thuê tối thiểu, thú cưng mỗi trường cần 4 nút. 4 + 4 > 6 nên ba trường này cần 3 tin, vượt quá 2.
  Vì vậy chỉ cần thiếu cọc + thuê tối thiểu + một trường 4 nút bất kỳ là bot chuyển sang mini app.

Lưu ý: đây là bài trên nhóm Facebook, không phải bài môi giới tự gõ. Bài môi giới tự gõ có thể đủ hơn,
nhưng chưa có số đo.

Loại: **do quyết định** "Thiếu nhiều → mini app" (20/10, ngưỡng hơn 2 tin hỏi) cộng với luật 6 nút/tin (18/10).
Quyết định đúng ý, nhưng với cách xếp nút hiện nay thì "thiếu nhiều" xảy ra **gần như mọi lần**.

**Nên thấy**: bài thiếu 3–4 trường nhỏ vẫn hoàn tất trong bot. Ví dụ một tin gộp cọc + thuê tối thiểu
(nút "1 cọc · 6 tháng", "2 cọc · 12 tháng", "Khác"), hoặc giá trị hay gặp làm mặc định để môi giới xác nhận một chạm.
**Cổng**: trên cùng 3.000 bài, tỉ lệ bị đẩy sang mini app ≤ X% (chủ dự án đặt), mỗi tin hỏi vẫn ≤ 6 nút. Xem Q3.

*Bằng chứng: feat_intake.py:1531-1580 (_ask_missing, xếp hai tin ≤ 6 nút, quá MAX_MISSING_QUESTIONS thì mở form);
db/listing_rules.py:41-45 (12 trường bắt buộc); config.py:26; kịch bản C:\tmp\botux_rid.py.*

### 3.2 Bấm "Xem ảnh" rồi dán bài mới → bài bị nuốt, gõ số thì mất ảnh
**Thấy gì**:
- Mở chi tiết căn → "Xem ảnh" → dán một bài mới.
- Bot không nhận bài mà trả `Anh gửi số từ 1 đến 3 giúp em nhé (vd: 1, 3), hoặc gõ "bỏ qua"` (môi giới xưng chị).
- Gõ "2" là bot **xoá ảnh số 2** ("còn 2 ảnh"), không hỏi lại.

Nhãn: đã xác minh. Tần suất: mỗi lần xem ảnh mà không gõ "bỏ qua". Mức: **cao**, vì mất dữ liệu và trái luật
"thao tác không hoàn tác được thì hỏi lại". Loại: lỗi hiện tại.
**Nên thấy**: xem ảnh không tự mở chế độ xoá. Xoá là một nút riêng ("Xoá ảnh"), có hỏi lại. Bài dán sau
khi xem ảnh được nhận như bài mới.
**Cổng**: chuỗi Xem ảnh → dán bài → bài vào luồng nhập căn và số ảnh không đổi; xoá ảnh luôn qua một bước xác nhận.

*Bằng chứng: feat_listings.py:684; C:\tmp\botux_s8.out S8.1–S8.2.*

### 3.3 Nhập từng bước: 19 câu, mở đầu bằng 418 ký tự lời khuyên
**Thấy gì**:
- "Nhập từ đầu (em hỏi từng bước)" mở một tin "Mẹo tăng điểm tin" dài 7 dòng (418 ký tự) có chữ "lead",
  rồi tới chuỗi `(1/19)`: **19 câu hỏi**.
- Câu "Loại hình" có 9 nút (quá 6).
- Gõ sai giá thì bot lặp `Em chưa hiểu giá…` mà không có nút thoát.

Nhãn: đã xác minh. Loại: lỗi hiện tại (số nút); số câu là do thiết kế.
**Nên thấy**: chỉ hỏi 12 trường bắt buộc, phần còn lại để tuỳ chọn. Lời khuyên thu gọn còn một dòng. Mỗi câu ≤ 6 nút, kèm "Huỷ".
**Cổng**: nhập từng bước đủ 12 trường bắt buộc trong ≤ 12 câu; mọi câu có đường thoát; mọi tin ≤ 6 nút.

*Bằng chứng: feat_intake.py:2537; C:\tmp\botux_s8.out S8.9–S8.10.*

### 3.4 Dán bài đủ thông tin: 6 tin và thêm một câu hỏi không cần thiết
**Thấy gì** (dán bài đủ, 3 ảnh):
- Bot gửi **6 tin**, môi giới chạm 3 lần cộng "Xong".
- Sau 5 giây chờ ảnh, bot luôn hỏi `Anh gửi đủ chưa ạ?`.
- "Đã lưu" được nói hai lần.
- Tóm tắt trước khi lưu **không hiện cọc và thuê tối thiểu** dù bot đã đọc đúng.
- Chữ nói "ít nhất 1 ảnh" nhưng chi tiết căn đòi "Ảnh (tối thiểu 3)".
- Khi gửi album 4 ảnh, tin đầu nói `Nhận 1 ảnh!`.

Nhãn: đã xác minh. Loại: lỗi hiện tại.
**Nên thấy**: một tin tóm tắt đủ 12 trường, một nút lưu, một tin "Đã lưu"; không có câu "đủ chưa" khi ảnh đến
cùng một album; số ảnh tối thiểu ghi giống nhau ở mọi chỗ.
**Cổng**: dán bài đủ + album 3 ảnh → ≤ 3 tin của bot, ≤ 2 chạm; tóm tắt có cọc và thuê tối thiểu; chỉ có một số ảnh tối thiểu trong mọi câu.

*Bằng chứng: feat_intake.py (luồng _buffers / _flush_after / buf:done); C:\tmp\botux_s1.out, botux_s8.out S8.3.*

### 3.5 Địa chỉ đọc nhầm
Bài "1PN Ngũ Hành Sơn" ra địa chỉ `Ngũ Hành Sơn, Ngũ Hành Sơn, căn 1PN`: chữ 1PN bị đọc thành số căn.
Nhãn: đã xác minh. Loại: **đã có lượt** (READERFIX). Cổng: "1PN", "2PN", "studio" không bao giờ thành số căn.

### 3.6 Bài không có ảnh: được giữ lại nhưng bị quên
Bot giữ bài 3 ngày theo quyết định 21/10 và chỉ có nút "Huỷ bài này". Mở /menu sau đó thì **không thấy nhắc** bài đang chờ ảnh.
Nhãn: đã xác minh. Loại: lỗi hiện tại (quyết định nói giữ, không nói giấu).
**Nên thấy**: Hôm nay có dòng "1 bài đang chờ ảnh", bấm vào là gửi ảnh tiếp.
**Cổng**: có bài chờ ảnh thì /menu có dòng tương ứng với ≤ 1 chạm.

---

## 4. Khách và gửi căn

### 4.1 Dán thông tin khách: bỏ sót những gì đã ghi
**Thấy gì**:
- `Khách Hàn tên Kim…` thành tên "Khách Hàn Tên"; `Khách Nga 2 người…` thành "Khách Nga Người".
- Thú cưng, ngày dọn vào, thời gian thuê, "gần biển", số người: **không hiện và không lưu**, dù các ô này có
  (sửa được ở "Xem thêm") và bộ đọc phụ đã có sẵn nhưng luồng dán không gọi.
- Mini app dùng cùng hàm nên cũng thiếu như vậy.
- `tầm 500$` → ngân sách "(chưa rõ)".

Nhãn: đã xác minh. Loại:
- tên, thú cưng, ngày dọn, thời hạn: **lỗi hiện tại**;
- USD: **đã có lượt** (READER-EN);
- khu vực: WARDFORM.

**Nên thấy**: thông tin đã gõ trong bài thì hiện trong tóm tắt và được lưu, môi giới không phải nhập lại.
**Cổng**: 3 câu mẫu ở trên giữ được tên đúng ("Kim"; không có "Người"); lưu được thú cưng, ngày dọn, số tháng; bot = mini app.

*Bằng chứng: feat_clients.parse_client_freetext gọi parser.parse_query; db/client_rules.parse_client_extras không có nơi gọi ở luồng dán; webapp/api_clients_deals.py:35; C:\tmp\botux_s3b.out.*

### 4.2 Thêm khách từng bước: câu "giữ nguyên" cho khách mới
Khách mới tinh mà câu hỏi vẫn ghi `gõ 'giữ nguyên' để giữ`. Lưu xong, tin thứ hai bảo bấm "📅 Lịch xem" nhưng chỉ có nút Menu.
Nhu cầu phải gõ tay, không có chip (**đã có lượt** CLIENTBR-WEB).
Nhãn: đã xác minh. Loại: lỗi hiện tại.
Cổng: khách mới không có câu "giữ nguyên"; mọi câu "Bấm X" đi kèm nút X.

### 4.3 Gửi một căn cho khách: khoảng 9 chạm, và "Copy" không copy
**Thấy gì**:
- Đường đi: Thẻ khách → Gợi ý tin → Gửi cho khách → Xong → Tiếng Việt → Copy → (rời bot, dán vào Zalo) → Đã gửi. Tổng **~9 chạm từ menu**.
- "Copy tin nhắn" chỉ **gửi lại chữ thành một tin nữa**, môi giới vẫn phải nhấn giữ để sao chép.
- Danh sách gợi ý mỗi trang chỉ có 2 căn (có 3 căn đã phải "Xem thêm").

Nhãn: đã xác minh trong máy; nút chép thẳng của Telegram **chưa kiểm** trên máy thật.
Loại: lỗi hiện tại; số chạm của gửi nhiều căn là **do quyết định** MULTI 23/10 ("chấp nhận 5/6 chạm").
**Nên thấy**:
- Từ thẻ khách: 1 chạm ra danh sách căn hợp, 1 chạm chọn, 1 chạm "Gửi" ra tin soạn sẵn có nút chép thẳng (nếu Telegram hỗ trợ).
- Ngôn ngữ mặc định theo khách, không hỏi lại mỗi lần.

**Cổng**: một căn, khách đã có ngôn ngữ: từ thẻ khách tới tin soạn sẵn ≤ 3 chạm; nút "Sao chép" chép vào bộ nhớ máy trên iOS và Android thật.

### 4.4 Tin gửi khách xưng hô theo môi giới, không theo khách
Tin gửi khách tên "Chị Lan" do một môi giới xưng anh soạn ra: `Chào Chị Lan! … nhu cầu của anh … Anh ưng căn nào`.
Nhãn: đã xác minh. Loại: **do quyết định** (PRONOUN / REQSPECS: tin gửi khách dùng xưng hô đã chọn).
Khi tên khách đã có "chị/anh", câu chào và câu thân lệch nhau.
**Nên thấy**: nếu tên khách mở đầu bằng anh/chị thì cả tin dùng đúng cách đó.
**Cổng**: tên "Chị X" → không có "anh" ở thân tin. Xem Q5.

*Bằng chứng: db/send_rules.py:171, db/send_message.py:120; C:\tmp\botux_s5.out S5.0.*

### 4.5 Thứ tự căn khi đặt lịch xem và ghi deal
Màn chọn căn khi đặt lịch xem và khi ghi deal **xếp căn mới nhất lên đầu**, không theo mức hợp với khách.
Ví dụ: khách cần 2PN Sơn Trà dưới 12tr mà dòng đầu là căn Cẩm Lệ 6tr và căn 3PN 18tr.
Nhãn: đã xác minh. Loại: lỗi hiện tại (đã có hàm chọn căn chung từ MULTI).
**Cổng**: căn hợp nhất đứng đầu ở cả ba chỗ: gửi, lịch xem, deal.

### 4.6 Thẻ khách và gói Free
- Thẻ khách có 6 nút. Môi giới gói Pro vẫn thấy nút "📤 Gửi tin cho khách 💎", có dấu 💎 dù đã có gói.
- Gói Free bấm thì gặp màn khoá. "Gợi ý tin" thì vẫn dùng được thủ công.
- Chữ "tin" lẫn với "căn" ("Gợi ý tin", "Chọn tin để gửi").

Nhãn: đã xác minh. Loại: lỗi hiện tại.
**Cổng**: chỉ hiện 💎 khi gói hiện tại chưa có quyền; một từ ("căn") cho mọi nút nói về căn.

### 4.7 Lịch xem, deal
- "Lịch xem" trống: chỉ có nút Menu, **không có nút thêm lịch**.
- Ghi deal nằm dưới "Thêm thao tác".
- Sau khi lưu deal, bot gửi 3 tin. Tin thứ ba là yêu cầu trả "phí platform (20%)" có dòng ngân hàng/MoMo trống
  (do môi trường thử; gần đây có quyết định ẩn phí sàn trong đợt thử, chưa kiểm chế độ đợt thử).
- "Đã cho thuê" chuyển ngay, không hỏi lại, không gợi ý ghi deal.

Nhãn: đã xác minh. Loại: lỗi hiện tại; phí là **chưa kiểm** ở chế độ đợt thử.
**Cổng**: màn rỗng nào cũng có bước tiếp; đổi sang Đã cho thuê phải hỏi lại và có nút "Ghi deal".

*Bằng chứng: C:\tmp\botux_s5.out S5.7–S5.14.*

### 4.8 Liên kết môi giới
Chưa chạy hết luồng đăng yêu cầu sang môi giới khác. Ghi là **chưa kiểm**.

---

## 5. Menu và điều hướng

### 5.1 Nút không trả lời: vòng chờ quay mãi
**Thấy gì**:
- Lần đầu vào mỗi tính năng (Danh sách khách, Viết bài đăng, Hồ sơ, Liên kết, Hoa hồng, Mẫu, Lịch xem, Premium),
  bot hiện màn giới thiệu nhưng **không báo đã nhận chạm**, nên Telegram cứ quay vòng chờ.
- Nút cũ hoặc nút lạ: không có câu trả lời nào.
- Mỗi tính năng lần đầu tốn thêm 1 chạm vì màn giới thiệu.

Nhãn: đã xác minh (bộ đếm chạm không được trả lời trong kịch bản). Loại: lỗi hiện tại.
**Nên thấy**: chạm nào cũng được báo nhận. Nút đã cũ thì có một câu "Nút này đã cũ, em mở lại menu nhé" kèm nút Menu.
**Cổng**: chạy mọi nút trong mọi màn, kể cả dữ liệu nút ngẫu nhiên: số chạm không được trả lời = 0.

*Bằng chứng: bot.py:900-913 (_maybe_show_hint); bot.py:970-1469 (on_callback không có nhánh cuối).*

### 5.2 Chữ chỉ tới nút không có
- Lưu căn xong, bot ghi `Bấm ✍️ Viết bài đăng` nhưng chỉ có nút Menu. "Viết bài đăng" **không còn nút nào dẫn tới** từ menu hay chi tiết căn (chỉ có bàn phím cũ, nay không dùng).
- Danh sách căn rỗng ghi `Bấm 📝 Gửi tin mới` nhưng chỉ có Menu.

Nhãn: đã xác minh. Loại: lỗi hiện tại.
**Cổng**: mọi câu "Bấm X" trong mọi tin đều có nút X ngay trong tin đó; "Viết bài đăng" đến được trong ≤ 2 chạm.

*Bằng chứng: utils.py:46 (MENU_KB không dùng); hints.py:122.*

### 5.3 Danh sách căn và màn sửa vượt giới hạn 6 nút
| Màn | Nút | Dòng |
|---|---|---|
| Danh sách căn | 13 (9 hàng) | 15 |
| Chi tiết căn | 10 (8 hàng) | 15 |
| Sửa tin | 20 (20 hàng) | — |
| /edit | 5 căn, không phân trang: căn thứ 6 không tới được, chữ nút có xuống dòng | — |

Danh sách khách thì đúng luật (4 khách + "Xem tất cả trong app").
Nhãn: đã xác minh. Loại: lỗi hiện tại (quyết định 18/10: ≤ 6 nút/tin).
**Cổng**: mọi màn ≤ 6 nút; /edit với 6 căn tới được căn thứ 6.

### 5.4 Chi tiết căn
- Hiện `Độ đầy đủ 60.0%`.
- Gợi ý bổ sung "Chính sách pet" khi đã có "Hỏi chủ nhà".
- Thiếu cọc, thuê tối thiểu, phòng tắm, địa chỉ.
- Quyết định 19/10 (khung mẫu 03, đủ trường) chưa áp vào bot.

Nhãn: đã xác minh. Loại: lỗi hiện tại.
**Cổng**: chi tiết bot hiện đủ 12 trường bắt buộc; không gợi ý trường đã có.

### 5.5 /help cũ
58 dòng, 1.854 ký tự, còn ghi tin 8h/12h/21h, "Match liên broker", "tối đa 2 câu", /edit; xưng "anh".
Nhãn: đã xác minh. Loại: lỗi hiện tại.
**Cổng**: /help ≤ 1 màn, chỉ nói tính năng có nút.

---

## 6. Lời của bot

### 6.1 Xưng hô
- Lời chào nói "anh" trước khi môi giới chọn.
- Chọn "Chị" rồi, câu ngay sau vẫn "anh có thể bỏ qua".
- Nhiều màn vẫn "Anh…" với môi giới xưng chị: danh sách rỗng, "anh gửi ít nhất 1 ảnh", câu hỏi trường thiếu,
  "Anh muốn sửa gì", câu xoá ảnh, câu "Mẹo tăng điểm".

Nhãn: đã xác minh. Loại: **đã có lượt** PRONOUN. Cổng: quét mọi màn với môi giới "chị" → 0 chữ "anh" xưng với môi giới.

### 6.2 Từ tiếng Anh còn sót
Pet/Pets, Availability, Lead phù hợp, Auto-match, Match liên broker, Liên kết broker, platform / phí platform,
web app, Feedback, follow-up, update.
Nhãn: đã xác minh. Loại: lỗi hiện tại (quyết định từ ngữ 21/10).
**Cổng**: quét chuỗi hiển thị của bot với danh sách từ cấm → 0.

### 6.3 Giá sửa ra "9.5tr"
Sửa giá "9,5" thì bot hiện `9.5tr` (dấu chấm). Quyết định SMALLFIX hiện `14,5tr`.
Nhãn: đã xác minh. Loại: lỗi hiện tại. Cổng: mọi giá lẻ hiện bằng dấu phẩy.

---

## 7. Mười vấn đề nặng nhất (xếp theo tần suất × mức độ)

| # | Vấn đề | Con số | Nhãn | Loại |
|---|---|---|---|---|
| 1 | Dán bài Facebook bị đẩy sang mini app | 2.978/3.000 bài = 99% | nghi ngờ có căn cứ (kho FB) | do quyết định 20/10 + luật 6 nút |
| 2 | Bot tự gửi lặp việc cũ | 3 tin/ngày, 6 khi có lịch xem; 21 tin/tuần; sáng ngày 2 dài 28 dòng | đã xác minh | do quyết định 17/10 |
| 3 | Nhắc căn thiếu thông tin không nêu căn | 1 dòng chung; 27 thao tác cho 9 căn; câu hỏi không có tên căn | đã xác minh | lỗi hiện tại |
| 4 | Căn cùng toà cùng giá không phân biệt được | 3 dòng giống hệt ở danh sách, /edit, tin tối | đã xác minh | lỗi hiện tại |
| 5 | Xem ảnh rồi dán bài → bài mất, gõ số → mất ảnh | 1 ảnh mất sau 1 lần gõ | đã xác minh | lỗi hiện tại |
| 6 | Tin sáng liệt kê khách không có nút | 7/10 dòng không làm được | đã xác minh | lỗi hiện tại |
| 7 | Nút không trả lời | 8 màn giới thiệu + mọi nút cũ | đã xác minh | lỗi hiện tại |
| 8 | Màn vượt 6 nút | 13 / 10 / 20 nút; /edit mất căn thứ 6 | đã xác minh | lỗi hiện tại |
| 9 | Dán khách bỏ sót thú cưng, ngày dọn, thời hạn; tên sai | 3/3 câu mẫu | đã xác minh | lỗi hiện tại |
| 10 | Gửi một căn tốn ~9 chạm, "Copy" không chép | 9 chạm | đã xác minh (máy thật chưa kiểm) | lỗi hiện tại + do quyết định MULTI |

---

## 8. Câu hỏi cho chủ dự án

**Q1. Danh sách "căn thiếu thông tin" nhận diện căn bằng gì?**
- A. Một tin chữ, mỗi dòng: toà + số căn + giá + diện tích + trường thiếu + 1 nút. Nhẹ, ≤ 2 chạm.
- B. Như A, cộng một album ảnh bìa nhỏ (thêm 1 tin ảnh).
- C. Mở trang mini app có ảnh.

Đề xuất: **A**. Ảnh chỉ thêm khi đo được rằng môi giới vẫn nhầm.

**Q2. Tin trưa và tin tối.**
- A. Giữ như hiện nay.
- B. Chỉ gửi khi có việc mới từ sau tin trước; một việc nhắc tối đa 2 lần rồi gom.
- C. Bỏ hẳn tin trưa, giữ tin tối.

Đề xuất: **B**, vì giữ được cả 3 công tắc của quyết định 17/10.

**Q3. Ngưỡng đẩy sang mini app khi dán bài.**
- A. Giữ ngưỡng (99% bài FB sang mini app).
- B. Gộp cọc + thuê tối thiểu (và nội thất + thú cưng) thành tin hỏi gộp, vẫn ≤ 6 nút; chỉ mở form khi vẫn quá 2 tin.
- C. Nâng ngưỡng lên 3 tin.

Đề xuất: **B**, kèm cổng đo lại trên 3.000 bài.

**Q4. Nhập từng bước 19 câu.**
- A. Giữ.
- B. Chỉ 12 trường bắt buộc, phần còn lại "Thêm chi tiết".

Đề xuất: **B**.

**Q5. Tin gửi khách có tên "Chị X" mà môi giới xưng anh.**
- A. Giữ một xưng hô chung.
- B. Tên khách có anh/chị thì dùng theo tên.

Đề xuất: **B**.

**Q6. Xem ảnh và xoá ảnh.**
- A. Xoá ảnh là nút riêng, có hỏi lại.
- B. Giữ gõ số nhưng hỏi lại trước khi xoá.

Đề xuất: **A**. Nên làm ngay vì đây là mục mất dữ liệu.

---

## 9. Chưa kiểm được
- Hiển thị thật trên Telegram iOS/Android/Desktop (độ dài màn, xuống dòng chữ nút, nút chép thẳng).
- Chế độ đợt thử (gói, phí sàn) chưa bật trong kịch bản.
- Số liệu trên cơ sở dữ liệu thật (bao nhiêu căn đang thiếu thông tin, bao nhiêu khách): không mở.
- Luồng liên kết môi giới đầy đủ, tìm bằng lời ở gói Pro, mẫu tin nhắn, /contacts.
- Tỉ lệ bị đẩy sang mini app với bài **môi giới tự gõ** (mới đo trên bài nhóm Facebook).

Kịch bản và đầu ra: C:\tmp\botux_h.py, botux_s1.py … botux_s8.py, botux_rid.py và các tệp .out cùng tên.
