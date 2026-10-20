# Ghép giữa các môi giới khi nhu cầu khách thay đổi — rà soát luồng và thiết kế lại

Ngày viết: 20/10/2026 (giờ Việt Nam). Người đọc: anh Khanh và các lượt code sau.
Cơ sở: mã trên nhánh chính tại commit 8ce855d, chỉ đọc. Lượt R2 (danh sách số phòng, danh sách
khu, khu loại trừ) đang dở ở một cây làm việc khác, chưa vào nhánh chính; tài liệu nói rõ chỗ nào
phụ thuộc R2.

Cách kiểm: đọc toàn bộ đường code của luồng (bot, máy chủ mini app, giao diện mini app, các việc
chạy định kỳ), rồi chạy thử 9 kịch bản trên một cơ sở dữ liệu tạm dựng riêng (không đụng dữ liệu
thật, không mạng). Mỗi ca biên mang một trong ba nhãn:
- **Đã chạy thử**: dựng dữ liệu, gọi hàm thật, thấy kết quả.
- **Đã đọc code**: lần theo code tới nhánh thật sự chạy, chưa dựng dữ liệu.
- **Chưa kiểm**: suy luận hoặc phụ thuộc hành vi của Telegram mà repo không có cách thử.

Tên hàm và vị trí trong mã chỉ nằm ở phụ lục (mục 5), đánh số [P1], [P2]...

---

## Tóm tắt một trang

**Câu trả lời ngắn cho quyết định của anh:** hiện nay, khi khách đổi nhu cầu, **không có gì xảy ra
ở phía các môi giới khác**. Tin "CẦN TÌM NHÀ" trong nhóm vẫn ghi nhu cầu cũ, người đang giữ suất
không được báo, căn đã đề xuất vẫn hiện "khớp 100%" cho môi giới chủ dù không còn hợp. Không có
một dòng code nào nối việc sửa khách với yêu cầu đang mở.

Chạy thử một ca điển hình: khách cần 2 phòng ngủ, hai môi giới giữ suất, một người đã đề xuất
căn 2 phòng. Sau đó sửa khách thành 3 phòng ngủ:

| Ai | Thấy gì sau khi sửa |
|---|---|
| Nhóm môi giới | Vẫn "2PN Sơn Trà <15tr" |
| Môi giới giữ suất chưa đề xuất | Không được báo. Mở màn đề xuất thì thấy 0 căn khớp. Suất vẫn bị chiếm tới hết 60 phút, rồi nhận tin "Hết 60 phút mà anh chưa gửi đề xuất" — như thể lỗi của họ |
| Môi giới đã đề xuất | Màn đề xuất ghi "Đã gửi 1 căn" nhưng không hiện căn đó nữa. Bấm gửi lại thì bị từ chối "Không có tin nào đạt tiêu chí cứng". Suất của họ bị khoá cứng tới khi yêu cầu hết hạn 7 ngày |
| Môi giới chủ (người đăng) | Bản tóm tắt vẫn ghi căn 2 phòng "khớp 100.0%" |
| Môi giới khác | Ai chỉ có căn 2 phòng mà trả lời tin nhóm (vẫn ghi 2PN) thì bị từ chối "chưa có tin nào phù hợp" (đã chạy thử). Ai có căn 3 phòng thì giữ suất được, nhưng không ai báo họ có lead (đã đọc code) |

Ngoài chuyện đổi nhu cầu, rà soát tìm thêm các lỗi ở cùng luồng; nặng nhất:
- **Nút "Kết nối" (đồng ý hai chiều để mở liên hệ) không còn ở đâu tạo ra.** Bộ xử lý vẫn có, nhưng
  bản tóm tắt phản hồi chỉ có nút "Nhắn tin". Bước "mở liên hệ" của luồng hiện không tới được.
- **Khách đã huỷ, yêu cầu vẫn mở**, môi giới khác vẫn giữ suất và đề xuất được (đã chạy thử).
- **Màn đề xuất trên mini app bỏ mất phường của khách**: khách cần phường An Khê (thuộc Cẩm Lệ,
  Thanh Khê cũ), màn đề xuất vẫn hiện căn ở Sơn Trà "khớp 100%" (đã chạy thử). Bot thì lọc đúng.
  Khi R2 vào, danh sách số phòng/khu/khu loại trừ cũng sẽ mất theo cùng chỗ này.
- **Báo lead cho căn dưới ngưỡng rồi lại từ chối giữ suất**: một môi giới nhận tin "Có lead mới phù
  hợp" với căn 27,5 điểm, bấm giữ suất thì bị "Anh chưa có tin nào phù hợp" (đã chạy thử).

Con số: **24 ca biên**, trong đó **16 lỗi đã xác minh** (7 bằng chạy thử: ca 1, 2, 3, 13, 18, 23,
24; 9 bằng đọc code: ca 4, 6, 9, 12, 15, 16, 17, 19, 21), **2 nghi ngờ chưa kiểm** (ca 11, 22), 6 ca
còn lại đang chạy đúng, là chỗ trống thiết kế hoặc cần anh quyết (ca 5, 7, 8, 10, 14, 20). **10 câu
hỏi** ở mục 4.

---

## 1. Bản đồ luồng hiện tại

Năm vai: **môi giới chủ** (có khách, đăng yêu cầu), **nhóm môi giới** (nhóm Telegram chung),
**môi giới nhận** (có căn, giữ suất và đề xuất), **hàng chờ** (người đến khi đủ suất), **bot Linh**
(gửi mọi tin, chạy việc định kỳ mỗi 30 giây).

Đồng hồ: mọi mốc thời gian lưu dạng số giây tuyệt đối, không phụ thuộc máy đặt ở Calgary. Ngày
hiển thị (ví dụ ngày hết lệnh cấm) đổi sang giờ Việt Nam. Ngoại lệ: hạn mức "mỗi ngày / mỗi tuần"
là 24 giờ và 7 ngày trượt, không theo ngày lịch Việt Nam (xem ca 21).

### Bước 1 — Đăng yêu cầu (chỉ bot)
- **Ai làm:** môi giới chủ, từ hồ sơ khách bấm "Nhờ broker khác tìm" hoặc "Đăng lên nhóm" (khi
  không có căn của mình khớp). Cần gói Max [P1].
- **Kiểm trước khi đăng:** có ít nhất 10 căn đã gửi; khách gấp hoặc bình thường (không phải
  "thấp"); khách này chưa có yêu cầu đang mở; tối đa 3 lần / 24 giờ, 10 lần / 7 ngày, cách nhau
  ít nhất 6 giờ [P2].
- **Lưu:** một yêu cầu gồm môi giới chủ, mã khách, **một dòng tóm tắt chụp lúc đăng** ("2PN Sơn
  Trà <15tr"), mức gấp chụp lúc đăng, trạng thái "mở", mã tin nhóm [P3]. Không lưu bản chụp các
  tiêu chí; các tiêu chí luôn được đọc **sống** từ hồ sơ khách ở các bước sau.
- **Gửi:** tin "CẦN TÌM NHÀ" vào nhóm (tóm tắt, mức gấp, tên Telegram môi giới chủ, không có tên
  hay số khách) [P4]; rồi báo lead chủ động (bước 2).
- **Web:** không có. Mini app không có màn đăng yêu cầu, không có màn xem yêu cầu của mình, không
  đóng được yêu cầu [P5].

### Bước 2 — Báo lead chủ động (chỉ bot)
- **Ai nhận:** mọi môi giới khác, trừ người đã giữ suất/đề xuất, người tắt loại thông báo này,
  người đã được báo cho yêu cầu này; người nhận phải có Pro hoặc còn lượt thử; môi giới chủ phải
  có quyền ghép tự động (Pro) [P6].
- **Điều kiện gửi:** có ít nhất một căn qua lọc cứng theo **hồ sơ khách sống** (không có ngưỡng
  điểm). Tin gồm **tóm tắt chụp lúc đăng** và 3 căn tốt nhất kèm điểm, nút "Đề xuất ngay" mở màn
  đề xuất trên mini app [P6].
- **Lưu:** đánh dấu "đã báo" theo cặp (yêu cầu, môi giới). Mỗi cặp chỉ báo một lần, mãi mãi [P7].
- **Chạy lại khi:** có suất mở lại (bước 5). Không chạy lại khi nhu cầu đổi.

### Bước 3 — Giữ suất (bot và web, cùng một luật)
- **Bot:** môi giới trả lời (reply) tin gốc trong nhóm [P8]. **Web:** nút "Giữ chỗ" ở danh sách
  Liên kết broker [P9]. Cả hai gọi cùng một hàm giữ suất [P10].
- **Luật:** yêu cầu còn mở (trạng thái mở/đủ, dưới 7 ngày tuổi); không phải yêu cầu của chính
  mình; không nợ phí, không bị cấm đề xuất 7 ngày; có ít nhất một căn đạt **40 điểm** theo **hồ sơ
  khách sống**; còn dưới 3 suất (đếm cả người giữ lẫn người đã đề xuất). Đủ 3 thì vào hàng chờ.
- **Lưu:** một dòng phản hồi rỗng (chưa có căn). Giờ tạo dòng là mốc của 60 phút giữ suất.
- **Gửi:** bot nhắn riêng "Anh đã giữ slot … Còn 60 phút", nút mở màn đề xuất [P11]. Nếu không nhắn
  riêng được (môi giới chưa bấm /start), bot nhả suất ngay — **nhưng không báo hàng chờ** (ca 9).
  Web chỉ tải lại danh sách.
- **Khác nhau bot/web:** bot trả lời trong nhóm khi hết suất, kèm gợi ý; web chỉ hiện "đủ".

### Bước 4 — Đề xuất căn (chỉ web)
- **Ai:** môi giới đang giữ suất, trên màn "Đề xuất căn" [P12].
- **Danh sách căn hiện ra:** căn của mình qua lọc cứng, không nháp, không quá 60 ngày chưa xác
  nhận, xếp theo điểm — **nhưng tính theo 5 trường** lấy từ hồ sơ khách sống: ngân sách tối thiểu,
  tối đa, số phòng, quận, loại nhà. **Bỏ phường** (và sẽ bỏ danh sách R2) [P13]. Không có ngưỡng
  điểm tối thiểu.
- **Gửi:** tối đa 5 căn. Máy chủ chấm lại bằng đúng 5 trường đó, loại căn không còn qua lọc, lưu
  danh sách căn và **điểm lúc gửi** [P14]. Lần gửi đầu tiên xếp một tin cho bot: bot báo môi giới
  chủ "Có môi giới phản hồi (1/3)", đến người thứ 3 thì gửi bản tóm tắt đầy đủ và đặt trạng thái
  "đủ" [P15].
- **Gửi lại:** được, bất cứ lúc nào yêu cầu còn mở, thay hẳn danh sách cũ. **Môi giới chủ không được
  báo** khi danh sách đổi [P14].
- **Nhả suất:** nút "Nhả chỗ đã giữ" chỉ hiện khi chưa đề xuất và không có căn nào khớp. Nhả thì
  xếp tin "suất mở lại" [P16].
- **Bot:** không có đường đề xuất riêng; tin nhắn riêng của bot chỉ dẫn sang mini app.

### Bước 5 — Hết giờ giữ suất, hàng chờ (bot chạy mỗi 30 giây)
- Suất giữ quá 60 phút mà chưa đề xuất thì bị xoá; người giữ nhận "Hết 60 phút mà anh chưa gửi đề
  xuất, slot đã mở lại cho người khác" [P17].
- Tin "suất mở lại": người **đầu tiên** trong hàng chờ (chưa từng được báo) nhận "Slot mở lại rồi
  ạ! … reply lại tin gốc để giữ slot"; nhóm nhận một tin trả lời vào tin gốc; rồi chạy lại bước 2
  [P18]. Người trong hàng chờ vẫn phải tự trả lời tin gốc; bot không giữ hộ.

### Bước 6 — Môi giới chủ xem phản hồi, nhắn qua bot (chỉ bot)
- Bản tóm tắt liệt kê "Môi giới 1/2/3" ẩn danh, mỗi người với các căn đã đề xuất và **điểm lưu lúc
  gửi**; nút "Nhắn tin (Môi giới N)" để nhắn chuyển qua bot [P19]. Danh sách này **tính cả người chỉ
  đang giữ suất** (hiện "khớp cao nhất 0%", không có căn) — ca 18.
- Nhắc việc: "có phản hồi chưa xem" sau 24 giờ, cũng đếm cả người chỉ giữ suất [P20].

### Bước 7 — Mở liên hệ (đồng ý hai chiều) — hiện không tới được
- Có bộ xử lý: môi giới chủ bấm "Kết nối" → môi giới nhận được hỏi "Đồng ý / Từ chối" → cả hai đồng ý
  thì bot gửi cho mỗi bên thẻ liên hệ của bên kia [P21].
- **Không có nút nào tạo ra lệnh "Kết nối"** trong toàn bộ bot và mini app (đã tìm mọi chỗ) [P22].
  Thực tế hai bên chỉ nhắn chuyển qua bot và tự để lại số trong tin nhắn.

### Bước 8 — Đóng, hết hạn
- Môi giới chủ đóng từ bot: trạng thái đóng, tin nhóm sửa thành "ĐÃ ĐÓNG — …". Người giữ suất,
  người đã đề xuất **không được báo** [P23].
- Hết 7 ngày kể từ lúc đăng: tự đóng khi có ai đọc danh sách (không có việc chạy riêng). **Không sửa
  tin nhóm, không báo ai** [P24].
- Khách bị huỷ / đã thuê / xoá: **không đụng tới yêu cầu** (ca 13). Xoá hẳn khách không có đường nào
  gọi tới; "xoá" trong app là chuyển sang Đã huỷ [P25].

### Chỗ bot và web khác nhau (tổng hợp)

| Chỗ | Bot | Web |
|---|---|---|
| Tiêu chí dùng để lọc căn | Hồ sơ khách đầy đủ (có phường; R2 sẽ có danh sách) | 5 trường, mất phường và sẽ mất danh sách R2 |
| Ngưỡng điểm | Giữ suất: cần một căn ≥ 40. Báo lead: không ngưỡng | Đề xuất: không ngưỡng |
| Nhả suất | Khi không nhắn riêng được: nhả, không báo hàng chờ | Bấm nhả: nhả và báo hàng chờ |
| Đăng, xem phản hồi, đóng, nhắn, kết nối | Có (trừ kết nối, xem bước 7) | Không có |
| Đề xuất | Không có | Có |

---

## 2. Ca biên

Mỗi ca: kịch bản, hiện code làm gì, vấn đề, nhãn. Cột "Chủ ảo" ở cuối mục cho biết ca đó ảnh hưởng
thế nào khi bot khách thuê dùng lại nửa phía người nhận qua một "môi giới chủ ảo".

### Nhóm A — Nhu cầu đổi

**Ca 1. Sửa nhu cầu khi chưa ai giữ suất.**
Kịch bản: đăng "2PN Sơn Trà <15tr", 10 phút sau khách nói cần 3 phòng.
Hiện tại: hồ sơ khách đổi; yêu cầu không đổi. Tin nhóm vẫn "2PN". Ai đọc tin nhóm và có căn 2
phòng trả lời vào thì bị từ chối "Anh chưa có tin nào phù hợp" (vì luật giữ suất đọc hồ sơ sống).
Ai có căn 3 phòng không biết có lead. Những môi giới đã được báo lead (theo 2 phòng) không bị báo
lại; những ai có căn 3 phòng chưa được báo cũng không được báo vì không có gì chạy lại.
Vấn đề: tin nhóm nói một đằng, luật giữ suất làm một nẻo. Nhãn: **đã chạy thử** (tóm tắt lưu vẫn
"2PN Sơn Trà <15tr" trong khi tóm tắt sống là "3PN Sơn Trà <15tr"; không có tin nào được xếp để
gửi do việc sửa).

**Ca 2. Sửa khi có người giữ suất chưa đề xuất.**
Hiện tại: người giữ không được báo. Màn đề xuất của họ hiện 0 căn và nút "Nhả chỗ đã giữ". Nếu họ
không mở app, suất bị chiếm hết 60 phút rồi họ nhận tin "Hết 60 phút mà anh chưa gửi đề xuất" —
câu này đổ lỗi cho người giữ dù lý do là khách đổi nhu cầu.
Vấn đề: đúng chỗ anh yêu cầu "báo broker và nhả suất". Nhãn: **đã chạy thử** (màn đề xuất: 0 căn,
được nhả; sau 61 phút suất bị nhả với lý do hết giờ).

**Ca 3. Sửa khi đã có người đề xuất.**
Hiện tại: căn đã đề xuất giữ nguyên, điểm giữ nguyên (thử: "khớp 100.0%" cho căn 2 phòng sau khi
khách đổi sang 3 phòng). Màn đề xuất của người đề xuất ghi "Đã gửi 1 căn" nhưng danh sách không hiện
căn đó (danh sách chỉ gồm căn còn qua lọc). Gửi lại bị từ chối "Không có tin nào đạt tiêu chí cứng
của lead". Không nhả được (nút nhả chỉ cho người chưa đề xuất). Suất bị khoá tới khi yêu cầu đóng.
Vấn đề: một suất trong ba bị chiếm bởi một đề xuất không còn hợp, và không có lối ra cho ai. Nhãn:
**đã chạy thử**.

**Ca 4. Sửa khi đã đồng ý hai chiều (đã mở liên hệ).**
Hiện tại: không tới được ca này vì bước "Kết nối" không có nút (bước 7). Nếu bật lại, code cũng không
làm gì khi nhu cầu đổi. Nhãn: **đã đọc code**. Cần anh quyết (câu hỏi Q1).

**Ca 5. Sửa nhiều lần liên tiếp.**
Hiện tại: mỗi lần chỉ ghi đè hồ sơ khách; không có lịch sử, không có giới hạn, không báo ai. Sau khi
thiết kế lại mà mỗi lần sửa đều sửa tin nhóm và báo người giữ suất thì 5 lần sửa trong 10 phút sẽ
thành 5 đợt tin nhắn. Nhãn: **đã đọc code**. Cần chống dồn (mục 3, phần D6).

**Ca 6. Sửa làm nhu cầu rộng ra.**
Kịch bản: từ "2PN" sang "không quan trọng số phòng", hoặc nâng ngân sách tối đa.
Hiện tại: những môi giới trước đây không có căn hợp nay có, nhưng không ai báo họ (báo lead chỉ chạy
khi đăng và khi có suất mở lại). Nếu họ chưa từng được báo, lần chạy lại tiếp theo (khi có suất mở)
sẽ báo họ; nếu không có suất nào mở lại thì không bao giờ. Nhãn: **đã đọc code**.

**Ca 7. Môi giới đề xuất đúng lúc nhu cầu đổi.**
Kịch bản: môi giới đang mở màn đề xuất (danh sách theo nhu cầu cũ), khách sửa, môi giới bấm gửi.
Hiện tại: máy chủ chấm lại theo hồ sơ sống, loại các căn không còn qua lọc **một cách im lặng**, lưu
phần còn lại; hộp thông báo hiện "Đã gửi N căn" với N là số được lưu. Nếu không còn căn nào: từ chối
"Không có tin nào đạt tiêu chí cứng". Hành vi này an toàn, nhưng môi giới không được biết vì sao số
căn gửi ít hơn số đã chọn. Nhãn: **đã đọc code** (đường từ chối khi 0 căn: **đã chạy thử**).

**Ca 8. Đổi mức gấp sau khi đăng.**
Hiện tại: tin nhóm và yêu cầu giữ mức gấp cũ. Đổi sang "thấp" (vốn không được đăng) không đóng yêu
cầu. Nhãn: **đã đọc code**. Nhỏ; câu hỏi Q8.

### Nhóm B — Suất và hàng chờ

**Ca 9. Nhả suất khi bot không nhắn riêng được.**
Kịch bản: môi giới chưa từng bấm /start với bot, trả lời tin nhóm.
Hiện tại: giữ suất thành công, nhắn riêng thất bại, bot nhả suất và trả lời trong nhóm. Không xếp
tin "suất mở lại" → người trong hàng chờ không được báo, khác hẳn đường nhả trên web. Nhãn: **đã đọc
code**.

**Ca 10. Hàng chờ khi suất được nhả.**
Hiện tại: chỉ người đầu tiên chưa được báo trong hàng chờ nhận tin, mỗi người tối đa một lần; tin
cũng đăng vào nhóm. Người được báo phải tự trả lời tin gốc; người khác thấy tin nhóm cũng có thể
giành trước. Đây là thiết kế đã duyệt (lượt RX), chạy đúng. Lưu ý: khi thêm "nhả vì nhu cầu đổi", nên
dùng lại đúng đường này. Nhãn: **đã đọc code**.

**Ca 11. Tin "suất mở lại" khi tin gốc trong nhóm đã bị xoá.**
Hiện tại: tin nhóm được gửi dạng trả lời tin gốc. Nếu Telegram từ chối vì tin gốc không còn, lỗi
không được bắt riêng, cả bước bị bỏ — gồm cả việc chạy lại báo lead chủ động đặt ngay sau đó. Người
đầu hàng chờ vẫn kịp nhận tin vì bước đó chạy trước. Nhãn: **chưa kiểm** (cách Telegram từ chối khi
trả lời một tin đã xoá chưa thử; thứ tự bước trong code thì đã đọc).

**Ca 12. Người giữ suất bị khoá hoặc hết gói giữa chừng.**
Hiện tại: nợ phí hoặc bị cấm 7 ngày thì bị từ chối ngay lúc đề xuất (cùng câu trên bot và web), suất
nằm đó tới hết 60 phút rồi tự nhả. Gói cước: giữ suất và đề xuất **không kiểm gói**; lượt thử "Match
liên broker" chỉ được đọc, **không có chỗ nào trừ** — môi giới gói miễn phí luôn thấy "còn 3 lượt" và
nhận lead mãi. Nhãn: **đã đọc code** (tìm mọi chỗ gọi hàm trừ lượt thử: chỉ có một lối API chung,
mini app không gọi). Câu hỏi Q10.

**Ca 13. Khách bị huỷ (hoặc đã thuê) khi yêu cầu đang mở.**
Hiện tại: yêu cầu vẫn mở, tin nhóm không đổi, môi giới khác vẫn giữ suất được. Nhãn: **đã chạy thử**
(huỷ khách → yêu cầu "mở", giữ suất "thành công").

**Ca 14. Khách bị xoá hẳn.**
Hiện tại: không có đường nào trong bot hay mini app xoá hẳn khách (chỉ huỷ). Nếu sau này có, yêu cầu
sẽ trỏ tới khách không tồn tại; luật giữ suất khi đó đọc hồ sơ rỗng nên **mọi căn đều qua lọc**, màn
đề xuất cũng vậy. Nhãn: **đã đọc code**. Phòng xa: khi thêm xoá khách phải đóng yêu cầu trước.

**Ca 15. Yêu cầu hết hạn 7 ngày khi có người đang giữ suất.**
Hiện tại: người giữ bị từ chối "Yêu cầu này đã hết hạn" khi bấm gửi; việc nhả suất hết giờ bỏ qua
yêu cầu đã đóng nên người giữ không nhận tin nào. Tin nhóm không được sửa thành "đã đóng". Nhãn:
**đã đọc code**.

**Ca 16. Môi giới chủ đóng yêu cầu khi có người giữ/đã đề xuất.**
Hiện tại: tin nhóm sửa thành "ĐÃ ĐÓNG"; người giữ và người đã đề xuất không được báo. Nhãn: **đã
đọc code**.

### Nhóm C — Đề xuất, căn, phản hồi

**Ca 17. Căn đã đề xuất bị cho thuê hoặc xoá.**
Hiện tại: căn xoá chỉ đổi trạng thái, vẫn đọc được, nên bản tóm tắt cho môi giới chủ vẫn liệt kê căn
đã thuê/đã xoá kèm điểm lúc gửi. Nhãn: **đã đọc code**. Cùng cơ chế với ca 3 (điểm đóng băng); sửa
chung.

**Ca 18. Bản tóm tắt phản hồi tính cả người chỉ giữ suất.**
Hiện tại: "Có 2 môi giới phản hồi", trong đó "Môi giới 1 (khớp cao nhất 0%)" không có căn nào — đó
là người mới giữ suất. Môi giới chủ còn có nút nhắn tin cho người này. Nhắc "phản hồi chưa xem" cũng
đếm người chỉ giữ suất. Nhãn: **đã chạy thử** (bản tóm tắt), **đã đọc code** (nhắc việc).

**Ca 19. Người đề xuất đổi danh sách sau khi đã gửi.**
Hiện tại: được phép bất cứ lúc nào yêu cầu còn mở; môi giới chủ không được báo; bản tóm tắt họ xem
lần sau sẽ khác lần trước mà không có dấu hiệu. Nhãn: **đã đọc code**.

**Ca 20. Người đăng tự đề xuất căn của mình.**
Hiện tại: bị chặn ở cả hai phía — giữ suất trả về "của chính mình" (bot im lặng), danh sách web không
hiện yêu cầu của mình, gửi đề xuất bị từ chối "chưa giữ slot". Chạy đúng. Chưa chặn: cùng một căn thật
được hai môi giới đăng (trùng căn liên môi giới) — ngoài phạm vi tài liệu này. Nhãn: **đã đọc code**.

**Ca 21. Hạn mức đăng theo "hôm nay / mai".**
Hiện tại: hạn mức là 3 lần trong **24 giờ trượt**, nhưng câu báo nói "đã đăng 3 yêu cầu hôm nay rồi.
Mai đăng tiếp nhé". Đăng 3 lần lúc 22 giờ (giờ VN), sáng hôm sau 8 giờ vẫn bị chặn. Tương tự "tuần
này / tuần sau" là 7 ngày trượt. Nhãn: **đã đọc code**. Liên quan trực tiếp: nếu "sửa nhu cầu =
đóng và đăng lại" thì môi giới vướng chặn 6 giờ và hạn mức này (câu hỏi Q2).

**Ca 22. Hai yêu cầu mở cho cùng một khách.**
Hiện tại: chặn bằng một lần kiểm "khách này đã có yêu cầu mở chưa" trước khi đăng, không khoá. Bấm
hai lần thật nhanh có thể lọt hai yêu cầu (kiểm xong cả hai rồi mới tạo). Hai hồ sơ khách trùng của
cùng một người cũng lọt. Nhãn: **chưa kiểm** (cuộc đua chưa dựng; khả năng thấp vì bot xử lý tuần tự
từng cập nhật của một người, nhưng chưa đo).

**Ca 23. Báo lead cho căn mà luật giữ suất không chấp nhận.**
Hiện tại: báo lead gửi khi có căn qua lọc cứng, không có ngưỡng; giữ suất đòi một căn ≥ 40 điểm.
Căn cũ (30–60 ngày chưa xác nhận, nhân 0,5), ít dữ liệu, khách không ghi số phòng → điểm dưới 40.
Nhãn: **đã chạy thử** (căn 27,5 điểm được đưa vào tin báo lead; giữ suất bị từ chối "chưa có tin nào
phù hợp").

**Ca 24. Màn đề xuất trên mini app bỏ phường của khách.**
Kịch bản: khách cần phường An Khê (gồm phần Cẩm Lệ và Thanh Khê cũ), không ghi quận.
Hiện tại: bot và luật giữ suất chỉ nhận căn ở Cẩm Lệ, Thanh Khê; màn đề xuất trên mini app hiện thêm
căn ở Sơn Trà, điểm 100. Gửi được luôn, vì máy chủ chấm lại cũng bằng 5 trường. Ngoài ra tin nhóm của
khách này không có khu nào (dòng tóm tắt chỉ in quận). Nhãn: **đã chạy thử**. Khi R2 vào, danh sách
số phòng, danh sách khu và khu loại trừ cũng sẽ mất ở đúng chỗ này — R2 đã có hàm lấy đủ tiêu chí
nhưng màn đề xuất chưa gọi nó.

### Chủ ảo của bot khách thuê đi qua từng ca

Bot khách thuê (tài liệu thiết kế bot khách bậc 1) dùng một "môi giới chủ ảo" và một hồ sơ khách ẩn
cho mỗi yêu cầu, để tái dùng nguyên bước 3–6.

| Ca | Ảnh hưởng với chủ ảo |
|---|---|
| 1–3, 5–7 | Nặng hơn với môi giới: người thuê tự sửa trong chat (ví dụ "thôi lấy 1 phòng cũng được") nhiều hơn môi giới sửa. Thiết kế lại phải chạy với mọi đường ghi vào hồ sơ khách, kể cả đường bot khách ghi vào hồ sơ ẩn |
| 4 | Thay bằng "khách đã chọn môi giới": sau khi chọn, sửa nhu cầu chỉ báo môi giới được chọn |
| 8 | Bot khách không có mức gấp kiểu môi giới; giữ "bình thường" |
| 9 | Không đổi |
| 12 | Luật nhận lead của bot khách (Q2 tài liệu bot khách: không trừ lượt thử) khác luật môi giới; cần tách rõ khi sửa ca 12 |
| 13–16 | Người thuê đóng yêu cầu ("tìm được rồi") hoặc hết hạn: phải đóng và báo người giữ suất. Hiện chưa có — lượt R5 bot khách sẽ dựa vào đường đóng này |
| 18 | Trang gợi ý cho người thuê không được hiện người chỉ giữ suất như một "môi giới phản hồi" |
| 19 | Người thuê đã xem trang gợi ý rồi môi giới đổi danh sách: trang phải phản ánh hoặc khoá danh sách sau khi người thuê mở |
| 20 | Chủ ảo không có căn, không cần chặn thêm |
| 21–22 | Bot khách có hạn mức riêng (một yêu cầu mở mỗi tài khoản, 3 yêu cầu / 7 ngày) |
| 23–24 | Giống hệt môi giới; R2 là tiền đề vì người thuê hay nói danh sách khu |
| 7 (mở liên hệ) | Chủ ảo không dùng bước "Kết nối"; người thuê chọn môi giới. Bước 7 cho môi giới–môi giới vẫn cần anh quyết riêng (Q9) |

---

## 3. Thiết kế lại

### D1. Lưu bản chụp tiêu chí trên yêu cầu
Lúc đăng, lưu kèm yêu cầu một bản chụp đủ các tiêu chí dùng để ghép (ngân sách tối thiểu/tối đa, số
phòng, quận, phường, loại nhà, và sau R2: danh sách số phòng, danh sách khu, khu loại trừ) cùng một
số phiên bản bắt đầu từ 1. Mọi bước sau (báo lead, giữ suất, màn đề xuất, chấm lại) đọc bản chụp này,
không đọc hồ sơ khách. Lý do: hiện mỗi bước đọc một thứ (tin nhóm đọc dòng chụp, luật giữ suất đọc hồ
sơ đầy đủ, màn web đọc 5 trường) nên chúng lệch nhau; khi có bản chụp, "nhu cầu đổi" trở thành một sự
kiện rõ ràng: bản chụp mới khác bản chụp cũ.

Cổng kiểm: test "sau khi tạo yêu cầu, sửa hồ sơ khách, luật giữ suất vẫn dùng tiêu chí của yêu cầu
cho tới khi bước đồng bộ chạy" — đỏ trên code hiện tại (luật giữ suất đọc hồ sơ sống).

### D2. Một nơi phát hiện "nhu cầu đổi"
Đặt việc so sánh trong hàm ghi hồ sơ khách dùng chung (mọi đường sửa của bot, mini app, và sau này
bot khách đều đi qua đó). Khi các trường tiêu chí đổi và khách có yêu cầu đang mở: xếp một việc "nhu
cầu đổi" cho yêu cầu đó, không gửi gì ngay. Đổi tên, số điện thoại, ghi chú, ngày dọn vào, thú cưng,
thời hạn thuê: không kích hoạt. Đổi trạng thái khách sang Đã huỷ / Đã thuê / Đóng: xếp việc "đóng yêu
cầu vì khách đóng" (D7).

Cổng kiểm: test tham số hoá qua **ba đường sửa** (bot sửa nhu cầu, bot bổ sung yêu cầu, mini app sửa
khách) — mỗi đường phải sinh đúng một việc "nhu cầu đổi". Đỏ trên code hiện tại (không đường nào sinh).
Test phủ thêm: sửa tên khách thì không sinh việc.

### D3. Một hàm đồng bộ dùng chung, chạy trong vòng 30 giây của bot
Hàm này ở tầng dữ liệu, không gửi tin, trả về danh sách việc phải gửi; bot chỉ việc gửi. Cả đường
bot lẫn đường web cùng đi qua đây vì nó được gọi từ hàng việc chung. Các bước, theo thứ tự:

1. **Gom sửa:** chỉ chạy khi lần sửa cuối đã qua **5 phút** (khách hay nói liền vài câu). Lấy tiêu chí
   hiện tại của khách làm bản chụp mới, tăng số phiên bản.
2. **Sửa tin nhóm** thành tóm tắt mới, thêm dòng "Đã cập nhật nhu cầu lúc HH:MM (giờ VN)". Tóm tắt phải
   in cả phường và danh sách khu (sửa luôn ca 24 phần tóm tắt).
3. **Người giữ suất chưa đề xuất — "quét nhanh":**
   - Quét **kho của chính người giữ suất**, bằng đúng luật giữ suất: lọc cứng theo bản chụp mới
     (gồm danh sách số phòng/khu/khu loại trừ khi có R2: căn phải khớp ít nhất một mục của mỗi danh
     sách và không rơi vào khu loại trừ), bỏ nháp, bỏ căn quá 60 ngày, rồi xem căn tốt nhất có đạt
     **40 điểm** không.
   - Còn căn đạt: giữ suất, **đặt lại 60 phút từ lúc báo** (câu hỏi Q4), nhắn "Khách vừa đổi nhu cầu:
     … Anh còn N căn hợp, còn 60 phút để gửi".
   - Không còn căn đạt: nhả suất, nhắn "Khách vừa đổi nhu cầu thành …, kho của anh không còn căn hợp
     nên em đã nhả suất cho người khác. Có căn hợp thì trả lời lại tin gốc nhé", rồi đưa vào đường
     "suất mở lại" sẵn có (người đầu hàng chờ + tin nhóm + chạy lại báo lead).
4. **Người đã đề xuất:** chấm lại từng căn đã gửi theo bản chụp mới (lọc cứng, mức sàn ngân sách,
   còn gửi được, không quá cũ) và lưu điểm mới cùng cờ "còn hợp / không còn hợp" cho từng căn.
   - Còn ít nhất một căn hợp: giữ đề xuất, nhắn "N căn không còn hợp với nhu cầu mới, anh có thể đổi
     danh sách" (không bắt buộc làm gì).
   - Không còn căn nào hợp: chuyển về trạng thái "đang giữ suất" với 60 phút mới, nếu kho người đó
     còn căn đạt 40 (như bước 3); không còn thì nhả và báo như bước 3. Đây là phần gỡ cho ca 3.
5. **Cặp đã mở liên hệ** (nếu bật lại bước 7): không đụng tới suất, chỉ nhắn cả hai bên nhu cầu mới.
6. **Nhu cầu rộng ra:** chạy lại báo lead chủ động. Luật "mỗi cặp chỉ báo một lần" giữ nguyên; người
   chưa từng được báo mà nay có căn hợp sẽ được báo. Người đã được báo trước đó nhưng nay có căn hợp
   hơn thì không báo lại (câu hỏi Q6).
7. **Trạng thái:** nếu số đề xuất còn hợp tụt dưới 3 thì trạng thái từ "đủ" về "mở".
8. **Môi giới chủ:** một tin tổng kết "Đã cập nhật nhu cầu lên nhóm. Đề xuất cũ: X căn còn hợp, Y căn
   không còn hợp. Đã nhả Z suất". Bản tóm tắt phản hồi chỉ liệt kê căn còn hợp kèm điểm mới, và một
   dòng "Y căn đã ẩn vì không còn hợp".

Cổng kiểm (mỗi test đỏ trên code hiện tại):
- Tin nhóm: sửa số phòng → sau một vòng bot, tin nhóm được sửa với tóm tắt mới (giả lập lệnh sửa tin
  của Telegram và kiểm nội dung).
- Người giữ suất không còn căn: dựng như kịch bản chạy thử ở ca 2 → sau một vòng bot, suất bị xoá,
  người giữ nhận câu "đổi nhu cầu" (không phải câu "hết 60 phút"), một tin "suất mở lại" được xếp.
- Người giữ suất còn căn: suất còn, hạn được đặt lại.
- Đề xuất không còn hợp: dựng như ca 3 → điểm lưu được chấm lại, căn mang cờ "không còn hợp", bản tóm
  tắt của môi giới chủ không còn dòng "khớp 100.0%" cho căn đó; người đề xuất lấy lại được suất để gửi.
- Rộng ra: môi giới có căn 3 phòng chưa từng được báo → được báo đúng một lần.
- Đối chiếu bot = web: cùng một yêu cầu, danh sách căn (và điểm) của tin báo lead, luật giữ suất, màn
  đề xuất và lúc gửi đề xuất phải giống hệt nhau — với khách có phường (ca 24) và, sau R2, khách có
  danh sách khu. Đỏ hôm nay ở ca phường.
- Phá thử: tắt bước 3 bằng thay hàm trong tiến trình → test người giữ suất phải đỏ.

### D4. Màn đề xuất và lúc gửi đề xuất dùng đủ tiêu chí
Bỏ việc tự dựng 5 trường ở hai chỗ trên máy chủ; đọc bản chụp của yêu cầu (D1). Trước khi có D1, tối
thiểu dùng hàm lấy đủ tiêu chí của R2. Màn đề xuất hiện thêm các căn đã gửi nhưng không còn hợp, gạch
và ghi "không còn hợp nhu cầu mới", để người đề xuất hiểu vì sao.
Cổng kiểm: test ca 24 (khách phường An Khê, căn Sơn Trà không được hiện) — đỏ hôm nay.

### D5. Một ngưỡng cho "có căn hợp"
Báo lead chỉ gửi khi người nhận có căn đạt cùng ngưỡng 40 điểm mà luật giữ suất đòi. Quét nhanh ở D3
dùng đúng hàm đó. Như vậy "được báo lead", "giữ được suất" và "còn giữ được suất sau khi nhu cầu đổi" là
một câu hỏi duy nhất.
Cổng kiểm: test ca 23 (căn 27,5 điểm không được đưa vào tin báo lead) — đỏ hôm nay.

### D6. Chống dồn và chống lạm dụng
- Gom sửa 5 phút (D3 bước 1).
- Tối đa **3 lần cập nhật có hiệu lực cho mỗi yêu cầu** (câu hỏi Q2). Lần thứ tư: bot báo môi giới chủ
  "Nhu cầu đã đổi 3 lần, muốn đổi tiếp anh đóng yêu cầu và đăng lại nhé" và không sửa tin nhóm; hồ sơ
  khách vẫn lưu thay đổi.
- Cập nhật **không tính** vào hạn mức đăng 3/ngày, 10/tuần và không chịu chặn 6 giờ.
- Hạn 7 ngày vẫn tính từ lúc đăng, không gia hạn bằng sửa (câu hỏi Q7).
Cổng kiểm: sửa 5 lần trong 2 phút → đúng một lần sửa tin nhóm; lần cập nhật thứ tư bị từ chối với câu
báo; hạn mức đăng không đổi sau 3 lần cập nhật. Đỏ hôm nay (không có cập nhật nào).

### D7. Khách đóng thì yêu cầu đóng
Khách chuyển sang Đã huỷ / Đã thuê / Đóng → đóng yêu cầu với lý do "khách đóng", sửa tin nhóm thành
"ĐÃ ĐÓNG", nhắn người giữ suất và người đã đề xuất "Khách đã tìm được nhà / đã dừng tìm". Dùng chung
một hàm đóng cho ba đường: môi giới chủ đóng, hết hạn 7 ngày, khách đóng — để ca 15, 16 cũng được báo.
Cổng kiểm: test ca 13 (huỷ khách → yêu cầu đóng, giữ suất bị từ chối "đã đóng") — đỏ hôm nay; test hết
hạn → tin nhóm được sửa và người giữ suất được báo — đỏ hôm nay.

### D8. Sửa kèm các lỗi cùng luồng
| Lỗi | Sửa | Test phải đỏ hôm nay |
|---|---|---|
| Ca 9: nhả khi không nhắn riêng được | Đi qua cùng đường "suất mở lại" như web | Nhắn riêng ném lỗi → có một tin "suất mở lại" được xếp |
| Ca 11: tin gốc bị xoá | Bắt lỗi riêng cho tin nhóm; nếu tin gốc mất thì gửi tin thường; báo lead vẫn chạy | Giả lập Telegram từ chối trả lời → báo lead chủ động vẫn được gọi |
| Ca 18: tính người chỉ giữ suất | Bản tóm tắt và nhắc việc chỉ đếm người đã đề xuất | Một người giữ + một người đề xuất → "Có 1 môi giới phản hồi" |
| Ca 19: đổi danh sách không báo | Mỗi lần đổi danh sách xếp tin báo môi giới chủ (gộp nếu nhiều lần trong 10 phút) | Gửi lại danh sách khác → môi giới chủ nhận tin |
| Ca 21: "hôm nay / mai" | Hoặc đổi câu thành "trong 24 giờ qua", hoặc tính theo ngày lịch giờ VN (câu hỏi cho anh nếu muốn theo ngày lịch; khuyến nghị đổi câu, không đổi luật) | Câu báo khớp luật |
| Bước 7: không có nút Kết nối | Câu hỏi Q9 | — |

### Thứ tự đề xuất cho các lượt code
1. R2 vào nhánh chính (đang làm) — tiền đề cho danh sách khu.
2. Lượt "tiêu chí một nguồn": D1 + D4 + D5 (sửa ca 23, 24). Tệp: tầng dữ liệu ghép, máy chủ mini app phần
   đề xuất.
3. Lượt "nhu cầu đổi": D2 + D3 + D6. Tệp: tầng dữ liệu khách (chỉ thêm việc xếp), tầng dữ liệu ghép,
   phần ghép của bot.
4. Lượt "đóng và báo": D7 + D8.
5. Bot khách R5 dựa trên 3 và 4.

---

## 4. Câu hỏi cho anh Khanh

| # | Câu hỏi | Khuyến nghị | Lý do |
|---|---|---|---|
| Q1 | Khi hai bên đã đồng ý mở liên hệ mà khách đổi nhu cầu thì sao? | Giữ kết nối, không rút suất, chỉ nhắn cả hai bên nhu cầu mới | Liên hệ đã lộ thì không rút lại được; hai người đã nói chuyện trực tiếp, họ tự xử lý tốt hơn bot |
| Q2 | Cập nhật nhu cầu có tính vào hạn mức đăng (3/ngày, 10/tuần, cách 6 giờ) không? | Không tính, nhưng tối đa 3 lần cập nhật mỗi yêu cầu; quá thì phải đóng và đăng lại (lúc đó mới tính hạn mức) | Tính vào hạn mức thì môi giới sẽ đóng-đăng lại và mất hết đề xuất cũ; không giới hạn thì một yêu cầu thành kênh spam nhóm |
| Q3 | Ngưỡng "người giữ suất còn căn hợp"? | Đúng luật giữ suất hiện tại: qua lọc cứng và có ít nhất một căn ≥ 40 điểm | Một luật cho "được giữ" và "còn giữ được"; ngưỡng khác nhau sẽ sinh ca "vừa giữ được đã bị nhả" |
| Q4 | Người giữ suất còn căn hợp sau khi đổi: giữ nguyên thời gian còn lại hay đặt lại 60 phút? | Đặt lại 60 phút | Người đó phải chọn lại căn theo nhu cầu mới; nếu chỉ còn 5 phút thì vô lý |
| Q5 | Căn đã đề xuất không còn hợp: ẩn khỏi bản tóm tắt hay hiện gạch? | Ẩn với môi giới chủ, kèm dòng "Y căn đã ẩn vì không còn hợp"; hiện gạch cho người đề xuất | Môi giới chủ cần danh sách sạch để chọn; người đề xuất cần biết lý do |
| Q6 | Nhu cầu rộng ra: có báo lại người đã từng được báo lead không? | Không; chỉ báo người chưa từng được báo, cộng người đầu hàng chờ khi có suất nhả | Báo lại cùng một yêu cầu dễ thành spam; người đã được báo vẫn thấy tin nhóm đã sửa |
| Q7 | Hạn 7 ngày tính từ lúc đăng hay từ lần sửa cuối? | Từ lúc đăng | Sửa không được dùng làm cách kéo dài yêu cầu |
| Q8 | Đổi mức gấp sau khi đăng (kể cả sang "thấp")? | Chỉ sửa nhãn trong tin nhóm, không đóng, không tính là cập nhật nhu cầu | "Thấp" chặn lúc đăng là để chống spam, không phải lý do đóng yêu cầu đã có người làm |
| Q9 | Bước "Kết nối" (đồng ý hai chiều mở liên hệ) giữa môi giới với môi giới hiện không có nút: bật lại hay bỏ hẳn? | Bật lại trong bản tóm tắt phản hồi, chỉ cho người đã đề xuất | Đây là bước cuối của luồng đã thiết kế; hiện môi giới phải tự để số trong tin nhắn chuyển, mất cả số liệu "mở liên hệ" |
| Q10 | Lượt thử "Match liên broker" chưa bao giờ bị trừ: trừ lúc nào? | Trừ khi gửi đề xuất lần đầu cho một yêu cầu (không trừ khi giữ suất, không trừ khi nhận báo lead); yêu cầu từ bot khách không trừ (theo Q2 tài liệu bot khách) | Trừ lúc giữ suất thì người bị nhả vì khách đổi nhu cầu mất lượt oan |

---

## 5. Phụ lục — vị trí trong mã

Đường dẫn tính từ thư mục repo; số dòng tại commit 8ce855d.

**Luồng (mục 1)**
- [P1] Đăng cần gói Max: `bot.py:1269-1277`; `db/gate.py:21` (`"broadcast": "max"`).
- [P2] Kiểm trước khi đăng: `db/match.py:306-345` (`can_broadcast`), hạn mức `config.py:41-43`.
- [P3] Tạo yêu cầu, tóm tắt chụp: `feat_match.py:413` (`_client_req_summary`), `:428-430`; `db/match.py:134-152`; bảng `db/core.py:156-168` (mã khách bắt buộc).
- [P4] Tin nhóm: `feat_match.py:229-239` (`_broadcast_text`), gửi `:415-417`.
- [P5] Web không đọc yêu cầu của mình: tìm `list_responses|list_broker_requests|open_request_for_client` trong `webapp/` — không có kết quả.
- [P6] Báo lead: `feat_match.py:600-690` (`notify_matching_brokers`); tóm tắt chụp `:623`; ứng viên theo hồ sơ sống `:652-653`; môi giới chủ cần Pro `:634`; người nhận `db/matching.py:302-315`.
- [P7] Báo một lần: `db/notify.py:11-33`; bảng `db/core.py:773-778`.
- [P8] Giữ suất từ nhóm: `feat_match.py:937-1014` (`on_group_reply`); bộ xử lý đăng ký `bot.py:1498`.
- [P9] Giữ suất từ web: `webapp/api.py:945-953`; giao diện `webapp/static/v2/pages-lists.js:589-632`.
- [P10] Luật giữ suất: `db/match.py:815-867` (`hold_slot`); ngưỡng 40 `:685`, `:770-784` (`inventory_refusal`, đọc hồ sơ sống `:781`); mở/đóng `:714-723`; nợ/cấm `:756-767`.
- [P11] Nhắn riêng sau khi giữ: `feat_match.py:556-575`; nhả khi lỗi `:1003-1011`.
- [P12] Màn đề xuất: `webapp/api.py:783-884`; giao diện `webapp/static/v2/pages-more.js:443-589`.
- [P13] Năm trường: `webapp/api.py:818-824` và `:996-1002`; truy vấn `db/match.py:499-513` (`get_propose_request`).
- [P14] Gửi đề xuất: `webapp/api.py:956-1024`; lưu `db/match.py:516-540`; câu "gửi lại sẽ thay danh sách đã gửi" `pages-more.js:525`.
- [P15] Báo môi giới chủ: `feat_match.py:779-790`, `:578-597`.
- [P16] Nhả trên web: `webapp/api.py:887-907`; `db/match.py:562-595` (`release_empty_slot`, không xếp tin).
- [P17] Hết 60 phút: `db/match.py:951-977`; `feat_match.py:703-725`; câu báo `:695-697`; vòng 30 giây `bot.py:99-107`.
- [P18] Suất mở lại: `feat_match.py:745-778`; hàng chờ `db/match.py:980-1002`, bảng `db/core.py:782-797`.
- [P19] Bản tóm tắt phản hồi: `feat_match.py:327-353` (điểm lưu `:339-347`), `:356-366`, `:1017-1037`; nhắn chuyển `:1040-1123`.
- [P20] Nhắc phản hồi chưa xem: `db/remind_backlog.py:54-67`; `feat_remind_backlog.py:69`.
- [P21] Kết nối: `feat_match.py:1143-1270`; `db/match.py:25-64`; định tuyến `bot.py:1296-1301`.
- [P22] Không nút nào tạo `mresp:connect:` — tìm trong toàn repo chỉ thấy chú thích `feat_match.py:1147` và định tuyến `bot.py:1296`.
- [P23] Đóng: `feat_match.py:524-553`; `db/match.py:229-233`.
- [P24] Hết hạn: `db/match.py:249`, `:255-269`; gọi lười ở `:166`, `:178`, `:197`, `:239`, `:313`, `:912`.
- [P25] Khách: sửa `db/clients.py:236-356`; xoá hẳn `:520-530` (không có chỗ gọi); trạng thái đóng `:602`; huỷ `db/client_rules.py:96-105`, gọi từ `feat_clients.py:2027`, `webapp/api_clients_deals.py:396`.

**Ca biên (mục 2)**
- Ca 1–3, 7: đường sửa khách không chạm yêu cầu — `feat_clients.py:1379-1386` (sửa nhu cầu), `:885-919` (bổ sung yêu cầu, chỉ điền chỗ trống), `webapp/api_clients_deals.py:309-367`. Lọc lại lúc gửi `webapp/api.py:1003-1009`. Màn hiện "đã gửi" nhưng không hiện căn: `pages-more.js:503-506`, `:525`. Không nhả khi đã gửi: `db/match.py:585-587`; nút nhả `webapp/api.py:850-851`.
- Ca 4: [P21], [P22].
- Ca 6: báo lead chỉ gọi ở `feat_match.py:434` và `:776`.
- Ca 8: mức gấp chụp `db/match.py:134-146`; sửa mức gấp `feat_clients.py:1327-1342`.
- Ca 9: `feat_match.py:1005-1011` so với `webapp/api.py:895-906`.
- Ca 11: `feat_match.py:765-778` (gửi tin nhóm không có khối bắt lỗi riêng; lỗi rơi xuống `:914-916`).
- Ca 12: `db/match.py:880-882`; đọc lượt thử `webapp/api.py:918`, `db/matching.py:312`; hàm trừ `db/trial.py:62`, chỉ gọi ở `webapp/api.py:646`; mini app không gọi (`webapp/static/v2/api2.js:179-180` chỉ có đọc).
- Ca 13–14: [P25]; giữ suất với khách không tồn tại `db/match.py:781-782`; LEFT JOIN `:503-507`.
- Ca 15: `db/match.py:970` (bỏ qua yêu cầu đã đóng), `:878-879`.
- Ca 16: [P23].
- Ca 17: xoá mềm `db/listings.py:21`, `feat_listings.py:561`; đọc mọi trạng thái `db/listings.py:128-134`; dùng ở `feat_match.py:343`.
- Ca 18: `db/match.py:423-431` (mọi dòng); `feat_match.py:335`, `:340`, `:350-352`; `db/remind_backlog.py:57-64`.
- Ca 19: `webapp/api.py:1013-1022` (chỉ báo lần đầu).
- Ca 20: `db/match.py:826-827`, `:927`, `:883-885`.
- Ca 21: `db/match.py:272-290`; câu báo `feat_match.py:259-264`.
- Ca 22: `db/match.py:326-329` (kiểm), `feat_match.py:399` rồi `:428` (tạo), không khoá.
- Ca 23: `feat_match.py:652-655` (không ngưỡng) so với `db/match.py:783-784` (ngưỡng 40); hệ số cũ `db/matching.py:36-42`.
- Ca 24: [P13]; phường trong điểm `db/matching.py:150-155`; luật khu `locations.py:349-364`; tóm tắt chỉ in quận `feat_clients.py:145-146`. R2: hàm lấy đủ tiêu chí đang ở cây làm việc `D:\TrueNest\TrueNestCodex15`, chưa vào nhánh chính.

**Chạy thử**
- Hai kịch bản dựng trên cơ sở dữ liệu tạm trong thư mục tạm của phiên (kiểm đường dẫn không nằm trong repo trước khi chạy), gọi hàm thật của bot và máy chủ mini app, không mạng. Kết quả chính:
  - Sau khi đổi 2 → 3 phòng: tóm tắt lưu "2PN Sơn Trà <15tr", tóm tắt sống "3PN Sơn Trà <15tr"; màn đề xuất người giữ suất 0 căn, được nhả; người đã đề xuất: đã gửi 1 căn, màn hiện 0 căn, điểm lưu 100.0, gửi lại bị 422 "Không có tin nào đạt tiêu chí cứng của lead"; bản tóm tắt "Có 2 môi giới phản hồi … Môi giới 1 (khớp cao nhất 0%) … khớp 100.0%"; sau 61 phút suất người giữ bị nhả với lý do hết giờ.
  - Khách huỷ: yêu cầu "mở", giữ suất "held".
  - Khách phường An Khê: luật bot 2 căn (Thanh Khê, Cẩm Lệ); màn web 3 căn (thêm Sơn Trà, 100 điểm).
  - Căn 45 ngày chưa xác nhận, 1 ảnh, khách không ghi số phòng: điểm 27,5 vào tin báo lead; giữ suất bị "no_inventory".
- Danh mục có 5 phường mới trải trên hơn một quận cũ (An Khê, Hải Vân, Hòa Khánh, Hòa Xuân, Liên Chiểu) — đây là nơi ca 24 lộ ra; với phường thuộc một quận cũ duy nhất, hệ thống tự điền quận nên màn web vẫn lọc đúng.

**Chưa kiểm**
- Telegram có cho bot sửa tin của chính nó trong nhóm sau nhiều ngày không (D3 bước 2 dựa vào đó; đóng yêu cầu hiện cũng dựa vào đó). Cần thử trên nhóm thật.
- Telegram từ chối thế nào khi trả lời một tin nhóm đã xoá (ca 11).
- Cuộc đua bấm đăng hai lần (ca 22).


---

## Luồng bot sale: tin nhắn và màn hình

Thêm ngày 20/10/2026 (giờ Việt Nam), cập nhật cùng ngày theo phạm vi chủ dự án chốt. Mô tả luồng khách thuê đăng yêu cầu qua bot khách, môi giới nhận qua bot môi giới và channel, kèm mọi tin nhắn hai bên nhận được. Mỗi bước, tin, màn đều đánh dấu **Bản đầu** hoặc **Để sau**. Nhãn bằng chứng: **đã xác minh** / **suy luận** / **chưa ai kiểm**. Tin mẫu viết theo giọng bot hiện tại: bot xưng "em", gọi môi giới là "anh", gọi khách là "anh/chị"; tên và số điện thoại trong ví dụ để dạng [tên], [số điện thoại]. Đường dẫn mini app trong ngoặc là đường dự kiến, chưa có trong mã.

### Phạm vi: Bản đầu và Để sau

**Bản đầu** (chỉ vòng lõi):

- Khách đăng qua bot khách: chặn cứng 1 yêu cầu đang mở (muốn đổi thì sửa hoặc đóng rồi mở mới); tối đa 3 yêu cầu mới mỗi 7 ngày, admin mở khoá.
- Bot đăng channel bot sale, nút Giữ suất. Bấm thì quét kho: có căn từ 40 điểm thì giữ ngay (3 suất); kho trống thì nhận lượt tìm căn 1 tiếng ngoài 3 suất, số lượt tìm tối đa bằng số suất trống.
- Chỉ đề xuất căn đã xác nhận còn trống trong 7 ngày. Căn quá 7 ngày vẫn hiện, kèm nút Xác nhận còn trống ngay tại chỗ. Quét kho cũng chỉ tính căn trong 7 ngày (lưu ý: trang Hôm nay của app đang dùng mốc 14 ngày, hai mốc lệch nhau).
- Mỗi môi giới gửi đề xuất thì bot khách báo khách một tin riêng. Mỗi đề xuất có nút Liên hệ môi giới này: bấm thì bot xin số khách; khách chọn được nhiều môi giới.
- Báo khách khi có môi giới nhận; quá 2 tiếng chưa có đề xuất thì báo thật và gợi ý nới tiêu chí. Nhắc khách: 2 tiếng sau đề xuất cuối khi không còn ai giữ suất; ngày hôm sau lúc 8:00, 12:00, 19:00 giờ Việt Nam. Khách có nút Không còn nhu cầu / Đã tìm được: đóng yêu cầu và báo môi giới.
- Chặn lách luật: đang giữ suất hoặc đang tìm căn cho yêu cầu bot sale thì không đăng liên môi giới cho khách tạo sau lúc giữ có cùng khu, cùng số phòng, ngân sách lệch dưới 20%.
- Khách sửa nhu cầu, hết giờ nhả suất, hàng chờ, hết hạn 7 ngày, đóng: như đã quyết ở các mục trên của tài liệu.

**Để sau** (đã chốt quyết định, ghi đủ để khỏi bàn lại):

- Căn thêm trong lượt tìm: nhãn Mới đăng cho khách, kèm admin đếm tỷ lệ căn thêm vội không cho thuê được.
- Căn trùng giữa hai môi giới (cùng căn = ảnh trùng và cùng toà hoặc địa chỉ): giữ cả hai; căn giá cao gắn chú thích "cũng có trong đề xuất khác, giá X"; bot không chỉnh giá của môi giới.
- Short list: khách thả tim các căn lẻ từ nhiều môi giới.
- Dẫn xem: bot gửi liên hệ các môi giới có căn trong short list cho nhau. Bot chỉ định người có nhiều căn nhất tạo nhóm bằng đường dẫn thêm bot vào nhóm kèm quyền quản trị (30 phút chưa tạo thì giao người kế; bằng số căn thì ai gửi đề xuất trước). Thoả thuận xong gọi bot điền ai dẫn và phiếu hoa hồng từng căn, mặc định 50/50; đủ hai bên bấm Đồng ý; sửa tỷ lệ thì bên kia đồng ý lại; gắn vào deal; app chỉ ghi nhận. Chỉ sau đó mới mở số khách. Short list chỉ có 1 môi giới thì bỏ qua nhóm.
- Quá 3 tiếng (trong khung 8:00-21:00) không chốt: đăng lên bảng tin dẫn xem (chung channel bot sale, nhãn Cần người dẫn, nút Nhận dẫn). Bài chỉ tóm tắt (số căn, khu, giá, giờ khách rảnh). Người nhận dẫn được số chủ căn; chủ căn đồng ý phiếu thì căn vào buổi dẫn; có ít nhất 1 căn mới mở số khách. Vẫn không chốt: mặc định người có nhiều căn nhất nhận số khách, dẫn căn của mình, căn còn lại bot giữ, khách bấm một lần để nối người kế.
- Nguyên tắc cho phần dẫn xem: tại một thời điểm chỉ MỘT người liên hệ khách. Bot không tự tạo nhóm được (theo tài liệu Bot API, chưa thử máy thật). Mã hiện không có cơ chế chia hoa hồng nào.

Lý do: đo ngày 20/10 chỉ có 3 môi giới, 0 yêu cầu liên môi giới, 17 căn (trong đó 10 căn thử), bot khách chưa chạy. Làm phần nặng (short list, nhóm, phiếu hoa hồng) trước khi có người dùng thật là làm theo đoán. Mở lại phần Để sau khi có khoảng 30 yêu cầu thật và từ 20% khách trở lên liên hệ từ 2 môi giới trở lên.

**Hiện trạng mã (đã xác minh):** phần dữ liệu bot khách đã vào main (commit 4632900) với chặn 1 yêu cầu đang mở và 3 yêu cầu / 7 ngày, nhưng hạn mặc định của yêu cầu là 30 ngày, lệch quyết định 7 ngày. Việc cần sửa ghi ở mục 4.

### 1. Sơ đồ các bước

1. **Khách đăng.** Khách nhắn bot khách mô tả nhu cầu: khu, số phòng, ngân sách, ngày dọn vào. Chặn cứng một yêu cầu đang mở: đang có thì bot cho chọn sửa hoặc đóng rồi mở mới (tin 1). Tối đa 3 yêu cầu mới mỗi 7 ngày, vượt thì từ chối và nhờ admin mở khoá (tin 2). **[Bản đầu]**
2. **Bot tạo yêu cầu.** Ghi hồ sơ khách ẩn qua hàm ghi chung (để bước phát hiện nhu cầu đổi bắt được), tạo yêu cầu nguồn bot sale, hạn 7 ngày kể từ lúc đăng, 3 suất, không trừ lượt dùng thử của ai. Khách nhận tin xác nhận (tin 3). **[Bản đầu]**
3. **Bot đăng channel bot sale.** Bài có nút Giữ suất (tin 4). Báo riêng cho môi giới có căn từ 40 điểm (tin 5) là phần để sau. **[Bản đầu; báo riêng: Để sau]**
4. **Môi giới bấm Giữ suất.** Bot kiểm theo thứ tự: (a) đã mở chat riêng với bot chưa; chưa thì hiện thông báo kèm đường dẫn mở bot (tin 6); (b) nợ phí hoặc bị khoá (tin 7); (c) đã giữ hay đã đề xuất rồi thì không giữ lại; (d) quét kho ngay, chỉ tính căn đã xác nhận còn trống trong 7 ngày và từ 40 điểm. **[Bản đầu]**
5. **Nhánh A, kho có căn hợp.** Còn suất (dưới 3): giữ ngay, 60 phút để gửi tối đa 5 căn, tin liệt kê căn hợp (tin 8), bài channel đổi số suất (tin 15). Đủ 3 suất: vào hàng chờ (tin 9). **[Bản đầu]**
6. **Nhánh B, kho trống.** Môi giới không chiếm suất. Còn suất trống: nhận lượt tìm căn 1 giờ, ngoài 3 suất; số lượt tìm tối đa bằng số suất đang trống (tin 10). Hết suất trống hoặc hết lượt: từ chối, nói rõ số suất còn lại (tin 11). **[Bản đầu]**
7. **Trong lượt tìm căn.** Môi giới thêm căn mới, hoặc bấm Xác nhận còn trống cho căn cũ hơn 7 ngày ngay trong màn. Bot chấm điểm. Từ 40 điểm: còn suất trống thì lấy suất 60 phút (tin 12); hết suất thì vào hàng chờ, xếp theo lúc có căn hợp (tin 13). Hết 1 giờ chưa có căn hợp thì trả lượt tìm (tin 14). Người có căn không bao giờ bị lượt tìm chặn. **[Bản đầu]**
8. **Chống lách luật.** Môi giới đang giữ suất hoặc tìm căn cho yêu cầu bot sale thì không được đăng liên môi giới cho khách tạo sau lúc giữ có cùng khu, cùng số phòng, ngân sách lệch dưới 20%. Yêu cầu bot sale không có nút đăng lại lên liên môi giới. **[Bản đầu]**
9. **Môi giới chọn căn và gửi.** Trên màn đề xuất chọn tối đa 5 căn rồi gửi; gửi lại thì ghi đè. Còn 15 phút bot nhắc (tin 16). Gửi xong bot xác nhận (tin 17). **[Bản đầu]**
10. **Bot báo khách.** Lần đầu có người nhận (tin 18). Mỗi môi giới gửi đề xuất là một tin riêng cho khách (tin 19). Quá 2 giờ chưa có đề xuất thì báo thật và gợi ý nới tiêu chí (tin 20 nếu đã có người nhận, tin 21 nếu chưa ai nhận). **[Bản đầu]**
11. **Khách bấm Liên hệ môi giới này.** Bot xin số điện thoại của khách (tin 35), gửi cho môi giới đó (tin 37) và báo khách (tin 36). Khách chọn được nhiều môi giới. **[Bản đầu]**
12. **Nhắc khách.** 2 tiếng sau đề xuất cuối khi không còn ai giữ suất (tin 22); ngày hôm sau 8:00, 12:00, 19:00 giờ Việt Nam (tin 23). Có nút Không còn nhu cầu và Đã tìm được. **[Bản đầu]**
13. **Hết giờ.** Giữ suất quá 60 phút chưa gửi: nhả (tin 24). Người đầu hàng chờ được báo, 15 phút để nhận (tin 25). Không có hàng chờ: báo lại channel (tin 26), có giới hạn số lần. **[Bản đầu]**
14. **Khách sửa nhu cầu** (gom 5 phút, tối đa 3 lần, hạn 7 ngày không gia hạn). Bot báo khách (tin 27), sửa bài channel (tin 28). Người giữ suất còn căn hợp: đặt lại 60 phút, không báo ai khác (tin 29). Hết căn hợp: được chọn thêm hoặc nhả (tin 30). Người đã đề xuất: căn hết hợp bị gạch (tin 31). Sửa lần thứ tư bị từ chối (tin 32). Đã bấm liên hệ môi giới nào thì chỉ báo môi giới đó (tin 41). **[Bản đầu]**
15. **Căn đã đề xuất bị cho thuê hoặc xoá.** Luật 7 ngày giảm rủi ro. Bot gỡ khỏi đề xuất và báo môi giới (tin 33) **[Bản đầu]**; báo khách (tin 34) **[Để sau]**.
16. **Đóng.** Khách bấm Không còn nhu cầu hoặc Đã tìm được, hoặc đủ 7 ngày từ lúc đăng. Trước hạn 24 giờ bot hỏi khách (tin 42). Khi đóng: khách nhận tin (tin 43), người giữ suất và người đã đề xuất được báo (tin 44), bài channel sửa thành ĐÃ ĐÓNG (tin 45). **[Bản đầu]**
17. **Short list và dẫn xem.** Khách thả tim căn lẻ (tin 46); bot chỉ định người tạo nhóm (tin 47); phiếu hoa hồng (tin 48); quá 3 tiếng không chốt thì lên bảng tin dẫn xem (tin 49, tin 50); vẫn không chốt thì mặc định người nhiều căn nhất (tin 51). Căn trùng (tin 52), nhãn Mới đăng (tin 53). Theo dõi sau liên hệ (tin 39, tin 40, tin 38). **[Để sau]**

Sơ đồ trực quan ba làn (Khách / Bot / Môi giới), bấm vào từng bước để xem tin mẫu, nằm ở trang HTML cùng tên mục này; có bộ lọc Bản đầu / Để sau.

### 2. Bảng tin nhắn

Tổng cộng 53 tin: **40 tin Bản đầu, 13 tin Để sau**. Mỗi tin tối đa 6 nút (thực tế tối đa 4). "Chat riêng" nghĩa là chat một-một giữa người nhận và bot đó.

| # | Sự kiện | Ai nhận | Kênh | Tin mẫu | Nút và bấm vào thì đi đâu |
|---|---|---|---|---|---|
| 1 | **[Bản đầu]** Khách đăng nhưng đang có yêu cầu mở (chặn cứng 1 yêu cầu mở)<br>*Nhãn: đã xác minh: chặn 1 yêu cầu mở đã vào main (commit 4632900); câu chữ là đề xuất* | Khách | Chat riêng, bot khách | Anh/chị đang có một yêu cầu tìm nhà còn mở: 2 phòng ngủ, Sơn Trà, dưới 15 triệu, hết hạn 27/10.<br>Em chỉ giữ một yêu cầu mở mỗi lần để các môi giới không bị loãng. Anh/chị muốn sửa yêu cầu này hay đóng nó để mở yêu cầu mới? | [Sửa yêu cầu] → bot khách: mở bước sửa nhu cầu ngay trong chat<br>[Đóng và mở mới] → bot khách: hỏi xác nhận đóng, rồi hỏi lại nhu cầu từ đầu<br>[Giữ nguyên] → đóng tin, không làm gì |
| 2 | **[Bản đầu]** Khách đã mở đủ 3 yêu cầu mới trong 7 ngày<br>*Nhãn: đã xác minh: giới hạn 3 yêu cầu / 7 ngày đã vào main (commit 4632900); nút nhờ admin là đề xuất* | Khách | Chat riêng, bot khách | Anh/chị đã mở 3 yêu cầu trong 7 ngày qua nên em chưa nhận thêm được. Nếu thật sự cần, em nhờ quản trị viên xem giúp anh/chị. | [Nhờ quản trị viên mở khoá] → bot khách: gửi một tin cho admin kèm yêu cầu của khách<br>[Đóng] → đóng tin |
| 3 | **[Bản đầu]** Yêu cầu của khách đã vào hệ thống<br>*Nhãn: suy luận* | Khách | Chat riêng, bot khách | Em đã nhận yêu cầu của anh/chị: 2 phòng ngủ, Sơn Trà, dưới 15 triệu, dọn vào 01/11.<br>Em đã gửi cho các môi giới. Yêu cầu có hiệu lực 7 ngày, tới hết 27/10. Có môi giới nhận là em báo anh/chị ngay. | [Xem yêu cầu] → bot khách: gửi lại bản tóm tắt yêu cầu<br>[Sửa nhu cầu] → bot khách: mở bước sửa nhu cầu trong chat<br>[Đóng yêu cầu] → bot khách: hỏi xác nhận rồi đóng |
| 4 | **[Bản đầu]** Bot đăng yêu cầu lên channel<br>*Nhãn: suy luận (nút thường trên bài channel; nút mở mini app không đặt được trên bài channel)* | Channel | Channel môi giới | CẦN TÌM NHÀ · khách thuê qua bot<br>2 phòng ngủ · Sơn Trà (An Hải Bắc, Mân Thái) · dưới 15 triệu · dọn vào 01/11<br>Còn 3/3 suất · hạn 27/10<br>Anh có căn hợp thì bấm Giữ suất. Chưa có căn hợp vẫn bấm được, em cho anh 1 giờ để tìm. | [Giữ suất] → bot: kiểm điều kiện, quét kho, rồi trả lời bằng tin riêng (hoặc thông báo bật lên)<br>[Mở bot] → mở chat riêng với bot môi giới (t.me/{bot}?start=xb_{mã}), hiện tóm tắt yêu cầu |
| 5 | **[Để sau]** Báo riêng môi giới có căn từ 40 điểm (tuỳ cài đặt)<br>*Nhãn: suy luận* | Môi giới | Chat riêng, bot môi giới | Có khách thuê mới hợp với căn của anh.<br>2 phòng ngủ · Sơn Trà · dưới 15 triệu · dọn vào 01/11.<br>Trong kho anh có 3 căn từ 40 điểm trở lên, cao nhất là Căn An Thượng 2PN (92 điểm). Còn 3/3 suất. | [Giữ suất] → giống nút trên channel<br>[Bỏ qua yêu cầu này] → bot: không báo thêm về yêu cầu này cho anh |
| 6 | **[Bản đầu]** Môi giới bấm Giữ suất nhưng chưa từng mở chat riêng với bot<br>*Nhãn: suy luận theo tài liệu Telegram, chưa thử máy thật; hiện nay bot nhả suất và bảo mở chat riêng* | Môi giới | Thông báo bật lên trên bài channel | Anh mở bot môi giới một lần để em nhắn riêng được. Bấm OK, bot sẽ mở và em giữ suất giúp anh ngay. | [OK] → mở bot qua đường dẫn t.me/{bot}?start=xb_{mã}; /start kèm mã này tự chạy lại bước giữ suất<br>[Huỷ] → đóng thông báo, chưa giữ gì |
| 7 | **[Bản đầu]** Môi giới đang nợ phí hoặc bị khoá<br>*Nhãn: đã xác minh trong mã: luật giữ suất hiện có kiểm nợ và khoá; chưa có tin riêng cho nút trên channel* | Môi giới | Thông báo bật lên (hoặc chat riêng) | Anh đang có khoản phí chưa thanh toán nên em chưa giữ suất được. Anh xử lý khoản này rồi bấm lại nhé.<br>(Bị khoá: Tài khoản của anh đang tạm khoá, anh liên hệ admin giúp em.) | [Xem khoản phí] → mini app: trang Hoa hồng, mục khoản đang nợ<br>[Đóng] → đóng tin |
| 8 | **[Bản đầu]** Giữ suất thành công (kho có căn từ 40 điểm, còn suất)<br>*Nhãn: đã xác minh một phần: tin hiện tại có nút Chọn căn đề xuất nhưng chưa liệt kê căn; liệt kê là đề xuất mới* | Môi giới | Chat riêng, bot môi giới | Anh đã giữ suất 2/3 cho yêu cầu 2PN Sơn Trà dưới 15 triệu.<br>Em tìm thấy 4 căn hợp (đã xác nhận còn trống trong 7 ngày) trong kho của anh. Cao nhất: 1) Căn An Thượng 2PN, 13 triệu, 92 điểm · 2) Căn Mân Thái 2PN, 14 triệu, 81 điểm · 3) Căn An Hải Bắc 2PN, 12,5 triệu, 74 điểm.<br>Anh có 60 phút (tới 15:32) để gửi tối đa 5 căn. | [Chọn căn đề xuất] → mini app: màn đề xuất (/xbroker/{mã})<br>[Thêm căn từ kho] → mini app: Quản lý căn, chế độ chọn cho yêu cầu (/v2/listings?xbroker={mã})<br>[Thêm căn mới] → mini app: form thêm căn, chế độ lượt tìm (/v2/listings/new?xbroker={mã})<br>[Nhả suất] → bot: hỏi xác nhận rồi nhả; người đầu hàng chờ được báo |
| 9 | **[Bản đầu]** Kho có căn hợp nhưng đủ 3 suất: vào hàng chờ<br>*Nhãn: đã xác minh: hiện bot báo Đã hết slot và đưa vào hàng chờ; câu chữ mới là đề xuất* | Môi giới | Chat riêng, bot môi giới | Yêu cầu này đã đủ 3/3 suất. Em đưa anh vào hàng chờ, vị trí 2. Có suất trống em báo anh ngay.<br>Căn hợp của anh vẫn được giữ nguyên trong kho. | [Xem yêu cầu] → bot: gửi lại tóm tắt yêu cầu<br>[Rời hàng chờ] → bot: bỏ anh khỏi hàng chờ |
| 10 | **[Bản đầu]** Kho trống: cho lượt tìm căn 1 giờ (không chiếm suất)<br>*Nhãn: suy luận từ quyết định 20/10; chưa có mã* | Môi giới | Chat riêng, bot môi giới | Kho của anh chưa có căn hợp yêu cầu 2PN Sơn Trà dưới 15 triệu.<br>Em cho anh 1 giờ (tới 15:32) để tìm căn. Lượt tìm này chưa tính là giữ suất: chỉ khi anh thêm được căn hợp em mới xếp anh vào suất. Hiện còn 2 suất trống, em nhận tối đa 2 người đang tìm căn cùng lúc.<br>Em chỉ tính căn đã xác nhận còn trống trong 7 ngày gần đây; căn cũ hơn anh bấm Xác nhận còn trống là tính được ngay. Anh đừng đăng lại yêu cầu này lên nhóm liên môi giới. | [Thêm căn mới] → mini app: form thêm căn, chế độ lượt tìm (/v2/listings/new?xbroker={mã})<br>[Chọn từ kho] → mini app: Quản lý căn, chế độ chọn cho yêu cầu (/v2/listings?xbroker={mã})<br>[Xem căn gần hợp] → mini app: màn đề xuất (/xbroker/{mã}), phần căn dưới 40 điểm, ghi thiếu gì<br>[Dừng tìm] → bot: trả lượt tìm cho người khác |
| 11 | **[Bản đầu]** Kho trống và đã hết suất trống hoặc hết lượt tìm<br>*Nhãn: suy luận; hiện kho trống chỉ bị từ chối bằng một câu* | Môi giới | Chat riêng, bot môi giới | Yêu cầu này đang có đủ người giữ suất và người tìm căn, kho của anh cũng chưa có căn hợp nên em chưa nhận thêm anh được.<br>Có suất trống em sẽ báo nếu anh bấm nút bên dưới. | [Báo em khi trống suất] → bot: ghi tên anh vào danh sách báo, tối đa một tin<br>[Xem yêu cầu khác] → mở channel môi giới |
| 12 | **[Bản đầu]** Môi giới thêm được căn hợp trong lượt tìm, còn suất<br>*Nhãn: suy luận: 60 phút tính lại từ lúc có suất* | Môi giới | Chat riêng, bot môi giới | Căn An Thượng 2PN hợp yêu cầu (88 điểm). Em chuyển anh từ lượt tìm sang giữ suất 3/3.<br>Anh có 60 phút (tới 15:50) để gửi tối đa 5 căn. | [Chọn căn đề xuất] → mini app: màn đề xuất (/xbroker/{mã})<br>[Nhả suất] → bot: hỏi xác nhận rồi nhả |
| 13 | **[Bản đầu]** Thêm được căn hợp nhưng 3 suất đã đủ<br>*Nhãn: suy luận: vị trí theo lúc có căn hợp là quyết định 20/10* | Môi giới | Chat riêng, bot môi giới | Căn An Thượng 2PN hợp yêu cầu (88 điểm), nhưng 3 suất đang có người giữ.<br>Em xếp anh vào hàng chờ, vị trí 1 (xếp theo lúc có căn hợp). Có suất trống em báo anh ngay. | [Xem yêu cầu] → bot: gửi lại tóm tắt<br>[Rời hàng chờ] → bot: bỏ khỏi hàng chờ |
| 14 | **[Bản đầu]** Hết 1 giờ tìm căn mà chưa có căn hợp<br>*Nhãn: suy luận* | Môi giới | Chat riêng, bot môi giới | Hết 1 giờ mà kho của anh vẫn chưa có căn hợp yêu cầu 2PN Sơn Trà dưới 15 triệu.<br>Em trả lượt tìm cho người khác. Căn nào anh thêm sau này, em vẫn tính nếu yêu cầu còn mở và còn suất. | [Mở Quản lý căn] → mini app: Quản lý căn<br>[Xem yêu cầu khác] → mở channel môi giới |
| 15 | **[Bản đầu]** Số suất còn lại thay đổi<br>*Nhãn: chưa ai kiểm: sửa bài channel nhiều lần, giới hạn tần suất của Telegram* | Channel | Channel môi giới | (Sửa dòng trên bài đã đăng) Còn 2/3 suất · hạn 27/10 | [Giữ suất] → bot: kiểm điều kiện, quét kho, rồi trả lời bằng tin riêng (hoặc thông báo bật lên)<br>[Mở bot] → mở chat riêng với bot môi giới |
| 16 | **[Bản đầu]** Nhắc cuối giờ giữ suất (còn 15 phút, chưa gửi)<br>*Nhãn: suy luận: hiện chỉ có tin báo lúc hết giờ* | Môi giới | Chat riêng, bot môi giới | Còn 15 phút là hết giờ giữ suất yêu cầu 2PN Sơn Trà dưới 15 triệu. Anh chưa gửi đề xuất nào. | [Chọn căn đề xuất] → mini app: màn đề xuất (/xbroker/{mã})<br>[Nhả suất] → bot: hỏi xác nhận rồi nhả |
| 17 | **[Bản đầu]** Môi giới gửi đề xuất xong<br>*Nhãn: đã xác minh: hiện bot chỉ báo người đăng yêu cầu; tin này cho người gửi là đề xuất* | Môi giới | Chat riêng, bot môi giới | Em đã gửi 3 căn cho khách. Khi khách chọn anh, em báo ngay kèm số của khách.<br>Anh có thể sửa danh sách đến khi khách chọn. | [Xem đề xuất đã gửi] → mini app: màn đề xuất (/xbroker/{mã}) |
| 18 | **[Bản đầu]** Lần đầu có môi giới nhận yêu cầu<br>*Nhãn: suy luận (theo quyết định: báo khi có môi giới nhận)* | Khách | Chat riêng, bot khách | Có môi giới đã nhận yêu cầu của anh/chị và đang chọn căn. Em báo ngay khi có căn đề xuất. | [Xem yêu cầu] → bot khách: gửi lại tóm tắt |
| 19 | **[Bản đầu]** Có đề xuất mới từ một môi giới<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10 (mỗi môi giới gửi đề xuất là một tin riêng; nút Liên hệ môi giới này); câu chữ là đề xuất* | Khách | Chat riêng, bot khách | Môi giới 1 vừa đề xuất 3 căn cho anh/chị:<br>1) 2PN An Thượng · 13 triệu · còn trống<br>2) 2PN Mân Thái · 14 triệu · còn trống<br>3) 2PN An Hải Bắc · 12,5 triệu · còn trống<br>Anh/chị xem ảnh rồi bấm Liên hệ môi giới này nếu hợp. Chỉ khi anh/chị bấm em mới gửi số của anh/chị cho môi giới. | [Xem 3 căn] → trang khách /s/{mã}: trang so sánh 3 căn<br>[Liên hệ môi giới này] → bot khách: xin số điện thoại (nếu chưa có) rồi gửi cho môi giới này; khách bấm được nhiều môi giới<br>[Chưa hợp] → bot khách: ghi nhận, hỏi lý do (giá, khu, số phòng) để gợi ý nới |
| 20 | **[Bản đầu]** Quá 2 giờ có môi giới nhận nhưng chưa có đề xuất<br>*Nhãn: suy luận: gợi ý nới cần số thật từ kho; chưa ai kiểm cách tính* | Khách | Chat riêng, bot khách | Đã hơn 2 tiếng mà chưa có căn nào được đề xuất cho anh/chị. Em nói thật: 2 phòng ngủ ở Sơn Trà dưới 15 triệu đang ít căn.<br>Nếu anh/chị nới ngân sách lên 17 triệu hoặc thêm khu Ngũ Hành Sơn thì dễ có căn hơn. | [Nới ngân sách] → bot khách: hỏi mức mới, rồi tính là một lần sửa nhu cầu<br>[Thêm khu] → bot khách: chọn thêm khu, tính là một lần sửa<br>[Giữ nguyên, chờ tiếp] → đóng tin, không nhắc lại về chuyện này |
| 21 | **[Bản đầu]** Quá 2 giờ chưa có môi giới nào nhận<br>*Nhãn: suy luận* | Khách | Chat riêng, bot khách | Đã hơn 2 tiếng mà chưa có môi giới nào nhận yêu cầu của anh/chị. Em nói thật: nhu cầu này đang khó.<br>Anh/chị nới ngân sách hoặc thêm khu thì em đăng lại cho các môi giới ngay. | [Nới ngân sách] → bot khách: hỏi mức mới<br>[Thêm khu] → bot khách: chọn thêm khu<br>[Giữ nguyên] → đóng tin |
| 22 | **[Bản đầu]** Nhắc khách 2 tiếng sau đề xuất cuối (khi không còn ai giữ suất)<br>*Nhãn: đã xác minh: lịch nhắc theo quyết định chủ dự án 20/10; câu chữ là đề xuất* | Khách | Chat riêng, bot khách | Anh/chị có 3 căn từ Môi giới 1 đang chờ xem. Anh/chị đã chọn được môi giới nào chưa? | [Xem căn] → trang khách /s/{mã}<br>[Liên hệ môi giới này] → bot khách: xin số rồi gửi cho môi giới<br>[Không còn nhu cầu] → bot khách: đóng yêu cầu, báo môi giới<br>[Đã tìm được] → bot khách: đóng yêu cầu, báo môi giới |
| 23 | **[Bản đầu]** Nhắc khách ngày hôm sau (8:00, 12:00, 19:00 giờ Việt Nam)<br>*Nhãn: đã xác minh: lịch nhắc theo quyết định chủ dự án 20/10; chưa có số đo bao nhiêu lần nhắc thì khách thấy phiền* | Khách | Chat riêng, bot khách | Yêu cầu tìm nhà của anh/chị vẫn còn mở. Anh/chị đã tìm được chưa, hay cần em tìm tiếp? | [Xem đề xuất] → trang khách /s/{mã}<br>[Không còn nhu cầu] → bot khách: đóng yêu cầu, báo môi giới<br>[Đã tìm được] → bot khách: đóng yêu cầu, báo môi giới |
| 24 | **[Bản đầu]** Hết 60 phút chưa gửi đề xuất: nhả suất<br>*Nhãn: đã xác minh: câu hiện tại; ý trong ngoặc là sửa* | Môi giới | Chat riêng, bot môi giới | Hết 60 phút mà anh chưa gửi đề xuất nên em nhả suất cho người khác.<br>(Nếu nguyên nhân là khách đổi nhu cầu thì câu này không dùng, xem tin Khách đổi nhu cầu.) | [Xem yêu cầu khác] → mở channel môi giới |
| 25 | **[Bản đầu]** Tới lượt người đầu hàng chờ khi có suất<br>*Nhãn: đã xác minh: hiện người đầu hàng chờ được báo rồi tự trả lời tin gốc; hạn 15 phút và nút là đề xuất mới* | Môi giới | Chat riêng, bot môi giới | Có suất trống cho yêu cầu 2PN Sơn Trà dưới 15 triệu. Anh có 15 phút để nhận, quá giờ em chuyển cho người kế tiếp. | [Nhận suất] → bot: giữ suất, quét kho lại, trả tin Giữ suất thành công<br>[Bỏ qua] → bot: bỏ khỏi hàng chờ, báo người kế tiếp |
| 26 | **[Bản đầu]** Nhả suất mà không có hàng chờ: báo lại channel<br>*Nhãn: suy luận: đề xuất tối đa 2 lần báo lại, cách nhau 3 giờ, không báo 22:00-07:00 giờ Việt Nam* | Channel | Channel môi giới | Yêu cầu 2PN Sơn Trà dưới 15 triệu còn 1 suất trống. Ai có căn hợp bấm Giữ suất nhé. | [Giữ suất] → bot: kiểm điều kiện, quét kho, rồi trả lời bằng tin riêng (hoặc thông báo bật lên) |
| 27 | **[Bản đầu]** Khách sửa nhu cầu (sau gom 5 phút)<br>*Nhãn: suy luận* | Khách | Chat riêng, bot khách | Em đã cập nhật nhu cầu mới của anh/chị: 3 phòng ngủ, Sơn Trà, dưới 18 triệu. Em đã báo các môi giới đang tìm căn.<br>(Nếu anh/chị đã chọn môi giới: Em đã báo môi giới anh/chị chọn.)<br>Anh/chị còn 2/3 lần sửa cho yêu cầu này. | [Xem yêu cầu] → bot khách: gửi lại tóm tắt |
| 28 | **[Bản đầu]** Bài channel sửa theo nhu cầu mới<br>*Nhãn: chưa ai kiểm: bot sửa được bài của chính nó sau nhiều ngày không* | Channel | Channel môi giới | (Sửa bài) CẦN TÌM NHÀ · 3 phòng ngủ · Sơn Trà · dưới 18 triệu · Đã cập nhật lúc 14:35 | [Giữ suất] → bot: kiểm điều kiện, quét kho, rồi trả lời bằng tin riêng (hoặc thông báo bật lên)<br>[Mở bot] → mở chat riêng với bot môi giới |
| 29 | **[Bản đầu]** Khách sửa nhu cầu, người giữ suất vẫn còn căn hợp<br>*Nhãn: đã xác minh: quyết định 20/10 (câu 4); chưa có mã* | Môi giới | Chat riêng, bot môi giới | Khách vừa đổi nhu cầu: 3 phòng ngủ, Sơn Trà, dưới 18 triệu. Anh vẫn còn 2 căn hợp.<br>Em đặt lại đủ 60 phút cho anh (tới 15:40). Căn đã chọn nếu không còn hợp thì em gỡ. | [Chọn căn đề xuất] → mini app: màn đề xuất (/xbroker/{mã}) |
| 30 | **[Bản đầu]** Khách sửa nhu cầu, người giữ suất hết căn hợp<br>*Nhãn: đã xác minh: quyết định 20/10 (câu 6)* | Môi giới | Chat riêng, bot môi giới | Khách vừa đổi nhu cầu: 3 phòng ngủ thay vì 2. Kho của anh hết căn hợp.<br>Anh có 60 phút để thêm hoặc chọn căn hợp, hoặc nhả suất. Không làm gì thì hết giờ em nhả và không tính lỗi của anh. | [Chọn từ kho] → mini app: Quản lý căn, chế độ chọn cho yêu cầu (/v2/listings?xbroker={mã})<br>[Thêm căn mới] → mini app: form thêm căn, chế độ lượt tìm (/v2/listings/new?xbroker={mã})<br>[Nhả suất] → bot: hỏi xác nhận rồi nhả |
| 31 | **[Bản đầu]** Khách sửa nhu cầu, người đã đề xuất có căn hết hợp<br>*Nhãn: đã xác minh: quyết định 20/10 (câu 5)* | Môi giới | Chat riêng, bot môi giới | Khách đổi nhu cầu. Trong 3 căn anh đã đề xuất, 1 căn không còn hợp (em gạch trong danh sách). Còn 2 căn hợp. | [Xem đề xuất] → mini app: màn đề xuất (/xbroker/{mã})<br>[Thêm căn] → mini app: Quản lý căn, chế độ chọn cho yêu cầu (/v2/listings?xbroker={mã}) |
| 32 | **[Bản đầu]** Khách sửa quá 3 lần<br>*Nhãn: đã xác minh: quyết định 20/10 (câu 2)* | Khách | Chat riêng, bot khách | Yêu cầu này đã sửa đủ 3 lần. Anh/chị cần thay đổi thêm thì đóng yêu cầu này và đăng yêu cầu mới (đăng mới thì các môi giới nhận lại từ đầu). | [Đóng và đăng mới] → bot khách: hỏi xác nhận đóng, rồi hỏi nhu cầu<br>[Giữ nguyên] → đóng tin |
| 33 | **[Bản đầu]** Căn đã đề xuất vừa cho thuê hoặc bị xoá<br>*Nhãn: đã xác minh lỗi hiện tại (bản tóm tắt vẫn liệt kê căn đã thuê); tin là đề xuất* | Môi giới | Chat riêng, bot môi giới | Căn An Thượng 2PN anh đề xuất vừa chuyển sang đã thuê nên em gỡ khỏi đề xuất. Còn 2 căn. | [Xem đề xuất] → mini app: màn đề xuất (/xbroker/{mã})<br>[Thêm căn] → mini app: Quản lý căn, chế độ chọn cho yêu cầu (/v2/listings?xbroker={mã}) |
| 34 | **[Để sau]** Một căn đã đề xuất cho khách không còn<br>*Nhãn: suy luận* | Khách | Chat riêng, bot khách | Căn 2PN An Thượng môi giới vừa đề xuất đã có người thuê nên em gỡ. Còn 2 căn khác của Môi giới 1. | [Xem căn còn lại] → trang khách /s/{mã} |
| 35 | **[Bản đầu]** Khách bấm Liên hệ môi giới này (bot xin số của khách)<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10 (bấm thì xin số, chọn được nhiều môi giới); chưa thử nút chia sẻ liên hệ trên máy thật* | Khách | Chat riêng, bot khách | Để em chuyển anh/chị cho Môi giới 1, anh/chị chia sẻ số điện thoại giúp em. Số này chỉ gửi cho môi giới anh/chị bấm chọn; môi giới khác không thấy.<br>(Nếu bot đã có số của khách từ trước thì bỏ bước này và hỏi xác nhận một câu.) | [Chia sẻ số điện thoại của tôi] → nút chia sẻ liên hệ của Telegram (bàn phím trả lời); bot lưu số rồi gửi cho môi giới<br>[Quay lại] → đóng tin |
| 36 | **[Bản đầu]** Khách đã gửi liên hệ cho một môi giới<br>*Nhãn: suy luận (liên hệ môi giới cho khách tại bước này theo quyết định B2 chưa nói rõ khi chọn nhiều môi giới)* | Khách | Chat riêng, bot khách | Em đã gửi số của anh/chị cho Môi giới 1: [tên môi giới]. Môi giới sẽ liên hệ anh/chị sớm.<br>Anh/chị muốn xem thêm môi giới khác thì bấm Liên hệ môi giới này ở đề xuất khác. Nếu 24 giờ chưa thấy ai gọi, anh/chị báo em. | [Xem đề xuất khác] → trang khách /s/{mã}<br>[Đã tìm được] → bot khách: đóng yêu cầu, báo tất cả môi giới liên quan |
| 37 | **[Bản đầu]** Khách bấm Liên hệ môi giới này với mình<br>*Nhãn: suy luận (thời điểm lộ số là quyết định B2)* | Môi giới | Chat riêng, bot môi giới | Khách muốn liên hệ anh!<br>Khách: [tên khách] · [số điện thoại]. Nhu cầu: 3 phòng ngủ, Sơn Trà, dưới 18 triệu, dọn vào 01/11.<br>Anh liên hệ khách trong hôm nay nhé. Khách có thể đang liên hệ cả môi giới khác. | [Gọi khách] → mở cuộc gọi tel: (chưa thử trong Telegram thật)<br>[Nhắn Telegram] → mở chat với khách (nếu có tên người dùng)<br>[Xem căn đã đề xuất] → mini app: màn đề xuất (/xbroker/{mã})<br>[Đã liên hệ] → bot: ghi nhận, tắt nhắc 24 giờ |
| 38 | **[Để sau]** Khách chọn môi giới khác<br>*Nhãn: suy luận* | Môi giới | Chat riêng, bot môi giới | Khách đã chọn môi giới khác cho yêu cầu 2PN Sơn Trà. Em nhả suất của anh. Cảm ơn anh đã đề xuất. | [Xem yêu cầu khác] → mở channel môi giới |
| 39 | **[Để sau]** 24 giờ sau khi chọn: hỏi khách đã được liên hệ chưa<br>*Nhãn: suy luận: quyết định gốc chưa nói môi giới im lặng* | Khách | Chat riêng, bot khách | Môi giới 1 đã liên hệ anh/chị chưa? | [Đã liên hệ] → bot khách: ghi nhận<br>[Chưa, nhắc môi giới] → bot khách: gửi tin nhắc cho môi giới<br>[Chưa, chọn người khác] → bot khách: mở lại đề xuất của các môi giới khác<br>[Đã tìm được nhà] → đóng yêu cầu |
| 40 | **[Để sau]** Khách báo chưa được liên hệ<br>*Nhãn: suy luận* | Môi giới | Chat riêng, bot môi giới | Khách báo chưa nhận được liên hệ từ anh. Anh liên hệ khách giúp em: [tên khách] · [số điện thoại]. | [Gọi khách] → mở cuộc gọi tel:<br>[Đã liên hệ] → bot: ghi nhận |
| 41 | **[Bản đầu]** Khách sửa nhu cầu sau khi đã chọn môi giới<br>*Nhãn: đã xác minh: quyết định 20/10, chỉ báo môi giới được chọn* | Môi giới | Chat riêng, bot môi giới | Khách vừa đổi nhu cầu: 3 phòng ngủ, Sơn Trà, dưới 18 triệu. Anh trao đổi lại với khách nhé. | [Gọi khách] → mở cuộc gọi tel:<br>[Xem nhu cầu mới] → bot: gửi tóm tắt đầy đủ |
| 42 | **[Bản đầu]** Còn 24 giờ là hết hạn 7 ngày<br>*Nhãn: suy luận* | Khách | Chat riêng, bot khách | Yêu cầu của anh/chị sẽ hết hạn vào ngày mai. Anh/chị đã tìm được nhà chưa? | [Đã tìm được nhà] → bot khách: đóng yêu cầu<br>[Đăng lại yêu cầu] → bot khách: tạo yêu cầu mới (sửa không gia hạn, đăng mới mới có hạn mới)<br>[Để hết hạn] → đóng tin |
| 43 | **[Bản đầu]** Yêu cầu đã đóng<br>*Nhãn: suy luận* | Khách | Chat riêng, bot khách | Yêu cầu của anh/chị đã đóng (hết hạn / anh chị đã đóng). Cần tìm tiếp, anh/chị cứ nhắn em để đăng yêu cầu mới. | [Đăng yêu cầu mới] → bot khách: bắt đầu hỏi nhu cầu |
| 44 | **[Bản đầu]** Yêu cầu đóng: báo người đang giữ suất hoặc đã đề xuất<br>*Nhãn: đã xác minh lỗi hiện tại (người giữ suất không được báo khi đóng)* | Môi giới | Chat riêng, bot môi giới | Yêu cầu 2PN Sơn Trà dưới 15 triệu đã đóng vì khách tìm được nhà (hoặc hết hạn). Suất của anh đã nhả. Cảm ơn anh. | [Mở Quản lý căn] → mini app: Quản lý căn |
| 45 | **[Bản đầu]** Bài channel đóng lại<br>*Nhãn: chưa ai kiểm: bot sửa được bài của chính nó sau nhiều ngày không* | Channel | Channel môi giới | (Sửa bài) ĐÃ ĐÓNG · khách đã chọn môi giới / hết hạn / khách đóng. Bỏ nút. | Không có nút |
| 46 | **[Để sau]** Khách thả tim căn lẻ từ nhiều môi giới (short list)<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10, để sau; câu chữ là đề xuất* | Khách | Chat riêng, bot khách | Em đã lưu 3 căn vào danh sách của anh/chị: 1 căn của Môi giới 1, 2 căn của Môi giới 2.<br>Anh/chị chọn xong thì bấm Đi xem nhà, em lo việc sắp xếp để chỉ một người dẫn anh/chị đi xem. | [Xem danh sách] → trang khách /s/{mã}: danh sách căn đã thả tim<br>[Đi xem nhà] → bot khách: hỏi giờ rảnh, rồi bắt đầu bước dẫn xem |
| 47 | **[Để sau]** Bot chỉ định người tạo nhóm trao đổi (người có nhiều căn nhất)<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10, để sau. Chưa thử máy thật: bot không tự tạo nhóm được theo tài liệu Bot API* | Môi giới | Chat riêng, bot môi giới | Khách muốn đi xem nhà với 3 căn của 2 môi giới (anh có 2 căn, nhiều nhất). Em nhờ anh tạo một nhóm Telegram, thêm bot vào nhóm bằng đường dẫn bên dưới và cấp quyền quản trị cho bot. Anh có 30 phút; quá giờ em giao người kế tiếp.<br>Nếu hai người bằng số căn thì ai gửi đề xuất trước được nhờ trước. | [Mở đường dẫn thêm bot vào nhóm] → t.me/{bot}?startgroup=xb_{mã}&admin=... (Telegram cho đường dẫn thêm bot vào nhóm kèm quyền quản trị)<br>[Nhường người kế] → bot: giao việc tạo nhóm cho môi giới kế tiếp |
| 48 | **[Để sau]** Thoả thuận xong: điền người dẫn và phiếu hoa hồng<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10, để sau; mã hiện không có cơ chế chia hoa hồng nào (app chỉ ghi nhận, không thu chia)* | Môi giới | Nhóm trao đổi (bot trong nhóm) | Hai anh thoả thuận xong thì gọi em điền: ai dẫn khách đi xem, và tỷ lệ hoa hồng từng căn (mặc định 50/50).<br>Phiếu: Căn An Thượng 2PN, 50/50 · Căn Mân Thái 2PN, 50/50. Cần cả hai anh bấm Đồng ý. Sửa tỷ lệ thì bên kia phải đồng ý lại. | [Điền người dẫn] → bot: chọn một trong hai môi giới<br>[Sửa tỷ lệ từng căn] → bot: nhập tỷ lệ mới, bên kia đồng ý lại<br>[Đồng ý] → bot: ghi nhận phần của anh; đủ hai bên thì chốt phiếu gắn vào deal |
| 49 | **[Để sau]** Quá 3 tiếng chưa chốt: đăng lên bảng tin dẫn xem<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10, để sau (chung channel bot sale; bài chỉ tóm tắt, không số khách; chỉ đăng trong 8:00-21:00)* | Channel | Channel môi giới | CẦN NGƯỜI DẪN · 3 căn · An Hải Bắc, Mân Thái · giá 12,5 đến 14 triệu · khách rảnh chiều mai 14:00-18:00<br>Ai dẫn được thì bấm Nhận dẫn. | [Nhận dẫn] → bot: nhận người dẫn, gửi số chủ căn qua chat riêng |
| 50 | **[Để sau]** Có người nhận dẫn: bot gửi số chủ căn, chủ căn đồng ý phiếu<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10, để sau* | Môi giới | Chat riêng, bot môi giới | Anh đã nhận dẫn khách xem 3 căn. Số chủ căn: [số chủ căn]. Chủ căn nào đồng ý phiếu hoa hồng thì căn đó vào buổi dẫn; có ít nhất 1 căn em mới mở số khách. | [Xem phiếu] → mini app: phiếu hoa hồng của buổi dẫn<br>[Nhả dẫn] → bot: bỏ nhận dẫn, đăng lại bảng tin |
| 51 | **[Để sau]** Vẫn không chốt: mặc định người có nhiều căn nhất nhận số khách<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10, để sau; nguyên tắc: một thời điểm chỉ MỘT người liên hệ khách* | Môi giới | Chat riêng, bot môi giới | Chưa ai nhận dẫn kịp nên em giao anh (nhiều căn nhất) liên hệ khách và dẫn căn của anh. Số khách: [số điện thoại]. Căn còn lại em giữ, khách bấm một lần là em nối người kế. | [Gọi khách] → mở cuộc gọi tel:<br>[Đã liên hệ] → bot: ghi nhận |
| 52 | **[Để sau]** Căn trùng giữa hai môi giới (cùng ảnh, cùng toà hoặc địa chỉ)<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10, để sau; giữ cả hai, chú thích ở căn giá cao, không chỉnh giá môi giới* | Khách | Chat riêng, bot khách | Căn 2PN An Thượng · 14 triệu (Môi giới 2). Cũng có trong đề xuất khác, giá 13 triệu. | [Xem căn] → trang khách /s/{mã} |
| 53 | **[Để sau]** Căn mới thêm trong lượt tìm hiển thị cho khách<br>*Nhãn: đã xác minh: quyết định chủ dự án 20/10, để sau; kèm admin đếm tỷ lệ căn thêm vội không cho thuê được* | Khách | Chat riêng, bot khách | 3) 2PN An Hải Bắc · 12,5 triệu · còn trống · Mới đăng | Không có nút |

### 3. Màn mini app cần có

**1. Màn đề xuất (có sẵn, sửa thêm)** **[Bản đầu]**

- Vào từ: Nút Chọn căn đề xuất trong tin Giữ suất; đường dẫn /xbroker/{mã yêu cầu}. 1 chạm từ tin của bot.
- Đầu trang: tóm tắt yêu cầu (số phòng, khu đủ cả phường, ngân sách, ngày dọn vào), đồng hồ đếm ngược tới hết giờ giữ suất, ghi suất đang giữ (2/3) hoặc ghi "Đang tìm căn, chưa giữ suất".
- Danh sách căn của mình đã xếp điểm từ cao xuống thấp, mỗi dòng có ảnh nhỏ, tên căn, giá, điểm. Tick chọn, bộ đếm "3/5", chạm quá 5 thì báo "Tối đa 5 căn".
- Căn quá 7 ngày chưa xác nhận hiện kèm nút "Xác nhận còn trống" ngay tại dòng. Căn dưới 40 điểm nằm riêng ở cuối, mờ, ghi thiếu gì và không tick được. Nhãn Mới đăng cho căn thêm trong lượt tìm là phần Để sau.
- Nếu đã gửi: căn đã gửi nằm trên cùng; căn hết hợp vì khách đổi nhu cầu hiện gạch ngang kèm câu "không còn hợp nhu cầu mới".
- Nút đáy chính: "Gửi 3 căn" (đổi theo số căn đã chọn). Nút phụ: "Nhả suất" (hỏi xác nhận).
- Bốn trạng thái: Đang tải; rỗng (kho không có căn hợp: chỉ chỗ bấm Thêm căn mới và Chọn từ kho); lỗi mạng; hết phiên 401. Lượt tìm căn chưa có suất: nút Gửi tắt, ghi "Thêm căn hợp để vào suất".
- Nhãn: *Bản đầu. Đã xác minh: màn đã có (liệt kê, chọn tối đa 5, gửi lại ghi đè, nhả suất). Chưa kiểm: hiện mọi căn hay chỉ căn từ 40 điểm. Mới: đồng hồ, đủ phường, căn dưới 40 mờ, nút Xác nhận còn trống*

**2. Lối chọn căn thủ công từ Quản lý căn** **[Bản đầu]**

- Vào từ: Nút Thêm căn từ kho trong tin Giữ suất hoặc tin lượt tìm; đường dẫn /v2/listings?xbroker={mã}. 1 chạm từ tin của bot, vào màn Quản lý căn quen thuộc.
- Thanh trên cùng: "Đang chọn căn cho yêu cầu 2PN Sơn Trà dưới 15 triệu" kèm bộ đếm "đã thêm 2/5" và nút thoát chế độ này.
- Mỗi thẻ căn thêm một dòng điểm hợp (ví dụ "88 điểm") và nút "Thêm vào đề xuất". Căn quá 7 ngày có thêm nút "Xác nhận còn trống". Thêm xong nút đổi thành "Đã thêm", bấm lại để bỏ.
- Căn dưới 40 điểm: nút xám "Chưa đủ điều kiện"; chạm vào hiện lý do và lối sửa nhanh (bổ sung ảnh, xác nhận còn trống).
- Nút đáy chính: "Xong, về màn đề xuất".
- Bốn trạng thái: Đang tải; rỗng (chưa có căn nào: dẫn tới Thêm căn mới); lỗi mạng; hết phiên 401; yêu cầu đã đóng hoặc hết giờ giữ suất (thanh trên cùng đổi thành "Yêu cầu đã đóng", tắt nút thêm).
- Nhãn: *Bản đầu. Suy luận: màn Quản lý căn có sẵn, chế độ chọn là mới. Điểm hợp theo yêu cầu cần hàm chấm dùng chung với bot (chưa kiểm cách gọi từ danh sách)*

**3. Màn thêm căn mở từ lượt tìm căn** **[Bản đầu]**

- Vào từ: Nút Thêm căn mới trong tin lượt tìm; đường dẫn /v2/listings/new?xbroker={mã}. 1 chạm từ tin của bot.
- Dùng đúng form thêm căn thường (cùng các trường bắt buộc, cả ảnh và số điện thoại môi giới). Không điền sẵn dữ liệu căn từ yêu cầu của khách: điền sẵn dễ thành căn ảo.
- Đầu form: dải nhỏ "Thêm cho yêu cầu 2PN Sơn Trà dưới 15 triệu" và đồng hồ lượt tìm, để môi giới biết mình đang làm gì và còn bao lâu.
- Sau khi lưu: màn kết quả "Căn này được 88 điểm, hợp yêu cầu" kèm nút Thêm vào đề xuất; hoặc "42 điểm, còn thiếu ảnh" kèm nút Sửa thêm. Đánh dấu căn là "thêm trong lượt tìm" để phục vụ phần admin đếm tỷ lệ không cho thuê được (Để sau).
- Nút đáy chính: "Lưu và chấm điểm". Nút phụ: "Thêm vào đề xuất" (hiện sau khi lưu, nếu đủ điểm).
- Bốn trạng thái: Đang tải; rỗng (không áp dụng); lỗi mạng (giữ nội dung form, thử lại); hết phiên 401; hết giờ lượt tìm (lưu căn bình thường, bỏ phần gắn vào yêu cầu).
- Nhãn: *Bản đầu. Suy luận: form thêm căn đã có; phần gắn nguồn và chấm điểm ngay là mới*

**4. Màn "Yêu cầu bot sale của tôi" (đề xuất thêm, Để sau)** **[Để sau]**

- Vào từ: Dòng mới trong Quản lý khách; hoặc nút Xem yêu cầu trong các tin. ≤ 2 chạm từ trang chính.
- Danh sách yêu cầu mình đang giữ suất, đang tìm căn, đang trong hàng chờ, đã đề xuất, được chọn; mỗi dòng có đồng hồ và nhãn trạng thái.
- Chạm vào dòng mở màn đề xuất tương ứng.
- Không có nút đáy; trang danh sách.
- Bốn trạng thái: Đang tải; rỗng ("Chưa có yêu cầu nào, xem channel"); lỗi mạng; hết phiên 401.
- Nhãn: *Để sau. Suy luận: không có trong yêu cầu gốc; cần để môi giới có chỗ nhìn lại sau khi tin nhắn trôi mất. Chưa ai quyết*

Quy tắc chung cho các màn: không có thanh tab dưới; hành động chính là nút đáy tự vẽ; mọi tin của bot dẫn tới đúng màn này trong 1 chạm; mở trực tiếp được bằng mã startapp ngắn (ví dụ xb_{mã}).

### 4. Còn thiếu / cần Khanh quyết

26 ý, mỗi ý một dòng: câu hỏi, trả lời (đã quyết) hoặc đề xuất của tôi (còn mở), nhãn. 7 ý **đã quyết**, 14 ý còn mở thuộc **Bản đầu**, 5 ý còn mở thuộc **Để sau**.

1. **[Mở · Bản đầu]** **Khách nhận xác nhận đã nhận yêu cầu chưa?** Đề xuất: Có: tin xác nhận ngay (tin 3) kèm hạn 7 ngày và ba nút Xem, Sửa, Đóng. *[suy luận]*
2. **[Đã quyết]** **Đề xuất báo cho khách từng đợt hay gộp?** Quyết: Từng đợt: mỗi môi giới gửi đề xuất thì bot khách báo khách một tin riêng (tin 19). *[đã xác minh: quyết định chủ dự án 20/10]*
3. **[Đã quyết]** **Khi nào khách thấy liên hệ môi giới, môi giới thấy số khách?** Quyết: Khách bấm Liên hệ môi giới này thì bot xin số khách rồi gửi cho môi giới đó (tin 35, tin 37). Khách chọn được nhiều môi giới. Riêng luồng dẫn xem (Để sau): số khách chỉ mở sau khi thoả thuận hoa hồng xong, và một thời điểm chỉ một người liên hệ khách. *[đã xác minh: quyết định chủ dự án 20/10]*
4. **[Đã quyết]** **Khách tự đóng "đã tìm được nhà"** Quyết: Có hai nút Không còn nhu cầu và Đã tìm được; bấm thì đóng yêu cầu và báo môi giới (tin 22, tin 23, tin 44). Đi qua một hàm đóng chung (D7). *[đã xác minh: quyết định chủ dự án 20/10; hàm đóng chung nằm trong thiết kế mục 3]*
5. **[Đã quyết]** **Khách đăng yêu cầu ảo hoặc spam** Quyết: Chặn cứng 1 yêu cầu đang mở; tối đa 3 yêu cầu mới mỗi 7 ngày; admin mở khoá (tin 1, tin 2). Phần dữ liệu đã vào main. Xác minh số điện thoại: xem ý riêng bên dưới. *[đã xác minh: quyết định chủ dự án 20/10; đã vào main (commit 4632900)]*
6. **[Mở · Bản đầu]** **Hạn mặc định của yêu cầu bot khách đang là 30 ngày, quyết định là 7 ngày** Đề xuất: Việc cần sửa: đổi hạn mặc định về 7 ngày kể từ lúc đăng, sửa nhu cầu không gia hạn. Phần dữ liệu bot khách đã vào main (commit 4632900) với chặn 1 yêu cầu đang mở và 3 yêu cầu / 7 ngày, nhưng hạn là 30 ngày. *[đã xác minh trong mã]*
7. **[Mở · Bản đầu]** **Hai mốc ngày lệch nhau: quét kho 7 ngày, trang Hôm nay 14 ngày** Đề xuất: Bản đầu giữ 7 ngày cho đề xuất; mốc 14 ngày của trang Hôm nay để nguyên nhưng ghi lưu ý, và cân nhắc thống nhất sau khi có số liệu. *[đã xác minh: hai mốc theo lời chủ dự án; đề xuất thống nhất là suy luận]*
8. **[Mở · Bản đầu]** **Xác minh số điện thoại của khách** Đề xuất: Dùng nút chia sẻ liên hệ của Telegram, trả về số của chính tài khoản đó. Chưa thử máy thật. *[suy luận theo tài liệu Telegram; chưa ai kiểm]*
9. **[Đã quyết]** **Hai môi giới đề xuất cùng một căn thật (trùng ảnh)** Quyết: Giữ cả hai. Cùng căn = ảnh trùng và cùng toà hoặc địa chỉ. Căn giá cao gắn chú thích "cũng có trong đề xuất khác, giá X" (tin 52). Không chỉnh giá môi giới. Làm sau. *[đã xác minh: quyết định chủ dự án 20/10]*
10. **[Đã quyết]** **Căn đã đề xuất rồi bị cho thuê hoặc xoá** Quyết: Luật 7 ngày: chỉ đề xuất căn xác nhận còn trống trong 7 ngày, nên rủi ro thấp. Bản đầu vẫn gỡ khỏi đề xuất và báo môi giới (tin 33); báo khách (tin 34) để sau. Lỗi hiện tại: bản tóm tắt vẫn liệt kê căn đã thuê. *[đã xác minh: quyết định chủ dự án 20/10; lỗi hiện tại đã xác minh (ca 17)]*
11. **[Đã quyết]** **Khách không phản hồi đề xuất** Quyết: Nhắc 2 tiếng sau đề xuất cuối khi không còn ai giữ suất; ngày hôm sau 8:00, 12:00, 19:00 giờ Việt Nam (tin 22, tin 23). Quá hạn 7 ngày thì đóng. *[đã xác minh: quyết định chủ dự án 20/10]*
12. **[Mở · Bản đầu]** **Khách sửa nhu cầu giữa lượt tìm căn: lượt tìm có tính lại giờ không?** Đề xuất: Không tính lại 1 giờ (để không kéo dài bằng cách sửa), nhưng bot quét lại kho ngay; nhu cầu rộng ra mà kho có căn từ 40 điểm thì chuyển thành giữ suất. *[chưa ai kiểm; đề xuất để Khanh quyết]*
13. **[Mở · Bản đầu]** **Môi giới nợ phí hoặc bị khoá** Đề xuất: Chặn ngay lúc bấm Giữ suất bằng thông báo bật lên (tin 7). Luật giữ suất hiện đã kiểm nợ và khoá; nút trên channel phải đi qua đúng luật đó. *[đã xác minh trong mã: luật giữ suất kiểm nợ/khoá]*
14. **[Mở · Bản đầu]** **Môi giới bị quá nhiều thông báo (channel và chat riêng)** Đề xuất: Báo riêng cho môi giới có căn hợp (tin 5) để sau, mặc định tắt khi làm; bản đầu chỉ có channel và tin sau khi giữ suất; gom nhắc nhở. *[suy luận]*
15. **[Mở · Bản đầu]** **Giới hạn số lần báo lại channel** Đề xuất: Tối đa 2 lần mỗi yêu cầu, cách nhau ít nhất 3 giờ, không báo từ 22:00 đến 07:00 giờ Việt Nam. *[suy luận; ngưỡng chưa có số liệu]*
16. **[Mở · Để sau]** **Mốc nhãn "Mới đăng" tính từ lúc nào** Đề xuất: Đã quyết có nhãn Mới đăng cho khách và admin đếm tỷ lệ căn thêm vội không cho thuê được; làm sau (tin 53). Mốc đề xuất: căn tạo sau khi môi giới nhận lượt tìm của yêu cầu đó thì có nhãn suốt thời gian yêu cầu mở với khách này. *[đã xác minh: quyết định có nhãn và đếm tỷ lệ; mốc là suy luận]*
17. **[Mở · Bản đầu]** **Môi giới chưa từng mở chat riêng với bot** Đề xuất: Thông báo bật lên kèm đường dẫn t.me/{bot}?start=xb_{mã} (tin 6); /start kèm mã tự chạy lại bước giữ suất. Hiện nay bot nhả suất và bảo mở chat riêng. *[suy luận theo tài liệu Telegram; chưa thử máy thật]*
18. **[Mở · Bản đầu]** **Nút mở mini app trên bài channel** Đề xuất: Không dùng. Bài channel chỉ có nút thường (Giữ suất, Mở bot); mọi nút mở mini app nằm trong chat riêng. *[suy luận theo tài liệu Telegram; chưa thử máy thật]*
19. **[Mở · Bản đầu]** **Màn đề xuất hiện mọi căn hay chỉ căn từ 40 điểm** Đề xuất: Hiện cả hai nhóm, căn dưới 40 điểm mờ và không chọn được, kèm lý do thiếu. *[chưa ai kiểm cách màn hiện tại hiển thị]*
20. **[Mở · Bản đầu]** **Kho trống mà hết suất trống: có hàng chờ không** Đề xuất: Không xếp hàng chờ theo lúc bấm (hàng chờ xếp theo lúc có căn hợp); thay bằng nút "Báo em khi trống suất" (tin 11). *[suy luận]*
21. **[Mở · Bản đầu]** **Hạn nhận suất của người đầu hàng chờ** Đề xuất: 15 phút, quá giờ chuyển người kế tiếp. Hiện người đầu hàng chờ được báo rồi tự trả lời tin gốc, chưa thấy hạn. *[chưa ai kiểm hạn hiện tại; con số 15 phút là suy luận]*
22. **[Mở · Bản đầu]** **Một môi giới giữ nhiều yêu cầu cùng lúc** Đề xuất: Cần giới hạn số yêu cầu bot sale một môi giới giữ cùng lúc (đề xuất 5); chưa rõ luật hiện tại có giới hạn. *[chưa ai kiểm]*
23. **[Mở · Để sau]** **Môi giới được khách bấm liên hệ nhưng im lặng** Đề xuất: Hỏi khách sau 24 giờ (tin 39), khách báo chưa thì nhắc môi giới (tin 40). Bản đầu tạm dựa vào lịch nhắc khách và việc khách chọn được nhiều môi giới. *[suy luận]*
24. **[Mở · Để sau]** **Lạm dụng lượt tìm bằng căn ma** Đề xuất: Căn thêm vẫn phải đủ ảnh và số điện thoại như căn thường; ảnh trùng bị quét; admin đếm tỷ lệ căn thêm vội không cho thuê được (đã quyết, làm sau). Chưa có ngưỡng chặn vì chưa có số. *[suy luận; số liệu sau khoảng 30 yêu cầu thật]*
25. **[Mở · Để sau]** **Ngôn ngữ tin gửi khách** Đề xuất: Bot khách trả lời theo ngôn ngữ khách (quyết định B2). Bản đầu tiếng Việt; bản tiếng Anh và ngôn ngữ khác để sau. *[đã xác minh: quyết định B2; bản dịch chưa có]*
26. **[Mở · Để sau]** **Bot không tự tạo nhóm được; mã không có cơ chế chia hoa hồng** Đề xuất: Chặn cho phần Để sau: nhóm dẫn xem phải do môi giới tạo rồi thêm bot bằng đường dẫn kèm quyền quản trị (tin 47); phiếu hoa hồng phải làm mới hoàn toàn (tin 48), app chỉ ghi nhận, không thu chia. *[đã xác minh: mã không có chia hoa hồng; bot không tạo nhóm theo tài liệu Bot API, chưa thử máy thật]*

**Chưa thử trên Telegram thật (thêm vào danh sách ở mục 5):** thông báo bật lên kèm đường dẫn mở bot; bot sửa bài channel nhiều lần và sau nhiều ngày; nút chia sẻ liên hệ để lấy số khách; đường dẫn thêm bot vào nhóm kèm quyền quản trị (Để sau); /start kèm mã tự chạy lại bước giữ suất.

