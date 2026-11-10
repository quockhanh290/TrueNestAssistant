# BANDHOUR — môi giới chọn giờ trong buổi khách đã chọn (đặc tả, Opus vòng 0, 10/11/2026)

Quyết định chủ dự án 10/11/2026: khách đặt lịch trên /s/ chọn ngày + buổi (sáng / chiều / tối,
`db/viewing_bands.py` BANDS); MÔI GIỚI chọn giờ trong buổi. Nguồn lỗi: `.coord/e2egap/spec.md` mục 9.2
(repo chính).

Test chấp nhận: `tests/acceptance/bandhour/test_bandhour.py` (R21: Codex không sửa). Dùng bộ khung
`tests/acceptance/groupb/gb_harness.py` (bot.on_callback thật, server thật, trang mini app chạy node).
Đo trên main 35c8855: 17 ca, 12 xfail strict ("BANDHOUR pre-code"), 5 xanh (ca đối chứng hành vi cũ).

## Hiện trạng (đã đọc code)
- `db/share.py:252-265` `pending_viewing_time(preferred_date)`: 10:00 của ngày chọn (hôm nay đã qua
  10:00 thì giờ tròn kế tiếp). `booking_pending_viewing` (`db/share.py:268-300`) không nhận buổi.
- `share_bookings` có `preferred_band`, `preferred_from` (`db/core.py:1129-1133`) nhưng KHÔNG có cột
  nối sang `viewings`, và `viewings` không có cột buổi → hiện không cách nào biết lịch chờ thuộc buổi nào.
- Tin báo MG `feat_notify.notify_new_booking` (`feat_notify.py:195-246`): nút `✅ Xác nhận`
  (`vw:cf:<vid>`), `🕙 Đổi giờ` (`vw:rs:<vid>`), `🚫 Từ chối` (`vw:dc:<vid>`), `👀 Xem chi tiết`.
  Định tuyến `bot.py:1525-1529` → `feat_viewings._vw_card_action` (`feat_viewings.py:586-607`).
- `write_core.confirm_viewing` (`write_core.py:467-487`): pending → scheduled, giữ nguyên giờ.
- API `POST /api/viewing/{id}/confirm` (`webapp/server.py:515`, `webapp/api_clients_deals.py:644`) không
  đọc thân. Mini app: thẻ lịch chờ `webapp/static/v2/pages-lists.js:270` nút Xác nhận/Đổi giờ/Từ chối,
  `:371` gọi `API.confirmViewing(v.id, k)` (`api2.js:298`, thân `{}`).

## Kỳ vọng
1. **Giờ tạm của lịch chờ có buổi** = giờ hợp lệ đầu tiên của buổi trong ngày đó theo
   `viewing_bands.first_valid_hour(day, band, now)` (VIEW_HOURS, MIN_NOTICE 4h) — chính là
   `preferred_from` đã lưu. Ví dụ: 08:00 hôm 10/11 đặt tối 12/11 → 18:00; 10:30 đặt chiều hôm nay →
   15:00. Không buổi (`all_day` / không ngày / booking cũ) → giữ `pending_viewing_time` cũ (10:00).
2. **Lịch chờ nhớ buổi.** Lượt code tự chọn cách lưu (đề xuất: cột `viewings.preferred_band TEXT`
   ghi lúc `booking_pending_viewing`; migration thêm cột như `_migrate_*`). Lịch cũ không có buổi = NULL.
3. **Luật một chỗ** (R24), trong `db/viewing_bands.py`:
   `confirmable_hours(day, band, now) -> ["HH:00", ...]` = các giờ của BANDS[band] CHƯA QUA (>= now).
   **Quyết định chủ dự án 10/11:** luật 4 tiếng (MIN_NOTICE) chỉ áp cho KHÁCH đặt (`first_valid_hour`, `check_band`);
   môi giới vẫn chốt được giờ chưa qua dù còn dưới 4 tiếng. Chỉ giờ đã qua bị từ chối/ẩn.
   Dùng chung cho nút bot, trường `band_hours` của API, và kiểm khi xác nhận.
4. **`write_core.confirm_viewing(broker_id, viewing_id, *, source, hour=None)`**:
   - lịch có buổi, `hour` thiếu → `{"ok": False, "kind": "hour_required", "text_vi": ...}`;
   - `hour` không thuộc BANDS[band] (gồm giờ lẻ 19:30, giờ ngoài buổi) → `kind "hour_outside_band"`;
   - `hour` thuộc buổi nhưng không còn trong `confirmable_hours` (ĐÃ QUA; giờ còn < 4h nhưng chưa qua vẫn chốt được) → `kind "hour_too_soon"`;
   - hợp lệ → `update_viewing(scheduled_at=<giờ đó của ngày lịch chờ>, status="scheduled")`, gọi
     `_renter_viewing_changed` nếu giờ đổi, trả `overlap_warning` như `reschedule_viewing`.
   - lịch không buổi: hành vi cũ, `hour` bỏ qua hoặc (nếu có) áp như trên với mọi VIEW_HOURS — tuỳ lượt
     code, test chỉ ghim "`{}` vẫn xác nhận một chạm".
   - Đã `scheduled` → `unchanged` như cũ.
5. **Tin báo MG** (`notify_new_booking`) khi booking có buổi thật (morning/afternoon/evening): một nút cho
   MỖI giờ trong `confirmable_hours` tại lúc gửi (gồm giờ còn < 4h chưa qua), nhãn chứa `HH:MM` (vd `✅ 18:00`), callback mới (đề
   xuất `vw:cfh:<HH>:<vid>`; `_parse_vw_cb` tách id có dấu hai chấm — kiểm kỹ), + một nút "giờ khác"
   (nhãn chứa "Giờ khác" hoặc "Đổi giờ", = `vw:rs:<vid>` cũ) + `🚫 Từ chối` + `👀 Xem chi tiết`.
   Không còn nút "Xác nhận" không kèm giờ. Không buổi → bàn phím cũ.
   Bấm nút giờ → `confirm_viewing(..., hour=...)`; từ chối thì sửa tin bằng `text_vi`, lịch vẫn chờ.
6. **Tin cũ đã gửi** còn nút `vw:cf:<vid>`: với lịch có buổi, bấm → không chốt giờ tạm; trả lời
   `hour_required` kèm bàn phím các giờ còn hợp lệ (gợi ý) — test chỉ ghim "vẫn pending".
7. **API**: `POST /api/viewing/{id}/confirm` nhận thân `{"time": "HH:MM"}` (khoá lạ → `unknown_field`
   như reschedule). Từ chối → 400 `{"error": <kind ở mục 4>, "error_vi": câu tiếng Việt}`.
   `GET /api/viewings` mỗi mục thêm `preferred_band` (null nếu không có) và `band_hours`
   (= `confirmable_hours` lúc gọi; [] khi không buổi). Cập nhật chú thích `api2.js:297-298`.
8. **Mini app** (`pages-lists.js`, thẻ lịch chờ): lịch có `band_hours` không rỗng → bấm "Xác nhận" mở
   sheet chọn giờ (một chip mỗi giờ, nhãn `HH:MM`, + lối "Giờ khác" mở `rescheduleSheet`); chạm chip →
   `API.confirmViewing(id, key, time)` gửi `{"time": ...}`. `band_hours` rỗng nhưng có buổi → chỉ hiện
   Đổi giờ / Từ chối. Không buổi → một chạm như cũ. Đủ 4 trạng thái (sheet dùng lại lỗi/401 của trang).
9. Tin nhắc 1 giờ trước / gói S8 tự theo `scheduled_at` mới — không sửa thêm.

## Ca test (test_bandhour.py)
| Ca | Trên main |
|---|---|
| giờ tạm = giờ hợp lệ đầu buổi (tối 12/11 → 18:00; chiều hôm nay 10:30 → 15:00; chiều 12/11 → 13:00) | xfail ×3 |
| đối chứng sáng hôm nay từ 05:30 → 10:00 | xanh |
| chỉ ngày (all_day) → 10:00 như cũ | xanh |
| API mục lịch có `preferred_band`, `band_hours` đổi theo đồng hồ | xfail |
| tin báo: nút 18:00, 19:00, không nút Xác nhận trơn, có nút giờ khác | xfail |
| tin báo giữ giờ < 4h chưa qua (10:30 chiều nay → 13:00..16:00; API band_hours cũng vậy) | xfail |
| giờ < 4h chưa qua chốt được ở bot (13:00) và API (14:00) | mới |
| bấm 19:00 → scheduled 19:00 | xfail |
| nút giờ khác mở đổi giờ, lịch vẫn chờ | xanh |
| `vw:cf` cũ + `confirm_viewing` không giờ → vẫn pending, kind `hour_required` | xfail |
| giờ đã qua: bot và API đều từ chối | xfail |
| API: thiếu giờ / ngoài buổi / giờ lẻ → 400 đúng mã; 18:00 → 200 | xfail |
| bot = API cùng giờ + cảnh báo trùng `time_overlap` | xfail |
| API không buổi `{}` một chạm | xanh |
| mini app: Xác nhận → chip 19:00 → POST `{"time":"19:00"}` → 19:00 | xfail |
| mini app không buổi một chạm | xanh |

## Test cũ có thể đỏ khi code (lượt code đổi kèm lý do, không sửa trước)
- `tests/test_share_booking_time.py` (3 ca giờ 10:00) — gọi `pending_viewing_time` KHÔNG buổi → phải
  giữ xanh; nếu đổi chữ ký thì giữ tham số mặc định.
- `tests/acceptance/renterui1/test_renterui1.py::test_q6_*`, `test_q11_*` — chữ tin báo; không đổi ý.
- `tests/test_viewing_parity.py`, `tests/acceptance/salefix/test_salefix_b2_close_viewing.py`,
  `tests/test_sales_flow_fixes.py`, `tests/test_sharebook1_regressions.py` — dùng confirm/booking; nếu
  ca nào bấm `vw:cf` trên booking CÓ buổi thì phải đổi sang nút giờ (ghi lý do vào commit).
- `scripts/e2e/scenarios/r.py:476-478` (F1 bước 8 `soft`) → thành `hard` "giờ thuộc buổi".

## Tệp đụng
`db/share.py`, `db/viewing_bands.py`, `db/viewings.py`/`db/core.py` (cột), `write_core.py`, `feat_notify.py`,
`feat_viewings.py`, `bot.py` (định tuyến callback mới), `webapp/server.py` (route truyền body),
`webapp/api_clients_deals.py`, `webapp/static/v2/pages-lists.js`, `webapp/static/v2/api2.js`.
**Không cần** sửa `webapp/share.py` (đã truyền `preferred_band` vào `create_share_booking_with_pending`,
`db/share.py:303-306`; chỉ cần `db/share.py` đưa tiếp vào `booking_pending_viewing`). Nếu lượt code thấy
phải đổi `webapp/share.py` → dừng, báo điều phối (tệp phiên khách thuê).
Không đụng renter_*, pages-me|offers|schedule|debrief|contacts|kept.js.

## Điểm để điều phối quyết (đề xuất mặc định đã ghi ở trên)
- ĐÃ QUYẾT 10/11: giờ < 4h nhưng chưa qua (MG đã gọi khách, hẹn gấp) VẪN chốt được ở nút/chip/API; chỉ giờ ĐÃ QUA
  bị từ chối (`hour_too_soon`). Test `test_hour_under_four_hours_away_confirms_in_bot_and_api` ghim điều này.
- Buổi không còn giờ nào hợp lệ khi MG mở tin: chỉ còn "Giờ khác" + "Từ chối".
