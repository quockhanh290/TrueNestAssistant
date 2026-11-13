# Vì sao bot nhận tin cứ lỗi hoài — xem lại cách làm (5/11/2026)

Người viết: Opus, chỉ đọc code ở main 77b9089 (phần nhận tin giống 44642a9: commit cuối chỉ đụng
trang chính mini app). Không sửa code, không chạy bộ test. Mọi con số dưới đây đếm bằng grep/AST
trên cây hiện tại; lệnh đếm nằm ở cuối tệp.

Ba nhãn: **[ĐÃ XÁC MINH]** có tệp:dòng hoặc số đếm · **[THIẾU BẰNG CHỨNG]** suy luận có căn cứ,
chưa đo · **[CHƯA AI KIỂM]**.

---

## 0. Trả lời ngắn

Bot không lỗi vì từng luật sai. Nó lỗi vì **câu hỏi "tin này thuộc bài nào" được trả lời ở
nhiều chỗ khác nhau, mỗi chỗ vào một thời điểm khác nhau, và mỗi chỗ chỉ nhìn thấy một phần
những gì môi giới vừa gửi.** Giống một quầy nhận hàng có năm nhân viên, mỗi người cầm một đồng
hồ riêng (2 giây, 3 giây, 5 giây, 60 giây, 10 phút...), ai hết giờ trước thì tự đóng gói phần
hàng mình đang cầm, không hỏi người bên cạnh đang cầm gì. Khi môi giới gửi chậm, gửi một kiểu,
mọi thứ trùng khớp. Khi gửi nhanh và đan nhau (đúng như lượt thử 40 bài thật), hai đồng hồ hết
giờ lệch thứ tự và gói hàng bị chia sai.

Mỗi lượt vá thêm một điều kiện "nếu nhân viên kia đang cầm X thì chờ" vào **một** chỗ. Số chỗ
cần biết về nhau tăng theo cấp số nhân, còn bảng loại tin × trạng thái chỉ liệt kê được trạng
thái lúc tin tới, không liệt kê được trạng thái *đang dở*. Nên lượt sau lại lộ ra một cặp chưa
ai ghép.

Đề xuất: **hướng C — làm hướng "hộp thư mỗi môi giới" (B) theo từng bước, có chế độ bóng**, bước
đầu tiên là gom mọi đồng hồ của một môi giới về một đồng hồ duy nhất. Chi tiết và cổng kiểm ở
mục 4–5.

---

## 1. Hiện trạng: đường vào, đồng hồ, trạng thái

### 1.1 Các cửa tin đi vào [ĐÃ XÁC MINH]

| Cửa | Nơi | Ghi chú |
|---|---|---|
| Chữ gõ tay / dán | `bot.on_text` (bot.py:644–1078, 435 dòng, 81 nút `if`) | đi qua *hai tầng* phân luồng nối tiếp (xem 1.4) |
| Chữ forward | `handle_forward_text` (feat_intake.py:1661) | gọi từ bot.py:679, bỏ qua mọi trạng thái khác |
| Trả lời (vuốt) vào thẻ tóm tắt | bot.py:710–724 → `handle_summary_card_supplement` | tra bảng DB `summary_card_listing_links` |
| Trả lời vào câu hỏi chọn bài | bot.py:727–730 | chỉ nhắc bấm nút |
| Ảnh lẻ, ảnh có chú thích | `on_photo` (feat_intake.py:3811–4151, 341 dòng, 73 nút `if`) → `_handle_single_photo` (4237) | |
| Album (nhiều ảnh cùng mã nhóm) | `on_photo` → `_handle_album_photo` (4154) → hẹn giờ `_flush_media_group_inner` (3362–3717, 356 dòng, 51 nút `if`) | |
| Ảnh/album forward | cùng `on_photo` → `_route_forward_loose` (1202) / `forward_photo_action` (paste_drafts.py:48) | |
| Nút bấm | `on_callback` (bot.py:1174–1693, 226 nút `if`) gọi 30 hàm của feat_intake | ghép/không ghép, bài nào, đủ rồi, trùng, ... |
| Mini app | `handle_web_draft_saved` (feat_intake.py:1958), `web_photo_target` | mini app giao ảnh cho bot |

Bot xử lý *mọi* cập nhật Telegram của *mọi* môi giới **lần lượt từng cái một**: bot.py:1757–1764
không bật `concurrent_updates`, nên dùng mặc định của thư viện là tuần tự [ĐÃ XÁC MINH code;
mặc định tuần tự là theo tài liệu thư viện]. Nhưng **18 chỗ** gọi `asyncio.create_task` trong
bot.py + feat_intake.py tạo ra các "đồng hồ chạy nền" thức dậy độc lập với hàng tuần tự đó
[ĐÃ XÁC MINH, đếm grep].

### 1.2 Các đồng hồ [ĐÃ XÁC MINH]

| Đồng hồ | Giá trị | Nơi | Quyết định gì khi hết giờ |
|---|---|---|---|
| Giỏ chữ (COLLECT_WINDOW) | 5 s im (+0,5 s độ trễ vòng hỏi) | utils.py:424; vòng chờ feat_intake.py:1361–1369 | đóng giỏ: thành căn / giữ bài chờ ảnh / hỏi "đủ chưa" |
| Gom album (MEDIA_GROUP_WINDOW) | 2 s im | utils.py:561; feat_intake.py:3371 | album đi đâu: thẻ chờ / giỏ / bài giữ / hỏi chọn / căn mới |
| Thêm ảnh (ADD_PHOTO_WINDOW) | 3 s im | utils.py:570 | ghi ảnh vào căn đang thêm ảnh |
| Ghép forward (FORWARD_JOIN_WINDOW) | 5 s | paste_drafts.py:11 | chữ + ảnh forward cùng nguồn thành một |
| Khoảng cách bài gốc (FORWARD_ORIGIN_GAP) | 120 s | paste_drafts.py:12 | hai mẩu forward có cùng bài gốc không |
| Liên kết album đã xử lý (MEDIA_GROUP_LINK_TTL) | 60 s | feat_intake.py:118 | ảnh muộn cùng mã nhóm vào căn cũ |
| Ảnh muộn tự ghép (LATE_PHOTO_AUTO_WINDOW) | 600 s | paste_drafts.py:13 | ảnh vào bài giữ mới nhất |
| Hỏi trùng không bấm (`_dup_check_timeout`) | 60 s | feat_intake.py:2449 | |
| Bài giữ sống (PASTE_DRAFT_TTL) | 3 ngày | paste_drafts.py:9 | |
| Quyết định 5/11 chưa code | 15 s sau tin bị từ chối | findings.md mục 3 | ảnh coi là của tin bị từ chối |

Hạn chót của giỏ chữ được **đặt lại ở 18 chỗ** khác nhau trong bot.py + feat_intake.py (grep
`"deadline": time.time() + COLLECT_WINDOW` và `buf["deadline"] = ...`); giỏ chữ được **tạo mới ở
12 chỗ** (`_buffers[uid] = ...`), và **13 chỗ** khởi một đồng hồ đóng giỏ (`_flush_after`)
[ĐÃ XÁC MINH].

### 1.3 Các vật chứa trạng thái

**Trong RAM — mất sạch khi bot khởi động lại** (bot.py không cấu hình persistence nào: grep
"persistence" rỗng) [ĐÃ XÁC MINH]:

| Vật chứa | Dòng có nhắc (code sản phẩm) | trong đó dòng ghi/xoá | số tệp |
|---|---|---|---|
| `_buffers` (giỏ chữ, mỗi môi giới 1) | 83 | 30 | 11 |
| `_media_groups` (mỗi album 1) | 36 | 11 | 10 |
| `_addphoto_pending` | 15 | 3 | 10 |
| `user_data["confirming"]` (thẻ đang chờ) | 44 | 9 | 4 |
| `user_data["confirming_queue"]` | 10 | 5 | 2 |
| `user_data["awaiting"]` (bot đang hỏi trường) | 40 | 23 | 4 |
| `stray_photo(s)`, `forward_join`, `web_photo_target`, `adding_photos`, `dup_check`, `guided`, `receipt_pending` | 11 / 8 / 18 / 12 / 11 / 69 / 5 | 7 / 2 / 4 / 3 / 4 / 7 / 3 | 2–4 |

**Trong DB — sống qua khởi động lại** [ĐÃ XÁC MINH db/core.py:79–113]: `paste_drafts` (bài giữ,
bài chỉ-có-ảnh), `paste_photo_holds` (ảnh chờ chọn bài), `album_listing_links`,
`summary_card_listing_links`, `rate_limit_albums`, và chính bảng căn (trạng thái nháp).

Tức là **khoảng 14 vật chứa trong RAM + 6 bảng DB** cùng góp phần trả lời "tin này của bài nào".
Mà luật vận hành là deploy sau *mỗi* commit (memory 2/11): mỗi lần deploy, giỏ chữ đang mở, album
đang gom và con trỏ "thẻ đang chờ" của mọi môi giới đều mất. Nháp trong DB còn, có nút "tiếp tục"
(DRAFT_STEP_KEYS, utils.py) — còn giỏ chữ/album đang dở thì **[CHƯA AI KIỂM]** chuyện gì xảy ra.

### 1.4 Số chỗ quyết định "tin này thuộc bài nào" [ĐÃ XÁC MINH, đếm]

- **25 hàm** nằm trên đường nhận tin chứa tổng **≈ 520 nút `if`** (đếm AST). Không phải nhánh
  nào cũng là "thuộc bài nào", nhưng tất cả đọc chung các vật chứa ở 1.3.
- **15 hàm phân loại/định tuyến** khác nhau (`intake_verdict`, `intake_route`, `route_intake`,
  `next_post_action`, `should_keep_text_buffer_before_next_text`, `should_keep_buffer`,
  `buffer_ready`, `route_text`, `route_photo`, `forward_photo_action`, `forward_text_action`,
  `matching_forward_text_drafts`, `_photo_route_context`, `_summary_photo_targets`,
  `is_photo_choice_question`) với **≈ 44 chỗ gọi**.
- **20 chỗ** gọi bước "biến thành căn" (`_process_buffer`), **8 chỗ** biến thành bài giữ,
  **6 chỗ** giữ ảnh chờ chọn bài, **3 chỗ** cất ảnh lạc.
- `on_text` có **hai tầng phân luồng chồng nhau**: tầng mới `route_intake` (bot.py:741–855) rồi
  rơi xuống tầng cũ (`should_keep_text_buffer_before_next_text`, `next_post_action`, `route_text`,
  `intake_verdict`, bot.py:967–1033). Một tin chữ có thể được phân loại 2–3 lần bằng các luật khác
  nhau trong cùng một lượt.
- **Câu báo "đã nhận ảnh" bị buộc vào định tuyến**: trong `_handle_album_photo` (4212–4234), có
  gửi câu báo hay không phụ thuộc `explicit_target`, `route_photo(...)`, giỏ chữ có đang mở, thẻ có
  đang chờ. Lỗi 4 của RID50 (mất câu "Đã nhận ảnh" khi có thẻ chờ) đến thẳng từ sự ràng buộc này.

### 1.5 Lịch sử vá [ĐÃ XÁC MINH git log]

feat_intake.py: **36 commit** từ 20/10; bot.py + paste_drafts.py + utils.py: **44 commit**. Khoảng
20 trong 36 commit của feat_intake là lượt về đường nhận tin (FWDFIX, INTAKE2 + 8 vòng Codex,
INTAKE2GAP, FWDALBUM, MSGSHAPE, FWDSPLIT, REPLYJOIN, TEXTFIRST, TRIALFIX, PHOTOINV-1, QUOTEFIX,
PHOTOACK, NETFAIL, REPLYAI, PHOTOFIRST, LATEPHOTO-1, LATEPHOTO-2...). Mỗi lượt có test chấp nhận
riêng: 19 thư mục test chấp nhận về nhận tin, **614 hàm test**.

---

## 2. Vì sao lỗi cùng họ cứ quay lại — cơ chế

### Cơ chế 1: Quyết định đưa ra lúc đồng hồ hết giờ, mỗi đồng hồ chỉ nhìn phần của mình

Ví dụ lỗi 1 RID50: môi giới dán chữ, 3,5 s sau gửi 6 ảnh. Đồng hồ giỏ chữ hết giờ ở giây 5 và
quyết "bài này không có ảnh → giữ bài" (feat_intake.py:1394–1415) — trong khi album vẫn đang
nằm trong `_media_groups` chờ 2 s im của nó. Đồng hồ giỏ chữ không hỏi album; đồng hồ album sau
đó thấy giỏ đã đóng và thẻ đang chờ nên hỏi chọn bài. Cả hai đồng hồ đều làm đúng luật của
mình. **Cái sai là không có ai nhìn cả lô.** Lỗi 5 (album trước chữ sau, bot nói "đang đợi ảnh")
là cùng cơ chế theo chiều ngược lại. Lỗi 3 (ảnh của tin bị từ chối dính bài giữ) cũng thế: tin
bị từ chối không để lại dấu gì cho đồng hồ album biết.

### Cơ chế 2: Số trạng thái "đang dở" là tích của các vật chứa độc lập

Bảng loại tin × trạng thái 1/11 có 35 trạng thái × ~33 loại tin = 1.153 ô
[ĐÃ XÁC MINH .coord/intake2/matrix/matrix.md]. Không có trạng thái nào là "album đang gom",
"album đang gom + giỏ chữ mở", hay "AI đang đọc bài trước". Mà mỗi vật chứa RAM có thể đang
dở độc lập: giỏ chữ (rỗng/chữ/chữ+ảnh) × số album đang gom (0/1/2) × thẻ chờ (có/không) ×
hàng đợi × ảnh chờ chọn × liên kết album 60 s × cửa sổ forward 5 s... Chỉ ba vật chứa đầu đã
nhân bảng lên vài lần; thêm thứ tự thời gian giữa chúng thì không bảng nào liệt kê hết. Vá theo
từng ô vì vậy không bao giờ "xong".

### Cơ chế 3: Môi trường test khác môi trường thật đúng ở chỗ sinh ra cuộc đua

- `pnp_harness` làm mọi `asyncio.sleep` trả về ngay và tắt đồng hồ đóng giỏ (pnp_harness.py:238,
  245) — hai đồng hồ không bao giờ đua nhau trong test [ĐÃ XÁC MINH].
- Test chạy với `LISTING_AI=0` (conftest.py:153 cho fwdfix/intake2; race_harness.py:116). Khi đó
  bước đọc tin chạy **đồng bộ** — code tự ghi chú rằng đây là để "giữ thứ tự sự kiện cũ, đồng hồ
  và nút không chạy giữa lúc đọc" (feat_intake.py:1795–1797). Ở production có khoá API, bước đọc
  chạy trong luồng riêng 2,5–4,6 s (feat_intake.py:1802–1803), **và trong lúc đó đồng hồ, ảnh mới,
  nút bấm đều chen vào được** [ĐÃ XÁC MINH code]. Tức là test không bao giờ thấy loại chen ngang
  này, kể cả harness đồng hồ ảo mới của INTAKERACE.
- 23 tệp test chỉnh tay đồng hồ/ngủ; 29 tệp test chọc thẳng vào `_buffers`/`_media_groups`
  (305 hàm test trong các tệp đó) [ĐÃ XÁC MINH grep].

### Cơ chế 4: Câu trả lời cho môi giới gắn với quyết định

Câu "Em nhận text rồi! Đang đợi ảnh" (bot.py:1074–1077), "Em đã giữ bài", "Đã nhận ảnh" đều được
gửi *bên trong* nhánh quyết định. Quyết định sai thì câu cũng sai; quyết định chậm (chờ đồng hồ +
AI) thì câu cũng chậm (lỗi 4: 7–10 s).

### Cơ chế 5 (phụ): một môi giới chặn cả bot

Ở một số nhánh, `on_text` gọi thẳng bước đọc tin (ví dụ bot.py ~1000 `await _process_buffer`,
`_detach_and_flush_buffer` ở ~810). Vì cập nhật xử lý tuần tự cho mọi môi giới, 2,5–4,6 s AI của
một người làm mọi môi giới khác chờ. [ĐÃ XÁC MINH code; ảnh hưởng thật khi nhiều môi giới cùng
gửi: CHƯA AI KIỂM — lượt CONCUR (xử lý song song theo người) chưa lên main, grep `concurrency`
rỗng.]

---

## 3. So các hướng

Chuẩn độ trễ: mọi tin có trả lời ≤ 5 s; câu báo ảnh ≤ 2 s (memory PHOTOACK 5/11).

### Hướng A — Vá tiếp + test trộn ngẫu nhiên với luật bất biến

**Mô tả.** Sửa 5 lỗi INTAKERACE như findings.md đề xuất (giỏ chữ chờ album đang gom; ảnh lẻ
> 10 phút thì hỏi; ảnh 15 s sau tin bị từ chối thì bỏ qua; nhánh thẻ chờ chỉ cho album không chú
thích; không nói "đang đợi ảnh" khi album đang gom). Thêm bộ trộn ngẫu nhiên: sinh chuỗi tin đan
nhau, chạy qua harness đồng hồ ảo, kiểm các luật bất biến.

**Xoá tận gốc:** không họ nào. Mỗi bản vá thêm một điều kiện "đồng hồ X nhìn sang vật chứa Y".
Năm lỗi hiện tại sẽ hết; bộ trộn sẽ bắt thêm những cặp khác **nếu** harness tái hiện được (xem dưới).

**Còn lại:** cả 5 cơ chế ở mục 2. Đặc biệt cơ chế 3: bộ trộn chạy với AI đồng bộ sẽ không thấy chen
ngang lúc AI đọc, trừ khi làm thêm harness giả lập AI chậm — việc này chưa ai làm.

**Khối lượng.** Nhỏ cho mỗi lần: 5 bản vá ở khoảng 6 hàm (`_flush_after_inner`,
`_flush_media_group_inner`, `_handle_album_photo`, `on_text`, `route_text`, `route_photo`). Test
hiện có giữ nguyên. Bộ trộn: một harness mới + bộ sinh.

**Rủi ro chuyển đổi:** thấp, không đổi dữ liệu.

**Độ trễ:** như hiện tại; bản vá "giỏ chữ chờ album" có thể kéo dài tới 5 s + 2 s + AI.

**Đánh giá thẳng:** đây là cách đã làm 25 lượt. Lịch sử cho thấy mỗi lượt thử máy thật lại ra một
cặp mới (TRIALFIX → LATEPHOTO → INTAKERACE trong 3 ngày). Hướng A hợp lý **chỉ như bước 0** để
chạy được 50/50 trong khi làm hướng khác, không phải đích.

### Hướng B — Hộp thư mỗi môi giới

**Mô tả.**
1. Mọi tin vào (chữ, ảnh, album, forward, trả lời, cả nút bấm liên quan nhận tin) được ghi ngay
   vào **một bảng sự kiện bền trong DB**, theo môi giới, kèm giờ tới (ms), mã tin, mã nhóm album,
   nguồn forward, giờ bài gốc, tin đang trả lời.
2. **Câu báo nhận gửi ngay** lúc ghi (≤ 2 s), không phụ thuộc quyết định: "Đã nhận ảnh, em đang
   đọc…" cho ảnh, câu ngắn cho chữ. Câu báo chỉ dựa trên *loại tin* và *lô đang mở có ảnh chưa*.
3. **Một bộ đóng lô duy nhất mỗi môi giới**: lô đóng khi im N giây (N theo loại tin cuối: ví dụ
   2 s nếu cuối là ảnh album có chú thích, 5 s nếu cuối là chữ chưa ảnh) hoặc có tín hiệu rõ.
   Thay 13 chỗ khởi đồng hồ giỏ + đồng hồ album bằng một.
4. **Một hàm thuần** `quyết_định(lô_sự_kiện, ảnh_chụp_trạng_thái, giờ_đóng) → danh_sách_việc`:
   không đồng hồ, không DB, không Telegram bên trong. "Ảnh chụp trạng thái" là những gì đã bền:
   thẻ đang chờ, hàng đợi, bài giữ, ảnh chờ chọn, căn gần nhất, tin bị từ chối gần nhất... Kết quả
   là danh sách việc: "tạo căn từ tin 3 + ảnh 4–9", "giữ bài tin 2", "hỏi chọn bài cho ảnh 10",
   "bỏ qua ảnh 11 (của tin bị từ chối)".
5. **Bộ thực thi** làm từng việc (gọi AI, ghi DB, gửi thẻ). Trong lúc thực thi, tin mới vẫn được
   ghi và báo nhận, nhưng chỉ được quyết ở lô kế tiếp — không có chen ngang giữa chừng.

**Xoá tận gốc:**
- Cơ chế 1 (hai đồng hồ quyết lệch thứ tự): hết, vì chỉ có một đồng hồ và một hàm nhìn cả lô.
- Cơ chế 2 (trạng thái đang dở nhân lên): trạng thái đang dở thu về một thứ: "danh sách sự kiện
  chưa quyết". Bảng kiểm thay bằng bộ trộn chạy thẳng trên hàm thuần.
- Cơ chế 3 (test khác thật): hàm thuần không có đồng hồ, test được bằng chuỗi sự kiện + giờ;
  AI chậm hay nhanh không đổi quyết định.
- Cơ chế 4 (câu báo gắn quyết định): hết theo thiết kế.
- Mất giỏ/album khi deploy: hết, vì sự kiện nằm trong DB; khởi động lại thì đóng lô dở.

**Còn lại (nói thẳng):**
- **Ranh giới lô vẫn là một phán đoán theo thời gian.** Ảnh tới giây 5,1 sau chữ vẫn có thể rơi
  sang lô sau. Khác biệt là: lô sau được quyết bằng *cùng* hàm, có "ảnh chụp" chứa bài giữ vừa tạo,
  nên luật ảnh muộn ≤ 10 phút (LATEPHOTO) xử lý nó một cách xác định và test được — không còn
  là cuộc đua.
- Luật nghiệp vụ sai (phân loại cầu thuê/bán, đọc giá) vẫn sai — hướng nào cũng vậy.
- Nút bấm: nếu nút liên quan nhận tin không đi qua hộp thư thì vẫn đua với lô đang mở. Phải đưa
  vào hộp thư, hoặc ít nhất khoá theo môi giới.
- Luồng khác dùng chung `on_text` (khách, deal, sửa căn, từng bước) vẫn nằm trước hộp thư; ranh
  giới "chữ này là của luồng khác" phải giữ nguyên thứ tự như bot.py:660–740.

**Rủi ro chuyển đổi:**
- Đang chờ trong DB: bài giữ, ảnh chờ chọn, liên kết album, liên kết thẻ — hàm thuần đọc chúng
  qua "ảnh chụp", **không cần đổi định dạng**, chỉ cần đọc vào. Trạng thái RAM (giỏ, album, thẻ
  đang chờ) vốn đã mất mỗi lần deploy, nên lúc chuyển không mất thêm gì so với một lần deploy
  thường [THIẾU BẰNG CHỨNG: chưa ai liệt kê hết mọi khoá `user_data` mà hàm thuần cần thay bằng
  DB, đặc biệt `confirming`/`confirming_queue`].
- Phải chuyển `confirming`, `confirming_queue`, `forward_join`, `stray_photo(s)` sang DB để ảnh
  chụp trạng thái đầy đủ.

**Khối lượng [ĐÃ XÁC MINH phần đếm, ước phần còn lại]:**
- Code: phần nhận tin của `on_text` (~200 dòng), `on_photo`, `_handle_album_photo`,
  `_handle_single_photo`, `_flush_media_group_inner`, `_flush_after_inner`, phần đầu
  `_process_buffer`, `handle_forward_text`, `_route_forward_loose`, `route_photo_intake`,
  `_handle_confirm_photo` — khoảng **1.900 dòng** viết lại thành hàm thuần + bộ thực thi;
  `db/paste_drafts.py` (15 hàm phân loại) gom vào hàm thuần; 1 bảng DB mới.
- Test: **614 hàm test** chấp nhận về nhận tin ở 19 thư mục là *đáp án* phải giữ xanh. **29 tệp**
  chọc vào `_buffers`/`_media_groups` (305 hàm test trong các tệp đó) phải đổi, nhưng **9 trong
  29 là tệp harness** (cg, dl, d25, e3, gb, gc, gd, pnp, pron, regen, xbfix, race) — sửa harness là
  phần lớn test chạy lại. 51 tệp gọi thẳng `on_photo`/`on_text` vẫn dùng được nếu giữ hai hàm đó
  làm cửa vào.
- Ước: 3–5 lượt Codex lớn + cổng [THIẾU BẰNG CHỨNG — không có lượt tương tự để so].

**Độ trễ:** câu báo ≤ 2 s (tốt hơn hiện tại ở các nhánh đang mất câu báo). Thẻ tóm tắt: album có
chú thích = 2 s im + AI 2,5–4,6 s ≈ như hiện tại; chữ rồi ảnh = 5 s im + AI ≈ như hiện tại (đo
5/11: 12–14 s trước PHOTOACK). Không chậm hơn, vì hiện tại cũng chờ đúng các cửa sổ này.

### Hướng C — Hướng B làm dần, có chế độ bóng (đề xuất)

**Mô tả.** Đi tới B qua 4 bước, mỗi bước tự đứng được và có cổng riêng:

- **C0 (vá tối thiểu để chạy 50 bài):** làm 5 bản vá INTAKERACE như hướng A, vì Codex đã có đề
  và test chấp nhận (tests/acceptance/intakerace, 22 hàm test, chưa commit). Không làm thêm vá nào
  khác trên kiến trúc cũ sau đó, trừ lỗi mất dữ liệu.
- **C1 (một đồng hồ mỗi môi giới + nhật ký sự kiện):** ghi mọi tin vào bảng sự kiện; thay 13 chỗ
  khởi đồng hồ giỏ và đồng hồ album bằng một bộ đóng lô mỗi môi giới; khi lô đóng, đưa *toàn bộ*
  giỏ + mọi album đang gom cho code cũ theo thứ tự tới. Khoá theo môi giới quanh bộ thực thi để
  nút và đồng hồ không chen giữa lúc AI đọc. Tách câu báo nhận ra khỏi quyết định. → xoá cơ chế 1
  và 4, chưa xoá 2–3.
- **C2 (hàm thuần chạy bóng):** viết hàm thuần quyết định trên lô; chạy song song với code cũ trên
  tin thật, **chỉ ghi nhật ký** quyết định mới, không thực thi. So từng lô: cũ vs mới.
- **C3 (bật):** hàm thuần thực thi, code cũ thành bóng một thời gian rồi xoá.

**Vì sao C hơn B làm một lần:** B một lần là viết lại ~1.900 dòng mà 614 test và 25 lượt luật đã
nằm bên trong; không có cách nào biết mình đánh rơi luật nào cho tới khi môi giới gặp. C2 cho ra
đúng con số đó trên tin thật trước khi bật. C1 tự nó đã xoá họ lỗi đang gặp nhiều nhất (hai đồng
hồ đua), nên dù dừng ở C1 vẫn có lời.

**Rủi ro:** C1 vẫn để code cũ quyết, nên cơ chế 2 (bảng không phủ được trạng thái dở) còn tới C3.
Chạy bóng tốn một lần gọi AI? — không: hàm thuần không gọi AI, nó chỉ quyết chia bài; phần đọc trường
vẫn ở bộ thực thi.

---

## 4. Đề xuất: hướng C, kèm cổng kiểm đo được

### 4.1 Luật bất biến (rút từ quyết định đã chốt — không đổi luật nào)

| # | Luật | Nguồn |
|---|---|---|
| L1 | Không mất ảnh: mỗi ảnh nhận được kết thúc ở đúng một nơi: một căn, một bài giữ, ảnh chờ chọn, hoặc "bỏ qua vì thuộc tin bị từ chối" | chuẩn 50/50 không mất ảnh |
| L2 | Không ảnh nào ở hai căn; album không bị chia ra hai bài | FWDSPLIT |
| L3 | Mỗi tin có trả lời ≤ 5 s; mỗi đợt ảnh có câu báo ≤ 2 s, một câu mỗi đợt | PHOTOACK 5/11 |
| L4 | Không nói "đang đợi ảnh" / "gửi ít nhất 1 ảnh" khi lô đã có ảnh | INTAKERACE 5 |
| L5 | Ảnh không chú thích ≤ 15 s sau tin bị từ chối của cùng người: không ghép, không tạo căn, không nhắn | INTAKERACE 5/11 |
| L6 | Bài chỉ-có-ảnh ≤ 10 phút tự ghép với chữ; cũ hơn thì hỏi Ghép/Không | INTAKERACE 5/11 |
| L7 | Ảnh muộn vào bài giữ mới nhất ≤ 10 phút chưa có ảnh, kèm nút "Không phải bài này"; quá 10 phút thì hỏi | LATEPHOTO 5/11 |
| L8 | Forward: chữ + ảnh cùng nguồn trong 5 s, bài gốc cách ≤ 120 s → một căn; quá thì hỏi một chạm | FWDFIX 31/10 |
| L9 | Chữ forward từ người tới trước album cùng người → hỏi ghép; người khác → tách không hỏi | TEXTFIRST 3/11 |
| L10 | Thẻ đang chờ: bài đầy đủ mới xếp hàng, không ghi đè; câu sửa ngắn là sửa | INTAKE2 31/10 |
| L11 | Trả lời vuốt vào thẻ = điền mục thiếu của đúng căn đó | REPLYJOIN 3/11 |
| L12 | Gõ chữ khi bot đang hỏi chọn bài → nhắc bấm nút, chữ không thành bài mới | LATEPHOTO 5/11 |
| L13 | Forward lại căn đã có → Cập nhật căn cũ / hỏi Đổi-Giữ, không tự tạo căn mới | DUPUPDATE 4–5/11 |
| L14 | **Xác định:** cùng chuỗi tin + cùng giờ tới → cùng kết quả, bất kể AI nhanh hay chậm và thứ tự đồng hồ nội bộ | mới, là luật cấu trúc |

### 4.2 Cổng từng bước

**C0** — 22 test INTAKERACE xanh; 614 test chấp nhận nhận tin không đỏ thêm; RID50 chạy lại.

**C1 — một đồng hồ:**
- Bộ trộn ngẫu nhiên (≥ 2.000 chuỗi, hạt giống cố định, in hạt khi đỏ) trên harness đồng hồ ảo
  **có giả lập AI chậm 2,5–4,6 s** (không dùng `LISTING_AI=0` đồng bộ): 0 vi phạm L1–L5, L14.
- Chuỗi tin RID50 lượt 1 dựng lại từ logs/bot.log (194 dòng "intake text/photo" có giờ tới tới ms
  trong khung 22:18–23:15 Calgary 5/11) + nội dung từ .coord/tgtrial/rid50/cases.jsonl: chạy lại cả
  40 ca, 0 vi phạm. [Lưu ý: run1.jsonl chỉ có giờ Telegram tròn giây; giờ tới chính xác phải lấy từ
  bot.log.]
- 614 test chấp nhận nhận tin xanh (sau khi sửa ≤ 12 tệp harness, không sửa assert hành vi).
- Phép đột biến: tắt bộ đóng lô chung (cho mỗi album đồng hồ riêng lại) → bộ trộn phải đỏ.
- Đo trên Telegram thật: RID50 50/50 × 3 lượt, câu báo ảnh ≤ 2 s ở 100% đợt, mọi tin ≤ 5 s.
- Khởi động lại bot giữa một lô (giả lập deploy): lô được đóng sau khi lên lại, 0 ảnh mất.

**C2 — chạy bóng:**
- Hàm thuần qua cùng bộ trộn + chuỗi RID50: 0 vi phạm L1–L14.
- Chạy bóng trên tin thật tối thiểu **[chủ dự án quyết: số ngày hoặc số lô]**; mọi lô lệch cũ/mới
  được liệt kê và phân loại "mới đúng / cũ đúng / luật chưa chốt". Ngưỡng bật: **0 lô "cũ đúng"**
  trên toàn bộ lô đã chạy bóng; lô "luật chưa chốt" đưa chủ dự án quyết bằng popup.
- Phủ đủ các dạng gửi: RID50 lượt 1 chỉ có 4 dạng (album có chú thích 24, chữ rồi album 6, chỉ
  chữ 6, album rồi chữ 4) [ĐÃ XÁC MINH run1.jsonl]; phải thêm forward, ảnh lẻ, ảnh muộn, trả lời thẻ,
  tin bị từ chối kèm ảnh, nút bấm giữa lô vào bộ chạy lại trước khi tin con số.

**C3 — bật:** như C1 + C2, và 50/50 × 3 trên Telegram thật với hàm thuần thực thi.

### 4.3 Những gì chủ dự án phải quyết

1. Dừng vá trên kiến trúc cũ sau C0 (chỉ nhận lỗi mất dữ liệu), hay tiếp tục vá song song?
2. Thứ tự với hàng chờ hiện có (DUPUPDATE → INTAKERACE → chạy lại 50 bài): chèn C1 ngay sau
   INTAKERACE, hay sau khi mời môi giới thử?
3. Thời gian/số lô chạy bóng ở C2 trước khi bật.
4. Lưu nội dung tin (chữ, mã ảnh) vào bảng sự kiện trong DB — hiện bot.log cố ý chỉ ghi hình dạng
   tin, không ghi nội dung (msg_shape.py:31–32). Bảng sự kiện cần nội dung để quyết; cần quyết thời
   gian giữ (ví dụ xoá sau 7 ngày).
5. Cửa sổ im của bộ đóng lô: giữ đúng 5 s / 2 s hiện tại (khuyến nghị, để không đổi cảm nhận), hay
   đo lại trên máy thật.
6. Nút bấm nhận tin (ghép/không, bài nào, đủ rồi, trùng) đi vào hộp thư (đúng nhất) hay chỉ khoá theo
   môi giới (ít việc hơn, còn một khe nhỏ).

---

## 5. Những điều chưa giải thích được / chưa ai kiểm

- 6 ảnh album của RID-fae1ea63de không có dấu trong DB (findings.md) — **[CHƯA AI KIỂM]**; có thể
  thuộc họ "mất trạng thái RAM" hoặc khác hẳn. Không nên đóng sổ trước khi biết, vì nó chạm luật L1.
- Giỏ chữ / album đang dở lúc deploy: chuyện gì xảy ra — **[CHƯA AI KIỂM]**.
- Ảnh hưởng của xử lý tuần tự toàn bot khi nhiều môi giới gửi cùng lúc — **[CHƯA AI KIỂM]**.
- Khối lượng hướng B/C tính theo dòng và số tệp là **[ĐÃ XÁC MINH]**; số lượt Codex là
  **[THIẾU BẰNG CHỨNG]**.
- Thư mục tests/acceptance/intakerace đang chưa commit (phiên khác đang làm) — bản đề xuất này không
  đụng tới.

---

## Phụ lục: cách đếm

- Nút `if` mỗi hàm: script AST đặt ở scratchpad phiên (`count.py`), duyệt `ast.If`/`ast.IfExp`
  trong 25 hàm liệt kê ở mục 1.4.
- Dòng nhắc vật chứa: script `keys.py` duyệt mọi tệp .py sản phẩm ở gốc repo (bỏ tests/, .coord/,
  thư mục bắt đầu bằng `_`/`.` và thư mục con `TrueNestAssistant/` trùng tên), đếm dòng chứa khoá
  và dòng có dạng ghi (`pop(`, `[...] =`, `setdefault`, `del`, `.clear(`, `.update(`).
- Test: `grep -hcE '^\s*(async )?def test_'` trên từng thư mục tests/acceptance; tệp chọc trạng thái
  RAM: `grep -rlE '_buffers|_media_groups' tests`.
- Commit: `git log --oneline --since=2026-10-20 -- feat_intake.py` = 36.
- Sự kiện RID50: `grep -E "^2026-11-05 (22:[1-5]|23:0|23:1[0-5])" logs/bot.log | grep -cE "intake (text|photo)"` = 194.
