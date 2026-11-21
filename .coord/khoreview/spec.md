# KHOREVIEW v2 — chấm cặp kho, gộp có chọn trường, tuổi tin kho, số liệu kho (đặc tả cho Codex, 21/11/2026)

Gốc: main 88f7a4d7 (đã merge vào nhánh `worktree-agent-a50474c6851f8d3d7`, trên v1 a98f4cff). Người viết: Opus (đặc tả +
test chấp nhận). Người code: Codex. Mẫu đã duyệt: `ui/mock-admin-dash-2026-11-21/` (mục lục `index.html`).
Test chấp nhận: `tests/acceptance/khoreview/` (R21: không sửa, không skip; làm xanh bằng code sản phẩm).
Đọc trước: `D:\TrueNest\codex_rules.md` (R1–R26), CLAUDE.md repo mục "Thiết kế giao diện", `db/same_home.py`,
`db/same_unit.py`, `db/unit_pick.py`, `db/public_stock.py`, `db/descsrc.py`, `db/today.py`, `listings/feat_stale.py`,
`geo/map_service.py`, `webapp/api_admin.py`, `webapp/kho_public.py`, `.coord/opsbot/spec.md` (nhánh OPSBOT).
**"v1 mục X" trong tài liệu này = Phụ lục A mục X** (đặc tả v1 giữ nguyên văn ở cuối tệp làm lịch sử; chỗ nào v2 nói
khác thì v2 thắng).

**Thứ tự gộp bắt buộc: OPSBOT gộp vào main TRƯỚC lượt L1.** L1 dùng `tgkit/admin_notify.py` (`send_sync`, `_post`)
và nhánh initData ký bằng token bot ops ở `webapp/server.py` (OPSBOT mục 1, 3.2). Chưa có OPSBOT thì `test_notify.py`
đỏ vì "tgkit.admin_notify chưa có" — đúng lý do.

## 0. Quyết định (R10) — nguồn và test mã hoá

### 0.1 Quyết định v1 (giữ / thay)
| # | Quyết định | Trạng thái v2 | Test |
|---|---|---|---|
| D1 | Kho chỉ gộp `sure`; cặp KHÁC môi giới mà `judge_same_home` cho `maybe` vào hàng chờ | giữ | test_queue.py::test_maybe_cross_broker_pair_enters_queue, ::test_sure_pair_never_enters, ::test_same_broker_pair_never_enters |
| D2 | Chừa chỗ cho cặp late fusion (`offer_pairs`, nguồn `lf`) | giữ | test_queue.py::test_offer_pairs_from_late_fusion_keeps_its_source |
| D3 | Gom đủ 5 NHÓM mới gửi 1 tin | giữ; nút đổi (D15) | test_digest.py::test_four_groups_do_not_send, ::test_five_groups_send_one_message |
| D4 | Chưa đủ 5 mà ca cũ nhất > 3 ngày vẫn gửi; không gửi lại | giữ | test_digest.py::test_three_day_rule, ::test_no_resend |
| D5 | Nhóm = thành phần liên thông | giữ | test_digest.py::test_count_is_groups_not_pairs |
| D6 | Bot "TrueNest Web" / `ADMIN_BOT_TOKEN` / `notify_admin` | **THAY bằng D15** (Khanh 21/11): không tạo `notify_admin`, không đọc `ADMIN_BOT_TOKEN` | test_notify.py::test_admin_bot_token_alone_is_never_used |
| D7 | Dashboard trong khu admin mini app; máy chủ kiểm admin; người khác 403 | giữ + mở được từ bot ops | test_api.py::test_no_initdata_401, ::test_non_admin_403_and_learns_nothing, test_notify.py::test_ops_signed_admin_opens_the_review_api |
| D8 | Danh sách nhóm không số nhà, không SĐT | giữ cho danh sách; màn một cặp theo D17 | test_api.py::test_payload_has_no_house_number_or_phone |
| D9 | Cùng căn → kho gộp; Khác căn → không bao giờ gộp kể cả khi luật thành sure | giữ; "Cùng căn" chỉ ghi khi bấm Đăng (D21) | test_publish.py::test_publish_writes_the_label_and_merges_kho, test_api.py::test_label_different_blocks_merge_even_when_rule_turns_sure |
| D10 | Nhãn có lịch sử; không làm bộ giữ riêng LF3 | giữ | test_api.py::test_relabel_keeps_history_and_twice_is_unchanged |
| D11 | Tin đổi sau khi chấm: nhãn giữ; một bên xoá → nhãn hết tác dụng | giữ + "đổi sau khi chấm" (D19) | test_api.py::test_deleted_side_is_409_gone, test_queue.py::test_deleted_listing_pair_leaves_queue |
| D12 | Không đổi luật cùng-MG, luật F | giữ | gate: tests/acceptance/dupupdate2/test_l1_equiv.py + tests/acceptance/kho_public/ xanh không đổi |
| D13 | Kho: điểm > 65, đủ 12 trường, MG không khoá, bản giá thấp nhất; KHÔNG SĐT/link/đường/toà trên trang công khai | giữ — **thắng mẫu** (mục 16) | tests/acceptance/kho_public/ (không đổi), test_publish.py::test_kho_detail_has_confirmed_description_and_a_ward_level_map |
| D14 | 4 trạng thái; màu qua tokens.css; ≤ 2 chạm | → D31 | cổng UI (mục 12) |

### 0.2 Quyết định v2 (Khanh 21/11/2026, mẫu `ui/mock-admin-dash-2026-11-21/`)
| # | Quyết định | Nguồn | Test |
|---|---|---|---|
| D15 | Kênh báo Khanh = bot ops: `tgkit.admin_notify.send_sync(text, via="ops", reply_markup=…)` (OPSBOT); nút `web_app` mở `{WEBAPP_URL}/v2/admin/khoreview` (initData ký bằng token bot ops, OPSBOT 3.2). `WEBAPP_URL` không `https://` → không gửi | Khanh 21/11 (A) | test_notify.py::test_tick_sends_one_ops_message_with_a_web_app_button, ::test_tick_send_failure_keeps_pairs_unreported, test_digest.py::test_five_groups_send_one_message, ::test_no_https_webapp_url_no_message |
| D16 | Màn một cặp: bảng so sánh TỪNG TRƯỜNG (32 dòng, mục 6.1) + số ảnh + tuổi tin; dòng lệch đánh dấu; công tắc chỉ dòng lệch; 3 nút đáy Bỏ qua / Khác căn / Cùng căn | Khanh 21/11 (B) | test_pair.py::test_rows_are_the_spec_rows_in_order, ::test_states_defaults_and_counts |
| D17 | Màn một cặp không bao giờ có: số nhà, `location`, `raw_text`, `private_note`, `landlord_phone`; SĐT che `0909 ••• 999`; mô tả chỉ bản đã xác nhận + đã lọc | Khanh 21/11 (C) + D8 | test_pair.py::test_pair_payload_never_leaks_private_fields, ::test_description_row_shows_only_confirmed_text |
| D18 | Tin hiện: máy chọn theo `lowest_price_units` (còn trống → giá thấp nhất → id nhỏ); admin đổi được (`shown`) | Khanh 21/11 (C) | test_pair.py::test_shown_default_is_the_lowest_price_and_can_be_switched, test_publish.py::test_shown_override_changes_the_kho_entry |
| D19 | Dòng lệch / một bên trống của trường LÊN KHO có chọn A/B; mặc định = tin hiện, bên hiện trống → bên có giá trị. KHOÁ (không chọn, luôn theo tin hiện): `price_vnd`, `available_from`, `primary_phone`, `username`; `private_note` không bao giờ đọc. Lựa chọn giữ tới khi tin nguồn đổi trường đó → về mặc định + "đổi sau khi chấm" | Khanh 21/11 (C) | test_pair.py::test_locked_rows_are_not_choosable, test_publish.py::test_locked_field_choice_is_400, ::test_choice_reverts_when_the_source_changes_that_field |
| D20 | Ảnh thẻ gộp = ảnh tin hiện + ảnh tin kia không trùng (băm `photo_hashes`, `same_home.near`) | Khanh 21/11 (D) | test_publish.py::test_photos_are_merged_without_duplicates |
| D21 | Cùng căn → chọn trường → tóm tắt → Xem trước (dựng bằng ĐÚNG hàm dựng mục /kho) → "Đăng lên kho" mới ghi nhãn `same` + áp vào kho; chưa đăng thì kho như cũ. `POST label` với `same` → 400 `use_publish` | Khanh 21/11 (F) | test_publish.py::test_preview_writes_nothing, ::test_preview_equals_the_kho_entry_after_publish, ::test_label_route_refuses_same |
| D22 | Bổ sung/chọn CHỈ ở thẻ kho; tin gốc của MG không bao giờ bị sửa | Khanh 21/11 (E) | test_publish.py::test_publish_never_edits_the_brokers_listings |
| D23 | Sau đăng: chấm lại / gỡ gộp ở "Đã chấm gần đây" | Khanh 21/11 (F) | test_publish.py::test_unmerge_restores_two_entries_and_reopens_the_pair, ::test_labeled_list_flags_changed_after_label |
| D24 | /kho/<id> thêm mô tả (chỉ `descsrc.public_description`, DESCSRC 8/11) và bản đồ Google Static ký ở máy chủ, **mức phường** (D13) | Khanh 21/11 (G) + D13 | test_publish.py::test_kho_detail_has_confirmed_description_and_a_ward_level_map |
| D25 | Tuổi tin kho: ngưỡng = `today.REFRESH_AFTER_DAYS` dùng chung; mỗi bản sao quá ngưỡng được hỏi qua luồng tin cũ có sẵn (mỗi MG chỉ thấy tin mình); xác nhận → tươi ngay (bot và web cùng `listing_rules.refresh_listing`) | Khanh 21/11 (H) | test_age.py::test_confirm_on_web_or_bot_makes_the_copy_fresh_again |
| D26 | Không đáp: nhắc 1 lần (sau 2 ngày), 3 ngày sau nhắc thì ẩn bản sao; xác nhận lại hiện lại ngay | Khanh 21/11 (H); "2 ngày" mặc định điều phối (Q6) | test_age.py::test_remind_once_then_hide_after_three_days, ::test_hidden_copy_returns_at_once_after_confirm |
| D27 | Một MG báo Đã thuê mà MG khác của cùng căn báo Còn trống (≤ 7 ngày) → ẩn cả căn + báo Khanh qua bot ops một lần; Khanh "Hiện lại" mới hiện | Khanh 21/11 (H); 7 ngày + nút = mặc định điều phối (Q7) | test_age.py::test_rented_vs_available_hides_the_home_and_tells_khanh_once, ::test_admin_show_ends_the_hold |
| D28 | Dashboard tuổi tin: ≤7 / 8–14 / 15–30 / >30, chờ xác nhận, sẽ ẩn, đã ẩn vì báo trái nhau; màn Tin cũ | Khanh 21/11 (H) | test_age.py::test_age_dashboard_counts, ::test_stock_numbers_follow_the_merge_formula |
| D29 | Số liệu kho: máy chủ tự ghi (mở /kho, chi tiết, bấm liên hệ); khách = băm IP+trình duyệt, muối đổi mỗi ngày; KHÔNG lưu IP, KHÔNG cookie; không tách ngôn ngữ | Khanh 21/11 (I) | test_metrics.py::test_events_are_recorded_server_side_without_ip_or_cookie, ::test_daily_salt_changes_the_visitor_hash, ::test_crawlers_are_not_counted |
| D30 | Phễu 7 bước, 7/30 ngày, đường 14 ngày, tách căn / quận / mức giá / nguồn (referrer + utm); yêu cầu từ `k_` gắn nguồn kho | Khanh 21/11 (I) | test_metrics.py::test_funnel_has_seven_steps_in_order, ::test_request_from_kho_is_linked_and_counted, ::test_sources_from_utm_and_referrer, ::test_days_must_be_7_or_30 |
| D32 | Q5 (Khanh 21/11): đổi tin hiện đổi id kho, nhưng link `/kho/<id cũ>` và mã `k_` cũ TỰ CHUYỂN sang mục kho của cùng căn (7.7) | Khanh 21/11 Q5 | test_publish.py::test_old_link_and_start_code_follow_the_home, ::test_old_link_survives_the_old_copy_leaving |
| D33 | Q2 (Khanh 21/11): nhóm luật F tự gộp (`sure`) CŨNG bổ sung trường trống + gộp ảnh như nhóm Khanh chấm: tin hiện trước, trống lấy bên có, trường khoá không lấy chéo | Khanh 21/11 Q2 | test_publish.py::test_rule_merged_home_is_filled_and_photos_merged, ::test_rule_merged_home_never_crosses_locked_fields |
| D34 | Bản đồ /kho mức PHƯỜNG (giữ D13); số căn, toà, đường không lên /kho | Khanh 21/11 | test_publish.py::test_kho_detail_has_confirmed_description_and_a_ward_level_map |
| D35 | Lỗi ngày trống (`_clean` coi "2026-12-01" là SĐT) sửa ở lượt nhỏ RIÊNG **KHODATE, trước L1** (mục 17) | Khanh 21/11 | tests/acceptance/khodate/ |
| D31 | 4 trạng thái mỗi màn; nút ≥ 44px; ≤ 2 chạm từ trang Quản trị (ngoại lệ 11.4) | Khanh 21/11 (J) + CLAUDE.md | cổng UI (mục 12) |

### 0.3 Kiểm lại hiện trạng (đọc code main 88f7a4d7)
- `/kho`, `/api/kho`, `/api/kho/<id>` (`webapp/kho_public.py:88-145`) và `/start k_` (`renter/feat_renter.py:646-678`)
  **không ghi sự kiện nào** — đã xác minh.
- Yêu cầu tạo từ `k_` **không lưu nguồn**: `_kho_draft` (`feat_renter.py:668`) chỉ lưu `parsed_fields`; `renter_requests`
  (`db/renter.py:65`) và `renter_drafts` (`db/renter.py:113`) không có cột nguồn — đã xác minh.
- Nút liên hệ /kho là liên kết `https://t.me/<bot khách>?start=k_…` dựng ở trình duyệt (`kho-data.js:254-259`);
  `tests/acceptance/kho_public/test_kho_browser.py:146` khoá href → giữ href, ghi bằng `navigator.sendBeacon` (10.2).
- `kho_public.CACHE_SECONDS = 60` (v1 ghi 5 phút là sai).
- Bản đồ /s/ (`geo/map_service.public_map_payload`) cho mức `building` (zoom 17) và `maps_url` có tên toà/đường
  (`geo/map_geo.maps_search_url`, dòng 252-272) — trái D13 nếu đưa nguyên lên /kho;
  `tests/acceptance/kho_public/test_public_stock.py:105-115` cấm "Bach Dang"/"Secret Tower" trong JSON kho.
- Nguồn mô tả đã xác nhận: `db/descsrc.py:19 is_confirmed` (`description_source == 'broker'`), `:1517 public_description`.
- Tuổi tin: `db/today.py:16 REFRESH_AFTER_DAYS = 14`, `:32 listing_needs_refresh` (mốc `confirmed_at` → `updated_at`
  → `created_at`); hỏi lại hiện nay = bản tin sáng/tối (`reminders/feat_remind_digests.py:129,224`) + nút `stale:*`
  (`listings/feat_stale.py:296`), web = `webapp/api.py:926 refresh_listing` → cùng `listing_rules.refresh_listing`.
  Hiện KHÔNG có "nhắc 1 lần" và KHÔNG có ẩn khỏi kho.

## 1. Phạm vi và chia lượt
| Lượt | Nội dung | Test chấp nhận |
|---|---|---|
| L0 | (ngoài KHOREVIEW) OPSBOT gộp vào main | `tests/acceptance/opsbot/` |
| L0b | KHODATE: ngày trống lên /kho (mục 17), TRƯỚC L1 | `tests/acceptance/khodate/` |
| L1 | v1 (hàng chờ, nhóm, tin gom 5, nhãn, nhãn trong luật gộp) + kênh bot ops + màn một cặp + chọn trường + xem trước + đăng + gỡ gộp + Đã chấm gần đây + /kho mô tả/bản đồ + UI các màn chấm | test_queue, test_digest, test_notify, test_api, test_pair, test_publish |
| L2 | Tuổi tin kho (hỏi, nhắc, ẩn, báo trái nhau) + Tình hình kho + Tin cũ + UI | test_age |
| L3 | Số liệu kho (ghi sự kiện, phễu, tách) + UI | test_metrics |
L1 lớn (ước ~900 dòng sản phẩm + ~700 dòng UI). Đề xuất tách L1a (backend, 6 tệp test) và L1b (UI, cổng UI) nếu vòng
1 chưa xanh. L2 và L3 độc lập nhau, chỉ phụ thuộc L1 (`kho_copies`, bảng nhãn/merge).

## 2. Lúc quét + một lệnh tick
Lý do v1 mục 2 giữ (quét theo giờ, không móc vào đường lưu tin đã đóng băng 11/11).
`python -m db.kho_review tick` = `scan()` → `kho_age.tick()` (có từ L2) → `run_digest(send_via_ops)`; in một dòng tóm
tắt; mã 0 cả khi không gửi/thiếu token; lỗi DB → log + 1. Ghi `last_tick_at` vào `kho_review_meta`. systemd như v1
mục 2, thêm `EnvironmentFile=-/etc/truenest/ops.env` sau `%i.env` (để có `OPS_BOT_TOKEN`).
Tập ứng viên = `public_stock.kho_copies(conn, path, now=None, include_hidden=False) -> [(broker_id, listing)]` (tách
khỏi `public_stock()`; R1: `public_stock()` gọi lại nó; không nhãn + không ẩn → đầu ra byte-for-byte như cũ). Từ L2
bỏ thêm bản sao đang ẩn vì tuổi (9.3) và bản sao của căn đang bị giữ vì báo trái nhau (9.4).

## 3. Định nghĩa
Như v1 mục 3. "A"/"B" trong API = `a_id`/`b_id` đã chuẩn hoá (`a_id < b_id`); "tin hiện" (`shown`) là một trong hai;
"tin kia" là bên còn lại.

## 4. Schema (`db/kho_review.py::_migrate_kho_review`; một dòng trong `db/core.py::init_db` như v1)
Giữ `kho_review_pairs`, `kho_review_labels` (v1 mục 4). Thêm:
```sql
CREATE TABLE IF NOT EXISTS kho_review_merges (          -- một lần "Đăng lên kho"
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    a_id TEXT NOT NULL, b_id TEXT NOT NULL,
    label_id INTEGER NOT NULL,                          -- dòng kho_review_labels 'same' hiện hành lúc đăng
    shown_id TEXT NOT NULL,                             -- a_id hoặc b_id
    shown_set INTEGER NOT NULL DEFAULT 0,               -- 1 = admin bấm "Hiện tin B" (shown khác mặc định)
    choices TEXT NOT NULL DEFAULT '{}',                 -- {field: listing_id}: CHỈ trường admin chọn khác mặc định
    fingerprints TEXT NOT NULL DEFAULT '{}',            -- {field: sha1(json.dumps(giá trị tin nguồn, sort_keys=True))}
    published_by INTEGER NOT NULL, published_at REAL NOT NULL,
    ended_at REAL, ended_reason TEXT);                  -- 'relabel' | 'unmerge' | 'republish'; NULL = đang áp
CREATE INDEX IF NOT EXISTS idx_kho_review_merges_pair ON kho_review_merges(a_id, b_id, ended_at);
CREATE TABLE IF NOT EXISTS kho_review_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
```
Bảng L2/L3 ở 9.1, 10.1 (cùng hàm migrate; mỗi lượt thêm phần của mình). Bảng thiếu → đọc trả mặc định an toàn (R14).

## 5. Hàm dùng chung (R24: `db/kho_review.py`, không import telegram/webapp)
Giữ mọi hàm v1 mục 5 trừ `main` (đổi kênh) và `set_label` (đổi luật `same`). Thêm/đổi:
| Hàm | Việc |
|---|---|
| `set_label(admin_id, a, b, label, path=None, now=None)` | Như v1 nhưng chỉ `different`/`skip`; `same` → `KhoReviewError("use_publish", "Cùng căn phải qua Xem trước rồi Đăng lên kho.", 400)`. `different` trên cặp đang gộp → kết thúc merge (`relabel`). |
| `pair_view(admin_id, a, b, shown=None, path=None, now=None, photo_token=None)` | Màn một cặp (mục 6). |
| `merge_preview(admin_id, a, b, shown=None, choices=None, path=None, now=None, lang="vi")` | Thẻ sau gộp, KHÔNG ghi (7.2). |
| `publish(admin_id, a, b, shown=None, choices=None, path=None, now=None)` | Nhãn `same` + merge trong một giao dịch `BEGIN IMMEDIATE` (7.3). |
| `unmerge(admin_id, a, b, path=None, now=None)` | Gỡ gộp (7.4). |
| `labeled(path=None, label="all", limit=50)` | Đã chấm gần đây (7.5). |
| `current_merges(ids, conn) -> [merge]` | Merge đang áp (`ended_at IS NULL`, nhãn same hiện hành, hai bên không `deleted`) giữa các id, theo `published_at`. |
| `build_entry(unit, brokers, lang, merges=(), path=None)` | Hàm DUY NHẤT dựng một mục kho (7.1); `public_stock._entry` gọi lại nó; xem trước gọi nó với một merge tạm chưa ghi. |
| `send_via_ops(text, button_text, url) -> bool` | `admin_notify.send_sync(text, via="ops", reply_markup={"inline_keyboard": [[{"text": button_text, "web_app": {"url": url}}]]})`. |
| `main(argv)` | `["tick"]` (mục 2). |
`send_sync` của OPSBOT chưa có `reply_markup` (đo nhánh OPSBOT 566b465c, `tgkit/admin_notify.py:88`:
`send_sync(text, *, parse_mode=None, via="ops")`). L1 thêm `reply_markup=None` (R1: mặc định y cũ; lưới an toàn
callback→broker của OPSBOT 1.2 ý 5 áp như `send`). OPSBOT đã tự thêm thì không sửa.

## 6. Màn một cặp: `pair_view` — `GET /api/admin/khoreview/pair?a=&b=&shown=`

### 6.1 Các dòng (đúng thứ tự, hằng `COMPARE_ROWS`)
| Nhóm (`group`) | Khoá → nhãn (`label_vi`) |
|---|---|
| `price` | `price_vnd` Giá thuê · `deposit_months` Cọc · `min_lease_months` Thuê tối thiểu · `management_fee` Phí quản lý · `electricity_price` Điện · `water_price` Nước |
| `unit` | `property_type` Loại nhà · `bedrooms` Phòng ngủ · `bathrooms` WC · `area_m2` Diện tích · `floor_number` Tầng · `house_floors` Số tầng nhà · `unit_number` Số căn · `building_name` Toà nhà · `balcony_direction` Ban công · `view` View · `furnishing` Nội thất |
| `location` | `district` Quận · `ward` Phường · `street` Đường · `alley_info` Hẻm |
| `terms` | `available_from` Ngày trống · `pet_policy` Thú cưng · `foreigner_ok` Người nước ngoài · `ev_policy` Xe điện · `lease_type` Hợp đồng |
| `content` | `highlights` Điểm nổi bật · `amenities` Tiện ích · `description` Mô tả · `photo_count` Số ảnh |
| `contact` | `primary_phone` SĐT · `username` Username |
32 dòng. Giá trị: `parsed[key]` trừ: `street` = bỏ số nhà (regex v1 7.1, còn ≥ 8 chữ số → None); `description` =
`descsrc.public_description(listing)` (chưa xác nhận → ""); `photo_count` = số mục `list_entries`; `primary_phone` =
4 chữ số đầu + `" ••• "` + 3 chữ số cuối (`0909999999` → `0909 ••• 999`), < 7 chữ số → `"•••"`; `username` =
`"@" + brokers.username` hoặc None. Chuỗi khác còn ≥ 8 chữ số liền → None (`public_stock._clean`), TRỪ
`available_from` (ngày ISO, giữ nguyên). Lý do đo được: `_LONG_DIGITS` (`db/public_stock.py:29`) khớp "2026-12-01", nên
/kho hôm nay luôn trả `available_from: null` (đo bằng probe pytest 21/11, harness `good_parsed`). Đó là lỗi có sẵn của
/kho, KHÔNG sửa ở KHOREVIEW (test kho_public đang khoá đầu ra); ghi vào danh sách việc (mục 16 ý 7).

### 6.2 Mỗi dòng `{"key","group","label_vi","a","b","state","on_kho","locked","choosable","default"}`
- Bằng nhau: số so giá trị; chuỗi so `casefold().strip()`; danh sách so tập casefold; rỗng = None / "" / [].
- `state` ∈ `same` | `diff` | `a_empty` | `b_empty` | `both_empty`.
- `on_kho` = khoá ∈ `KHO_FIELDS` = `public_stock._PUBLIC_FIELDS` ∪ {`amenities`, `highlights`, `description`}.
- `locked` = khoá ∈ `LOCKED_FIELDS` = (`price_vnd`, `available_from`, `primary_phone`, `username`).
- `choosable` = `on_kho` và không `locked` và `state` ∈ {`diff`, `a_empty`, `b_empty`}.
- `default` ("a"/"b"): bên của tin hiện; bên hiện rỗng mà bên kia có → bên kia. `locked` luôn = bên hiện.
- Trường không lên kho (`unit_number`, `building_name`, `street`, `alley_info`, `view`, `house_floors`, `foreigner_ok`,
  `ev_policy`, `lease_type`, `photo_count`) chỉ để so: `choosable=false`, UI ghi "không lên kho".

### 6.3 Đầu ra
```json
{"a": {"id","broker_name","posted_dm","age_days","photo_count","photos":[…]}, "b": {…},
 "shown": "<id>", "shown_default": "<id>", "shown_reason_vi": "còn trống, giá thấp nhất (11,5tr)",
 "reason_vi": "Chung 1 ảnh; lệch quận", "rows": [ …32… ], "counts": {"diff": n, "one_empty": n},
 "pair": {"source", "position", "total", "group_id"}}
```
- `shown_default` = `rep` của `unit_pick.lowest_price_units` trên hai bản sao; `shown` = tham số nếu là a/b, không có
  thì merge đang áp, không có nữa thì mặc định; khác a/b → 400 `bad_request` + `error_vi`.
- `shown_reason_vi`: mặc định → `"còn trống, giá thấp nhất ({price_text})"` (`core.utils.fmt_price`); admin đổi → `"bạn chọn"`.
- `age_days` = `today.listing_age_days(row, now)` (MỚI, tách từ `listing_needs_refresh`; R1: hàm cũ gọi lại, kết quả
  không đổi); `posted_dm` = `vntime.fmt(created_at, "%d/%m")`. `counts.diff` = số dòng `diff`; `one_empty` = số
  `a_empty` + `b_empty`.
- `photos` như v1 7.1 (web_url hoặc token admin), ảnh chung đặt đầu.
- Lỗi như v1 6.3: cùng MG 400 `same_broker`; cặp chưa vào hàng chờ và chưa nhãn 404 `not_found`; một bên `deleted` 409 `gone`.

## 7. Gộp

### 7.1 `build_entry(unit, brokers, lang, merges)` — một hàm cho /kho và xem trước
1. Unit chỉ 1 bản sao → **y như `public_stock._entry` hôm nay** + khoá `description` (bước 6). Unit ≥ 2 bản sao
   (Khanh gộp HOẶC luật F tự gộp — D33) → chạy bước 3 (phần "bổ sung") và bước 5 cho mọi unit; lựa chọn A/B chỉ đến
   từ merge.
2. `rep` = `shown_id` của merge mới nhất có `shown_set = 1` và `shown_id` trong unit; không có → `unit["rep"]`
   (`lowest_price_units` trên CẢ nhóm — merge mặc định không được đè lựa chọn của máy cho nhóm ≥ 3 bản sao;
   test_api.py::test_human_labels_that_contradict_are_409 khoá: nhóm 3 cùng giá vẫn hiện id nhỏ nhất).
3. Trường `f` ∈ `KHO_FIELDS` không khoá: duyệt merge cũ → mới, lựa chọn `choices[f] = listing_id` CÒN HIỆU LỰC khi
   (a) listing đó trong unit, (b) sha1 giá trị hiện tại == `fingerprints[f]`. Còn → lấy giá trị tin đó; mất → về mặc
   định. Không lựa chọn → giá trị `rep`; `rep` rỗng → giá trị bản sao khác đầu tiên (thứ tự `order` của `unit_pick`)
   có giá trị ("bổ sung"). `LOCKED_FIELDS`, `price_vnd`, `broker`, `updated_at`, `id` luôn của `rep`.
4. `copies` như cũ.
5. `photos` = ảnh `rep` rồi ảnh bản sao khác theo `order`, bỏ ảnh có băm `same_home.near` với ảnh đã lấy; băm của
   mục ảnh = `photo_hashes[web_url]` hoặc `photo_hashes[telegram_file_id]`; ảnh không có băm luôn giữ.
6. `description` = `descsrc.public_description(tin nguồn của trường description)` — có trong MỌI mục ("" khi chưa
   xác nhận). `kho_public._card` bỏ `description` (danh sách không cần).
7. Xem trước thêm `"marks": {field: "chosen" | "filled"}` cho trường lấy từ tin kia; mục công khai KHÔNG có `marks`.
Bước 2 và phần "lựa chọn" của bước 3 chỉ chạy khi có merge; phần "bổ sung" của bước 3 và bước 5 chạy cho mọi unit
≥ 2 bản sao (D33). Trường khoá (`LOCKED_FIELDS`, `price_vnd`) không bao giờ lấy từ bản sao khác.

### 7.2 Xem trước — `POST /api/admin/khoreview/preview`
Body `{"a","b","shown"?,"choices"?: {field: "a"|"b"}}`. Kiểm: cặp như 6.3; khoá ∉ `COMPARE_ROWS` hoặc không
`choosable` → 400 `bad_field`; khoá `locked` → 400 `locked_field`; chọn bên rỗng → 400 `empty_choice`; giá trị khác
a/b → 400 `bad_request`; mọi 400 có `error_vi`. Dựng `build_entry` với merge tạm + `marks` + `map` (7.6). Không ghi
một dòng nào. Trả `{"entry": {...}, "summary": {"chosen": [...], "filled": [...], "photos": {"shown": n, "other": n, "dropped": n}}}`.

### 7.3 Đăng — `POST /api/admin/khoreview/publish`
Cùng body + kiểm như 7.2 + kiểm mâu thuẫn nhãn người v1 6.4 (409 `conflict` + `with`). Một giao dịch: nhãn `same`
(nhãn hiện hành đã `same` → không thêm dòng), kết thúc merge cũ (`republish`), ghi merge mới với `choices` = trường
chọn KHÁC `default` và `fingerprints` của đúng các trường đó. Trả `{"label": "same", "changed": bool, "entry_id"}`;
`changed=false` khi nhãn và merge như cũ (không thêm dòng merge). Sau ghi `kho_public.forget_stock()`.

### 7.4 Gỡ gộp — `POST /api/admin/khoreview/unmerge` `{"a","b"}`
Cần nhãn hiện hành `same` (không → 409 `not_merged`). Nhãn `same` → `superseded_at=now` (không còn nhãn hiện hành);
merge `ended_reason='unmerge'`; cặp về `state='open'`, GIỮ `notified_at` (không tạo tin gom mới). Kho tách lại (trừ
khi luật F nói `sure`). `forget_stock()`.

### 7.5 Đã chấm gần đây — `GET /api/admin/khoreview/labeled?label=all|same|different`
`{"counts": {"all","same","different"}, "items": [{"a","b","label","labeled_at","line","changed_after","changed_fields"}]}`;
`changed_after` = merge đang áp có lựa chọn mất hiệu lực ở 7.1 bước 3(b); `changed_fields` = các trường đó. Sắp
`changed_after` trước rồi `labeled_at` giảm; tối đa 50; `skip` không vào. `line` theo mẫu bên của v1 8.2 nối " ↔ ".

### 7.6 Trang /kho/<id> thật (D24)
- `kho_public.get_entry` thêm `"map": map_service.public_map_payload({"parsed": {district, ward, city}}, lang,
  max_level="ward")` (chỉ khu vực, không đường/toà). `public_map_payload` thêm `max_level=None` (R1: /s/ không đổi);
  `"ward"` → mục tiêu không vượt mức phường (zoom ≤ 14) và `maps_url = map_geo.google_maps_url(target)` (toạ độ tâm,
  không tên). Thiếu khoá Google → `"map": null`.
- Giao diện /kho/<id>: khối "Mô tả" (ẩn khi rỗng) + ảnh bản đồ + nhãn "Vị trí gần đúng" (`kho-ui.js`, `kho-i18n.js`).

### 7.7 Link cũ tự chuyển (D32)
- `public_stock.find_entry(entry_id, path=None, lang="vi") -> (entry, moved_from) | (None, None)`: (1) id đúng của
  một mục → `(entry, None)`; (2) id là bản sao còn sống của một unit → mục của unit đó, `moved_from = id`; (3) id
  trong `kho_entry_aliases` → dò tiếp theo bí danh tới khi gặp (1)/(2) (tối đa 5 bước, không vòng); không ra → None.
- Bảng `kho_entry_aliases(old_id TEXT PRIMARY KEY, new_id TEXT NOT NULL, created_at REAL NOT NULL)`: mỗi lần đăng /
  đăng lại, mọi id của cặp khác `entry_id` mới được ghi `old_id → entry_id` (ghi đè). Gỡ gộp không xoá bí danh, nhưng
  bước (1) thắng: id lại là mục riêng thì trả chính nó.
- `kho_public.get_entry` và `public_stock.entry_from_start_code` dùng `find_entry` (mã `k_` = id `tg:`). Kết quả
  /api/kho/<id cũ>: mục mới + `"moved_from": "<id cũ>"`; trang /kho/<id cũ> đọc API, thấy `moved_from` thì
  `history.replaceState` sang /kho/<id mới>. Bot khách nhận `k_` cũ → mục mới (không báo "căn không còn").
- Cũng áp cho nhóm luật F tự gộp: id của bản sao không phải đại diện giờ mở được (hôm nay 404).

## 8. Tin gom gửi Khanh (v1 mục 8, đổi kênh)
- `digest_due`: điều kiện mới `config.WEBAPP_URL` bắt đầu `https://`; bỏ điều kiện `BOT_USERNAME`.
  `url = WEBAPP_URL.rstrip("/") + "/v2/admin/khoreview"`, chữ nút `Mở trang chấm`. Câu chữ v1 8.2 giữ.
- Gửi bằng `send_via_ops`. OPSBOT tự thêm `[Bản thử] ` khi `TRUENEST_ENV=staging` và tự lùi qua bot môi giới khi bot
  ops lỗi; `send_sync` False → không `mark_notified`.
- Không có `notify_admin`, không đọc `ADMIN_BOT_TOKEN`.

## 9. L2 — tuổi tin kho (`db/kho_age.py`, R24)

### 9.1 Schema
```sql
CREATE TABLE IF NOT EXISTS kho_age_asks (
    listing_id TEXT PRIMARY KEY, broker_id INTEGER NOT NULL,
    asked_at REAL NOT NULL, reminded_at REAL, hidden_at REAL,
    closed_at REAL, closed_reason TEXT);   -- 'confirmed' | 'rented' | 'left_kho'; mở lại = ghi đè dòng
CREATE TABLE IF NOT EXISTS kho_age_holds (
    id TEXT PRIMARY KEY,                    -- 'h_' + sha1(",".join(sorted(listing_ids)))[:12]
    listing_ids TEXT NOT NULL, rented_ids TEXT NOT NULL, available_ids TEXT NOT NULL,
    created_at REAL NOT NULL, notified_at REAL, resolved_at REAL, resolved_by INTEGER);
```
### 9.2 Hằng
`threshold_days()` = `today.REFRESH_AFTER_DAYS` đọc lúc gọi; `REMIND_AFTER_DAYS = 2`; `HIDE_AFTER_DAYS = 3`;
`CONFLICT_WINDOW_DAYS = 7`.

### 9.3 `kho_age.tick(path=None, now=None) -> dict`
Với mỗi bản sao trong `kho_copies(include_hidden=True)`:
1. `due = today.listing_needs_refresh(row, now) is not None`.
2. Không due mà có vòng mở → đóng `confirmed`.
3. Due, chưa có vòng mở → mở (`asked_at=now`). Lời hỏi = luồng tin cũ có sẵn (bản tin sáng/tối + nút `stale:*`; web
   màn Hôm nay) — không gửi thêm lúc mở.
4. Due, `reminded_at` NULL, `now - asked_at >= REMIND_AFTER_DAYS` → `db.notify.queue_notification("kho_stale_remind",
   payload={"broker_id": id, "listing_ids": [...]})`, một dòng mỗi MG mỗi tick (gom bản sao); `reminded_at=now`.
5. Due, đã nhắc, `now - reminded_at >= HIDE_AFTER_DAYS` → `hidden_at=now`.
6. Ẩn ĐỘNG: `kho_copies()` (mặc định) bỏ bản sao có vòng mở với `hidden_at` VÀ vẫn due lúc đọc. Xác nhận
   (`listing_rules.refresh_listing`, bot `stale:ok` lẫn web) làm `confirmed_at` mới → không due → hiện lại ngay lần đọc
   kế tiếp, không chờ tick (trang web còn bộ đệm ≤ 60 giây).
7. Bản sao rời kho → đóng vòng (`rented` khi status `rented`, khác → `left_kho`).
Dispatcher: nhánh `elif n["ntype"] == "kho_stale_remind":` trong `broker_clients/feat_match.process_outbox_notifications`
(R14: cùng lượt). Gửi tới `payload.broker_id`: dòng đầu
`"Kho công khai: {n} tin của {pn} sắp ẩn vì quá {threshold} ngày chưa xác nhận. Bấm Còn trống để giữ tin trên kho."`,
rồi nội dung + nút `feat_stale.build_stale_batch(broker_id)` (lưu vòng như nhánh bản tin sáng `feat_stale.py:311-323`).
Mỗi MG chỉ thấy tin mình, không có tên MG khác. Đây là chỗ chạm bot môi giới (mục 16 ý 5).

### 9.4 Báo trái nhau (D27)
Mỗi tick: nhóm cùng căn (`same_unit_groups(ids, human_labels=True)`) trên `ids` = bản sao trong kho ∪ tin của MG có
tin trong kho, status `rented`, `updated_at` trong `CONFLICT_WINDOW_DAYS`. Nhóm có R (`rented`) và L (còn trong kho) với
`|R.updated_at - L.confirmed_at| <= CONFLICT_WINDOW_DAYS` ngày → tạo `kho_age_holds` (một lần mỗi tập id); mọi bản sao
sống của nhóm rời kho (`kho_copies` bỏ). Báo Khanh MỘT lần (`notified_at`) bằng `send_via_ops`:
`"Kho: một căn bị báo trái nhau ({bên}). {r} môi giới báo Đã thuê, {k} môi giới báo Còn trống. Căn đã ẩn khỏi kho."`,
nút `Xem tin cũ` → `{WEBAPP_URL}/v2/admin/khoage`. `{bên}` mẫu v1 8.2 của L (không đường/SĐT/tên MG). Gửi lỗi → lần
sau gửi lại. Giữ tới khi `POST /api/admin/khoage/hold {"id","action":"show"}` (`resolved_at`, căn hiện lại; hành động
khác → 400) hoặc không còn bản sao sống.

### 9.5 Dashboard
`GET /api/admin/khoage` → `{"threshold_days", "buckets": {"le7","d8_14","d15_30","gt30"}, "waiting", "will_hide",
"hidden_stale", "held_homes", "held_30d", "holds": [...], "asking": [...]}`
- `buckets` đếm BẢN SAO trong `kho_copies(include_hidden=True)` theo `listing_age_days`: ≤7, (7,14], (14,30], >30.
- `waiting` = vòng mở, chưa nhắc, chưa ẩn; `will_hide` = đã nhắc, chưa ẩn; `hidden_stale` = đang ẩn vì tuổi;
  `held_homes` = giữ chưa giải quyết; `held_30d` = giữ tạo trong 30 ngày.
- `asking`: mỗi căn có vòng mở một dòng `{"unit_id","line","age_days","asked","confirmed","state","hide_in_days"}`,
  `state` ∈ `new|reminded|hidden`; sắp `hide_in_days` tăng dần.
`GET /api/admin/khostock` → `{"copies","homes","merged_groups","merged_copies","merge_rate","open_pairs","open_groups",
"oldest_days","labeled","labeled_same","labeled_different","new_14d","last_tick_at","ops_ready"}`; nhóm gộp = nhóm kho
có ≥ 2 bản sao; `homes = copies - merged_copies + merged_groups`; `merge_rate = round(merged_copies / copies, 2)`
(mẫu: 412 − 95 + 38 = 355; 95/412 = 0,23); `new_14d` = 14 số tin vào kho theo ngày VN; `ops_ready` = có `OPS_BOT_TOKEN`
(không trả token).

## 10. L3 — số liệu kho (`db/kho_metrics.py`, R24)

### 10.1 Schema
```sql
CREATE TABLE IF NOT EXISTS kho_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL,     -- ngày VN 'YYYY-MM-DD'
    visitor TEXT NOT NULL,                                         -- 16 hex
    kind TEXT NOT NULL CHECK (kind IN ('visit','list','detail','contact')),
    entry_id TEXT, district TEXT, price_vnd INTEGER, source TEXT, created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS idx_kho_events_day ON kho_events(day, kind);
CREATE TABLE IF NOT EXISTS kho_salts (day TEXT PRIMARY KEY, salt TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kho_request_links (
    request_id TEXT PRIMARY KEY, entry_id TEXT NOT NULL, kind TEXT NOT NULL CHECK (kind IN ('new','attach')),
    created_at REAL NOT NULL);
```
### 10.2 Ghi — `kho_metrics.record(kind, ip, user_agent, entry=None, referer=None, query=None, path=None, now=None)`
- `visitor = sha256(salt + "|" + ip + "|" + user_agent).hexdigest()[:16]`; `salt` = `secrets.token_hex(16)` mỗi ngày VN,
  tạo ở lần ghi đầu của ngày; tạo muối mới thì XOÁ muối các ngày trước. Không lưu IP, không lưu user agent, không
  `Set-Cookie` trên /kho, /api/kho*.
- User agent khớp `(?i)bot|crawl|spider|preview|facebookexternalhit|whatsapp` (gồm TelegramBot) hoặc rỗng → không ghi.
- `visit`: `GET /kho`, `GET /kho/<id>` (HTML), `source` theo 10.3. `list`: `GET /api/kho` 200. `detail`:
  `GET /api/kho/<id>` 200 (`entry_id`, `district`, `price_vnd`). `contact`: `POST /api/kho/event`
  `{"kind":"contact","id"}` (trình duyệt gọi `navigator.sendBeacon` khi bấm nút liên hệ; href t.me giữ) → 204; mục
  không trong kho → 204 không ghi; kind khác / thiếu id → 400 `bad_request`. Dùng chung giới hạn `_rate` của kho.
- `Request` của `webapp/server.py` thêm `user_agent=None`, `referer=None` (R1).
- Ghi lỗi → log, trang vẫn trả như cũ. Xoá sự kiện > 90 ngày khi tạo muối mới (Q11).
### 10.3 Nguồn vào
`utm_source` (query của `visit`) thắng referrer. Lớp: `facebook` (facebook.com, fb.com, fb.me, m./l./lm.facebook.com;
utm fb/facebook), `zalo` (zalo.me, zaloapp.com; utm zalo), `google` (google.*; utm google), `direct` (không referrer,
không utm), `other`. Referrer cùng host với `WEBAPP_URL` → bỏ qua. Nguồn của khách-ngày = `visit` đầu tiên trong ngày;
không có `visit` → `direct`. Nhãn: Facebook / Zalo / Google / Link trực tiếp / Khác.
### 10.4 Gắn nguồn kho cho yêu cầu
`kho_metrics.link_request(request_id, entry_id, kind, path=None, now=None)` (idempotent theo `request_id`). Bot khách:
(a) yêu cầu tạo từ bản nháp mở bằng `/start k_…` → `new` (`renter_drafts` thêm cột `kho_entry TEXT`; `_kho_draft` lưu
`entry["id"]`; chỗ biến bản nháp thành yêu cầu gọi `link_request(..., "new")`); (b) nút gắn căn vào yêu cầu đang mở
(`rb:kp`, `_kho_callback`) → `attach`.
### 10.5 Đọc — `kho_metrics.report(days, path=None, now=None)`, `GET /api/admin/khometrics?days=7|30`
`days` khác 7/30 → 400 `bad_request` + `error_vi`. Cửa sổ = `days` ngày VN gần nhất kể cả hôm nay. "Khách" = cặp
(ngày, visitor) (muối đổi mỗi ngày; màn ghi "lượt khách theo ngày").
```json
{"days": 30, "funnel": [{"key","label_vi","count","rate_prev"} ×7], "daily": [{"day","visitors"} ×14],
 "by_entry": [{"entry_id","line","detail","contact","rate","no_contact"}], "by_district": [{"name","detail","contact","rate"}],
 "by_price": [{"band","detail","contact","rate"}], "by_source": [{"source","label_vi","visitors","contact","rate"}]}
```
Bước (`key` / `label_vi` / đếm): `view` Xem kho = khách có `visit|list|detail`; `detail` Xem chi tiết căn = khách có
`detail`; `contact` Bấm liên hệ = khách có `contact`; `request` Tạo yêu cầu = `kho_request_links` trong cửa sổ;
`accepted` Môi giới nhận = yêu cầu đó có `renter_contact_intents` trạng thái đã nhận (tập như
`db/deal_source.released_intents`, Q12); `viewing` Đặt lịch xem = yêu cầu có lịch xem không huỷ (nối request↔viewing
qua đường DEAL30 của `deal_source`); `deal` Chốt thuê = có `deals.renter_request_id` = yêu cầu.
`rate_prev = round(count / count_trước × 100, 1)`; bước đầu hoặc bước trước = 0 → `null`.
`daily` = 14 ngày VN tới hôm nay, cũ trước. `by_entry` sắp `detail` giảm; `no_contact` = `detail >= 30` và `contact == 0`.
Mức giá: `<7tr`, `7–10tr`, `10–15tr`, `15–20tr`, `>=20tr` (cận dưới thuộc bậc trên). Không tách ngôn ngữ.

## 11. API, route, giao diện

### 11.1 Route (`webapp/server.py`, sau `/api/admin/reviews`; handler ở `webapp/api_admin.py`: đọc input → gọi → JSON)
| Method | Đường | Lượt |
|---|---|---|
| GET | `/api/admin/khoreview` (v1) | L1 |
| GET | `/api/admin/khoreview/pair` | L1 |
| POST | `/api/admin/khoreview/label` (`different`/`skip`) · `/preview` · `/publish` · `/unmerge` | L1 |
| GET | `/api/admin/khoreview/labeled` · `/api/admin/khophoto/<token>` (v1 7.1) | L1 |
| GET | `/api/admin/khostock` · `/api/admin/khoage`; POST `/api/admin/khoage/hold` | L2 |
| GET | `/api/admin/khometrics` | L3 |
| POST | `/api/kho/event` (công khai) | L3 |
Route admin: như v1 mục 7 (401 / `?demo=1` không vào / 403 `not_admin`) + nhận initData ký bằng token bot ops (OPSBOT 3.2).

### 11.2 Màn (mẫu đã duyệt; khung BotFather; route thêm vào `pages-admin.js` TRƯỚC `/admin/:group`)
| Màn | Mẫu | Đường | Nút đáy |
|---|---|---|---|
| Trang Quản trị: "Việc cần làm" (Chấm cặp kho, Tình hình kho, Tin cũ đang hỏi lại) + khối Tuổi tin + "Số liệu" | hub.html | `/admin` | không |
| Danh sách nhóm | list.html | `/admin/khoreview` | không |
| Một cặp + bảng so sánh (Chỉ hiện dòng lệch, Đặt lại theo tin hiện, Hiện tin B) | pair.html, pair-diff.html | `/admin/khoreview/:a/:b` | Bỏ qua · Khác căn · Cùng căn (3 nút: Khanh duyệt mẫu lượt 3) |
| Ảnh nhóm / so ảnh / ảnh lớn | gallery*.html, compare.html, viewer.html | lớp phủ của màn cặp | 3 nút chấm |
| Tóm tắt trường | merge.html | `/admin/khoreview/:a/:b/merge` | Sửa lựa chọn · Xem trước tin |
| Xem trước | preview.html (bỏ "Số căn"; thêm Mô tả + bản đồ) | `/admin/khoreview/:a/:b/preview` | Sửa lựa chọn · Đăng lên kho |
| Đã đăng | posted.html | thay màn xem trước | Cặp tiếp theo |
| Đã chấm gần đây | labeled.html | `/admin/khoreview/labeled` | không |
| Tình hình kho | stock.html | `/admin/khostock` | không |
| Tin cũ đang hỏi lại | old.html | `/admin/khoage` | không |
| Số liệu kho | metrics*.html | `/admin/khometrics` | không |
Lựa chọn A/B và `shown` giữ trong bộ nhớ trang (không CloudStorage, luật A6) tới khi Đăng. Bốn trạng thái (+403) theo
`st-*.html`, `metrics-*.html`. Rung theo B10. Nút ≥ 44px.

### 11.3 startapp / bản đồ trang
`kr` → `/admin/khoreview` (v1); thêm `ka` → `/admin/khoage`, `km` → `/admin/khometrics`. Cập nhật
`docs/design/navigation-2026-10-17.md` (dòng trang + bảng đếm chạm).

### 11.4 Đếm chạm (từ `/admin`)
Chấm cặp kho (1) → nhóm (2) = màn cặp. Đã chấm gần đây: Tình hình kho (1) → Xem tất cả (2). Tin cũ: 1. Số liệu: 1.
Ngoại lệ có chủ đích: Tóm tắt (3), Xem trước (4) là bước tiếp của MỘT hành động bắt đầu ở màn cặp (P1 đếm tới màn
bắt đầu hành động). Từ tin bot ops: 0 chạm tới danh sách nhóm.

## 12. Cổng kiểm cho Codex
1. `python -m pytest tests/acceptance/khoreview -q`: mọi test của lượt mình xanh (test lượt sau đỏ đúng lý do).
2. Không đổi: `tests/acceptance/kho_public`, `kho`, `dupupdate2`, `admincfg`, `opsbot`, `gmap`, `mapfix1`.
3. Tầng nhanh + (sửa server.py, db/core.py) `python -m pytest tests --ignore=tests/acceptance -n 4`.
4. R20 pregate; R26 test gần (`same_unit`, `unit_pick`, `public_stock`, `api_admin`, `kho_public`, `map_service`,
   `today`, `feat_stale`, `feat_match`, `feat_renter`, `admin_notify`).
5. Lượt có UI: cổng UI của CLAUDE.md. Test UI (node chạy `pages-admin.js`) do cổng viết ở vòng UI — CHƯA có ở đây.

## 13. Danh sách tệp
Tạo: `db/kho_review.py` (L1), `db/kho_age.py` (L2), `db/kho_metrics.py` (L3), `deploy/vps/truenest-khoreview@.service`
+ `.timer` (L1).
Sửa: `db/core.py` (1 dòng migrate), `db/same_unit.py`, `db/unit_pick.py` (v1 6.1), `db/public_stock.py` (`kho_copies`,
`_entry` → `build_entry`), `db/today.py` (`listing_age_days`), `geo/map_service.py` (`max_level`), `webapp/api_admin.py`,
`webapp/server.py`, `webapp/kho_public.py` (`forget_stock`, map, `_card`, sự kiện L3), `webapp/static/kho/kho-ui.js`,
`kho-i18n.js`, `kho-data.js` (beacon L3), `webapp/static/v2/pages-admin.js`, `api2.js`, `router.js`, `admin.css`,
`tgkit/admin_notify.py` (chỉ `reply_markup` nếu OPSBOT chưa có), `broker_clients/feat_match.py` (L2, một nhánh outbox),
`renter/feat_renter.py` + `db/renter.py` (L3 gắn nguồn), `deploy/vps/README.md`, `docs/design/navigation-2026-10-17.md`.
Không đụng: `db/same_home.py`, `db/listings.py`, `media/photo_store.py`, `photo_embeddings` (LF2), `deploy/vps/ops_bot/`,
`bot.py`, luật cùng-MG.

## 14. Test chấp nhận theo lượt
Đo 21/11 trên nhánh (main 50354c7a = có OPSBOT), `BOT_DB_PATH=C:/tmp/khoreview2_accept.db python -m pytest
tests/acceptance/khoreview -q`: **92 test, 91 đỏ, 1 xanh, 0 lỗi thu thập, 34 giây** (đo lại sau quyết định Q2/Q5).
| Lượt | Tệp | Số test | Đỏ hôm nay | Lý do đỏ |
|---|---|---|---|---|
| L0b | khodate/test_khodate.py | 23 | 6 | 6 ca ngày ISO bị `_LONG_DIGITS` xoá; 17 xanh = ca SĐT vẫn bị lọc + ngày dạng `/` (lưới an toàn, phải giữ xanh) |
| L1 | test_queue.py | 10 | 9 | `db.kho_review` chưa có (1 xanh = test_fixture_reaches_the_maybe_rule, kiểm dữ liệu mẫu, xanh là đúng) |
| L1 | test_digest.py | 13 | 13 | `db.kho_review` chưa có |
| L1 | test_notify.py | 7 | 7 | `db.kho_review` chưa có; `send_sync()` chưa nhận `reply_markup` |
| L1 | test_api.py | 16 | 16 | route admin 404, `db.kho_review` chưa có, `same_unit_groups(human_labels=)` chưa có |
| L1 | test_pair.py | 8 | 8 | `GET /api/admin/khoreview/pair` 404 |
| L1 | test_publish.py | 19 | 19 | route preview/publish/unmerge/labeled 404; mục kho chưa có `description`, `map`, `moved_from`; nhóm luật F chưa bổ sung (D33). `test_rule_merged_home_never_crosses_locked_fields` cần KHODATE xanh trước |
| L2 | test_age.py | 10 | 10 | `db.kho_age` chưa có; `/api/admin/khoage`, `/khostock` 404 |
| L3 | test_metrics.py | 9 | 9 | `db.kho_metrics` chưa có; `POST /api/kho/event` 401 (route chưa có) |
Lượt L1 xong khi 73 test L1 xanh (test L2/L3 còn đỏ đúng lý do). Cổng mục 12 ý 2 (kho_public, dupupdate2, opsbot…)
phải xanh không đổi.

## 15. Câu hỏi mở (mặc định đã chọn, không chặn)
| # | Câu hỏi | Mặc định |
|---|---|---|
| Q1 | 5 nhóm / 3 ngày (v1) | giữ |
| Q2 | Bổ sung trường trống + gộp ảnh có áp cho căn luật `sure` tự gộp? | **ĐÃ QUYẾT 21/11: CÓ** (D33) |
| Q3 | Nhãn người áp cả trang khách thuê (`renter_stock`, `renter_offers`)? | chỉ /kho (v1) |
| Q4 | Đưa `view`, `foreigner_ok`, `ev_policy`, `lease_type` lên /kho (không lộ địa chỉ) để chọn được? | chưa — mẫu có "Xe điện" bổ sung nhưng /kho chưa hiện trường này |
| Q5 | "Hiện tin B" đổi id `/kho/<id>` và mã `k_` | **ĐÃ QUYẾT 21/11: link cũ tự chuyển** (D32, 7.7) |
| Q6 | Nhắc sau 2 ngày quá ngưỡng (ngày 16), ẩn sau nhắc 3 ngày (ngày 19) | 2 ngày |
| Q7 | Trái nhau khi hai câu trả lời cách ≤ 7 ngày; Khanh "Hiện lại" | 7 ngày + nút |
| Q8 | Dòng "Bản đồ: ghim cách nhau 40 m" của mẫu | bỏ ở L1 (cần toạ độ từng tin; vị trí là trường nhạy) |
| Q9 | Một MG báo Đã thuê thì hỏi ngay các MG còn lại của căn? | không (theo luồng tuổi tin) |
| Q10 | Mô tả /kho bản en: dịch sẵn (`db/translations.py`) hay nguyên văn? | nguyên văn đã xác nhận ở L1 |
| Q11 | Giữ sự kiện kho bao lâu? | 90 ngày |
| Q12 | "Môi giới nhận" = trạng thái nào của `renter_contact_intents`? | tập của `deal_source.released_intents` |
| Q13 | Ngưỡng "nhiều xem, không ai liên hệ" | ≥ 30 khách xem chi tiết, 0 liên hệ |

## 16. Chỗ đặc tả bất đồng với mẫu / quyết định (nói thẳng)
1. **(Khanh đã chọn mức phường 21/11, D34)** **Bản đồ /kho "như /s/"**: /s/ cho mức toà nhà (zoom 17) và link Google Maps có tên toà/đường (`geo/map_geo.py:252-272`).
   /kho ai cũng mở, D13 cấm đường/toà, test kho_public cấm "Bach Dang". Đặc tả cho mức phường. Muốn mức toà phải bỏ D13.
2. **Mẫu xem trước có "Số căn 12A05", tóm tắt có "Monarchy B · Bạch Đằng"**: số căn + toà = địa chỉ; không lên /kho
   (chỉ so ở màn admin). Ghi chú mẫu "Trang thật không có mục mô tả" đã lỗi thời theo G.
3. **"Khách riêng 30 ngày" của mẫu**: muối đổi mỗi ngày (I) nên không đếm được một người qua nhiều ngày; số 30 ngày là
   tổng lượt khách-ngày, luôn ≥ số người thật. Muốn "người riêng 30 ngày" phải giữ muối 30 ngày (kém riêng tư hơn).
4. **Khối lượng chấm chưa đo được**: v1 mục 1 đo DB dev = 0 cặp `maybe` (2 môi giới); ước Nhà Tốt ~6,7 cặp/100 tin.
   L1 chưa có ca thật để thử cho tới khi bot thử có ≥ 5 môi giới — thiếu bằng chứng, không phải "ít việc".
5. **Nhắc tin cũ chạm bot môi giới** (đóng băng 11/11): "nhắc 1 lần" bằng tin bot không tránh được; một nhánh outbox,
   dùng lại nút `stale:*`.
6. **Mẫu stock.html "Sẽ ẩn trong 3 ngày = 19" + "Đang chờ = 102 = 71 + 31"**: 102 gồm cả tin >30 ngày đã nhắc/ẩn; đặc
   tả tách `waiting` / `will_hide` / `hidden_stale` không chồng nhau, nên số trên màn thật sẽ khác cách cộng của mẫu.

7. **(Khanh 21/11: lượt riêng KHODATE trước L1, D35, mục 17)** **/kho đang mất ngày trống**: `public_stock._clean` coi "2026-12-01" là số điện thoại (regex 8+ chữ số có gạch),
   nên mọi mục kho có `available_from: null`. Trường này lại là trường KHOÁ của D19 ("ngày trống luôn theo tin hiện")
   — trên /kho nó không hiện. Đề xuất một lượt nhỏ riêng: `_clean` bỏ qua `available_from` + test kho_public.

## 17. Lượt KHODATE (trước L1) — ngày trống lên /kho
Hiện trạng đo được: `db/public_stock.py:29 _LONG_DIGITS = r"\d[\d .\-]{6,}\d"` khớp "2026-12-01" (có gạch) → mọi
mục kho `available_from: null`, câu nổi bật có ngày ISO bị bỏ. "01/12/2026", "1/12" không khớp (dấu `/` ngoài lớp ký
tự) nên đang lọt đúng.
Sửa (chỉ `db/public_stock.py`, R1): `_clean` bỏ các mẩu ngày khỏi chuỗi TRƯỚC khi tìm số dài — ngày =
`\d{4}-\d{1,2}-\d{1,2}` (năm 20xx), `\d{1,2}/\d{1,2}(/\d{2,4})?`; còn lại có số dài (≥ 8 chữ số tính cả dấu cách/chấm/
gạch, gồm `+84`) → bỏ cả chuỗi như cũ. Không đổi gì khác (không đổi luật số điện thoại, không đổi trường nào lên kho).
Test: `tests/acceptance/khodate/test_khodate.py` (ngày nhiều dạng, SĐT thật vẫn bị lọc: 09xx, +84, chấm/cách/gạch, 8 chữ
số liền; chuỗi lẫn ngày + SĐT bị bỏ). Cổng: `tests/acceptance/kho_public/` xanh không đổi.

---

# Phụ lục A — đặc tả v1 (a98f4cff, nguyên văn, làm lịch sử; v2 thắng khi khác)

# KHOREVIEW — cặp kho "không chắc" gửi chủ dự án chấm (đặc tả cho Codex, 21/11/2026)

Gốc: origin/main 1211b135. Người viết: Opus (đặc tả + test chấp nhận). Người code: Codex.
Test chấp nhận: `tests/acceptance/khoreview/` (R21: không sửa, không skip; làm xanh bằng code sản phẩm).
Đọc trước: `D:\TrueNest\codex_rules.md` (R1–R26), `db/same_home.py`, `db/same_unit.py`, `db/unit_pick.py`,
`db/public_stock.py`, `webapp/api_admin.py`, `webapp/kho_public.py`, CLAUDE.md repo mục "Thiết kế giao diện".

## 0. Quyết định (R10) — nguồn và test mã hoá

| # | Quyết định | Ai / khi nào | Test |
|---|---|---|---|
| D1 | Kho chỉ gộp `sure`; mọi cặp KHÁC môi giới mà `judge_same_home` cho `maybe` vào hàng chờ chấm | Khanh 21/11 | test_queue.py::test_maybe_cross_broker_pair_enters_queue, ::test_sure_pair_never_enters, ::test_same_broker_pair_never_enters |
| D2 | Chừa chỗ cho cặp late fusion (LF2/LF3) vào cùng hàng chờ, không phụ thuộc LF | Khanh 21/11 | test_queue.py::test_offer_pairs_from_late_fusion_keeps_its_source |
| D3 | Gom đủ 5 NHÓM chờ chấm mới gửi 1 tin (tóm tắt + nút mở dashboard qua startapp) | Khanh 21/11 | test_digest.py::test_four_groups_do_not_send, ::test_five_groups_send_one_message |
| D4 | MẶC ĐỊNH điều phối (Khanh có thể đổi): chưa đủ 5 mà ca cũ nhất chờ > 3 ngày vẫn gửi; không gửi lại nhóm đã báo | điều phối 21/11 | test_digest.py::test_three_day_rule, ::test_no_resend |
| D5 | "Nhóm" = thành phần liên thông của cạnh chờ chấm (mục 3); đếm 5 theo nhóm, không theo cặp | Khanh 21/11 | test_digest.py::test_count_is_groups_not_pairs |
| D6 | Kênh gửi: bot admin MỚI "TrueNest Web" (Khanh tạo qua BotFather, chưa có token), token riêng `ADMIN_BOT_TOKEN` trong `/etc/truenest/<env>.env`; một hàm `notify_admin(text, button_text, url)`; thiếu token → ghi log, không gửi, không lỗi; tin chỉ có nút URL mở mini app MÔI GIỚI (startapp màn chấm), không web_app; bot admin lượt này chỉ gửi, không nhận lệnh (không dịch vụ polling); bot môi giới KHÔNG thêm dòng nào | điều phối 21/11 (chốt lần 2) | test_notify.py::* |
| D7 | Dashboard trong khu admin mini app môi giới; máy chủ kiểm ADMIN_TELEGRAM_ID qua initData; người khác 403 | Khanh 21/11 | test_api.py::test_no_initdata_401, ::test_non_admin_403 |
| D8 | Hiện ảnh hai bên, giá/PN/diện tích/quận/đường; KHÔNG số nhà, KHÔNG SĐT; lý do máy nghi; nút Cùng căn / Khác căn / Bỏ qua | Khanh 21/11 | test_api.py::test_payload_has_no_house_number_or_phone, test_digest.py::test_message_has_no_house_number_or_phone |
| D9 | Cùng căn → kho gộp cặp đó (ghi đè luật). Khác căn → kho không bao giờ gộp cặp đó, kể cả khi luật sau này nói sure (nhãn người thắng luật) | Khanh 21/11 (đề xuất điều phối, ghi rõ ở đây) | test_api.py::test_label_same_merges_kho, ::test_label_different_blocks_merge_even_when_rule_turns_sure |
| D10 | Nhãn lưu bảng riêng có thời điểm; dùng làm dữ liệu huấn luyện sau; KHÔNG dùng làm bộ giữ riêng LF3 | Khanh 21/11 | test_api.py::test_relabel_keeps_history |
| D11 | Tin đổi ảnh/giá sau khi chấm: nhãn vẫn giữ; một bên bị xoá thì nhãn không còn tác dụng (vẫn giữ dòng để huấn luyện) | đề xuất điều phối | test_api.py::test_label_different_blocks_merge_even_when_rule_turns_sure, test_queue.py::test_deleted_listing_pair_leaves_queue |
| D12 | Không đổi luật cùng-môi-giới (`_DupContext.judge_pair` / `find_duplicate_listing`), không đổi luật F; luồng cùng MG vẫn hỏi MG như cũ | Khanh 21/11 | gate: tests/acceptance/dupupdate2/test_l1_equiv.py + tests/acceptance/kho_public/ phải xanh không đổi |
| D13 | Quyết định cũ còn hiệu lực: kho chỉ tin điểm > 65, đủ 12 trường, MG không bị khoá, hiện bản giá thấp nhất (17/11); không SĐT/link/đường/toà trên trang công khai | Khanh 17/11 | tests/acceptance/kho_public/ (không đổi) |
| D14 | Mỗi màn có 4 trạng thái; màu chỉ qua tokens.css; ≤ 2 chạm từ trang Quản trị; cập nhật bản đồ trang | CLAUDE.md repo | cổng UI ở lượt dựng màn (không phải lượt này) |

## 1. Số đo (đã chạy 20/11, DB dev `D:\TrueNest\TrueNestAssistant\broker_bot.db`, mở `mode=ro`)

Script: `C:\Users\quock\AppData\Local\Temp\claude\31727a722ea7b931\7ed05b51-608c-4915-8a73-d5811c7a0f23\scratchpad\measure_maybe.py`
(dựng `same_unit.Snapshot` trên kết nối chỉ đọc, chạy `judge_same_home` cho mọi cặp chung ít nhất 1 ảnh gần).

| Tập | Số tin | Cặp chung ảnh | sure | maybe | different |
|---|---|---|---|---|---|
| Đủ điều kiện kho (`public_stock.eligible`) | 30 (29 có mã ảnh) | 4 | 0 | 0 | 4 |
| Tin sống (submitted) | 320 (309 có mã ảnh) | 30 | 0 | 0 | 30 |

- DB dev chỉ có **2 môi giới** (304 tin của tài khoản thử 9119079238, 22 tin của 8214732977), tin tạo 16/10 → 14/11.
  30 cặp chung ảnh đều `different` vì cùng môi giới. **Số ca/ngày trên DB dev = 0**, và con số 0 này là do dữ liệu
  (gần như một môi giới), không nói gì về bản thật. Nhãn: đã xác minh (0 trên dev); thiếu bằng chứng (bản thật).
- Ước lượng thay thế từ đo Nhà Tốt (`.coord/photohash/same-unit-measure.md` mục 3/4): 8.076 tin của 1.331 tài khoản
  có **545 cặp "1 ảnh chung, không đủ điều kiện phụ"** (= đúng định nghĩa `maybe` của luật F) → **~6,7 cặp maybe
  / 100 tin** ở mật độ môi giới của Nhà Tốt; trên mẫu mắt chỉ 2/6 cặp loại này là cùng căn. Khoảng thời gian của bộ
  Nhà Tốt không ghi trong tài liệu đó, nên **chưa quy được ra ca/ngày**. Công thức dùng khi có số thật:
  ca maybe/ngày ≈ 0,067 × số tin mới/ngày (trần trên; TrueNest lúc đầu ít môi giới chung toà hơn Nhà Tốt).
  Ví dụ: 50 tin mới/ngày → ≤ ~3 cặp/ngày → nhóm 5 đầy sau ~2 ngày; luật 3 ngày ít khi kích hoạt.
- Việc đo lại khi bot thử có ≥ 5 môi giới thật: chạy lại script trên DB VPS staging (chỉ đọc).

## 2. Chọn lúc quét: job định kỳ trong bot môi giới, mỗi giờ (lý do)

`public_stock` không có bảng cache: mỗi lần gọi đọc lại mọi mã ảnh (`Snapshot`), `webapp/kho_public.py` giữ kết quả
5 phút trong bộ nhớ. Không quét lúc lưu/cập nhật tin vì:
1. Nhãn `maybe` phụ thuộc cả tin THỨ BA: một ảnh thành "ảnh chung" khi ≥ 3 môi giới giữ nó (`common_cross_broker`),
   nên một cặp có thể xuất hiện/biến mất khi không bên nào được lưu.
2. Tin ra/vào điều kiện kho khi điểm chất lượng đổi, môi giới bị khoá, tin hết hạn — nhiều đường ghi, đường lưu tin
   là luồng môi giới đã đóng băng (11/11); thêm móc vào đó là rủi ro không cần.
3. Chỉ cần độ trễ cỡ giờ (gửi theo lô 5 nhóm, chờ tới 3 ngày).

→ Vì bot môi giới KHÔNG thêm dòng nào (D6), quét + gửi chạy bằng một lệnh riêng
`python -m db.kho_review tick` (= `scan()` rồi `run_digest(admin_notify.notify_admin)`, in một dòng tóm tắt, mã thoát 0
cả khi không gửi; lỗi DB/mạng → log + mã 1). Trên VPS gọi bằng systemd timer mẫu `truenest-khoreview@.timer` mỗi giờ
(`OnCalendar=hourly`, `RandomizedDelaySec=300`, `Persistent=true`) + `truenest-khoreview@.service` (`Type=oneshot`,
cùng `EnvironmentFile=/etc/truenest/%i.env`, `User=truenest`, `Slice=truenest-%i.slice`, `ReadWritePaths=/var/lib/truenest/%i`
và các dòng khoá như `truenest-bot@.service`). Bật: `systemctl enable --now truenest-khoreview@staging.timer`.
Windows (bot chạy song song tới khi chuyển hẳn VPS): không chạy (câu hỏi mở Q3). Chi phí mỗi lần: một `Snapshot` +
chỉ mục băng trên tập ứng viên (bằng một lần mở /kho). Nhiều lần chạy chồng nhau: `tick` giữ khoá
`BEGIN IMMEDIATE` khi ghi; gửi trùng bị chặn vì `mark_notified` chỉ đánh dấu cặp còn `notified_at IS NULL` và `run_digest`
đọc lại trong cùng giao dịch trước khi gửi (cùng lắm gửi lặp một lần nếu hai tiến trình chạy cùng giây — chấp nhận).

Tập ứng viên của quét = đúng tập vào kho: tin `submitted`, môi giới `user_id > 0`, `public_stock.eligible(listing)`,
trừ môi giới bị khoá (`unit_pick.banned_brokers`). Tách phần chọn này khỏi `public_stock.public_stock()` thành
`public_stock.kho_copies(conn, path)` (trả `[(broker_id, listing)]` đúng như hiện nay, R1: `public_stock()` gọi lại nó,
đầu ra byte-for-byte như cũ) để quét và trang dùng một luật.

## 3. Định nghĩa

- **Cặp**: hai tin khác môi giới, khoá `(a_id, b_id)` với `a_id < b_id` (so chuỗi). Cặp cùng môi giới không bao giờ vào.
- **Cặp chờ chấm** = dòng `kho_review_pairs.state='open'` VÀ không có nhãn hiện hành (mục 4) — lọc nhãn lúc đọc, để
  một nhãn ghi giữa lúc job quét vẫn có hiệu lực ngay.
- Nguồn cặp (`source`): `rule` (judge = `maybe`), `lf` (late fusion vùng xám, LF gọi `offer_pairs`), `conflict`
  (cạnh `sure` bị từ chối vì mâu thuẫn với nhãn Khác căn, mục 6.4).
- Quét bỏ qua cặp `maybe` mà hai đầu ĐÃ cùng một nhóm kho (nối qua các cạnh sure/nhãn Cùng căn): không cần hỏi.
- **Nhóm** = thành phần liên thông của đồ thị có đỉnh = tin, cạnh = các cặp chờ chấm. Một nhóm 3 tin nối A–B, B–C là
  MỘT nhóm. `id` nhóm = `"g_" + sha1(",".join(sorted(listing_ids)))[:12]` (chỉ để hiển thị; nhãn luôn theo cặp).
- **Nhóm mới (chưa báo)** = nhóm có ít nhất một cặp `notified_at IS NULL`. Nhóm đã báo mà có thêm cặp mới → lại là
  nhóm mới (có việc mới cho Khanh).
- **Tuổi nhóm** = `now - min(first_seen)` của các cặp chưa báo trong nhóm.

## 4. Schema (module mới `db/kho_review.py`, hàm `_migrate_kho_review(conn)`)

```sql
CREATE TABLE IF NOT EXISTS kho_review_pairs (
    a_id TEXT NOT NULL, b_id TEXT NOT NULL,          -- a_id < b_id
    source TEXT NOT NULL,                             -- 'rule' | 'lf' | 'conflict'
    diff TEXT NOT NULL DEFAULT '[]',                  -- JSON ['district','bedrooms','area'] lúc quét gần nhất
    score REAL,                                       -- điểm LF (NULL với rule)
    state TEXT NOT NULL DEFAULT 'open',               -- 'open' | 'gone'
    first_seen REAL NOT NULL, last_seen REAL NOT NULL,
    notified_at REAL,                                 -- lúc đã nằm trong một tin gửi Khanh
    PRIMARY KEY (a_id, b_id));
CREATE TABLE IF NOT EXISTS kho_review_labels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    a_id TEXT NOT NULL, b_id TEXT NOT NULL,
    label TEXT NOT NULL,                              -- 'same' | 'different' | 'skip'
    labeled_by INTEGER NOT NULL, labeled_at REAL NOT NULL,
    source TEXT,                                      -- source của cặp lúc chấm
    snapshot TEXT NOT NULL DEFAULT '{}',              -- JSON hai bên lúc chấm: broker_id, giá, PN, m², quận, mã ảnh, verdict luật
    superseded_at REAL);                              -- NULL = nhãn hiện hành
CREATE INDEX IF NOT EXISTS idx_kho_review_labels_pair ON kho_review_labels(a_id, b_id, superseded_at);
```
- **db/core.py: một dòng** trong `init_db`, cạnh `_migrate_stale_review`:
  `from .kho_review import _migrate_kho_review; _migrate_kho_review(conn)`. Phiên LF2 cũng thêm bảng
  `photo_embeddings` vào db/core.py: hai thay đổi độc lập, thứ tự nào cũng được, điều phối xếp merge (xung đột chỉ là
  hai dòng kề nhau).
- Bảng chưa có (DB cũ chưa init) → mọi hàm đọc trả mặc định an toàn: không nhãn, hàng rỗng (R14).
- Nhãn là dữ liệu huấn luyện về sau; docstring module ghi rõ: KHÔNG dùng `kho_review_labels` làm bộ giữ riêng LF3.

## 5. Hàm dùng chung (R24: tất cả trong `db/kho_review.py`, không import telegram/webapp)

| Hàm | Việc |
|---|---|
| `scan(path=None, now=None) -> {"open": int, "new": int, "gone": int}` | Dựng tập ứng viên (mục 2), tìm cặp `maybe` khác MG (cùng chỉ mục băng như `same_unit_groups`), tính `diff`, upsert `open` (giữ `first_seen`, `notified_at`), cặp `rule`/`conflict` không còn thấy → `gone`; cặp `lf` chỉ thành `gone` khi một bên rời tập ứng viên. Ghi thêm cặp `conflict` từ mục 6.4. `now` mặc định `time.time()`. |
| `offer_pairs(pairs, source="lf", path=None, now=None)` | Cho LF: `pairs = [(a_id, b_id, score)]`; bỏ cặp cùng MG, cặp có nhãn hiện hành; upsert như trên. |
| `open_groups(path=None) -> [group]` | Nhóm chờ chấm, sắp theo tuổi (cũ trước). group = `{"id", "listing_ids", "pairs": [{"a","b","source","diff","score"}], "first_seen", "notified"}`. |
| `review_payload(path=None, photo_token=None, now=None) -> dict` | Dữ liệu cho API GET (mục 7.1), chỉ trường cho phép. |
| `set_label(admin_id, a_id, b_id, label, path=None, now=None) -> {"label","changed"}` | Kiểm admin (`config.ADMIN_TELEGRAM_ID`), kiểm nhãn, ghi; lỗi → `KhoReviewError(code, text_vi, status)`. |
| `current_labels(ids, conn) -> {(a,b): label}` | Nhãn hiện hành (same/different) giữa các id cho trước; bảng thiếu → `{}`. |
| `digest_due(path=None, now=None) -> None | {"text","button_text","url","pair_keys","groups"}` | Luật gửi (mục 8). |
| `mark_notified(pair_keys, path=None, now=None)` | Ghi `notified_at`. |
| `run_digest(send, path=None, now=None) -> bool` | `d = digest_due()`; không có → False; `ok = send(d["text"], d["button_text"], d["url"])`; ok → `mark_notified`; trả ok. Gửi lỗi → không đánh dấu, lần sau gửi lại. |
| `main(argv) -> int` | CLI: `["tick"]` = `scan()` + `run_digest(tgkit.admin_notify.notify_admin)` trên `config.DB_PATH`, `now=time.time()`; in một dòng tóm tắt; trả 0 (cả khi không gửi / thiếu token), 1 khi lỗi DB; `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`. |
| `diff_fields(a, b) -> list` | `'district'` khi quận rỗng/khác (sau `same_unit._district`), `'bedrooms'` khi PN rỗng/khác, `'area'` khi thiếu hoặc lệch > 10%. Đúng thứ tự đó. |

Hằng (mặc định điều phối, Khanh đổi được): `GROUP_BATCH = 5`, `MAX_WAIT_SECONDS = 3 * 86400`, `START_CODE = "kr"`.

**Bot = web**: không có hành vi chấm nào trong bot nào. Bot môi giới không đổi; bot admin chỉ là kênh gửi. Mọi luật nằm trong `db/kho_review.py`;
`webapp/api_admin.py` chỉ đọc input, gọi hàm, trả JSON.

## 6. Nhãn vào luật gộp của kho

### 6.1 Chỗ sửa
`db/same_unit.py::same_unit_groups(listing_ids, path=None, human_labels=False)` — tham số mới, mặc định giữ y hành vi cũ
(R1). `db/unit_pick.py::lowest_price_units(copies, pinned=(), path=None, human_labels=False)` chuyển tiếp tham số.
`db/public_stock.py::public_stock()` gọi `lowest_price_units(..., human_labels=True)`. Trang khách thuê (renter_stock,
renter_offers) CHƯA dùng nhãn (câu hỏi mở Q2). Không đụng `same_home.py`, `_judge_cross_broker`, `_DupContext`.

### 6.2 Thuật toán khi `human_labels=True`
1. Đọc `current_labels(ids, conn)` (chỉ `same`/`different`, bỏ `skip`; nhãn có một bên `status='deleted'` không tác dụng).
2. `cannot` = tập cặp `different`. Union-find giữ danh sách thành viên mỗi gốc; `merge(x, y)` bị TỪ CHỐI nếu tồn tại
   (m1, m2) ∈ `cannot` với m1 thuộc nhóm x, m2 thuộc nhóm y.
3. Hợp các cạnh `same` của người trước (theo `labeled_at`, rồi khoá cặp), rồi các cạnh `sure` của luật F theo thứ tự
   khoá cặp tăng dần. Cạnh sure trùng với một cặp `different` bị bỏ. Cạnh `same` không cần chung ảnh (ảnh có thể đã đổi).
4. Thứ tự nhóm trả về như cũ ("theo id đầu tiên").
5. Không có nhãn nào → kết quả trùng khớp `human_labels=False` (gate: test_l1_equiv + kho_public không đổi).
Hàm phụ `same_unit.constrained_groups(ids, path=None) -> (groups, refused)` trả thêm các cạnh sure bị từ chối;
`same_unit_groups(human_labels=True)` gọi nó và bỏ `refused`; `scan` dùng `refused` để ghi cặp `conflict`.

### 6.3 Chấm và các ca biên
| Ca | Xử lý |
|---|---|
| Thứ tự a/b trong body | không quan trọng: máy chủ chuẩn hoá về `a_id < b_id` trước mọi kiểm tra |
| Chấm hai lần, cùng nhãn | 200 `changed=false`, không thêm dòng |
| Chấm lại nhãn khác | dòng cũ `superseded_at=now`, thêm dòng mới; nhãn mới thắng; lịch sử giữ đủ |
| Bỏ qua | nhãn `skip`: cặp rời hàng chờ, không đổi kho, không đếm vào tin gửi; chấm lại được |
| Cặp cùng môi giới | 400 `same_broker` |
| Cặp chưa từng vào hàng chờ và chưa có nhãn | 404 `not_found` |
| Một bên đã xoá (`status='deleted'`) | 409 `gone`; nhãn cũ (nếu có) giữ dòng, hết tác dụng |
| Tin rời điều kiện kho (điểm ≤ 65, MG bị khoá) | quét đánh `gone`, không hiện; nhãn giữ, có lại tác dụng khi tin vào lại kho |
| Tin đổi ảnh/giá sau khi chấm | nhãn giữ nguyên (D11); dashboard mục "Đã chấm" về sau có thể báo "đã đổi sau khi chấm" (ngoài lượt này) |
| `label` không thuộc same/different/skip, thiếu a/b | 400 `bad_request` kèm `error_vi` |

### 6.4 Mâu thuẫn bắc cầu
- **Giữa các nhãn người** (A=B, B=C đã chấm, giờ chấm A≠C; hoặc A≠C có sẵn, giờ chấm B=C khi A=B): `set_label` kiểm
  bao đóng của nhãn người; nhãn mới làm hai đầu của một cặp `different` rơi vào cùng nhóm `same` → TỪ CHỐI 409
  `conflict`, trả `with: [[a,b,label]...]` các nhãn gây mâu thuẫn; Khanh phải đổi một nhãn trước. Không tự sửa.
- **Giữa nhãn người và luật** (luật sure A–B, B–C; người A≠C): mục 6.2 bỏ cạnh làm hợp A với C (cạnh nào bị bỏ do
  thứ tự khoá cặp, tất định). Quét ghi cạnh bị bỏ vào hàng chờ với `source='conflict'`, Khanh chấm cạnh đó là xong.

## 7. API (webapp/api_admin.py + 3 route ở webapp/server.py, sau các route /api/admin/reviews)

Mọi route: `signed=bool(r.auth_user)`; không initData → 401 `unauthorized`; `?demo=1` không vào được; không phải admin
→ 403 `not_admin` (dùng `_NO_DEMO`, `_NOT_ADMIN`, `_is_admin` sẵn có).

7.1 `GET /api/admin/khoreview` → 200
```json
{"groups": [{"id": "g_…", "first_seen": 0, "notified": false,
  "listings": [{"id": "…", "broker_name": "tên công khai", "price_vnd": 12000000, "price_text": "12tr",
                "bedrooms": 2, "property_type": "apartment", "area_m2": 65, "district": "Hải Châu",
                "street": "Bach Dang", "photos": ["/api/admin/khophoto/<token>" hoặc web_url, …]}],
  "pairs": [{"a": "…", "b": "…", "source": "rule", "diff": ["district"], "reason_vi": "Chung 1 ảnh; lệch quận"}]}],
 "open_pairs": 1, "labeled": 0}
```
- Trường cho phép của mỗi tin: đúng danh sách trên. KHÔNG `raw_text`, `primary_phone`, `phone`, `zalo`, `location`,
  `building_name`, `private_note`, link. `street` = `parsed.street` bỏ số nhà đầu chuỗi (regex
  `^\s*(?:số\s*)?\d+[\w/\-]*\s*,?\s*` không phân biệt hoa thường); còn chuỗi ≥ 8 chữ số → `None` (như `public_stock._clean`).
- `broker_name` = `renter_offers.public_broker_name` (như kho).
- `price_text` = `core.utils.fmt_price` (R15).
- `reason_vi`: `rule` → "Chung 1 ảnh; lệch " + nối ", " của {"district":"quận","bedrooms":"số phòng ngủ","area":"diện tích"};
  `lf` → "Ảnh gần giống (điểm %.2f)"; `conflict` → "Luật nói cùng căn nhưng mâu thuẫn với nhãn Khác căn đã chấm".
- Ảnh: `web_url` nếu có; ảnh chỉ có `telegram_file_id` → `/api/admin/khophoto/<token>`; token HMAC
  (khoá riêng `b"TrueNest kho review photo"` + BOT_TOKEN), payload `{l: listing_id, e: entry_id, x: hết hạn}`, TTL 1 giờ.
  Hàm ký/kiểm đặt trong `db/kho_review.py` (KHÔNG sửa `media/photo_store.py` — tệp của LF2). Route
  `GET /api/admin/khophoto/<token>` thêm cạnh `/api/tgphoto/` trong `do_GET` của server.py: token sai → 404, hết hạn → 410,
  tin đã xoá hoặc entry không còn → 404; lấy ảnh qua `photos._get_file_path/_download_file` như `_broker_tgphoto`.
  (Thẻ `<img>` không gửi được initData nên token là cổng; token chỉ phát cho admin trong 7.1.)

7.2 `POST /api/admin/khoreview/label` body `{"a","b","label"}` → 200 `{"label","changed"}` / 400 / 404 / 409 (mục 6.3).
Sau khi ghi thành công, handler gọi `kho_public.forget_stock()` (hàm mới, chỉ xoá `_cache`, không xoá bộ đếm giới hạn)
để /kho thấy nhãn ngay thay vì chờ 5 phút.

## 8. Tin gửi Khanh

### 8.1 Luật gửi (`digest_due`)
- G = các nhóm mới (mục 3). Gửi khi `len(G) >= GROUP_BATCH` HOẶC (`len(G) >= 1` và tuổi nhóm cũ nhất `>= MAX_WAIT_SECONDS`).
- `ADMIN_TELEGRAM_ID` = 0 hoặc `BOT_USERNAME` rỗng → `None` (không gửi, log cảnh báo ở job).
- Tin liệt kê tối đa 5 nhóm cũ nhất, nhưng đánh dấu đã báo TẤT CẢ cặp của mọi nhóm trong G (Khanh mở dashboard thấy hết).

### 8.2 Câu chữ (tiếng Việt, chữ thường không parse_mode; R8: test trích đúng các mẫu dưới)
```
Kho: {g} nhóm tin cần chấm cùng căn hay khác căn ({p} cặp).
Nhóm cũ nhất chờ từ {dd/mm}.

{i}. {bên} ↔ {bên}[ ↔ {bên}][ +{k} tin] · {lý do}
…
[… và {r} nhóm nữa]
```
- `{g}` = số nhóm trong G, `{p}` = số cặp chờ chấm của G, `{dd/mm}` = `vntime.fmt(min first_seen, "%d/%m")` (giờ Việt
  Nam, R12).
- `{bên}` = `"{price_text} · {n}PN · {m²}m² · {quận}"` (studio → "Studio"; trường thiếu thì bỏ phần đó). KHÔNG đường,
  số nhà, toà, SĐT, tên môi giới trong tin Telegram. Tối đa 3 bên mỗi dòng.
- Thứ tự: nhóm cũ trước (min `first_seen`), bằng nhau thì theo id tin nhỏ nhất; các bên trong dòng theo `listing_ids`
  đã sắp (so chuỗi). Cùng thứ tự đó cho `open_groups()` và API.
- `{lý do}` = `reason_vi` của cặp cũ nhất trong nhóm, viết thường chữ đầu ("chung 1 ảnh; lệch quận").
- Nút: một nút URL, chữ `Mở trang chấm`, url `https://t.me/{BOT_USERNAME}?startapp=kr` (BOT_USERNAME = bot môi giới,
  vì dashboard nằm trong mini app môi giới). Không `web_app`, không `callback_data`.

### 8.3 Hàm gửi: `tgkit/admin_notify.py::notify_admin(text, button_text, url) -> bool` (tệp mới)
- Token: `os.environ.get("ADMIN_BOT_TOKEN")`, đọc LÚC GỌI (không đọc lúc import). Thiếu token hoặc
  `config.ADMIN_TELEGRAM_ID` = 0 → `log.warning` (không in token) và trả False, không gọi mạng, không ném lỗi.
- Gọi `https://api.telegram.org/bot<ADMIN_BOT_TOKEN>/sendMessage` bằng `urllib.request.urlopen(request, timeout=10)`
  (gọi qua module `urllib.request`, không `from urllib.request import urlopen`, để test bắt được), JSON:
  `{"chat_id": ADMIN_TELEGRAM_ID, "text": text, "disable_web_page_preview": true,
    "reply_markup": {"inline_keyboard": [[{"text": button_text, "url": url}]]}}`. Trả True khi body `ok`; lỗi mạng/HTTP
  → log + False (lần tick sau gửi lại vì chưa `mark_notified`).
- Không bao giờ dùng `TELEGRAM_BOT_TOKEN` (bot môi giới) hay `OPS_BOT_TOKEN`. Không có handler, polling, callback.
- Khanh phải bấm Start ở bot "TrueNest Web" một lần (Telegram chặn bot nhắn trước người chưa từng mở chat);
  ghi vào `deploy/vps/README.md` cùng dòng `ADMIN_BOT_TOKEN=` trong `deploy/vps/env.example`.
- Nút URL `https://t.me/{BOT_USERNAME}?startapp=kr` mở mini app của bot MÔI GIỚI (nơi có dashboard và initData của
  Khanh), dù tin nằm trong chat của bot admin.
- Ước tính dòng code: `admin_notify.py` ~35, CLI `tick` ~20, hai unit systemd ~45, README/env.example ~8.

## 9. Màn dashboard (mô tả để phiên khác dựng mẫu cho Khanh duyệt — lượt này KHÔNG dựng)

Theo khung BotFather, token màu, 3 phông; thêm route vào `webapp/static/v2/pages-admin.js` TRƯỚC `/admin/:group`.

9.1 Lối vào: trang `/v2/admin` thêm nhóm "Kho" một dòng: icon nét `layers` (hoặc icon kho đang dùng), nhãn
"Chấm cặp kho", dòng phụ "{n} nhóm chờ chấm" / "Không có cặp chờ", `›`. startapp `kr` → `/admin/khoreview`
(thêm vào map của `router.js::fromStartParam`).

9.2 `/v2/admin/khoreview` — danh sách nhóm (màn tra cứu: không nút đáy). Mỗi dòng kiểu danh sách chat: ảnh chung
nhỏ bên trái; 3 hàng: "Nhóm {i} · {n} tin", "{giá A} ↔ {giá B} · {quận A} / {quận B}", lý do máy nghi; cột phải:
"chờ {d} ngày", huy hiệu "mới" nếu chưa báo. Chạm dòng → cặp chờ đầu tiên của nhóm.

9.3 `/v2/admin/khoreview/:a/:b` — một cặp (màn chi tiết, hành động chính có nút đáy).
Khung nhìn đầu tiên 390px (không cuộn): thanh đầu Telegram "Chấm cặp kho"; dòng nhỏ "Cặp {k}/{m} · nhóm {i}";
hai cột ảnh cạnh nhau (~175px mỗi cột, tỉ lệ 4:3, ảnh chung đặt đầu, chạm để xem các ảnh còn lại); dưới mỗi cột:
giá (Space Grotesk), "{n}PN · {m²}m²", quận, đường (không số nhà), tên công khai MG; ô "Máy nghi vì" liệt kê trường
lệch, giá trị hai bên đặt cạnh nhau, trường lệch tô màu trạng thái "gấp" của bộ trạng thái. Nút đáy: phụ
"Khác căn" | chính "Cùng căn" (chia đều, theo luật nút đáy). "Bỏ qua" là liên kết chữ trong nội dung, dưới ô lý do.
Sau khi chấm: rung `notificationOccurred('success')`, sang cặp chờ kế tiếp (cùng nhóm trước, rồi nhóm sau); hết thì
về danh sách với trạng thái rỗng. 409 `conflict` → `showAlert` câu `error_vi` kèm các cặp gây mâu thuẫn.

9.4 Bốn trạng thái mỗi màn: đang tải (khung xương 2 cột ảnh), rỗng ("Không còn cặp nào chờ chấm" + dòng phụ "Bot sẽ
nhắn khi đủ 5 nhóm"), lỗi mạng (khối lỗi + nút Thử lại như `errorHtml` của pages-admin), hết phiên 401 (màn hết phiên
chung), thêm 403 "Trang này chỉ dành cho quản trị".

9.5 Đếm chạm: Trang chính admin `/admin` → Chấm cặp kho (1) → nhóm (2) = mở màn chấm trong 2 chạm. Từ tin Telegram:
0 chạm tới danh sách. Bản đồ trang `docs/design/navigation-2026-10-17.md` thêm 2 dòng bảng trang (cạnh dòng 43–44) và
1 dòng bảng đếm chạm.

## 10. Danh sách tệp

Tạo:
- `db/kho_review.py` — schema + mọi luật (mục 4, 5, 6.3, 6.4, 7.1 dữ liệu, 8.1, 8.2, token ảnh).
- `tgkit/admin_notify.py` — `notify_admin` (mục 8.3).
- `deploy/vps/truenest-khoreview@.service`, `deploy/vps/truenest-khoreview@.timer` (mục 2).
- (lượt UI, sau khi Khanh duyệt mẫu) CSS trong `webapp/static/v2/admin.css`.

Sửa:
- `db/core.py` — 1 dòng migration trong `init_db` (mục 4; báo điều phối vì LF2 cũng sửa tệp này).
- `db/same_unit.py` — `human_labels=False`, `constrained_groups` (mục 6.1–6.2).
- `db/unit_pick.py` — chuyển tiếp `human_labels` (mặc định False).
- `db/public_stock.py` — tách `kho_copies`, gọi `lowest_price_units(..., human_labels=True)`.
- `webapp/api_admin.py` — `get_khoreview_api(broker_id, signed, photo_token)`, `post_khoreview_label_api(broker_id, body, signed)`.
- `webapp/server.py` — 2 route `/api/admin/khoreview`, `/api/admin/khoreview/label` + nhánh `/api/admin/khophoto/` trong `do_GET`.
- `webapp/kho_public.py` — `forget_stock()`.
- `deploy/vps/README.md` (bảng unit + bật timer + Start bot admin), `deploy/vps/env.example` (`ADMIN_BOT_TOKEN=`);
  `deploy/vps/install.sh` đã tự cài mọi `truenest*.service/.timer` (dòng 56) nên không sửa.
- KHÔNG sửa `bot.py` hay bất kỳ tệp nào của bot môi giới (D6).
- (lượt UI) `webapp/static/v2/pages-admin.js`, `api2.js` (2 hàm `adminKhoReview`, `adminKhoLabel`), `router.js` (`kr`),
  `docs/design/navigation-2026-10-17.md`.
Không đụng: `db/same_home.py`, `db/listings.py`, `media/photo_store.py`, bảng/dịch vụ `photo_embeddings` (LF2),
`deploy/vps/ops_bot/`, `bot.py`.

## 11. Cổng kiểm cho Codex
1. `python -m pytest tests/acceptance/khoreview -q` xanh hết.
2. Không đổi: `tests/acceptance/kho_public`, `tests/acceptance/dupupdate2`, `tests/acceptance/kho`, `tests/acceptance/admincfg`.
3. Tầng nhanh + (vì sửa server.py, db/core.py) `python -m pytest tests --ignore=tests/acceptance -n 4`.
4. R20 pregate, R26 test gần (tìm `same_unit`, `unit_pick`, `public_stock`, `api_admin`, `kho_public`).

## 11b. Test chấp nhận (viết trước code, đỏ trên main vì thiếu `db/kho_review.py`, `tgkit/admin_notify.py`, route)
| Tệp | Phủ |
|---|---|
| `khoreview_harness.py` | DB tạm mỗi test, chặn DB thật, `World.add` tự kiểm tin đủ điều kiện kho (R9), mã ảnh cách nhau > 12 bit |
| `test_queue.py` (10) | maybe khác MG vào; sure / cùng MG / không chung ảnh / tin nháp không vào; xoá tin → `gone`; giữ `first_seen`; cặp LF giữ nguồn + điểm, bỏ cặp cùng MG; maybe đã nối qua sure không hỏi. 1 test chốt fixture (xanh trên main) |
| `test_digest.py` (11) | 4 nhóm không gửi, 5 nhóm gửi đúng 1 tin; không gửi lặp; luật 3 ngày (chỉ tính cặp chưa báo); đếm nhóm không đếm cặp; gửi lỗi không đánh dấu; cặp đã chấm không đếm; ngày giờ VN khác ngày máy (R12); mẫu dòng nhóm, tối đa 5 dòng + "… và 1 nhóm nữa", không SĐT/số nhà/đường/toà/tên MG; không admin → không gửi |
| `test_notify.py` (7) | đúng `ADMIN_BOT_TOKEN`, `chat_id`, một nút URL, không parse_mode, timeout 10; không dùng token bot môi giới/ops; thiếu token → log, False, không gọi mạng; token đọc lúc gọi; Telegram từ chối/lỗi mạng → False; `main(["tick"])` gửi 1 lần, chạy lại không gửi |
| `test_api.py` (17) | route khai báo; 401 không initData; 403 người khác, không lộ id, không ghi; payload đúng tập trường, `reason_vi`, tên công khai; không SĐT/số nhà/toà/tin gốc; ảnh qua token admin, token xấu 404; Cùng căn → kho gộp ngay cả khi /api/kho đang cache; Khác căn thắng luật đã thành sure; Bỏ qua; 400 có `error_vi`; 400 cùng MG; 404 cặp lạ; 409 tin đã xoá; chấm lại giữ lịch sử, chấm trùng `changed=false`; 409 mâu thuẫn nhãn người; cạnh sure bị từ chối thành cặp `conflict`; không nhãn → nhóm như cũ |

## 12. Câu hỏi mở cho Khanh (mặc định đã chọn đứng trong ngoặc)
- Q1: 5 nhóm / 3 ngày là mặc định điều phối — giữ? (giữ; đổi là đổi 2 hằng, sau này có thể đưa vào trang Quản trị → Hệ thống)
- Q2: Nhãn người chỉ áp cho /kho, hay cả trang kho/đề xuất phía khách thuê (cùng hàm `lowest_price_units`)? (chỉ /kho lượt này)
- Q3: Bản Windows (đang chạy song song) có cần tick không, hay chỉ VPS? (chỉ VPS; trên Windows chạy tay `python -m db.kho_review tick` khi cần)
- Q6: Khanh cần tạo bot "TrueNest Web", đặt `ADMIN_BOT_TOKEN` cho staging/prod và bấm Start một lần — chưa có thì tick chạy, ghi hàng chờ, không gửi.
- Q4: Bỏ qua có nên tự mở lại khi tin đổi ảnh? (không)
- Q5: Có cần mục "Đã chấm" để xem/sửa nhãn cũ trên dashboard ngay lượt UI đầu? (chưa; API chấm lại đã hỗ trợ)
