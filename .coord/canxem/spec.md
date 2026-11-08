# CANXEM — màn "Cần xem": đặc tả code (Opus, vòng 0, 08/11/2026)

Gốc: main `b2d2f4e`, cây `D:\TrueNest\TrueNestCX` nhánh `canxem`. Người code: Sonnet (theo đặc tả này).
Quyết định: memory `project-canxem-decisions-07-11` (07/11, Khanh duyệt đủ mẫu 21:35 Calgary).
Mẫu: `UI/mock-canxem-2026-11-07/` (list, entry A1/A2, states, 5 màn chi tiết). Nghiên cứu: `.coord/research/inbox-2026-11-06.md`.
Test chấp nhận: `tests/acceptance/canxem/` (R21: không sửa/bỏ/skip; sai thì dừng, báo tệp:dòng).

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/canxem -q -p no:cacheprovider

Trên main: 50 test, 45 đỏ, 5 xanh (`test_guard_*` kiểm dữ liệu dựng, `test_control_*` là mốc hành vi bot phải giữ).

---

## 0. Việc này giao gì / không giao gì

Giao: một trang con `/canxem` liệt kê mọi tin bot đang giữ chờ môi giới, màn chi tiết theo từng loại với
đúng các nút của mẫu, một dòng trong "Hôm nay" dẫn vào, và **một hàm xử lý chung bot = web cho mỗi hành
động** (module mới `review_queue.py`). Bot vẫn hỏi nhanh tại chỗ như hiện nay; nút cũ trong chat và nút
trên web gọi cùng hàm, ai bấm trước thì người kia nhận "đã xử lý".

Không giao: đổi luật ghép/tách của bot, đổi câu hỏi trùng, màn hàng chờ thẻ xác nhận, xem ảnh thật (chỉ
đếm ảnh; ảnh hiện qua đường ảnh tạm PHOTOINV nếu đã có), dùng nhật ký `intake_events` (C1a) — xem mục 9.

## 1. Bảng chỗ đỗ: đo lại trên `b2d2f4e` (đọc code, không dựa nghiên cứu 06/11)

| Loại trên màn (`kind`) | Nguồn thật hôm nay | Hạn | Nút bot hiện có |
|---|---|---|---|
| `hold` Bài giữ chờ ảnh (có chữ, 0..n ảnh) | bảng `paste_drafts` (`db/core.py:133-147`), `raw_text` khác rỗng, `source != 'duplicate_hold'` | 3 ngày `PASTE_DRAFT_TTL` (`db/paste_drafts.py:10`), hết hạn xoá + báo qua bản tin (`db/paste_drafts.py:717-735`, `feat_remind_digests.py:104`) | `paste:cancel` (`feat_intake.py:425-432`, `:666-670`), `paste:merge/nomerge` khi có ảnh-trước (`:772-794`) |
| `photohold` Ảnh giữ chờ chữ | cùng bảng, `raw_text` rỗng, có ảnh, `source='photo'` (`feat_intake.py:5942`, `paste:new` → `keep_buffer` `:671-679`) | 3 ngày như trên | chữ tới thì `route_text` (`db/paste_drafts.py:362`) + `complete_photo_first_text` (`feat_intake.py:481`) |
| `stray` (a) Ảnh hỏi chọn bài | bảng `paste_photo_holds` (`db/core.py:164-171`), tạo ở `hold_photos_for_choice` (`db/paste_drafts.py:293`; gọi `feat_intake.py:1245,1260,1289,4132,4934`) | 3 ngày; hết hạn chỉ bị ẩn, **không xoá, không báo** | `paste:pick/list/cur/new` (`feat_intake.py:640-810`) |
| `stray` (b) Ảnh lạc "Ảnh này cho tin X phải không?" | **chỉ `ctx.user_data['stray_photos']`** (`feat_intake.py:533-610`), tạo ở `_ask_forward_recent_listing` `:1321` và `:4990`; lưu bền bằng `state_persistence.py:21-33` (blob JSON bảng `bot_user_state`, bot ghi đè mỗi 5 s, `bot.py:1961-1964`) | **không có**; mục không có giờ tạo (`feat_intake.py:565-569`) | `stray:yes:<listing>` / `stray:new:<listing>` (`bot.py:1448-1452` → `feat_intake.py:1724`, `:1808`) |
| `dup` Tin trùng chờ chọn | `listing_duplicate_holds` (`db/core.py:149-162`), `status='open'`; mục giữ là `paste_drafts.source='duplicate_hold'` hoặc căn nháp (`held_kind`) | 3 ngày `expire_duplicate_holds` (`db/listing_dupupdate.py:89-109`, job mỗi giờ `bot.py:116-148`) — nghiên cứu 06/11 ghi "không hạn" đã lỗi thời | `dup:view/save/update` (`feat_intake.py:2735-2747`, `dup_action_cb` `:2949`) |
| `draft` Căn nháp chưa lưu | `tg_listings.status IN ('draft','pending_info')` | không hạn (nút Mở lại chỉ lấy ≤7 ngày, ≤10 căn: `feat_intake.py:2331-2340`) | `drafts:resume` (`:2377`); web: form sửa lưu nháp đủ trường thì đăng qua `write_core.submit_listing` (`webapp/api.py:652-661`) |

Không vào màn (đề xuất, xem câu hỏi Q6): hàng chờ thẻ (`confirming_queue`, RAM + blob) — các căn của nó đã là
`draft` nên đã có mặt; `imgdup_check` (RAM, `feat_intake.py:3283`); câu hỏi Đổi/Giữ mở trong
`listing_supplement_conflicts` (`db/listing_supplements.py:74-120`).

Lỗi đo được khi viết test (đỏ trên main, test `test_bot_dup_save_clears_the_question_from_the_screen`): sau khi
bot khởi động lại, bấm [Vẫn tạo tin mới] tạo căn nhưng **để hold trùng ở `open`** → màn sẽ hiện mãi một câu đã
trả lời. Sửa trong `dup_new` dùng chung.

## 2. Luật danh sách

1. Một dòng cho một việc. Mục `paste_drafts.source='duplicate_hold'` **không** hiện là `hold`; căn nháp đang có
   hold trùng mở **không** hiện là `draft`; chỉ hiện dòng `dup`.
2. Thứ tự: mới nhất trên cùng theo `received_at` (giờ tạo của bản ghi).
3. Chỉ mục của đúng môi giới (`broker_id` lấy từ initData ở máy chủ). Môi giới khác: danh sách rỗng, GET/POST
   chi tiết trả 404.
4. Mục đã hết hạn (`expires_at <= now`) không hiện, hành động trên nó bị từ chối.
5. Trường mỗi dòng (máy kiểm): `kind`, `id` (id gốc: `pd:…`, `ph:…`, token hold, id căn), `received_at`,
   `expires_at` (luôn null cho `draft`, CHỐT Q1), `expiring_soon` (bool), `photo_count`,
   `source` (nguồn forward/nhóm, có thể null), `title`, `sub`; `draft` thêm `missing_count`. Câu chữ hiển thị do
   máy chủ dựng hoặc trang dựng — test không ghim câu.

## 3. Hạn 3 ngày và nhãn "Còn 1 ngày"

- Mọi loại trừ `draft`: `expires_at = received_at + 3 ngày`. Ảnh lạc (b) có giờ tạo thật từ lúc này (mục 4.2).
- `expiring_soon = expires_at - now <= 1 ngày` (tức từ ngày thứ 2 trở đi, đúng mẫu: 1 ngày tuổi không nhãn,
  2 ngày tuổi có "Còn 1 ngày"). Ranh giới kiểm bằng ±120 s.
- `expire_due(now)` (chạy trong job mỗi giờ của bot, cạnh `_expire_duplicate_holds_job`) đánh dấu hết hạn và
  trả danh sách `{broker_id, kind, id}` **chỉ một lần cho mỗi mục**; bot gửi một tin gộp cho mỗi môi giới ("N
  tin đã quá 3 ngày, em đã xoá"). `paste_drafts` vẫn báo qua bản tin cũ, không báo hai lần.

## 4. Hàm dùng chung `review_queue.py` (gốc repo, không import telegram)

Mọi hàm nhận `broker_id` đầu tiên, `source` là `"bot"`/`"webapp"`, trả `dict`:
`{"ok": True, ...}` hoặc `{"ok": False, "reason": "gone"|"not_found"|"bad_target"|"empty_text"|"rate_limited"|"photo_cap", "text_vi": ...}`.

| Hàm | Ai gọi (bot / web) | Việc |
|---|---|---|
| `list_items(broker_id, now=None)` | `GET /api/canxem`, `today_items` | mục 2 |
| `get_item(broker_id, kind, id, now=None)` | `GET /api/canxem/{kind}/{id}` | chi tiết mục 5 |
| `cancel(broker_id, kind, id, *, source)` | `paste:cancel` / web Huỷ (`hold`, `photohold`, `stray`) | xoá bản ghi |
| `merge(broker_id, id, *, source)` | web "Ghép thành căn" (`hold`) | tạo căn nháp từ chữ + ảnh đang giữ |
| `add_text(broker_id, id, text, *, source)` | chữ tới cho ảnh-trước (bot) / web ô "Dán chữ mô tả" | tạo căn nháp; chữ rỗng → `empty_text` |
| `attach(broker_id, id, target_kind, target_id, *, source)` | `stray:yes`, `paste:pick/list/cur` / web "Ghép vào căn đã chọn" | `listing`: thêm ảnh qua `write_core.attach_photos` (`write_core.py:143`); `hold`: ghép thành căn như `paste:pick`; đích không thuộc mình → `bad_target` |
| `make_new(broker_id, id, *, source)` | `stray:new`, `paste:new` / web "Tạo tin mới" | ảnh thành một `photohold` (như `paste:new` hôm nay, `feat_intake.py:671-679`) |
| `dup_update(broker_id, token, old_id, *, source)` | `dup:update` / web "Cập nhật căn cũ" | giữ y hành vi đo được: thêm ảnh mới, trường khác nhau mở câu Đổi/Giữ, không ghi đè giá (`test_control_bot_dup_update_baseline`) |
| `dup_new(broker_id, token, *, source)` | `dup:save` / web "Vẫn tạo tin mới" | tạo căn thứ hai, **luôn** đặt hold `answered` |
| `delete_draft(broker_id, listing_id, *, source)` | web "Xoá nháp" | qua `listing_rules.change_listing_status(..., 'deleted')`; căn đã đăng → từ chối |
| `expire_due(now=None)` | job bot | mục 3 |

4.1 **Giành quyền một lần.** Mỗi hành động trước hết "giành" bản ghi trong một lệnh SQL có điều kiện
(`DELETE … WHERE id=? AND broker_id=? AND expires_at>?` hoặc `UPDATE … SET status=… WHERE status='open'`), kiểm
`rowcount == 1`, rồi mới làm tác dụng. Bên thứ hai nhận `gone`. Tác dụng lỗi (vd. vượt 20 ảnh) thì trả ảnh về
chỗ giữ như `paste:cur` đang làm (`feat_intake.py:747-757`).

4.2 **Ảnh lạc (b) chuyển vào DB.** Đề xuất dùng lại bảng `paste_photo_holds` thêm cột `suggested_listing_id`,
`chat_id`, `caption`, `told_at` (một bảng cho "ảnh chờ chỗ đến"). `_store_stray/_take_stray/_stray_for_listing`
đọc/ghi bảng này qua `review_queue`; nút cũ `stray:yes:<listing_id>` tìm hold mở theo
`(broker_id, suggested_listing_id)`. Khởi động: chuyển mục `stray_photos` còn trong `bot_user_state` vào bảng
(giờ tạo = lúc chuyển), rồi bỏ `stray_photos`/`stray_photo` khỏi `KEPT_KEYS`. Test kiểm: bot khởi động lại vẫn
bấm "Đúng rồi" được, web ghép xong thì nút chat không ghép lần hai.

4.3 **Tạo căn từ chữ + ảnh ngoài Telegram (phần khó nhất).** Hôm nay việc này chỉ có trong `_process_buffer`
(`feat_intake.py:1992`, async, gửi thẻ vào chat). `merge`, `add_text`, `attach(...,'hold')`, `dup_new` cần một lõi
đồng bộ chung: tách phần DB của `_process_buffer` (giới hạn đăng `listing_rate_limit_attempt`, đọc trường, kiểm
trùng, `create_listing` nháp, `_retarget_materialized_album`, xoá `paste_drafts`) ra hàm không telegram; bot gọi
lõi rồi gửi thẻ như cũ; web nhận `listing_id` và mở form sửa sẵn có. Cách làm cụ thể chờ Khanh (Q2). Không được
viết lõi thứ hai song song với `_process_buffer`.

## 5. API (thêm `webapp/api_canxem.py`, nối route trong `webapp/server.py` cạnh `/api/today`)

- `GET /api/canxem` → `{"items": [...], "count": N}`.
- `GET /api/canxem/{kind}/{id}` → mục + chi tiết: `hold` {`raw_text`, `photo_count`, `fields` đọc được};
  `photohold` {`photo_count`}; `stray` {`candidates`: ≤3 `{kind, id, label}`, gợi ý của bot đứng đầu, rỗng được};
  `dup` {`new`, `old` (có `id`), `diff`: tên trường khác nhau}; `draft` {`missing`: [{`field`}...] theo
  `listing_rules.missing_required_fields`, `form`: `/listings/<id>/edit?field=<trường thiếu đầu>`}.
- `POST /api/canxem/{kind}/{id}/{action}` (idempotent) — `cancel`, `merge`, `text` {`text`}, `attach`
  {`target_kind`, `target_id`}, `new`, `update` {`old_id`}, `delete`. Mã: 200 `ok:true`; 400 thiếu/sai đầu vào
  (`empty_text`, `bad_target`, thiếu đích); 404 không thấy hoặc không thuộc mình; 409 đã xử lý/hết hạn.

## 6. Dòng "Hôm nay"

`db/today.py:today_items` (dùng chung bot `/menu` `feat_menu.py:28,65` và web `/api/today` `webapp/api.py:1510`):
nếu `N = len(list_items) > 0` thì trả `[{"kind": "canxem", "label": <có số N>, "sub": ..., "target": "/canxem",
"count": N}] + cũ(2 chỗ)`, trong đó `cũ(2 chỗ)` là đúng luật giữ chỗ hiện nay chạy với 2 chỗ thay vì 3 (CHỐT Q8, mục 10). Không có tin: y như cũ. Dòng bị đẩy
không có chú thích. `pages-hub.js:27` chỉ cần thêm icon cho `canxem` (thiếu thì rơi về icon lịch).

## 7. Mini app

- Tệp mới `webapp/static/v2/pages-canxem.js`: route `/canxem` (danh sách, không nút đáy) và `/canxem/:kind/:id`
  (chi tiết, nút đáy tự vẽ ≤2 nút theo mẫu: draft [Xoá nháp][Mở form xác nhận]; hold [Huỷ bài này][Ghép thành
  căn]; photohold [Huỷ ảnh][Dán chữ mô tả] + ô nhập, thanh ẩn khi bàn phím mở; stray [Tạo tin mới][Ghép vào căn
  đã chọn] (mờ tới khi chọn, không ứng viên thì chỉ Tạo tin mới); dup [Vẫn tạo tin mới][Cập nhật căn cũ] + liên
  kết Xem tin cũ → `/listings/<old>`).
- Bốn trạng thái qua `UI.load` (`ui2.js:391-450`); rỗng theo `states.html`. Huỷ / Xoá / Tạo tin mới hỏi lại bằng
  `PF.confirm`. Rung qua `PF.haptic`. Không hex, không `fetch(`, không `window.Telegram`/`location`.
- `api2.js`: `canxem()`, `canxemItem(kind,id)`, `canxemAct(kind,id,action,body)`. `index.html`: nạp tệp mới.
- Đếm chạm: trang chính → dòng Hôm nay (1) → dòng tin (2) = màn có nút hành động. Đạt ≤ 2.
- `startapp`: mã `cx` → `/canxem` trong `router.js:fromStartParam` (CHỐT Q7). Cập nhật bản đồ trang
  `docs/design/navigation-2026-10-17.md`.

## 8. Tệp được sửa

Của lượt này: `review_queue.py` (mới), `webapp/api_canxem.py` (mới), `webapp/server.py` (route),
`db/core.py` + `db/paste_drafts.py` (cột ảnh lạc, giành quyền), `db/listing_dupupdate.py`, `db/today.py`,
`feat_intake.py` (handler gọi `review_queue`), `bot.py` (job hết hạn + chuyển dữ liệu lúc khởi động),
`state_persistence.py` (bỏ khoá stray), `webapp/static/v2/pages-canxem.js` (mới), `api2.js`, `index.html`,
`docs/design/navigation-2026-10-17.md`.

**Thuộc phiên khác — hỏi điều phối trước khi sửa:** `webapp/static/v2/pages-hub.js`, `ui2.js`, `app2.css`
(phiên redesign / HUBMAP, cây TrueNestHM); `router.js`, `config.py`, `db/__init__.py` (phiên khách ADMINCFG theo
`.coord/HANDOFF-2026-11-07-broker-3.md:25`). `feat_intake.py`, `bot.py`, `db/core.py` cũng là tệp của các lượt
C1b–C1f (INTAKERACE): kiểm không ai đang chạy trong cây C1 trước khi giao.

## 9. Chưa giải thích / chưa ai kiểm

- C1a ghi chú "màn Cần xem (C1b/c) sẽ đọc log này", nhưng `c1-spec.md` gọi C1b/C1c là lõi hộp thư và runtime —
  hai nghĩa của "C1b". Bảng giữ (mục 1) là nguồn thật; `intake_events` chỉ có thể dùng cho dòng "Nguồn", chưa nối
  được với bản ghi giữ (không có khoá chung). Đề xuất không dùng ở v1.
- Tần suất thật: vẫn chưa có số trên môi giới thật (cổng 15%/30% đã bỏ theo quyết định 07/11).
- Ảnh lạc (b) hôm nay sống qua khởi động lại nhờ blob, nhưng web không ghi vào blob được (bot ghi đè mỗi 5 s).

## 10. CHỐT 8/11 (Khanh qua popup; Q3, Q5, Q6, Q7, Q9 do điều phối áp đề xuất mặc định)

- **Q1 Nháp không tự xoá, chỉ nhắc.** Dòng và màn nháp không có chữ "giữ tới"; `expires_at = null`,
  `expiring_soon = false`; `expire_due` không đụng `tg_listings`. Test `test_q1_old_draft_is_never_expired_only_listed`.
- **Q2 Tách lõi chung từ `_process_buffer`** (mục 4.3, phương án a). Web ghép xong **không** gửi thẻ vào chat; phản
  hồi có `open = /listings/<id>`, trang mở chi tiết căn. Test: `test_web_merge_kept_post_with_photos_makes_one_unsaved_listing`.
- **Q3 Không**: bot vẫn hỏi một câu nhanh "Đúng rồi / Tin mới"; ứng viên ≤3 chỉ trên web.
- **Q4 Có**: [Tin mới] của ảnh lạc trong bot gọi `review_queue.make_new` → ảnh thành `photohold` chờ chữ, bỏ giỏ 5 giây
  ở `feat_intake.py:1808-1840`. Test `test_q4_bot_new_from_stray_keeps_photos_waiting_for_text`.
- **Q5** Bài giữ 0 ảnh: nút "Ghép thành căn" mờ; `merge` trả `photo_cap`/từ chối nếu bị gọi thẳng.
- **Q6** Câu Đổi/Giữ còn mở và `imgdup_check`: để lượt sau.
- **Q7 Có** mã `startapp` `cx` → `/canxem` trong `router.js:fromStartParam` (luật B16; tệp phiên khách, báo trước khi
  sửa). Test `test_q7_startapp_cx_opens_the_screen`.
- **Q8 Bỏ dòng ưu tiên thấp nhất, không phải dòng cuối.** Thứ tự ưu tiên đọc từ `db/today.py:206-276`: "tin cần làm
  mới" (`:259`) và "thiếu thông tin" (`:264`) được giữ chỗ trước buổi xem (`:231-233`); "khách cần theo dõi" chỉ lấp
  chỗ còn lại (`:266-269`). Cách làm: có tin chờ thì chạy đúng luật đó với 2 chỗ, rồi đặt dòng "canxem" lên đầu.
  Ví dụ: [làm mới, thiếu, theo dõi] → [chờ, làm mới, thiếu]; [xem, xem, làm mới] → [chờ, xem, làm mới].
  Test `test_today_line_first_and_followup_drops_before_reserved_lines`, `test_today_line_keeps_reserved_stale_line_and_drops_a_viewing`.
- **Q9** Nút "Mở lại tin nháp" trong bot giữ nguyên.
