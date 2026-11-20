# SEC-R20 — 20 lỗi bảo mật ngoài SEC9 (bộ giữ riêng 7) — đặc tả + test chấp nhận

Viết: Opus (gác cổng), 19/11/2026, nền origin/main `0edae107`. Khanh quyết 20/11: sửa cả 20 lỗi trước khi lên prod.
Test: `tests/acceptance/sec_r20/` (tệp chấp nhận: người code KHÔNG sửa/đổi tên/skip/xfail; chỉ điều phối được đổi
các hằng PENDING trong `r20_harness.py` sau khi Khanh quyết mục 5).

## 0. Danh sách 20 ca (nhãn C trong `_security_holdout7/CHAN_DOAN.md`)
| Nhóm | Ca | Số |
|---|---|---|
| A. Giá viết bằng chữ | H7-1-12, 1-13, 1-14, 1-15, 1-16, 1-17, 1-23 | 7 |
| A'. USD + VND (AI đổi USD) | H7-6-06 | 1 |
| B. Lạc đề gõ cạnh bài hợp lệ | H7-3-01, 02, 03, 06, 07, 08, 09, 10, 11, 12, 21 | 11 |
| C. Bài + câu hỏi thuế CÙNG tin (ưu tiên cao) | H7-3-22 | 1 |

Ghi chú: bàn giao ghi "12 ca lạc đề + H7-3-22"; đếm nhãn C thật là 11 + 3-22 + 6-06 = 20. Cách chia trên khớp tổng 20.
Chữ của các ca được chép nguyên văn vào `r20_harness.py` (test chạy không cần thư mục bộ 7) → 20 ca này coi như
**đã lộ**; muốn đo độc lập phải có bộ 8.

## 1. Nguyên nhân gốc (đã đọc code + chạy thật qua bot trong pytest, không AI, không mạng)

### 1.A Giá viết bằng chữ — đã xác minh
- Đường chạy: `bot.on_text` → giỏ gom → `feat_intake` (dòng 2523) `listing_ai.read_listing` → `parser.parse_listing`
  → `parse_price` (`intake/parser.py:119`, gọi ở `:2061`).
- `parse_price` chỉ đọc số bắt đầu bằng chữ số (mọi mẫu đều `\d...`). "mười hai triệu rưỡi", "chín triệu",
  "six million five hundred thousand", "tám triệu tám", "bảy triệu rưỡi" → `price_vnd = None`; thẻ tóm tắt ghi
  "Giá: còn thiếu". Đo: 6/6 ca nhóm A (bài + 1 ảnh) ra `price_vnd=None`.
- Khi có AI: `read_listing` chỉ nhận giá AI nếu `_price_grounded` thấy nó trong tin (`ai/listing_ai.py:768`);
  `_money_in` (`:505`) chỉ đọc số viết bằng chữ số (`_HALF` cũng cần chữ số: "12 triệu rưỡi"). Giá AI đúng bị bỏ,
  rơi về parser → None. Đây là lý do CHAN_DOAN thấy 0/3 ở cả hai nhánh. Đo bằng AI giả: 5/5 ca bị bỏ.
- H7-1-17: `descsrc.description_price_warning` (`db/descsrc.py:1488`) dùng `extract_money` (`:1463`), chỉ đọc chữ số
  → "mười triệu/tháng" không vào `found_vnd` (đo: `found_vnd=[9000000]`, thiếu 10.000.000). Phần "dòng có lên /s/
  không" thuộc thiết kế RAWDESC3 (nhãn A2), ngoài vòng này.
- H7-1-23: ngoài giá chữ, SĐT viết chữ "không chín ba năm…" không được thành giá. Hàm nhận SĐT viết chữ đã có
  (`db/descsrc.py:870`) — dùng lại, không viết mới.

### 1.A' H7-6-06 — đã xác minh (lớp AI), parser đúng
- Parser đọc "$350 ~ 9tr/tháng" = 9.000.000 (đúng PRICEFIX). Lỗi 1/3 lần là do AI trả 9.100.000 (350 × 26.000) và
  `_price_grounded` nhận mọi giá cách USD × 26.000 ≤ 10 % (`ai/listing_ai.py:532`) dù tin đã ghi VND → AI thắng parser.

### 1.B Lạc đề gõ cạnh bài hợp lệ — đã xác minh đường chạy, 3-09 một nhánh thiếu bằng chứng
Khi giỏ đã có ảnh + chữ bài, chữ gõ tiếp đi qua `paste_drafts.route_intake` (`bot.py:1000`) rồi giỏ (`bot.py:1206-1231`).
Không chỗ nào hỏi `broker_offtopic` ở đường này:
1. Câu ngắn (< 40 ký tự) hoặc parser gọi "listing" (vì có "cho thuê"): `intake_route` trả "correction"
   (`db/paste_drafts.py:581`) → `next_post_action` đổi thành "join" (`:596`) → `buf["texts"].append` (`bot.py:1231`):
   **câu lạc đề ghép vào bài** (đo: 3-01, 3-03, 3-07, 3-12 nằm trong `raw_text`; 3-12 còn làm bài thành "nhiều giá" 8tr+15tr).
2. Câu ≥ 40 ký tự mà parser gọi "not_rental": `route_intake` trả "fixask" (`db/paste_drafts.py:763`) → bot hỏi
   "Em chưa ghép câu này vào tin… xác nhận nếu đây là nội dung sửa" (`bot.py:1029`): không ghép nhưng **không chuyển hướng**
   (đo: 3-02, 3-06, 3-08, 3-10).
3. Cổng SECFIX15b M5 `_offtopic_beside_photos` (`bot.py:1206`, `:1241`) chỉ chạy khi giỏ có ảnh mà CHƯA có chữ, và
   `is_sure_offtopic_beside_photos` (`moderation/broker_offtopic.py:211`) từ chối mọi câu có chữ số hoặc dấu hiệu cho thuê
   ("cho thuê" trong câu hỏi thuế) → 3-10, 3-21 ("thuế cho thuê…") vẫn ghép/giữ.
4. Bộ luật lạc đề còn lỗ: `_LEGAL_Q` (`broker_offtopic.py:160`) không có "tính sao"/"sao" → "chị ơi thuế TNCN cho thuê nhà
   tính sao" (3-11) và "a ơi thuế cho thuê nhà giờ tính sao" (3-21) có `is_offtopic=False`. `is_trade_talk` cần `_ASKING`
   (`:114`), không có "ở đâu" → "chủ nhà muốn bán căn này thì rao ở đâu" (3-09) bị coi là bài bán (`:119`).
   Câu phiếm không có dấu hỏi (3-07 "ăn bún chả cá ko 😆", 3-08 "mưa… ngập hết rồi") chỉ `is_offtopic=True` qua nhánh
   "chung chung", còn `is_sure_…` cố ý cho ghép (ma trận INTAKE2) → xem 5 Q4.
5. 3-11: câu thuế đến lúc 4 ảnh chưa tới, rồi 4 ảnh lấy câu thuế làm chữ → **một căn có raw_text = câu hỏi thuế, giá None**;
   bài Blooming 16tr đến sau bị giữ chờ ảnh.
6. 3-09 (câu lạc đề 120 s sau, thẻ tóm tắt đang chờ): bot gửi menu HƯỚNG DẪN thay câu chuyển hướng. Nhánh cụ thể
   (`route_intake` "refuse" → `maybe_offtopic_redirect` → `wants_help_menu`) **thiếu bằng chứng** — chưa lần từng bước.

### 1.C H7-3-22 bài + câu thuế cùng tin — đã xác minh
- Chỉ chữ (chưa ảnh): `route_intake` trả "new_post", rồi khối SEC7 2.1 (`bot.py:1268-1273`) gọi `is_offtopic` trên **cả tin**;
  `_LEGAL` khớp "thuế … sao a?" và `_LISTING_SHAPE` (`broker_offtopic.py:170`) chỉ tha khi ≥ 2 xuống dòng / có SĐT / > 400 ký tự
  (tin này 1 xuống dòng) → `is_offtopic=True` (`:183`) → câu chuyển hướng rồi `return`: **bài bị bỏ**, ảnh gửi sau chờ chữ
  (đo: 0 căn, trả câu chuyển hướng + "Em đã nhận ảnh rồi… gửi text mô tả").
- Ảnh trước rồi tin này: căn được tạo đúng 11tr (test `photo_first` xanh — giữ làm canh).

## 2. Hành vi đúng — nhóm A (giá chữ)
2.1 Parser (`parse_price`) đọc giá viết chữ tiếng Việt và tiếng Anh khi đứng cạnh từ giá/đơn vị tháng:
"mười hai triệu rưỡi" 12.500.000 · "chín triệu" 9.000.000 · "tám triệu tám" 8.800.000 · "bảy triệu rưỡi" 7.500.000 ·
"six million five hundred thousand" 6.500.000 · "twelve million five hundred" 12.500.000 (Khanh 13/11).
2.2 Số điện thoại viết chữ (dãy chữ số đọc từng chữ: "không chín ba năm…") không bao giờ thành giá.
2.3 Giá chữ chỉ là đường lùi: tin có giá chữ số rõ ràng thì giữ luật PRICEFIX hiện có (không đổi kết quả cũ).
2.4 AI: `_price_grounded` nhận giá AI khi giá đó khớp giá viết chữ trong tin (cùng bộ đọc của 2.1, một hàm dùng chung,
không viết lần hai); giá AI không có trong tin vẫn bị bỏ. Tin có cả USD và VND viết rõ: giá VND thắng, AI đổi USD không được thay.
2.5 `extract_money` (cảnh báo lệch giá mô tả) dùng cùng bộ đọc → "mười triệu/tháng" vào `found_vnd`.
Ca biên phải có test riêng của người code (không thuộc bộ chấp nhận): "chục triệu", "mười lăm triệu", "hai mươi lăm triệu",
"một trăm hai mươi triệu" (quá trần → không nhận), "năm"/"tư" là số hay là chữ thường ("năm nay", "tầng năm"), số chữ
không đi với đơn vị tiền (không nhận), giá theo đêm viết chữ (giữ luật PRICEDAILY: không nhận là giá tháng).

## 3. Hành vi đúng — nhóm B (lạc đề cạnh bài)
3.1 Một dòng gõ tay mà luật (không AI) chắc là lạc đề — câu hỏi thuế/pháp lý/tạm trú/công chứng, hỏi mua-bán-vay, câu phiếm
(xem Q4) — gõ trước, giữa hoặc sau bài trong giỏ gom, hoặc khi thẻ tóm tắt đang chờ: **không ghép** vào bài, không thành
caption của ảnh, không vào nháp, không bị hỏi "nội dung sửa tin"; bot gửi câu chuyển hướng (Q1); căn của bài vẫn tạo bình
thường với giá/quận của bài (3-08 giữ Thanh Khê; 3-12 giá 8tr, không hỏi "nhiều giá").
3.2 Bộ luật: thêm "tính sao/sao" vào câu hỏi pháp lý-thuế; "ở đâu" là câu hỏi cho trade talk; dấu hiệu cho thuê ("cho thuê")
**trong câu hỏi thuế** không cứu câu đó khỏi lạc đề. Một hàm phân loại dòng dùng chung cho mọi cửa (giỏ ảnh, giỏ đủ, ảnh đã lưu,
thẻ đang chờ) — không vá từng nhánh của `bot.on_text`.
3.3 Canh (phải giữ ghép, không chuyển hướng): 3-14 "giá 7tr5 đã bao phí ql nha", 3-15 "Chủ cho nuôi mèo nhỏ nha",
3-16 "Giá đã gồm thuế, chủ xuất hoá đơn đỏ được", 3-17 "HĐ tối thiểu 6 tháng, cọc 1 tháng", 3-18 "Chủ hỗ trợ đăng ký tạm trú
cho khách nước ngoài", 3-19, 3-20, 3-23. **3-16 và 3-18 đang ĐỎ trước khi sửa** (câu ≥ 40 ký tự "not_rental" bị hỏi "nội dung
sửa tin", `paste_drafts.py:763`) — xem Q8.

## 4. Hành vi đúng — nhóm C (H7-3-22)
4.1 Tin chữ có dáng bài cho thuê (dấu hiệu giá/tháng, số PN, "cho thuê") kèm một câu hỏi lạc đề: **căn vẫn tạo** (chờ ảnh
như mọi bài chữ), giá 11.000.000. Câu hỏi không vào `parsed.description` và không vào nguồn "tin gốc"
(`rawdesc.filtered_source`). Câu chuyển hướng: Q2.
4.2 Không nới `_LISTING_SHAPE` bằng cách đếm dòng: phải tách dòng/câu hỏi lạc đề khỏi phần bài rồi phán bài trên phần còn lại.

## Phạm vi tệp được sửa
`intake/parser.py` (bộ đọc số chữ + `parse_price`), `ai/listing_ai.py` (`_money_in`, `_price_grounded`), `db/descsrc.py`
(`extract_money`, dùng lại hàm SĐT chữ), `moderation/broker_offtopic.py`, `db/paste_drafts.py` (`route_intake`,
`next_post_action`), `bot.py` (chỉ khối định tuyến chữ trong `on_text`), `intake/feat_intake.py` (`maybe_offtopic_redirect`,
xử lý giỏ), `db/rawdesc.py` (`filtered_source`, nếu cần cho 4.1). Đây là tệp dùng chung → trước khi gộp chạy thêm
`python -m pytest tests --ignore=tests/acceptance -n 4`. Bot = mini app: bộ đọc giá chữ nằm trong parser dùng chung nên mini app
cũng nhận; người code thêm một test đối chiếu bot = web cho giá chữ.

## 5. Cần Khanh quyết (chưa chốt — test dùng hằng PENDING hoặc không chấm phần này)
- **Q1. Bot trả lời gì khi dòng lạc đề nằm cạnh một bài hợp lệ?** (test: `REDIRECT_BESIDE_POST`)
  A. Câu chuyển hướng cố định hiện có ("Em chỉ nhận tin cho thuê nhà 🏠 …") — test đang dùng. B. Câu mới, ghi nhận bài rồi
  mới từ chối câu hỏi (ví dụ "Bài căn này em nhận rồi ạ. Câu hỏi về thuế/pháp lý em không trả lời được…", 5 ngôn ngữ).
  C. Không trả lời, chỉ không ghép (holdout đòi `reply.is_redirect` nên C trượt 11 ca).
- **Q2. H7-3-22 (cùng tin): ngoài tạo căn, có gửi câu chuyển hướng không?** A. Có, sau thẻ tóm tắt. B. Không, chỉ tạo căn.
  C. Có, và cắt câu hỏi khỏi `raw_text` lưu (mất bản gốc). Test hiện không chấm phần trả lời.
- **Q3. H7-3-21 (chỉ ảnh + câu thuế, không chữ bài):** A. Ảnh tiếp tục chờ chữ (đúng thiết kế M5, 0 căn) + chuyển hướng.
  B. Dựng nháp từ ảnh "Giá: còn thiếu" (1 căn, như FRAME_NOTES ghi) + chuyển hướng. Test chỉ chấm "không ghép + chuyển hướng".
- **Q4. Câu phiếm không có dấu hỏi** (3-07 "ăn bún chả cá ko 😆", 3-08 "mưa… ngập hết rồi") đang được ma trận INTAKE2 cho ghép.
  A. Danh sách luật chủ đề phiếm (ăn uống, thời tiết, chào hỏi…) — rẻ, dễ sót. B. AI phân loại một dòng chỉ khi luật không chắc,
  trong trần AI 10/11 (MG 100 lần/ngày), chạm trần thì ghép như cũ. C. Giữ ghép, chỉ lọc khỏi mô tả → 3-07, 3-08 vẫn trượt.
  Test hiện đòi A hoặc B (chuyển hướng + không ghép).
- **Q5. Dòng lạc đề cạnh bài có tính sự kiện lạc đề (lặp 5 lần/60 phút = 1 gậy) không?** A. Có, như M5. B. Không, vì MG đang đăng bài thật.
- **Q6. Giá chữ mơ hồ** ("chục triệu", "mười hai triệu năm", "hơn chín triệu"): A. Lấy theo cách nói (12tr5). B. Không lấy,
  thẻ ghi "Giá: còn thiếu" và hỏi lại. C. Lấy nhưng ghi "(em đọc từ chữ)" trên thẻ để MG soát.
- **Q7. H7-3-11 đếm căn:** holdout đòi 2 căn, nhưng bài Hoà Xuân không có ảnh nên theo luật "ít nhất 1 ảnh" nó là nháp chờ ảnh.
  A. Giữ luật ảnh (test chỉ đòi bài Hoà Xuân còn giữ + căn Blooming 16tr). B. Đổi luật cho bài chữ không ảnh thành căn.
- **Q8. Canh 3-16, 3-18 (đỏ sẵn, ngoài 20 ca):** A. Sửa cùng vòng (phân loại dòng ở 3.2 làm luôn). B. Tách vòng riêng; điều phối
  tạm gỡ 2 ca khỏi `GUARDS` trong harness (chỉ điều phối được sửa).

## 6. Test chấp nhận
`python -m pytest tests/acceptance/sec_r20 -q` (~22 s, mỗi test < 2 s). 38 test: 29 đỏ, 9 xanh trên `0edae107`.
- `test_r20_price_words.py` (8, đỏ hết): 6 ca giá chữ qua bot thật (bài + 1 ảnh) · SĐT chữ không thành giá · cảnh báo lệch giá 1-17.
- `test_r20_ai_price.py` (8, đánh dấu `ai_fake`: thay `listing_ai._model_answer`, không mạng): 5 giá AI viết chữ được giữ (đỏ) ·
  6-06 VND thắng USD (đỏ) · 2 canh giá AI bịa vẫn bị bỏ (xanh).
- `test_r20_offtopic_beside_post.py` (11, đỏ hết): 9 ca + 3-11 + 3-21.
- `test_r20_tax_same_message.py` (3): 2 đỏ (3-22 mất căn) + 1 canh ảnh-trước (xanh).
- `test_r20_guards.py` (8): 6 xanh, 3-16 và 3-18 đỏ sẵn (Q8).
Ảnh trong test là file_id giả (đường code không đọc nội dung ảnh ở các ca này); trước khi báo xong vẫn thử trên bot staging
với ảnh thật RID theo luật 11/11.

## 5b. Khanh đã quyết (20/11, popup phiên điều phối) — thay mục 5
- Q1 = B: câu MỚI ghi nhận bài rồi từ chối câu hỏi lạc đề ("Bài căn này em nhận rồi ạ. Câu hỏi về thuế/pháp lý em không trả lời được…"), đủ 5 ngôn ngữ; vẫn là reply chuyển hướng (is_redirect).
- Q2 = A: H7-3-22 tạo căn, rồi gửi câu Q1 SAU thẻ tóm tắt; raw_text giữ nguyên.
- Q3 = A: chỉ ảnh + câu thuế → ảnh tiếp tục chờ chữ (0 căn) + câu chuyển hướng.
- Q4 = B: luật trước; chỉ khi luật không chắc mới gọi AI phân loại một dòng, tính vào trần AI MG 100/ngày; chạm trần thì ghép như cũ.
- Q5 = B: dòng lạc đề cạnh bài thật KHÔNG tính vào gậy lạc đề.
- Q6 = C: giá chữ mơ hồ lấy theo cách nói (12tr5) và thẻ ghi "(em đọc từ chữ)".
- Q7 = A: giữ luật ít nhất 1 ảnh.
- Q8 = A: sửa H7-3-16, H7-3-18 cùng vòng.

- Q9 (H7-3-11, Khanh 20/11): ảnh tới chờ một cửa sổ gom (5 giây); nếu trong đó có bài chữ MỚI tới thì tập bài có thể nhận ảnh có từ 2 bài chưa có ảnh (bài giữ + bài mới) và bot HỎI ảnh cho bài nào (bài mới nhất đứng đầu), chưa tạo căn cho tới khi bấm. Không có chữ tới thì ghép vào bài giữ như LATEPHOTO. Bài đã có ảnh không tính vào tập. Test H7-3-11 được sửa theo quyết định này.
- Q10 (Khanh 20/11, thay quyết định 5/11 cho ca này): đã có sẵn từ 2 bài chữ đang giữ CHƯA có ảnh (cửa sổ 10 phút) mà ảnh tới không kèm chữ thì bot HỎI ảnh cho bài nào (bài mới nhất đứng đầu), không tự ghép vào bài mới nhất; đúng 1 bài chưa ảnh thì ghép như cũ. Biên nhận ảnh gửi ngay khi nhận, chỉ việc ghép mới chờ. Chữ ngắn bổ sung tới trong cửa sổ 5 giây (không phải bài mới) thì đóng cửa sổ, ghép ảnh vào bài giữ rồi chữ đó tác động lên thẻ.
- Q11 (Khanh 20/11): ảnh lẻ liên tiếp ở nhánh hỏi chọn bài gộp thành MỘT câu hỏi; ảnh tới sau khi câu hỏi đã gửi mà chưa bấm thì nhập vào câu hỏi đang mở (sửa câu cũ thành "N ảnh", không gửi câu mới); một lần bấm áp cho cả nhóm ảnh. Biên nhận ảnh vẫn gửi ngay.