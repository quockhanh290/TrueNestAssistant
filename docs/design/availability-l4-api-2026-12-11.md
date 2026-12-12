# AVAIL L4 — API giả định cho test chấp nhận `tests/acceptance/khoreview/test_avail_l4.py`

Nguồn: `docs/design/availability-spec-2026-12-10.md` mục 6, 10.2 ca 1 (phần L4) + ca 29, mục 11 dòng L4, mục 1.4
(`on_confirmed`, `kho_group_fresh`), «Quyết định Khanh 10/12» ý 4. Test gọi **đường thật** (bot/mini app dùng chung),
không gọi hàm mới nào theo tên; các tên dưới đây là gợi ý cho người code, không bắt buộc. Muốn khác thì báo điều phối,
không sửa test.

## 1. Cột
- `tg_listings.soft_signal_at REAL` (NULL mặc định), tạo trong `db.init_db` / migrate, **có cả khi `AVAIL_ENABLED` tắt**
  (test 28 đọc cột; tắt thì cột luôn NULL). `_age` của test đặt lại cột này về NULL.

## 2. Độ tươi riêng (`db/listings.py` `fresh_ts`)
`fresh_ts = max(base, min(last_shared_at, base + N), min(soft_signal_at, base + N))`, `base = confirmed_ts(row)`,
N = `SHARE_FRESH_MAX_DAYS` (mặc định 7; N ≤ 0 tắt cả hai gia hạn). Hai gia hạn cùng trần, không cộng dồn (test 29i).
`kho_age._freshness`, `availability.own_state`, `on_confirmed` đã đi qua `fresh_ts` nên tự nhận phần mềm.

## 3. Hai hàm ghi (đặt ở `db/listings.py`, KHÔNG ở `db/availability.py` — test_avail_l1 ca 2 cấm `UPDATE tg_listings` ở đó)
| Gợi ý tên | Việc |
|---|---|
| `mark_strong_signal(listing_id, broker_id, kind, now=None, path=None)` | khi `availability.enabled()`: `UPDATE tg_listings SET confirmed_at=now WHERE id=? AND broker_id=? AND status='submitted'`; rồi `availability.hook_confirmed(listing_id, kind, at=now)`. **Không** ghi `listing_refresh_log`, không đổi `status`. |
| `mark_soft_signal(listing_id, broker_id, kind, now=None, path=None)` | khi bật: `UPDATE ... SET soft_signal_at=now WHERE id=? AND broker_id=? AND status='submitted'`; rồi `hook_confirmed` (on_confirmed tự lấy `fresh_ts` đã có trần cho `kho_group_fresh`). Không ghi nhật ký phạt, không đổi `confirmed_at`. |
`broker_id` luôn là MG làm hành động; điều kiện `broker_id=?` giữ luật «không đụng căn MG khác». Tắt → không ghi gì,
không gọi `hook_confirmed`. Lỗi trong hai hàm không được làm hỏng luồng gọi (bọc như `hook_confirmed`).

`availability.KINDS` thêm loại mới (gợi ý `viewing_ok`, `booking_ok`, `xrent_kept`, `price_drop`, `viewing_moved`,
`debrief`) hoặc gọi với `"confirm"`; test không đọc `kind`. Các loại này KHÔNG thuộc `NEW_POST_KINDS` (không qua luật bài mới 2.1).

## 4. Chỗ móc (test chạy đúng các hàm này)
| Tín hiệu | Hàm thật | Móc | Test |
|---|---|---|---|
| MG nhận buổi xem | `listings/write_core.confirm_viewing` | mạnh cho mỗi căn **của MG đó** còn sống trong buổi sau `apply_choice` (căn bị bỏ tick = state `no` → không) | 1, 29a, 29b, 28 |
| MG nhận lịch đặt từ /s/ | cùng `confirm_viewing` (buổi sinh từ `share_bookings`); có thể móc ở `db/share.mark_share_confirmed` nhưng chỉ khi gọi từ nhận/không phải dời lịch | mạnh | 1, 29a, 28 |
| MG nhận căn trong buổi xem | `write_core.answer_viewing_listing` `ok=True` | mạnh cho đúng căn đó; `ok=False` không gì | 1, 29a, 29c, 28 |
| MG trả «Chưa thuê» câu liên MG | `db/xbroker_rent.answer(..., yes=False)` sau khi `_close(...,"no")` thành công | mạnh cho căn của `owner_id`; `yes=True` (sang `rented`) không phải tín hiệu tươi | 1, 29a, 29d, 28 |
| Giảm giá | `db.update_listing_field(..., "price_vnd", v)` (đường `listing_rules.edit_listing_field` đi qua) | yếu khi giá mới < giá cũ (cả hai là số); tăng / bằng / thiếu giá cũ → không gì | 1, 29e, 29f, 29g, 29i, 28 |
| Dời lịch xem | `write_core.reschedule_viewing` của buổi đang `scheduled` | yếu cho mỗi căn của MG trong buổi | 1, 29e, 29f, 28 |
| Khách debrief ưng / chưa ưng | `renter/renter_debrief.record` verdict `liked` / `disliked` (đề xuất tính cả `may_close`) | yếu cho `home["listing_id"]`, broker = `home["broker_id"]` (MG chủ căn); `not_viewed` không gì (`already_rented` vẫn là A1c của L3) | 1, 29e, 29h, 28 |

Debrief: test truyền `now=time.time()`; `soft_signal_at` lấy `now` của `record` (đồng hồ thật kẹp [t0, t1]).

## 5. Số test kiểm
- Mạnh, ka 20 ngày: `confirmed_at` ∈ [t0, t1]; `kho_group_fresh[kb] = kho_group_fresh[kc] = confirmed_at` mới;
  `own_state(ka) = ok`; ka, kb, kc vào `kho_copies` (trước đó cả ba ẩn, ≥ 19 ngày); `listing_refresh_log` của ka không thêm.
- Yếu, ka 20 ngày: `soft_signal_at` ∈ [t0, t1]; `confirmed_at` giữ; `fresh_ts(ka) = xác nhận cũ + 7 ngày`;
  `kho_group_fresh[kb,kc] = xác nhận cũ + 7 ngày`; ba bản vào kho (13 ngày < 19).
- Yếu, ka 3 ngày: `fresh_ts(ka) = soft_signal_at`.
- Mọi đường: kb, kc (cột `status, confirmed_at, last_shared_at, soft_signal_at, updated_at` + đếm `listing_refresh_log`,
  `tg_events`, `tg_listing_status_log`) bằng nhau trước/sau.
- Tắt: ka giữ `confirmed_at`, `soft_signal_at` NULL, `kho_group_fresh` rỗng.
