# Họ T (Hôm nay, bản tin, nhắc việc, đồng hồ giả) và họ P (cài đặt, gói, đợt thử)

Mã: `scripts/e2e/scenarios/t.py` (T1–T9), `p.py` (P1–P7). Mỗi mã là một hàm riêng, có `RUNNERS` và `run_one(sim, code)` như `s.py`.
Nhãn bằng chứng: đã xác minh (đã chạy, đọc mã có đường dẫn) / thiếu bằng chứng / chưa kiểm.

## Luật chung

- Đồng hồ giả: `sim.clock.current` gán thẳng; bắt đầu 2026-10-26 00:00 (+07). Bộ gửi thật là `feat_reminders.reminder_tick` (5 phút/lần, `feat_reminders.py`), hộp thư là `feat_match.process_outbox_notifications`.
- Ngày "sạch": `age_rows` lùi mọi mốc giờ của môi giới 1 ngày, để dữ liệu seed là việc cũ, không phải sự kiện mới.
- Phép kiểm chỉ đọc hộp thư của bot giả (`sim.bot.outbox`), sổ `reminder_log` và API thật qua máy chủ thật. Không mạng thật.
- Căn thiếu kế hoạch: `gap(...)` gom lại, cuối hàm `finish` ném "THIẾU SẢN PHẨM: ..." (sau khi mọi phép kiểm cứng đã qua).

## Cần chủ dự án quyết (kế hoạch mơ hồ)

1. MG-P trong kế hoạch §1: hiểu là "Free, đợt thử bật". P4/P5 dùng cách hiểu này.
2. Nhắc lịch xem trước giờ có được gửi lúc yên lặng không (T5)? Mã hiện gửi, không qua `in_quiet_hours`.
3. Bản tin tối 21:00–22:30 có được nằm trong giờ yên lặng không? Mã định nghĩa yên lặng là trước 8 giờ hoặc từ 21 giờ nhưng hàm đó không được dùng.
4. Tắt rồi bật lại công tắc: tin đã bị bỏ qua lúc tắt có phát bù không (T4)? Hiện mất vĩnh viễn (dòng `skipped_pref` chặn cửa sổ).
5. Tin kết thúc đợt thử: gửi cho mọi môi giới hay chỉ người đã dùng trong đợt (P5)? Hiện chỉ người đã dùng.
6. "anh/chị" còn sót trong chuỗi lỗi của `ui2.js` có tính cho T9/P1 không? Hai mã chỉ đo tin bot.

## Họ T

| Mã | Trạng thái dựng | Hành động | Phép kiểm |
|---|---|---|---|
| T1 | Ngày không sự kiện mới | Tick 07:30 → 22:00 | Chỉ 1 tin, loại morning, ra ở lần tick đầu sau 08:00; có "3 căn thiếu thông tin"; ≤ 6 nút; sổ có đúng 1 `morning_brief`. Đo: 3 dòng, 3 nút. |
| T2 | Ngày bận: lịch xem 15:00, khách đặt lịch từ trang /s/, căn mới khớp khách, khách im 6 ngày | Tick 5 phút cả ngày | Mỗi loại morning/pre/feedback đúng 1 lần, đúng cửa sổ (pre 13:55–14:50, hỏi kết quả ~17:00); sổ 2 dòng cho lịch xem. Thiếu sản phẩm: không có tin "căn mới khớp"; Khách Thử 05 lặp ở 3 tin; 6 tin/ngày > 3. |
| T3 | 7 ngày liên tục, mỗi ngày 1 lịch xem + 1 khách mới | MG làm một nửa (Xong/Để mai/Đã xem) | 7 morning + 7 pre + 7 feedback; sổ khớp hộp thư (không tính dòng việc tồn); việc tồn ghi trong tin sáng. Đo: 35 tin/tuần, 5/ngày, việc lặp dài nhất 2 tin. Thiếu: ≤ 3/ngày, ~20/tuần. |
| T4 | Từng công tắc tắt rồi bật: viewing, digest, followup, booking, trial, quality | Tắt bằng nút của tin hoặc mini app, bật lại bằng mini app | Mỗi công tắc: tắt → 0 tin loại đó; bật → tin trở lại. Thiếu: 4 nhắc bị `skipped_pref` vĩnh viễn. Chưa phủ: `notify_match` (cần liên môi giới, thuộc họ X). |
| T5 | Lịch 06:45 và 19:00 hôm trước | Tick suốt đêm | Không bản tin/feedback/tồn trong 22:35–07:55; đúng 1 tin sáng. Thiếu: pre gửi lúc 06:05; tin tối gửi 21:05; sáng ra 2 tin rời. |
| T6 | Lịch xem 11:00, căn cũ 20 ngày, khách gấp | `/menu` và `GET /api/today` | Bot = app cả 3 dòng cùng thứ tự (lịch xem → tin cũ → thiếu thông tin); bản tin sáng có 3 dòng đầu y hệt; sau khi xong lịch, khách gấp lên dòng 3. |
| T7 | Bot "dừng" 07:30–09:30, lịch 09:10 và 09:50 | Chạy lại 09:30 | Trước đó 0 tin; 09:30 ra tin sáng + nhắc 09:50 một lần; lịch 09:10 đã qua không nhắc bù. |
| T8 | MG 31 ngày không dùng và MG 28 ngày (cùng hệ thống) | Tick 2 ngày | MG 31 ngày: 0 tin; MG 28 ngày vẫn nhận tin sáng; việc tồn còn đó. |
| T9 | MG xưng chị, tuần như T3 + khách đặt lịch + `/thongbao` | Thu mọi tin tự gửi và trả lời nút | Đủ 6 loại tin; ≥ 8 tin có "chị"; 0 chữ "anh" làm xưng hô. |

## Họ P

| Mã | Dựng | Hành động | Phép kiểm |
|---|---|---|---|
| P1 | MG xưng anh | Mini app đổi chị; xưng hô lạ | Lạ bị 400 giữ anh; `/profile` trả chị; `/thongbao` và tin sáng hôm sau gọi chị, không còn chữ anh. |
| P2 | Căn có số | `PUT /api/post-settings` show_phone=false, một lần | API/GET/DB lưu; giá trị lạ 400; bài mới và bài tạo lại không còn số; bật lại thì số trở lại. |
| P3 | MG Free, MG Free khác, admin | Yêu cầu Pro bằng mini app, yêu cầu bằng bot, `/approve` | 402 → pending → 409 lần hai → admin nhận 1 tin có lệnh duyệt → sau duyệt đúng 1 tin; thăm dò Pro mở ngay; người chưa duyệt vẫn Free. |
| P4 | Free + Pro + admin | Bật đợt thử bằng bot, rồi tắt/bật bằng web | Người thường bị từ chối cả hai đường; chụp trạng thái (tầng hiển thị, mở khoá, phí sàn) giống hệt hai cách; mỗi lần bật là đợt mới; tin deal không in số phí. |
| P5 | Đợt thử bật; Free + Pro đã dùng, Free chưa dùng | Tắt bằng nút xác nhận hai bước | Chỉ hỏi trước; sau tắt Free và Pro đã dùng nhận đúng 1 tin; tắt lần hai không thêm tin. Thiếu: người chưa dùng không được báo. |
| P6 | Pro hạn 1 ngày | Đồng hồ 06:59 và 07:01 hôm sau | 06:59 vẫn mở; 07:01 bị 402; hạn không bị ghi đè; khách và căn còn nguyên; `/premium` đánh dấu Free. Thiếu: không có tin báo hết hạn. |
| P7 | Không cần DB | `platform.js` chạy trong node với Telegram 6.9/7.0/trình duyệt | 6.9 và thiếu nút: trả false; 7.0: hiện 1 lần; dòng Cài đặt nằm cố định ở trang chính. Thiếu: chú thích nói "dẫn tới Hồ sơ", router đưa tới Cài đặt. |

## Dòng cần thêm vào `runner.py` (chưa sửa)

- `from scripts.e2e.scenarios import c,e,l,o,p,r,s,t,v`
- `lanes += [(f"T{i}", t.run_one) for i in range(1,10)] + [(f"P{i}", p.run_one) for i in range(1,8)]`
- Chuỗi `"OLCSE RV"` ở dòng gọi `fn(sim, code)` phải thêm `T` và `P`.
### Harness r3 — quy tắc đếm T2/T3

Hạn mức “tin định kỳ” của T2 và T3 dùng chung `scripts/e2e/scenario_support.py:40-43`. Chỉ `morning`, `midday`, `evening` được tính; `pre`, `feedback` và `booking` là nhắc/event riêng. T2 vẫn ghi riêng số `booking` và `listing_match`; T3 tính `per_day`, `total` và chuỗi lặp trên cùng tập digest định kỳ.

T2 trace cũng phải ghi `kind` từ POST và từ `write_core.submit_listing`, giá trị thật của `find_potential_duplicates`, rồi đi qua POST `duplicate_action="new"` nếu gặp `possible_duplicate` trước khi poll outbox (`scripts/e2e/scenarios/t.py:223-270`).
## SIMFIX overrides (26/10/2026)

- T3: giới hạn là tối đa 3 lần nhắc rồi gộp; kiểm chuỗi lặp dùng `<= 3`, không dùng trần 2 hay suy ra trần khác.
