# Ba việc cần chốt: hỏi "đã chốt chưa" (S9b), ghi nhận deal và hoa hồng (mục 4 + 4B), hồ sơ thuê nhà và review (4C)

Soạn 07/11/2026 cho Khanh. Chỉ đọc, không sửa code, không đọc DB.
Nguồn: khung bot sale v3 (`.coord/clientbot/framework-v3-2026-10-31.md`), các quyết định đã lưu (S9 04/11, S9ONE 07/11,
CB3 01/11, S5/S12 04/11, khung v3 02/11, gói 30/10, nhật ký liên hệ 03/11, 2C 06/11) và code trên main (f3770f4).
Nhãn dùng: **đã xác minh** (đã đọc code/tài liệu), **thiếu bằng chứng** (có dấu hiệu, chưa đo), **chưa ai kiểm**.

---

## 1. Hiện trạng từng việc

### S9b — sau khi khách chấm xong buổi xem, lúc nào hỏi "đã chốt chưa"
- **Code hiện có (đã xác minh):** sau buổi xem, khách chấm từng căn bằng một chạm Ưng / Không ưng / Có thể chốt /
  Không xem được, có thêm điểm cộng/trừ và ghi chú. Hỏi 1 giờ sau giờ xem, nhắc 1 lần sau 24 giờ. Đang thử máy thật
  phần "đóng buổi xem" (nút Xong, tự đóng sau 2 phút, đóng dở sau 2 giờ). Kết buổi là tin tóm tắt + [Xem thêm căn
  khác] [Dừng ở đây]. **Chưa có gì sau đó:** không có câu hỏi tiến triển, không có ngày vào ở, không có trạng thái
  "đang chốt" của từng căn. Yêu cầu của khách mặc định hết hạn **7 ngày** sau khi tạo (đã xác minh trong code tạo
  yêu cầu; có cách gia hạn hay không thì chưa ai kiểm).
- **Khung v3 đề xuất:** mỗi căn có trạng thái Loại / Cân nhắc / Đang chốt / Đã chốt / Đã vào ở / Thuê ngoài. Căn
  được chấm "Có thể chốt" thì hỏi ngay "đang tiến tới chốt?" + ngày vào ở. Nếu toàn "cân nhắc": nhắc +24 giờ,
  +3 ngày, +7 ngày rồi im. Căn đang chốt: hỏi "đã nhận nhà chưa" trước ngày vào ở 1 ngày. Môi giới báo chốt thì
  hỏi khách câu đích danh. Buổi xem mới thì gộp câu hỏi căn cũ vào buổi mới.
- **Đã chốt:** chỉ có nền S9 (một chạm, nhắc 1 lần, môi giới thấy tóm tắt căn mình). **Còn mở:** toàn bộ nhịp sau đó.

### Mục 4 + 4B — ghi nhận deal, xác nhận hai bên, thu hoa hồng
- **Code hiện có (đã xác minh), đây là điểm dễ bị bỏ sót:** TrueNest **đã có** luồng thu phí deal phía môi giới, không
  dính gì tới khách thuê: môi giới đổi căn sang "đã thuê" → bot mời ghi deal kèm số hoa hồng môi giới nhận → bot gửi
  số tài khoản + số phí **20%** → môi giới gửi ảnh bill → Khanh bấm [Đã nhận tiền]/[Chưa thấy]. Trong đợt dùng thử,
  phí được miễn và ghi lại theo từng deal. Môi giới còn nợ phí thì **bị loại khỏi danh sách nhận lịch xem của khách
  thuê** (luồng gửi lịch rảnh đã kiểm "còn công nợ" trước khi mở cho môi giới). Phí này áp cho **mọi** deal môi giới
  tự ghi, không phân biệt khách từ đâu; bảng deal **không có cột nào nối về yêu cầu của khách thuê** (chỉ có khách
  trong sổ của môi giới + căn).
  Phía môi giới, 2 giờ tới 3 ngày sau mỗi lịch xem, bot đã có tin nhắc phản hồi với nút [Đã xem] [Đã xem, khách
  thích] [Khách không đến] [Huỷ lịch]. Đây gần như là câu "buổi xem có diễn ra không" phía môi giới, nhưng chưa hỏi
  từng căn, chưa hỏi chốt.
- **Khung v3 đã chốt (31/10–01/11):** hỏi **cả hai bên ngay sau buổi xem**, bot hỏi trong chat, mini app giữ sổ; deal
  **chỉ tính khi môi giới báo "đã chốt"**, khách nói gì không quan trọng; **giá theo môi giới**; 6 luật xử lý lệch
  (hai lớp dữ liệu không ghi đè, lệch một nấc thì coi là chưa ngã ngũ, lệch cứng hỏi lại đúng một lần, chỉ chiều
  "khách nói chốt, môi giới nói không" mới vào hàng chờ Khanh, chỉ mẫu hình ≥3 lần/90 ngày mới hiện cho Khanh); tỷ lệ
  **30%** trên hoa hồng môi giới thực nhận; **chỉ thu khi đã có pháp nhân + rà pháp lý**; không có án cấm tài khoản;
  hàng chờ gom vào một tin sáng.
- **Đã chốt riêng cho TrueNest (02/11):** "khách thuê không có gì liên quan tới tiền"; không dựng tiền/deal/S9b/4C
  trước khi Khanh chốt.
- **Còn mở:** bộ câu hỏi từng căn, xử lý im lặng (5 điểm), cả phần thu tiền chi tiết, cơ chế giảm tỷ lệ khi khách
  xác nhận, cảnh báo 1/2/3.
- **Mâu thuẫn đã thấy trong chính tài liệu (đã xác minh bằng đọc):**
  - Code thu 20%, khung chốt 30%. Chưa ai kiểm quyết định 30% (soạn cho khung v3, gốc ở repo khác) có áp vào luồng
    thu phí hiện có của TrueNest hay không.
  - "Cảnh báo lần 3 = cấm khỏi ghép" ở mục 4 trái với luật đã chốt "không có án cấm tài khoản".
  - "3 deal liên tiếp không có khách xác nhận thì trừ điểm môi giới" (4B) trái với luật gốc "khách nói gì không quan
    trọng" và luật "mẫu hình chỉ hiện cho Khanh, không phạt tự động".
  - "Hỏi môi giới ở mốc 7/14/30 ngày sau khi mở số" (cuối mục 4) đã bị luật "hỏi ngay sau buổi xem" thay, chưa xoá.
  - S9b điểm 4 đọc cho khách "{môi giới} báo bạn đã chốt căn X, giá Y" làm lộ câu trả lời thô của môi giới, trái luật
    "mỗi bên không thấy câu trả lời thô của bên kia".

### 4C — hồ sơ thuê nhà + review đã xác thực
- **Code hiện có (đã xác minh):** khách có trang chính /me, trang "Ai đã nhận liên hệ của tôi", trang giữ căn ưng sau
  khi đóng nhu cầu (giữ 30 ngày rồi xoá), các câu chấm S9 lưu theo từng căn. **Không có** trang hồ sơ thuê nhà, không có
  bảng review, không có ngày vào ở, không có hạn hợp đồng.
- **Khung v3 đề xuất:** gom mọi thứ khách đã làm thành "Hồ sơ thuê nhà"; chỉ khách có hồ sơ thật mới review; review
  môi giới ngay sau deal, review căn sau ~30 ngày ở; hiển thị ẩn danh trên thẻ căn cho khách sau; môi giới phản hồi 1
  lần; tranh chấp Khanh duyệt tay.
- **Đã chốt:** chỉ ý gốc của Khanh (31/10) và luật chơi khách ghi "câu trả lời sau buổi xem dùng cho hồ sơ và quyền
  review". **Ràng buộc liên quan:** 2C (06/11) gác "deal + hạn hợp đồng + gia hạn"; S12 giữ căn ưng 30 ngày rồi xoá.
  **Còn mở:** gần như toàn bộ chi tiết.

---

## 2. Các điểm cần Khanh chốt (12 điểm, xếp theo thứ tự cần chốt trước để code được)

**Điểm 1. Lượt này có đụng tới tiền không?**
Câu hỏi: Khi làm phần "ghi nhận deal từ khách TrueNest", có nối vào việc thu phí của môi giới không?
- A. Chỉ ghi nhận deal và trạng thái từng căn; không tạo khoản phí, không đổi luồng thu 20% hiện có, không đổi tỷ lệ.
- B. Deal từ khách TrueNest đi thẳng vào luồng thu phí hiện có (đang miễn trong đợt thử).
- C. Đổi luồng thu phí sang 30% ngay.
- **Khuyến nghị A.** Luật đã chốt: chỉ thu khi có pháp nhân (chưa có bằng chứng đã có), và "khách thuê không có gì
  liên quan tới tiền". Ghi nhận deal trước thì gate "≥3 deal thật trong 90 ngày" đo được mà không phải quyết tiền.
- Ràng buộc: khung v3 Ý 4.1 + tỷ lệ 30%; quyết định 02/11; code thu 20%. Mọi điểm dưới phụ thuộc điểm này.
- Câu phụ cần Khanh trả lời cùng lúc: tỷ lệ 30% có thay 20% của luồng thu phí hiện có (áp cho mọi deal môi giới tự
  ghi) không, hay chỉ cho deal từ khách TrueNest? Hiện chưa ai kiểm.

**Điểm 2. Môi giới báo "khách đã chốt" bằng cách nào?**
Câu hỏi: Phía môi giới, hỏi chốt qua tin mới hay dùng thứ đã có?
- A. Mở rộng tin nhắc phản hồi buổi xem đã có (2 giờ sau giờ xem): với buổi xem từ khách TrueNest, thay hàng nút bằng
  "buổi xem có diễn ra không" rồi từng căn [Khách đã chốt] [Đang tiến tới chốt] [Khách còn cân nhắc] [Khách đã loại];
  đồng thời khi môi giới đổi một căn đã dẫn khách đó sang "đã thuê" thì hỏi "có phải khách {tên} thuê không?".
- B. Một tin mới riêng, gửi ngay sau giờ xem, không đụng tin nhắc cũ.
- C. Chỉ dựa vào việc môi giới đổi căn sang "đã thuê".
- **Khuyến nghị A.** Môi giới không nhận thêm tin thứ hai cho cùng buổi; tín hiệu "đổi căn sang đã thuê" là tín hiệu
  độc lập khung đã nêu và đã có trong code.
- Ràng buộc: luật gốc (môi giới báo chốt thì tính), hỏi ngay sau buổi xem, hai bên hỏi độc lập. Phụ thuộc điểm 1.

**Điểm 3. Phía khách: thêm câu "đang chốt" vào buổi chấm như thế nào?**
Câu hỏi: Có đổi bốn nút chấm S9 vừa duyệt không?
- A. Giữ nguyên bốn nút. Chỉ căn được chấm "Có thể chốt" mới hỏi thêm một câu: [Đã đặt cọc / ký] [Đang thương lượng]
  [Chưa, còn nghĩ], rồi hỏi ngày vào ở dự kiến (chọn ngày / Chưa rõ).
- B. Thay bốn nút bằng thang Đã chốt / Đang tiến tới / Cân nhắc / Loại như khung.
- C. Không hỏi trong buổi chấm; để câu nhắc +24 giờ hỏi.
- **Khuyến nghị A.** Bốn nút vừa thử máy thật và đang sửa nốt; khung muốn hỏi lúc nóng nhất, nhưng chỉ cần hỏi căn
  khách đã tự nói "có thể chốt". Câu "đã đặt cọc / ký" dùng đúng định nghĩa sắc của luật lệch cứng, đỡ hiểu nhầm.
- Ràng buộc: S9 04/11, S9ONE 07/11, luật tiền tại buổi xem (nhắc "chưa có hợp đồng thì không trả tiền" khi khách báo
  đang chốt). Phụ thuộc điểm 1.

**Điểm 4. Có hỏi khách giá chốt không?**
- A. Không hỏi giá; chỉ hỏi ngày vào ở.
- B. Hỏi, điền sẵn giá rao, chỉ lưu vào hồ sơ khách.
- **Khuyến nghị A.** Giá ghi nhận deal đã chốt theo môi giới; giá của khách không dùng cho việc gì, thêm một bước là
  thêm chỗ khách bỏ dở.
- Ràng buộc: luật giá theo môi giới (31/10 21:41). Phụ thuộc điểm 3.

**Điểm 5. Nhịp nhắc khi khách chưa có căn nào "đang chốt"**
Câu hỏi: Sau khi buổi xem đã đóng mà mọi căn chỉ là Ưng/Không ưng, bot nhắc mấy lần?
- A. Hai lần: +24 giờ ("Căn {X} bạn ưng nhất — còn nghĩ tới không?" [Đang chốt căn đó] [Xem thêm căn khác] [Loại hết])
  và +3 ngày ([Đã thuê chỗ khác] [Tạm dừng tìm]); dừng hẳn khi nhu cầu đóng hoặc hết hạn.
- B. Ba lần +24 giờ / +3 ngày / +7 ngày đúng khung.
- C. Một lần +24 giờ.
- **Khuyến nghị A.** Yêu cầu mặc định hết hạn 7 ngày nên mốc +7 ngày thường rơi sau khi yêu cầu đã đóng và môi giới đã
  mất số; S12 đã có câu hỏi lúc đóng. Câu +24 giờ chỉ chạy khi khách **đã** trả lời buổi chấm (khác nhắc S9 cho người
  chưa trả lời), để không chồng hai tin. Chưa có số đo tỷ lệ trả lời ở bất kỳ mốc nào (thiếu bằng chứng).
- Ràng buộc: S9 nhắc 1 lần sau 24 giờ; nhịp tin khách tối đa 1 tin/3 giờ và giờ yên lặng 22:00–07:00 (CB3); S12.

**Điểm 6. Chạm "đã nhận nhà chưa" theo ngày vào ở**
- A. Có: 1 ngày trước ngày vào ở dự kiến hỏi [Đã nhận nhà] [Dời ngày] [Không thuê nữa]; quá 2 ngày chưa trả lời hỏi
  thêm 1 lần; được gửi cả khi nhu cầu đã đóng, nhưng chỉ cho căn đang chốt / đã chốt.
- B. Có nhưng chỉ khi nhu cầu còn mở.
- C. Gác tới lượt review.
- **Khuyến nghị A**, nếu điểm 12 mở review; nếu không thì C. Chạm này không còn gánh việc xác nhận hoa hồng (luật 31/10),
  chỉ còn vai mở quyền review và ghi ngày vào ở. Lệch ngày hai bên thì lấy ngày muộn hơn (đã chốt).
- Ràng buộc: luật điểm neo 31/10; 2C gác "hạn hợp đồng"; S12 đóng nhu cầu. Phụ thuộc điểm 3 và 12.

**Điểm 7. Khi một căn đã chốt thì nhu cầu của khách làm gì?**
- A. Bot hỏi khách một chạm "Đóng nhu cầu tìm nhà?" [Đóng] [Vẫn tìm tiếp]; đóng thì chạy đúng luật S12 (môi giới khác
  mất số, nhận một tin "khách đã đóng nhu cầu").
- B. Tự đóng nhu cầu khi môi giới báo chốt.
- C. Giữ mở tới khi hết hạn.
- **Khuyến nghị A.** Tự đóng theo lời môi giới làm khách mất liên hệ các môi giới khác khi khách chưa chắc; giữ mở thì
  các môi giới khác vẫn giữ số khách vô ích.
- Ràng buộc: S5 (sau buổi xem môi giới giữ số tới khi nhu cầu đóng/hết hạn), S12. Phụ thuộc điểm 2 và 3.

**Điểm 8. Môi giới báo chốt trước, có hỏi khách không?**
- A. Hỏi khách một câu không nêu lời môi giới: "Căn {X} của bạn giờ thế nào?" [Đã đặt cọc / ký] [Đang thương lượng]
  [Không thuê]. Câu trả lời chỉ vào hồ sơ khách và quyền review; deal vẫn tính theo môi giới.
- B. Hỏi đích danh kèm giá như khung ("{môi giới} báo bạn đã chốt, giá Y — đúng không?").
- C. Không hỏi.
- **Khuyến nghị A.** Câu đích danh kèm giá làm lộ câu trả lời thô của môi giới, trái luật đã chốt; câu trung tính vẫn
  lấy được điều cần.
- Ràng buộc: luật "ai thấy gì" (31/10 20:46), luật gốc. Phụ thuộc điểm 2.

**Điểm 9. Im lặng xử sao (năm điểm khung còn mở)**
Nội dung đề xuất: môi giới được nhắc lúc hỏi, +24 giờ, +72 giờ rồi mới ghi "im lặng"; khách im lặng không có hậu quả
gì; khách nói đã chốt mà môi giới im lặng hết nhịp thì vào tin sáng của Khanh, ghi là "môi giới im lặng" (nhẹ hơn phủ
nhận); trả lời muộn lúc nào cũng nhận; im lặng lặp lại tính vào mức phản hồi của môi giới, chỉ hiện cho Khanh khi
≥3 lần/90 ngày.
- A. Duyệt cả năm điểm như trên; lượt đầu chỉ ghi trạng thái và đếm, phần "tin sáng cho Khanh" làm ở lượt sau.
- B. Duyệt nhưng bỏ hàng chờ cho Khanh, chỉ ghi lại.
- C. Bàn từng điểm.
- **Khuyến nghị A.** Năm điểm khớp các luật đã chốt (luật gốc, mẫu hình chỉ hiện cho Khanh, không phạt tự động). Tin
  sáng gom hàng chờ cho Khanh: chưa ai kiểm đã có trong code chưa.
- Ràng buộc: Ý 6.4, Ý 8.1–8.3. Phụ thuộc điểm 2.

**Điểm 10. Phần còn lại của 4B (giảm tỷ lệ khi khách xác nhận, cảnh báo 1/2/3, trừ điểm khi thiếu xác nhận khách)**
- A. Gác cả ba tới khi bắt đầu thu tiền thật; xoá "cảnh báo 3 = cấm" và "3 deal thiếu xác nhận khách thì trừ điểm"
  khỏi khung vì trái luật đã chốt; giữ nguyên chặn môi giới còn nợ phí đang có trong code.
- B. Chốt luôn mức giảm tỷ lệ khi khách xác nhận (ví dụ 30% → 25%).
- C. Bỏ hẳn cơ chế giảm tỷ lệ.
- **Khuyến nghị A.** Chưa thu tiền thì giảm tỷ lệ không có tác dụng; hai cơ chế kia trái luật "không án cấm" và
  "khách nói gì không quan trọng". Lưu ý: luật gốc đã làm lời khách không ảnh hưởng deal, nên giảm tỷ lệ theo xác
  nhận của khách là cơ chế duy nhất còn cho lời khách giá trị tiền; bỏ hẳn (C) thì 4B mất lực kéo môi giới nhắc khách.
- Ràng buộc: Ý 2.3, Ý 4.1, luật gốc. Phụ thuộc điểm 1.

**Điểm 11. Hồ sơ thuê nhà giữ gì và giữ bao lâu**
- A. Trang chỉ đọc dưới "Riêng tư & hồ sơ": mỗi buổi xem (ngày, môi giới, căn, câu chấm của chính khách, trạng thái
  căn), deal nếu có, lối sang "Ai đã nhận liên hệ". Giữ lâu dài các sự kiện đó; danh sách căn ưng vẫn theo S12
  (30 ngày). Khách xoá được hồ sơ.
- B. Theo S12: 30 ngày sau khi đóng nhu cầu là hết.
- C. Giữ mọi thứ mãi, không cho xoá.
- **Khuyến nghị A.** Hồ sơ là tài sản của khách chỉ khi nó còn sau lần thuê; cho xoá giữ đúng tinh thần riêng tư của
  trang. Không có ảnh hay giấy tờ.
- Ràng buộc: S12 (giữ 30 ngày), 2C (trang dưới Riêng tư & hồ sơ, gác hạn hợp đồng), nhật ký liên hệ 03/11.

**Điểm 12. Review: mở khi nào, ai thấy**
- A. Review môi giới mở khi buổi xem đã diễn ra (khách đã chấm), vài tiêu chí 1 chạm (đúng hẹn, đúng ảnh, hỗ trợ) +
  câu ngắn; **chỉ dùng nội bộ** (điểm môi giới, Khanh xem) cho tới khi mỗi môi giới đủ số review; review căn sau 30
  ngày ở chỉ khi có deal + ngày vào ở, làm lượt sau.
- B. Đúng khung: review môi giới chỉ sau deal, hiện công khai ẩn danh trên thẻ căn ngay.
- C. Gác review; làm hồ sơ trước.
- **Khuyến nghị A.** Gate deal chỉ đòi ≥3 deal/90 ngày, nên review "chỉ sau deal" gần như không có dữ liệu trong
  nhiều tháng; chấm S9 đã có sẵn một phần (điểm cộng/trừ của căn). Hiện công khai khi n nhỏ thì môi giới đoán ra người
  viết (khung đã tự nói ẩn danh chỉ tương đối). Ngưỡng "đủ số" chưa có căn cứ, cần chốt sau khi có dữ liệu.
- Ràng buộc: luật chơi khách (câu trả lời sau buổi xem dùng cho hồ sơ + review), Ý 5.3, nguyên tắc chỉ review từ hồ
  sơ thật. Phụ thuộc điểm 11.

Thứ tự phụ thuộc gọn: 1 → (2, 3) → (4, 7, 8, 9) → 5 → 10; 11 → 12 → 6.

---

## 3. Lượt code nhỏ nhất nếu chốt theo khuyến nghị

### S9b (sau khi chốt điểm 1, 3, 4, 5)
- Làm: câu hỏi thêm sau "Có thể chốt" + ngày vào ở; trạng thái từng căn lưu dạng thêm dòng có mốc giờ, không ghi đè
  (luật hai lớp dữ liệu); hai tin nhắc +24 giờ / +3 ngày chạy trong vòng xếp tin hiện có, chỉ sau khi buổi đã đóng.
- Tệp chính: `renter_debrief.py` (hoặc tệp mới `renter_followup.py` cho nhịp nhắc), `renter_notify.py`,
  `feat_renter.py`, `feat_renter_outbox.py`, `renter_text.py` (5 ngôn ngữ, tiếng Anh trước), `db/renter.py`,
  `webapp/api_renter.py`, màn chấm trong mini app.
- Duyệt trước: câu chữ en + vi của câu hỏi thêm và hai tin nhắc; mẫu 390px bước "ngày vào ở" trên màn chấm của mini
  app (bốn trạng thái). Đợi S9ONE lên main vì cùng sửa các tệp chấm.

### Mục 4 (sau khi chốt điểm 1, 2, 8, 9; không đụng tiền)
- Làm: tin nhắc phản hồi buổi xem của môi giới, với buổi từ khách TrueNest, hỏi "buổi xem có diễn ra không" rồi từng
  căn; "khách đã chốt" thì ghi deal qua hàm ghi deal hiện có, gắn với khách đó và thêm liên kết về yêu cầu khách thuê;
  hỏi "có phải khách {tên} thuê không" khi môi giới đổi căn đã dẫn sang "đã thuê"; bảng ghi câu trả lời hai bên +
  kết luận của hệ; đếm im lặng. Không tạo khoản phí mới, không đổi 20%.
- Tệp chính: `feat_remind_viewings.py`, `feat_viewings.py`, `db/remind_viewings.py`, `db/deals.py` (liên kết),
  `feat_listings.py` (chỗ đổi trạng thái đã thuê), `db/renter.py`, tệp luật mới dùng chung bot + web cho đối chiếu.
- Duyệt trước: câu chữ tin bot môi giới (chưa cần mẫu mini app). Cần test bot = web nếu mini app môi giới cũng đổi
  căn sang "đã thuê" được (có, qua `webapp/api.py`).

### 4C (sau khi chốt điểm 11; review là lượt sau theo điểm 12)
- Làm: trang hồ sơ thuê nhà chỉ đọc + nút xoá hồ sơ, lối vào dưới "Riêng tư & hồ sơ"; cập nhật bản đồ trang.
- Tệp chính: tệp mới `renter_history.py` (gom từ chấm buổi xem, lịch, nhật ký liên hệ), `webapp/api_renter.py`,
  trang mới trong `webapp/static/v2/`, `docs/design/navigation-2026-10-17.md`.
- Duyệt trước: mẫu 390px bốn trạng thái (đang tải, rỗng, lỗi mạng, hết phiên) theo khung BotFather; câu chữ en + vi.

---

## 4. Chỗ chưa có bằng chứng
- TrueNest đã có pháp nhân chưa: chưa có dữ kiện (khung tự ghi).
- Đợt dùng thử đang bật hay tắt trên máy chạy thật (quyết định phí có đang được miễn): không đọc DB, chưa kiểm.
- Yêu cầu khách có gia hạn được qua 7 ngày không: chưa kiểm.
- Tin sáng gom hàng chờ cho Khanh đã có trong code chưa: chưa kiểm.
- Tỷ lệ khách/môi giới trả lời ở từng mốc nhắc: chưa có số nào; các mốc +24 giờ / +3 ngày / +72 giờ là phỏng đoán của
  khung, nên đo khi chạy thử rồi chỉnh.
