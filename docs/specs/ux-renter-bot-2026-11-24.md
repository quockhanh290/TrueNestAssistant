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
