# KHUNG KỊCH BẢN BOT SALE (CUSTOMER BOT) — framework v3, BẢN HỢP NHẤT (2026-10-31 17:03)

Bản này thay toàn bộ v2 cùng ngày: mọi quyết định Khanh đã chốt trong
ngày 31/10 được trộn vào luồng chính; các cơ chế đã bị bác/rút (máy
tối ưu lịch, draft itinerary, cam kết lịch ở submit, vòng xác nhận
kiểu dispatch, chọn-broker, phòng chờ, concierge trong luồng chính)
đã gỡ ra khỏi luồng — chỉ còn ghi ở mục 9 để truy vết. v2 lưu tại
hidden_files/customer-bot-scenario-framework-v2-backup-20261031.md.

Nguồn luật: CLIENT_BOT_SPEC.md + REAL_CLIENT_MATCH_SPEC.md +
HONOUR_SYSTEM_MESSAGING.md (repo `~/workspace/broker-bot/`, 16/10),
file listing-insights 31/10 cùng thư mục, và các chốt của Khanh ngày
31/10 (16:28 đính chính khung · 16:40 chọn-căn · 16:51 nguyên tắc
không thêm friction · 16:56–17:01 Book a meeting + vòng book 1 giờ).
Khi mâu thuẫn, chốt mới nhất của Khanh thắng spec cũ.

**BỔ SUNG 2026-11-01 (lệnh Khanh: gom chốt phiên hỏi từng ý vào file
này):** Mục 10 ở cuối file chứa toàn bộ chốt của phiên hỏi từng ý
31/10–01/11 (Ý 1–8: phân phối · onboarding/xác thực broker · Zalo ·
pháp lý · gate launch · an toàn buổi xem · chủ nhà · vận hành) và là
NGUỒN CHUẨN cho 8 mảng đó. Khi Mục 10 mâu thuẫn với phần trước của
file này hoặc spec 16/10 (ví dụ tỷ lệ hoa hồng 20% ở mục 4/8), Mục 10
thắng. Các điểm trong mục 4, 4B, 4C, S9b, 2C còn ghi "đang thảo
luận/chưa chốt" giữ nguyên trạng thái đó, trừ điểm Mục 10 đã phán rõ.

---

## 0. Nguyên tắc cứng

1. Hai bot riêng (bot sale phía khách, Linh phía broker), giao việc
   qua backend/DB chung; hai bot không nhắn nhau, chỉ đổi trạng thái
   cùng một bản ghi brief/booking/deal.
2. **Hỗ trợ hai bên, không chặn, không thêm friction** (Khanh,
   31/10 16:51): thiếu dữ kiện thì giải quyết ở bước xác nhận/đo
   đạc, không dựng cổng bắt buộc ở bước đóng góp (không thu lịch ở
   submit, không ép cam kết ở proposal).
3. **Ẩn danh cho tới khi có ý định thật:** contact khách không xuất
   hiện ở bất cứ đâu trước S5; broadcast và proposal đều ẩn danh.
4. **Khách chọn CĂN, broker đi theo căn** (Khanh chốt 16:40, thay
   luật chọn-broker của spec 16/10): shortlist căn nào thì broker
   của căn đó dẫn xem căn đó; không có bước chọn broker. Chốt căn
   nào thì broker của căn đó là deal broker của deal đó.
5. **Book = cam kết = điểm release:** broker book một buổi gặp ở
   S7 thì contact mới release cho đúng broker đó, đúng phạm vi
   buổi đó (S5). Không book → không contact.
6. **Sau release, hai bên tự liên hệ.** Bot không làm trung gian
   điều phối chi tiết buổi gặp; bot giữ các vai: ghi log,
   nhắc mốc, gửi pack, gom debrief, chạy trục xác nhận/commission.
   Đây là ranh giới chống over-engineering đã thống nhất: bot chỉ
   giữ những việc thị trường tự làm không được (ẩn danh trước
   release, bản ghi hành trình, attribution commission).
7. Bot là người đồng hành ra quyết định, không phải filter, không
   phải loa phát nội dung: khách hỏi gì bot đáp nấy kèm số liệu;
   bot chỉ chủ động nhắn ở các mốc hành trình đã định.
8. Số liệu đưa cho khách: cửa sổ **30 ngày gần nhất**, kèm n + mốc
   ngày; claim insight phải tự mang mức bằng chứng (đo trực tiếp /
   suy luận / chưa biết) — luật chắc chắn của Khanh 31/10.
9. Hệ thống danh dự (honour system): cả hai phía bấm Đồng ý điều
   khoản TRƯỚC lần release đầu tiên (broker: khi nhận match đầu;
   khách: khi xác nhận release đầu) — sau đó không nhắc lại trừ
   khi điều khoản đổi. Chi tiết cơ chế ở mục 4B.
10. 5 ngôn ngữ, EN chính (cầu 81% tiếng Anh). Mẫu tin viết EN trước.
11. Mọi stage đều có lối thoát [Huỷ] / /timnha; khách không bị kẹt.
12. **Hệ thống gánh phức tạp — người dùng chỉ thấy chat + nút bấm**
   (Khanh chốt 2026-10-31 23:10, luật đứng cho CẢ Linh lẫn bot
   sale; lo ngại gốc của Khanh 23:06: hệ thống nghe đơn giản với
   đội thiết kế nhưng phức tạp với broker). Phần phức tạp —
   canonical, đối chiếu giá, độ tươi, ranking — là sản phẩm trust
   và do HỆ THỐNG gánh; không đẩy xuống người dùng dưới dạng
   form/trường/quy trình. Bốn luật con: (a) Broker KHÔNG BAO GIỜ
   điền form: họ quăng bài rao/ảnh/voice vào Linh đúng như thói
   quen cũ (thước hiện tại của họ: dán ảnh + SĐT vào comment
   ~10 giây), bot bóc tách thành cấu trúc, broker chỉ xác nhận
   hoặc sửa — cổng chất lượng ở submit mang hình dạng "duyệt
   listing bot đã soạn", không phải "nhập listing". (b) Mỗi tương
   tác tối đa vài chạm; hỏi gộp; suy ra được từ bài rao/lịch sử
   của chính họ thì không hỏi (triết lý 3 lần chạm ở S3b áp cho
   cả phía broker). (c) Điểm mù phải nói thành lời: mỗi lần căn
   không được khớp/không được đẩy phải kèm ĐÚNG một câu lý do cụ
   thể + đường sửa ("căn này chưa được đẩy vì chưa có giá") —
   cấm im lặng chấm điểm sau lưng, vì im lặng làm broker kết
   luận hệ thống vô dụng và bỏ đi. (d) Mặt rủi ro nhất là lưới
   Book a meeting ở S7 — hành vi hoàn toàn mới với broker, không
   có thói quen cũ tương ứng: đường MẶC ĐỊNH phải là Linh gợi ý
   2–3 slot cụ thể ngay trong chat để broker bấm chọn một nút;
   lưới đầy đủ chỉ là phương án mở rộng. Đo bằng số, không bàn
   bằng cảm giác — khi có broker thật đầu tiên, ba chỉ số bắt
   buộc: thời gian tới lần submit đầu tiên thành công; số tin
   nhắn/chạm cho một lần nộp căn; tỉ lệ bỏ dở giữa chừng.

## 1. Bản đồ flow tổng

```
S0 NEW ──▶ S1 INTAKE ──▶ S2 CONFIRM + INSIGHT
S2 ──OK──▶ S3 MATCHING (nền: broadcast ẩn danh → 5 reserve →
            submit trong 1 giờ → ranking → top 3 broker / ≤15 căn)
S3 ──có proposal──▶ bot báo khách ──▶ S4 REVIEW từng căn
S4 ──shortlist xuyên broker──▶ S6 CHỐT CĂN ĐI XEM (tick căn)
S6 ──▶ khách mở Mini App BOOK A MEETING, set availability
S7 ──▶ VÒNG BOOK 1 GIỜ: Linh remind broker → broker tự book block
        của mình → mỗi booking kích hoạt S5 RELEASE cho broker đó
S7 ──trước buổi xem──▶ S8 PACK (2 nhịp: tối hôm trước + 30' trước)
S7/S8 ──xem xong──▶ S9 DEBRIEF từng căn (comment gắn listing)
S9 ──▶ S10 ĐÀM PHÁN & CHỐT DEAL (bộ đàm phán → xác nhận như biên bản)
S10 ──chốt──▶ S11 RENTED (lưu hạn HĐ) │ ──không──▶ về S4/S6 hoặc S12
S11 ──trước hết HĐ 45 ngày──▶ S13 RENEWAL
S3 quá 72h không proposal ──▶ xin lỗi + nới tiêu chí / wishlist / huỷ
Lưới follow-up 7/14/30 + đối chiếu 2 phía chạy xuyên S5–S10 (mục 4)
```

## 2. Kịch bản từng stage

### S0 — Chào + ngôn ngữ · S1 — Intake · S2 — Xác nhận + insight
- S0: /start, chọn 1/5 ngôn ngữ, welcome. **Đã build.**
- S1: 3 đường (chat tự do bot tự parse / form Mini App / từng bước
  5 câu: ngân sách, khu vực, PN, ngày vào, yêu cầu thêm). **Có khung;
  cần lưu brief xuống DB thay vì RAM.**
- S2: thẻ tóm tắt brief + snapshot thị trường của đúng ô brief
  (trung vị + dải p25–p75, cửa sổ 30 ngày, từ Radar) + khối "sao
  không tự đăng Facebook" (số đo A4 trên chính Radar: trung vị 40
  comment/bài tìm nhà, 79% là pitch kèm liên hệ, comment đầu sau
  ~4,4 phút) + nút [✅ Tìm cho tôi] [✏️ Sửa] [❌ Huỷ]. **Có khung,
  số còn placeholder — thay bằng số Radar thật.**

### S3 — MATCHING (trạng thái nền, KHÔNG phải phòng chờ)
- Backend: broadcast ẩn danh → 5 broker reserve → submit tối đa
  5 căn/broker trong **1 giờ** → ranking (độ khớp × điểm hồ sơ
  broker) → top 3 broker, tối đa 15 căn.
- **Không thu bất kỳ dữ kiện lịch nào ở submit** (nguyên tắc 2).
  Broker chưa chốt lịch ở thời điểm này là chuyện bình thường —
  lịch sinh ra ở S7, không lấp bằng cổng ở đây.
- Phía khách: **bot im lặng.** Khách vẫn chat trực tiếp bình thường
  trong lúc chờ (hỏi giá khu khác, sửa brief, hỏi cách thuê nhà…)
  và bot đáp kèm dữ liệu khi liên quan. Không có hàng đợi nội dung.
- Sự kiện bot chủ động duy nhất: có proposal → báo ngay:
  "🏠 Có {n} căn mới khớp brief của bạn từ {m} môi giới. Xem ngay?"
  [Xem ngay] → S4 · [Để sau] → quay lại bất cứ lúc nào qua menu
  "Proposal của tôi".
- Quá 72h không proposal: 1 tin xin lỗi + [Nới tiêu chí] (bot gợi
  ý cụ thể từ dữ liệu) [Chờ tiếp] [Huỷ]. "Chờ tiếp" = brief nằm im,
  có căn khớp mới từ inventory thì báo như sự kiện proposal.

### S3b — GÓI GIÁ TRỊ TRONG LÚC CHỜ PROPOSAL (bổ sung theo lệnh Khanh 31/10 17:08)
Nguyên tắc: chờ là đoạn dễ mất khách nhất (họ quay ra Facebook),
nhưng add value KHÔNG có nghĩa là nhỏ giọt nội dung. Toàn bộ thời
gian chờ chỉ có **3 lần chạm**, mỗi lần phải đổi được một quyết
định của khách hoặc giảm một bất định thật; cấm tuyệt đối tin
"vẫn đang tìm…" không mang thông tin mới.
1. **Đặt kỳ vọng + làm giàu brief (gộp vào tin xác nhận ở S2,
   không thêm tin riêng):** nói rõ nhịp thật — "Môi giới có 1 giờ
   để gửi căn sau khi nhận brief; có căn đầu tiên khớp là mình
   báo bạn ngay; nếu 72h chưa có, mình sẽ gợi ý cách nới tiêu
   chí" — kèm đúng 1 câu hỏi tuỳ chọn 1 chạm (bỏ qua được) để
   matching nét hơn: nuôi pet? cần chỗ đậu ô tô? cần thang máy/
   tầng thấp? Trả lời hay không đều không chặn gì.
2. **Một thẻ giá trị duy nhất (~15–30 phút sau xác nhận, chỉ gửi
   1 lần):** "Chi phí thật của ô bạn đang tìm" — cá nhân hoá theo
   đúng ô brief: giá trung vị ô (30 ngày) + các khoản hay bị giấu
   (điện giá dịch vụ vs EVN, phí quản lý, chuẩn cọc kèm n) + 1
   bẫy phí hay gặp ở khu đó. Khách dùng được kể cả khi cuối cùng
   họ tự thuê ngoài — giá trị thật là lý do họ ở lại và quay lại.
   Cuối thẻ 1 dòng mời hỏi tự do: "Trong lúc chờ, cứ hỏi mình
   bất cứ gì về thuê nhà ở Đà Nẵng" (bot đáp theo bản đồ insight
   mục 3). Mọi số trong thẻ kèm n + cửa sổ 30 ngày; ô nào chưa đủ
   dữ kiện thì nói chưa đủ, không lấp số.
3. **Cảnh báo lệch thị trường SỚM (chỉ khi dữ kiện thật sự lệch):**
   nếu ô brief khan hiếm (căn khớp trong 30 ngày quá ít, hoặc
   vòng submit đầu về tay trắng), bot gợi ý nới NGAY trong ngày
   đầu kèm số đo trực tiếp — "2PN Sơn Trà ≤8tr: 30 ngày qua chỉ
   có {X} căn rao; nới lên 9tr mở ra {Y} căn" — khách quyết
   [Nới theo gợi ý] [Giữ nguyên, chờ tiếp]. Không chờ tới mốc
   72h mới nói điều dữ kiện đã biết từ đầu.
Ngoài 3 chạm này và tin báo proposal (S3), bot không nhắn gì thêm
trong lúc chờ.

### S4 — REVIEW proposal
- Từng căn một, nhóm theo broker ẩn danh: ảnh, giá, đối chiếu
  trung vị ô ("Rẻ hơn trung vị 11% ✅"), nhãn minh bạch cụm trùng
  ("đã đăng N lần ở M group — giá thấp nhất từng rao: X"), điểm
  uy tín broker (không tên, không contact).
- Căn trùng do 2 broker cùng đề xuất: hiện 1 lần; broker phụ trách
  căn đó là broker điểm hồ sơ cao hơn (hoà → submit trước thắng);
  broker còn lại được báo căn đã có người phụ trách.
- Không hiện thông tin lịch ở bước này — chưa có dữ kiện lịch nào
  tồn tại, và không bày ra thứ mình chưa có.
- Nút mỗi căn: [⭐ Shortlist] [⏭️ Bỏ qua]. Shortlist xuyên broker —
  không còn nút chọn broker, không còn nút concierge.
- Sau 15 căn: [Xem lại] [Xem 15 mới] [Xong]. Sau 30 căn chưa ưng:
  gợi ý sửa brief (broadcast lần 2, tag 🔄) hoặc để brief nằm chờ
  căn mới.

### S6 — CHỐT CĂN ĐI XEM
- Bot mở danh sách shortlist xuyên broker. Khách tick từng căn
  muốn xem thật — mỗi căn hiện giá + 1 dòng vị thế giá so trung vị
  + broker phụ trách (ẩn danh tới khi release).
- Tick xong → bot xác nhận lại danh sách và mở **Mini App
  "Book a meeting"** để khách set availability (→ S7). Chưa ưng
  căn nào → [Yêu cầu thêm căn] (bot báo các broker bổ sung) hoặc
  quay S4.
- Không hỏi thêm gì ở stage này (điểm bắt đầu lấy từ brief/hồ sơ
  nếu có) — giảm friction.

### S7 — BOOK A MEETING (Mini App) + VÒNG BOOK 1 GIỜ
Thiết kế của Khanh (16:58 + 17:01): khách set availability một lần
trên lưới lịch; broker tự vào book slot họ thấy hợp lý. Người có
thời gian khan hiếm nhất khai báo một lần; broker tự phục vụ theo
ràng buộc thật của họ (chìa khoá, người thuê đang ở, lịch riêng)
mà không thuật toán nào của mình biết được.
1. Khách mở Mini App "Book a meeting": lưới 7 ngày tới, chạm chọn
   các ô giờ đi xem được (ô mặc định 45 phút), lưu lại.
   Availability dùng chung cho mọi căn đã tick ở vòng này.
   **Thời điểm lưu = vòng book 1 giờ bắt đầu.**
2. Linh báo ngay cho từng broker có căn được tick. Phía broker mở
   Mini App thấy: (a) các căn CỦA HỌ được khách chọn, (b)
   availability của khách (ẩn danh — chỉ ô giờ), (c) các slot đã
   có người book kèm nhãn khu vực (không tên broker khác, không
   căn của người khác).
3. Broker book: **một lần book = một block liên tục cho mọi căn
   của họ mà khách đã tick** — chọn giờ bắt đầu, các căn xếp chồng
   liên tiếp theo thứ tự họ chọn. Slot đã book khoá ngay với mọi
   broker khác. Nhờ cấu trúc nguyên tử này, tình huống gặp A → B →
   quay lại A **không thể xảy ra** — không cần thuật toán chống.
   Địa lý chỉ là gợi ý hiển thị: tô sáng slot kề booking đã có
   cùng khu vực, broker tự cân nhắc, mình không ép.
4. **Book = cam kết.** Không vòng draft/confirm/dời/hoán nào cả.
   Booking có mốc thời gian trong log, và chính booking kích hoạt
   S5 release cho broker đó.
5. **Nhịp remind trong vòng 1 giờ** (Linh tự chạy): đẩy ngay lúc
   mở vòng · nhắc phút ~30 · gọi cuối phút ~50 · đồng hồ đếm ngược
   hiển thị trong Mini App phía broker.
6. **Hết 1 giờ — đóng vòng:** căn nào chưa có booking thì ĐÓNG
   khỏi vòng xem này; booking đã có chạy bình thường. Cả vòng
   không có booking nào → bot báo khách ngay kèm [Mở vòng mới]
   [Nới tiêu chí] — vòng đóng không bao giờ kết thúc bằng im lặng.
   Khách mở vòng mới: các broker chưa book được mời lại (trừ căn
   khách đã bỏ). Lượt book hụt của broker được ghi làm dữ kiện độ
   phản hồi — **đo trước, chưa phạt.**
7. Khách nhận thông báo theo từng booking ("Một môi giới vừa book
   xem căn {khu} lúc {giờ}"), xem itinerary tự lắp ráp trong Mini
   App, huỷ bất kỳ booking nào bằng 1 chạm (slot giải phóng ngay,
   phạm vi release của booking đó đóng lại — xem S5).
8. Khách bấm [Xong, chốt lịch] hoặc mọi căn đã có booking →
   itinerary khoá: bot gửi thẻ lịch tổng hợp (theo block broker,
   điểm hẹn từng block) và chạy nhịp nhắc buổi xem + S8.
   Khách sửa availability về sau: booking nằm trong vùng bị xoá
   tự gắn cờ, broker được báo để book lại.
9. Sau release, **hai bên tự liên hệ** để chốt chi tiết buổi gặp
   (điểm hẹn chính xác, liên lạc tại chỗ). Bot không điều phối
   đoạn này; thay đổi giờ giấc hai bên tự báo lại bot bằng 1 chạm
   nếu muốn bản ghi khớp (không bắt buộc ở MVP).

### S5 — RELEASE THEO BOOKING (cơ chế — kích hoạt bởi từng booking ở S7)
- Contact khách CHỈ release tại thời điểm một broker book ở S7,
  và chỉ cho đúng broker đó. Mỗi lần release kèm: phạm vi ("chỉ
  để hẹn xem căn {X}, buổi {ngày/giờ} đã book"), 1 tin khách xác
  nhận riêng ("{Broker} vừa book xem căn {X} lúc {giờ} và sẽ nhận
  SĐT của bạn để hẹn gặp. Đồng ý?"), và ghi log đầy đủ (ai nhận,
  lúc nào, cho căn nào, booking nào). Lần release đầu tiên của
  khách kèm bước Đồng ý điều khoản (nguyên tắc 9).
- Khách xem được trang "Ai đã nhận contact của tôi" trong bot bất
  cứ lúc nào.
- Phía broker: nhận thẻ khách qua Linh + tự tạo hồ sơ client
  scoped theo booking (status `viewing`, nguồn `broadcast_channel`,
  ghi chú = brief + căn của booking); hồ sơ nâng thành client đầy
  đủ khi khách chốt deal với broker đó ở S10.
- Booking bị huỷ (khách hoặc broker huỷ) → phạm vi release của
  booking đó đóng lại; broker không còn cớ liên lạc về buổi đó.
  Broker dùng contact ngoài phạm vi (spam, chào việc khác) →
  khách bấm báo cáo trong bot → strike theo cơ chế warning.

### S8 — PACK TRƯỚC KHI XEM (2 nhịp — theo G3 đã áp dụng)
- **Nhịp 1 — tối hôm trước buổi xem:** danh sách câu hỏi nên hỏi
  (in sẵn để khách đọc nguyên văn): giá đã gồm những gì; điện nước
  tính thế nào (EVN hay giá dịch vụ); cọc mấy tháng, điều kiện
  hoàn cọc; hợp đồng song ngữ không; chủ nhà có đăng ký tạm trú
  cho khách không; nuôi pet/khách qua đêm; sửa chữa hỏng hóc ai
  chịu. Kèm lưu ý riêng từng căn của buổi mai: vị thế giá so
  trung vị ô; căn thuộc cụm trùng thì "căn này từng rao {giá thấp
  nhất} — nếu giá ngày mai cao hơn, cứ hỏi lại"; điểm cần kiểm
  chứng tại chỗ theo tin đăng (vd tin nói gần biển — đo thời gian
  đi bộ thật).
- **Nhịp 2 — ~30 phút trước giờ xem:** checklist chống scam 60
  giây (từ Safety Guide web cũ): đối chiếu Sổ hồng/giấy uỷ quyền
  của người cho thuê; không cọc giữ chỗ cho căn chưa xem; chụp ảnh
  hiện trạng khi nhận nhà; mọi thoả thuận tiền nong phải vào hợp
  đồng. Ngắn, dùng ngay tại chỗ.
- Pack mở lại được bất cứ lúc nào từ thẻ lịch.

### S9 — DEBRIEF SAU KHI XEM (gom comment từng căn — dữ liệu vàng)
- Kích hoạt: sau giờ xem cuối của buổi ~1 giờ, hoặc khách bấm
  [Đã xem xong]. Bot hỏi **từng căn một**, đúng thứ tự đã đi:
  "Căn {địa chỉ rút gọn} — bạn đã xem chưa?" [Đã xem] [Bị huỷ/
  không xem được] → nếu đã xem:
  - Ấn tượng tổng: [😍 Rất ưng] [🙂 Ổn] [😐 Bình thường] [👎 Không ưng]
  - Điểm cộng/trừ theo gợi ý chạm-để-chọn: đúng như ảnh · sáng ·
    yên tĩnh · ồn · mùi/ẩm · điện nước ổn · chủ/broker nhiệt
    tình · giá chưa xứng… + 1 ô gõ tự do.
  - "Quay lại xem lần 2 / đàm phán căn này?" [Có thể chốt]
    [Muốn đàm phán giá] [Loại]
- Comment lưu gắn đúng listing_id + brief_id — đây là dữ liệu có
  cấu trúc theo căn, không phải chat rời rạc; nó là một nửa của
  bằng chứng hành trình phục vụ commission (nửa kia là log book/
  release ở S7/S5).
- Debrief hết buổi → bot dựng **bảng so sánh từ chính comment của
  khách** (căn ưng nhất, giá & vị thế giá, điểm trừ đã ghi) + 1
  dòng insight đúng lúc (mục 3) → hỏi bước tiếp: [Đàm phán căn ưng
  nhất] [Xem thêm căn khác] [Xem lại căn này lần 2] [Dừng ở đây].
- Căn bị huỷ/không xem được: ghi lý do (broker báo trước? khách
  bận? tới nơi không đúng hẹn?) → dữ kiện vận hành; lỗi phía
  broker → trừ độ tin cậy broker.

### S9b — NHỊP FOLLOW-UP SAU DEBRIEF: LÚC NÀO HỎI "ĐÃ CHỐT CHƯA" (thảo luận 31/10 17:30 — đề xuất của Tana, chờ Khanh chốt)
Vấn đề Khanh nêu: debrief xong thì flow tự nhiên thế nào để biết
khách có chốt căn nào không, và hỏi LÚC NÀO. Trả lời thiết kế:
nhịp follow-up không chạy theo lịch cứng chung chung — nó neo
vào **buổi xem** và **ngày vào ở dự kiến**, và chạy theo TRẠNG
THÁI CỦA TỪNG CĂN sau debrief: ĐÃ LOẠI / CÂN NHẮC / ĐANG CHỐT /
ĐÃ CHỐT (thống nhất) / ĐÃ VÀO Ở / THUÊ NGOÀI.
1. **Trong chính debrief (mỏ neo 0):** căn nào khách chấm [Có
   thể chốt] / [Muốn đàm phán] thì bot hỏi ngay trong mạch đó:
   "Mình ghi căn này là bạn đang tiến tới chốt nhé?" → căn vào
   ĐANG CHỐT + bot hỏi ngày vào ở dự kiến. Đây là lúc thông tin
   nóng nhất và câu hỏi là phần tiếp tự nhiên của debrief, chưa
   phải follow-up.
2. **Chưa căn nào vào ĐANG CHỐT** (toàn CÂN NHẮC): tối đa 3 lần
   push sau mỗi buổi xem —
   · +24h: hỏi gắn với comment của CHÍNH khách ("Căn {X} bạn chấm
     ưng nhất hôm qua — còn trong đầu không?") [Đang chốt căn đó]
     [Xem thêm căn khác] [Loại hết].
   · +3 ngày: đổi góc + mở lối ra [Đã thuê chỗ khác] [Tạm dừng
     tìm] — cho khách đóng vòng dễ dàng (nút D5).
   · +7 ngày: lần cuối của vòng; không trả lời → brief nguội, bot
     im lặng; chỉ còn thẻ thụ động trong Mini App (tab Tổng quan:
     "Buổi xem {ngày} — bạn đã chốt căn nào chưa?") hiện khi khách
     tự mở app, không push nữa.
3. **Căn đã ĐANG CHỐT:** bot KHÔNG hỏi lại "có chốt không" — đổi
   sang hỏi TIẾN TRIỂN tại các mỏ neo sự kiện, quan trọng nhất là
   **trước ngày vào ở dự kiến 1 ngày**: "Mai là ngày bạn dự kiến
   vào ở căn {X} — bạn đã nhận nhà chưa?" [Đã nhận nhà] [Dời ngày]
   [Deal đổ]. Đây chính là chạm xác nhận hoàn tất (D1 chạm 2) đặt
   đúng thời điểm khách biết chắc nhất. Quá ngày vào ở +2 ngày
   chưa trả lời → hỏi 1 lần cuối kèm [Đã vào ở rồi] [Thuê chỗ
   khác].
4. **Chiều ngược:** broker báo chốt trước qua Linh → bot hỏi
   khách câu ĐÍCH DANH ngay ("{Broker} báo bạn đã chốt căn {X},
   giá {Y} — đúng không ạ?") — câu đích danh dễ trả lời hơn câu
   hỏi mở, đồng thời là đối chiếu 2 phía của S10.
5. **Buổi xem mới reset nhịp:** khách xem đợt căn mới thì nhịp
   chạy theo buổi mới; căn cũ chưa quyết được hỏi GỘP 1 lần trong
   debrief buổi mới ("nhân tiện, căn {X} đợt trước thì sao rồi?")
   — không chạy hai nhịp song song.
Giới hạn cứng: sau mỗi buổi xem, tối đa 3 push chủ động (không
tính debrief) + các chạm neo sự kiện ở điểm 3. Quá đó là đeo bám
và trừ niềm tin.

### S10 — ĐÀM PHÁN & CHỐT DEAL (nơi commission được sinh ra)
- Khách chọn đàm phán 1 căn → bot đưa **bộ đàm phán**: giá đang
  chào vs trung vị ô 30 ngày; giá thấp nhất căn này từng rao (nếu
  cụm trùng); chuẩn cọc thị trường (số đông tin ghi cọc 1 tháng —
  kèm n vì mẫu còn nhỏ); 2–3 câu mẫu để dùng. Khách tự đàm phán
  với broker (platform không ôm giao dịch); bot ở vai ghi chép:
  [Đã thống nhất giá X] [Broker không giảm] [Đang chờ trả lời].
- Khách báo thống nhất → bot chạy **xác nhận chốt như biên bản**:
  đọc tóm tắt hành trình bot đã cùng đi — "Mình tóm lại nhé: bạn
  chốt căn {X} qua broker {Y}, giá {Z}, xem nhà ngày {D}, dự kiến
  vào ở {M}. Đúng không ạ?" [✅ Đúng, mình chốt căn này] [Sai, để
  mình sửa]. Vì bot đã book lịch, nhắc lịch, nhận debrief — câu
  này là bước tiếp theo hiển nhiên của cuộc trò chuyện, không
  phải câu hỏi trống "có chốt không".
- Khách bấm chốt → deal.status = chốt bởi khách (kèm toàn bộ nhật
  ký hành trình) → Linh báo broker xác nhận phía broker → khớp 2
  phía thì deal `rented` và **commission 20% sinh trên chính bản
  ghi này** (quy trình thu ở mục 4). Lệch 2 phía → cờ mâu thuẫn →
  xử theo mục 4/4B.
- Trước khi khách chuyển cọc/ký: bot đẩy lại phần hợp đồng của
  checklist S8 + nhắc chụp ảnh ngày nhận nhà.

### S11 RENTED · S12 CANCELLED · S13 RENEWAL
- RENTED: chúc mừng + tóm tắt deal + hỏi hạn HĐ → lưu ngày hết.
- CANCELLED: khách huỷ bất kỳ lúc nào / follow-up 30 ngày không
  chốt; đóng ngắn, hỏi giữ wishlist 1 lần.
- RENEWAL: trước hết HĐ 45 ngày bot nhắn [Gia hạn với broker cũ] [Tìm chỗ mới → S1 điền sẵn brief cũ].

## 2C. MINI APP PHÍA KHÁCH — BẢN ĐỒ MÀN HÌNH (đề xuất của Tana 31/10 17:15 — CHƯA CHỐT, chờ Khanh duyệt)
Nguyên tắc chia việc: **chat giữ phần hội thoại** (hỏi đáp, quyết
định 1 chạm, debrief, đàm phán, xác nhận biên bản — những thứ đi
theo mạch chuyện); **Mini App giữ phần chat làm tệ**: lưới/danh
sách dài, trạng thái bền để xem lại bất cứ lúc nào, form nhiều
trường. Mỗi màn hình phải trả lời đúng một câu hỏi của khách.

1. **Tổng quan** — "Tôi đang ở đâu, hôm nay cần làm gì?" Thẻ
   trạng thái hành trình (đang khớp / có proposal mới / sắp tới
   giờ xem / đang đàm phán), số proposal chưa xem, buổi xem gần
   nhất, việc đang chờ khách xử lý (debrief căn X, xác nhận mở
   vòng book mới…). Màn hình mở mặc định; mọi tin bot deep-link
   về đúng thẻ liên quan ở đây.
2. **Brief của tôi** — "Yêu cầu của tôi đang ghi là gì, sửa được
   không?" Xem/sửa brief (ngân sách, khu, PN, ngày vào, yêu cầu
   thêm), trạng thái matching, [Tạm dừng] [Đóng brief], nới tiêu
   chí nhanh từ gợi ý S3b, wishlist. Form intake của S1 cũng sống
   ở đây (tạo brief = mở form này).
3. **Proposal** — "Tôi đã nhận những căn nào?" Board dạng lưới:
   ảnh, giá, vị thế giá so trung vị, nhãn cụm trùng; lọc theo
   khu/giá; [⭐ Shortlist] [⏭️ Bỏ qua] ngay trên thẻ căn; tick đi
   xem xong thì có nút mở thẳng Book a meeting. Chat chỉ báo "có
   N căn mới" — xem và chọn ở đây, vì lướt 15 căn trong chat là
   không dùng được.
4. **Lịch** — "Tôi đi xem gì, khi nào, với ai?" Gồm Book a
   meeting (set availability; vòng book đang chạy thì hiện đồng
   hồ còn lại) + itinerary đã chốt theo block broker (căn, giờ,
   điểm hẹn, broker phụ trách — chỉ hiện sau release) + [Huỷ
   booking] + mở pack S8 + nút [Đã xem xong] nhảy về chat làm
   debrief.
5. **Riêng tư & hồ sơ** — "Ai đang giữ contact của tôi, nhà tôi
   thuê tới khi nào?" Trang "Ai đã nhận contact của tôi" (log
   release: ai, khi nào, cho căn/buổi nào + nút báo cáo lạm
   dụng), deal đã chốt + hạn hợp đồng + nhắc gia hạn (S13), lịch
   sử căn đã xem kèm ghi chú debrief của chính khách, nút Hỗ trợ.
**Cắt MVP theo đề xuất:** 4 tab đầu là lõi. Tab 5: phần log
release NÊN có từ MVP dù làm tối giản (đó là cam kết tin cậy
trung tâm của sản phẩm); phần deal/gia hạn làm sau khi có deal
đầu; nút Hỗ trợ chờ quyết định ở đề xuất lớp support (chưa phán).
**Không đưa vào Mini App:** debrief và đàm phán/xác nhận chốt
(giữ ở chat), thư viện insight/nội dung đọc (insight đi theo tin
nhắn hành trình — không biến Mini App thành một cái web thứ hai
phải nuôi nội dung).
**Màn hình Book DÙNG CHUNG cho cả hai bot** (Khanh, 31/10 17:19):
một màn hình duy nhất, hai góc nhìn theo vai — khách mở từ bot
sale thì thấy lưới availability của mình + itinerary; broker mở
từ Linh thì thấy availability ẩn danh + nút book block + các
booking của mình. Mini App vốn chỉ là một trang web mình host,
bot nào cũng mở được bằng nút trong chat; backend xác thực
initData bằng token của bot đã mở nó (cả hai token đều của mình)
và **vai + quyền được quyết ở server** theo Telegram ID đã xác
thực + quan hệ brief/booking — không tin cờ vai phía client.
Lợi: một codebase, một nguồn sự thật duy nhất cho slot/booking
(hai phía không bao giờ lệch trạng thái), sửa một chỗ chạy cả
hai phía. Các tab khác của hai phía vẫn tách riêng theo nhu cầu
từng bot; riêng Book là module chung.
**Ma trận hiển thị của màn hình Book** (Khanh hỏi 31/10 17:22 —
ai coi được lịch của một match?):
- Khách của vòng đó: thấy toàn bộ lịch vòng của mình.
- Broker CÓ căn được tick trong vòng: chỉ thấy (a) các căn CỦA
  MÌNH được tick, (b) availability của khách dạng ô giờ ẩn danh
  (không tên, không contact — cho tới booking của chính họ),
  (c) slot đã có người book hiển thị "đã có lịch" + nhãn khu vực
  (để né trùng + gợi ý gom cụm) — KHÔNG thấy ai đã book, không
  thấy căn của broker khác, không thấy itinerary của người khác.
- Broker ngoài vòng / khách khác / người ngoài: KHÔNG thấy gì —
  vòng book không tồn tại với họ; đoán ID để truy cập trả về
  không-có-quyền (cùng mẫu phân ngăn 404 như kho broker).
- Người vận hành (Khanh): thấy hết, phục vụ hỗ trợ và đối chiếu
  tranh chấp — nói thẳng, không giấu điều này.
- Thực thi: mọi lần tải màn hình và mọi thao tác book đều kiểm
  tra quyền ở SERVER theo Telegram ID đã xác thực + quan hệ với
  brief/vòng book đó; ẩn hiện phía client không phải là bảo mật.
  Link Mini App không kèm dữ liệu ký hợp lệ của Telegram thì
  không mở được — chuyển link cho người khác cũng vô dụng.

## 3. Bản đồ thời điểm nhét INSIGHT (thay cơ chế "phòng chờ")

| Thời điểm trong hành trình | Insight đưa vào | Nguồn |
|---|---|---|
| S2 xác nhận brief | Snapshot ô brief (trung vị, p25–p75) + khối Facebook-vs-1-lần | Radar supply 30 ngày; comment demand A4 |
| S3b trong lúc chờ (chủ động, đúng 1 lần) | Thẻ "chi phí thật của ô brief": trung vị + khoản hay bị giấu + bẫy phí khu đó | Radar supply + enrich, 30 ngày, kèm n |
| S3 khách chủ động hỏi lúc chờ | Trả lời theo câu hỏi: giá ô khác, thẻ áp lực cầu, hỏi-đáp cộng đồng theo khu | Radar + digest comment |
| S4 mỗi proposal | Giá căn vs trung vị ô; nhãn cụm trùng + giá thấp nhất từng rao | supply.db canonical |
| S6 chốt căn đi xem | 1 dòng vị thế giá ngay trên từng căn trong danh sách tick | supply.db |
| S8 trước khi xem | Câu hỏi nên hỏi + lưu ý từng căn (tối hôm trước); checklist chống scam (30' trước) | Guides cũ + enrich + cụm trùng |
| S9 sau debrief | Bảng so sánh dựng từ comment của chính khách + tổng chi phí thật của căn ưng nhất | Comment khách + price_includes |
| S10 đàm phán | Bộ đàm phán: giá thấp nhất từng rao, vị thế vs trung vị, chuẩn cọc 1 tháng | supply + enrich (n nhỏ, kèm n) |
| S10 trước cọc/ký | Checklist hợp đồng + chống scam | Safety Guide cũ |

Nguyên tắc: mỗi insight xuất hiện **đúng 1 lần tại thời điểm nó đổi
được quyết định**; không phát lại theo lịch. Khách bỏ qua thì thôi.

## 4. Lưới đỡ follow-up & thu commission (ĐANG THẢO LUẬN — CHƯA CHỐT ĐIỂM NÀO)
TRẠNG THÁI (Khanh đính chính 2026-10-31 17:48: "đã ai khoá gì
đâu"): toàn bộ phần xác nhận deal & commission — mục 4 này,
chồng cơ chế ở 4B, và bộ đề xuất D1–D5/S9b — CHƯA được Khanh
chốt ở bất kỳ điểm nào. Nội dung dưới đây là vật liệu mang từ
spec 16/10 cộng với đề xuất của Tana lúc hợp nhất v3; được mang
sang để bàn, KHÔNG phải đã được duyệt lại cho luồng chọn-căn /
Book a meeting hiện tại. Kể cả các điểm từng bị ghi nhầm là "đã
khoá": xác nhận dạng biên bản hành trình, cờ mâu thuẫn →
warning 1/2/3, thu commission qua STK + bill + Khanh duyệt, và
cơ chế giảm tỷ lệ hoa hồng khi khách xác nhận (4B.1) — tất cả
đang mở, chờ Khanh phán từng điểm.
ĐÃ PHÁN — điểm 1 (Khanh 2026-10-31 17:50): **HỎI CẢ HAI BÊN,
hỏi NGAY SAU KHI XEM NHÀ XONG** — điểm xác nhận neo vào buổi
xem, theo từng căn đã xem trong buổi; không neo vào mốc thống
nhất hay ngày vào ở. Phía khách: câu hỏi xác nhận gộp vào
debrief sau buổi xem. Phía broker: Linh hỏi ngay sau block xem
của broker đó. Hai câu trả lời được đối chiếu với nhau tại
điểm neo này. Hệ quả: cấu trúc 2 cổng xác nhận (lúc thống nhất
+ ngày vào ở) trong đề xuất D1 bị thay bằng 1 điểm neo duy
nhất; ca "đang tiến tới chốt" được follow-up đuổi theo sau
(S9b); chạm vào ở chỉ còn vai trò mở quyền review (4C), không
gánh việc xác nhận commission. Các điểm còn lại — hỏi cái gì,
lệch nhau xử sao, im lặng xử sao, thu tiền thế nào — vẫn mở.
BỘ CÂU HỎI SAU BUỔI XEM (Tana soạn 2026-10-31 17:51 theo lệnh
Khanh — ĐỀ XUẤT, chờ Khanh chém; ý kiến của Tana: hỏi 2 bên +
ngay sau buổi xem là ĐÚNG, với 1 hệ quả bắt buộc: câu hỏi phải
là TRẠNG THÁI từng căn, không phải verdict chốt-chưa, vì đa số
deal chưa ngã ngũ ngay sau buổi xem — ca "đang tiến tới chốt"
được follow-up đuổi tiếp ở S9b).
Nguyên tắc: hai bên được hỏi ĐỘC LẬP trong cùng cửa sổ — không
bên nào thấy câu trả lời của bên kia trước khi trả lời (tránh
neo/chép). Mọi câu trả lời bằng nút bấm trước, gõ chữ là lớp sau.
PHÍA KHÁCH (gộp vào debrief, theo buổi xem):
- Q0 (1 lần/buổi): Buổi xem có diễn ra không? [Đã xem xong]
  [Broker huỷ / không đến] [Tôi đã huỷ].
- Q1 (từng căn đã xem): Căn này giờ thế nào? [Đã chốt căn này]
  [Đang tiến tới chốt] [Còn cân nhắc] [Loại].
- Q2 (chỉ khi Q1 = chốt / đang chốt): Giá chốt? (bot điền sẵn
  giá rao, khách xác nhận hoặc sửa) · Ngày vào ở dự kiến? (chọn
  ngày hoặc [Chưa rõ]).
PHÍA BROKER (Linh hỏi ngay sau block xem của broker đó):
- Q0: Buổi xem có diễn ra không? [Đã diễn ra] [Khách không
  đến] [Tôi đã huỷ] [Đã hẹn lại].
- Q1 (từng căn broker đã dẫn): [Khách đã chốt] [Đang tiến tới
  chốt] [Khách còn cân nhắc] [Khách đã loại].
- Q2 (khi chốt / đang chốt): Giá chốt + ngày vào ở dự kiến —
  CÙNG hai trường như phía khách để đối chiếu được từng trường.
ĐỐI CHIẾU (bản nháp): khớp "đã chốt" ở cả hai phía + giá/ngày
khớp (trong dung sai) → ghi nhận deal. Một phía chốt, phía kia
cân nhắc/loại → LỆCH (cách xử lý: điểm mở tiếp theo). Cả hai
"đang tiến tới chốt" → vào follow-up S9b. Q0 lệch nhau (khách
không đến ↔ broker huỷ) → ghi vào hồ sơ tin cậy của phía sai.
KÊNH HỎI (ĐÃ PHÁN — Khanh đồng ý 2026-10-31 17:56 với đề xuất
của Tana, theo đúng luật chia việc ở 2C "chat giữ hội thoại,
Mini App giữ trạng thái bền"): **bot HỎI trong chat, Mini App
GIỮ SỔ.** Hỏi
là hành động cần đẩy đúng thời điểm (vừa xem xong) — bắt mở app
tự điền thì tỉ lệ trả lời rơi; debrief phía khách và Linh phía
broker vốn đã là chat. Câu trả lời ghi thành records trong Mini
App (hồ sơ buổi xem của mỗi bên — chính là records của 4C) để
xem lại và sửa. Ngoại lệ quy mô: buổi xem nhiều căn (>~4 căn)
thì chat chỉ hỏi Q0 + nút deep-link mở checklist trong Mini
App để đánh dấu từng căn một lượt. Cập nhật trạng thái về sau
(cân nhắc → chốt) qua tin follow-up trong chat, sổ ở app tự cập
nhật theo.

XỬ LÝ LỆCH NHAU (Tana soạn 2026-10-31 19:47 theo lệnh Khanh;
bàn từng điểm tối 31/10 — CẢ 6 ĐIỂM ĐÃ CHỐT: điểm 1 lúc 20:46,
điểm 2 lúc 20:47, điểm 3 lúc 20:49, điểm 4 lúc 20:53, điểm 5
lúc 20:59, điểm 6 lúc 21:00):
Nguyên tắc gốc: đa số lệch là LỆCH ĐỊNH NGHĨA, không phải nói
dối — "đã chốt" với khách là đã ký/đặt cọc, với broker thường
là khách đã đồng ý miệng. Nên xử lý lệch bằng HỎI LẠI CHO RÕ
trước; kết luận ai sai chỉ rút ra từ MẪU HÌNH lặp lại, không
bao giờ từ một lần lệch.
LUẬT GỐC GHI NHẬN DEAL (Khanh phán 2026-10-31 21:05, nguyên
văn: "Broker báo chốt thì tính, khách báo j ko quan trọng"):
deal ĐƯỢC TÍNH khi và chỉ khi BROKER báo "đã chốt" — bất kể
khách báo gì, kể cả khách im lặng hay khách phủ nhận. Cơ sở:
broker là phía trả hoa hồng, báo chốt là lời khai ngược lợi
ích của chính họ nên tin được. Khách báo "đã chốt" một mình
KHÔNG tính deal — chỉ kích hoạt đối chiếu/hàng chờ theo
chiều ăn tiền (điểm 5). Câu trả lời của khách vẫn giữ nguyên
giá trị ở các vai khác: dữ kiện hồ sơ của khách và quyền review.
GIÁ CŨNG THEO BROKER (Khanh phán 2026-10-31 21:41, trả lời
câu hỏi treo từ 21:05): giá chốt được ghi nhận cho deal — và
là căn cứ tính hoa hồng — là GIÁ BROKER BÁO, bất kể khách báo
giá nào; trường giá không còn đối chiếu, không còn bước Khanh
chốt số khi thu tiền (điểm 3 đã sửa theo luật này). Giá khách
báo vẫn lưu trong lớp hồ sơ của khách (điểm 1) nhưng không
dùng cho deal.
1. HAI LỚP DỮ LIỆU, không ghi đè nhau — ĐÃ CHỐT (Khanh đồng ý
   2026-10-31 20:46): (a) câu trả lời của mỗi bên — bất biến,
   thuộc hồ sơ của chính họ; hỏi lại thì ghi THÊM phiên bản mới
   có mốc giờ, không sửa đè câu cũ; (b) kết luận của platform —
   trạng thái suy ra riêng (đã chốt / đang chốt / chưa xác
   định). Không bao giờ sửa câu trả lời của một bên theo phía
   còn lại. AI THẤY GÌ (chốt cùng lượt): mỗi bên chỉ thấy câu
   trả lời của chính mình + trạng thái kết luận của platform
   cho deal đó, KHÔNG thấy câu trả lời thô của phía kia.
2. LỆCH MỀM — ĐÃ CHỐT (Khanh đồng ý 2026-10-31 20:47): lệch
   1 nấc kề trên thang trạng thái (chốt ↔ đang chốt; đang chốt
   ↔ cân nhắc): coi là "chưa ngã ngũ", KHÔNG cờ, chảy vào
   follow-up S9b như ca đang tiến triển. Kết luận của platform
   ghi theo NẤC THẤP HƠN trong hai câu trả lời (bảo thủ — ghi
   "đã chốt" sớm sẽ kích hoạt thu tiền/đóng hồ sơ oan; ghi thấp
   hơn chỉ tốn thêm một vòng follow-up). NGOẠI LỆ theo LUẬT
   GỐC GHI NHẬN DEAL (Khanh phán 21:05 31/10): nếu broker báo
   "đã chốt" thì kết luận = ĐÃ CHỐT, không lấy nấc thấp hơn.
   Broker lần nào cũng
   nói cao hơn khách 1 nấc thì bắt ở điểm 6 (mẫu hình), không
   xử ở điểm này.
3. LỆCH GIÁ/NGÀY — ĐÃ CHỐT 2026-10-31 20:49, PHẦN GIÁ BỊ
   LUẬT GIÁ 21:41 THAY: GIÁ — theo broker luôn (Khanh phán
   2026-10-31 21:41): giá broker báo là giá ghi nhận cho deal
   và là căn cứ tính hoa hồng; KHÔNG hỏi lại, KHÔNG vòng đối
   chiếu giá, KHÔNG còn bước "Khanh chốt số khi thu tiền" cho
   trường giá. Giá khách báo vẫn lưu ở lớp hồ sơ của khách
   (điểm 1) nhưng không dùng cho deal. (Cơ chế cũ 20:49 — hỏi
   lại tối đa 1 vòng, giữ cả hai giá trị, Khanh chốt số khi
   thu tiền — ĐÃ BỊ THAY bởi luật này.) NGÀY VÀO Ở lệch nhau
   (luật 20:49 giữ nguyên, câu hỏi 21:41 chỉ hỏi về giá):
   các mốc neo (follow-up, mời review căn sau ~30 ngày ở) lấy
   theo NGÀY MUỘN HƠN.
4. LỆCH CỨNG — ĐÃ CHỐT (Khanh đồng ý 2026-10-31 20:53): hai
   đầu đối nghịch (một phía "đã chốt", phía kia "loại/chưa có
   gì"), hoặc Q2 trống mâu thuẫn hẳn: bước đầu KHÔNG kết luận —
   bot hỏi lại ĐÚNG MỘT LẦN bằng định nghĩa sắc, trung tính:
   "Để ghi đúng hồ sơ: đã đặt cọc hoặc ký hợp đồng chưa?" Câu
   hỏi này đi tới PHÍA ĐANG NÓI "ĐÃ CHỐT" (sửa so với bản nháp
   "phía mềm hơn" — Khanh duyệt cùng lượt: câu hỏi là phép thử
   cho chính khẳng định "đã chốt"; phía nói "loại" không có gì
   phải làm rõ). Hỏi lại mà hội tụ → ghi theo kết quả mới,
   xong, không để lại dấu vết trong hồ sơ tin cậy của ai. Vẫn
   lệch cứng → trạng thái "đang đối chiếu": hai bên chỉ nhận 1
   tin trung tính ("thông tin hai bên chưa khớp, TrueNest kiểm
   tra lại, hồ sơ của bạn vẫn giữ nguyên câu trả lời của
   bạn"), ca vào HÀNG CHỜ KHANH XỬ TAY (MVP). Trong lúc đối
   chiếu: ĐÓNG BĂNG follow-up tự động cho căn đó + CHƯA tính
   là deal ở bất cứ thống kê nào (chốt cùng lượt). Tín hiệu
   độc lập phụ trợ cho Khanh: căn bị đánh dấu đã thuê trong kho
   Linh của broker, tin FB ngừng đăng lại, khách tới mốc
   review căn.
5. CHIỀU ĂN TIỀN — ĐÃ CHỐT (Khanh OK 2026-10-31 20:59): khách
   nói ĐÃ CHỐT mà broker nói chưa/loại — đây là chiều duy nhất
   có động cơ giấu deal để né hoa hồng, nên chỉ chiều này mới
   vào hàng chờ xử tay kèm tín hiệu độc lập. Chiều ngược lại
   (broker nói chốt, khách nói chưa) mặc định coi là lệch định
   nghĩa, xử bằng hỏi lại ở điểm 4, không leo thang. Hàng chờ
   IM LẶNG về phía broker: broker không nhận dấu hiệu gì, ca
   đang nghi không bị chặn reserve/submit (chặn chỉ thuộc cơ
   chế công nợ đã kết luận — chủ đề riêng chưa chốt). GIỚI HẠN
   ĐÃ BIẾT, KHANH CHẤP NHẬN (20:59, nguyên văn: "thông đồng
   thì thua rồi"): broker + khách THÔNG ĐỒNG cùng nói "đã
   loại" thì hỏi hai bên không phát hiện được — chỉ còn tín
   hiệu độc lập (căn biến mất khỏi kho Linh, tin ngừng đăng
   lại) và mẫu hình ở điểm 6 bắt được một phần; MVP không có
   cách bịt kín, ghi nhận là lỗ hổng đã biết.
6. LỆCH Q0 — ĐÃ CHỐT (Khanh OK 2026-10-31 21:00): buổi xem
   có diễn ra không, hai phía đổ lỗi ngược nhau: không phân xử
   từng lần, không phạt — ghi cả hai phiên bản vào hồ sơ tin
   cậy của cả hai phía. Chỉ MẪU HÌNH mới có hậu quả, và mẫu
   hình chỉ đếm ca ĐÃ CÓ KẾT LUẬN (ca lệch cứng phải do Khanh
   xử tay kết luận rồi mới tính "phía thua"; ca đang nghi/đang
   đối chiếu không đếm) + số lần vướng tranh cãi Q0. NGƯỠNG
   HIỆN (mặc định MVP, chỉnh sau khi có dữ kiện thật): broker
   vướng ≥3 lần trong 90 ngày (gộp tranh cãi Q0 + ca thua
   chiều ăn tiền đã kết luận) → hệ thống đẩy lên cho Khanh xem
   kèm toàn bộ lịch sử và tính vào điểm hồ sơ broker. Chạm
   ngưỡng chỉ HIỆN CHO KHANH QUYẾT — không án phạt tự động.
   Một lần lẻ thì không có hậu quả gì.

XỬ LÝ IM LẶNG (Tana soạn 2026-10-31 21:00 theo lệnh Khanh —
ĐỀ XUẤT, chờ Khanh bàn từng điểm):
Nguyên tắc gốc: im lặng KHÔNG phải là một câu trả lời. Không
suy diễn im lặng thành đồng ý, cũng không suy diễn thành phủ
nhận — phía im lặng chỉ đơn giản là "chưa xác định", và kết
luận của platform không bao giờ được dựng trên sự im lặng
của một phía. Nhưng im lặng cũng KHÔNG ĐƯỢC LÀ LỐI THOÁT RẺ
HƠN TRẢ LỜI: nếu im lặng vô hậu quả hơn nói "chưa chốt", mọi
broker muốn giấu deal sẽ chọn im lặng thay vì trả lời, và
toàn bộ trục xác nhận sụp.
1. NHỊP NHẮC TRƯỚC KHI GHI "IM LẶNG": một phía chỉ bị ghi
   trạng thái im lặng sau khi nhịp nhắc của phía đó đã chạy
   hết — khách: theo nhịp debrief/follow-up (hỏi trong
   debrief, nhắc lại ở các chạm follow-up đã thiết kế); broker:
   Linh hỏi ngay sau block xem + nhắc +24h + nhắc cuối +72h.
   "Im lặng" là một trạng thái có mốc giờ trong hồ sơ, không
   phải một kết luận về deal.
2. KHÁCH IM LẶNG: không hậu quả gì, ở bất cứ đâu — khách
   không nợ platform câu trả lời; hồ sơ thuê nhà của khách vẫn
   nguyên vẹn (record buổi xem đến từ booking, không đến từ
   câu trả lời). Kết luận về căn đó chỉ dựa trên phía broker
   + tín hiệu độc lập, và dừng ở mức "chưa xác định" trừ khi
   rơi vào điểm 3 dưới đây. Nhịp follow-up chạy hết thì bot
   ngừng hỏi hẳn về ca đó.
3. BROKER IM LẶNG ở CHIỀU ĂN TIỀN (khách đã báo "đã chốt",
   broker không trả lời sau khi hết nhịp nhắc): ca vào HÀNG
   CHỜ KHANH như ca lệch cứng chiều ăn tiền ở điểm 5, nhưng
   ghi rõ trạng thái là "broker im lặng" — bằng chứng yếu hơn
   phủ nhận chủ động, và khi tính mẫu hình (điểm 6) một ca
   im lặng tính NHẸ hơn một ca phủ nhận đã kết luận. Broker
   không nhận dấu hiệu gì, đúng luật hàng chờ im lặng.
4. BROKER BÁO CHỐT, KHÁCH IM LẶNG (hoặc khách báo bất cứ
   gì): TÍNH LÀ DEAL — theo LUẬT GỐC GHI NHẬN DEAL (Khanh
   phán 21:05 31/10, THAY đề xuất ban đầu của Tana ở điểm này
   là "một phía xác nhận, không tính deal"). Câu trả lời của
   khách không phải điều kiện ghi nhận deal; nó chỉ còn vai
   trò dữ kiện hồ sơ, quyền review và đối chiếu giá.
5. TRẢ LỜI MUỘN LUÔN ĐƯỢC NHẬN: im lặng là trạng thái, không
   phải bản án — câu trả lời đến bất cứ lúc nào (kể cả sau
   khi đã ghi im lặng, kể cả sau khi ca đã vào hàng chờ) đều
   được ghi thêm thành phiên bản mới theo điểm 1, và ca tự mở
   lại luồng đối chiếu như thường. Không có hạn chót vĩnh
   viễn cho việc trả lời.
6. IM LẶNG LẶP LẠI của broker tính vào dữ kiện hồ sơ như một
   thành phần MỨC ĐỘ PHẢN HỒI (nguồn cho điểm hồ sơ broker):
   hiện theo cùng NGƯỠNG MẪU HÌNH ở điểm 6 của mục lệch (≥3
   lần/90 ngày mới hiện cho Khanh), một lần lẻ không cờ không
   phạt. Phía đã trả lời không bao giờ được cho biết phía kia
   im lặng — họ chỉ thấy trạng thái kết luận "chưa xác định",
   đúng luật ai-thấy-gì ở điểm 1.


- Broker xác nhận deal ở mốc 7/14/30 ngày sau release; phía khách
  bot hỏi cùng mốc nếu hành trình S6–S10 chưa có kết quả (hành
  trình thật đi nhanh hơn thì lưới này tự im).
- Đối chiếu 2 phía lệch nhau → cờ mâu thuẫn → warning 1/2/3 (3 =
  ban khỏi match). Tranh chấp → Khanh xử tay ở MVP.
- Thu commission: broker chốt → bot phía broker gửi STK + số 20%
  → broker CK + up bill → bot báo Khanh [Đã nhận]/[Chưa thấy] →
  còn công nợ thì khoá reserve/submit.

## 4B. SAU RELEASE, LẤY GÌ ĐẢM BẢO HAI BÊN XÁC NHẬN LẠI?
(Khanh hỏi đích danh 31/10 16:56. Trả lời thẳng: KHÔNG có khoá kỹ
thuật nào đảm bảo 100% sau khi contact đã release. Cái tồn tại là
một chồng cơ chế khiến xác nhận là lựa chọn có lợi nhất và im
lặng là lựa chọn đắt nhất; phần lớn đã có trong
HONOUR_SYSTEM_MESSAGING.md của repo.)
1. **Đảo chiều động cơ của broker** (cơ chế trung tâm): khách xác
   nhận deal → broker được GIẢM tỷ lệ hoa hồng cho deal đó (dưới
   20%); khách không xác nhận → broker giữ full 20% NHƯNG bị trừ
   điểm uy tín dần, dưới ngưỡng thì ra khỏi hệ thống. Broker tự đi
   nhắc khách xác nhận thay vì dặn khách im lặng để né phí.
2. **Khách không có lý do để giấu:** khách không trả đồng
   commission nào; xác nhận chỉ tốn 1 chạm trong cuộc trò chuyện
   bot vẫn đang có với họ, và mua cho họ biên bản bảo vệ (tranh
   chấp cọc có hồ sơ mà đối chiếu) + dịch vụ gia hạn sau này.
3. **Một phía xác nhận là đủ mở hồ sơ:** phía còn lại nhận câu
   hỏi đích danh để xác nhận/phủ nhận. Khách đã xác nhận + broker
   im lặng ≠ thoát: hồ sơ treo cờ chờ Khanh xử (khả thi ở quy mô
   MVP); im lặng không bao giờ được tính là "không có deal".
4. **Tín hiệu độc lập, không cần ai xác nhận:** căn đã xem bị
   đánh dấu "đã thuê" trong kho Linh của chính broker (broker tự
   cập nhật kho vì lợi ích của họ) hoặc tin FB của căn đó ngừng
   đăng lại trên Radar → bot hỏi broker câu đích danh "có phải
   khách này thuê không?".
5. **Phát hiện mẫu hình:** 3 deal liên tiếp không có xác nhận từ
   khách → trừ điểm broker (cả 3 cách giải thích — không chăm
   khách, deal không thật, hay dặn khách đừng xác nhận — đều là
   red flag).
6. **Chế tài cắn vào dòng lead:** điểm uy tín → thứ hạng proposal
   → lượng lead; công nợ commission → khoá reserve/submit. Tài
   sản thực thi thật sự là GIÁ TRỊ CỦA DÒNG LEAD.
**Điểm yếu nói thẳng:** lúc khởi động lạnh, dòng lead còn mỏng
nên chế tài yếu nhất đúng vào giai đoạn đầu. Ba lớp đỡ: beta 3
tháng FREE (chưa có gì để né — thói quen xác nhận hình thành và
tỷ lệ xác nhận đo được trước khi tiền bắt đầu chạy); nhóm broker
đầu Khanh quen biết trực tiếp; số lượng ít nên Khanh đối chiếu
tay được. Thông đồng hai phía để cùng im lặng thì không hệ thống
off-platform nào diệt tuyệt đối được — phòng thủ là làm phần
thưởng của việc giấu (20% của một deal) nhỏ hơn nhiều so với giá
trị ở lại hệ thống.

## 4C. ĐỘNG LỰC PHÍA KHÁCH: HỒ SƠ THUÊ NHÀ + REVIEW XÁC THỰC (ý của Khanh 31/10 17:31 — đang thảo luận, chờ chốt chi tiết)
Ý của Khanh: dùng chính records trong Mini App để motivate
khách — hồ sơ hành trình của khách (brief, căn đã xem + debrief,
booking, deal, hạn hợp đồng) được lưu thành **"Hồ sơ thuê nhà"**
của chính họ, và records đó là ĐIỀU KIỆN để **review căn đã
thuê và broker liên quan** — đóng góp ngược lại cho cộng đồng.
Vì sao cơ chế này mạnh: nó vá đúng điểm yếu nhất của trục xác
nhận ở mục 4B — phía khách vốn "không có lý do giấu" nhưng cũng
ít lý do để xác nhận. Review xác thực biến xác nhận từ "giúp
platform thu tiền" thành **xây tài sản của chính khách**:
1. **Quyền lên tiếng có trọng lượng:** chỉ khách có record thật
   (đã book/đã xem/đã ở qua hệ thống) mới review được. Review
   của họ là review đã xác thực — thứ Facebook không phân biệt
   được với seeding.
2. **Hồ sơ tích lũy dùng lại được:** lịch sử thuê có cấu trúc
   phục vụ gia hạn, lần thuê sau, và là bằng chứng lịch sử thuê
   của chính khách.
3. **Đóng góp cộng đồng:** review của khách này thành dữ kiện
   cho khách sau — đúng vòng "người trước giúp người sau".
Thiết kế review 2 lớp theo thời điểm biết-chắc:
- **Review broker — ngay sau deal:** đúng hẹn, trung thực mô tả,
  hỗ trợ lúc chốt. Chấm theo tiêu chí + text ngắn.
- **Review căn — sau ~30 ngày Ở:** đúng mô tả không, ồn/ẩm, chủ
  nhà thế nào, chi phí thật so với lúc rao. Review căn chỉ có
  giá trị sau khi đã sống thật — bot mời đúng mốc 30 ngày sau
  vào ở, 1 lần.
Hiển thị: trên thẻ proposal cho khách sau (nhãn dạng "Đã có
khách TrueNest ở — ★4/5 · ồn vào cuối tuần"); điểm review chảy
vào điểm hồ sơ broker (thực hiện hoá G8); review căn gắn vào
canonical của căn ở Radar (G9 nâng cấp từ comment thô thành
review có cấu trúc sau khi ở).
Chống bịa & tranh chấp: verified-only theo record, 1 review
cho 1 record; hiển thị công khai ẨN DANH ("Khách đã ở căn này —
10/2026"); broker được phản hồi 1 lần dưới review về mình;
tranh chấp → Khanh duyệt tay ở MVP.
Nói thẳng hai giới hạn: (1) với broker của chính deal đó, ẩn
danh chỉ TƯƠNG ĐỐI — họ biết khách thuê là ai; khách phải được
báo trước review của mình sẽ hiển thị thế nào trước khi viết.
(2) Cold start chưa có review nào — nhưng hồ sơ cá nhân vẫn có
giá trị trước, review là lớp cộng thêm.
Điểm nối vào flow: chạm xác nhận "đã nhận nhà" (S9b điểm 3) là
điểm MỞ quyền review — lời mời xác nhận kèm đúng 1 dòng: "Xác
nhận này mở quyền review căn và môi giới của bạn cho cộng đồng."

## 5. Hợp đồng giao việc 2 bot

| Mốc | Bot sale (khách) | Backend | Linh (broker) |
|---|---|---|---|
| S3 | Im lặng; báo khi có proposal | Broadcast/reserve/submit/ranking | Broker reserve + submit trong 1h |
| S3b | Đặt kỳ vọng (ở S2) + thẻ chi phí thật 1 lần + cảnh báo lệch sớm khi có dữ kiện | Tính thẻ từ Radar 30 ngày; phát hiện ô khan hiếm | — |
| S7 | Set availability trong Mini App Book a meeting; nhận thông báo theo từng booking; huỷ booking nếu cần | Mở availability ẩn danh cho broker có căn được tick; khoá slot theo thời gian thực khi có booking; chạy vòng book 1 giờ + nhịp remind | Broker tự book 1 block liên tục cho các căn của mình (book = cam kết) |
| S5 | Xác nhận release theo từng booking | Release contact cho broker vừa book + tạo client scoped theo booking trong CRM của broker đó | Nhận thẻ khách kèm phạm vi buổi gặp đã book |
| S9 | Gom comment từng căn | Lưu feedback theo listing; lỗi huỷ phía broker → trừ độ tin cậy | Nhận tóm tắt debrief (không kèm thông tin ngoài căn của mình) |
| S10 | Bộ đàm phán + xác nhận chốt | deal + nhật ký hành trình; đối chiếu 2 phía | Broker xác nhận chốt; nhận yêu cầu commission khi khớp |

## 6. Concierge — NGOÀI LUỒNG CHÍNH (Khanh chốt 16:40)
Mô hình chọn-căn làm concierge không còn cần cho luồng chính:
căn của broker nào thì broker đó dẫn xem. Spec concierge cũ (phí
250–300K/căn, platform giữ 50K) giữ như phương án dịch vụ phụ để
dành — chỉ cân nhắc mở khi phát sinh nhu cầu thật ngoài proposal
pool. Không build ở MVP; câu hỏi hoàn tiền concierge theo đó moot.

## 7. Góp ý của Tana — trạng thái ở v3
- **G3 (tách nhịp pack S8): ĐÃ ÁP DỤNG** — xem S8.
- **G4 (chọn-căn thay chọn-broker): ĐÃ THÀNH LUẬT** — nguyên tắc 4.
- **G2 (bot làm trung gian lịch): ĐÃ CHẾT** — Book a meeting thay
  thế hẳn; bot không còn đứng giữa việc xếp lịch (nguyên tắc 6).
- **G6 phần còn hiệu lực:** huỷ/bait (tới nơi báo căn đã thuê) bị
  trừ độ tin cậy broker qua debrief S9. (Phần "bắt buộc cam kết
  tình trạng căn ở submit" đã bị Khanh bác 16:51.)
- **Chờ Khanh duyệt từng ý (chưa phải luật):**
  - G1. Debrief 2 tầng: 1 chạm bắt buộc ngay sau từng căn ([Ưng]
    [Không ưng] [Có thể chốt]) + tầng sâu tuỳ chọn bằng voice
    note/ảnh — giảm nguy cơ khách bỏ debrief dài ở S9.
  - G5. Chạm "đã nhận nhà chưa" đúng ngày vào ở + ảnh chìa khoá/
    trang đầu HĐ — bằng chứng commission chắc nhất.
  - G7. Học tiêu chí ngay khi khách bỏ qua 3 căn liên tiếp cùng
    một lý do ở S4 — hỏi chỉnh brief tại chỗ, đừng chờ căn 30.
  - G8. Điểm broker = tổ hợp đo từ chính hành trình (tốc độ
    submit, độ đúng căn qua debrief, tỉ lệ chốt, đánh giá sau
    deal) — đóng vòng cho "điểm hồ sơ" dùng trong ranking.
  - G9. Comment khách về căn: chia cho broker dạng đã lọc SAU khi
    khách quyết với căn đó; gom dài hạn chảy về Radar.

## 8. Trạng thái build & thứ tự làm nốt
- ✅ S0; khung S1/S2 (cần: lưu brief xuống DB; số insight thật từ
  Radar thay placeholder).
- ⛔ Chặn chạy thật (thuộc Khanh): token BotFather cho bot sale;
  domain thật cho Mini App (form + Book a meeting).
- 🔨 Chưa build, theo thứ tự phụ thuộc: broadcast/reserve/submit/
  ranking (tái dùng feat_match.py) → S4 review UI → S3b thẻ chi
  phí thật (đọc Radar) → S6 tick căn xuyên broker → S7 Book a
  meeting (lưới availability + book block + vòng 1 giờ + remind
  0/30/50) → S5 release theo booking + trang "Ai đã nhận contact"
  → S8 pack 2 nhịp → S9 debrief + kho feedback theo listing →
  S10 bộ đàm phán + xác nhận chốt → lưới follow-up/đối chiếu/thu
  commission → S13 renewal.
- ❓ Chờ Khanh chốt: tên bot sale; khách xem trực tiếp inventory
  hay chỉ qua broker; ghim bản đồ vs ảnh chụp bản đồ (vị trí căn
  nay chỉ phục vụ gợi ý hiển thị ở S7 — street/khu có thể đủ cho
  MVP).
- Giá đã chốt: beta 3 tháng free; match thường free; hoa hồng
  deal 30% (thay mức 20% cũ — chốt tỷ lệ tại Mục 10, Ý 4; cơ chế
  giảm tỷ lệ khi khách xác nhận ở 4B.1 ĐANG THẢO LUẬN, chưa chốt —
  xem trạng thái ở đầu mục 4).

## 9. Truy vết — các cơ chế ĐÃ CHẾT, không còn trong luồng
- "Phòng chờ" + nội dung nhỏ giọt theo lịch (v1) — Khanh bác 16:28.
- Luật chọn 1 broker trước khi xem (spec 16/10) — thay bằng
  chọn-căn, Khanh chốt 16:40.
- Cam kết lịch bắt buộc ở submit + huy hiệu lịch ở S4 — Khanh bác
  16:51 (nguyên tắc không thêm friction).
- Draft itinerary + máy tối ưu lịch (gom cụm, nearest-neighbour,
  hoán block, SLA xác nhận 1 giờ kiểu dispatch) — thay bằng Book
  a meeting, Khanh chốt 16:58.
- Đề xuất nhắc broker sau ~24h — thay bằng vòng book 1 giờ, 17:01.
- Bản rút gọn "release sớm rồi hai bên tự đi hẳn" (thảo luận
  16:55) — không chốt; bản chốt giữ release SAU booking và giữ
  trục ghi log/xác nhận/commission.

---

## 10. CHỐT PHIÊN HỎI TỪNG Ý 31/10–01/11 — Ý 1 ĐẾN Ý 8 (gom 01/11)

Nguồn: nhật ký 2026-10-31 và 2026-11-01 (phiên hỏi từng ý, Khanh phán
từng điểm, đa số qua popup). Mục này là nguồn chuẩn cho 8 mảng dưới
đây; khi mâu thuẫn với phần trước của file này hoặc spec 16/10, mục
này thắng. Tiền đề đã chốt tối 31/10 và dùng xuyên suốt mục này: luật
gốc ghi nhận deal (broker báo chốt thì tính, khách báo gì không quan
trọng) và giá ghi nhận + căn cứ tính hoa hồng theo broker báo; 6 điểm
xử lý lệch nhau; nguyên tắc hệ thống gánh phức tạp (mục 0, nguyên tắc
12 — broker chỉ thấy chat + nút bấm, điểm mù phải nói thành lời kèm
đường sửa).

### Ý 1 — PHÂN PHỐI (chốt 23:17 31/10)
- Khách vào bot bằng đường **cold reach từ lead của Radar**; sau khi
  flow ổn định mới đăng bài quảng cáo.
- Brief của khách cold-reach được **điền sẵn từ chính bài đăng của
  họ** (analysis của Radar đã cấu trúc sẵn nhu cầu) — khách vào bot
  là xác nhận brief, không bắt đầu từ 0.
- Outreach semi-automated theo luật cũ: AI soạn, người gửi, chỉ lead
  thật sự liên quan.
- Còn mở ở mức chi tiết build (chưa phán): kênh reach cụ thể theo
  từng lead và ai là người gửi.

### Ý 2 — ONBOARDING + XÁC THỰC BROKER (đóng toàn bộ)
**2.1 Cửa vào (chốt 23:24–23:28 31/10, bản sửa):** mở đăng ký qua
Linh + xác thực số điện thoại. Chất lượng chặn ở **cổng submit bằng
điểm listing (CHẶN CỨNG) + cơ chế reserve**; điểm listing tính ngay
khi căn vào kho Linh; bị chặn phải kèm đúng chỗ thiếu + cách sửa ngay
trong chat. "Mời chọn lọc" đổi vai thành **thứ tự outreach phủ ma
trận cầu**, không phải điều kiện vào. Cơ sở: broker trong các group
mục tiêu đều đã có sẵn tài khoản Telegram — cửa vào qua Linh không có
rào cản cài app phía broker.
**2.2 Xác thực tăng dần theo mức tiền (chốt 23:39 31/10; mốc giấy tờ
điều chỉnh theo 4.1):** neo danh tính = **số Telegram qua nút share
contact**; số pitch khác số Telegram thì ghi phụ, không bắt trùng.
**CCCD + tài khoản ngân hàng trùng tên** chỉ đòi tại lúc broker báo
chốt **deal đầu tiên có thu tiền** (theo 4.1), lý do nói thành lời:
"công ty cần hồ sơ để xuất hoá đơn đối soát"; việc đòi giấy tờ chạy
**song song** với nghĩa vụ trả, KHÔNG phải điều kiện công nhận nợ
(nợ sinh từ deal theo luật gốc). Nhắc tối đa 2 lần; thiếu → hàng chờ
Khanh xử tay (Ý 8).
**2.3 Chống nhiều tài khoản / giả danh (chốt 23:43 31/10):** 1 số
Telegram = 1 tài khoản; trùng CCCD → **hợp nhất hồ sơ**, luật hợp
nhất công bố trước. **KHÔNG có án cấm/khoá tài khoản** ("mình ko cấm
dc") — hậu quả duy nhất là hợp nhất hồ sơ + Khanh xem xét. Căn trùng
giữa 2 tài khoản (CHỐT TẠM — "tạm thế đã", xem lại khi có dữ kiện
thật): không phạt, gắn nhãn **"liên kết kho"**; trong một brief, một
căn chỉ được submit bởi đúng 1 tài khoản.
**2.4 Onboarding dạng duyệt từng căn (chốt 03:23 01/11):** Linh đối
chiếu số neo/số pitch với kho cung Radar; nếu khớp, mở lời bằng danh
sách căn đã thấy họ rao, kèm **câu minh bạch bắt buộc** là căn đến từ
bài rao công khai của chính họ. Mỗi căn phải **duyệt chi tiết** từ
bản nháp Radar điền sẵn, kèm lựa chọn [Còn trống] [Đã thuê] [Không
phải của tôi]; duyệt xong mới vào kho Linh và tính điểm listing ngay.
Căn chưa duyệt nằm hàng chờ; Linh chỉ nhắc duyệt khi có brief khớp.
Không khớp số nào → luồng onboarding thường.
**2.5 Điểm hồ sơ khởi điểm (chốt 10:25 01/11): TRUNG LẬP THUẦN,
không thử việc** — broker mới bắt đầu ở điểm hồ sơ trung vị; điểm
thật tích lũy từ hành vi thật ngay từ đầu; cổng điểm listing tại
submit áp độc lập.
**2.6 Đòn bẩy giấy tờ deal 2 (chốt 10:51 01/11): KHÔNG gắn đòn bẩy**
— giữ nguyên 2.2 (nhắc tối đa 2 lần, thiếu → hàng chờ Khanh), không
tạm dừng reserve của broker chưa đủ hồ sơ.

### Ý 3 — ZALO PHÍA BROKER (đóng toàn bộ 01/11)
- **Nhóm Zalo là nơi nguồn hàng của broker lưu thông; bridge forward
  là đường nạp hàng chính phía Zalo.** Outreach mời vào Linh + check
  số là vai phụ; hội thoại/vận hành vẫn ở Telegram.
- Trạng thái nền: thiết kế receive-only đã được Khanh duyệt 17/10;
  code đã build trên branch `feat-zalo-bridge` (pairing ZN-XXXXXX
  dùng 1 lần, hạn 15 phút; /linkzalo; bridge nhận DM 1:1 bằng nick
  phụ chuyên dụng, rate limit 20 tin/phút/người gửi); Bridge V2 build
  31/10 lưu qua đường chung `bridge_save.py` dạng DRAFT. Còn treo để
  chạy live end-to-end: Khanh quét QR đăng nhập nick nhận phụ 1 lần
  + đăng ký handler vào bot.py trên main.
- **Hàng forward = BẢN NHÁP CHỜ DUYỆT như bản nháp Radar (2.4)**
  (chốt 11:06): bridge parse xong chỉ là bản nháp trong Linh; broker
  duyệt chi tiết mới vào kho và tính điểm listing qua cổng submit;
  không vào thẳng luồng submit như hàng tự nạp.
- **Ghi nguồn gốc nội bộ** (chốt 11:07): nguồn forward Zalo + nhóm/
  người đăng gốc nếu parse được; không hiển thị cho khách; **broker
  bấm duyệt = đứng tên chịu trách nhiệm** về căn đó. Dùng cho đối
  chiếu căn trùng/liên kết kho (2.3), truy vết hàng có vấn đề, dữ
  kiện hồ sơ broker.
- **Check số Zalo** (chốt 11:50): chỉ dùng đối chiếu nội bộ + làm
  kênh nhắc phụ phía broker (vd brief khớp đang chờ mà broker im
  lặng trên Telegram); không hiển thị cho broker, không điều kiện hoá
  gì. Kỷ luật kỹ thuật: lệnh tra chạy trên Zalo CHÍNH của Khanh →
  nhịp chậm, chỉ tra khi có lý do cụ thể, không quét ồ ạt; "không tìm
  thấy" ≠ "không có Zalo" (người dùng tắt tìm qua SĐT được).

### Ý 4 — PHÁP LÝ (đóng toàn bộ 5/5, 01/11)
**4.1 Thu tiền (chốt 11:57):** chỉ thu commission khi **đã có pháp
nhân + rà soát pháp lý xong**; không thu qua cá nhân trong giai đoạn
validate. Lưu ý: chưa có dữ kiện Khanh đã lập pháp nhân cho TrueNest
hay chưa. Trong giai đoạn chưa thu tiền, deal chốt không phát sinh
nghĩa vụ hoá đơn — mốc đòi CCCD ở 2.2 gắn với deal đầu tiên CÓ THU
TIỀN.
**Tỷ lệ commission (chốt 13:07): 30% tính trên hoa hồng broker thực
nhận từ chủ nhà, áp ngay từ deal thu phí đầu tiên** — thay mức 20%
cũ của spec 16/10. (Tiền lệ thị trường Khanh nêu: phía dẫn khách
trong co-broke thực tế được chia 50%; phương án giữ 20% giai đoạn
validate và phương án 50% đều không chọn.) Mốc bắt đầu thu vẫn theo
4.1.
**4.2 Luật chơi điện tử (chốt 13:42): CỔNG CỨNG 1 LẦN** — broker
chưa bấm đồng ý luật chơi thì chưa submit được căn đầu tiên; khách
chưa đồng ý thì chưa release contact lần đầu. Lưu vết: tài khoản +
thời điểm + phiên bản luật. Luật đổi điểm trọng yếu (tỷ lệ %, luật
ghi nhận deal) thì xác nhận lại đúng điểm đổi, không bắt đồng ý lại
toàn bộ. Nội dung luật chơi gom toàn bộ luật đã chốt hai phía (deal
theo broker báo chốt, giá theo broker, commission 30%, trùng CCCD
hợp nhất hồ sơ, căn trùng = liên kết kho, hàng forward duyệt là chịu
trách nhiệm, submit bị chặn kèm lý do cụ thể, không án cấm tài
khoản; phía khách: release theo từng booking có phạm vi + log xem
lại được, câu trả lời sau buổi xem dùng cho hồ sơ và quyền review;
cả hai phía: nguyên tắc trách nhiệm 4.5).
**4.3 Lưu CCCD (chốt 13:50): chỉ lưu số CCCD + họ tên, KHÔNG lưu
ảnh.** Có tranh chấp thật thì broker xuất trình để xem tại lúc đó,
xem xong không lưu.
**4.4 Consent release contact (chốt 13:54): gộp vào hành động mở
vòng Book a meeting** — trước khi khách đăng availability, bot báo
rõ đúng 1 câu (broker của các căn khách chọn xem sẽ nhận SĐT của
khách để liên hệ buổi gặp, trong phạm vi buổi đã book); bấm tiếp tục
= đồng ý cho vòng đó. KHÔNG thêm nút đồng ý riêng mỗi vòng. Từng lần
release vẫn lưu vết riêng (booking nào, broker nào, thời điểm) và
khách xem lại được qua "Ai đã nhận contact của tôi". Giới hạn nói
thẳng: số đã release không thu hồi ngược được; booking huỷ thì
release đóng về sau.
**4.5 Nguyên tắc trách nhiệm (chốt 13:56): ghi HAI CHIỀU trong luật
chơi** — platform là nền tảng giới thiệu/kết nối, chịu trách nhiệm
đúng phần của mình (dữ kiện hành trình do hệ ghi: booking/release/
debrief; cơ chế đối chiếu khi hai bên lệch; xử lý vi phạm luật chơi
bằng điểm hồ sơ + hàng chờ Khanh xử tay); KHÔNG phải một bên của hợp
đồng thuê (hợp đồng là khách ↔ chủ nhà/broker; tiền thuê/cọc đi
trực tiếp, platform không ôm giao dịch) và không bồi thường thay bên
kia. Disclaimer một chiều "platform không chịu trách nhiệm gì hết"
bị bác.

### Ý 5 — GATE THÀNH CÔNG CHO LAUNCH (đóng toàn bộ 4/4)
Các ngưỡng dưới đây là đề xuất của Tana được Khanh duyệt, **chưa có
dữ kiện vận hành bot để neo** — đối chiếu lại khi có số thật.
**5.1 Gate cung (chốt 13:59): mức vừa** — mở nhận khách thật khi có
**10 broker kích hoạt** (đã đồng ý luật chơi theo cổng 4.2 + có ít
nhất 1 căn qua cổng điểm listing), **≥50 căn đạt chuẩn**, phủ **3
khu vực cầu cao nhất**: Ngũ Hành Sơn, Sơn Trà, Hải Châu (căn cứ số đo
digest cầu 31/10, n=83 lead thật: NHS 31, Sơn Trà 25, Hải Châu 16;
căn hộ 58/83).
**5.2 Gate phễu cầu (chốt 16:24): GATE TỪNG TẦNG trên 30 brief thật
đầu tiên** sau gate cung, mọi mốc đọc từ records hệ (brief đã xác
nhận ở S2 → proposal trong 72 giờ → ≥1 booking trong vòng book → buổi
xem diễn ra thật qua Q0 hai bên): **≥50% brief có proposal ≤72h,
≥30% brief có booking, ≥20% brief có buổi xem thật**. Rớt tầng nào
chẩn đoán tầng đó.
**5.3 Gate deal (chốt 16:37): ≥3 deal thật trong 90 ngày** kể từ
brief thật đầu tiên sau gate cung. Deal đếm theo luật gốc (broker
báo chốt mới tính). Vì 4.1 chưa thu commission trước pháp nhân nên
gate đo deal, không đo doanh thu.
**5.4 Kill/pivot (chốt 16:49): pivot theo tầng trước** — rớt tầng
nào của gate 5.2/5.3 thì sửa đúng tầng đó 1 vòng (proposal rớt → sửa
cung/onboarding; booking rớt → sửa vòng book; có buổi xem mà không
ra deal → sửa matching/chất lượng căn); **chỉ kill hướng bot sale
khi cùng một tầng rớt 2 cửa sổ liên tiếp sau khi đã sửa**.

### Ý 6 — AN TOÀN BUỔI XEM (đóng toàn bộ 4/4)
Nền đã có trong khung: pack 2 nhịp (S8) kèm checklist chống scam 60
giây + Q0 hỏi cả hai bên ngay sau buổi xem.
**6.1 Hiện diện (chốt 16:50): check-in/check-out TỰ NGUYỆN trong
bot** — khách bấm "Đã tới" / "Đã xong" trong chat (2 chạm, không vị
trí, không bắt buộc); quá giờ block 45 phút mà chưa bấm xong → bot
hỏi thăm đúng 1 tin. Mốc check-in nuôi đối chiếu Q0.
**6.2 Báo sự cố (chốt 16:51): HAI LỚP** — ca thường (trễ hẹn, dẫn
lệch căn, broker không tới...) vào hồ sơ broker + hàng chờ Khanh xử
tay; ca khách đánh dấu **lừa đảo hoặc mất an toàn thì alert Khanh
NGAY** + bot hướng dẫn khách tại chỗ (rời buổi xem, không trả tiền
gì tại chỗ). Không tự động phạt broker — phân xử vẫn là Khanh.
**6.3 Tiền tại buổi xem (chốt 16:51): LUẬT CỨNG áp cho mọi buổi
xem** — pack ghi thẳng "chưa có hợp đồng hoặc biên nhận rõ ràng thì
không trả bất kỳ khoản nào tại buổi xem"; bot nhắc lại trong debrief
khi khách báo đang tiến tới chốt.
**6.4 No-show (chốt 16:56): mẫu hình HAI PHÍA** — no-show của phía
nào ghi vào hồ sơ phía đó (khách lẫn broker); ca đơn lẻ không hậu
quả; **≥3 lần/90 ngày thì hiện cho Khanh quyết, không phạt tự động**.

### Ý 7 — CHỦ NHÀ NHƯ PHÍA THỨ BA (đóng ở điểm nền duy nhất)
**7.1 (chốt 17:57): chủ nhà NGOÀI HẲN** — hệ chỉ có hai phía
khách–broker; chủ nhà không tồn tại trong dữ kiện của platform; mọi
thông tin về chủ nhà (giá chủ nhà chấp nhận, hoa hồng chủ nhà trả,
quan hệ với căn) đều là **lời broker, broker tự chịu trách nhiệm**
theo luật chơi. Không xác thực chính chủ, không điểm chạm chủ nhà
nào trong hệ bot sale (spec owner-verification 2026-10-06 thuộc
hướng web cũ, không mang sang). Điểm mù của luật gốc (deal + giá
theo broker báo, không đối chiếu phía chủ) giữ nguyên như một đánh
đổi đã biết và chấp nhận. Căn trùng giữa các broker vẫn xử theo 2.3
(liên kết kho) + luật chọn-căn.

### Ý 8 — VẬN HÀNH KHI KHANH LÀ NÚT CỔ CHAI (đóng toàn bộ)
**8.1 Nhịp xử lý hàng chờ (chốt 17:58): DIGEST MỖI SÁNG** — toàn bộ
ca trong hàng chờ xử tay (lệch cứng sau hỏi lại, ca ăn tiền khách
nói đã chốt/broker phủ nhận, thiếu CCCD sau 2 lần nhắc, mẫu hình
Q0/no-show, báo sự cố thường) gom thành **đúng 1 tin mỗi sáng**,
Khanh xử trong ngày; không alert ngay theo ca, kể cả ca ăn tiền.
Ngoại lệ duy nhất còn alert ngay: ca lừa đảo/mất an toàn tại hiện
trường theo 6.2 (alert vì an toàn của khách tại chỗ, không phải nhịp
xử lý hàng chờ).
**8.2 Ca treo (chốt 18:32): CHỈ NHẮC LẠI THEO TUỔI** — ca chưa xử
lý vào lại digest sáng hôm sau kèm số ngày đã chờ; hệ **không tự kết
luận, không tự đóng ca sau một hạn nào, không thắt/tạm dừng nhận
brief mới vì tồn đọng**. Ca chỉ rời hàng chờ khi Khanh xử lý. Các
trạng thái bảo vệ đã chốt (vd ca lệch cứng giữ "đang đối chiếu" +
đóng băng follow-up tự động của căn liên quan) giữ nguyên trong lúc
chờ.
**8.3 Phán quyết đề xuất (chốt 18:33): Tana soạn sẵn phán quyết đề
xuất cho từng ca** trong digest — mỗi ca gồm dữ kiện hai phía/dữ
kiện hành trình hệ đã ghi, đúng 1 dòng kết luận đề xuất và căn cứ
ngắn theo luật đã chốt; Khanh **duyệt / bác / sửa ngay trong
digest**. Chỉ phán quyết của Khanh mới có hiệu lực; đề xuất không tự
thành kết luận (không duyệt thì ca vẫn treo theo 8.2).

### PHẦN CÒN MỞ SAU PHIÊN (không thuộc Ý 1–8 — giữ nguyên trạng thái)
- **Trục thu tiền commission chi tiết** (ngoài tỷ lệ 30% ở Ý 4 +
  luật gốc + giá theo broker đã chốt): biên bản hành trình làm căn
  cứ đòi tiền, broker xác nhận số hoa hồng thực nhận, lưới follow-up
  7/14/30, warning 1/2/3, thu qua STK + bill + Khanh duyệt, khoá
  reserve/submit khi công nợ, cơ chế giảm tỷ lệ khi khách xác nhận
  deal (4B.1) — CHƯA CHỐT.
- **Xử lý im lặng** điểm 1, 2, 3, 5, 6 (mục 4B) — chưa bàn từng
  điểm; riêng điểm 4 cũ đã bị luật gốc lật (broker báo chốt + khách
  im lặng vẫn tính deal).
- **4C** hồ sơ thuê nhà + review xác thực — ý của Khanh, chờ chốt
  chi tiết. **S9b** nhịp follow-up sau debrief và **2C** bản đồ Mini
  App phía khách — đề xuất của Tana, chưa chốt toàn bộ.
- **Cổng điểm listing** — khung chặn cứng đã chốt (Ý 2.1); thành
  phần điểm chi tiết + ngưỡng cụ thể còn để thiết kế.
- **Đặt tên platform/domain** và **web front door** — chưa phán.
- Chi tiết build của Ý 1: kênh reach theo từng lead + ai là người
  gửi.
