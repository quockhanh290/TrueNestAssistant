# CXDRAFT — căn nháp giống căn đã có / nháp khác hiện như tin trùng trong "Cần xem" (Opus, vòng 0, 08/11/2026)

Nhánh `cxdraft` trên main `b34f516`. Test chấp nhận: `tests/acceptance/cxdraft/` (luật R21: coder
không sửa/đổi tên/skip/xfail; test sai thì dừng, báo tệp:dòng + lý do).

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/cxdraft -q -p no:cacheprovider

Khanh quyết 08/11: mục `draft` (căn nháp `status IN ('draft','pending_info')`) trên màn Cần xem — nếu
nháp GIỐNG một căn đã có của cùng môi giới thì hiện như tin trùng: thẻ căn cũ để so + hai nút
**[Giữ làm căn mới] [Cập nhật căn cũ]**. Nếu giống một NHÁP cũ hơn: thẻ nháp đó + **[Giữ riêng] [Gộp vào nháp kia]**.
Không giống gì thì giữ y **[Xoá nháp] [Mở form xác nhận]**.

## 0. Đo trên dữ liệu thật (bản sao chỉ đọc của broker_bot.db, 08/11)

Chạy đúng hàm DUPUPDATE `db.find_duplicate_listing` (như `write_core.py:109`) cho mọi nháp thật:

| Nháp | Kết quả | Lý do (đã xác minh bằng chạy hàm) |
|---|---|---|
| `tg:985dfb7dfcbc` (8214732977, homestay 3PN 35tr, tạo 03/11) | **không trùng** với `tg:b87c80d65484` | Ảnh: căn cũ 0 hash → không so được. Chữ: khác. Trường: cùng 3PN + 35tr nhưng **vị trí không khớp**: nháp `district=None`, `building_name='Homestay'` (parser đọc nhầm chữ "homestay"), đường Nguyễn Văn Thoại; căn cũ Thanh Khê, đường Hải Phòng, không có toà. Luật đòi cùng quận hoặc cùng toà (cả hai đều biết). Thử bơm quận Thanh Khê cho nháp: vẫn không trùng vì **hai đường khác nhau** (luật 06/11). Chỉ khi bỏ cả đường mới trùng. |
| 3 nháp còn lại của 8214732977 | không trùng | — |
| `tg:ebbdc653c66f` ↔ `tg:ecd956958907` (Kevin 9119079238, cả hai là **nháp**) | trùng **nhau** theo ảnh | Hàm trả nháp kia làm "căn cũ" theo cả hai chiều → cần luật một chiều (mục 1). |

Kết luận: luật DUPUPDATE **không** coi cặp Khanh nêu là trùng; theo dữ liệu đúng là hai căn khác nhau (căn cũ
là căn thử "[CĂN THỬ từ RentInDanang]" ở Hải Phòng/Thanh Khê; nháp ở hẻm Nguyễn Văn Thoại, An Thượng).
**Khanh 08/11 (Q2): GIỮ luật so trùng hiện tại, không nới.** Nháp này hiện như nháp thường.

## 1. Luật chọn — MỘT hàm so trùng (Khanh 08/11: Q1 = CÓ hỏi gộp nháp↔nháp)

- Chỉ dùng `db.find_duplicate_listing(broker_id, parsed=…, raw_text=…, photo_hashes=…, exclude_id=draft_id)`
  (`db/listings.py:1194`; cũng là hàm bot gọi ở `feat_intake.py:2212`, `db/paste_drafts.py:612`, `write_core.py:109`).
  Gọi qua thuộc tính `db.find_duplicate_listing` lúc chạy (test thay bằng spy). **Không** viết lại luật giá
  ±10%/số PN/quận/đường/ảnh/chữ ở chỗ khác.
- Đầu vào từ hàng nháp: `parsed`, `raw_text`, ảnh = một nhóm `(dhash, phash)` cho mỗi khoá trong
  `photo_hashes`/`photo_phashes` của nháp.
- Tập ứng viên theo DUPUPDATE: cùng `broker_id`, bỏ `deleted`, bỏ căn có `duplicate_of`; **đã thuê/đang cọc/hết
  hạn vẫn tính** ("Cập nhật căn cũ" mở lại về `submitted` như bot).
- **Ưu tiên căn đã đăng** (Khanh 08/11): lần gọi 1 với tham số mới `skip_statuses=("draft","pending_info")`
  (mặc định `()` → bot không đổi; lọc ứng viên trước khi so, cả nhánh ảnh/chữ lẫn `find_potential_duplicates`).
  Có kết quả → câu hỏi "căn cũ". Không có → lần gọi 2 không lọc; mọi kết quả lúc này chắc chắn là nháp (căn
  đã đăng nào khớp thì lần 1 đã thấy). Vẫn chỉ một luật so, tham số chỉ chọn tập ứng viên.
- **Nháp↔nháp chỉ hỏi ở MỘT mục** (Khanh 08/11): chỉ giữ ứng viên nháp **cũ hơn** nháp đang xét (so
  `(created_at, id)`); nháp mới hơn gộp vào nháp cũ hơn. Giới hạn đã biết: nhánh ảnh/chữ trả một kết quả; nếu đó
  là nháp mới hơn thì nháp đang xét không hỏi gì, kể cả khi còn nháp cũ hơn khớp ít ảnh hơn.
- Không hỏi khi: nháp có `duplicate_of`; nháp đang có hold trùng `open` (đã hiện là `dup`, như nay); nháp có hold
  trùng **đã trả lời** (`answered` hoặc `kept`). Hold `expired` không chặn.

## 2. Hàm dùng chung (`review_queue.py`)

| Hàm | Làm gì |
|---|---|
| `draft_match(broker_id, row)` | Áp mục 1, trả `None` hoặc `{"old_ids": [≤3], "match_by", "into_draft": bool}`. Chỗ duy nhất `_collect`, `get_item`, `draft_update`, `draft_keep` dùng. |
| `draft_update(broker_id, listing_id, old_id=None, *, source, now=None)` | Nháp phải là nháp của broker (`not_found`/`gone`); chạy lại `draft_match` lúc bấm (hết trùng → `gone`); `old_id` ngoài danh sách → `bad_target`. Tạo hold `create_duplicate_hold(broker_id, listing_id, "listing", old_ids)` rồi gọi **`dup_update` có sẵn** (không chép thân hàm), truyền `photo_hashes` (dưới). Kết quả giữ y DUPUPDATE: thêm ảnh mới (trùng hash bỏ qua), trường đã có giá trị khác → `listing_supplement_conflicts` (Đổi/Giữ), **không ghi đè giá**, nháp → `deleted` + `duplicate_of=old_id` (`db/listing_dupupdate.py:258-261`), hold `answered`. Trả `open="/listings/<old>"`. |
| ↳ khi `into_draft` ("Gộp vào nháp kia") | Như trên vào nháp B, **nhưng B không bao giờ được đăng**: thêm tham số `publish=True` cho `dup_update` và `update_listing_from_duplicate`; `publish=False` thì (a) bỏ bước mở lại `status → submitted` (dòng 252-256 hiện đổi cả `draft`/`pending_info` sang đăng), (b) điền trường còn trống **không** qua đường tự đăng: `listing_rules.edit_listing_field` tự đăng nháp `pending_info` khi đủ trường (`db/listing_rules.py:895-905`) → cần lối điền giữ nguyên trạng thái (vẫn kiểm giá trị như `edit_listing_field`). Trả `open` = form xác nhận của B (`/listings/<B>/edit…`, như `item.form` của B). |
| `draft_keep(broker_id, listing_id, *, source, now=None)` | "Giữ làm căn mới" / "Giữ riêng": ghi hold đã đóng `status='kept'` (bảng `listing_duplicate_holds`, không thêm cột); nháp giữ trạng thái; trả `{"ok", "listing_id", "open": form của nháp}`. Gọi hai lần vẫn ok. |

`photo_hashes` cho `draft_update`: với mỗi entry ảnh của nháp, tìm hash đã lưu theo `web_url`, rồi
`"telegram:"+file_id`, rồi `file_id` (photo_store lưu theo `web_url`, `photo_store.py:111`), đặt dưới khoá
`listing_dupupdate._photo_key(entry)` = `(dhash, phash)`. Thiếu bước này thì ảnh trùng bị chép sang căn cũ.

## 3. API (`webapp/api_canxem.py`)

- `ACTIONS["draft"] = ("delete", "update", "keep")` (route tự sinh từ ACTIONS, `webapp/server.py:548`).
- `POST /api/canxem/draft/<id>/update` body `{old_id?}` → `draft_update`; `…/keep` → `draft_keep`. Mã: 200;
  400 `bad_target` (old_id không phải ứng viên, kể cả căn của môi giới khác); 404 nháp không phải của mình;
  409 `gone`. `_public` giữ `open`, `listing_id`, `conflicts`.
- `GET /api/canxem` mục `draft` luôn có khoá `old_id` (id hoặc `null`); có thì `sub = "giống " + nhãn`.
- `GET /api/canxem/draft/<id>` luôn có khoá `old` (giữ `missing`, `form`): `null` hoặc `{id, title, fields,
  kind:"listing", status}` (`status` là nháp → trang dùng cặp nút gộp nháp); thêm `old_ids`, `match_by`, `diff`
  (cách tính như `dup`), `new` = `{title, fields, photo_count}`.

## 4. Mini app (`pages-canxem.js`)

- Danh sách: dòng nháp có `old_id` dùng icon/nhãn Tin trùng; không có thì như nay.
- `old` là căn đã đăng: như màn `dup` (ảnh, `compare(d)`, link "Xem căn cũ ›"); nút đáy secondary
  **Giữ làm căn mới** (`keep` → `App.go(res.open)`), main **Cập nhật căn cũ** (`update` + `old_id` → `res.open`;
  có `conflicts` thì toast như `dup`).
- `old.status` là `draft`/`pending_info`: câu "Căn nháp này giống một nháp khác", cùng bảng so; secondary
  **Giữ riêng** (`keep`), main **Gộp vào nháp kia** (`update` → `App.go(res.open)` = form xác nhận nháp B).
- Không có `old` → giữ y [Xoá nháp][Mở form xác nhận].
- Bốn trạng thái đã có ở `UI.load`; thêm: 409 khi bấm → toast + về danh sách tải lại. Không mã hex, không `fetch(`.

## 5. Tệp coder được sửa

`review_queue.py`, `webapp/api_canxem.py`, `db/listings.py` (chỉ thêm `skip_statuses`), `db/listing_dupupdate.py`
(`publish=`, đọc hold đã trả lời nếu cần), `db/listing_rules.py` (chỉ nếu cần lối điền trường không tự đăng),
`webapp/static/v2/pages-canxem.js`, `webapp/static/v2/api*.js` nếu cần. Không sửa `feat_intake.py`, `write_core.py`.
Mọi tham số mới có mặc định giữ y hành vi bot.

## 6. Test cũ có thể đổi kết quả

- `tests/acceptance/canxem/test_canxem.py::test_unsaved_drafts_listed_with_missing_count_published_and_deleted_not`:
  nháp nay có `old_id`; test chỉ kiểm kind + `missing_count` nên vẫn xanh.
- `tests/acceptance/cxthumb/test_cxthumb.py`: `thumb` không đổi.
- Sửa `update_listing_from_duplicate` thì chạy lại `tests/acceptance/dupupdate` (cần corpus, mục 9).

## 7. Quyết định / câu hỏi

- **Q1 — Khanh 08/11: CÓ** hỏi gộp nháp↔nháp; chỉ nháp mới hơn hỏi, gộp vào nháp cũ hơn; không đăng B, mở form
  xác nhận của B; nháp giống cả căn đã đăng lẫn nháp khác → ưu tiên căn đã đăng.
- **Q2 — Khanh 08/11: GIỮ** luật so trùng, không nới.
- **Q3** (để sau) "Mở lại nháp" trong bot (`drafts:resume`) có hỏi trùng không.

## 8. Chưa ai kiểm

Hiệu năng: mỗi lần mở danh sách / Hôm nay chạy so trùng tối đa 2 lần cho mỗi nháp (thật: nhiều nhất 4 nháp ×
19 căn) — chưa đo thời gian.

## 9. Đã thử trước khi giao (vòng 0)

- Trên `b34f516`: 19 đỏ đúng lý do (thiếu `old_id`/`old`, hàm so không được gọi, `update`/`keep` trả 404, trang
  chưa có nút), 2 xanh là `test_control_*`.
- Bản thử nhanh theo mục 1–3 (cây vứt đi, đã xoá): 21/21 xanh. Đột biến bị bắt: bỏ chuyển hash ảnh; coi hold
  `expired` là đã trả lời; gộp nháp mà vẫn đăng B; bỏ lọc "nháp cũ hơn"; bỏ lượt ưu tiên căn đã đăng.
- `tests/acceptance/dupupdate` cần `.coord/fwdfix/sim/corpus.json` (không track); đã chép vào cây này từ
  `D:\TrueNest\TrueNestAssistant\.coord\fwdfix\sim\`.
- Test trang chỉ kiểm chữ nút + action `keep` trong tệp; hành vi màn kiểm bằng ảnh 390px ở vòng chốt.
