# Bộ chọn ngày/giờ tự vẽ — v3 môi giới (Khanh duyệt mẫu 23/11/2026)

Mẫu duyệt: `ui/mock-v3-picker-2026-11-23/` (4 màn × sáng/tối, 390×844; PNG không vào git). Test đỏ: `tests/test_v3_picker.py`.
Nền code: nhánh `codex/picker` commit 63bda12c (`.v3-dtp`, `U3.nativeDateTime`). Khanh BÁC dải 7 ngày và lưới giờ 30 phút.

## 1. Quyết định
- Bỏ bộ chọn gốc của điện thoại. Chạm ô → bottom sheet tự vẽ. **Một** thành phần dùng chung cho mọi ô ngày/giờ v3.
- Ô đóng giữ nguyên dáng `.v3-dtp` (cao 44px, icon trái, "Thứ 4, 25/11", mũi tên phải). Khi sheet mở ô có viền `--b-primary`.
- Sheet lịch: tiêu đề "Tháng 11/2026" + hai nút tháng trước/sau; hàng T2…CN; lưới ngày ô cao 46px, số phông Space Grotesk; ngày chọn = vòng tròn `--b-primary` chữ `--b-on-primary`; hôm nay = chấm nhỏ dưới số; ngày bị khoá mờ (opacity .4, không chạm được). Gợi ý một dòng dưới lưới nêu lý do khoá. Góc phải trên có nút ✕ (`[data-pk-close]`, cùng việc với chạm ngoài/BackButton). Chân sheet: nút phụ "Hôm nay" (nhảy tới hôm nay, chỉ hiện khi hôm nay trong khoảng cho phép) + nút chính "Chọn Thứ 4, 25/11".
- Sheet giờ: hai cột cuộn có điểm dừng (scroll-snap) **Giờ 00–23** và **Phút 00,05,…,55**, dải nổi ở giữa, số Space Grotesk. Chân sheet: "Đóng" + nút chính "Chọn 14:30". Nhãn "giờ Việt Nam". Giá trị hiện có không chia hết 5 phút vẫn hiện được (chèn thêm vào cột phút, chọn sẵn).
- Màu chỉ qua token; không hex; bốn bộ màu × sáng/tối tự theo `tokens.css`. Phông Be Vietnam Pro / Space Grotesk tự lưu.

## 2. Luật từng ô (đo từ code 23/11)
| Ô (route) | name | min | max | Trống? | Gửi API |
|---|---|---|---|---|---|
| Đặt lịch xem `/viewings/new` | `date` | hôm nay (giờ VN) | +1 năm (máy chủ `too_far`) | không (bắt buộc) | `YYYY-MM-DD` |
| Đặt lịch xem — giờ | `time` | — | — | không | `HH:MM` |
| Đổi giờ xem (sheet trong `/viewings`) `#rs-d` / `#rs-t` | | hôm nay | +1 năm | không (báo "Chọn ngày và giờ.") | `YYYY-MM-DD`, `HH:MM` |
| Ngày chốt deal `/deals/new` `closed_date` | | không | **hôm nay** (máy chủ `closed_at too_far` nếu ngày VN > hôm nay) | có | `YYYY-MM-DD` |
| Sửa deal `/deals/:id` `#edit-closed-date` | | không | **hôm nay — hiện chưa có `max`, phải thêm** | có | `YYYY-MM-DD` |
| Vào ở từ (`/listings/new`, sửa căn) `available_from` | | không | +2 năm (máy chủ `too_far`) | không (bắt buộc) | `YYYY-MM-DD` (cắt `slice(0,10)`) |
| Ngày dọn vào (`/clients/new`, sửa khách) `move_in_date` | | không | +2 năm | có | `YYYY-MM-DD` |
| Giờ yên lặng "Từ"/"Đến" (`/profile/notifications`) `data-quiet-time=start|end` | | — | — | không (mặc định 22:00 / 07:00) | `HH:MM` (đúng regex `_HHMM`) |

Quy tắc chung: thành phần đọc `min`/`max`/`value` từ **thuộc tính của input** (chuỗi `YYYY-MM-DD`), không hard-code theo ô. Hôm nay tính theo giờ Việt Nam (UTC+7, `UI.dayKey`), không theo giờ máy. Nếu `value` rỗng thì mở ở tháng của hôm nay với **hôm nay chọn sẵn và nút OK bật** (sửa 23/11 theo phán quyết: bớt một chạm; ô giờ rỗng mở ở 09:00). Nếu hôm nay nằm ngoài khoảng cho phép thì không chọn sẵn và nút OK tắt. Nếu `value` ngoài khoảng cho phép (ví dụ lịch cũ) thì không chọn sẵn.
`max` mặc định khi ô có `min` mà không có `max`: không đặt (nhưng ô Đặt lịch/Đổi giờ truyền `max` +1 năm; Vào ở từ/Ngày dọn vào +2 năm — phải truyền từ nơi gọi, thành phần không tự đoán).
Khoá: tháng trước/sau tắt (disabled) khi toàn bộ tháng đó ngoài khoảng.

## 3. Hợp đồng DOM/hành vi (test bám vào đây)
- `U3.nativeDateTime(root)` vẫn là điểm vào (cùng tên, mọi nơi gọi giữ nguyên). Input được giữ trong `.v3-dtp`, **đổi `type` thành `text`**, thêm `readonly` và `inputmode="none"`; `name`, `id`, `min`, `max`, `value` (định dạng cũ `YYYY-MM-DD` / `HH:MM`) và các sự kiện `input`/`change` giữ nguyên để form/API đọc như cũ. Loại gốc ghi vào `data-pk-type="date|time"`.
- Chạm `.v3-dtp` (cả ô) mở `.v3-pk[data-pk="date"|"time"]` gồm `.v3-pk__scrim` + `.v3-pk__sheet` ghim đáy theo `viewportStableHeight`, chừa safe-area đáy. Không focus input nào, không bật bàn phím.
- Lịch: `[data-pk-month="YYYY-MM"]`, `[data-pk-prev]`, `[data-pk-next]`, ô ngày `button[data-pk-day="YYYY-MM-DD"]` (khoá = `disabled` + `aria-disabled="true"`; hôm nay có `data-pk-today`; ngày chọn `aria-pressed="true"`), `[data-pk-today-btn]`, `[data-pk-ok]`, `[data-pk-close]`.
- Giờ: `[data-pk-hour="HH"]`, `[data-pk-min="MM"]`, `[data-pk-ok]`, `[data-pk-close]`.
- Bấm `[data-pk-ok]`: ghi `input.value`, bắn `input` + `change`, cập nhật `.v3-dtp__value`, đóng sheet. Đóng bằng chạm ngoài (scrim), nút Đóng hoặc **BackButton** thì **không đổi giá trị**.
- BackButton: mở sheet thì `BackButton.show()` + đăng ký xử lý đóng sheet ở **đầu ngăn xếp** (đóng sheet trước, không rời trang); đóng sheet thì gỡ xử lý, trả BackButton về trạng thái trước. Qua lớp bọc nền tảng, không đọc `window.Telegram` trong `ui3.js`.
- Rung: mọi lần chạm đổi lựa chọn (chọn ngày, chuyển tháng, cuộn qua giá trị giờ/phút) gọi bộ rung chung (`selectionChanged`); bấm OK `impactOccurred`. Ngoài Telegram không làm gì.
- Hoàn thiện: ô trong form có `data-dirty` thì "đóng app sẽ hỏi lại" vẫn bắt được vì `input` được bắn như cũ. Chọn ngày/giờ không tự gửi form.
- Bốn trạng thái không đổi (đang tải/rỗng/lỗi/401 là của trang, không của sheet). Sheet không gọi `fetch`.
- Nút đáy trang bị che bởi scrim khi sheet mở (sheet nằm trên `--z-sheet`); khi sheet đóng nút đáy trở lại. Sheet tự có nút OK riêng — **ngoại lệ có chủ ý** cho luật "nút đáy tự vẽ" vì đây là sheet của một ô, không phải hành động chính của trang (Khanh duyệt mẫu).

## 4. Việc ngoài thành phần (cho Codex)
1. `max=hôm nay` cho `#edit-closed-date` (hiện thiếu). 2. Truyền `max` +1 năm cho Đặt lịch/Đổi giờ, +2 năm cho `available_from`/`move_in_date`. 3. Xoá CSS native-picker cũ (`::-webkit-calendar-picker-indicator`, input trong suốt phủ ô). 4. Chạy lại cổng: không hex ngoài `tokens.css`, không `window.Telegram`/`fetch` ngoài lớp bọc/`api.js`.
5. Chụp 390px sáng/tối, đặt cạnh mẫu duyệt. Khanh thử máy thật (mục C CLAUDE.md): cuộn cột giờ bằng ngón cái, `inputmode=none` không bật bàn phím trên iOS/Android.

## 4b. Sửa 23/11 sau khi code
- Test cũ `test_p6_date_time_native_icon_hidden` đảo nghĩa: v3.css không còn luật `::-webkit-calendar-picker-indicator` (input là type=text). Fixture ca "đọc min/max từ input bất kỳ" đặt ô giả ở đầu trang (cuối trang bị actionbar cố định che).

## 5. Phạm vi test (`tests/test_v3_picker.py`, Chromium thật, 15 ca)
Ô đóng chặn picker gốc; mở/chọn/đóng không bàn phím sáng+tối; giờ `HH:MM`, cột giờ 24, phút bước 5; đóng bằng scrim/BackButton/Đóng không đổi giá trị; sheet ghim đáy + phông; luật khoá từng ô (hẹn xem, ngày chốt, dọn vào, giờ yên lặng); thành phần đọc `min`/`max` từ input bất kỳ (phủ Đổi giờ và Sửa deal); không hex trong CSS `.v3-pk`. **Chưa phủ** (cần dữ liệu seed): `/viewings` Đổi giờ và `/deals/:id` — phủ gián tiếp qua ca "đọc min/max từ input bất kỳ"; `available_from` — thử tay khi nghiệm thu. Test chạy được từ nền 63bda12c (cần `.v3-dtp`); trên main chưa có `.v3-dtp` nên đỏ từ ô đầu.
