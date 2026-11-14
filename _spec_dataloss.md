# Đặc tả lượt DATALOSS (vòng 1 cho Codex)

Ngày viết: 25/10/2026. Gốc đo: main `f030ddc`.
Test chấp nhận (vòng 0, do cổng viết, là CHUẨN): `tests/acceptance/dataloss/`
(`dl_harness.py` + 5 tệp, 36 test). Trên main chạy `--runxfail`: 20 đỏ (đều AssertionError),
16 đối chứng xanh. Đặc tả này rút luật từ từng test; chỗ nào đặc tả và test lệch nhau thì
TEST ĐÚNG, dừng lại và báo (luật R21).

Nguồn lỗi: `docs/reviews/e2e-gaps-ranked-2026-10-25.md` dòng 27–30 (nhóm 1–4: E3, E5, E6, E10,
V6, Z12) và báo cáo chạy `C:\tmp\e2e_run\latest-report.json`.

---

## 1. Luật bắt buộc áp dụng (trích `D:\TrueNest\codex_rules.md`)

Đọc toàn bộ R1–R26 trước khi làm. Các luật trúng thẳng lượt này:

- **R1** — trước khi đổi một hàm, liệt kê mọi nơi gọi (kể cả `db/__init__.py`). Hàm dùng chung
  chỉ đổi qua tham số mới có mặc định giữ hành vi cũ. Trúng: `api.update_listing`
  (thêm `expected=None`), `db.touch_contact` (10 nơi gọi + `db/__init__.py:138,440`),
  `photos.store_photo_bytes`, `write_core.close_viewing`, `db.today.followup_clients_for`.
- **R2** — test xanh trên main giữ xanh, không sửa. Ngoại lệ DUY NHẤT là danh sách ở mục 6.4
  (cổng đã xét, G2). Ngoài danh sách đó: không sửa test nào.
- **R11** — mọi nút mới/sửa phải chịu được: bấm hai lần, bấm trên tin cũ, bấm sau
  `importlib.reload`, bấm sau khi hết hạn, hai tin mở xen kẽ, nút của môi giới khác. Đọc tiến trình
  từ DB, không chỉ từ bộ nhớ (`ctx.user_data`).
- **R14** — dữ liệu xấu trả 400 kèm lý do tiếng Việt, không bao giờ 500.
- **R15** — tìm hàm có sẵn trước khi viết mới (đã chỉ sẵn ở từng mục).
- **R21** — tệp trong `tests/acceptance/` do cổng viết: không sửa, không đổi tên, không skip/xfail.
  Không có ngoại lệ: dòng `@XF` để nguyên, điều phối gỡ sau khi cổng đạt. Test ngoài
  `tests/acceptance/` sẽ đỏ vì đổi hành vi có chủ đích (mục 6.4): KHÔNG sửa, chỉ liệt kê trong báo cáo.
- **R24** — luật nằm trong hàm thuần ở `db/`, `write_core.py`, `photo_rules.py`, `photos.py`
  (không import telegram, không HTTP, không DOM). `bot.py`/`feat_*.py`/`webapp/api.py` chỉ đọc vào,
  gọi hàm chung, vẽ kết quả. Báo cáo liệt kê mọi hàm mới/đổi kèm tầng.
- **R25** — `webapp/static/v2/forms.js`, `api.js`/`api2.js` là thành phần chung: mọi nơi gọi cũ
  phải nhận ra đúng từng byte như main; hành vi mới chỉ bật cho nơi gọi của lượt này.
- **R26** — trước khi nộp, chạy mọi tệp test nhắc tới tệp đã sửa (lệnh ở mục 7).
- **R20** — dán nguyên văn `python scripts/dev/pregate.py --base f030ddc` cuối báo cáo.

Luật dự án:
- **Bot = mini app** (chủ dự án 18/10): luật trong một hàm dùng chung, bot và web chỉ là vỏ.
- **Xưng hô môi giới**: mọi câu mới gửi môi giới lấy từ `db.brokers.broker_pronoun(broker_id)`
  (`db/brokers.py:34`), mẫu viết `{Pn}` (đầu câu, viết hoa) và `{pn}` (giữa câu). Không viết
  cứng "anh", "anh/chị", "bạn"; không gọi `.capitalize()` trên cả câu. Cổng quét xưng hô
  (pregate C9, `scripts/dev/pron_check.py`) phải xanh. Mini app dùng `UI.address()`.
- **Thao tác không hoàn tác được trên mini app hỏi lại bằng `PF.confirm`** (CLAUDE.md A12).

---

## 2. Tệp được sửa, và trùng với lượt E2EFIX3

| Tệp | Mục | Trùng E2EFIX3? |
|---|---|---|
| `feat_listings.py` | E5 (bot hỏi lại khi xoá ảnh), E3 (nút Ghi deal) | **CÓ** — E2EFIX3 sửa vùng sửa tin (`_finish_edit`, `_handle_edit_answer`, `edit_cancel_cb`, khoảng dòng 900–1365); DATALOSS sửa vùng 481–712. Khác vùng nhưng cùng tệp. |
| `feat_viewings.py` | V6 (hỏi lại trước khi đóng lịch) | không |
| `feat_remind_viewings.py` | V6 (chỉ đọc lại `_feedback_text`/`_feedback_markup` cho nút Quay lại; không sửa nếu không cần) | không |
| `write_core.py` | E5 (hàm xoá ảnh chung), V6 (ghi dấu khách không đến), câu hỏi lại V6 | không |
| `photo_rules.py` | E5 (câu hỏi/câu kết quả, mã hoá lựa chọn ảnh) | không |
| `photos.py` | Z12 | không |
| `db/core.py` | V6 (cột mới `clients.noshow_at`, trong `_migrate_clients`) | không |
| `db/clients.py` | V6 (`touch_contact` xoá dấu) | không |
| `db/today.py` | V6 (danh sách theo dõi) | không |
| `db/listings.py` | E10 (hàm thuần so giá trị lúc tải) | không |
| `db/deals.py` | E3 (hàm thuần quyết định có mời Ghi deal) | không |
| `webapp/api.py` | E5 web, E10, E3 web, V6 `get_today` | không |
| `webapp/server.py` | E10 (route PUT truyền `expected`) | không |
| `webapp/static/v2/pages-forms.js` | E10 (form gửi `expected`, xử lý 409), E5 (hỏi lại trước khi xoá ảnh đã lưu) | không |
| `webapp/static/v2/api.js` | E10 (`updateListing` thêm tham số tuỳ chọn) | không |
| `webapp/static/v2/forms.js` | E10 (truyền `initial` làm đối số thứ ba cho `cfg.build`) | không |
| `webapp/static/v2/pages-listings.js` | E3 (mời Ghi deal sau khi đổi sang Đã thuê) | không |

**Không sửa** `bot.py`: mọi nút mới dưới đây đi qua tiền tố đã được định tuyến sẵn
(`photos:` → `feat_listings.view_photos_cb` ở `bot.py:1452`; `vw:noshow` / `vw:cancelrem` →
`bot.py:1175-1178`; `deal:new` → `bot.py:1225`). Không sửa `db/listing_rules.py`, `db/money.py`,
`feat_match.py`, `feat_intake.py` (đang thuộc E2EFIX3).

Điều phối chọn: chạy DATALOSS sau khi E2EFIX3 gộp xong, hoặc tách DATALOSS-A (E10, V6, Z12,
E5 phía web) chạy ngay và DATALOSS-B (E3 + E5 phía bot, tức phần `feat_listings.py`) sau.

---

## 3. Các mục sửa

### 3.1 E5 — xoá ảnh phải hỏi lại; ảnh cuối theo luật 19/10; web khớp bot

**Hiện trạng (đo trên main):**
- Bot: `feat_listings._handle_photo_delete_answer` (`feat_listings.py:658-704`) xoá ngay khi gõ số;
  khi về 0 ảnh còn nối câu `photo_rules.REASON_MESSAGES["no_photo"]` = "Cần có ít nhất 1 ảnh để lưu
  tin." dù căn vẫn được lưu.
- Web: `api.delete_listing_photo` (`webapp/api.py:523-535`) từ chối ảnh cuối bằng 400 → bot ≠ web.
- Mini app: `photoPicker.remove` (`pages-forms.js:369-378`) gửi DELETE ngay lần chạm × đầu tiên.

**Luật chủ dự án 19/10 (đã quyết, không hỏi lại):** được xoá tới ảnh cuối; trạng thái căn KHÔNG
đổi; căn 0 ảnh tự ẩn khỏi gửi khách (`photo_rules.sendable` = False) và mang nhãn "Nháp · thiếu ảnh"
(`photo_rules.photo_badge`); bot và web cùng luật.

**Hàm dùng chung (mới):**
1. `write_core.delete_listing_photos(broker_id, listing_id, entry_ids, *, source)` →
   `{"ok", "kind": "deleted"|"not_found"|"photo_not_found", "deleted": n, "remaining": r, "hidden": bool}`.
   Kiểm sở hữu qua `listing_rules.usable_listing` (gọi, không sửa tệp đó), xoá bằng
   `listing_photos.delete_entry` (`listing_photos.py:133`), ghi `db.update_listing(..., photos=...)`,
   tính `hidden` bằng `photo_rules.after_delete` (`photo_rules.py:50`). Không đổi trạng thái căn.
   Bot (bước xác nhận) và `api.delete_listing_photo` cùng gọi hàm này.
2. Trong `photo_rules.py` (thuần):
   - `delete_choice_token(entry_ids, picked_indexes)` → `(mask_hex, sig)`; `mask_hex` = bit của các
     số đã chọn (tối đa 20 ảnh → 5 ký tự hex), `sig` = 8 ký tự hex đầu của sha1 của
     `"|".join(entry_ids)` theo đúng thứ tự đang hiện.
   - `resolve_delete_choice(entry_ids, mask_hex, sig)` → danh sách `entry_id` cần xoá, hoặc `None`
     khi `sig` không khớp danh sách ảnh hiện tại (ảnh đã đổi từ lúc hỏi).
   - `delete_question_text(pronoun, numbers, remaining_after)` và `delete_result_text(pronoun, deleted,
     remaining)` — câu chữ ở dưới.

**Bot (`feat_listings.py`):**
- `_handle_photo_delete_answer` khi đọc được số hợp lệ: KHÔNG xoá. Bỏ `ctx.user_data["photo_delete"]`,
  gửi câu hỏi kèm 2 nút:
  - `"🗑 Xoá {k} ảnh"` → `callback_data = "photos:del:<listing_id>:<mask_hex>:<sig>"`
  - `"↩️ Giữ lại"` → `callback_data = "photos:keep:<listing_id>"`
  (nhãn nút xoá không được chứa chữ "giữ"; test tách nút theo chữ "giữ" và "xoá/xóa").
  Độ dài ≤ 64 byte: `photos:del:` (11) + id `tg:`+12 hex (15) + `:` + 5 + `:` + 8 = 41.
- `view_photos_cb` (`feat_listings.py:612`): ở đầu hàm, nếu `q.data` bắt đầu bằng `photos:del:` hoặc
  `photos:keep:` thì chuyển sang hai hàm mới `photo_delete_confirm_cb` / `photo_delete_keep_cb`
  (không thêm dòng định tuyến trong `bot.py`).
- `photo_delete_confirm_cb`: đọc lại căn từ DB, kiểm chủ (`usable_listing(q.from_user.id, lid)`),
  tính lại danh sách id đang hiện **giống hệt `view_photos_cb`** (các entry có
  `listing_photos.telegram_media`), gọi `resolve_delete_choice`; `None` → câu "đã đổi", không xoá gì;
  khớp → `write_core.delete_listing_photos(..., source="bot")` rồi gửi câu kết quả. Bấm lại nút cũ:
  danh sách đã đổi nên `sig` lệch → không xoá thêm (test kiểm). Nút của môi giới khác → "Tin này
  không còn nữa." như các nút căn khác.
- `photo_delete_keep_cb`: không ghi gì, trả câu có sẵn "Ok, giữ nguyên ảnh nhé ✓"
  (`feat_listings.py:663`) với `menu_button_keyboard()`.
- "bỏ qua" và `/skip` giữ nguyên như main (đối chứng `test_control_skip_keeps_every_photo`).
- Câu "gửi số từ 1 đến n" khi gõ sai giữ như main, chỉ đổi xưng hô sang `{Pn}`.

**Câu chữ (đề xuất, dùng đúng):**
- Câu hỏi thường:
  `"{Pn} xoá {k} ảnh (số {danh sách số}) của căn này nhé? Xoá rồi không lấy lại được, còn {r} ảnh."`
- Khi `r == 0`, nối thêm dòng:
  `"Đây là ảnh cuối: căn sẽ thành Nháp · thiếu ảnh và không gửi được cho khách tới khi {pn} thêm ảnh mới."`
  (test đòi câu hỏi ảnh cuối có ≥ 3 từ không có trong câu hỏi thường.)
- Kết quả: `"Em đã xóa {k} ảnh rồi nhé ✓ (còn {r} ảnh)"` (giữ câu main). Khi `r == 0` nối:
  `"Căn này tạm ẩn khỏi gửi khách (Nháp · thiếu ảnh). {Pn} bấm ➕ Thêm ảnh khi có ảnh mới nhé."`
  — **bỏ** câu `REASON_MESSAGES["no_photo"]` khỏi kết quả xoá (test kiểm câu đó không còn).
  Không sửa `REASON_MESSAGES` (còn dùng cho từ chối gửi khách, `tests/test_photo_rules_wired_bot.py:129`).
- Ảnh đã đổi: `"Danh sách ảnh đã đổi từ lúc {pn} chọn nên em chưa xoá gì. {Pn} mở 📸 Xem ảnh để chọn lại nhé."`

**Web (`webapp/api.py:523`):** `delete_listing_photo` gọi `write_core.delete_listing_photos`; bỏ nhánh
400 "required" cho ảnh cuối; trả 200 `{"listing": listing_detail(...)}` như main, thêm `"hidden": bool`.
404 `photo_not_found` / `not_found` giữ như main.

**Mini app (`pages-forms.js` photoPicker):** khi chạm × trên ảnh ĐÃ LƯU (`x.id` có, `deletePersisted`
có), hỏi trước bằng `PF.confirm`:
`'Xoá ảnh này? Xoá rồi không lấy lại được.'`, và nếu đó là ảnh lưu cuối cùng thêm
`` ` Đây là ảnh cuối: căn sẽ thành Nháp · thiếu ảnh và không gửi được cho khách tới khi ${UI.address()} thêm ảnh mới.` ``
Chỉ gọi `remove(i)` khi người dùng đồng ý. Ảnh mới tải chưa lưu (không có `x.id`) xoá ngay như main.
Giữ `host.onclick` như main (vẽ lại nhiều lần; đổi sang `addEventListener` sẽ gắn chồng).

**Test phủ:** `test_dl_e5_photo_delete.py` — `test_bot_typed_number_asks_before_deleting`,
`test_bot_keep_button_keeps_and_confirm_button_deletes`, `test_bot_confirm_question_uses_the_broker_word`,
`test_bot_last_photo_follows_owner_rule_19_10`, `test_bot_last_photo_question_warns_more_than_a_normal_one`,
`test_web_last_photo_delete_matches_the_bot`; đối chứng `test_control_skip_keeps_every_photo`,
`test_control_web_delete_one_of_three`. Hỏi lại trên mini app: chưa có test tự động (mục 6.3).

### 3.2 E3 — đổi sang "Đã cho thuê": không hỏi lại, kết quả mời Ghi deal

**Hiện trạng:** `feat_listings.set_status_cb` (`feat_listings.py:481-499`) đổi trạng thái rồi vẽ lại
chi tiết; không mời ghi deal. Đổi qua lại không mất dữ liệu (`db.set_listing_status` chỉ đổi status,
updated_at, nhật ký; đối chứng `test_control_rented_round_trip_keeps_every_field`). Nên E3 không phải
mất dữ liệu; theo đề xuất (Q3) **không hỏi lại**, chỉ mời Ghi deal. Quyết định 21/10 "ghi deal có gắn
căn → căn tự sang Đã cho thuê" là chiều ngược lại và vẫn giữ.

**Hàm dùng chung (mới, `db/deals.py`):** `offer_deal_after_status(broker_id, new_status, result_kind)`
→ True khi `result_kind == "changed"` và `new_status == "rented"` và
`db.gate.requires_tier_readonly(broker_id, "commission")` (cùng cổng gói với "Ghi deal mới" ở
`feat_deals.cms_more`; `db/gate.py:34` commission = pro).

**Bot (`feat_listings.py`):**
- `set_status_cb`: khi `offer_deal_after_status(...)` đúng, thêm dòng đầu vào văn bản chi tiết
  `"🔑 Đã chuyển sang Đã cho thuê. {Pn} ghi deal luôn để tính hoa hồng nhé?"` và chèn hàng nút đầu
  bàn phím `"📝 Ghi deal"` → `callback_data="deal:new"` (luồng có sẵn `feat_deals.deal_new`,
  định tuyến `bot.py:1225`). Test chỉ đòi một nút có `callback_data` bắt đầu bằng `deal:`.
- `mark_rented` (`feat_listings.py:522`, callback `rented:`) cũng thêm cùng nút khi hàm chung đúng.
- Không đổi `_detail_content` (lần mở chi tiết sau không hiện lời mời).

**Web:** `api.set_status` (`webapp/api.py:617`) trả thêm `"offer_deal": bool` từ cùng hàm.
**Mini app (`pages-listings.js:61-75`):** khi `r.offer_deal`, thay vì đóng sheet ngay, đổi thân sheet
thành dòng "Đã chuyển sang Đã thuê" + dòng `UI.row` "Ghi deal cho căn này ›" mở
`F.open('/deals/new', { listing_id: l.id })` (form deal đã nhận `listing_id`, `pages-forms.js:722`)
+ dòng "Để sau" đóng sheet.

**E6 (xoá căn):** không sửa gì. Bot đã hỏi một lần (`delete_listing`, "✅ Xoá luôn"/"❌ Giữ lại"),
mini app hỏi bằng `PF.confirm` (`pages-listings.js:73`). Phép kiểm E2E đòi API tự giữ bước xác nhận là
sai hướng (mục 5).

**Test phủ:** `test_dl_e3_e6_status.py::test_rented_result_offers_record_deal`; đối chứng
`test_control_rented_round_trip_keeps_every_field`, `test_control_bot_delete_asks_once_and_keep_keeps`,
`test_control_bot_delete_confirm_deletes`. Phía mini app: mục 6.3.

### 3.3 E10 — form mini app cũ không được đè giá trị mới hơn

**Hiện trạng:** form sửa chỉ gửi trường đã đổi (`pages-forms.js:453` `listingBody(values, changed, true)`,
`forms.js:198` `changedNames`), nên form cũ đổi trường khác không đè giá bot vừa sửa (đối chứng). Lỗi thật:
đổi CÙNG trường trên form cũ — `webapp/api.py:484-488` chỉ so với dòng hiện tại, nên 9,8tr gõ trên form
đang hiện 9,5tr đè 10tr của bot mà không báo.

**Luật:** thân PUT có thể kèm `"expected": {tên trường: giá trị lúc form tải}`. Với mỗi tên có cả trong
`fields` và `expected`, máy chủ chuẩn hoá giá trị `expected` giống hệt giá trị `fields` (alias
`master_schema.FIELD_ALIASES`, `listing_rules.normalize_available_from` cho ngày, `_check_parsed_value`
cho trường có kiểm) rồi so với giá trị đang lưu. Rỗng (`None`, `""`, `[]`) coi là bằng nhau;
`private_note` so sau khi bỏ dấu `[bot_handoff_pending]`. Lệch bất kỳ trường nào → **không ghi gì**
(kể cả các trường khớp) và trả:
`409 {"error": "conflict", "fields": [tên lệch], "current": {tên: giá trị đang lưu}, "error_vi": ...}`.
Không có `expected` (form cũ đã cache) → hành vi main (đối chứng
`test_control_request_without_expected_keeps_old_contract`). `photo_add_urls` không so.

**Hàm dùng chung (mới, `db/listings.py`, cạnh `_check_parsed_value` dòng 377):**
`stale_listing_fields(parsed, expected_normalized)` → danh sách tên lệch (thuần).

**Máy chủ:**
- `webapp/api.py:419` `update_listing(broker_id, listing_id, fields, expected=None)`; kiểm xung đột
  SAU bước kiểm hợp lệ (dòng ~454-466) và TRƯỚC vòng ghi đầu tiên.
- `webapp/server.py:299-301` route PUT truyền `expected=_obj(r.body, "expected")`.
- `error_vi`: `"Căn này vừa được sửa ở nơi khác nên em chưa lưu gì. {Pn} tải lại trang để xem giá trị mới rồi sửa lại nhé."`
  (xưng hô qua `broker_pronoun`).

**Mini app:**
- `forms.js:289`: gọi `cfg.build(values, changedNames(), initial)` — thêm đối số thứ ba; nơi gọi cũ bỏ
  qua nên ra y như main (R25).
- `pages-forms.js` trang `/listings/:id/edit`: `build` thêm
  `b.expected = listingBody(initial, changed, true).fields` (cùng bộ chuyển với `fields` nên cùng kiểu;
  ví dụ diện tích "40" → 40), bỏ khoá `photo_add_urls` khỏi `expected`; `send` gọi
  `API.updateListing(id, body.fields, body.expected)`.
- `api.js:201` `updateListing(id, fields, expected)` — chỉ thêm `expected` vào thân khi được truyền.
- Trang sửa căn đặt `cfg.onConflict` (`forms.js:300`): `e.status === 409 && e.code === 'conflict'` →
  `banner('warn', 'Căn đã được sửa ở nơi khác', UI.errorText(e))` + liên kết "Tải lại" mở lại trang;
  trả `true`. Không tự ghi đè. (Hiện gì là Q2.)

**Bot:** không đổi lượt này (bot sửa một trường, đọc dòng hiện tại lúc ghi). Ghi vào mục 5.

**Test phủ:** `test_dl_e10_stale_edit.py` — `test_stale_same_field_edit_is_refused_with_conflict`,
`test_conflict_writes_nothing_of_the_request`, `test_mini_app_form_sends_the_loaded_value_of_each_changed_field`;
đối chứng `test_control_stale_form_other_field_keeps_bot_price`, `test_control_matching_expected_still_saves`,
`test_control_request_without_expected_keeps_old_contract`.

### 3.4 V6 — "Khách không đến" / "Huỷ lịch" trên bot hỏi lại; khách không đến vào mục theo dõi

**Hiện trạng:** `feat_viewings.vw_noshow` (`feat_viewings.py:560`) và `vw_cancelrem` (`:571`) đóng lịch
ngay lần chạm đầu; `write_core.close_viewing` (`write_core.py:277-321`) không mở lại lịch đã đóng. Mini app
đã hỏi (`pages-lists.js:353-354`). `db.today.followup_clients_for` (`db/today.py:49-77`) chỉ lấy khách gấp
hoặc im > 3 ngày, nên khách vừa liên hệ hôm nay mà không đến thì 3 ngày không hiện.

**Bot (`feat_viewings.py`), callback đi qua định tuyến có sẵn:**
- `vw:noshow:<vid>` (chạm đầu): nếu lịch còn mở → hỏi, KHÔNG đóng. Câu = câu mini app (bot = app):
  `"Ghi khách không đến? Lịch chuyển sang Đã huỷ với ghi chú Khách không đến."`; nút
  `"🚫 Ghi khách không đến"` → `vw:noshow:y:<vid>` và `"↩️ Quay lại"` → `vw:noshow:n:<vid>`.
- `vw:cancelrem:<vid>`: câu `"Huỷ lịch xem này? Lịch chuyển sang Đã huỷ, em vẫn giữ dòng để {pn} xem lại."`;
  nút `"❌ Huỷ lịch"` → `vw:cancelrem:y:<vid>` và `"↩️ Quay lại"` → `vw:cancelrem:n:<vid>`.
  (Nhãn nút xác nhận không được chứa "quay lại" hay "giữ"; nhãn nút không đến phải chứa "không đến".)
- Payload `y:<vid>` → `write_core.close_viewing(uid, vid, "no_show" | "cancelled")` và trả câu main
  `"Đã ghi khách không đến ạ."` / `"Đã hủy lịch xem ạ."`. Bấm lại: `close_viewing` trả "unchanged",
  không thêm ghi chú (test đếm `NO_SHOW_NOTE` = 1).
- Payload `n:<vid>` → vẽ lại tin nhắc: `feat_remind_viewings._feedback_text(viewing, vntime.now())` +
  `_feedback_markup(vid)` (`feat_remind_viewings.py:60-81`). Không ghi gì.
- Chạm đầu khi lịch đã đóng → `write_core.VIEWING_CLOSED_TEXT`, không hỏi. Lịch không thuộc môi giới →
  `write_core.VIEWING_NOT_FOUND_TEXT`. Mã lịch có dạng `vw:<12 hex>` (`db/viewings.py:117`), nên tách
  payload bằng tiền tố `y:` / `n:` trước.
- Hai câu hỏi đặt thành hằng/hàm trong `write_core.py` (cạnh `NO_SHOW_NOTE`, dòng 164), bot gọi.

**Theo dõi (hàm chung, bot = web):**
- `db/core.py` `_migrate_clients` (`:426`): thêm cột `noshow_at REAL` (NULL mặc định), theo mẫu có sẵn.
- `write_core.close_viewing`: khi `outcome == "no_show"` và thật sự đổi (`changed` True) và lịch có
  `client_id` → ghi `clients.noshow_at = now` (qua hàm db, không SQL trong write_core nếu có hàm sẵn;
  `db.update_client` nếu nhận cột mới, không thì thêm hàm `db.clients.mark_noshow`). Không gọi
  `touch_contact`. Kết quả trả về của `close_viewing` giữ nguyên khoá.
- `db/clients.py:278` `touch_contact`: thêm `noshow_at = NULL` vào câu UPDATE (mọi lần liên hệ đều
  xoá dấu — R1: liệt kê 10 nơi gọi và test của chúng).
- `db/today.py:49` `followup_clients_for`: điều kiện thành
  `urgency='urgent' OR noshow_at IS NOT NULL OR COALESCE(last_contact_at, created_at) < cutoff`;
  khách đã đóng (`CLOSED_CLIENT_STATUSES`) vẫn loại (đối chứng). Thứ tự: gấp → không đến (mới nhất
  trước) → im lâu (Q6).
- Dòng Hôm nay (`db/today.py:240-248`) và `api.get_today` (`webapp/api.py:1251-1259`): khách có
  `noshow_at` thì `sub`/`summary` thêm `"Khách không đến"` thay cho "0 ngày chưa cập nhật"; trả thêm
  `"reason": "no_show"` trong mỗi mục `followups` của web.

**Test phủ:** `test_dl_v6_noshow.py` — `test_bot_reminder_close_asks_once_first[noshow|cancelrem]`,
`test_bot_noshow_back_keeps_and_confirm_records_once`, `test_noshow_client_is_a_followup_until_next_contact[bot|web]`;
đối chứng `test_control_plain_cancel_is_not_a_followup`, `test_control_web_noshow_is_idempotent`,
`test_control_closed_client_is_never_a_followup`.

### 3.5 Z12 — ảnh rác / cắt cụt / GIF khai là jpeg phải bị từ chối

**Hiện trạng:** `photos.prepare_photo_bytes` (`photos.py:324-349`) bắt mọi lỗi PIL, ghi log
"photo compression failed; storing original" rồi coi byte là hợp lệ; `store_photo_bytes`
(`photos.py:414`) lưu rác thành `.jpg`, máy chủ trả 201.

**Hàm mới (thuần, `photos.py`):** `check_image_bytes(data)` → `None` khi hợp lệ, `"invalid_image"` khi không.
- Có PIL: `Image.open(BytesIO(data))`, `format` phải thuộc `{"JPEG", "PNG", "WEBP"}`, rồi `load()` để giải
  mã hết (ảnh cắt cụt ném lỗi; KHÔNG bật `ImageFile.LOAD_TRUNCATED_IMAGES`). Mọi lỗi → `"invalid_image"`.
- Không có PIL: chỉ kiểm chữ ký đầu tệp (JPEG `FF D8 FF`, PNG `89 50 4E 47 0D 0A 1A 0A`,
  WebP `RIFF....WEBP`).
- `store_photo_bytes` gọi `check_image_bytes` trước `prepare_photo_bytes`; lỗi → `return None` trước khi
  ghi tệp nào. `webapp/server.py:526-528` đã đổi `None` thành `400 {"error": "invalid_image"}` — không sửa.
- **Không đổi `prepare_photo_bytes`** (R1: `upload_photo_sync` ảnh Telegram cũng gọi, và
  `tests/test_photo_rules.py:80-85` giữ hành vi khi thiếu PIL).
- Ảnh PNG thật khai `image/jpeg` vẫn nhận (đối chứng), `image/gif` vẫn 415 (đối chứng).

**Test phủ:** `test_dl_z12_photo_upload.py` — `test_garbage_bytes_are_refused[jpeg|png|webp]`,
`test_truncated_jpeg_is_refused`, `test_gif_bytes_declared_as_jpeg_are_refused`; đối chứng
`test_control_real_image_is_stored[3]`, `test_control_png_declared_as_jpeg_is_still_accepted`,
`test_control_gif_type_is_415`.

---

## 4. Bảng test → mục

| Tệp | Đỏ trên main (xfail) | Đối chứng |
|---|---|---|
| test_dl_e3_e6_status.py | 1 (E3) | 3 |
| test_dl_e5_photo_delete.py | 6 (E5) | 2 |
| test_dl_e10_stale_edit.py | 3 (E10) | 3 |
| test_dl_v6_noshow.py | 5 (V6) | 3 |
| test_dl_z12_photo_upload.py | 5 (Z12) | 5 |
| **Tổng** | **20** | **16** |

---

## 5. Ngoài phạm vi (phép kiểm E2E sai hoặc để lượt khác)

- **E6**: đòi API PUT status=deleted tự giữ bước xác nhận. Sai hướng: luật repo là giao diện hỏi lại
  (bot nút "Xoá luôn"/"Giữ lại", mini app `PF.confirm`). Không đổi API.
- **E10**: thân "giá cũ 9,5tr + diện tích" không thể sinh ra từ form thật (form chỉ gửi trường đã đổi).
  Bot sửa trên câu hỏi cũ (mở câu hỏi sửa giá, web đổi giá, rồi gõ) chưa làm lượt này.
- **E5**: phép kiểm đòi bot từ chối xoá ảnh cuối — trái quyết định 19/10 (cho xoá). Theo quyết định.
- **Z12**: "thân lỗi thiếu error_vi" — sai: mini app dịch mã `invalid_image`/`photo_store_failed`
  qua `ui2.js` ERROR_TEXT kèm xưng hô (`pages-forms.js:347-349`). Không sửa.

---

## 6. Test

### 6.1 Chấp nhận: `tests/acceptance/dataloss/` (mục 4). Cả 36 phải xanh với và không với `--runxfail`.

### 6.2 Codex không viết test quyết định đạt/trượt. Được viết test phụ trợ cho hàm thuần mới
(`photo_rules.delete_choice_token/resolve_delete_choice`, `photos.check_image_bytes`,
`db.listings.stale_listing_fields`, `db.deals.offer_deal_after_status`), mỗi test chứng minh đỏ bằng
đột biến hàm sản phẩm (R5).

### 6.3 Cổng vòng 1 sẽ thêm (không phải việc của Codex, để Codex biết sẽ bị kiểm)
- Mini app: chạm × trên ảnh đã lưu gọi `PF.confirm` trước DELETE; trả lời "không" thì không gửi DELETE
  (cần chạy trình chạy trang với `host.onclick`).
- Mini app: đổi sang Đã thuê có `offer_deal` → hiện dòng Ghi deal mở `/deals/new?listing_id=`.
- Mini app: 409 `conflict` trên form sửa căn hiện banner, không xoá chữ đã nhập.
- R11 cho `photos:del:`/`photos:keep:`/`vw:noshow:y|n:`/`vw:cancelrem:y|n:`: bấm hai lần, sau reload,
  tin cũ, hai tin xen kẽ, nút của môi giới khác.
- Bot = web: cùng căn 1 ảnh xoá qua bot và qua web → cùng số ảnh, cùng trạng thái, cùng `hidden`.

### 6.4 Test cần xem lại (test cũ xanh trên main sẽ đỏ vì đổi hành vi có chủ đích — cổng xét, G2)
Không tự sửa; liệt kê trong báo cáo với dòng đỏ. Đề xuất sửa để cổng duyệt:
1. `tests/test_photosync_web.py::test_web_delete_entry_removes_bot_media_and_sendable_photo` (dòng 21-37)
   đòi web trả **400** khi xoá ảnh cuối — **trái quyết định 19/10** (cho xoá) và trái
   `test_web_last_photo_delete_matches_the_bot`. Nghi test sai; đề xuất đổi sang 200 + 0 ảnh +
   trạng thái giữ nguyên.
2. `tests/test_photo_rules_wired_bot.py::test_delete_last_photo_keeps_status` (dòng 108-118) và
   `tests/test_photosync_bot.py` hai test gọi thẳng `_handle_photo_delete_answer` rồi đòi ảnh đã xoá
   (`test_web_only_entry_is_viewed_and_deleted_by_its_display_number` ~dòng 30-45,
   `test_legacy_misaligned_row_deletes_displayed_entry_not_other_array_index` ~dòng 61-79): sau lượt
   này gõ số chỉ hỏi. Đề xuất: thêm bước bấm nút "🗑 Xoá" (gọi `photo_delete_confirm_cb`), giữ nguyên
   các khẳng định về ảnh còn lại.
3. `tests/test_remind_viewings.py::test_no_show_and_cancel_buttons_close_once_through_shared_rule`
   (dòng 230-249) và `::test_no_show_button_matches_the_web_close_route` (dòng 252-266) đòi chạm đầu
   `vw:noshow:`/`vw:cancelrem:` đóng lịch. Đề xuất: gửi `vw:<act>:y:<vid>`, giữ khẳng định.
Có thể đổi số đếm (chạy theo R26 rồi báo): `tests/test_today_parity.py`, `tests/test_bot_today_parity.py`,
`tests/test_remind_digest_html.py` (dùng `followup_clients_for`).

Không thấy test chấp nhận nào trong `tests/acceptance/dataloss/` mâu thuẫn với quyết định đã có.

---

## 7. Lệnh chạy (R3, R20, R26)

Mỗi tệp chạy riêng, `BOT_DB_PATH` trỏ tệp tạm mới:
```
python -m pytest tests/acceptance/dataloss -p no:cacheprovider -q
python -m pytest tests/acceptance/dataloss -p no:cacheprovider -q --runxfail
python -m pytest tests/test_photo_rules.py tests/test_photo_rules_wired_bot.py tests/test_photosync_bot.py tests/test_photosync_web.py tests/test_web_photo_upload.py tests/test_web_wiring_19_10.py tests/test_remind_viewings.py tests/test_viewing_parity.py tests/test_today_parity.py tests/test_bot_today_parity.py tests/test_remind_digest_html.py tests/test_required_listing_specs.py tests/test_required_listing_mutations.py tests/test_listing_quality.py tests/acceptance/clientbr_web tests/acceptance/pronoun -p no:cacheprovider -q
python scripts/dev/pregate.py --base f030ddc
python scripts/dev/sep_check.py
```
Cộng thêm mọi tệp test nhắc tên module đã sửa (`grep -rl` theo `feat_listings`, `feat_viewings`,
`write_core`, `photo_rules`, `photos`, `db.today`/`today`, `touch_contact`, `forms.js`, `pages-forms.js`,
`pages-listings.js`, `api.js`).

---

## 8. Câu hỏi cho chủ dự án

**ĐÃ QUYẾT 25/10 (chủ dự án chọn đúng phương án đề xuất của mọi câu dưới đây):** Q1 ảnh cuối cho xoá
(19/10); Q2 = A (409: không lưu gì, dải báo + nút Tải lại, giữ chữ đã gõ); Q3 = A (không hỏi, nút Ghi deal);
Q4 = A (theo dõi tới lần liên hệ kế tiếp hoặc khi đóng khách); Q5 = A (mini app cũng mời Ghi deal);
Q6 = A (Hôm nay: sau khách gấp, trước khách im lâu). Làm theo đúng các phương án này.

Test vòng 0 đã đi theo phương án đề xuất của Q2–Q4; nếu chủ dự án chọn khác, cổng sửa test trước khi
Codex làm.

**Q1. Xoá tới ảnh cuối — ĐÃ QUYẾT 19/10, không hỏi lại.** Cho xoá, trạng thái giữ nguyên, căn ẩn khỏi
gửi khách + nhãn "Nháp · thiếu ảnh". Test theo đúng quyết định này; phép kiểm E2E đòi chặn là sai.

**Q2. Form mini app mở từ trước, lưu một trường mà bot đã sửa sau đó: form hiện gì?**
- A (đề xuất): không lưu gì, hiện dải vàng "Căn đã được sửa ở nơi khác" kèm câu máy chủ và nút
  Tải lại; chữ đã gõ vẫn còn để môi giới tự chọn. Lý do: không ghi đè âm thầm, không mất chữ đã gõ.
- B: không lưu, hiện cạnh từng ô giá trị mới của máy chủ ("Bot vừa đổi thành 10tr") với nút Giữ của tôi /
  Dùng giá mới. Lý do: ít bước hơn nhưng UI phức tạp hơn, thêm một vòng.
- C: lưu đè như cũ nhưng báo sau khi lưu. Lý do: không chặn ai, nhưng giá mới của bot vẫn mất.

**Q3. Đổi căn sang "Đã cho thuê" trên bot: hỏi lại trước hay không?**
- A (đề xuất, test theo): không hỏi; kết quả có dòng mời và nút "📝 Ghi deal" (luồng Ghi deal mới có
  sẵn). Lý do: đổi trạng thái hoàn tác được bằng "Đánh dấu còn trống", không mất trường nào (đã đo).
- B: hỏi lại một lần rồi mới đổi, sau đó mời Ghi deal. Lý do: chặn bấm nhầm, thêm một chạm mỗi lần.
- C: không hỏi, nút Ghi deal mở thẳng form deal đã điền sẵn căn này (cần thêm một callback mới ở bot.py,
  làm sau E2EFIX3).

**Q4. Khách không đến nằm trong danh sách theo dõi bao lâu?**
- A (đề xuất, test theo): tới lần liên hệ kế tiếp (gọi, xem xong, mọi việc ghi "liên hệ") hoặc khi
  khách đóng. Lý do: đúng việc cần làm là gọi lại khách; liên hệ xong thì hết việc.
- B: như A nhưng tự rơi khỏi danh sách sau 7 ngày dù chưa liên hệ. Lý do: tránh danh sách đầy khách
  đã bỏ, nhưng có thể mất khách.
- C: chỉ ngày hôm sau (một lần nhắc). Lý do: gọn nhất, dễ bị bỏ quên.

**Q5. Mini app có mời Ghi deal sau khi đổi sang Đã thuê như bot không?**
- A (đề xuất): có, sheet đổi trạng thái hiện thêm dòng "Ghi deal cho căn này ›" mở form deal đã điền
  căn. Lý do: bot = mini app (quyết định 18/10).
- B: không, chỉ bot mời; web để môi giới tự vào Hoa hồng. Lý do: ít việc hơn nhưng lệch bot.

**Q6. Trên dòng Hôm nay (bot chỉ hiện 1 khách theo dõi), khách không đến xếp ở đâu?**
- A (đề xuất): sau khách gấp, trước khách im lâu; nhiều khách không đến thì người mới vắng trước.
  Lý do: khách vừa vắng là việc nóng nhất có thể cứu được.
- B: xếp chung theo ngày liên hệ cũ nhất như hiện nay. Lý do: không đổi luật xếp cũ, nhưng khách vừa
  vắng hôm nay sẽ đứng cuối và thường không hiện trên bot.
