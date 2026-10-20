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
