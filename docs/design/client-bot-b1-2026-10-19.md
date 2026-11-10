# Đặc tả B1: bot khách thuê và các phần tận dụng từ RentInDanang

Ngày viết: 19/10/2026 (giờ Việt Nam), sửa lần 2 cùng ngày để bắt đầu dựng được ngay.
Trạng thái: **chờ Khanh duyệt (bước B2)**. Chưa có dòng code nào của bot khách.

Nhãn: [XM] đã xác minh bằng đọc mã hoặc đo · [NG] nghi ngờ có căn cứ · [CK] chưa kiểm.

Nguồn: hai đặc tả bot khách và ghép khách thật (16/10), kiểm kê RentInDanang (19/10), bảng so
hai bộ đọc yêu cầu khách, bản chấm tay 38 yêu cầu thật, và mã TrueNest trên cây gộp (19/10).

---

## Đọc 2 phút

**Khách thuê đi qua 7 bước:**
1. Mở bot khách, đọc một câu: miễn phí, liên hệ chỉ đưa cho môi giới mình chọn.
2. Gõ yêu cầu tự do ("Cần 2PN Sơn Trà dưới 15tr, vào đầu tháng 11").
3. Bot đọc rồi hỏi lại chỗ thiếu hoặc chỗ nó không chắc, tối đa 3 câu, có nút bấm sẵn.
4. Bot hiện bản tóm tắt. Khách bấm Đăng.
5. Trong vài giờ, khách nhận một đường dẫn: tối đa 3 nhóm căn "Môi giới 1/2/3", mỗi nhóm ≤ 5 căn.
6. Khách bấm "Chọn môi giới này". Lúc này mới xin số điện thoại.
7. Sau 3 ngày bot hỏi "đã đi xem nhà chưa?".

**Môi giới đi qua 5 bước** (phần lớn đã có, đang chạy cho yêu cầu giữa môi giới với nhau):
1. Thấy bài "CẦN TÌM NHÀ" trong nhóm, không có tên hay số của khách.
2. Bấm giữ chỗ (3 suất, mỗi suất 60 phút).
3. Chọn tối đa 5 căn của mình trên mini app.
4. Nếu được chọn: nhận tên, số, yêu cầu; khách tự vào danh sách khách của mình.
5. Nếu không được chọn: nhận "khách đã chọn môi giới khác".

**Khanh cần làm trước khi dựng:**
- Tạo bot mới bằng BotFather, lưu token vào một tệp riêng trên máy chạy (không gửi qua chat).
- Trả lời 6 câu chặn đường (mục 13, ký hiệu ★): tên và ngôn ngữ bot, ai được nhận yêu cầu,
  khi nào xin số điện thoại, ghép theo khoảng số phòng, nhiều khu, dùng chung dữ liệu.
- Lượt đầu (bộ đọc) bắt đầu được ngay, không cần chờ câu nào.

---

## 0. Một trang

Người thuê nhắn bot riêng: "Cần 2PN Sơn Trà dưới 15tr, vào đầu tháng 11, có ban công". Bot đọc, hỏi lại chỗ thiếu, rồi đăng yêu cầu lên nhóm môi giới. Bài đăng không có tên hay liên hệ của khách. Tối đa 3 môi giới giữ chỗ, mỗi người đề xuất tối đa 5 căn của mình. Khách nhận **một trang gợi ý**, các căn nhóm theo "Môi giới 1/2/3" (ẩn danh, có điểm uy tín). Khách chọn **một môi giới**. Chỉ môi giới đó nhận tên và SĐT khách; khách vào danh sách khách của họ, ở trạng thái "đã gửi tin".

Song song, hệ thống chạy ngầm "nếu tự tìm trong kho thì ra căn nào", ghi lại để đo, chưa cho khách xem. Đó là bậc 1. Khi kho đủ dày và qua cổng (mục 8), mới bật cho khách tự xem căn: bậc 2.

Ngoài bot khách, B gồm thêm bốn phần Khanh đã chọn 19/10: báo khi có căn khớp; trang gợi ý (mở rộng `/s/`); giá thị trường; web listing công khai. Thêm dashboard admin cho số liệu nhu cầu.

---

## 1. Đã có trong TrueNest, dùng lại [XM]

| Phần | Đang có | Dùng cho B |
|---|---|---|
| Đăng nhóm | Bot Linh đăng bài "🔍 CẦN TÌM NHÀ" vào nhóm môi giới; không tên, không SĐT khách; bài tự sửa thành "ĐÃ ĐÓNG"; yêu cầu tự đóng sau 7 ngày | Dùng nguyên, đổi dòng "Môi giới: @…" thành "Nguồn: khách TrueNest". Bot Linh vẫn là bot đăng, vì bot khách không ở trong nhóm |
| Giữ chỗ | 3 suất, mỗi suất 60 phút, hàng chờ, nhả suất khi hết giờ; từ chối người còn nợ phí, người bị cấm đề xuất 7 ngày, người không có căn nào đạt điểm ≥ 40 | Dùng nguyên |
| Đề xuất | Môi giới chọn tối đa 5 căn của mình trên web app; máy chủ chấm lại điểm và kiểm quyền sở hữu | Dùng nguyên |
| Luật ghép | Một hàm chung cho bot và web: lọc cứng (giá ≤ trần, số phòng **bằng đúng**, khu theo phường hoặc quận cũ, loại nhà **bằng đúng**); điểm phòng 40 / giá 30 / khu 20 / ảnh 10; nhân theo độ đầy đủ và độ mới; ẩn tin không ảnh, tin chưa xác nhận quá 60 ngày, tin rẻ hơn 80% mức sàn | Dùng nguyên cho chạy ngầm; phần số phòng cần sửa (mục 3.3) |
| Báo chủ động | Môi giới gói Pro, hoặc gói miễn phí còn lượt thử, được báo khi có yêu cầu khớp kho | Mở cho yêu cầu khách |
| Hàng đợi tin | Bảng tin chờ gửi, bot Linh đọc định kỳ và gửi | Bot khách đẩy việc cho bot Linh qua đây (cần cột "bot nào gửi", mục 14) |
| Trang gửi khách `/s/` | Token, hạn 30 ngày, form đặt lịch tạo lịch "chờ xác nhận", báo tin sai, giới hạn 3 lần/10 phút | Nền giao diện của trang gợi ý, nhưng **bảng riêng** (mục 4) |
| Lộ liên hệ | Chỉ khi hai bên đồng ý | Đổi: khách chọn môi giới là đồng ý |

**Khác chỗ quan trọng** [XM]:
- Hôm nay mỗi yêu cầu ghép **bắt buộc** gắn một môi giới chủ và một khách của môi giới đó (hai cột không được để trống trong bảng). Khách thuê không có đường vào.
- Trang `/s/` cũng bắt buộc một môi giới chủ; trang gợi ý có căn của 3 môi giới nên không nhét vào bảng đó được.
- Mọi hàm xếp hạng hiện có chỉ xếp kho của **một** môi giới. Chưa có hàm "xếp toàn kho" cho chạy ngầm.
- Chưa có bot thứ hai, chưa có route công khai nào ngoài `/s/`.

---

## 2. Bot khách: luồng

1. **Mở bot**: chào một câu, nói rõ "miễn phí, liên hệ của bạn chỉ đưa cho môi giới bạn chọn".
2. **Nhập yêu cầu**: gõ tự do, hoặc bấm từng bước (ngân sách → khu → số phòng → ngày vào → thời hạn → thú cưng → khác).
3. **Đọc**: bộ đọc yêu cầu khách (mục 3). Thiếu hoặc không chắc ở ngân sách, khu, số phòng thì hỏi lại từng câu, tối đa 3 câu (danh sách ở 3.2).
4. **Giá thị trường** (nếu có số, mục 6): "2PN Sơn Trà thường 11–16tr, ngân sách của bạn hợp lý."
5. **Xác nhận**: tóm tắt kèm hai nút Đăng / Sửa.
6. **Đăng nhóm**: tạo yêu cầu; bot Linh đăng lên nhóm. Báo khách: "Đã gửi cho môi giới, mình báo khi có đề xuất."
7. **Nhận đề xuất**: báo khách khi đủ 3 môi giới, hoặc hết hạn chờ (Q4). Gửi một link trang gợi ý.
8. **Khách chọn môi giới** trên trang gợi ý hoặc trong bot. Xin SĐT ở đây nếu chưa có (Q3). Môi giới đó nhận tên, SĐT, yêu cầu và 5 căn đã đề xuất. Khách tự vào danh sách khách của họ, nguồn "bot khách", trạng thái "đã gửi tin". Các môi giới còn lại nhận "khách đã chọn môi giới khác", không lộ ai.
9. **Theo dõi**: sau 3 ngày hỏi khách "đã xem nhà chưa?". Phần chống gian lận hoa hồng theo đặc tả ghép khách thật mục 9, làm ở vòng sau.

Không có trong bậc 1: concierge, phí, khách tự lướt kho, đánh giá môi giới bằng sao.

**Chống spam phía khách** (đề xuất, chờ duyệt Q10):
- mỗi tài khoản Telegram chỉ một yêu cầu đang mở;
- tối đa 3 yêu cầu mỗi 7 ngày;
- tài khoản mới phải qua thêm một bước xác nhận [CK: Telegram không cho bot biết ngày tạo tài khoản; thay bằng: yêu cầu đầu tiên của một tài khoản chưa từng nhắn bot phải bấm thêm một nút xác nhận, và admin có lệnh chặn].

---

## 3. Bộ đọc yêu cầu khách

### 3.1 Đo được gì

Ba bộ đọc, chấm trên **cùng 38 yêu cầu thật** lấy ngẫu nhiên từ 988 lead Facebook (một người chấm tay). 31/38 bài viết bằng tiếng Anh (đếm theo đoạn đầu).

| Trường | TrueNest cũ (đúng / sai / bỏ trống) | RentInDanang | Bộ đọc gộp mới |
|---|---|---|---|
| Số phòng (24 bài có ghi) | 12 / **5** / 7 | 22 / 0 / 2 | 37 / 0 / 1 * |
| Ngân sách (32 bài có ghi) | 8 / 0 / 23 | 30 / 0 / 2 | 38 / 0 / 0 * |
| Khu vực (21 bài có ghi) | 8 / 0 / 13 | 18 / 0 / 3 | 36 / 0 / 2 * |
| Loại nhà (36 bài có ghi) | 29 / **6** / 1 | không có trường | 37 / 0 / 1 * |
| Ngày vào ở (18 bài có ghi) | không có trường | 8 / 0 / 9 | chỉ lấy chuỗi thô, chưa chấm |
| Thời hạn (26), thú cưng (7) | không có | không có | có trường, chưa chấm |

\* Số của bộ đọc gộp do bảng kiểm của chính lượt viết bộ đọc báo, và **đo trên đúng 38 bài đã dùng để viết nó**. Mẫu số cũng không khớp với hai cột kia (38 trên 32 bài có ngân sách). Kết quả tròn như vậy là dấu hiệu học thuộc đề, chưa phải bằng chứng. **Mẫu mới độc lập đang chấm, chưa có số.**

Chỗ đã xác minh:
- TrueNest cũ đọc ra "studio" cho **45/45** bài ghi "không thuê studio" trên cả 988 bài [XM]. Gốc: nó dùng bộ đọc lệnh lọc ngắn tiếng Việt của môi giới, cứ thấy chữ studio là ra 0 phòng.
- Bộ đọc gộp sửa được ca đó: 0/45 ra studio (bảng kiểm của lượt viết, chưa đo lại).

Tôi chạy thử bộ đọc gộp trên 10 câu tự viết (19/10) và thấy 4 lỗi [XM]:
- "within **200m** from the beach", "Size **45 m**" → ngân sách 200 triệu, 45 triệu. Chữ "m" (mét) bị hiểu là "million", rồi bộ đọc lấy số lớn nhất.
- "studio or 1 bedroom" → 0 phòng, loại "studio". Gặp bộ lọc cứng hiện tại thì khách chỉ thấy studio, mất hết căn 1PN.
- "My An, An Thuong or Son Tra" → chỉ giữ Sơn Trà, bỏ hai khu kia.
- "nuôi mèo" → không ra trường thú cưng. Ngoài ra "from the beach" bị lấy làm ngày vào ở.

Bộ đọc gộp đã được nối vào luồng thêm khách của môi giới trên một cây làm việc khác, chưa vào cây chính.

### 3.2 Bot khách hỏi lại khi nào

Luật chung: bot **luôn** hiện tóm tắt để khách xác nhận. Ngoài ra hỏi lại (nút bấm sẵn, tối đa 3 câu) khi:

| Trường | Hỏi lại khi | Câu hỏi mẫu |
|---|---|---|
| Ngân sách | trống; ngoài khoảng 2–80 triệu/tháng; số nằm sát chữ m/mét/m2/beach; có nhiều mức giá | "Ngân sách tối đa mỗi tháng của bạn là bao nhiêu?" |
| Khu vực | trống; chỉ ghi "Đà Nẵng"; nêu từ 2 khu trở lên; có câu "không ở…" | "Bạn muốn ở khu nào? (chọn được nhiều)" |
| Số phòng | trống; có khoảng ("1–2PN"); có studio cùng số phòng khác | "Bạn nhận căn mấy phòng ngủ? (chọn được nhiều)" |
| Loại nhà | có câu phủ định (không studio, không nhà nguyên căn) | xác nhận bằng nút |
| Ngày vào ở, thời hạn, thú cưng | trống hoặc chỉ có chuỗi thô | một màn nút, bỏ qua được |

Thứ tự hỏi theo mức ảnh hưởng tới lọc cứng: ngân sách → số phòng → khu.

### 3.3 Bộ lọc ghép so số phòng bằng đúng

Đã đọc mã [XM]: khách chỉ có **một** số phòng và **một** khu. Bộ lọc loại mọi căn có số phòng khác số đó. Bộ đọc gộp lưu cận dưới, kèm danh sách lựa chọn, nhưng bộ lọc không đọc danh sách. Hệ quả:
- "1–2PN" chỉ khớp căn 1PN;
- "studio hoặc 1PN" chỉ khớp studio (thêm cả loại nhà phải là studio);
- "2PN trở lên" chỉ khớp đúng 2PN;
- khách nêu 3 khu chỉ được ghép 1 khu.

Hai bộ lọc cũ khác trong mã ghép giữa môi giới (lọc cứng và chấm điểm riêng) không còn ai gọi, chỉ test dùng [XM]. Sửa ở hàm chung là đủ.

**Đề xuất (Khanh quyết ở Q7, Q8):**
- Lưu thêm danh sách số phòng khách nhận và danh sách khu.
- Lọc cứng: căn qua khi số phòng nằm trong danh sách, khu khớp một trong các khu.
- Studio trong danh sách nghĩa là cho phép loại studio, không ép loại nhà là studio.
- Điểm phòng 40 khi nằm trong danh sách.
- Khách cũ không có danh sách thì hành xử y như hôm nay.

**Cổng kiểm:**
- (a) test viết trước, phải đỏ trên mã hiện tại: "1–2PN thấy cả 1PN và 2PN", "studio hoặc 1PN thấy căn hộ 1PN", "3 khu thấy căn ở khu thứ ba";
- (b) chạy trên bản sao DB: mọi khách cũ ra **đúng y** danh sách căn và điểm như trước (so từng dòng, 0 khác biệt);
- (c) bot = web: cùng khách, cùng kết quả ở bot Linh và mini app;
- (d) phá thử: cho bộ lọc bỏ qua danh sách thì test (a) đỏ lại.

---

## 4. Dữ liệu mới

- **Yêu cầu khách**: mã; tài khoản Telegram của khách (chỉ máy chủ thấy); tên, SĐT (tuỳ Q3); các trường đã đọc, kèm danh sách số phòng và danh sách khu; văn bản gốc; ngôn ngữ; trạng thái mở / đã có đề xuất / đã chọn / đóng / hết hạn; giờ tạo, giờ hết hạn; yêu cầu ghép đã tạo; môi giới được chọn.
- **Yêu cầu ghép**: bảng hiện tại bắt buộc có môi giới chủ và khách [XM]. SQLite không bỏ được ràng buộc này nếu không dựng lại bảng. **Đề xuất "chủ ảo"**: một môi giới nền tảng cố định, cùng một hồ sơ khách ẩn cho mỗi yêu cầu.
  - Cổng: chủ ảo không xuất hiện trong bảng xếp hạng, số liệu, công nợ, nhắc việc, gói cước; test đối chiếu luồng cũ không đổi.
- **Trang gợi ý**: bảng riêng (token, mã yêu cầu, hạn), không dùng bảng trang `/s/` vì bảng đó bắt buộc một môi giới chủ [XM].
- **Chạy ngầm**: mã yêu cầu; giờ chạy; danh sách căn và điểm do hàm ghép chung trả trên toàn kho; không gửi đi đâu.
- **Sự kiện trang gợi ý**: mã trang, mã căn, loại sự kiện (mở / bấm căn / mở ảnh / chọn môi giới), giờ; không IP, không thông tin người.
- **Hàng đợi tin của bot khách**: riêng, hoặc thêm cột "bot gửi" vào hàng đợi chung (mục 14).

## 5. Trang gợi ý (mở rộng `/s/`)

- Một token cho mỗi yêu cầu khách. Hạn 30 ngày như `/s/`.
- Đầu trang tóm tắt yêu cầu. Sau đó là ba khối "Môi giới 1/2/3", mỗi khối tối đa 5 căn, mỗi căn có dòng "vì sao hợp": giá ✓, khu ✓, số phòng ✓.
- Nút **Chọn môi giới này** ở mỗi khối, hỏi lại một lần trước khi chọn.
- **Không có form đặt lịch trước khi chọn.** Form đặt lịch của `/s/` ghi tên và số khách vào lịch của môi giới, tức là lộ liên hệ trước khi chọn [XM đọc mã].
- Đo sự kiện kiểu `/for-you` của RentInDanang, sửa chỗ hỏng của bản cũ: lượt "mở" chỉ tính khi trình duyệt gọi về sau khi trang hiện. Máy xem trước link của Telegram hay Messenger chỉ GET, nên không bị tính.
- Không có tên người lạ trên trang (lỗi của /for-you RentInDanang).
- Không form "refine" ở bậc 1. Muốn sửa thì sửa trong bot, rồi đăng lại.
- Đủ 4 trạng thái: đang tải, chưa có đề xuất, lỗi mạng, hết hạn.

## 6. Giá thị trường

- **Bảng tổng hợp**: giá trung vị và khoảng 10–90% theo khu × số phòng, kèm n.
- **Nguồn A**: tin RentInDanang không trùng (8.902 tin, đo 19/10). Ghi rõ "giá chào trên Facebook, đến ngày X".
- **Nguồn B**: kho TrueNest. Tự bật khi một ô đủ n ≥ 10.
- **Ai xem**: dashboard admin thấy cả hai nguồn. Bot khách chỉ dùng câu "thường … đến …"; hiện cho khách hay không chờ Khanh quyết (Q5).
- Chỉ nhập bảng tổng hợp; không chép tin, không chép ảnh.

## 7. Báo khi có căn khớp

- **Bậc 1**: yêu cầu khách còn mở mà có căn mới khớp (điểm ≥ ngưỡng ghép) → báo **môi giới chủ căn**: "có khách đang tìm khớp căn của anh". Kèm nút giữ chỗ nếu còn suất. Cơ chế báo chủ động đã có, chỉ cần mở cho yêu cầu khách.
- **Bậc 2**: báo thẳng khách. Chỉ sau cổng mục 8.
- Lấy từ RentInDanang danh sách trường lọc và hai giới hạn: tối đa 20 tìm kiếm mỗi người, 10 lần lưu mỗi giờ. Phần gửi viết mới trong bot.

## 8. Cổng mở bậc 2 (khách tự xem kho), theo quyết định 19/10

- Chấm tay 15 yêu cầu thật: ít nhất 12 yêu cầu có căn đúng trong 5 căn đầu của chạy ngầm.
- Đã có gộp trùng xuyên môi giới (mục 10), và không căn nào chiếm quá 5% tổng số lần được gợi ý.
- Khanh duyệt.

## 9. Dashboard admin (mục "Quản trị", chỉ admin thấy, kiểm ở máy chủ)

1. **Tổng quan** = bản web của `/metrics`, dùng chung hàm tổng hợp với bot.
2. **Nhu cầu thị trường** = số gộp từ 988 lead Facebook: theo ngày, khu, khoảng ngân sách, số phòng. Không cột định danh. Ô nào dưới 10 lead thì gộp vào "khác". Ghi nguồn và ngày. Số lead đọc lại bằng bộ đọc gộp sau khi qua mẫu độc lập.
3. **Giá thị trường** (mục 6).
4. **Phễu**: yêu cầu → có đề xuất → khách mở trang → chọn môi giới → đặt lịch → đi xem → deal.
5. **Bot khách**: số yêu cầu, thời gian chờ đến đề xuất đầu tiên, tỉ lệ có đủ 3 môi giới, tỉ lệ khách chọn.

Theo luật repo: hub → trang con; ≤ 2 chạm; đủ 4 trạng thái; chụp 390 px.

## 10. Web listing công khai và gộp trùng xuyên môi giới (để sau B5)

Quyết định 19/10 của Khanh: căn qua gộp trùng thì lên web; mọi môi giới có căn đó đều đủ điều kiện; xếp theo điểm chất lượng cộng yếu tố giá, ưu tiên giá tốt nhất cho người thuê.

**Vì sao để sau:**
- Bậc 1 của bot khách không cần gộp trùng: mỗi môi giới chỉ đề xuất căn của mình, khách thấy theo khối môi giới.
- Web công khai thì cần, vì không có gộp trùng thì một căn hiện nhiều lần dưới tên nhiều môi giới.
- Gộp trùng đụng đúng các tệp nhận tin và ảnh đang có nhiều lượt khác sửa.
- Ngưỡng ảnh trùng phải đo lại trên ảnh TrueNest trước.

**Nền móng**: kho TrueNest **chưa so trùng giữa các môi giới** [XM]. Cả ba cơ chế hiện có (trùng nội dung, nghi trùng theo phòng/giá/toà, trùng ảnh) đều chỉ so trong kho của cùng một môi giới. Chỗ gọi so ảnh còn bỏ qua hẳn ảnh của môi giới khác.

RentInDanang **đã có** pipeline gộp trùng xuyên người đăng cho tin Facebook [XM, đọc mã 19/10; chưa chạy test của nó]:
- Ảnh: dHash 64-bit, cần **≥ 3 ảnh trùng y hệt**. Ảnh dùng chung cho nhiều căn bị loại: các tin giữ cùng ảnh đó khác số phòng, hoặc lệch giá > 15%. Không xét SĐT, nên bắt được cùng căn do người khác đăng. Bước này **chỉ gắn cờ chờ duyệt**, không tự gộp.
- Cùng SĐT: tự gộp khi cùng số phòng, giá ±15%, tên đường giống (≥ 0,85).
- Tin đăng lại: tự gộp khi có ≥ 3 ảnh chung, giá không tăng và giảm không quá 30%, thông số không mâu thuẫn. Phần còn lại giữ chờ duyệt.
- Có màn duyệt cho admin: gộp, đánh dấu "không trùng", hoàn tác có ảnh chụp trạng thái trước khi gộp.
- Chọn bản đại diện: tin đủ điều kiện lên web → nhiều ảnh nhất → mới nhất. Khi gộp, giá lấy thấp nhất; nếu hai tin cách nhau quá 14 ngày thì lấy giá tin mới nhất.
- Số ghi trong tài liệu RentInDanang (chưa đo lại): 2.678 tin trùng, bằng 24% kho; 4/26 cặp gộp sai ở bản luật cũ, nên luật đã được siết.
- Các phần thuần Python dùng lại được: chuẩn hoá văn bản + hash, dHash, union-find gom cụm, luật tin đăng lại, chọn bản đại diện, so tên đường. Phần đọc/ghi D1 phải viết lại.

Thứ tự khi làm (B9):
1. **Đem pipeline gộp trùng sang kho TrueNest.** Chép các hàm thuần kèm test, đổi phần đọc/ghi sang SQLite. Ảnh trùng xuyên môi giới vào hàng chờ duyệt của admin, không tự gộp. Trước khi bật, chạy trên bản sao DB: đếm số cụm và in ví dụ. Phải đo lại ngưỡng "3 ảnh trùng y hệt" trên ảnh TrueNest. Cùng căn mà môi giới khác chụp lại thì dHash có thể không trùng y hệt; khi đó chỉ ảnh chép lại mới bị bắt [NG].
2. **Hàm xếp hạng môi giới cho một căn**: chất lượng + giá. Một hàm chung bot = web, có test.
3. **Web**: khuôn bố cục và bộ lọc của web RentInDanang (đa ngôn ngữ, chọn nhiều căn rồi đặt lịch xem). Dữ liệu là căn TrueNest. Không SĐT chủ nhà, không link Facebook, không ảnh kho cũ (test tìm `facebook.com` và địa chỉ kho ảnh cũ phải ra 0).

---

## 11. Kế hoạch dựng B5 theo làn tệp

Luật chung cho mọi lượt:
- Mỗi lượt chỉ sửa tệp trong cột của mình; hai lượt cùng đợt không có tệp chung.
- Test viết trước, phải **đỏ** trên mã hiện tại; người điều phối chạy lại đỏ → xanh trên cây tách riêng.
- Ước lượng là **ước lượng của tôi**, tính theo ngày công một Codex, chưa đo.
- Đường dẫn tính từ gốc repo.

| Lượt | Việc | Tệp được sửa | Cần xong trước | Test viết trước (đỏ trước) | Cổng kiểm | Ước lượng |
|---|---|---|---|---|---|---|
| R1 Bộ đọc | Đưa bộ đọc gộp vào cây chính; sửa 4 lỗi ở 3.1; trả thêm danh sách khu và cờ "không chắc" cho từng trường | `client_request.py` (mới), `tests/test_client_request_reader.py` (mới) | — | 10 câu ở 3.1; 45 câu "không studio" | Mẫu độc lập ≥ 40 bài chưa từng dùng để viết luật, chấm tay; số phòng và ngân sách ≥ 90% đúng, **0 ca studio khi khách từ chối studio**, 0 ngân sách > 80 triệu do chữ "m" | 0,5–1 |
| R2 Ghép theo khoảng | Lọc và chấm điểm theo danh sách số phòng, danh sách khu (3.3) | `db/matching.py`, `tests/test_matching_ranges.py` (mới) | Khanh trả lời Q7, Q8 | 3 test ở cổng (a) mục 3.3 | Cổng (a)–(d) mục 3.3 | 0,5–1 |
| R3 Dữ liệu yêu cầu khách | Bảng yêu cầu khách, trang gợi ý, sự kiện, chạy ngầm, hàng đợi bot khách; chủ ảo | `db/renter.py` (mới), `db/migrate.py` (một dòng gọi), `tests/test_renter_db.py` (mới) | Q9 | Tạo/đóng/hết hạn; một yêu cầu mở mỗi tài khoản; 3 yêu cầu / 7 ngày; chủ ảo không vào số liệu | Migrate chạy hai lần trên bản sao DB không lỗi; bộ test cũ xanh nguyên | 1 |
| R4 Bot khách | Tiến trình riêng: luồng mục 2, hỏi lại 3.2, tóm tắt, giới hạn spam; khởi động cùng start-all | `renter_bot.py` (mới), `feat_renter.py` (mới), `start-all.ps1`, `tests/test_renter_bot.py` (mới) | R1, R3; Q1, Q3 | Bot không chạy khi thiếu token riêng; không bao giờ đọc token của Linh; khoá cổng riêng; hỏi lại đúng 3.2 | start-all chạy 3 lần liên tiếp: mỗi lần **đúng 1 Linh + 1 bot khách + 1 webapp**; chạy tay bản thứ hai thì nó tự thoát; một khách thật đi hết bước 1–6 trên Telegram | 1,5–2 |
| R5 Đăng nhóm cho yêu cầu không có môi giới chủ | Linh đăng bài từ hàng đợi; giữ chỗ / đề xuất cho yêu cầu của chủ ảo; khi khách chọn thì chuyển khách sang môi giới được chọn | `feat_match.py`, `db/match.py`, `db/notify.py`, `tests/test_renter_match_flow.py` (mới) | R3; Q2 | Bài nhóm không có tên/số; yêu cầu giữa môi giới **giống hệt trước** (so từng trường); chọn môi giới thì đúng một người nhận liên hệ | Bộ test ghép cũ xanh nguyên; phá thử bỏ kiểm "đã chọn" thì test lộ liên hệ đỏ | 1,5 |
| R6 Trang gợi ý | Trang theo mục 5, nút chọn môi giới, đo sự kiện | `webapp/renter_page.py` (mới), `webapp/server.py` (chỉ thêm route), `tests/test_renter_page.py` (mới) | R3, R5 | Không có số/tên khách hay môi giới trên trang; GET xem trước không tính "mở"; token hết hạn ra trang hết hạn | Chụp 390 px sáng/tối đủ 4 trạng thái; quét HTML không có số điện thoại | 1 |
| R7 Báo căn khớp cho môi giới chủ căn | Căn mới khớp yêu cầu khách đang mở → báo chủ căn, có nút giữ chỗ | `feat_match.py` (sau R5), `tests/test_renter_alert.py` (mới) | R5, R2 | Căn không đạt ngưỡng thì không báo; một căn chỉ báo một lần mỗi yêu cầu; theo luật nhận lead hiện có | Bot = web: cùng căn, cùng danh sách người được báo | 0,5 |
| R8 Chạy ngầm | Hàm "xếp toàn kho" dùng chung lọc + điểm; việc chạy định kỳ ghi kết quả | `db/matching.py` (sau R2), `renter_shadow.py` (mới), `tests/test_renter_shadow.py` (mới) | R2, R3 | Kết quả toàn kho = gộp kết quả từng môi giới; không gửi tin nào | Phá thử: đổi điểm một bên thì test bot = web đỏ | 0,5 |
| R9 Dashboard admin + giá thị trường | Mục 9; script nhập bảng giá tổng hợp | `webapp/api_admin.py` (mới), `webapp/static/v2/pages-admin.js` (mới), `scripts/import_market_prices.py` (mới); một dòng route trong `webapp/server.py` (sau R6) | R3, R6 | Không admin thì 403 ở máy chủ; ô < 10 gộp "khác"; không cột định danh | Cổng giao diện của repo: 4 trạng thái, 390 px, ≤ 2 chạm, không mã màu ngoài tokens | 1,5–2 |

**Chạy song song theo đợt** (không đợt nào có hai lượt chung tệp):
- Đợt 1: R1, R3, và R2 nếu Khanh đã trả lời Q7–Q8.
- Đợt 2: R4, R5, R8.
- Đợt 3: R6, R7.
- Đợt 4: R9, rồi cổng B6.

Tổng ước lượng 8–11 ngày công, ước lượng, chưa đo. Nếu chạy ba Codex song song thì khoảng 4–5 ngày lịch.

Để sau B5: gộp trùng xuyên môi giới và web công khai (lý do ở mục 10). Chuyển luồng thêm khách của môi giới sang bộ đọc gộp là một lượt riêng ở làn tệp khách hàng, sau R1, không chặn bot khách.

## 12. Cổng kiểm của B6

- Test bot = web cho: luật ghép, chạy ngầm, xếp hạng.
- Phá thử từng luật bằng monkeypatch, phải thấy test đỏ.
- Test "liên hệ khách không xuất hiện ở đâu trước khi khách chọn": quét bài nhóm, tin nhắn riêng gửi môi giới, trang gợi ý, API.
- Một yêu cầu thật đi trọn luồng trên Telegram thật, với 2 tài khoản môi giới thử.
- Chụp 390 px trang gợi ý và các màn admin, đủ 4 trạng thái, sáng và tối.
- start-all: đúng 1 Linh + 1 bot khách + 1 webapp sau 3 lần chạy liên tiếp.

## 13. Câu hỏi chờ Khanh quyết (hỏi bằng popup)

★ là câu chặn một lượt dựng.

| # | Câu hỏi | Đề xuất | Lý do ngắn |
|---|---|---|---|
| Q1 ★ | Tên bot và ngôn ngữ | Trả lời theo ngôn ngữ khách viết (Việt hoặc Anh); bài đăng nhóm luôn tiếng Việt | 31/38 yêu cầu mẫu viết tiếng Anh; môi giới đọc tiếng Việt |
| Q2 ★ | Ai được nhận yêu cầu khách | Trong beta: mọi môi giới trong nhóm không nợ phí, không bị cấm, có căn ≥ 40 điểm; không trừ lượt thử | Kho còn mỏng, cần đủ người để có 3 đề xuất; luật hiện tại chỉ Pro hoặc còn lượt thử |
| Q3 ★ | SĐT khách: lúc đăng hay lúc chọn môi giới | Lúc chọn, bằng nút "chia sẻ số Telegram" | Ít người bỏ ngang ở bước đầu; không giữ số của người chưa chọn ai |
| Q4 | Chờ tối đa bao lâu trước khi gửi những gì đã có | 3 giờ | Mỗi suất giữ 60 phút; 3 giờ đủ cho hai vòng giữ chỗ |
| Q5 | Giá thị trường có hiện cho khách không | Chỉ hiện khi ô đủ n ≥ 20, ghi "giá chào trên Facebook đến ngày X" | Ô nhỏ dễ lệch; khách hiểu nhầm là giá chốt |
| Q6 | Phí ở bậc 1 | Miễn phí toàn bộ, theo pricing beta 16/10 | Chưa có số chuyển đổi để định giá |
| Q7 ★ | Khách ghi khoảng số phòng thì ghép thế nào | Khớp mọi số phòng trong khoảng khách nêu; "2PN trở lên" = 2 và 3; studio chỉ khi khách chấp nhận | Hôm nay "1–2PN" chỉ ra 1PN, "studio hoặc 1PN" chỉ ra studio (3.3) |
| Q8 ★ | Khách nêu nhiều khu | Lưu danh sách, khớp một trong các khu | Hôm nay chỉ giữ một khu, mất phần lớn căn khách chấp nhận |
| Q9 ★ | Bot khách dùng chung dữ liệu với bot Linh không | Chung một tệp dữ liệu, bảng riêng, hàng đợi tin riêng | Ghép cần cả kho; hai tệp thì phải đồng bộ kho, dễ lệch |
| Q10 | Giới hạn spam phía khách | 1 yêu cầu mở / tài khoản, 3 / 7 ngày, admin có lệnh chặn | Chưa có số đo spam; bắt đầu chặt, nới sau |
| Q11 | Khi khách chọn môi giới, các căn của môi giới khác có còn hiện cho khách không | Ẩn đi, chỉ giữ 5 căn của người được chọn | Tránh khách vòng sang môi giới khác sau khi đã chọn |

## 14. Rủi ro và điều chưa biết

| Rủi ro | Nhãn | Cách kiểm |
|---|---|---|
| Bot chỉ nhắn được người đã bấm Start; người lạ nhắn bot thì nhận được | [CK, theo hiểu biết về Bot API, chưa thử] | Tài khoản phụ chưa từng nhắn bot: nhắn thử, rồi thử cho bot nhắn trước |
| Giới hạn gửi của Telegram: khoảng 1 tin/giây mỗi người, 20 tin/phút vào một nhóm, khoảng 30 tin/giây tổng | [CK, nhớ từ tài liệu Bot API, chưa đọc lại hôm nay] | Hàng đợi gửi có giới hạn tốc độ; test 50 yêu cầu dồn một lúc không gặp lỗi 429 |
| Bot khách vô tình chạy bằng token của Linh: start-all đặt token Linh vào biến môi trường và tiến trình con kế thừa | [XM đọc start-all] | Bot khách chỉ đọc biến token riêng; test thiếu biến riêng thì thoát; Telegram báo xung đột nếu hai tiến trình cùng token |
| Khoá chạy trùng dùng chung cổng mặc định với Linh, nên bot khách không chạy được hoặc chặn Linh | [XM đọc mã khoá] | Cổng khoá riêng; test chạy cả hai cùng lúc |
| Hai bot cùng đọc một hàng đợi tin → gửi trùng hoặc gửi bằng sai bot | [XM: hàng đợi chưa có cột "bot nào gửi"] | Hàng đợi riêng hoặc cột riêng; test mỗi tin gửi đúng một lần |
| Ba tiến trình cùng ghi một tệp SQLite; chưa bật chế độ ghi song song (WAL), chờ khoá mặc định 5 giây | [XM đọc mã kết nối; ảnh hưởng thật CK] | Đếm "database is locked" trong log sau 7 ngày; nếu > 0 thì bật WAL ở một lượt riêng |
| Lộ liên hệ khách trước khi chọn | [NG: form đặt lịch của `/s/` ghi tên/số vào lịch môi giới] | Test quét mục 12; trang gợi ý không có form đặt lịch |
| Spam, người không thật tìm nhà, môi giới giả làm khách để dò kho người khác | [CK] | Giới hạn Q10; dashboard đếm yêu cầu bị chặn; admin xem 20 yêu cầu đầu bằng tay |
| Bộ đọc đọc sai mà khách không nhận ra | [XM có lỗi, mức độ CK] | Luôn hiện tóm tắt; cổng mẫu độc lập ở R1; dashboard đếm tỉ lệ khách bấm Sửa |
| Kho mỏng: không đủ 3 môi giới có căn ≥ 40 điểm | [CK] | Chạy ngầm trên 50 lead cũ trước khi mở bot: đếm số yêu cầu có ≥ 1, ≥ 3 môi giới đạt ngưỡng |
| Khách viết tiếng Anh, môi giới cần đọc bài nhóm | [NG] | Bài nhóm dựng từ trường đã đọc, không từ văn bản gốc; test bài nhóm luôn tiếng Việt |
| Dùng 988 lead Facebook cho dashboard | [XM: có tên người thật trong văn bản] | Chỉ nhập số gộp; test bảng nhập không có cột văn bản hay tên |

## 15. Đã sửa so với bản nháp trước (đọc mã 19/10)

- Luật ghép: khu không phải "bằng đúng" mà khớp theo phường hoặc quận cũ; thêm hai luật ẩn có trong mã (tin rẻ dưới 80% mức sàn, tin chưa xác nhận quá 60 ngày).
- Giữ chỗ: "người bị cấm" là cấm đề xuất 7 ngày.
- Yêu cầu ghép: ghi rõ bảng hiện tại bắt buộc môi giới chủ và khách, nên chọn chủ ảo.
- Trang gợi ý: bảng riêng thay vì dùng bảng `/s/` (bảng đó bắt buộc một môi giới chủ). Bỏ "bấm đặt lịch" khỏi danh sách sự kiện trước khi chọn.
- Đăng nhóm: bot Linh đăng (bot khách không ở trong nhóm), qua hàng đợi tin.
- Thêm chỗ thiếu: chưa có hàm xếp toàn kho cho chạy ngầm.
- Bảng làn tệp cũ (mục 10 cũ) được thay bằng kế hoạch theo lượt ở mục 11. Các mục được đánh số lại.

Chỗ tôi không chắc:
- Số của bộ đọc gộp là tự báo trên mẫu dùng để viết nó.
- Giới hạn gửi của Telegram là nhớ từ tài liệu, chưa đọc lại.
- Gán An Thượng, FPT vào Ngũ Hành Sơn đúng với danh mục quận cũ, nhưng chưa kiểm với danh mục phường mới.
- Ước lượng ngày công chưa đo.
