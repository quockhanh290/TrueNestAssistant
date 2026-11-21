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
