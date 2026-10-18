# So sánh ghép khách với căn: bot và mini app (18/10/2026)

Câu hỏi: cùng một khách, bot và mini app đưa ra hai danh sách căn khác nhau. Bên nào đưa
cho môi giới danh sách tốt hơn, sai ở đâu, và nên gộp về một bộ luật chung thế nào.
Liên quan các dòng C1, C2, C3, C4, C5, C8 trong bản rà bot và mini app ngày 18/10.

## 0. Đo trên dữ liệu nào (đọc trước)

- **Dữ liệu thật không có khách nào.** Bản sao cơ sở dữ liệu đang chạy có 3 căn (đều của
  một môi giới, là căn mẫu) và **0 khách**. Các bản sao lưu cũng 0 khách, trừ bản trước đợt
  dọn dẹp sáng 17/10. Bản đó có 400 khách, nhưng đều là dữ liệu thử tải: tạo trong 10 phút,
  chỉ có 2 kiểu yêu cầu, 676 căn gần như giống hệt nhau (2PN Sơn Trà 12tr). Chạy trên bản
  đó, hai bên ra cùng top 5 cho cả 20 khách có yêu cầu. Bộ dữ liệu này quá đồng nhất nên
  không nói được gì.
- **Vì vậy các con số dưới đây đo trên dữ liệu dựng.** Đó là một bản sao của cơ sở dữ liệu
  thật, thêm một môi giới gói Pro có 160 căn đa dạng và 149 khách. Khách là lưới mọi tổ hợp
  của: số phòng (không nói, studio, 1, 2, 3PN) × ngân sách (không nói, ≤10tr, 8–12tr,
  12–18tr, 20–30tr, từ 15tr trở lên) × khu (không nói, Sơn Trà, Hải Châu, Ngũ Hành Sơn,
  Thanh Khê). Cách phân bố căn là **giả định của tôi, không phải số đo**:
  - trạng thái: 70% đã đăng, 12% nháp, 5% thiếu thông tin, 8% đã thuê, 5% đã xoá;
  - độ mới: 50% xác nhận trong 7 ngày, 20% từ 7 đến 14 ngày, 15% từ 14 đến 30 ngày, 10% từ
    30 đến 60 ngày, 5% quá 60 ngày;
  - giá theo số phòng: studio 4–8tr, 1PN 6–14tr, 2PN 9–22tr, 3PN 15–40tr;
  - ảnh và mức đầy đủ thông tin: ngẫu nhiên.

  **Tỉ lệ phần trăm sẽ đổi khi có dữ liệu thật. Cơ chế thì không đổi.**
- **Cách chạy.** Cả hai đường đều chạy thật, không viết lại.
  - Bot: gọi đúng hàm xử lý nút "Ghép căn" (tối đa 5 căn), và lời gọi sau khi nhập khách
    (tối đa 8 căn), bằng đối tượng Telegram giả. Đối tượng giả ghi lại tin nhắn mà bot sẽ
    sửa. Không có lời gọi nào ra Telegram.
  - Web: gửi yêu cầu HTTP thật tới `GET /api/client/{id}/matches?limit=100`. Máy chủ web
    chạy ngay trong tiến trình, ở chế độ thử (`WEBAPP_DEV=1`). Giới hạn 100 là con số mà
    màn "Căn hợp với khách" xin.
- **Tự kiểm (8/8 đạt) trước khi tin số của cả lượt chạy:**
  - Tin nhắn bot là màn ghép tự động của gói Pro, không rơi vào màn chọn tay của gói miễn phí.
  - Các dòng căn trong tin nhắn khớp các nút "Gửi cho khách", đúng thứ tự.
  - Tính lại tay theo đúng các bước của bot (lấy 5 căn mới nhất, rồi xếp theo mức đầy đủ)
    ra cùng danh sách.
  - Kết quả HTTP trùng từng căn và từng điểm với lời gọi thẳng vào hàm của web.
  - Kết quả của lượt chạy lớn trùng với kết quả chạy lại riêng cho khách đó.
  - Cả hai bên đều có hơn 10 khách có kết quả, nên phép so không rỗng.

## 1. Con số (149 khách, dữ liệu dựng)

| | Bot (nút "Ghép căn") | Mini app |
|---|---|---|
| Số căn trả về, trung bình | 2,9 (tối đa 5) | 11,6 |
| Khách không nhận được căn nào | 43 (29%) | 22 (15%) |
| Căn đưa ra là căn **nháp hoặc thiếu thông tin** | 59 / 436 (14%) | 0 |
| Căn **đứng đầu** danh sách là căn nháp hoặc thiếu thông tin | 22 / 106 khách | 0 |
| Căn đưa ra đã **quá 60 ngày** chưa xác nhận còn trống | 7 / 436 | 0 (ẩn, có nút hiện) |
| Căn đưa ra có tuổi từ 30 đến 60 ngày | 26 / 436 (6%) | 18 / 542 trong top 5 (3%), điểm bị nhân 0,5 |
| Căn đưa ra **rẻ hơn mức ngân sách tối thiểu** của khách | 0 (bị loại) | 816 căn, ở 70 khách |

Khi cả hai bên cùng có kết quả (104 khách):
- **Căn đứng đầu khác nhau ở 41/104 khách (39%).**
- Căn đứng đầu của web có mặt trong danh sách bot ở 92/104 khách. Ở 12 khách, bot không
  đưa ra căn mà web cho là tốt nhất.
- Trong 5 căn đầu, hai bên trùng nhau trung bình khoảng 2,7 căn. Chỉ 11 khách trùng đủ 5/5.

Hai bên chỉ có một bên trả rỗng ở 25 khách:
- 23 khách bot rỗng, web có. **Cả 23 khách đều có ngân sách tối thiểu cao hơn giá mọi căn
  cùng loại.** Ví dụ: khách 1PN muốn từ 15tr hoặc 20–30tr, khách studio muốn từ 12tr.
- 2 khách web rỗng, bot có. Cả 2 lần, căn duy nhất bot đưa ra là căn nháp hoặc thiếu thông
  tin.

**Vì sao mỗi bên làm rơi căn của bên kia:**

| Bot có, web không (66 căn) | số căn |
|---|---|
| Căn nháp (web chỉ nhận căn đã đăng) | 49 |
| Căn thiếu thông tin | 10 |
| Quá 60 ngày chưa xác nhận | 7 |

| 5 căn đầu của web, bot không có (263 / 542) | số căn |
|---|---|
| Rẻ hơn mức tối thiểu của khách (bot loại cứng) | 150 |
| **Bot chỉ lấy 5 căn đăng mới nhất rồi mới xếp hạng**, nên căn tốt hơn nhưng đăng sớm hơn bị cắt trước khi được xét | 112 |
| Khác | 1 |

Ở 56/149 khách, số căn qua bộ lọc của bot nhiều hơn 5. Ở các khách đó, bot cắt danh sách
trước khi xếp hạng.

Bên web cũng có hai chỗ sai:
- **Căn rẻ hơn mức tối thiểu đứng đầu danh sách ở 29/86 khách có mức tối thiểu.** Ở 25 khách,
  **toàn bộ** danh sách web là căn rẻ hơn mức tối thiểu.
- **Hoà điểm ở đỉnh.** Ở 43/127 khách có kết quả, căn số 1 và căn số 2 cùng 100 điểm. Lý
  do: điểm được nhân thưởng 1,2 rồi cắt ở 100. Căn ít ảnh và căn đủ ảnh lẫn trong cùng nhóm
  100 điểm ở 6 khách. Khi hoà điểm, thứ tự là thứ tự ngày đăng, không phải độ khớp.

## 2. Năm ca tiêu biểu (dữ liệu dựng)

**Ca 1: khách 1PN, ngân sách 20–30tr, không nói khu.** Trong kho không có căn 1PN nào từ
20tr trở lên.
- Bot: "Em chưa tìm thấy tin nào phù hợp", rồi đề nghị đăng nhu cầu lên nhóm môi giới.
- Web: 37 căn, đứng đầu là căn A 8,5tr, căn B 8tr, căn C 12,5tr, mỗi căn 72 điểm. Mỗi thẻ
  ghi "tiết kiệm" hơn 20 triệu so với ngân sách.

Khách nói 20–30tr thường là đang tìm loại căn ở tầm giá đó. Một căn 8tr gần như chắc là
khác loại. Ở ca này **bot đúng hơn**: nó nói thật là không có căn, và đưa môi giới tới bước
đúng tiếp theo.

**Ca 2: khách 1PN Ngũ Hành Sơn, không nói ngân sách.** Có 11 căn qua bộ lọc của bot.
- Bot chỉ giữ 5 căn đăng mới nhất, nên mất căn F: xác nhận 3 ngày trước, đủ 95% thông tin,
  5 ảnh, điểm web 100. Căn F mất vì nó đăng từ 53 ngày trước.
- Bot đưa lên đầu căn A: 0 ảnh, đủ 80%.

Ở ca này **web đúng**. Bot sai do thứ tự bước: cắt trước, xếp hạng sau.

**Ca 3: khách 3PN Ngũ Hành Sơn, từ 15tr trở lên.**
- Bot đưa lên đầu căn A **nháp** 29tr, và căn số 4 cũng là nháp.
- Web chỉ đưa 2 căn đã đăng.

Môi giới bấm "Gửi cho khách" ở căn số 1 của bot là gửi một căn chưa ai duyệt thông tin. Ở ca
này **web đúng**. Bot nên báo "có 2 căn nháp hợp, hoàn thiện để gửi" thay vì đưa thẳng căn
nháp vào danh sách gửi.

**Ca 4: khách 2PN Sơn Trà, 12–18tr.**
- Bot đưa căn E 18tr: **130 ngày** chưa xác nhận còn trống, 0 ảnh.
- Bot đưa căn B 45 ngày tuổi ngang hàng với căn 0 ngày.
- Web ẩn căn E. Căn B xuống thứ 4 với 50 điểm.

Dòng của bot có ghi tuổi căn ("130 ngày"), nhưng không lọc theo tuổi. Ở ca này **web đúng**.

**Ca 5: khách 2PN Sơn Trà, 20–30tr.**
- Hai bên cùng đưa hai căn đầu là căn A và căn B, cả hai 100 điểm trên web.
- Bot đưa thêm căn C ở vị trí 3: 32 ngày tuổi, 0 ảnh, đủ 65%, điểm web 45.
- Web đưa căn E ở vị trí 3: 18,5tr (rẻ hơn mức tối thiểu 20tr), 6 ảnh, 84 điểm.

Ở ca này cả hai bên đều có chỗ chưa ổn. Bot không xếp hạng theo độ khớp, chỉ theo mức đầy
đủ. Web xếp một căn dưới mức tối thiểu lên trên một căn đúng tầm giá.

## 3. Bên nào tốt hơn

**Nhìn chung, danh sách web tốt hơn để gửi khách.**
- Web chỉ đưa căn đã đăng và còn mới.
- Web xếp hạng toàn bộ kho rồi mới cắt.
- Web cho thấy số căn bị ẩn và lý do.

Bot có ba lỗi cơ chế, không phải lỗi tinh chỉnh:
1. Cắt 5 căn mới nhất trước khi xếp hạng.
2. Đưa căn nháp và căn thiếu thông tin vào danh sách gửi.
3. Không lọc căn cũ.

**Có một chỗ bot đúng hơn web: ngân sách tối thiểu.**
- Web bỏ hẳn mức tối thiểu khỏi bộ lọc. Hệ quả: khách tầm cao nhận về toàn căn rẻ, và màn
  hình còn khen là "tiết kiệm".
- Luật cứng của bot thì quá tay. Một căn 14,5tr cho khách "từ 15tr" cũng bị loại.
- Trong 816 căn dưới mức tối thiểu mà web đưa ra: 185 căn (23%) nằm trong khoảng 80% đến
  100% mức tối thiểu, tức là gần sát giá khách. 208 căn (25%) rẻ chưa tới một nửa mức tối
  thiểu.

**Cách chấm điểm của web gần như không phân biệt được các căn.** Sau bộ lọc cứng, số phòng,
khu và mức tối đa đều đã khớp đúng. Vì vậy các nhánh "lệch 1 phòng", "quận bên cạnh",
"vượt tối đa trong 20%" của hàm chấm điểm **không bao giờ chạy** ở màn này. Điểm chỉ còn
khác nhau vì bốn thứ: có dưới mức tối thiểu không, có từ 3 ảnh không, mức đầy đủ, và độ mới.
Cộng với việc cắt ở 100, kết quả là hoà điểm ở đỉnh (mục 1).

## 4. Bộ luật chung đề xuất (một hàm, bot và web cùng gọi)

| Bước | Luật | Lý do, có số |
|---|---|---|
| Lọc trạng thái | Chỉ căn **đã đăng**. Căn nháp và căn thiếu thông tin không vào danh sách gửi. Đếm riêng và báo "N căn nháp hợp, hoàn thiện để gửi" | Bot đưa 59/436 căn chưa duyệt, 22 lần đứng đầu |
| Lọc cứng | Số phòng đúng, khu đúng, loại hình đúng (nếu khách có nói), giá ≤ mức tối đa | Như web. Lưu ý: khách lưu theo **phường** thì không bao giờ khớp được căn lưu theo **quận** (C18), dữ liệu dựng chưa đo chỗ này |
| Mức tối thiểu | **Mềm, có sàn**: nhận căn từ 80% mức tối thiểu trở lên, căn dưới mức tối thiểu bị trừ điểm. Dưới 80% thì ẩn và đếm vào "bị ẩn" | Web: 25 khách nhận toàn căn rẻ. Bot: căn 14,5tr cho khách từ 15tr bị loại |
| Độ mới | Giữ như web: nhân 1 / 0,9 / 0,7 / 0,5 theo tuổi, quá 60 ngày thì ẩn và có nút "hiện cả căn cũ". Bot cần thêm nút này | Bot đưa 7 căn quá 60 ngày, có căn 130 ngày |
| Điểm | Điểm khớp hiện tại, nhưng **xếp theo điểm trước khi cắt ở 100**, hoặc phá hoà bằng độ mới rồi số ảnh | 43/127 khách hoà ở 100 điểm (C8) |
| Thứ tự bước | **Lọc, chấm hết, xếp, rồi mới cắt** (bot 5 hoặc 8, web 100) | Bot mất 112 căn tốt vì cắt trước khi xếp hạng |
| Từ khoá đặc biệt | Giữ làm điểm cộng nhỏ hoặc tiêu chí phá hoà | **Chưa đo**: khách dựng không có từ khoá; nút "Ghép căn" của bot không truyền từ khoá, chỉ bước sau khi nhập khách có |
| Khi danh sách rỗng | Cả hai bên đề nghị đăng nhu cầu lên nhóm môi giới, kèm số căn bị ẩn theo từng lý do | Bot đã làm phần đề nghị đăng nhóm; web chỉ bảo "thử nới ngân sách" |

Cổng kiểm khi làm:
- Một test chạy cùng một bộ khách qua cả nút bot lẫn route web, khẳng định **cùng danh sách,
  cùng thứ tự** cho 5 căn đầu.
- Test các ca biên:
  - căn nháp không lọt vào danh sách;
  - căn 61 ngày bị ẩn;
  - căn 0,85 × mức tối thiểu có mặt nhưng xếp dưới căn đúng tầm giá;
  - căn 0,5 × mức tối thiểu bị ẩn;
  - kho có 11 căn hợp thì căn tốt nhất nằm trong top 5 dù đăng sớm nhất.
- Đếm lại các số ở mục 1 bằng chính bộ chạy này sau khi sửa. Kỳ vọng: "căn nháp đưa ra" về
  0, "căn đầu khác nhau" về 0, "danh sách toàn căn dưới mức tối thiểu" về 0.

## 5. Ba việc chủ dự án cần quyết

**Q1. Ngân sách tối thiểu.**
- A. Cứng như bot: rẻ hơn mức tối thiểu là loại. Đơn giản, nhưng loại cả căn 14,5tr cho
  khách từ 15tr.
- B. Mềm có sàn: nhận từ 80% mức tối thiểu, xếp dưới căn đúng tầm giá, dưới 80% thì ẩn.
- **Đề xuất: B.** Ngưỡng 80% là giả định của tôi; khi có khách thật, nên đo lại xem môi
  giới gửi căn rẻ hơn mức tối thiểu bao nhiêu thì khách vẫn đi xem.

**Q2. Căn nháp và căn thiếu thông tin.**
- A. Cho vào danh sách gửi như bot hiện nay.
- B. Không cho gửi, chỉ báo số căn nháp hợp và nút hoàn thiện.
- **Đề xuất: B.** Gửi cho khách một căn chưa duyệt thông tin là rủi ro thật. Lời nhắc
  hoàn thiện cũng tạo đúng thói quen điền đủ tin mà hệ thống đang muốn khuyến khích.

**Q3. Căn quá 60 ngày chưa xác nhận.**
- A. Ẩn mặc định, có nút "hiện cả căn cũ" ở cả bot và web.
- B. Vẫn hiện nhưng xếp cuối, kèm dấu cảnh báo.
- **Đề xuất: A.** Giữ đúng luật đã duyệt cho luồng liên môi giới, để ba màn (ghép cho khách,
  đề xuất liên môi giới, báo lead) cùng một luật.

## 6. Còn chưa biết

- Tỉ lệ thật trên khách thật: **chưa ai đo**, vì cơ sở dữ liệu thật chưa có khách. Bộ chạy
  dùng lại được ngay khi có khách thật: tham số là đường dẫn bản sao cơ sở dữ liệu.
- Khu vực theo phường so với theo quận (C18): **chưa đo** trong lần này.
- Gói miễn phí: bot không ghép mà đưa màn chọn tay 10 căn đầu, web vẫn ghép (C7). Lần này
  không so.
- Đường "báo lead liên môi giới" và đường "giữ chỗ" dùng điểm khác nữa (C10, X4). Lần này
  không chạy, chỉ ghi lại rằng cũng phải đưa về hàm chung.

---
Phụ lục kỹ thuật (để tìm lại, không cần đọc để quyết):
- Bot: `feat_clients.client_match` gọi `_match_hits_content`, gồm `db.search_listings`
  (LIMIT trước khi xếp), xếp lại theo từ khoá, rồi xếp theo mức đầy đủ. Lọc trạng thái
  "active" ở bot nghĩa là nháp, thiếu thông tin hoặc đã đăng.
- Web: `api.get_client_matches` gồm `feat_match.filter_hard_criteria`, rồi `score_match`,
  rồi nhân `freshness_info`, rồi sắp xếp, rồi cắt.
- Bộ chạy và dữ liệu dựng nằm ở thư mục tạm của phiên: `gen_synth.py`, `run_cmp.py`,
  `selfcheck.py`, `analyze.py`, `cases.py`.
