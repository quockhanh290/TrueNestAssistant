# OPSACT lượt 5 — hợp đồng (Dữ liệu, Chi phí, "Việc hôm nay", Ẩn căn: S06 phần còn lại, S20, S22, S23, S24, S28, C08)

Gốc: `.coord/opsact/spec.md` mục 0, 2, 6, 8; sổ đăng ký `MODULES` của `.coord/opsact/spec-3.md` (mỗi mô-đun khai
`READERS`, `TEXTS`, `LABELS`, `ACTIONS`; hoàn tác trên dòng `done`) và `keep`/`run` của spec-4 mục 6.
Nhãn: **[mặc định]** = của spec.md · **[mặc định lượt 5]** = người viết test chọn, Khanh chưa quyết · **[chưa kiểm]**.
Test chấp nhận: `tests/acceptance/opsact/test_opsact_r5_*.py` + `opsact_r5_harness.py` (không sửa, không bỏ qua).

Tệp lượt 5: mới `account/ops_signals_data.py`; sửa `tgkit/ops_report.py`, `db/ops_act.py`. **Ngoài danh sách, cần điều
phối cho phép** (mục 7): `account/ops_act.py` + `tgkit/admin_notify.py` (nút web_app), `account/ops_signals_ai.py`
(2 khoá `data` của `report_fake`), `deploy/vps/ops_bot/ops_bot.py` (vẽ lại nút web_app khi sửa tin).

## 1. Thứ tự mảng (dùng cho "Việc hôm nay") — `db/ops_act.py`

`AREAS = ("security", "reliability", "money", "ai", "abuse", "data")`; `SIGNAL_AREA`:

| Mảng | Tín hiệu | Lượt |
|---|---|---|
| security | `ssh_login` (S12a), `ssh_password` (S12b), `webapp_dev` (S13) | 4 (spec-4) |
| reliability | `queue_stuck` (S15), `web_slow` (S16), `web_5xx` (S17), `restore_fail` (S18), `service_silent` (S19b) | 4 (spec-4) |
| money | `bill_wait` (S07a), `premium_wait` (S07b), `premium_due` (S08), `fee_overdue` (S09) | 2 |
| ai | `ai_spend` (S01), `ai_cap` (S02), `ai_new_broker` (S03), `ai_share` (S04) | 3 (spec-3) |
| abuse | `spam_lock` (S05), `report_fake` (S06 phạt đã áp), `report_wait` (S06 chờ duyệt) | 3 / 5 |
| data | `kho_wait` (S20), `photo_fail` (S23) | 5 |

Tín hiệu không có trong bảng xếp sau `data` **[mặc định lượt 5]**.
`open_tasks(limit=3, path=None) -> list[dict]`: dòng `ops_alerts` có `status='open'`, xếp theo hạng mảng, rồi
`created_at`, rồi `id` tăng dần, tối đa `limit`. `done`/`dismissed`/`stale` không vào.

## 2. Tín hiệu mới — `account/ops_signals_data.py`

| Mã | `signal` | `key` | Đúng khi | `stale` khi |
|---|---|---|---|---|
| S20 | `kho_wait` | `kho_wait:{ngày VN}` → **1 lần/ngày** | có cặp chờ chấm (`kho_review_pairs.state='open'`, chưa có nhãn hiện hành, như `db/kho_review._open_pairs`) với `first_seen < now − 259200` (quá **hẳn** 3 ngày) | không còn cặp nào quá 3 ngày; sang ngày mới (dòng hôm qua) |
| S23 | `photo_fail` | `photo_fail:{ngày VN}` → 1 lần/ngày **[mặc định lượt 5]** | `photo_upload_retries.status='failed'` có `updated_at ≥ now − 3600`: **≥ 5** dòng **[mặc định]**. Không tính `photo_embed_queue` (lỗi nhúng không làm mất ảnh) **[mặc định lượt 5]** | < 5 trong 1 giờ qua |
| S06b | `report_wait` | `report_wait:{report_id cũ nhất còn chờ của căn}` → **một dòng mỗi căn** | `listing_reports.reviewed=0`, báo cáo cũ nhất của căn đã chờ **≥ 24 giờ** **[mặc định lượt 5]**, căn còn sống (`status` ∉ `draft, pending_info, rented, expired, deleted`) | báo cáo đã duyệt/bỏ; căn không còn sống |

`data` mỗi tín hiệu: S20 `{"pairs": số cặp quá 3 ngày, "oldest": first_seen nhỏ nhất, "url": WEBAPP_URL + REVIEW_PATH}`;
S23 `{"n": số dòng}`; S06b `{"report_id", "listing_id", "listing_status", "broker_id", "name", "code", "reason", "hours"}`
(`code`, `name`, `reason` như `report_fake` lượt 3; `hours` = phần nguyên giờ chờ của báo cáo cũ nhất).

### Câu chữ tin admin (chữ thuần, bốn đoạn nối `\n\n`, đoạn 4 là nút) **[mặc định lượt 5]**

| Mã | Đoạn 1 | Đoạn 2 | Đoạn 3 |
|---|---|---|---|
| S20 | `🧩 Kho có {pairs} cặp tin chờ chấm quá 3 ngày, cũ nhất từ {dd/mm}.` | `Nếu bỏ mặc: tin trùng giữa các môi giới vẫn hiện thành nhiều thẻ trên /kho.` | `Nên làm: mở Quản trị chấm cùng căn hay khác căn.` |
| S23 | `📷 {n} ảnh lỗi hẳn trong 1 giờ qua (đã hết lượt thử).` | `Nếu bỏ mặc: căn đăng thiếu ảnh, khách thấy căn trống.` | `Nên làm: xem log, khởi động lại bot nếu lỗi tải từ Telegram.` |
| S06b | `🏚️ Căn {code} của {name} bị báo ảo ({reason}), chờ duyệt {hours} giờ.` | `Nếu bỏ mặc: khách gặp căn ảo, hoặc môi giới bị phạt oan.` | `Nên làm: xem rồi ẩn căn nếu đúng là căn ảo.` |

Test so nguyên văn đoạn 1; đoạn 2, 3 chỉ kiểm tiền tố `Nếu bỏ mặc: ` / `Nên làm: `.

### Nút

| Tín hiệu | Chữ | Mã | Hỏi lại | Sau khi bấm |
|---|---|---|---|---|
| S20 | `Chấm ngay` | **nút web_app**, không có callback: `("Chấm ngay", {"web_app": {"url": data.url}})` | — | mở Quản trị (Telegram mở thẳng, không qua `act`) |
| S23 | `Xem log` | `logs` | không | `keep`, `run={"op":"logs","target":"broker"}` |
| S23 | `Khởi động lại bot` | `restart` | **có** | `keep`, `run={"op":"restart","target":"broker"}` (ảnh tải trong bot môi giới) **[mặc định lượt 5]** |
| S06b, S06 (`report_fake`) | `Ẩn căn` | `hide` | **có** (yêu cầu của điều phối 23/11) | `done`, nút hoàn tác `Hiện lại` / `unhide` |

`Bỏ qua` do `ops_act` thêm hàng cuối. `WEBAPP_URL` không phải `https://` → S20 chỉ có `Bỏ qua` **[mặc định lượt 5]**.
Nút `Ẩn căn` của `report_fake` đứng sau `Hủy phạt`: mô-đun data khai `LABELS["report_fake"]` = nút của lượt 3 + `("Ẩn căn","hide")`
(nạp sau `ops_signals_ai` trong `MODULES` nên đè được) và `ACTIONS[("report_fake","hide")]`, `[("report_fake","unhide")]`.

## 3. Ẩn căn / Hiện lại (C08) — hàm dùng chung bot + mini app, trong `account/ops_signals_data.py`

| Hàm | Trả `kind` |
|---|---|
| `hide_listing(listing_id, seen_status, actor, now=None, path=None) -> {"ok","kind"}` | `ok` · `not_admin` · `not_found` · `changed` (trạng thái hiện tại ≠ `seen_status`) |
| `show_listing(listing_id, restore_status, actor, now=None, path=None) -> {"ok","kind"}` | `ok` · `not_admin` · `not_found` · `changed` (căn không còn `expired`) · `bad_status` (`restore_status` là `expired`/`deleted`/ngoài `LISTING_STATUSES`) |

- Kiểm `config.is_admin(actor)` trong hàm, trước mọi ghi. Ghi một dòng `ops_admin_audit` (action `hide`/`unhide`, target = listing id,
  `ok`, `result` = `kind`) mỗi lần gọi, kể cả bị từ chối, qua hàm audit của lượt 3 (mục 7.8).
- Ẩn: **một** `UPDATE tg_listings SET status='expired', updated_at=? WHERE id=? AND status=?` (= `seen_status`); `rowcount=0` →
  đọc lại để trả `not_found`/`changed`, không ghi gì. Thắng → `INSERT tg_events(listing_id, old_status, new_status, changed_by, created_at)`
  với `changed_by='admin'` (đã có trong `CHANGE_SOURCES`), cùng giao dịch. Không gọi `db.set_listing_status` (không có CAS), không sửa `db/listings.py`.
- Hiện lại: `UPDATE … SET status=? WHERE id=? AND status='expired'`, `tg_events` `expired → restore_status`, `changed_by='admin'`.
- Không xếp tin nào tới môi giới (không outbox, không `admin_action_notice`) — luật 0.7.
- Trên bot: `run` của `hide` gọi `hide_listing(data.listing_id, data.listing_status, …)`; `changed`/`not_found` → `stale` (luật 2.4-10).
  `unhide` gọi `show_listing(data.listing_id, data.listing_status, …)`: trả **đúng trạng thái lúc admin thấy**. Hai lần bấm `hide.ok` → một lần ẩn
  (lần sau `already`); hai lần `unhide` → một lần hiện (giành `undone_at`, spec-3 mục 2).
- `data.listing_status` là trạng thái lúc tin được gửi (dòng đã báo không cập nhật `data`, 2.2-6), nên CAS theo đúng thứ admin đã thấy.

## 4. Chỉ vào báo cáo, không tạo `ops_alerts` — `tgkit/ops_report.py`

| Mã | Báo cáo | Dòng (chữ thuần) |
|---|---|---|
| S22 | sáng, khối `🏠 Kho` | `• Câu hỏi trùng hết hạn 24 giờ: {n}` — `n` = `listing_duplicate_holds.status='expired'` và `updated_at ≥ now−86400`. `stale` (đóng vì căn bị xoá) và `answered` không tính |
| S24 | tuần | đã có: `💸 Chi phí AI 7 ngày` + `• Cộng: {lượt} lượt, {usd:.2f} USD` (test giữ) |
| S28 | sáng và tuần, khối `💼 Kinh doanh` | `• Doanh thu TrueNest (phí đã thu): {n} deal · {format_vnd_full}` ngay **trước** dòng `• Hoa hồng: …` (dòng riêng, giữ nguyên) |

S28 **[mặc định]**: doanh thu = tổng `deal_fee_vnd(deal)` của deal `paid=1`, không được miễn (`gate.deal_fee_waived`), `closed_at` trong khung báo cáo
**[mặc định lượt 5: không có cột giờ trả tiền, `updated_at` đổi theo mọi lần sửa, nên khung tính theo `closed_at` như dòng Hoa hồng]**.
Tiền ghi đủ từng đồng (`1.534.567đ`, luật 0.9).

## 5. "Việc hôm nay" — cuối báo cáo sáng

- Khối cuối của báo cáo sáng: `📌 Việc hôm nay` rồi từng dòng `{i}. {đoạn 1 của TEXTS(data)}` cho `open_tasks(3)`; không có việc →
  khối là đúng một dòng `Việc hôm nay: không có việc cần làm.` Báo cáo tuần không có khối này.
- Báo cáo vẫn gửi bằng `send_sync` như cũ. **Sau khi** báo cáo gửi được, mỗi việc gửi **một tin riêng** bằng `send_ops_sync(TEXTS(data), nút)`,
  nút = đúng như lúc quét gửi (`LABELS(data)` + `Bỏ qua`, callback `act:{env}:{id}:{mã}`) **[mặc định lượt 5]**. Lý do: bot ops sửa
  *chính tin được bấm* bằng `text` của `act`; gắn nút vào tin báo cáo thì một lần bấm xoá mất cả báo cáo.
- Không đổi gì trong `ops_alerts` (`notified_at`, `data`, `status` giữ nguyên).
- Giữ `_claim`: một ngày VN một lần; báo cáo gửi hỏng → bỏ đánh dấu như cũ và **không** gửi tin việc; lần chạy sau gửi cả hai. Tin việc gửi hỏng
  → mã thoát 1, không bỏ đánh dấu (báo cáo đã tới) **[mặc định lượt 5]**.

## 6. Câu chữ tới môi giới

Không có. Ẩn/hiện căn không báo môi giới (cần câu mới thì phải hỏi Khanh, luật 0.7). `texts-3-5.md` không cần mục mới.

## 7. Chỗ spec lệch code / cần điều phối

1. **Nút web_app (S20)**: `account/ops_act._buttons` bọc mọi mã thành `act:…` và `admin_notify.send_ops_sync` chỉ vẽ `callback_data`.
   Cần: mã là `dict` thì giữ nguyên, `send_ops_sync` vẽ `{"text": chữ, **dict}`; bot ops sửa tin cũng phải vẽ được. Ba tệp ngoài lượt 5.
2. **S06 `report_fake` thiếu `listing_id`, `listing_status` trong `data`** (đọc `account/ops_signals_ai.py:151`): không có thì không CAS được
   theo trạng thái đã thấy. Cần lượt 3 thêm hai khoá (đọc `tg_listings.status` lúc quét).
3. **Hỏi lại của Ẩn căn**: ĐÃ QUYẾT (Khanh 23/11): riêng nút Ẩn căn hỏi `Xác nhận «Ẩn căn»? Có thể Hiện lại sau.`; mọi nút khác giữ câu chung `… Không hoàn tác được.` Mã: khoá `confirm_tail` của hành động (`account/ops_act.py`, `account/ops_signals_data._hide_entry`); test `test_hide_confirm_says_it_can_be_shown_again`.
4. **S22**: số đo 22/11 giả định `stale` = hết hạn; code (`db/listing_dupupdate.py:242,314`) đặt `expired` khi hết hạn, `stale` khi căn bị xoá (:567).
5. **S28**: deal không có giờ trả tiền; "phí đã thu trong 24 giờ" CHƯA LÀM (Khanh 23/11: không thêm `paid_at` lúc này, để sau). Doanh thu theo ngày chốt.
6. **S24** đã có trong báo cáo tuần trước lượt 5; test chỉ giữ.
7. **[chưa kiểm]** `/kho` có giấu căn `expired` không (số đo C08 chưa kiểm).
8. spec-3 mục 6 ghi `db.ops_act.audit`, bản WIP lượt 3 đặt `audit` + bảng `ops_admin_audit` trong `db/ai_budget_overrides.py`.
   Lượt 5 gọi hàm nào thì theo chỗ lượt 3 chốt; test chỉ đọc bảng `ops_admin_audit`.
9. Test hỏi lại / hoàn tác / `run` dựa vào `account/ops_act.py` lượt 3 (WIP `e547d41b`, chưa xanh): đỏ ở đó thì đỏ lây sang lượt 5.
