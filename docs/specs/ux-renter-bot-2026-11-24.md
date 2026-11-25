# UX bot khách — đợt 1: mục 0–3 (24/11/2026)

Nguồn:
- Đề bài điều phối `.coord/ux-renter-bot-24-11/brief.md`, Khanh duyệt 24/11.
- Bản rà 26 chỗ trên main c832fefd, chép ở ghi chú chung `ux-renter-bot-ban-ra-24-11.md`.
- Kiểm kê 39 callback của bot khách (24/11).
- Khoá nút bot môi giới: `docs/specs/btnlock-r2-2026-11-24.md`.

Ngôn ngữ của bot khách: en (chuẩn), vi, ru, zh, ko. Mọi chữ mới qua `renter/renter_text.py`, đủ 5 ngôn ngữ.

## 0. Nút bấm giống bot môi giới

### 0.1 Tầng dữ liệu `core/choice_lock.py`
- Thêm định danh bot vào khoá: khoá là (bot, chat_id, message_id), `bot` ∈ {"broker", "renter"}.
  - Lý do: hai bot dùng chung SQLite, cùng một người chat với cả hai bot thì `message_id` có thể trùng.
- Mọi hàm (`claim`, `get`, `release`) nhận `bot=` (mặc định "broker" để mã bot môi giới cũ chạy nguyên).
- Bảng cũ chưa có cột `bot` (đã có trên staging từ 3ab76f13): `migrate` dựng lại bảng, giữ mọi dòng cũ với `bot='broker'`.
- Hai khoá cùng (chat_id, message_id) khác bot là hai khoá riêng: giành khoá của bot này không chặn bot kia.

### 0.2 Hàm bọc giao diện chung
- Rút phần giao diện khoá trong `bot.py` (~2148–2270) thành một mô-đun dùng chung cho hai bot (vd `tgkit/choice_lock_ui.py`).
  - Mô-đun nhận: tên bot, bảng đăng ký, hàm chạy handler, và bộ chữ (nhãn ✓, "↩ Chọn lại", báo thoáng, "Đã gửi HH:MM", "quá 10 phút").
- Bot môi giới dùng bộ chữ tiếng Việt như cũ. Mọi test `tests/acceptance/btnlock/` giữ xanh, không sửa.
- Bot khách lấy chữ theo ngôn ngữ của khách qua `renter_text.get`. Bản en là chuẩn:
  - "↩ Choose again", "Already chosen", "Already sent", "✓ Sent HH:MM", toast quá hạn có "10 minutes".
  - Bản vi: "↩ Chọn lại", "Đã chọn rồi", "Đã gửi rồi", "✓ Đã gửi HH:MM", "10 phút".
- Hợp đồng giống bot môi giới:
  - handler trả `True` thì mới khoá;
  - handler từ chối hoặc ngoại lệ thì nhả khoá;
  - tin đã khoá thì mọi nút trên tin (trừ Chọn lại) chỉ báo thoáng, không chạy handler.
- `feat_renter.on_callback` hiện trả `None` ở mọi nhánh: các nhánh được đăng ký phải trả `True` khi làm xong.
- Móc cầu Zalo/WA (`mark_relay_answered`) chỉ gọi cho bot môi giới.
- Bàn phím khoá giữ lại nút liên kết (web app / url, không có callback) của handler, đặt dưới hàng ✓. Ví dụ: nút "Compare offers" dưới `rb:more` (gác cổng 24/11). Áp dụng cho loại G và loại khoá cố định (`rb:more`, `rb:pq`). Loại A chỉ còn hai hàng ✓ / ↩; Chọn lại trả lại đủ bàn phím gốc, gồm cả nút liên kết.
- Bot khách: nút ✓ và ↩ phải đi qua `on_callback` của bot khách, vì nó coi mọi callback không bắt đầu bằng `rb:` là cũ. Tên callback tự chọn, nên dùng tiền tố `rb:`.

### 0.3 Bảng đăng ký bot khách (đợt 1)

| callback | Loại | Nhãn khoá | Lý do |
|---|---|---|---|
| `rb:dc:<tail>:<d\|n\|x>:<lid>` | A | ✓ nhãn gốc + Chọn lại | đổi ý được (UPSERT); không báo môi giới |
| `rb:pc:n:...` | A | ✓ nhãn gốc + Chọn lại | khách từ chối giá mới; Chọn lại cho phép bấm Có |
| `rb:pc:y:...` | G | ✓ Sent HH:MM | gửi hỏi môi giới |
| `rb:more:<rid>` | G | "✓ Đã mở thêm 5 chỗ" (en "✓ 5 more slots opened") | mục 2: mở vòng môi giới mới, khoá hẳn |
| `rb:closeyes:<rid>` | G | ✓ Sent HH:MM | đóng nhu cầu, huỷ lịch, báo môi giới; đã có bước hỏi lại `rb:close` |
| `rb:fc:...:y:<seen>` | (đợt 2) | | Không khoá ở đợt 1: tin sau khi đóng còn nút Xong (`rb:dx`), khoá sẽ thay mất nút đó; làm cùng `rb:dx` ở đợt 2. Đã có chốt `seen` và `already_closed`. |
| `rb:pq:<tail>` | G | ✓ nhãn gốc (không Chọn lại) | mục 2: bấm lại không gửi thêm tin |

Không khoá (loại B hoặc đã đúng mẫu):
- Các bước wizard sửa câu hỏi kế lên chính tin đó: bước nháp (`lang`, `mode`, `bud`, `bed`, `area`, `kw`, `kx`, `edit`), `dv`, `dr`, `dt`, `fp`, `fm`, `fv`, `fc:n`, `rv`, `rt`, `rx`, `dn`, `dm`, `ds`.
  - Khoá sẽ thay mất bàn phím bước kế. Các bước này đã có chốt DB (token + step, `seen`, UPSERT).
- `rb:ok` (gửi nháp): màn kết quả có nút của nó; đã có chốt (nháp bị xoá thì `_stale`).
- `rb:close`, `rb:dd` / `dy` / `dk`: đã đúng mẫu hỏi lại Có/Không.
- `rb:dx` (Xong buổi xem, gửi tóm tắt cho môi giới): để đợt 2 cùng mục 5 (gộp tóm tắt vào tin cảm ơn).

### 0.4 Test đối chiếu
- Cùng loại A: bot môi giới (`rf:renew`) và bot khách (`rb:dc`) cho cùng cấu trúc:
  - bàn phím `[✓ X]`, `[↩ …]`;
  - bấm ✓ chỉ báo thoáng;
  - Chọn lại ≤ 10 phút dựng lại câu hỏi;
  - quá 10 phút từ chối, chỉ còn ✓.
- Cùng loại G (`rb:pc:y` so với "✓ Đã gửi HH:MM" của bot môi giới): một nút ✓, bấm lại không gửi gì.

## 1. Ghi trước khi xác nhận

1. **`rb:kc` (Đóng nhu cầu cũ, tạo mới):**
   - Bấm chỉ dựng bản nháp mới. Nhu cầu cũ vẫn mở, lịch xem không bị huỷ, không báo môi giới.
   - Khách bấm Xác nhận (`rb:ok`) ở bản nháp đó thì mới đóng nhu cầu cũ, huỷ lịch, báo môi giới, rồi tạo nhu cầu mới.
   - Khách huỷ bản nháp (`rb:no`) hoặc bỏ đó: nhu cầu cũ còn nguyên.
   - Chạm giới hạn số nhu cầu mỗi tuần thì không đóng nhu cầu cũ, báo giới hạn (gác cổng 24/11).
   - Bản nháp mới nhớ mã nhu cầu cũ (nút `rb:kc` đã mang sẵn mã này). Khi gửi thì đóng nhu cầu cũ trước, rồi mới tạo nhu cầu mới, vì `submit_draft` từ chối khi còn nhu cầu mở.
2. **`rb:kp` kho (Thêm căn vào nhu cầu cũ):** bấm không ghi `pin_home` và không liên kết kho. Chỉ ghi khi khách bấm gửi ở bước cuối. Huỷ thì không có ghim.
3. **"Viết lại" (`rb:edit`):** bản nháp giữ nguyên các trường cũ tới khi khách gửi chữ mới. "↩ Quay lại" ở màn viết lại về đúng thẻ xác nhận cũ.
4. **`/start` khi đang có bản nháp dở và nhu cầu mở:** trả lời có một câu báo bản nháp dở đã bỏ (khoá i18n mới, 5 ngôn ngữ).

## 2. Nút cũ còn bấm được
1. `_stale` gỡ bàn phím của chính tin được bấm (mọi loại thẻ, không chỉ bản nháp), rồi báo "không còn hiệu lực".
2. "Yêu cầu thêm" (`rb:more`): mở vòng đúng một lần. Tin còn `[✓ Đã mở thêm 5 chỗ]`, bấm lại không mở vòng nữa (khoá G ở 0.3).
3. "Mở lại danh sách câu hỏi" (`rb:pq`): bấm lần hai trên cùng tin không gửi tin mới.

## 3. Ngõ cụt
1. Bước viết nhu cầu và màn Viết lại có `[↩ Quay lại][Huỷ]`. Huỷ xoá nháp và hiện nút "Tạo nhu cầu mới".
2. Gõ sai liên hệ ở bước liên hệ kho: trả lời có nút `[Đổi kênh]`, bấm vào về bước chọn kênh.
3. "Hủy bỏ" ở thẻ xác nhận (`rb:no`): tin huỷ có nút "Tạo nhu cầu mới" (`rb:new:go`), giống `rb:df:x`.
4. Bước hỏi ghi chú sau buổi xem (`rb:dm`): tin hỏi có `[Bỏ qua]`. Bấm thì thôi chờ ghi chú: tin chữ gõ sau đó không bị lưu làm ghi chú.

## Tên đã chốt trong test
- `rb:back:<token>`: ↩ Quay lại.
- `rb:no:<token>`: Huỷ, dùng cả ở bước viết.
- `rb:kx:<token>:ch`: Đổi kênh.
- `rb:dz:<đuôi>:<home>`: Bỏ qua ghi chú.
- Khoá i18n `draft_dropped`.
- Khi gửi chữ mới sau Viết lại thì gộp với trường cũ như mã hiện tại.

## Test cũ đổi nghĩa (chờ điều phối duyệt)
- `tests/acceptance/kho_public/test_kho_start.py`, test `test_close_old_and_create_new_goes_through_the_close_function...`: đòi đóng ngay khi bấm `rb:kc`. Mục 1.1 đổi thành đóng khi gửi.
- Cùng tệp, test `test_open_request_asks_with_two_buttons_and_never_attaches_alone`: đòi có ghim ngay khi bấm `rb:kp`. Mục 1.2 đổi thành ghim khi gửi.

## Test chấp nhận (luật R21: người code không sửa, không skip)
- `tests/acceptance/ux_renter_bot/` — mục 0–3, viết trước, đỏ ở dòng kiểm hành vi.
- Đột biến bằng monkeypatch cho mục 0, 1, 2: gỡ bản sửa thì đúng test tương ứng đỏ.

## Bàn giao cho đợt 2 (gác cổng ghi 24/11, sau khi điều phối nhận 1e44f422)
Đợt 1 (mục 0–3) đã nộp ở 1e44f422. Điều phối duyệt:
- 4 test cũ đổi nghĩa: 2 test trong `kho_public/test_kho_start.py` và 2 test trong `kho_a1` (`test_kho_a1_flow` attach, `test_kho_a1_s12_keep` kho branch), cùng nghĩa với 1.1 và 1.2.
- 4 quyết định gác cổng:
  - chạm giới hạn tuần thì không đóng nhu cầu cũ;
  - `rb:fc:y` để sang đợt 2;
  - loại A chỉ còn hàng ✓/↩;
  - thêm loại M.

Đợt 2 làm ở phiên mới: Opus viết test chấp nhận trước, Sonnet code. Mỗi mục, lấy chỗ cần sửa (tệp:dòng) từ bản rà `side-session-notes/.../ux-renter-bot-ban-ra-24-11.md`.

### Việc còn lại
- **Mục 4, câu chữ:**
  - câu "bấm Đăng" sửa cho khớp nút "Xác nhận";
  - bỏ câu "Buổi xem… xong chưa?", thay bằng "Căn đầu tiên thế nào?";
  - "Dừng ở đây" đổi thành "Ẩn tin này";
  - chữ "Bạn" viết cứng đổi thành `[[You]]`;
  - câu "không còn hiệu lực" (`_stale`) thêm hướng dẫn gõ /my.
  - Đủ 5 ngôn ngữ, bản en làm chuẩn.
- **Mục 5, gộp tin:**
  - đưa tóm tắt vào tin cảm ơn; câu hỏi sao vẫn để riêng;
  - tin hỏi sau buổi xem gộp theo ngày. Phải **đo số tin hiện tại trước** (đếm tin mỗi khách mỗi ngày trong harness) rồi mới đặt ngưỡng.
- **Mục 6, thừa bước:**
  - sau phán quyết thì hiện căn kế tiếp ngay;
  - rút ngắn 3 nhãn tiếng Nga: ≤ 20 ký tự trên hàng hai nút, ≤ 30 ký tự trên hàng một nút. Đo cả các nhãn `kho_a1_btn_*`;
  - thêm dòng "✓ giá trị" ở đầu tin cho các bước ngân sách, phòng, khu vực và deal-check.
- **Khoá `rb:fc:...:y:<seen>` và `rb:dx`, làm cùng nhau trong mục 5:**
  - Tin sau khi đóng nhu cầu còn nút Xong (`rb:dx`). Nếu khoá `rb:fc:y` như G thì ✓ sẽ thay mất nút đó.
  - Phương án đề xuất: `rb:fc:y` thành loại M, giữ lại nút `rb:dx` dưới hàng ✓. Hàm bọc hiện chỉ giữ nút liên kết (url/web_app), nên phải mở rộng cho giữ một callback được chỉ định. Nếu không, `rb:dx` gộp vào tin cảm ơn, rồi khoá `rb:dx` loại M.
  - `rb:fc` đã có chốt `seen` và `already_closed`; test phải giữ hai chốt đó.
- **Ghi vào danh sách sau, chưa làm:** nhãn K riêng theo tiền tố cho 3 khoá K của bot môi giới (`mreq:closeyes`, `vw:del:ok`, `vw:cancelrem:y`). Điều phối đã để ngoài bảng đăng ký.

### Rủi ro đã biết
- **Harness cũ dùng `message_id = 1` cho mọi tin.** Khoá theo (bot, chat_id, message_id), nên test cũ bấm nhiều nút khoá trên các tin khác nhau sẽ đụng cùng một khoá, và nút sau bị báo "đã chọn". Hiện chưa test nào đụng.
  - Khi thêm khoá mới (`rb:fc:y`, `rb:dx`), chạy lại `tests/acceptance/kho_a1`, `kho_public`, `s9b`, `s9one`, `deal30`.
  - Đỏ kiểu "đã chọn" thì sửa harness cho tăng `message_id`, không nới khoá.
- **`rb:dc` (loại A):** bấm Chọn lại rồi trả lời lại đúng đáp án cũ vẫn tính là một lần trả lời. Đây là hành vi chủ ý.
- **11 test cb3 đỏ sẵn trên main 28426a24:**
  - `test_cb3_gate_r4` ×5;
  - `test_cb3_schedule` ×5;
  - `test_cb3_after[expired one]`.
  - So từng tên với main trước khi kết luận có đỏ mới.

### Lệnh test
- **Test của lượt:**
  ```
  python -m pytest tests/acceptance/ux_renter_bot tests/acceptance/btnlock tests/acceptance/kho_a1 tests/acceptance/kho_public tests/acceptance/s9b tests/acceptance/s9one tests/acceptance/cb3 tests/acceptance/deal30 -q
  ```
  Mất khoảng 14 phút; chạy nền. Đợt 1 ra 988 đạt, 11 đỏ cb3.
- **Tầng nhanh:**
  ```
  python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ })
  ```
  Đợt 1 ra 1183 đạt.
- **Trước khi nộp:**
  ```
  python -m pytest tests --ignore=tests/acceptance -n 4
  ```
  Mất khoảng 13 phút. Chỉ được còn 7 đỏ có sẵn:
  - `api_reads`;
  - `pron_check`;
  - `v3_gap` ×2;
  - `v3_qa1` ×2;
  - `webapp_ui_prefix::test_renter_calls_pin_v2`.
- **Đột biến:** dùng monkeypatch qua pytest, không chạy code app ngoài pytest. Mục 5 phải có đột biến: bỏ gộp thì test đếm tin phải đỏ.

# Đợt 2: mục 4–6 (viết 24/11, từ origin/main 1f3cb521)

Đọc mã trên 1f3cb521. Dòng mã ghi theo bản này. Các chỗ đánh **[chờ quyết Dn]** đã gửi về điều phối; test của chỗ đó viết sau khi có quyết định.

## 4. Câu chữ (5 ngôn ngữ, en chuẩn, chỉ sửa `renter/renter_text.py`)
1. **`khostart_intro`** (TX ~2660): câu dặn bấm nút phải nêu đúng nhãn nút gửi trên thẻ xác nhận kho. Thẻ kho dùng `kho_a1_btn_send` khi `kho_attach`, còn lại dùng `btn_post` (FR:227). Test đọc nhãn nút `rb:ok` trên thẻ xác nhận thật, rồi kiểm câu mở có chứa nhãn đó, ở cả 5 ngôn ngữ.
2. **`debrief_ask`** (TX:1016 và các bản dịch): bỏ câu hỏi có/không "…xong chưa?". Bản en mới: `"Your {at} viewing with {broker}: how was this home? One tap per home."`. Bản vi: `"Buổi xem lúc {at} với {broker}: [[you]] thấy căn này thế nào? Mỗi căn một chạm."`. Tin này hiện cho cả căn thứ hai trở đi (`rb:dn`), nên dùng "căn này", không dùng "căn đầu tiên".
   - Không ngôn ngữ nào còn câu hỏi "đã xong chưa" (en "finished", vi "xong chưa", ru "закончил", zh "结束了吗").
3. **`debrief_stop`**: en "Hide this message", vi "Ẩn tin này" (ru/zh/ko dịch theo en). `rb:ds` xoá tin; xoá lỗi (tin quá 48 giờ) thì gỡ bàn phím như hiện nay.
4. **"Bạn" gõ cứng** trong chữ tiếng Việt gửi khách: mọi khoá trong `DEBRIEF_KINDS` và các khoá ở TX:942, 1016, 1019 dùng `[[you]]`/`[[You]]`, không còn từ "bạn"/"Bạn" đứng riêng.
5. **`stale`** (TX:152): thêm câu chỉ đường, en `"This button is no longer active. Type /my to see your requests."`. Cả 5 ngôn ngữ chứa `/my`. Lệnh `/my` phải là lệnh có thật của bot khách; nếu không có thì dùng lệnh xem nhu cầu đang có.

## 5. Gộp tin
1. **Xong (`rb:dx`) gộp tóm tắt vào tin cảm ơn:**
   - Khi lần bấm Xong làm cả nhu cầu xong phần hỏi sau xem (`renter_debrief.finished` đúng), chính tin đó được sửa thành: `debrief_thanks`, xuống dòng, `debrief_done`, rồi các dòng tóm tắt. Bàn phím chỉ có nút web "See more homes" (`debrief_more`).
   - Từ đó không gửi riêng tin `notice:debrief_done` cho nhu cầu đó nữa (chạy outbox sau đó không ra tin tóm tắt).
   - Câu hỏi sao (`broker_review.ASK_KIND`) vẫn là **một tin riêng** như B8 Q6.
   - Các đường không bấm Xong (`auto`, `partial`, `reason` từ web, hết lượt nhắc) vẫn gửi tin tóm tắt riêng như cũ.
   - Xong khi nhu cầu còn buổi xem khác chưa xong: chỉ `debrief_thanks` như cũ.
   - Đột biến: bỏ gộp thì test đếm tin (số tin mới gửi khách sau một lần bấm Xong = 1, là câu hỏi sao) phải đỏ.
2. **`rb:dx` và `rb:fc:...:y` [chờ quyết D3]:** đề xuất để cả hai ở loại B (sửa tại chỗ + chốt DB), không khoá bằng hàm bọc. Đã đo trong `tgkit/choice_lock_ui.py`:
   - Tin đã khoá thì mọi nút trừ Chọn lại chỉ báo thoáng (dòng 86–88), nên `rb:dx` giữ dưới hàng ✓ sẽ không bấm được.
   - Hàng giữ lại lấy từ bàn phím **trước** handler (`original_keyboard_json`, dòng 56–67), không phải bàn phím handler vừa dựng.
   - Vậy muốn giữ `rb:dx` sống thì phải sửa hàm bọc dùng chung của cả hai bot, và chạy lại toàn bộ `btnlock`.
   - Thay vào đó, test hai lần bấm: bấm `rb:dx` hai lần trên cùng tin → một tin tóm tắt cho môi giới, một câu hỏi sao; bấm `rb:fc:y` hai lần → đóng một lần, giữ chốt `seen` và `already_closed`.
3. **Tin hỏi sau buổi xem gộp theo ngày [chờ quyết D1]:**
   - Hiện tại mỗi buổi xem (`viewing_id`) một tin `notice:debrief_ask`, gửi lúc giờ xem + 1 giờ (NT:155–159). Ba buổi cùng ngày thì ba tin.
   - Test viết trước phải **đo số tin hiện tại**: ba buổi cùng ngày, 9:00, 11:00, 15:00, cùng một khách → đếm tin hỏi mỗi khách mỗi ngày. Ghi con số vào đây.
   - Sau khi sửa: tối đa một tin hỏi mỗi khách mỗi ngày (giờ VN). Nút "Căn tiếp ›" đi hết căn của mọi buổi trong ngày đã quá giờ xem + 1 giờ.

## 6. Thừa bước
1. **Sau phán quyết hiện căn kế ngay [chờ quyết D2]:**
   - Ưng (`l`) hoặc Không ưng (`d`) ở căn chưa phải căn cuối: chính tin đó sửa thành câu hỏi của căn kế (giống `rb:dn` hiện nay). Đầu tin có một dòng `✓ <tên căn vừa rồi>: <phán quyết>`. Thêm một nút "Add details" (`rb:do:<tail>:<home_key>`, tên test chốt) mở màn thẻ tuỳ chọn của căn vừa rồi; màn đó vẫn có nút "Căn tiếp ›".
   - Căn cuối: giữ màn tuỳ chọn hiện tại (thẻ + Ghi chú + Xong).
   - `m` (có thể chốt) vẫn sang hỏi tiến độ (`fp`); `n` (không xem được) vẫn hỏi lý do (`dr`).
   - Đếm chạm cho một buổi 3 căn, khách chỉ chọn phán quyết: hiện 6 chạm (3 phán quyết + 2 Căn tiếp + 1 Xong). Sau khi sửa: 4 chạm (3 phán quyết + 1 Xong).
2. **Nhãn nút ngắn:** hàng hai nút ≤ 20 ký tự, hàng một nút ≤ 30 ký tự, đếm bằng `len()` sau khi điền tham số, ở cả 5 ngôn ngữ. Test đo các khoá sau theo hàng thật của chúng:
   - `debrief_verdict_*` (hàng 2);
   - `followup_*` của nút (hàng 1);
   - `khostart_btn_*` (hàng 1);
   - `kho_a1_btn_phone|zalo|whatsapp` (hàng 3, ≤ 20);
   - `kho_a1_btn_send` (hàng 1).
   - `kho_a1_btn_telegram` có `{handle}` của khách, không đo.
   - Đã thấy vượt: ru `Не удалось посмотреть` 21/20, ru `Внесён залог / подписан договор` 31/30, ru `Закрыть старый запрос и создать новый` 37/30. **en cũng vượt:** `Close the old request and create a new one` 42/30, `Add this home to my open request` 32/30, `Add this home to the old request` 32/30. Đề xuất en: "Close old, start new", "Add to my open request", "Add to the old request" [chờ quyết D4].
3. **Dòng "✓ giá trị" đầu tin:**
   - Chọn ngân sách (`rb:bud`), xong phòng (`rb:bed:…:done`), xong khu vực (`rb:area:…:done`): tin câu hỏi kế bắt đầu bằng `✓ <giá trị vừa chọn>` (nhãn của chính nút đã bấm, nhiều lựa chọn thì nối bằng ", "), rồi một dòng trống.
   - Deal-check (`rb:dc`): tin thành `✓ <nhãn đáp án>` + dòng trống + `deal_check_thanks`. Khoá A vẫn chạy như đợt 1: Chọn lại dựng lại câu hỏi gốc, không còn dòng ✓.

## Quyết định (Khanh 25/11, D3 do điều phối duyệt) — thay các nhãn [chờ quyết] ở trên
- **D1 = A:**
  - gửi một tin hỏi lúc buổi xem ĐẦU trong ngày + 1 giờ;
  - "Căn tiếp ›" đi qua các căn của mọi buổi trong ngày đã quá giờ xem + 1 giờ;
  - buổi sau chưa tới giờ thì không gửi tin mới;
  - buổi sau tới giờ (+1 giờ) mà khách chưa trả lời tin cũ thì gửi lại tin cũ đúng một lần.
  - Kết quả: tối đa một tin hỏi mỗi khách mỗi ngày, cộng tối đa một lần gửi lại.
- **D2:** làm đúng 6.1. Đầu tin có dòng `✓ <căn>: <phán quyết>`, nút "Add details" (`rb:do:<tail>:<home_key>`). Căn cuối giữ thẻ + Ghi chú + Xong.
- **D3:**
  - `rb:dx` và `rb:fc:...:y` ở loại B, KHÔNG sửa `tgkit/choice_lock_ui.py`.
  - Bắt buộc có test bấm hai lần cho cả hai nút: một tóm tắt cho môi giới, một câu hỏi sao, đóng nhu cầu một lần.
- **D4:** duyệt các nhãn rút ngắn.
  - en: "Close old, start new", "Add to my open request", "Add to the old request".
  - vi: `khostart_btn_attach` = "Gắn vào yêu cầu đang mở".
  - ru: 3 nhãn rút ngắn theo giới hạn ở 6.2.

## 5.4 Không ưng căn nào (D5, Khanh chốt 25/11)
- **Khi nào:** chỉ đếm các căn có phán quyết. Bỏ qua `not_viewed`. Cần ≥ 1 căn `disliked`, và không có căn `liked` hay `may_close` nào. Đủ điều kiện thì thay phần tóm tắt + nút bằng câu riêng. Có dù một căn `liked`/`may_close` thì giữ tin cũ.
- **Áp cho cả hai đường:**
  - tin cảm ơn đã gộp ở 5.1 (bấm Xong);
  - tin `notice:debrief_done` tự gửi (đường auto/partial/hết lượt nhắc).
- **Trạng thái vòng đọc lúc DỰNG tin,** bằng `lead_priority.can_request_more(uid, rid, now)`:
  - **ok (vòng đầy, còn môi giới):**
    - câu en `"You didn't like any of these homes. Shall we look for more?"`;
    - 3 nút: "Find more" (`rb:mo:<tail>`, tên test chốt; không dùng `rb:fm…` vì trùng tiền tố với `rb:fm` theo dõi), "Edit request" (nút web `/request/<rid>` ui v2, cùng đường nút ở FR:247), "Stop" (`rb:ds:<tail>`).
  - **not_full / no_broker / khác:**
    - câu en `"Your request is still open; we'll tell you as soon as a new home comes in. For more homes, widen your criteria."`;
    - 2 nút: "Edit request" (web), "Stop" (`rb:ds:<tail>`).
- **Bấm "Find more":** gọi đúng `rules.request_more`, khoá loại G.
  - ok: tin còn `[✓ 5 more agents invited]` (vi "✓ Đã mời thêm 5 môi giới"), bấm lại không mời nữa.
  - not_full / no_broker (trạng thái đổi giữa chừng): sửa tin thành câu "vẫn mở" kèm 2 nút, không báo lỗi, không khoá (handler không trả True).
- Không tạo nhu cầu mới, không đóng nhu cầu cũ. Môi giới đã gửi căn không được mời lại: luật có sẵn trong `_has_remaining_broker`, test kiểm.
- Chữ mới: 5 ngôn ngữ, en chuẩn, nhãn theo giới hạn 6.2. vi dùng `[[you]]`.
- **Không làm ở lượt này:** đổi luật phân phối để mời môi giới có căn gần hợp (điều phối ghi việc sau).
