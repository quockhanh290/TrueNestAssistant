# PHOTOFIX2 — đặc tả vòng 0 (Opus, 12/11/2026 giờ VN), main 4fd471b

Bốn lỗi, Khanh quyết 12/11: làm luôn. Test chấp nhận: `tests/acceptance/photofix2/` (R21: người code không sửa).
Nhãn: **[XM]** đã xác minh (đọc code + có số) · **[TBC]** thiếu bằng chứng · **[CAK]** chưa ai kiểm.
Số đo hiện trạng: `.coord/photofix2/measure.py` (chỉ đọc sqlite, `mode=ro`) trên bản sao `broker_bot.db` lúc 22:46
Calgary 11/11 (bản sao của rà soát dup-2026-11-12). Bản sửa tham chiếu (vứt đi, chỉ để chứng minh test xanh được):
`.coord/photofix2/ref_all.diff` — 24/24 xanh trên main và trên nhánh dupfix (aaed61e). Không chép nguyên văn: nó
thiếu đường cũ của bot, việc chạy định kỳ, và câu chữ (xem từng mục).

Số test: 24 = **19 đỏ trên main** đúng lỗi + **5 xanh** (ca đang đúng, tên `test_guard_*`).
| Tệp | Đỏ | Xanh |
|---|---|---|
| test_pf2_upload_retry.py (lỗi 1) | 7 | 1 |
| test_pf2_deleted_photo_hash.py (lỗi 2 + luật H) | 4 | 2 |
| test_pf2_dup_hold_close.py (lỗi 3) | 8 | 2 |

Chạy: `python -m pytest tests/acceptance/photofix2 -n 4 -p no:cacheprovider` (≈40 giây). Ảnh là ảnh RID thật
(`E2E_RID_PHOTOS`, mặc định `D:\TrueNest\TrueNestAssistant\photos`), chọn từ `scripts/e2e/fixtures/rid_photo_manifest.json`.
Mạng giả ở đúng một chỗ `urllib.request.urlopen` (Telegram + R2), không gọi R2 thật.

---

## 1. Tải ảnh lỗi thì không thử lại

### Cơ chế hiện tại [XM]
Đường thật (bot nhận ảnh): `feat_intake._start_photo_store` (feat_intake.py:97-103) → `photo_store.schedule_new_photos`
→ `_store_entry` (photo_store.py:62-83) → `_upload_entry` (photo_store.py:38-59) → `photos.upload_photo_sync`
(photos.py:596-630).

| Chỗ hỏng | Ảnh nằm ở đâu sau đó | Ai thử lại |
|---|---|---|
| R2 PUT lỗi | `_r2_put` thử **2 lần liền, không chờ** (photos.py:285-296). Hỏng thì `upload_photo_sync` lấy bản cục bộ `/media/<uuid>.jpg` làm `web_url` (photos.py:613), mã băm lưu theo URL đó. Ảnh **không mất** (test guard xanh), nhưng nằm trên đĩa máy Windows, không có dấu vết nào ngoài một dòng log. | Không ai. Chỉ `scripts/push_photos_r2.py --apply` chạy tay. |
| Ảnh gốc lên R2 được, ảnh nhỏ (thumb) lỗi | `_r2_put_with_thumb` vẫn trả True (photos.py:389-407) → `thumb_url()` trỏ tới tệp không có. | Không ai. [TBC: giao diện có lùi về ảnh gốc khi thumb 404 hay không — chưa kiểm] |
| Telegram getFile/tải lỗi | getFile thử 3 lần (photos.py:160-185), tải tệp 1 lần (photos.py:190-198). Hỏng thì entry chỉ có `telegram_file_id`, **không có mã băm** (dò trùng mù với ảnh này). | 1 lần lúc nhận + 1 lần lúc bấm lưu (`retry_failed=True`, feat_intake.py:3308; giới hạn `limit = 2`, photo_store.py:65). Bộ đếm `_attempts` nằm trong bộ nhớ: khởi động lại bot là mất, và không có gì gọi lại. Môi giới thấy câu "Ảnh vẫn lưu trong chat Telegram…" (feat_intake.py:3339) chỉ khi lưu qua bot. |

Số đo bản sao 11/11: 321 tin chưa xoá, **1693/1693 ảnh đã lên R2**, 0 ảnh `/media/`, 0 ảnh chỉ-Telegram [XM].
Tức là hôm nay chưa có ảnh nào kẹt; lỗi là thiếu cơ chế, không phải đã mất dữ liệu. Production bật R2
(`start-all.ps1:136 R2_PHOTOS_ENABLED=1`).

### Hành vi đúng (test chấp nhận cố định giao diện dưới đây)
1.1 **Thử ngay trong một lần lưu:** `photos.R2_PUT_ATTEMPTS = 3`, chờ giữa các lần theo `photos.R2_PUT_DELAYS = (1, 4)` giây
    (biến mô-đun, test đặt về 0). *Mặc định chờ Khanh.* Test: `test_r2_busy_twice_then_ok_still_lands_on_r2`.
1.2 **Ghi dấu vết bền ngay khi hỏng:** mô-đun mới `db/photo_retry.py`, bảng `photo_upload_retries`
    (khoá `listing_id, entry_id, reason`; cột `attempts, next_at, status, last_error, created_at, updated_at`).
    `reason`: `"r2"` (R2 bật mà ảnh chỉ lưu được `/media/`) hoặc `"fetch"` (không tải được từ Telegram).
    `status`: `"pending"` → `"done"` | `"failed"` (hết lượt) | trạng thái khác `pending` khi ảnh/tin đã bị xoá
    (tham chiếu dùng `"dropped"`; test chỉ đòi khác `pending`). Hàm đọc: `list_retries(listing_id=None, status=None)`
    trả list dict có ít nhất `listing_id, entry_id, reason, status, attempts`. Ghi trong `photo_store._upload_entry`
    (đường nhận ảnh) — R24: luật nằm ở `db/photo_retry.py` + `photo_store.py`, không ở handler.
1.3 **Thử lại sau:** `photo_store.retry_pending(bot_token, *, now=None)` (async) chạy các hàng `pending` có `next_at <= now`:
    - `r2`: đẩy tệp `/media/` lên R2 (dùng lại `photos._r2_url_for_local`), đổi `web_url` sang URL R2 và **chuyển khoá
      mã băm** từ URL cũ sang URL mới trong cả `photo_hashes` và `photo_phashes` (như `scripts/push_photos_r2.py:62-90`;
      R15: tách phần chung thành một hàm, script gọi lại hàm đó).
    - `fetch`: tải lại từ Telegram rồi lưu như `_upload_entry` (web_url + mã băm).
    - Ảnh hoặc tin đã xoá trong lúc chờ: không ghi gì, không đẩy gì, hàng thôi `pending`.
    - Hỏng: `attempts+1`, `next_at = now + RETRY_DELAYS[attempts]`; sau `len(RETRY_DELAYS)` lần thử sau → `failed`,
      không bao giờ thử nữa. `db.photo_retry.RETRY_DELAYS = (300, 1800, 7200)` giây (5 phút, 30 phút, 2 giờ).
      *Mặc định chờ Khanh.* Lần đầu chờ `RETRY_DELAYS[0]` kể từ lúc hỏng.
    - Bot đăng ký `job_queue.run_repeating(..., interval=600)` gọi `retry_pending` (giống `_expire_duplicate_holds_job`,
      bot.py:181). Không test chấp nhận (chạy định kỳ), người code tự thêm test đơn vị.
1.4 **Hết lượt vẫn thấy được:** hàng `failed` còn trong bảng; ảnh vẫn giữ nguyên (`/media/` hoặc Telegram), không xoá.
    Chỗ hiện cho người (môi giới hay admin) **chờ Khanh quyết** (câu hỏi Q2); vòng này chỉ đòi dấu vết trong DB + log.

Ca biên đã có test: R2 bận 2 lần rồi được; R2 hỏng hẳn (ảnh không mất — guard); hàng chưa tới giờ thì không đụng R2;
Telegram hỏng rồi lành; hết lượt → `failed` và lần chạy sau không PUT nữa; ảnh bị xoá trong lúc chờ.
Ca biên chưa test (người code phải xử lý, gate đọc code): hai lần `retry_pending` chạy chồng nhau (khoá theo hàng,
`UPDATE ... WHERE status='pending'` trả rowcount); đường cũ `_legacy_store` (feat_intake.py:3276-3288, khi không có lần
nhận) và ảnh tải từ web (`photos.store_photo_bytes`, photos.py:478-506) cũng phải ghi hàng `r2` khi lùi về `/media/`
(ảnh web chưa có entry lúc tải: ghi khi lưu tin, hoặc quét `/media/` lúc chạy job khi R2 bật — chọn một, ghi lý do);
thumb hỏng (mục trên) nên ghi `reason="thumb"` hoặc gộp vào `r2` — ghi lý do.

## 2. Xoá ảnh vẫn để lại mã băm

### Cơ chế [XM]
`write_core.delete_listing_photos` (write_core.py:409-429) gọi `listing_photos.delete_entry`, hàm này **đã trả đúng tập
khoá băm cần bỏ** (`"telegram:<file_id>"` và `web_url`, listing_photos.py:133-144), nhưng write_core chỉ dùng nó như cờ
(`if dropped: deleted += 1`) rồi ghi lại `photos`; `photo_hashes` / `photo_phashes` giữ nguyên. Ai đọc hai cột này đều
còn thấy ảnh đã xoá:
- luật trùng cùng môi giới `db.find_duplicate_listing` (db/listings.py:1316-1317; DUPFIX: `_DupContext` + `listing_hash_groups`);
- luật cùng căn giữa môi giới `db/same_unit.py:93,105` → kho căn của khách (renter_stock.py:73);
- `find_listings_by_hash` (db/listings.py:832-856), gộp ảnh DUPUPDATE (db/listing_dupupdate.py:318-333).
Bot (feat_listings.py:744) và web (webapp/api.py:703) cùng gọi hàm này → sửa một chỗ là bot = web.
Bản sao 11/11: 0 tin có khoá băm lạ [XM] — chưa ai xoá ảnh trên dữ liệu thật; lỗi là cơ chế.

### Hành vi đúng
2.1 Xoá entry nào thì bỏ mọi khoá băm `delete_entry` trả về khỏi cả `photo_hashes` và `photo_phashes`, **cùng lần ghi**
    với `photos` (một `db.update_listing(listing_id, photos=..., photo_hashes=..., photo_phashes=...)`).
2.2 Ảnh còn giữ không mất mã băm nào (guard trong test 1 và hai test guard).
2.3 Không đổi chữ ký `delete_listing_photos` (R1). Tham chiếu: 7 dòng trong write_core.py.

Ca biên đã test: xoá 1/3 ảnh qua web; xoá 2/3 qua bot so với web cho cùng kết quả; 2 ảnh đã xoá không còn làm báo trùng
(giá lệch 33% để luật trường không xen vào, đúng cả trên main lẫn dupfix); ảnh còn giữ vẫn báo trùng; luật H: 2 ảnh chung
đã xoá thì hai môi giới hết là "cùng căn", ảnh chung còn giữ thì vẫn cùng căn.

## 3. Câu hỏi trùng vẫn mở sau khi xoá/gộp tin

### Cơ chế [XM]
Câu hỏi = một dòng `listing_duplicate_holds` (db/listing_dupupdate.py:14-24): `draft_id` là tin mới, `old_ids` là các căn cũ.
- Xoá tin là xoá mềm: bot (feat_listings.py:591) và web (`PUT /api/listing/<id>/status`, webapp/api.py:818; Cần xem
  "Xoá" bản nháp, review_queue.py:858-868) cùng đi `listing_rules.change_listing_status` → `db.set_listing_status`
  (db/listing_rules.py:851). Không chỗ nào đụng câu hỏi.
- Gộp ("Cập nhật căn cũ") đặt tin nguồn `status='deleted', duplicate_of=<căn cũ>` (db/listing_dupupdate.py:390); câu hỏi
  đang trả lời thì đóng `answered`, nhưng **câu hỏi khác có tin nguồn trong `old_ids`** vẫn mở.
- Luật dọn (`expire_duplicate_holds`, `expire_duplicate_holds_listed`, listing_dupupdate.py:194-282) chỉ đóng khi tin mới
  **không còn dòng nào** (`NOT EXISTS`); xoá mềm thì dòng vẫn còn. DUPFIX2 `recheck_open_duplicate_holds` bỏ qua tin
  đã xoá (`continue` và "not this rule's business").
- Hậu quả thấy được: Cần xem giấu câu hỏi khi tin **mới** đã xoá (review_queue.py:117-119), nhưng khi tin **cũ** đã xoá
  vẫn hiện dòng "Tin trùng" với dòng phụ "tin trùng" (không còn căn để gộp; bấm Cập nhật thì "Tin cũ không còn nữa.");
  bot vẫn giữ nút trên tin nhắn câu hỏi; `get_duplicate_hold(uid, None)` (feat_intake.py:3180) có thể chọn nhầm câu hỏi đó.
Bản sao 11/11: 76 câu hỏi mở, 0 trỏ tới tin đã xoá (mới có 2 tin bị xoá) [XM] — chưa xảy ra trên dữ liệu thật.

### Hành vi đúng
3.1 Một hàm dùng chung trong `db/listing_dupupdate.py` (tham chiếu: `close_holds_for_gone_listing(listing_id)`), gọi ở
    **mọi chỗ một tin thành `deleted`**: `listing_rules.change_listing_status` khi `new_status == "deleted"` và
    `update_listing_from_duplicate` sau dòng 390. Không đặt vào `db/listings.py` (tránh đụng DUPFIX, xem mục 5).
3.2 Câu hỏi có `draft_id` = tin đó → đóng `status='stale'` (đóng bởi máy; cùng chữ với DUPFIX2). Tin đó nằm trong
    `old_ids` → bỏ khỏi `old_ids` (giữ thứ tự); hết `old_ids` → `stale`. Chỉ câu hỏi `status='open'`, `held_kind='listing'`.
3.3 Câu hỏi đã có tin nhắn bot (`msgs`) mà bị đóng → xếp `dup_question_closed` vào outbox (payload `broker_id, token, note`)
    **kể cả khi xoá từ bot** (tin nhắn bị bấm là tin xoá, không phải câu hỏi; khác `_queue_dup_closed` review_queue.py:551
    vốn bỏ qua source bot). Chữ `note`: đề xuất "Tin đã xoá, em đóng câu hỏi này." — chờ Khanh duyệt câu chữ (Q4).
3.4 Bấm nút trên câu hỏi `stale` (bot) đang hiện "Câu hỏi này đã được trả lời rồi ạ ✓" (feat_intake.py:3195) — sai nghĩa.
    Đổi thành "Tin này không còn nữa." cho `stale`. Không có test chấp nhận (câu chữ chờ Q4); người code thêm test đơn vị.
3.5 Không đổi: đổi sang "đã thuê"/"đang đàm phán" không đóng câu hỏi (guard).

Ca biên đã test: xoá nháp mới ở Cần xem (web); xoá căn cũ qua web và qua bot (bot = web); xoá tin mới đã đăng qua bot;
câu hỏi hai căn cũ xoá một còn một; gộp A→B đóng câu hỏi "D giống A"; Cần xem không còn dòng; outbox nhận đúng token;
guard: xoá tin không liên quan, đổi trạng thái thuê.

## 4. Trùng giữa các môi giới trên "web công khai"

### Dò bề mặt [XM]
- **Chưa có trang web công khai nào liệt kê căn.** Route công khai (`public=True`) trong webapp/server.py chỉ có:
  `/api/health`, `/api/renter/texts/*`, `/api/renter/schedule-texts/*`, `/s/<token>` + `/s/<token>/book|report`
  (server.py:330-413). `/s/<token>` là trang chia sẻ **của một môi giới** cho một khách, gồm căn môi giới đó tự chọn —
  không gộp nhiều môi giới nên không có trùng giữa môi giới. Quyết định 19/10 "căn qua dedup tự lên web" chưa có code.
- Bề mặt gần nhất là **kho căn cho khách thuê** (`GET /api/renter/stock/<request>`, role renter, cần initData bot khách):
  `renter_stock.stock_units` (renter_stock.py:65-78) gộp theo luật H `db.same_unit.same_unit_groups`, mỗi nhóm một dòng
  với giá thấp nhất, "Xin xem" gửi cho mọi môi giới trong nhóm (renter_stock.py:207-215) — **đúng quyết định 5/11**.
- Trang đề xuất của khách (`renter_offers`) ghép đề xuất của nhiều môi giới, **không gộp cùng căn** [XM: không gọi
  same_unit]. Quyết định 29/10/5/11 chỉ nói về kho; đề xuất có gộp hay không chưa ai quyết (Q3).
- Lỗ hổng duy nhất tìm thấy ở luật H là lỗi 2: ảnh đã xoá vẫn ghép hai môi giới thành một căn → sửa ở write_core (mục 2),
  test `test_deleted_photos_no_longer_join_two_brokers_as_one_unit`.
- Chưa có test nào gọi `stock_units` / `same_unit_groups` trên đường kho (tìm trong tests/: 0 tệp) [XM]; chất lượng luật H
  trên dữ liệu thật chưa đo được (0 nhóm vì 302/321 tin một tài khoản, rà soát 12/11 mục 1) [CAK].

### Giao phiên khách thuê (không sửa ở lượt này; renter_*.py, webapp/share.py chỉ đọc)
- K1: test đường kho thật (2 môi giới, cùng căn theo ảnh RID, giá khác nhau → 1 dòng giá thấp nhất; "Xin xem" tới cả hai).
- K2: nếu Khanh muốn (Q3), trang đề xuất gộp cùng căn bằng `same_unit_groups`.

## 5. Chỗ đụng DUPFIX (nhánh dupfix aaed61e, chưa gộp)
- Không sửa `db/listings.py`, `feat_intake.py`, `review_queue.py`, `db/__init__.py` (DUPFIX đang sửa). Lỗi 3 sửa ở
  `db/listing_dupupdate.py` + `db/listing_rules.py`; lỗi 2 ở `write_core.py` hàm `delete_listing_photos` (DUPFIX chỉ đổi
  3 dòng ở write_core.py:118-ish, khác hàm; `git apply --3way` sạch).
- Tương tác có lợi: DUPFIX2 gắn `recheck_open_duplicate_holds` vào `update_listing(photo_hashes=...)`. Sửa lỗi 2 ghi lại
  `photo_hashes` → sau khi gộp DUPFIX, xoá ảnh sẽ tự kiểm lại câu hỏi đang mở dựa trên ảnh đó. Không test ở đây (cần DUPFIX).
- `status='stale'` dùng chung nghĩa "máy đóng" với DUPFIX2.
- Đã chạy: 24 test photofix2 trên cây tạm từ dupfix: 18 đỏ / 6 xanh khi chưa sửa (khác main: `test_deleted_photos_
  no_longer_make_a_duplicate` đã chỉnh để đỏ cả hai); 24/24 xanh khi áp `ref_all.diff`.

## 6. Tệp người code phải sửa
`photos.py` (1.1), `db/photo_retry.py` mới (1.2-1.3), `photo_store.py` (1.2-1.3), `bot.py` (job 1.3),
`scripts/push_photos_r2.py` (dùng hàm chung 1.3), `feat_intake.py` chỉ phần `_legacy_store` nếu chọn ghi ở đó — **đụng
DUPFIX, gộp sau dupfix**, `write_core.py` (2), `db/listing_dupupdate.py` + `db/listing_rules.py` (3.1-3.3),
`feat_intake.py:3195` câu chữ `stale` (3.4, cũng đụng DUPFIX). R26: chạy mọi test nhắc photos/photo_store/write_core/
listing_dupupdate/listing_rules.

## 7. Câu hỏi cho Khanh
- Q1: Số lần và nhịp thử: 3 lần ngay (chờ 1 s, 4 s) + thử sau 5 phút / 30 phút / 2 giờ rồi thôi — được không?
- Q2: Ảnh hết lượt thử (`failed`): hiện cho ai? (a) chỉ admin (đếm trên trang admin), (b) môi giới thấy dòng "x ảnh chưa
  lưu lên máy chủ" ở chi tiết căn, (c) cả hai. Mặc định đề xuất: (a), vì ảnh vẫn xem được qua Telegram/bản cục bộ.
- Q3: Trang đề xuất của khách có gộp cùng căn giữa môi giới không (kho đã gộp)? Giao phiên khách thuê.
- Q4: Câu chữ khi máy đóng câu hỏi vì tin đã xoá: gỡ nút kèm "Tin đã xoá, em đóng câu hỏi này."; bấm nút cũ: "Tin này
  không còn nữa."
