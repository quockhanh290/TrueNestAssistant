# Rà nút bấm + đo thời gian phản hồi — 07/12/2026

Việc ĐO + RÀ, chưa sửa code. Khanh hỏi: bấm hơi chậm, mở mini app tải dữ liệu chậm.
Đo lúc: máy chủ staging (giờ VN, máy chủ đặt +07) 08/12 13:23 · Việt Nam 08/12 13:23 · máy Calgary 07/12 23:23.
Staging chạy main 8605051f. Nhãn: **[ĐXM]** đã xác minh bằng số đo/đọc code · **[TBC]** thiếu bằng chứng · **[CK]** chưa kiểm.

## Kết luận một câu

Chậm chủ yếu do **máy chủ webapp mở kết nối SQLite mới cho gần như từng câu lệnh**: mỗi kết nối mới phải đọc lại
cả lược đồ DB (264 trigger) nên một lần mở trang chính tốn ~100 kết nối, ~1,5 giây CPU chỉ cho việc đó. Bot đã bật
bộ dùng lại kết nối từ 10/11, webapp thì chưa bao giờ bật. Dùng lại kết nối, cùng hàm trên cùng VPS: **1.496 ms → 64 ms**.
Thứ hai: mini app nạp **74 tệp JS lần lượt từng tệp** nên khởi động mất thêm ~1,6 giây kể cả khi đã có cache.

## 1. Số đo thật trên staging (log truy cập 24 giờ, 07/12 13:23 → 08/12 13:23 giờ VN)

Log `webapp.access` có ghi ms từ lúc nhận request tới lúc trả (gồm xác thực). 853 request API (bỏ health).
Toàn bộ: p50 297 ms · p95 3.688 ms · p99 6.690 ms. Ảnh `/media` 2–14 ms, tệp tĩnh 1–5 ms → đĩa/mạng nội bộ không phải vấn đề. [ĐXM]

| API (màn) | n | p50 | p95 | p99 |
|---|---:|---:|---:|---:|
| /api/today (trang chính, Dashboard) | 83 | 3.072 | 8.708 | 9.316 |
| /api/terms (kiểm điều khoản, lúc mở app) | 28 | 2.095 | 5.808 | 6.288 |
| /api/viewings (Lịch xem) | 20 | 524 | 4.747 | 6.690 |
| /api/profile (gọi nhiều nhất) | 140 | 1.517 | 3.566 | 6.507 |
| /api/listing/:id (chi tiết căn) | 36 | 1.500 | 2.607 | 3.323 |
| /api/listings (Quản lý căn) | 26 | 800 | 2.371 | 2.423 |
| /api/send/listings (chọn căn gửi) | 17 | 806 | 2.099 | 2.500 |
| /s/:token (trang khách) | 15 | 707 | 1.203 | 1.331 |
| /api/clients (Quản lý khách) | 10 | 446 | 958 | 958 |
| /api/listing/:id/clients | 25 | 361 | 658 | 758 |

Dữ liệu staging rất nhỏ (DB 2,5 MB: 2 môi giới, 17 căn, 8 khách, 13 lịch xem) → thời gian này **không** do khối lượng dữ liệu. [ĐXM]

## 2. Nguyên nhân tới đáy

### 2.1 Máy chủ: không dùng lại kết nối SQLite [ĐXM]
- `db/core.py`: `connect()` chỉ dùng lại kết nối khi `enable_connection_pool()` bật (bot gọi ở `bot.py:2883`) hoặc khi
  khối `reuse_connections()` đang mở. Grep toàn repo: `reuse_connections` chỉ được dùng ở `renter/renter_hub.py`;
  `webapp/server.py` không bật cái nào. Chú thích trong `db/core.py` ghi: kết nối mới đọc lại cả lược đồ (264 trigger)
  ở câu đầu tiên, kết nối dùng lại ~0,22 ms.
- Đo trên bản sao DB staging, chạy **trên chính VPS** (bản sao /tmp, đã xoá), mỗi hàm gọi đơn lẻ:

| Hàm | Không dùng lại kết nối | Dùng lại (`reuse_connections`) |
|---|---:|---:|
| get_today (trang chính) | 1.496 ms (366 câu SQL) | 64 ms (300 câu) |
| get_terms | 243 ms | 14 ms |
| get_listings | 338 ms | 27 ms |

- Đo thêm trên máy Windows (bản sao DB, tài khoản Kevin 8214732977, trung vị 3 lần), từng màn chính:

| API | Không dùng lại | Dùng lại |
|---|---:|---:|
| xác thực + kiểm điều khoản (mọi request) | 121 | 17 |
| /api/today | 813 | 31 |
| /api/today?seen=dashboard | 789 | 90 |
| /api/profile | 181 | 17 |
| /api/terms | 179 | 9 |
| /api/listings | 162 | 20 |
| /api/viewings | 497 | 30 |
| /api/clients | 35 | 8 |
| /api/listing/:id | 249 | **174** |
| /api/listing/:id/clients | 36 | 11 |

- Vì sao staging thật còn chậm gấp 2–5 lần số đơn lẻ: lúc mở app có 4–5 request bay cùng lúc
  (bot-status, profile ×2, today, terms — đo trong trình duyệt), máy chủ là `ThreadingHTTPServer` một tiến trình,
  việc mở kết nối là CPU Python nên các luồng tranh nhau GIL. [TBC — cơ chế hợp với số đo, chưa đo riêng phần tranh GIL]

### 2.2 Máy chủ: tạo bảng/kiểm cột trong mỗi request [ĐXM]
Một lần `/api/today` chạy 113 câu DDL/PRAGMA: `PRAGMA table_info(tg_listings)` 36 lần, `CREATE TABLE IF NOT EXISTS funnel_*`
7 lần mỗi bảng; `/api/listings` chạy `CREATE TABLE/INDEX IF NOT EXISTS listing_duplicate_holds` + `PRAGMA` 12 lần mỗi câu.
Kiểu "tự đảm bảo bảng có tồn tại" trong từng hàm đọc. Khi đã dùng lại kết nối thì rẻ, nhưng vẫn là việc thừa.

### 2.3 Máy chủ: `/api/today` làm quá nhiều việc, có cả GHI trong một lệnh GET [ĐXM]
300 câu SQL mỗi lần; có `expire_old_requests`, `renter_owner.sync_closed`, `renter.expire_requests` (ghi DB) chạy trong
GET; đếm căn hợp cho từng khách (`client_match_count`); khối phễu H7 tính trung vị thị trường 3 lần.
Ghi trong GET → tranh khoá ghi với bot. [TBC: chưa đo thời gian chờ khoá trên staging]

### 2.4 Trình duyệt: 74 tệp JS nạp nối tiếp [ĐXM]
`webapp/static/v3/index.html:233-250` (`loadSources`): mỗi script được chèn sau khi script trước `onload` xong.
Đo trong trình duyệt (khổ 390×844, Chromium máy tính, **đã có cache**, tất cả 111 tài nguyên lấy từ cache):
HTML xong 171 ms, DOMContentLoaded 430 ms, **script cuối xong 2.022 ms, request API đầu tiên 2.095 ms**.
Tức ~1,6 giây chỉ để chạy chuỗi tải tuần tự. Trên điện thoại CPU chậm hơn: [CK — chưa đo máy thật].
Tệp tĩnh: 97 tệp, 688 KB sau nén (1,9 MB JS giải nén), tất cả gzip + `max-age=31536000, immutable` → lần sau không tải lại. [ĐXM]
Lần đầu không cache: 688 KB qua mạng di động [CK — chưa đo từ VN].

### 2.5 Trình duyệt: gọi lại API thừa [ĐXM từ log + code]
- Mỗi lần quay về trang chính: gọi lại `profile + today + terms` (`v3/pages-hub.js:129`), mỗi lần ~3–5 s trên staging.
  Log 12:55–12:57 giờ VN: sau mỗi màn chi tiết đều có cặp `profile` + `today` 2,3–5,3 s.
- Lúc mở app `/api/profile` gọi **2 lần song song** (đo trong trình duyệt). Chỉ khung màn rộng (`shell3.js:144`) gộp lời
  gọi trùng; màn điện thoại không gộp.
- Chi tiết căn sau khi đổi trạng thái tải căn hai lần liền (`v3/pages-listings.js:966-979`). [ĐXM đọc code]

### 2.6 Mạng [TBC]
Từ Calgary qua Cloudflare (HTTP/3): request bị 401 (máy chủ trả ngay) mất 160–250 ms một chuyến; HTML trang 515 ms
lần đầu. Từ Việt Nam tới VPS (ở VN) chắc chắn ngắn hơn nhưng **chưa đo** — cần một lần đo từ điện thoại Khanh.

### 2.7 Bot: không đo được thời gian bấm → trả lời [TBC]
Bot không ghi thời gian xử lý callback, không log lời gọi Telegram, update không mang giờ bấm.
Tín hiệu duy nhất: cảnh báo "Query is too old" (trả lời nút sau hạn ~15 s): **6 lần**, đều 24–25/11, 0 lần trong 24 giờ qua.
Bộ xếp hàng theo người (`core/concurrency.py`) làm một lần bấm phải chờ việc trước của chính người đó. [ĐXM cơ chế, CK độ lớn]

## 3. Mười chỗ chậm nhất (có số đo)

| # | Chỗ | Số đo | Nguyên nhân | Đề xuất sửa | Ngưỡng đạt + cách kiểm |
|---|---|---|---|---|---|
| 1 | Trang chính / Dashboard `/api/today` | p50 3,1 s · p95 8,7 s | 2.1 + 2.2 + 2.3 | Bọc mỗi request API của `server.py` trong `db.core.reuse_connections()` (một chỗ trong bộ điều phối route) | Test đếm `sqlite3.connect` mỗi request ≤ 3; tầng nhanh + `tests --ignore=tests/acceptance -n 4` (sửa server.py); sau deploy staging: log 24 h p95 ≤ 300 ms |
| 2 | `/api/terms` lúc mở app | p50 2,1 s · p95 5,8 s | 2.1 (22 câu SQL, 1 bảng nhỏ) | như #1 | p95 ≤ 100 ms |
| 3 | `/api/profile` (140 lần/ngày) | p50 1,5 s · p95 3,6 s | 2.1 + gọi trùng 2.5 | #1 + gộp lời gọi đang bay ở `api2.js` cho mọi khổ màn | p95 ≤ 150 ms; mở app chỉ 1 lần profile (đếm trong trình duyệt) |
| 4 | Lịch xem `/api/viewings` | p95 4,7 s | 2.1 | #1 | p95 ≤ 300 ms |
| 5 | Chi tiết căn `/api/listing/:id` | p50 1,5 s · p95 2,6 s | 2.1 + **còn 174 ms dù dùng lại kết nối** | #1, rồi profile riêng hàm này | p95 ≤ 300 ms; [CK nguyên nhân phần 174 ms] |
| 6 | Quản lý căn `/api/listings`, `/api/send/listings` | p95 2,1–2,4 s | 2.1 + 2.2 (DDL lặp 12 lần) | #1 + chuyển `CREATE/PRAGMA` về `init_db` | 0 câu DDL mỗi request (đếm bằng trace SQL) |
| 7 | Khởi động mini app | API đầu ở 2,1 s dù có cache | 2.4 | Chèn mọi script cùng lúc với `async=false` (trình duyệt tải song song, vẫn chạy đúng thứ tự), giữ thử lại khi lỗi; hoặc gộp một tệp | Có cache: request API đầu ≤ 600 ms từ lúc mở trang (390px); đo thêm trên máy thật |
| 8 | Quay về trang chính | 3 API, 3–5 s mỗi lần | 2.5 | Giữ dữ liệu trang chính trong bộ nhớ ~30 s, vẽ ngay rồi làm mới nền; xoá khi có thao tác ghi | Quay về: hiện dữ liệu ≤ 100 ms, không có khung tải |
| 9 | Ghi trong GET `/api/today` | 3 lệnh ghi mỗi lần mở | 2.3 | Dời `expire_*`/`sync_closed` sang job của bot | 0 câu INSERT/UPDATE/DELETE trong GET /api/today (trace SQL) |
| 10 | Nút bot không trả lời (vòng xoay) | 6 lần quá hạn (24–25/11); 4 nhánh không answer | mục 4.2 | answer() đầu handler; thêm lớp ghi ms bấm→trả lời | Log có ms cho mọi callback; p95 ≤ 1 s; 0 "too old"/tuần |

Ngưỡng phản hồi thị giác chung: chạm → rung + trạng thái đang xử lý ≤ 100 ms (nút đáy tự vẽ đã đạt theo code:
`v2/router.js:163-171` tự rung và khoá khi `loading`). [ĐXM đọc code, CK đo trên máy thật]

## 4. Rà nút bấm

Bảng đầy đủ (mọi nút): thư mục ghi chú chung của nhóm phiên, tệp `nut-v3.md` (98 dòng) và `nut-bot.md`.

### 4.1 Mini app (v3 + trang khách r3 + quản trị)
Đếm 98 nút gọi API ghi: có rung 90, trạng thái đang xử lý ~61, chặn bấm đúp ~71, cờ chặn không gỡ 2, lỗi nuốt im 9.
Rung đi qua một chỗ duy nhất (`v2/platform.js:263-269`). [ĐXM]

**Hỏng hẳn:**
1. **Gửi không chọn khách** — chết sau lần bấm đầu (`v2/pages-more.js:13-18` gắn cờ ở pha capture, handler v3 không gỡ).
   Đang được sửa ở phiên khác. Đây là bộ gắn cờ toàn cục **duy nhất** kiểu này (đã quét mọi `document.addEventListener`). [ĐXM]
2. **Đóng yêu cầu hỗ trợ** (Quản trị, `v3/pages-support.js:249`): gọi `PF.confirm(msg).then(...)` nhưng `PF.confirm(message, cb)`
   không trả promise (`v2/platform.js:278-282`) → lỗi JS, **phiếu không bao giờ đóng được từ mini app**. [ĐXM — đã đọc cả hai chỗ]
3. **Nhả chỗ đã giữ** (liên môi giới, `v3/pages-xbroker.js:381-396`): nhánh lỗi không bật lại nút → nút chết tới khi rời màn;
   `released=false` không có câu báo. [ĐXM theo subagent]

**Lỗi nuốt im (vi phạm «không bao giờ im lặng»):** bỏ qua căn / hoàn tác / xin thêm căn ở trang khách (`r3-offers.js:276/285/333`);
xoá ảnh đã lưu trong form căn (`forms-listing.js:262`); huỷ cả nhóm ở Cần xem đếm mục lỗi thành 0 (`canxem.js:147`);
chép số tài khoản / link trang môi giới thất bại im (`credit.js:98`, `pay.js:126`, `broker-page.js:142`); ghép nick Zalo lỗi chỉ rung (`admin3.js:317`).

**Không chặn bấm đúp → gửi API 2 lần:** Khách TrueNest thuê / Không phải (`listings.js:128`); xác minh số điện thoại
(`broker-page.js:147`); lưu nhóm căn mới — có thể tạo 2 nhóm (`broker-page.js:189`); đổi trạng thái khách sau khi xoá giao dịch
(`deals.js:173`); đọc tin bằng AI ở form khách — gọi AI 2 lần (`forms-client.js:47`); dùng bài làm mô tả (`post3.js:150`);
các nút lưu ở `/settings/kho`.

**Không phản hồi trong lúc chờ:** sheet Trạng thái tin (`listings.js:97-137`); tải ảnh QR Zalo (`settings.js:320`) và ảnh
trang môi giới (`broker-page.js:124`); thiếu rung kết quả ở gửi bill (`pay.js:105`), xác nhận lịch phía khách (`pick.js:71`).

**Tải nối tiếp:** màn khách tải bản dịch rồi mới tải dữ liệu (2–3 bước: `schedule3.js:157`, `r3-debrief.js:295/442`,
`r3-booked.js:128/202`, `r3-offers.js:357`); vòng gọi từng ô ở Mặc định căn (`settings.js:686`), Sửa hồ sơ (`forms-more.js:241`),
Kết quả buổi xem (`viewing-outcome.js:109`); chi tiết lịch xem tải cả danh sách để lấy một lịch (`viewings.js:391`). [ĐXM đọc code, CK đo]

### 4.2 Bot (môi giới + khách)
Không có lớp tự answer chung; 234/256 hàm answer trước việc gửi/AI. [ĐXM theo quét tĩnh + đọc tay]
- **Không bao giờ answer** (vòng xoay tới hết hạn): `bridgejoin:` (`intake/feat_intake.py:2622-2701`), thẻ lịch xem
  `vw:cf/cfh/dc/rs` (`broker_clients/feat_viewings.py:764-798`), lần đầu menu có gợi ý (`bot.py:1854`),
  `rb:dr/rb:dt` khi yêu cầu đã đóng (`renter/feat_renter.py:1232`); mã lạ `vw:/tpl:/deal:` không có nhánh else (`bot.py:2127-2253`).
- **Việc nặng trước answer:** `sec:<card>:ask/match` (`feat_secretary.py:226-233`, lỗi Telegram chỉ ghi log);
  `release_pending_steps` gửi tới 2 tin trước khi answer (`bot.py:1957`).
- **AI đồng bộ chặn cả vòng sự kiện:** `askq:invite:` (`renter/renter_askq.py:364`) — trong lúc gọi AI mọi môi giới khác đứng;
  `edpk:save:` trường mô tả [TBC].
- **Chậm có chủ ý:** `writelang:` ngủ giả ~4–6 s (`listings/feat_write.py:916-925`) — cần Khanh xác nhận có còn muốn.

## 5. Thứ tự đề xuất (chờ Khanh duyệt qua điều phối)
1. **#1 dùng lại kết nối cho webapp** — một chỗ sửa, ăn hết 1–6 và phần lớn 8; rủi ro: kết nối giữ qua lỗi giữa request
   (`reuse_connections` đã rollback khi trả, bot dùng từ 10/11). Cổng: test đếm kết nối + 2 tầng test + đo log staging 24 h.
2. Ba nút hỏng hẳn + 4 nhánh bot không answer (sửa nhỏ, mỗi cái một test bấm → có phản hồi).
3. Khởi động song song (#7) + gộp lời gọi trùng / giữ dữ liệu trang chính (#3, #8). Cổng: đo trong trình duyệt 390px + máy thật.
4. Dời ghi khỏi GET, bỏ DDL trong request (#6, #9). 5. Lớp đo ms cho callback bot (#10).

## Chưa kiểm (nói rõ)
- Thời gian thật trên điện thoại (CPU yếu + mạng VN): chưa đo; số trình duyệt ở trên là Chromium máy tính có cache.
- Chạm → phản hồi thị giác từng nút: chưa đo bằng trình duyệt có đăng nhập (staging không cho chế độ demo; không dùng token thật).
- Nguyên nhân 174 ms còn lại của chi tiết căn; tranh GIL / khoá ghi trên staging.
- Thời gian bot bấm → trả lời: không có log để đo.

Tệp đo (scratchpad phiên): `stat.py` (phân vị log), `prof2.py`/`prof3.py` (đo hàm có/không dùng lại kết nối).

---

## Cập nhật 08/12 — đính chính và trạng thái sửa

**Đính chính:** câu «mini app nạp 74 tệp tuần tự mất 1,6 giây» **rút lại**. Con số đó đo khi khung trình duyệt bị ẩn (trình duyệt hãm trang chạy nền). Đo lại với khung hiện: lần gọi API đầu tiên sau 229–429 ms (bộ nhớ đệm ấm). Không sửa bộ nạp.

**Đã sửa trên nhánh claude/distracted-rubin-4771aa** (chưa push, chưa deploy, số staging sau sửa chưa đo):

| Việc | Trước | Sau (đo trên bản sao DB, máy Windows) | Commit |
|---|---|---|---|
| Webapp mở lại kết nối SQLite mỗi truy vấn (đọc lại 264 trigger) | >10 lần mở kết nối/request | ≤3 lần/request | 9ac1dca9 |
| Chi tiết căn tính lại khoá tên đường mỗi lần mở | 174 ms | 47 ms | c36905a2 |
| Nút mini app v3 chết / im lặng / bấm đúp (14 trang) | lỗi không báo, bấm đúp gửi 2 lần | có thông báo + rung, khoá khi đang chờ | 98c95543 |
| Nhóm G: chọn 3 căn ở khổ rộng chỉ gửi 1 | trang chia sẻ có 1 căn | gửi đủ căn đã chọn; dòng không gửi được báo lý do | 5411a489 |
| Viết bài FB chờ giả | chờ ngẫu nhiên + 2 lần chờ 1 s | báo «đang viết» ngay, không chờ giả | 7fe2f1d6 |
| Nút inline bot không trả lời / im lặng khi lỗi | vòng quay tới khi hết hạn | trả lời ngay; lỗi thì nhắn MG | 67ed185f |

**Chưa làm:** nhả bước chờ (`release_pending_steps`) — rủi ro cao, để lượt riêng. Thời gian phản hồi bot không đo được (không có log thời gian).

**Câu chữ mới cần Khanh duyệt:** «Em chưa xử lý được nút vừa bấm, {bạn} bấm lại giúp em nhé.»; câu mời hỏi khách thất bại (INVITE_FAILED_TEXT); «Căn này chưa gửi được: cần đang đăng, có giá và có ảnh.»; «Mục này đã được xử lý rồi ạ.» dùng lại cho nút cầu cũ.

---

## Cập nhật 08/12 tối — đo lại staging, bước 3–5

Nhãn: **[ĐXM]** đã xác minh · **[TBC]** thiếu bằng chứng · **[CK]** chưa ai kiểm.

### Bước 0 — đo lại staging từ log truy cập (chỉ đọc log, không ghi DB)
Cửa sổ theo bản deploy (giờ máy chủ = giờ VN):

| API | Trước sửa (đầu log → 08/12 15:43) | Bản a19c (15:43 → 21:19: dùng lại kết nối + nhớ khoá tên đường) |
|---|---|---|
| GET /api/today | p50 2.080 ms · p95 6.928 ms (n=169) | p50 202 ms · p95 688 ms (n=28) |
| GET /api/listing/:id | p50 1.271 ms · p95 2.607 ms (n=78) | p50 191 ms · p95 409 ms (n=29) |
| GET /api/listings | p50 421 ms · p95 2.040 ms (n=93) | p50 155 ms · p95 1.407 ms (n=8) |
| POST /api/share/prepare | — | 18.781 ms (n=1, trước bản giữ kết nối Telegram) |

[ĐXM] cho số trong bảng. [TBC]: n của cửa sổ a19c nhỏ (8–29); bản 82de (từ 21:19) mới có 1 mẫu; share/prepare sau bản giữ kết nối
Telegram chưa có mẫu nào. Số cũ trong báo cáo (today p50 3,1 s / p95 8,7 s) đo trên 24 giờ khác cửa sổ, cùng chiều.

### Bước 3 — mở app: tải JS song song, gộp GET trùng (commit ea30a048)
- Trước: ~31 tệp dùng chung tải nối tiếp. Đo máy (Chromium, trễ mạng giả 150 ms): tệp JS cuối được hỏi lúc 2,92 s, API đầu 3,11 s.
  Sau: mọi tệp dùng chung được hỏi trước 0,28 s, tệp chỉ của môi giới 1,08 s. [ĐXM máy]
- Mở app gọi GET /api/profile 2 lần → 1 lần (gộp GET cùng khoá đang chờ; GET sau một lệnh ghi vẫn hỏi lại). [ĐXM máy]
- Quay lại trang chính không gọi lại /api/today: đã đúng từ trước, nay có test ghim. [ĐXM máy]
- Staging trước sửa (Calgary, trình duyệt sạch, không đăng nhập): JS xong 4,62 s lần đầu, 2,67 s lần sau. Sau sửa: [CK] — đo khi điều phối deploy.
  Staging qua HTTP/2 nên mức lợi dự kiến lớn hơn máy (HTTP/1.1, 6 kết nối) — đây là ước lượng, chưa đo.
- Test: tests/test_boot_speed_08_12.py (3 test, code cũ đỏ cả 3).

### Bước 4 — GET không ghi DB (commit 0966b643)
- Đo (máy, bắt mọi câu ghi trong lúc phục vụ GET, mở 12 màn môi giới): GET /api/today chạy quét hết hạn 2 lần mỗi lần gọi
  (UPDATE renter_requests … lấy khoá ghi SQLite kể cả khi không đổi dòng nào). Các GET khác chỉ có CREATE … IF NOT EXISTS và
  một dòng đếm lượt đọc (/api/profile, bộ chống cào — cố ý, giữ). [ĐXM máy]
- Khoá ghi: bot giữ khoá 400 ms → quét trong GET chờ 437 ms; đọc thường 11 ms; CREATE … IF NOT EXISTS 9–11 ms (không chờ). [ĐXM máy]
- GET /api/today khi bot giữ khoá 1,5 s: trước 1.560 ms → sau < 1.000 ms (test). Đây nhiều khả năng là phần đuôi p95 trên staging
  (bot ghi liên tục) — [TBC] tới khi có số staging sau deploy.
- Sửa: GET của webapp không chạy quét; bot vẫn quét mỗi 30 s (job outbox_housekeeping), và hàm request_open() đã coi yêu cầu quá
  7 ngày là đóng. Hệ quả: danh sách yêu cầu của chính MG có thể thấy trạng thái «mở» tối đa ~30 s sau hạn 7 ngày.
- DDL: không sửa — đo ~2 ms/lần, không chờ khoá; lợi nhỏ, rủi ro bỏ tạo bảng trên DB mới (test tạo lại DB cùng đường dẫn).
- Test: tests/test_get_nowrite_08_12.py (3 test, code cũ đỏ cả 3).

### Bước 5 — log ms cho nút bấm bot (commit 55a741e9)
- Mỗi lần bấm nút (bot môi giới + bot khách) ghi `bot.callback <loại> <tổng>ms wait=<ms>`; loại = phần trước dấu «:» của
  callback data, không id, không chữ. Tổng = từ lúc update tới bộ xử lý tới lúc handler xong; wait = phần chờ sau update
  trước của cùng người / trần 32 ô. Ghi cả khi handler lỗi. Test: tests/test_bot_callback_ms_08_12.py (2 test, code cũ đỏ).
- p50/p95 bot: [CK] — có sau khi deploy, đọc từ log như /api/today.

### Nhả bước chờ (release_pending_steps) — dừng, không sửa
- Đọc code: hàm chỉ gửi tin khi vừa xoá một bước nháp mà MG còn tin nháp chưa lưu, hoặc có thông báo giữ bài dán; đường thường
  chỉ xoá trạng thái trong bộ nhớ (không gửi gì) → không làm chậm nút. [ĐXM đọc code]
- Hai cách sửa đều có giá: (a) trả lời nút trước rồi mới xoá bước — các handler sau đó (menu:, cms:, … 15 tiền tố) có cái trả lời
  nút kèm chữ, lần trả lời thứ hai sẽ lỗi; (b) gửi thông báo nháp ở nền — tin «Còn N tin nháp» có thể tới SAU menu, đổi thứ tự MG thấy.
- Tần suất nhánh gửi tin: [TBC]. Đề xuất: sau deploy đọc `bot.callback menu …` p95; chỉ sửa nếu số cho thấy chậm.

### Câu chữ mới
Không có câu mới tới MG/khách trong bước 3–5.

### Test (bước 3–5, máy Windows)
- Tầng nhanh: 1.186 đạt, 5 bỏ qua. Tầng 2 (`-n 4`): 8.706 đạt, 5 đỏ — cả 5 thuộc danh sách đỏ cho phép (display_xoa_spelling,
  lanefair_28_11, bridgelane_27_11 test_c, rentnotify quiet_hours, wavps_23_11 w4). Lần chạy tầng 2 đầu bị cắt vì vượt trần 40 phút
  (một worker sập), chạy lại đủ 34 phút 50 giây.

### Bước 3b — giữ dữ liệu trang chính (#8, pages-hub.js; điều phối mở tệp 08/12 sau broker-en nhóm 2)
- Đọc code: Back về trang chính vốn không hỏi lại (trang cũ còn trong ngăn xếp; chỉ làm mới nền khi đã có lệnh ghi). Chỗ hở là mở
  trang chính như **màn mới**: nút «Về trang chính» (credit, pay, sponsor, báo lỗi) và rail màn rộng (`openRoot` dựng lại trang).
  Trước: khung tải + 3 API (profile, today, terms) mỗi lần. [ĐXM máy, trễ giả 150 ms: 80 ms sau khi mở còn khung tải, hỏi lại profile + today]
- Sau: dữ liệu lần lấy gần nhất giữ 30 s trong bộ nhớ trang. Mở lại trong 30 s: vẽ ngay (80 ms đã có dòng, không khung tải); chưa có
  lệnh ghi thì 0 API; có lệnh ghi thì vẽ cũ rồi hỏi lại today đúng 1 lần (giống Back sau ghi). Quá 30 s hoặc mở app lại: như cũ. [ĐXM máy]
- db/today.py không sửa: get_today đã đo 64 ms sau bản dùng lại kết nối; không có số nào cho thấy cần đụng.
- Test: 2 test mới trong tests/test_boot_speed_08_12.py, code cũ đỏ cả 2 (khung tải + profile/today hỏi lại).
