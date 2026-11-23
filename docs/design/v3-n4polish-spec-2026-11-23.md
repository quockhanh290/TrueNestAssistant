# N4 polish: form F4–F8 khớp mẫu v3 (23/11/2026)

Nguồn: `v3-n4-spec-2026-11-23.md` (mục F4–F8, "Chỗ lệch", "QUYẾT ĐỊNH CỦA KHANH"), mẫu `ui/mock-v3-broker-2026-11-23/16..20`,
ảnh code hiện tại `code-n4a/16..20-*-s.png`. Test đỏ: `tests/test_v3_n4polish.py` (Chromium thật qua playwright, server thật,
Telegram giả, khung 390×844, bộ màu `cl` sáng). Mọi màu/bóng/bo góc so bằng `getComputedStyle` với giá trị token đã giải
(phần tử đo đặt `var(--token)`), nên đúng cho cả 4 bộ màu và chế độ tối.

## Phạm vi và bất biến
- Chỉ sửa `webapp/static/v3/v3.css` (CSS) và bọc DOM trong `v3/forms3.js`, `v3/pages-forms-client.js`, `v3/pages-forms-more.js`,
  `v3/ui3.js`. Không sửa `v2/`, `server.py`, `api2.js`.
- **Không đổi hành vi:** thân gửi API, validate, 409, dirty, nút đáy. Giữ `tests/test_v3_n4a.py` + `test_v3_n4b.py` xanh.
- Khanh đã chốt (không làm ở đợt này): giữ trường dữ liệu v2; không thêm nút Huỷ; không lưới giờ F6; không phí 30% F7.
- Không mã hex ngoài `tokens.css`.

## Hợp đồng (mỗi mục một câu đo được)
**P1 Tiêu đề nhóm trong thẻ.** Mỗi thẻ `.tn-fg` của form (trừ thẻ "Dán tin khách") có phần tử con ĐẦU TIÊN `.v3-fg__t`
chứa tên nhóm (giữ tên nhóm v2), `font-weight ≥ 600`, `font-size ≤ 15px`, nằm trong hộp thẻ; trong `[data-body]` không còn
`.tn-sec` nào hiện ngoài `.tn-fg`/`.tn-card` (kể cả "Ghi chú" ở chân F5).
Hiện tại: tiêu đề `.tn-sec` 16px/600 nằm ngoài thẻ ở cả 5 form.

**P2 Ô nhập.** Mọi ô hiện (`.tn-fr input`, `select`, `textarea`; ô tiền tính hộp `.tn-money-unit`) có nền = `--b-surface-2`,
bo góc = `--r-field` (12px); nhãn `.tn-fr__lb` nằm trên ô; hàng `.tn-fr` không còn kẻ phân cách (`::before` không viền,
không `border-top`). Hiện tại: nền trong suốt, bo 0px, kẻ 1px giữa các hàng.

**P3 Dấu * bắt buộc.** Không còn chữ "bắt buộc" / "không bắt buộc" (nút văn bản đứng riêng) trong form. Mỗi trường bắt buộc
có `<span class="v3-req">*</span>` trong `.tn-fr__lb`, màu = `--b-urgent`; số `.v3-req` = số trường bắt buộc:
F4 `name`; F5 `name`; F6 `date`, `time`; F7 `commission_amount`; F8 `name`, `phone`.
(Câu "Chưa chọn căn nào (không bắt buộc)" của F6 là câu trong dòng, không thuộc luật này.)

**P4 Hậu tố tiền.** Mỗi `input[data-money]` nằm trong hộp `.tn-money-unit` có `.v3-unit` cố định ở nửa phải, trong hộp:
"đ/tháng" cho `budget_min`, `budget_max` (F4/F5); "đ" cho `commission_amount` (F7, vì giữ hoa hồng v2, không phải tiền tháng).
Nhãn bỏ "(đồng/tháng)" / "(đồng)". **Chip tr/k GIỮ** (Khanh 2/11, MONEY2 mục 11): `[data-money-unit=tr|k]` mang lớp `v3-chip`,
nền = nền chip chưa chọn (`--b-surface-2`), nằm NGOÀI hộp ô (không giao hộp). Gõ tắt `14tr` vẫn ra `14.000.000` (test bất biến).

**P5 Chip chọn một kiểu.** Mọi chip chọn của F4–F8 (`.seg button[data-v]`, và `[data-none]` "Không gắn căn" của F7) mang
lớp `v3-chip`; đang chọn (`aria-pressed="true"`) nền `--b-primary` + chữ `--b-on-primary`; chưa chọn nền `--b-surface-2`.
Nút hành động "+ Chọn căn" (`[data-pick]`) KHÔNG phải chip, giữ nút mềm. Hiện tại: chip v2 `.seg` chọn = nền nhạt chữ cam,
riêng "Không gắn căn" nền đặc: hai kiểu trong cùng F7.

**P6 Nhẹ.**
- Thẻ `.tn-fg` có `box-shadow` = `--b-shadow`. Khoảng cách giữa hai thẻ liền nhau **12–16px** (mẫu đo 14px ở ảnh 390px).
  Trước: xem bảng số đo dưới.
- Placeholder ngắn: không mở đầu "Ví dụ", ≤ 24 ký tự. Đề xuất: `name` "Tên gọi", `client_name` "Tên khách", `budget_*` để trống
  (đã có hậu tố) hoặc "15tr", `commission_amount` "14tr", `pets` "1 mèo / không nuôi", `lease_months` "12",
  `requirements_raw` "Gần biển, chỗ đậu ô tô", ô dán "Dán tin của khách", `phone/zalo` "0905 123 456", `facebook` "facebook.com/ten".
- Ô ngày/giờ: icon lịch/đồng hồ gốc của trình duyệt ẩn mà vẫn chạm cả ô mở lịch: v3.css có luật
  `.v3-form ...::-webkit-calendar-picker-indicator{position:absolute;inset:0;opacity:0;...}` (test đọc v3.css bằng regex vì
  Chromium không trả computed style cho giả phần tử này).
- F5 bỏ dòng xám lặp tên khách trên thẻ đầu (`sub: c.name` trong load: tên đã có trong ô Tên khách; mẫu 17 không có).
- "← Trang trước" và tiêu đề to đầu trang trong ảnh code chỉ vẽ NGOÀI Telegram (router v2 `paintFallback` khi không có
  BackButton gốc). Trong Telegram không có, không đổi ở đợt này.

## Số đo trước (code 0e9b1673, Chromium 390px, bộ `cl` sáng)
| Mục | Trước | Sau (hợp đồng) |
|---|---|---|
| Tiêu đề nhóm | `.tn-sec` ngoài thẻ: F4 3, F5 5, F6 4, F7 4, F8 2 | 0, `.v3-fg__t` trong thẻ |
| Nền / bo ô | `rgba(0,0,0,0)` / 0px | `--b-surface-2` / 12px |
| Chữ bắt buộc | F4 12, F5 12, F6 5, F7 4, F8 4 lần | 0; `*` = số trường bắt buộc |
| Hậu tố tiền | không có | `đ/tháng` (F4/F5), `đ` (F7) |
| Chip `.v3-chip` | 0 | mọi chip chọn |
| Bóng thẻ | `none` | `--b-shadow` |
| Khoảng cách thẻ (đáy thẻ trên → đỉnh thẻ dưới) | 50px ở cả 5 form (gồm tiêu đề ngoài thẻ 16px + lề 20/8) | 12–16px (mẫu 14px) |
| Placeholder "Ví dụ…" / > 24 ký tự | F4 6 + 1 dài (ô dán), F5 6, F6 1, F7 2, F8 3 | 0 |

## Test (`tests/test_v3_n4polish.py`, 35 test: 34 đỏ, 1 xanh bất biến)
`test_p1_group_title_inside_card[F4..F8]`, `test_p2_field_box_token_no_divider[F4..F8]`, `test_p3_required_star_only[F4..F8]`,
`test_p4_money_suffix_inside_field[F4,F5,F7]`, `test_p4_money_shorthand_still_works[F4]` (xanh, bất biến),
`test_p5_select_chips_one_style[F4,F5,F7,F8]`, `test_p6_card_shadow_and_gap[F4..F8]`, `test_p6_short_placeholders[F4..F8]`,
`test_p6_date_time_native_icon_hidden`, `test_p6_f5_no_duplicate_name_line`.
Cổng nộp: tệp này xanh + `test_v3_n4a.py` + `test_v3_n4b.py` xanh + ảnh 390px sáng/tối 5 form đặt cạnh mẫu 16–20.

## Cần Khanh
1. **Gom nhóm F4/F5:** mẫu gộp "Liên hệ và ngân sách" (tên, liên lạc, ngân sách tối đa) rồi "Nhu cầu"; v2 để ngân sách trong
   "Nhu cầu". Đổi nhóm không đổi dữ liệu gửi. Hợp đồng hiện giữ tên/nhóm v2; Khanh muốn theo mẫu thì thêm vào đợt này.
2. **Màu dấu *:** dùng `--b-urgent` (đỏ trạng thái, giữ đỏ ở cả 4 bộ) hay `--b-primary` (mẫu `cl` nhìn giống màu nút; nhưng bộ
   `clm` nút màu mực đen). Hợp đồng chọn `--b-urgent`.
3. **F8 dòng "Tên, số điện thoại và Zalo hiện trên trang chia sẻ cho khách."** đầu form: mẫu 20 không có dòng này, có gợi ý
   dưới ô SĐT "Hiện cho khách khi họ chốt lịch xem". Bỏ, giữ, hay chuyển thành gợi ý dưới ô SĐT? Chưa test.
4. **Chỗ đặt chip tr/k:** hợp đồng chỉ ghim "ngoài hộp ô, không che hậu tố". Cùng hàng bên phải ô hay hàng dưới ô?
5. **F6/F7 gợi ý "Bấm vào ô để chọn ngày (ngày/tháng/năm)"** dưới ô ngày: mẫu không có. Đợt này giữ (không test).
