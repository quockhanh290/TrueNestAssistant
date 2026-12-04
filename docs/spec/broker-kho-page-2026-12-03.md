# Đặc tả: trang kho riêng của môi giới `/m/<tên>` (BROKER-KHO, 03/12/2026)

Người viết: Opus (cổng). Người code: agent khác, làm theo tài liệu này.
Test chấp nhận nằm ở `tests/acceptance/brokerkho/`. Đây là tệp chấp nhận: người code không sửa, đổi tên, bỏ qua hay đánh dấu xfail test nào. Thấy test sai thì dừng lại và báo tệp:dòng kèm lý do.

Nguồn:
- Mẫu và quyết định: `ui/mock-broker-kho-2026-12-03/README.md`. Ảnh 01, 02, 03b–03d, 06, 07, 08.
- Câu chữ: `ui/mock-broker-kho-2026-12-03/COPY.md`, 79 câu, Khanh duyệt nguyên văn ngày 03/12.
- Luật giao diện: `CLAUDE.md` của repo (v3, bốn trạng thái, token màu, `api2.js`, lớp bọc nền tảng).

## 0. Phạm vi

**Làm lần này:**
1. Trang công khai `/m/<tên>`: đầu trang H1/H2, dòng tin cậy, nút liên hệ, tìm, chip khu, nhóm căn, 4 kiểu danh sách, 4 bộ màu, tab «Bản đồ theo khu».
2. Màn mini app v3: Cài đặt › Trang kho của tôi, route `/settings/kho`.
3. Chặn gói: chỉ premium có trang.
4. Trang 404 chung.
5. Thẻ link: `og:` và công tắc Google.
6. Luật tên kèm chuyển hướng.
7. Xác minh số qua nút chia sẻ số của Telegram, gồm hàm máy chủ và lối vào từ màn 06.

**Ngoài phạm vi, không làm:**
- Phần nối từ /s/: nút «Chưa ưng căn nào?», lối vào kho trên /s/, màn 05. Phần này thuộc **lượt 4** (`docs/spec/s-page-fallback-flow-2026-12-03.md`). Lần này không đụng `webapp/share.py`.
- Màn quản trị để thu hồi tên mạo danh. Lần này chỉ có hàm `revoke_slug` ở tầng db (mục 5.6), chưa có giao diện.
- Thứ tự nút liên hệ do môi giới tự chọn (`kho_arrange`). Trang dùng thứ tự kênh hiện có (`webapp/share.py:727`).
- Sitemap: repo chưa có. Khi nào có sitemap thì trang có `seo_index=0` phải bị loại ra.
- Bản ko/zh/ru của trang khách: COPY.md hẹn làm sau khi duyệt vi + en. Lần này chỉ có `vi` và `en`. Nút K1 chỉ liệt kê VI/EN.
- Đo chi phí theo lượt của Google Static cho bản đồ nhiều khu.

## 1. Quyết định của Khanh mà đặc tả này dựa vào (03/12)

| # | Quyết định |
|---|---|
| D1 | Trang kho chỉ có ở premium. Môi giới free không có trang. |
| D2 | Bản đồ nằm trong trang kho, nên cũng chỉ có ở premium. |
| D3 | Cho Google tìm thấy `/m/`, mặc định **bật**. Công tắc nằm trong Cài đặt. |
| D4 | Dòng tin cậy «✓ Đã xác minh · N căn đã cho thuê»: chỉ đếm deal có nguồn TrueNest. Thiếu vế nào thì ẩn vế đó. Xác minh số bằng nút chia sẻ số của Telegram. |
| D5 | Ẩn căn được với **mọi** gói. |
| D6 | Môi giới chọn kiểu danh sách: chat / dense / luoi / anh. |
| D7 | Căn được nhóm theo mục. Khi dán link thì hiện ảnh xem trước (thẻ `og:`). |
| D8 | Đầu trang H2 có ảnh bìa. Bỏ trống ảnh bìa thì về H1. |
| D9 | Hết premium: `/m/` ẩn ngay và trả 404 chung. Tên vẫn giữ cho môi giới đó. Lên premium lại thì link cũ mở lại được. |
| D10 | Luật tên theo README mục 3. Dùng một trang 404 đồng nhất, không lộ lý do. |

## 2. Schema

Tất cả nằm trong **module mới `db/broker_page.py`**, có hàm `migrate(conn)` theo mẫu của `db/softreq.py` và `db/kho_sources.py`.

**Điểm chạm duy nhất trong `db/core.py`** là thêm 2 dòng vào `init_db`, ngay sau `softreq.migrate(conn)` và trước `_migrate_type_triggers(conn)`:

```python
from . import broker_page
broker_page.migrate(conn)     # BROKER-KHO: trang /m/<tên>
```

**Lượt 1b đang sửa `db/core.py` song song.** Vì vậy:
- Không sửa `SCHEMA`.
- Không sửa `_migrate_brokers` hay `_migrate_clients`.
- Không thêm cột vào `brokers` hay `clients`.

Test `test_bk_schema.py::test_migrate_is_its_own_function_idempotent_and_leaves_clients_alone` kiểm hai điều: cột của `clients` và `brokers` không đổi, và chạy lại `migrate` thì không lỗi. Khi gộp mà xung đột ở `init_db`, giữ cả hai khối.

### 2.1 `broker_pages`: mỗi môi giới một hàng, tạo khi môi giới premium mở màn 06 lần đầu

```sql
CREATE TABLE IF NOT EXISTS broker_pages (
    broker_id           INTEGER PRIMARY KEY REFERENCES brokers(user_id),
    slug                TEXT NOT NULL UNIQUE COLLATE NOCASE,
    slug_changed_at     REAL,                 -- NULL = chưa đổi lần nào (tên tự gợi ý không tính)
    avatar_url          TEXT NOT NULL DEFAULT '',   -- '' = chữ cái đầu; chỉ nhận '/media/...'
    cover_url           TEXT NOT NULL DEFAULT '',   -- '' = H1; có = H2; chỉ nhận '/media/...'
    palette             TEXT NOT NULL DEFAULT 'cl'   CHECK (palette IN ('cl','clm','clo','clb')),
    list_style          TEXT NOT NULL DEFAULT 'chat' CHECK (list_style IN ('chat','dense','luoi','anh')),
    seo_index           INTEGER NOT NULL DEFAULT 1,
    og_image_listing_id TEXT NOT NULL DEFAULT '',   -- '' = ảnh đầu của căn nổi bật đầu tiên
    og_description      TEXT NOT NULL DEFAULT '',   -- '' = câu O2 tự sinh; tối đa 200 ký tự
    created_at          REAL NOT NULL,
    updated_at          REAL NOT NULL
);
```

Giới thiệu **không** có cột riêng. Trang dùng `brokers.bio` (tối đa 300 ký tự, `db/brokers.py:442`) và sửa qua API hồ sơ hiện có. Hàng C13 ở màn 06 mở trình sửa giới thiệu đang có.

### 2.2 `broker_page_aliases`: tên cũ, chuyển hướng 90 ngày

```sql
CREATE TABLE IF NOT EXISTS broker_page_aliases (
    slug        TEXT PRIMARY KEY COLLATE NOCASE,
    broker_id   INTEGER NOT NULL,
    created_at  REAL NOT NULL,
    expires_at  REAL NOT NULL           -- created_at + 90 ngày
);
```

### 2.3 `broker_page_hidden`: căn ẩn khỏi trang, mọi gói

```sql
CREATE TABLE IF NOT EXISTS broker_page_hidden (
    broker_id  INTEGER NOT NULL,
    listing_id TEXT NOT NULL,
    hidden_at  REAL NOT NULL,
    PRIMARY KEY (broker_id, listing_id)
);
```

### 2.4 Nhóm căn

```sql
CREATE TABLE IF NOT EXISTS broker_page_groups (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    broker_id  INTEGER NOT NULL,
    title      TEXT NOT NULL,             -- môi giới tự viết, 1–40 ký tự, không dịch
    position   INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_bpg_broker ON broker_page_groups(broker_id, position);
CREATE TABLE IF NOT EXISTS broker_page_group_items (
    group_id   INTEGER NOT NULL,
    listing_id TEXT NOT NULL,
    position   INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (group_id, listing_id)
);
```

### 2.5 `broker_phone_verifications`: xác minh số, mọi gói (`phone_verify` là tính năng free)

```sql
CREATE TABLE IF NOT EXISTS broker_phone_verifications (
    broker_id   INTEGER PRIMARY KEY,
    phone       TEXT NOT NULL,     -- số đã kiểm, dạng chuẩn (chỉ chữ số, 0xxxxxxxxx)
    verified_at REAL NOT NULL
);
```

«Đã xác minh» = `phone` trong bảng này bằng dạng chuẩn của `brokers.phone` hiện tại. Môi giới đổi số hồ sơ thì tự mất xác minh, không cần xoá hàng. Test: `test_changing_the_profile_phone_drops_the_verified_mark`.

## 3. API

Mọi route đăng ký trong `ROUTES` (`webapp/server.py`). Riêng `/m/...` xử lý trong `_handle` (mục 3.3).
- Route ghi dùng `idempotent=True` như các route ghi khác.
- Tên tham số đường dẫn mới `group` phải thêm vào `UNOWNED_PARAMS` (`webapp/server.py:266`) vì handler tự kiểm chủ sở hữu. Không thêm thì test ma trận sở hữu hiện có sẽ trượt.
- `listing_id` trong thân yêu cầu đã được `_ownership_ok` kiểm tự động.
- `og_image_listing_id` và `listing_ids` của nhóm thì handler phải tự kiểm là căn của chính môi giới. Sai thì trả 404.

### 3.1 Môi giới (cần initData)

| Phương thức + đường dẫn | Quyền | Thành công | Lỗi |
|---|---|---|---|
| `GET /api/broker-page` | premium | 200: dữ liệu màn 06 (mục 7.2). Lần đầu thì tạo hàng `broker_pages` với tên gợi ý (mục 5.3). | 402 (mục 4.2). MG free **không** được tạo hàng. |
| `PUT /api/broker-page` | premium | 200: cùng dạng GET. Thân là tập con của `avatar_url, cover_url, palette, list_style, seo_index, og_image_listing_id, og_description`. Đổi gì lưu ngay (C2). | 402. 400 `{"error":"bad_field","field":…}` khi: url không bắt đầu `/media/`, bộ màu hoặc kiểu ngoài danh sách, `seo_index` không phải bool, mô tả quá 200 ký tự. 404 khi căn của `og_image_listing_id` không phải của mình. |
| `PUT /api/broker-page/slug` `{"slug"}` | premium | 200 `{"slug","url","slug_changed_at","can_rename_after"}` | 400 `bad_slug` + `error_vi` = C34. 409 `slug_taken` + `suggest` + `error_vi` = C33. 409 `rename_too_soon` + `until` + `error_vi` = C35. 402. |
| `PUT /api/broker-page/hidden` `{"listing_id","hidden":bool}` | **mọi gói** (D5) | 200 `{"listing_id","hidden","counts"}` | 404: căn không phải của mình. 400: `hidden` không phải bool. |
| `POST /api/broker-page/groups` `{"title"}` | premium | 201 `{"id","title","position","listing_ids":[]}` | 400: tiêu đề rỗng hoặc dài quá 40 ký tự. 402. |
| `PUT /api/broker-page/groups/{group}` `{"title"?,"listing_ids"?,"position"?}` | premium | 200: nhóm sau khi sửa. `listing_ids` thay toàn bộ danh sách, giữ đúng thứ tự gửi lên. | 404: nhóm hoặc căn không phải của mình. 402. |
| `DELETE /api/broker-page/groups/{group}` | premium | 200 `{"deleted":true}` | 404. 402. |
| `POST /api/broker-page/verify-phone` | mọi gói | 200 `{"sent":true}`. Bot gửi tin kèm bàn phím `request_contact` qua outbox như các tin web→bot khác. | — |

**Câu chữ trong tin bot ở dòng `verify-phone` CHƯA CÓ trong COPY.md.** Người code không tự viết câu. Báo điều phối, và tạm để nút C15 hiện C16 trong mini app.

### 3.2 Lời gọi trong `webapp/static/v2/api2.js`

`api2.js` là lớp gọi API duy nhất, và v3 nạp tệp này. Thêm các lời gọi sau, mỗi lời gọi ứng với một route ở mục 3.1:
`brokerPage()`, `updateBrokerPage(fields)`, `renameBrokerPage(slug)`, `hideListingOnPage(id, hidden)`, `createPageGroup(title)`, `updatePageGroup(id, fields)`, `deletePageGroup(id)`, `verifyPhone()`.

### 3.3 Công khai (không cần initData)

| Đường dẫn | Hành vi |
|---|---|
| `GET /m/{slug}` (+ `?lang=vi\|en`) | 200 HTML khi trang **mở được** (mục 6.1). 301 khi slug khác dạng chữ thường, hoặc là tên cũ còn hạn mà trang đích mở được; `Location: /m/<tên-mới>` kèm nguyên chuỗi truy vấn. Mọi trường hợp khác trả 404 HTML chung (mục 6.2). |
| `GET /api/m/{slug}/listings?q=&area=&group=&offset=&limit=` | 200 `{"items":[…],"total"}`. Mỗi mục chỉ gồm trường công khai (mục 7.1). Trang không mở được thì 404 `{"error":"not_found"}`. Không chuyển hướng tên cũ. |
| `GET /api/m/{slug}/areas` | 200 `{"areas":[{"name","count","lat"?,"lng"?,"radius_m"?}],"map_url"}`. `map_url` là URL Google Static đã ký, hoặc `""` khi không ký được. Trang không mở được thì 404 `{"error":"not_found"}`. |

**Đặt route `/m/` trong `server.py`.** Route HTML hiện chỉ trả `(html, code)`, không đặt được header `Location`. Vì vậy thêm một nhánh trong `_handle` cho GET, cạnh `/v3`:

```python
if path.startswith("/m/"):
    return self._broker_page(path[len("/m/"):], query)   # gọi webapp/broker_page.render(...) -> (status, html, headers)
```

**Header** (sửa trong `_send`, `server.py:968-973`):
- `/m/` và `/api/m/` đều có `X-Frame-Options: DENY` và `frame-ancestors 'none'`, như /s/.
- `X-Robots-Tag: noindex, nofollow` chỉ có khi `seo_index=0`, và luôn có ở trang 404.
- Header do `render` trả về được nối thêm qua tham số `headers` của `_send`.

**Giới hạn tần suất.** Dùng lại cách của `/api/kho` (`webapp/kho_public.py:168`), theo IP. Tên không tồn tại cũng tính vào giới hạn. Vượt giới hạn thì trả 429 giống nhau cho mọi tên.

## 4. Luật gói

### 4.1 Mã tính năng

Thêm `"s_stock": "premium"` vào `FEATURE_TIER` (`db/gate.py:40`). «Mở được» nghĩa là `gate.feature_refusal(broker_id, "s_stock") is None`, tức là đã tính cả dùng thử 14 ngày, chế độ thử chung (pilot) và danh sách không giới hạn.

**Hệ quả cần biết:** khi Khanh bật chế độ thử chung, mọi môi giới đều có trang kho. Đây là cách `effective_tier` đang làm cho mọi tính năng premium, không phải luật mới.

`FEATURE_NAME_VI["s_stock"]` cần một tên hiển thị, nhưng COPY.md **chưa có** câu này. Mọi chỗ trong phạm vi lần này dùng C37/C39, không dùng `text_vi` chung. Tên cho `FEATURE_NAME_VI` ghi vào danh sách câu thiếu (mục 11).

### 4.2 Trả lời 402 cho `GET /api/broker-page`

- MG chưa từng có trang:
  `{"error":"tier_required","feature":"s_stock","required_tier":"premium","state":"locked","text_vi":C37}`
- MG có trang nhưng hết premium:
  `{"error":"tier_required","feature":"s_stock","required_tier":"premium","state":"expired","slug":<tên>,"text_vi":C39}`

`{you}` = `db.brokers.broker_pronoun(broker_id)` («anh», «chị» hoặc «bạn»). Chữ đầu câu viết hoa khi `{you}` đứng đầu, như C35.

### 4.3 Câu hỏi CHỜ KHANH: gộp các mã `kho_*` vào một `s_stock`?

**Đề xuất: gộp, chỉ dùng một mã `s_stock`.** Lý do:
1. Cả trang đã là premium (D1). Tách `kho_brand`, `kho_arrange`, `kho_og_custom`, `kho_map`, `kho_seo` thì 5 mã đều cho cùng một kết quả với mọi môi giới, mà vẫn tốn 5 nhánh kiểm và 5 chỗ có thể viết sai.
2. Cổng hiện tại coi mã chưa có trong bảng là premium (`db/gate.py:346`). Nếu sau này hạ một phần xuống free, chỉ cần thêm mã mới đúng lúc đó, không phải đổi dữ liệu.

Phương án này **không đổi gì người dùng thấy**: free không có gì, premium có tất cả. Đặc tả và test dùng `s_stock`.

Nếu Khanh chọn tách, chỉ phải thêm mã vào `FEATURE_TIER` và kiểm thêm ở từng route PUT, không đổi schema. **CHỜ KHANH.**

## 5. Luật tên `/m/<tên>`

> **Thay bằng luật Khanh chốt 04/12/2026 (BROKERKHO-SETTINGS).** Mục 5.1–5.4 và 5.6 bên dưới chỉ còn để tra lịch sử.
> - Tên trang = username Telegram viết thường, giữ gạch dưới (`/m/minh_anh`). Đồng bộ mỗi khi MG mở màn Trang kho
>   (`GET /api/broker-page`, username lấy từ initData; ghi luôn `brokers.username`). Không còn ô tự đặt, không còn
>   `PUT /api/broker-page/slug`, không còn luật 30 ngày một lần.
> - Không có username, hoặc username trùng tên hệ thống (`RESERVED_SLUGS`): tên = mã số Telegram (`/m/<user id>`).
>   Mã số không bao giờ trùng nên MG không bao giờ thấy bước kiểm trùng.
> - Đổi username / mất username: tên cũ chuyển hướng 301 trong 90 ngày.
> - Username trùng tên cũ đang chuyển hướng của MG khác: username thắng, bỏ chuyển hướng kia. Trùng tên hiện tại
>   (chưa đồng bộ) của MG khác: username thắng, MG kia sang mã số.
> - Migration một lần (`broker_page_meta` khoá `page_name_username_0412`): trang có sẵn đổi sang username
>   (`brokers.username`) hoặc mã số, tên cũ chuyển hướng 90 ngày.
> - Câu mới: C40 «Theo username Telegram của {you}» (dòng phụ «Tên trang»), C41 câu nhắc khi chưa có username
>   (vi Khanh duyệt nguyên văn 04/12; bản en chưa duyệt). C33–C35 không còn dùng.
> - Hàm: `page_name_for(broker_id, username)` (thuần), `sync_page_name(...)`, `get_or_create_page(broker_id)`.

### 5.1 Ký tự

`validate_slug(text) -> str`, đặt trong `db/broker_page.py`. Hàm thuần, sai thì ném `ValueError`.
- Cắt khoảng trắng hai đầu, rồi hạ chữ thường.
- Phải khớp `^[a-z](?:[a-z0-9]|-(?=[a-z0-9])){2,29}$`: dài 3–30, bắt đầu bằng chữ, không có `--`, không kết thúc bằng `-`.
- Chữ có dấu (`trần`), `_`, `.` và khoảng trắng đều bị từ chối. Không tự bỏ dấu ở bước này; chỉ bước gợi ý mới bỏ dấu.

API trả 400 `bad_slug` kèm C34.

### 5.2 Tên cấm

Đặt hằng `RESERVED_SLUGS` trong `db/broker_page.py`, có ít nhất các tên sau: `admin api kho s m v2 v3 help truenest staging static media pay` và `www bot ops login settings support gioi-thieu tro-giup`.

Tên cấm trả **409 `slug_taken` + gợi ý**, giống tên đã có người dùng. Môi giới không phân biệt được hai trường hợp này, và không cần thêm câu chữ mới.

### 5.3 Trùng tên và gợi ý

Một tên coi là «đã có người dùng» (so không phân biệt hoa thường) khi gặp một trong các trường hợp sau:
- slug hiện tại của môi giới khác, **kể cả môi giới đã hết premium** (D9);
- tên cũ còn hạn của môi giới khác;
- tên trong `RESERVED_SLUGS`.

`suggest_slug(base)`:
- Bỏ dấu `base` (cả `đ` → `d`), thay chuỗi ký tự không phải chữ hoặc số bằng `-`, cắt còn 30 ký tự.
- Nếu tên trống hoặc không hợp lệ thì dùng `"moi-gioi"`.
- Nếu tên đã có người dùng thì thử lần lượt `-2`, `-3`… và lấy số nhỏ nhất còn trống.
- Ví dụ: «Trần Minh Anh» thành `tran-minh-anh`, người thứ hai thành `tran-minh-anh-2`.

Lần đầu `GET /api/broker-page` gán tên gợi ý từ `brokers.display_name` (hoặc `name`). Việc gán này **không** đặt `slug_changed_at`.

### 5.4 Đổi tên

- Đặt lại đúng tên đang có: trả 200, không làm gì, không tính là một lần đổi.
- Được đổi khi `slug_changed_at IS NULL` hoặc đã qua ít nhất 30 ngày. Nếu chưa đủ thì trả 409 `rename_too_soon`:
  - `until` = `slug_changed_at` + 30 ngày;
  - `error_vi` = C35, với `{date}` dạng `dd/mm/yyyy` theo giờ Việt Nam (UTC+7) và chữ đầu câu viết hoa («Anh đổi tên…»).
- Đổi thành công thì làm trong **một giao dịch**:
  1. Ghi tên cũ vào `broker_page_aliases` với `expires_at` = bây giờ + 90 ngày.
  2. Nếu tên mới là tên cũ của chính môi giới đó thì xoá hàng tên cũ ấy.
  3. Cập nhật `slug` và `slug_changed_at` = bây giờ.
- `can_rename_after` = `slug_changed_at` + 30 ngày (dạng epoch), hoặc `null` khi chưa đổi lần nào.

### 5.5 Dòng tin cậy (D4)

Hàm `trust(broker_id) -> {"verified": bool, "rented_n": int}`:
- `verified`: theo mục 2.5.
- `rented_n` = `SELECT COUNT(*) FROM deals WHERE broker_id=? AND source='truenest'`. Deal có nguồn `own` hoặc NULL không tính.

Hiển thị:
- Có cả hai vế: `✓ Đã xác minh · {n} căn đã cho thuê` (K3 + K4).
- Chỉ một vế: hiện vế đó, không có ` · `.
- Không vế nào: **không render phần tử `data-trust`**.

Phần tử chứa dòng tin cậy có thuộc tính `data-trust`. Bên trong nó không được lồng một phần tử cùng tên thẻ, vì test đọc chữ đến thẻ đóng đầu tiên cùng tên. Dấu ✓ có thể là ký tự hoặc icon.

Hàm `verify_phone(broker_id, contact_user_id, contact_phone) -> "ok" | "not_own" | "mismatch"`:
- `contact_user_id != broker_id` thì trả `"not_own"`.
- So số theo dạng chuẩn: bỏ mọi ký tự không phải chữ số, `84…` đổi thành `0…`. Khác `brokers.phone` thì trả `"mismatch"`; bot trả lời C36, lấy từ `phone_mismatch_text(lang)`.
- Khớp thì ghi hoặc cập nhật `broker_phone_verifications` và trả `"ok"`.

Bot cần một handler cho tin `contact`, nằm trong tệp handler hồ sơ của bot, gọi `verify_phone`. Câu báo thành công: **chưa có trong COPY.md** (mục 11).

### 5.6 Thu hồi tên (chỉ tầng db, ngoài phạm vi giao diện)

`revoke_slug(broker_id, actor_id)`:
- Gán cho môi giới một tên gợi ý mới từ `"moi-gioi"`.
- **Không** tạo chuyển hướng từ tên bị thu hồi.
- Đặt `slug_changed_at = NULL`.

Chỉ admin được gọi hàm này. Chưa có test.

## 6. Mở được hay 404

### 6.1 Trang **mở được** khi có đủ các điều kiện sau

1. Có hàng `broker_pages` với `slug` trùng (không phân biệt hoa thường).
2. `gate.feature_refusal(broker_id, "s_stock") is None`.
3. Môi giới không bị cấm: `db.get_spam_status(broker_id)["banned"]` là sai.

Thiếu bất kỳ điều kiện nào thì trả **404 chung**. Thứ tự xử lý ở `/m/{x}`:
1. `x` khác `x.lower()` và `x.lower()` mở được: 301 về dạng chữ thường.
2. `x` là slug và mở được: 200.
3. `x` là tên cũ còn hạn và trang đích mở được: 301 về tên mới.
4. Mọi trường hợp còn lại: 404.

### 6.2 Trang 404 chung

Thân trang **giống hệt từng byte** trong mọi trường hợp: tên không có, môi giới free, hết premium, tên cũ hết hạn, đường dẫn sai dạng. Test `test_the_404_is_the_same_page_whatever_the_reason` so sánh bằng `==`, nên thân trang **không** được có:
- số ngẫu nhiên hay nonce;
- dấu thời gian;
- tên đường dẫn được echo lại.

Nội dung trang:
- `<html lang="vi">`. Có `?lang=en` thì dùng bản en (`N1`–`N3` en).
- Tiêu đề N1, câu N2, nút N3. Nút N3 mở bot khách: dùng link `t.me/<bot khách>?start=` như nút «Nhập nhu cầu» hiện có. Người code đọc `kho_public._renter_bot_meta()` để lấy tên bot.
- `<meta property="og:title" content="TrueNest">` (O3). Không có `og:description` nào nhắc tên môi giới.
- `<meta name="robots" content="noindex">` và header `X-Robots-Tag: noindex, nofollow`.
- CSS lấy từ `tokens.css` và `m.css`. Không có hex.

## 7. Dữ liệu từng màn

### 7.1 Trang `/m/<tên>`: màn 01, 02, 03b–03d, 07

Trang render ở máy chủ, đặt trong `webapp/broker_page.py`:
- Khung đầu tiên trả lời được câu hỏi «môi giới này là ai, có những căn nào» mà không cần JS.
- JS nằm ở `static/m/`:
  - `m-data.js` là nơi **duy nhất** gọi `fetch` hoặc đọc `location`, giống `kho-data.js`;
  - `m.js` lo giao diện: tab, tìm, lọc chip, «Xem thêm», chọn ngôn ngữ;
  - `m.css` chỉ dùng token.

**Thẻ `<html>`:** `lang`, `data-palette` (giá trị của `broker_pages.palette`) và `data-list` (giá trị của `list_style`). Nạp `/static/v3/tokens.css`, `/static/v2/app2.css`, `/static/v3/v3.css` và `/static/m/m.css` (README mục 1.1). Không nạp Google Fonts. Màu sáng/tối theo `prefers-color-scheme`, dùng `SCHEME_JS` như /s/.

**`<head>`:**

| Thẻ | Giá trị |
|---|---|
| `<title>` | `{broker} · TrueNest` |
| `og:type` | `website` |
| `og:title` | O1: `{broker} · {n} căn cho thuê ở {city}` |
| `og:description` | `og_description` của môi giới; trống thì dùng O2 |
| `og:image` | xem bên dưới |
| robots | khi `seo_index=0`: `<meta name="robots" content="noindex">` |

**Câu O2:**
- `{khu}` là khu có nhiều căn đang hiện nhất; hoà thì lấy theo thứ tự chữ.
- `{loại}` là loại căn nhiều nhất trong khu đó, dùng nhãn loại hiện có của v3.
- `{price}` là giá thấp nhất trong khu đó, kiểu SLANG2 («9tr», en «9M ₫»).

**`og:image`, lấy ảnh đầu tiên có được theo thứ tự:**
1. ảnh đầu của `og_image_listing_id`;
2. ảnh đầu của căn đầu nhóm «Căn nổi bật»;
3. `cover_url`.

Chỉ nhận ảnh `/media/…` và chỉ khi base công khai là https, theo đúng luật `_og_meta` (`webapp/share.py:1572`). Dùng lại logic đó; được chép sang module mới, **không sửa share.py**.

**Đầu trang** `data-kho-head="h1"` hoặc `"h2"` (D8):
- `h2` khi `cover_url` khác rỗng: ảnh bìa 96px tràn mép, ảnh đại diện đè lên mép bìa.
- Khối `.v3-id` gồm:
  - ảnh đại diện, hoặc `.tn-avatar` chữ cái đầu;
  - tên;
  - dòng K2 `Môi giới · {city} · {n} căn`, với `{n}` là số căn đang hiện. Cả dòng là **một nút chữ**, không chen thẻ vào giữa;
  - dòng tin cậy (mục 5.5).
- `brokers.bio` hiện tối đa 2 dòng.
- 3 nút liên hệ một hàng: K5 «Gọi» (`tel:` số hồ sơ) cùng các kênh trong `contact_channels`, theo thứ tự hiện có. Nút đầu đặc màu, các nút sau nhạt. CSS đặt `margin:0 !important` (README mục «Đã kiểm»).
- Nút ngôn ngữ K1 ở góc.

**Tab** `data-tab="list"` (K6) và `data-tab="map"` (K7).

**Danh sách** gồm ô tìm (K8), nút lọc (K9), chip `Tất cả {n}` (K10) và mỗi khu một chip `<khu> <n>`.

**Căn được hiện** khi có đủ các điều kiện sau:
- `tg_listings.broker_id` = chủ trang;
- `status IN ('submitted','negotiating')`;
- không có trong `broker_page_hidden`;
- `duplicate_of` rỗng.

Sắp xếp trong nhóm: theo `position`, rồi giá tăng dần.

**Dòng căn:** dùng **markup thật** `a.v3-lr` của `pages-listings.js:156-225`, chuyển sang Python:
- thẻ `a` có `data-id="<id>"`;
- có ảnh và chấm tình trạng (K12 Còn trống, K13 Sắp trống), giá theo `fmtPrice`, hàng thông số K14, icon tiện ích;
- **bỏ cột tuổi tin** «N ngày»;
- href là trang chi tiết công khai của căn: dùng đường dẫn chi tiết của /s/ nếu có sẵn; nếu không thì tạm mở modal chi tiết trong trang. Người code chọn và ghi lý do vào commit, không thêm câu chữ mới.

**Trường công khai của một căn** (cả HTML lẫn `/api/m/.../listings`): `id`, tiêu đề, giá, số phòng ngủ, số WC, m², khu/phường, **tên đường không có số nhà**, tiện ích, tình trạng và ảnh `web_url`/`thumbnail`.

Tuyệt đối **không** có: số trong bài (`primary_phone`), số nhà (`location`), tên toà (`building_name`), bài gốc (`raw_text`) hay ghi chú riêng. Có thể dùng lại `public_stock._clean` (`db/public_stock.py:36`) để cắt chuỗi số dài. Test: `test_no_street_number_no_post_phone_no_raw_post`.

**Nhóm**, mỗi nhóm là một phần `.tn-sec` có `data-group`:
1. **«Căn nổi bật» (K11)** luôn đứng đầu. Thành viên là các căn trong nhóm có `position` nhỏ nhất **nếu** tiêu đề của nhóm đó trùng K11. Nếu không có nhóm như vậy thì lấy 3 căn mới nhất.
2. Các nhóm môi giới tạo, theo `position`.
3. Các căn còn lại xếp cuối, trong một phần **không có tiêu đề**. COPY.md chưa có tên cho phần này (mục 11).

Một căn có thể nằm ở nhiều nhóm, kể cả nhóm «Căn nổi bật». Phần «còn lại» chỉ gồm những căn không thuộc nhóm nào.

Mỗi nhóm hiện tối đa 6 dòng. Nếu còn nữa thì có nút K16 `Xem thêm {n} căn`; bấm vào thì `m-data.js` gọi `/api/m/{slug}/listings?group=…&offset=6`.

**Tab bản đồ** `data-map`, màn 07:
- Ảnh Google Static từ `map_url`. Với nhiều khu, ký một URL nhiều vòng qua `geo/map_google.py`, cần thêm hàm nhận nhiều khu và không sửa hàm `static_url` hiện có.
- Ảnh lỗi hoặc `map_url=""` thì hiện M5.
- Câu M2 dưới bản đồ.
- Danh sách khu: mỗi dòng `data-area="<khu>" data-count="<n>"`, dòng phụ M3, cột phải M4.
- **Không** có chấm từng căn, không có toạ độ căn.
- Đầu trang gọn có M1.

**Cuối trang** có nút K15 «Chưa ưng căn nào? Gửi nhu cầu», mở bot khách giống N3. Luồng nối với /s/ để lượt 4 làm.

### 7.2 Mini app: Cài đặt › Trang kho của tôi (màn 06)

Tệp mới `webapp/static/v3/pages-broker-page.js`, có `App.route('/settings/kho', T('Trang kho của tôi'), …)`. `index.html` v3 nạp tệp này. `pages-settings.js` thêm một dòng C1 trong nhóm «Thiết lập», dẫn tới `/settings/kho`. Như vậy từ trang chính tới màn này là 2 chạm (Cài đặt, rồi Trang kho).

**Dữ liệu `GET /api/broker-page` khi trả 200:**

```json
{"slug":"minh-anh", "url":"https://truenest.vn/m/minh-anh",
 "counts":{"shown":18,"hidden":2},
 "avatar_url":"", "cover_url":"", "bio_len":86,
 "verified":true, "rented_n":12,
 "palette":"cl", "list_style":"chat",
 "groups":[{"id":1,"title":"Căn nổi bật","position":0,"listing_ids":["…"]}],
 "hidden_ids":["…"],
 "seo_index":true, "og_image_listing_id":"", "og_description":"",
 "slug_changed_at":null, "can_rename_after":null}
```

`url` = `send_rules.public_base_url()` + `/m/` + `slug`.

**Bố cục** theo ảnh 06:
- Tiêu đề C1, câu C2.
- Ô xem trước gồm url, C3, nút C4 (mở `/m/<slug>` qua lớp bọc nền tảng `openLink`) và nút C5 (chia sẻ link; chép xong thì toast C31).
- Nhóm C6 «Hồ sơ»:
  - C7/C8/C9;
  - C10/C11/C12 (tải ảnh qua `POST /api/photos` hiện có rồi `PUT cover_url`);
  - C13 `{n}/300`;
  - C14 (mở form sửa tên; lỗi C33/C34/C35 hiện dưới ô);
  - C15/C16, giá trị C17 hoặc C18 (chạm thì gọi `verifyPhone()`).
- Nhóm C19 «Hiển thị»:
  - C20, dùng lại tên 4 bộ màu ở `theme.js`;
  - C21 với nút chọn `.v3-seg` C22. Đối chiếu nhãn C22 với `theme.js:15-18` trước khi chốt (COPY.md ghi chú);
  - C23 `{n} mục`;
  - C24 `{n} căn`;
  - công tắc C25/C26.
- Nhóm C27 gồm C28 và C29.
- Chú thích C30 ở cuối màn.

Màn **không** có nút đáy, vì là màn cài đặt và đổi gì lưu ngay. Lưu lỗi thì toast C32 và trả công tắc hoặc lựa chọn về giá trị cũ. Màn con «Nhóm căn» và «Căn ẩn» dùng dòng v3 chung, mỗi dòng có công tắc. Nếu cần câu chữ ngoài COPY.md thì dừng lại và báo (mục 11).

## 8. Bốn trạng thái

| Màn | Đang tải | Rỗng | Lỗi mạng | Hết phiên / không có quyền |
|---|---|---|---|---|
| `/m/` danh sách | Trang render ở máy chủ, nên chỉ phần «Xem thêm» và phần tìm có khung xương `.tn-skb`. | Kho 0 căn: K17, vẫn có đầu trang và nút liên hệ. Lọc ra 0 căn: K18. | `m-data.js` lỗi: K19 + nút K20. | Không có phiên. Trang không mở được thì 404 chung (mục 6.2). |
| `/m/` bản đồ | Khung xương cho ảnh. | 0 khu thì giống K17. | Ảnh lỗi: M5, danh sách khu vẫn hiện. | như trên |
| Mini app `/settings/kho` | `UI.load(...)`, như `pages-settings.js:78` | (không có trạng thái rỗng; hàng trang luôn được tạo cho premium) | `UI.load` lo; lưu lỗi thì C32 | 401: `UI.load` lo, như mọi màn v3. **402:** `state="locked"` thì C37 + nút C38 (mở `/profile/upgrade`). `state="expired"` thì C39 + C38. |

## 9. Danh sách tệp

**Tệp mới:**
- `db/broker_page.py`: schema, `migrate`, `validate_slug`, `suggest_slug`, `RESERVED_SLUGS`, `get_or_create_page`, `update_page`, `rename`, `set_hidden`, nhóm, `trust`, `verify_phone`, `phone_mismatch_text`, `revoke_slug`, `resolve_public(slug)` (trả về `"ok"`, `("redirect", tên)` hoặc `"not_found"`).
- `webapp/broker_page.py`: render HTML trang + 404, các hàm API công khai và API môi giới, câu chữ vi/en lấy từ COPY.md.
- `webapp/static/m/m.js`, `webapp/static/m/m-data.js`, `webapp/static/m/m.css`.
- `webapp/static/v3/pages-broker-page.js`.

**Tệp dùng chung phải chạm**, chỉ thêm, không sửa logic có sẵn:
- `db/core.py`: 2 dòng trong `init_db` (mục 2). **Không đụng phần clients** (lượt 1b).
- `db/gate.py`: 1 dòng `"s_stock": "premium"` trong `FEATURE_TIER`.
- `webapp/server.py`:
  - nhánh `/m/` trong `_handle`;
  - các `Route` mới;
  - `"group"` trong `UNOWNED_PARAMS`;
  - header `/m/` và `/api/m/` trong `_send`.
- `webapp/static/v2/api2.js`: các lời gọi ở mục 3.2.
- `webapp/static/v3/index.html`: một thẻ `<script>`.
- `webapp/static/v3/pages-settings.js`: một dòng C1.
- `webapp/static/v3/v3.css`: **tránh sửa**; mọi luật riêng của trang để trong `m.css`. Chỉ khi màn 06 cần một luật dùng chung thì thêm vào cuối tệp, có chú thích `/* BROKER-KHO */`.
- Bot: handler `contact` (tệp handler hồ sơ hiện có) gọi `verify_phone`, cùng một tin outbox mở `request_contact`.

**Không đụng:** `webapp/share.py`, `db/share.py`, `webapp/kho_public.py` (chỉ đọc), `db/public_stock.py` (chỉ import `_clean`).

**Ước lượng:** 6 tệp mới và 8 tệp dùng chung (mỗi tệp sửa một chỗ nhỏ), tổng **14 tệp sản phẩm**.

**Test chạy khi gộp:**
- `tests/acceptance/brokerkho`;
- tầng nhanh;
- vì có sửa `server.py`, `db/core.py`, `api2.js` nên thêm tầng 2: `python -m pytest tests --ignore=tests/acceptance -n 4`;
- kèm `tests/acceptance/kho_public` (cùng `_send`) và test ma trận sở hữu.

## 10. Bảng ánh xạ mã câu COPY.md

| Mã | Dùng ở | Test nguyên văn |
|---|---|---|
| K1 | nút ngôn ngữ, đầu trang `/m/` | — |
| K2 | dòng phụ dưới tên | `test_only_open_listings_are_shown` (mẫu) |
| K3, K4 | dòng tin cậy `data-trust` | `test_bk_badge.py` |
| K5 | nút Gọi | — |
| K6, K7 | tab | `test_public_copy_on_the_list_page`, `test_english_page` |
| K8, K9, K10 | ô tìm, nút lọc, chip đầu | `test_public_copy_on_the_list_page` (K8, K10) |
| K11 | tiêu đề nhóm nổi bật | `test_groups_featured_first_then_broker_groups` |
| K12, K13, K14 | dòng căn (nhãn v3 có sẵn) | — |
| K15 | nút cuối trang | `test_public_copy_on_the_list_page`, `test_english_page` |
| K16 | «Xem thêm» trong nhóm | — |
| K17 | kho 0 căn | `test_empty_stock_keeps_header_and_says_k17` |
| K18 | lọc ra 0 căn (`m.js`) | — |
| K19, K20 | lỗi mạng (`m.js`) | — |
| M1–M5 | tab bản đồ | M2: `test_map_tab_lists_areas_with_counts_on_a_premium_page` |
| O1, O2 | `og:title`, `og:description` | `test_link_card_og_title_and_auto_description` |
| O3 | `og:title` trang 404 | `test_the_shared_404_page` |
| N1, N2, N3 | trang 404 chung | `test_the_shared_404_page`, `test_bk_tier.py` |
| F1–F9 | màn 05: **ngoài phạm vi** (lượt 4) | — |
| C1, C2 | đầu màn 06 | `test_settings_screen_copy_is_verbatim` |
| C3–C29 | các dòng màn 06 | C25, C26: `test_settings_screen_copy_is_verbatim` |
| C30 | chú thích cuối màn 06 | `test_settings_screen_copy_is_verbatim` |
| C31, C32 | toast chép link / lưu lỗi | — |
| C33 | 409 `slug_taken` | `test_reserved_names_read_as_taken_with_a_suggestion` |
| C34 | 400 `bad_slug` | `test_invalid_names_are_refused_with_c34` |
| C35 | 409 `rename_too_soon` | `test_second_rename_within_30_days_is_refused_with_c35` |
| C36 | bot trả lời khi số khác | `test_verify_phone_checks_the_sender_and_the_profile_number` |
| C37, C38 | 402 `locked` + nút | C37: `test_free_broker_has_no_page_and_the_mini_app_says_premium`. C38: `test_settings_screen_has_four_states` |
| C39 | 402 `expired` | `test_expired_premium_is_404_at_once_and_keeps_the_name` |

## 11. Câu chữ còn thiếu (không tự viết; báo điều phối xin duyệt)

1. Tin bot mời bấm nút chia sẻ số, kèm nhãn của nút `request_contact` (mục 3.1).
2. Tin bot báo xác minh thành công.
3. Tiêu đề phần «các căn còn lại» khi môi giới đã có nhóm. Tạm thời để không có tiêu đề.
4. `FEATURE_NAME_VI["s_stock"]` cho các chỗ đang dùng câu «… cần gói Premium» chung.
5. Câu chữ hai màn con «Nhóm căn» và «Căn ẩn»: thêm nhóm, đổi tên nhóm, xoá nhóm, xác nhận xoá (`showConfirm`).
6. Thông báo lỗi khi tải ảnh đại diện hoặc ảnh bìa thất bại, nếu không dùng lại được câu lỗi tải ảnh đang có.

## 12. Test chấp nhận

`tests/acceptance/brokerkho/`: 1 harness và 6 tệp test.
- Mỗi test dùng SQLite tạm và chạy máy chủ thật trong một luồng.
- initData được ký thật.
- Không dùng ảnh thật; url ảnh chỉ là chuỗi `/media/pub/...`, không tải về.

Lệnh chạy: `python -m pytest tests/acceptance/brokerkho --timeout=120 -q`.
