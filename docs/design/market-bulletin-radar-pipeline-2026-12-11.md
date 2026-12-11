# Bản tin thị trường: đường lấy số Radar mỗi ngày trên VPS — thiết kế 11/12/2026

Mục đích: mỗi sáng, trước 07:00 giờ Việt Nam, TrueNest có đủ số để vẽ ba tab của bản tin thị trường (Nên làm,
Thị trường, Số liệu), khối «Thị trường hôm qua» trong tin bot sáng và bản Thứ Hai — mà **không ghi một byte nào vào
Radar**. Mẫu và câu: `ui/market-bulletin-2026-12-10/` (`cau.md` mục A, B; `data.py` là cách tính trên bản chép tay).

## 0. CẬP NHẬT 11/12 chiều — quyết định của Khanh + đo trên VPS (mục này thay các chỗ mâu thuẫn bên dưới)

**Khanh quyết 11/12 (popup, qua điều phối):** (1) phương án A «TrueNest đọc DB Radar», với điều kiện đo trên VPS
xem có chạm `-shm` / làm chậm Radar không, chỉ lấy trường đã tách (không lưu chữ bài, tên, SĐT), báo phiên Radar
trước khi xin quyền; không sửa gì phía Radar. (2) Ngân sách khách: cửa sổ trượt 90 ngày, tính lại mỗi ngày.
(3) Tin bot và app lệch số khi MG vừa sửa căn: chấp nhận, mỗi bên ghi giờ tính.

**Đo trên VPS 11/12 15:05 giờ VN (chỉ đọc, user root xem metadata, user `truenest` đọc thử):**
- **[đã xác minh]** Radar chạy dưới root (unit `radar-*` không có `User=`); DB sống ở `/root/workspace/fb-scan-chromium/sweep/`,
  quyền `-rw-r-----` root:root cả `.db`, `-wal`, `-shm`: user khác root KHÔNG đọc được DB sống nếu không cấp ACL.
  Cỡ: sweep.db 491 MB, supply.db 300 MB + supply.db-wal 243 MB. SQLite 3.46.1.
- **[đã xác minh]** Radar ĐÃ có bản chụp đêm: `radar-backup.timer` 04:19 hằng ngày, `bin/backup_snapshot.py` dùng
  sqlite backup API, chụp 6 DB vào `/root/backup-staging/<db>-YYYYMMDD-HHMMSS.db`, giữ 7 ngày. Đêm 11/12: «6/6 ok»,
  3,8 giây. Thư mục 0755, tệp 0644, `/root` 0711 → user `truenest` đọc được, KHÔNG cần ACL.
- **[đã xác minh]** Bản chụp ở `journal_mode=delete` (không WAL) → không có `-shm` nào để chạm. Mở bằng
  `file:...?mode=ro&immutable=1` dưới user `truenest` (nice 19, ionice idle): đếm hết `stories` 558.570 dòng 1,81 giây;
  `supply_items` 541.239 dòng 1,10 giây. inode, cỡ, giờ sửa của hai bản chụp và `-shm` của DB sống: không đổi trước/sau.
- **[đã xác minh]** Bộ quét nghỉ đêm 01:12–04:52 (mô tả timer `radar-groups-hunt`); `radar-demand-export` (số đếm cho
  TrueNest) đã đọc DB sống mỗi giờ bằng `mode=ro` dưới root.

**Cách làm mới (vẫn là A — TrueNest đọc DB Radar — nhưng đọc BẢN CHỤP ĐÊM, không đọc DB sống):**
- Timer TrueNest 04:40 giờ VN (sau bản chụp 04:19, trong giờ Radar nghỉ), lượt bù 05:30 và 06:30, hạn 07:00.
- Chọn bản chụp mới nhất có tem ngày hôm nay, đủ cả `sweep-*` và `supply-*`, giờ sửa cũ hơn 5 phút (chụp xong);
  thiếu → giữ market.db cũ, thoát mã 3, báo ops, app «Số hôm qua chưa về».
- Mở `mode=ro&immutable=1` (bản chụp không còn ai ghi nên immutable là đúng), chạy dưới user `truenest`, không cần user
  `tnradar` hay ACL. Mục 1–2 bên dưới về `tnradar`, ACL, `-shm`, `strace` lúc 03:30: KHÔNG còn cần.
- Chỉ chép trường đã tách sang market.db (quận, số phòng, giá, ngân sách, cờ chủ đề, ngôn ngữ, ngày, mã băm); chữ bài
  chỉ đi qua bộ nhớ lúc tách cờ chủ đề nếu Radar chưa tách sẵn (chưa kiểm).
- Một lần đọc mỗi đêm cho cả staging và prod? Hai env đọc cùng bản chụp, mỗi bên ~3 giây: cho mỗi env tự đọc (đơn giản, độc lập).

**Rủi ro còn lại (báo Khanh):**
- **[đã xác minh]** TrueNest phụ thuộc lịch/đường dẫn/quyền/7 ngày giữ của bản chụp Radar. Phiên Radar đổi một trong các thứ
  đó là bản tin dừng (có báo ops, không sai số). Cần phiên Radar biết và báo trước khi đổi — báo qua điều phối, không tự nhắn.
- **[đã xác minh, việc của Radar]** Bản chụp chứa chữ bài khách mà quyền 0644: mọi user trên VPS (kể cả dịch vụ web/bot
  TrueNest) đọc được. Nếu Radar siết về 0640 thì cần nhóm đọc riêng cho `truenest` — quyết định của phiên Radar/Khanh.
- **[đã xác minh, việc của Radar]** `radar-watchdog.service` đang ở trạng thái failed lúc đo.
- **[chưa kiểm]** Bản chụp 04:19 có đủ ngày D chưa: dựa trên số đo cũ «tách trường xong muộn nhất ~01:20» + giờ nghỉ 01:12–04:52.
- **[chưa kiểm]** `first_seen_date` có phải ngày VN (VPS đặt Asia/Ho_Chi_Minh, `date` in +07: dấu hiệu tốt).

**Cửa sổ 90 ngày — số khách mỗi ô (data.json, cơ sở từ 11/10 tới 28/11 = 49 ngày, nên hiện 90 ngày = tính từ đầu):**
khách có ngân sách / khách, theo quận × studio · 1PN · 2PN · 3PN+: Sơn Trà 92/108 · 111/139 · 52/73 · 8/17;
Ngũ Hành Sơn 83/97 · 107/139 · 42/68 · 13/19; Hải Châu 19/25 · 25/35 · 30/39 · 4/8; Hội An 8/9 · 3/5 · 9/14 · 0/4;
Cẩm Lệ, Thanh Khê, Liên Chiểu, Hoà Vang ≤ 5 mỗi ô. **7/32 ô đủ ≥ 30 khách có ngân sách** (thẻ giá chỉ sinh ở 7 ô này).
Từ khoảng 9/1/2027 cửa sổ bắt đầu bỏ ngày cũ; số mỗi ô khi đó phụ thuộc lượng bài mới (tuần 22–28/11: 411 bài khách cả thành phố, ~59/ngày; chưa đo theo ô).

Ba nhãn dùng trong tài liệu:
- **[đã xác minh]**: đã đọc code hoặc đã đo, kèm nguồn.
- **[thiếu bằng chứng]**: có dấu hiệu nhưng chưa đủ để dựa vào.
- **[chưa kiểm]**: chưa ai nhìn; phải đo trước khi code dựa vào.

Mọi số đo về Radar dưới đây lấy từ **bản chép 28/11** trên Windows (`D:\TrueNest\radar-backup-2026-11-28`),
không phải từ VPS. Trên VPS chưa đo gì.

---

## 0. Hiện trạng đã đọc

- **[đã xác minh]** TrueNest hiện chỉ đọc Radar qua **một tệp số đếm do Radar tự ghi**:
  `/var/lib/radar-export/demand_counts.json` (`db/demand_counts.py:19`, `db/ops_stats.py:158`), Radar ghi mỗi giờ,
  ghi nguyên tử; TrueNest không bao giờ ghi tệp đó (`.coord/demandhook-2026-11-29/spec.md` dòng 21–25). Hợp đồng đó
  ghi rõ «chỉ số đếm, không có nội dung bài».
- **[đã xác minh]** Bản tin cần nhiều hơn số đếm: `data.py` đọc **chữ bài khách tìm nhà** (`sweep.db`, bảng `stories`,
  cột `message_text`, cờ `is_demand=1`) rồi chạy bộ lọc và bộ đọc của TrueNest (`is_renter_request`, `reader_tokens`,
  `rules.topics_in`) để lấy số phòng, ngân sách, khu, chủ đề khách hỏi; và đọc **tin cho thuê đã tách trường**
  (`supply.db`, bảng `supply_items`: giá, số phòng, loại nhà, quận, các trường có ghi hay không, `dup_of`).
- **[đã xác minh]** Cả hai DB Radar ở chế độ WAL (byte 18–19 của đầu tệp = 2), trang 4 KB. Cỡ ngày 28/11:
  `sweep.db` 351 MB (408.456 bài, 2.866 bài cờ cầu), `supply.db` 217 MB (396.184 dòng). Không có chỉ mục trên
  `first_seen_date`, `creation_time` hay `is_demand`: mọi truy vấn của bản tin là **quét cả bảng**. Trên SSD máy
  Windows, đọc nóng: đếm tin 30 ngày 0,42 giây, lấy bài cầu 0,70 giây.
- **[đã xác minh]** Radar ghi gần như liên tục: bảng `runs` có 20.988 lượt quét trong 30 ngày (một lượt ~2 phút),
  mỗi lượt 38–54 giây. **Từ 02:00 tới 04:00 gần như im**: tuần 20–28/11 giờ 01 có 64 lượt, giờ 02 và 03 không có lượt
  nào, giờ 04 có 11 lượt, giờ 05 trở lại ~300 lượt/giờ (giờ theo cột `started_at`; giả định là giờ VN vì cột
  `parsed_at` của `supply.db` mang `+07:00` — **[thiếu bằng chứng]** cho cột `started_at`).
- **[đã xác minh]** Tin cho thuê của ngày D được Radar tách trường xong muộn nhất khoảng **01:20 sáng D+1**
  (`parsed_at` cuối của các ngày 25–28/11: 01:23, 00:51, 01:18, 00:27).
- **[đã xác minh]** Tin bot sáng gửi trong khung **08:00–11:00** giờ VN (`reminders/feat_remind_digests.py`, hàm `run`).
  Mẫu ghi «Cập nhật 07:00 sáng nay», nên hạn chót số là 07:00.
- **[đã xác minh]** Mọi unit TrueNest chạy user `truenest`, có `ProtectSystem=strict`; web/bot chỉ thấy
  `/var/lib/truenest/<env>` của chính nó (`deploy/vps/README.md` dòng 344). Lỗi unit báo bot ops qua
  `OnFailure=truenest-alert@%n.service`.
- **[chưa kiểm]** Radar nằm ở thư mục nào trên VPS, chủ tệp là ai, quyền tệp ra sao, SQLite trên VPS bản mấy.
  `deploy/vps/` và `.coord/vps/` không ghi đường dẫn DB Radar.

---

## 1. Đường đi

### 1.1 Hình dung

```
03:30  truenest-market@staging   (03:45 cho prod)
        │ user riêng «tnradar», hệ tệp chỉ đọc do kernel ép
        ▼
   Radar sweep.db + supply.db  ── mở mode=ro, một giao dịch đọc ngắn mỗi DB
        │ chỉ lấy cột cần; chữ bài chỉ nằm trong bộ nhớ để chạy bộ đọc TrueNest
        ▼
   /var/lib/truenest/<env>/market/market.new.db  (dựng mới hoàn toàn, không có chữ bài)
        │ kiểm tươi + kiểm toàn vẹn → đổi tên nguyên tử
        ▼
   /var/lib/truenest/<env>/market/market.db  ← web + bot mở immutable=1 (tệp không bao giờ bị sửa sau khi đặt)
        │
        ├─ tab Thị trường, tab Số liệu: đọc thẳng bảng tổng hợp
        ├─ tab Nên làm: tính khi mở, từ bảng tổng hợp + căn của môi giới (DB env)
        └─ tin bot sáng 08:00 / Thứ Hai: cùng hàm thẻ, cùng market.db
```

### 1.2 Lịch

- Timer `truenest-market@.timer`: `OnCalendar=*-*-* 03:30:00 Asia/Ho_Chi_Minh` (prod lệch 15 phút: 03:45),
  thêm hai lượt bù **05:00** và **06:30**; `Persistent=true`, `RandomizedDelaySec=60`.
- Lý do 03:30: ngày D đã đủ tin (tách trường xong ~01:20), và Radar đang trong khoảng im 02–04 nên hai bên gần như
  không chạy cùng lúc. Lượt bù chỉ làm việc khi lượt trước chưa ra được số của ngày D (xem 4.3).
- Hạn chót 07:00. Tin bot sáng gửi từ 08:00, nên còn 1 giờ đệm.
- **[chưa kiểm]** Khoảng im 02–04 trên VPS thật, và lịch các job khác của Radar (bảng `supply_digest_log`,
  `prune_log` gợi ý có job tổng hợp/dọn riêng) — phải hỏi phiên Radar hoặc đọc `systemctl list-timers` trước khi chốt giờ.

### 1.3 Chạy dưới user nào

Đề xuất **user hệ thống riêng `tnradar`** (không shell, không home), chỉ unit này dùng:
- đọc được thư mục Radar (cần phiên Radar cấp quyền đọc, xem 1.5);
- ghi được đúng `/var/lib/truenest/<env>/market/` (thư mục `2770 truenest:truenest`, `tnradar` thuộc nhóm `truenest`;
  tệp tạo ra `0640`, nhóm `truenest`, để web/bot đọc được);
- đọc được mã TrueNest trong `/opt/truenest/app/current/<env>` (thư mục `0750 truenest`, đọc qua nhóm).

Lý do không dùng user `truenest`: nếu ai chiếm được tiến trình web/bot thì cũng không đọc được dữ liệu Radar (có
tên, SĐT, chữ bài). Quyền đọc Radar chỉ nằm ở một unit chạy 1 phút mỗi đêm.

### 1.4 Mở Radar thế nào cho thật sự chỉ đọc — chọn một

| Cách | Vì sao không / có |
|---|---|
| `mode=ro` chạy dưới user ghi được tệp Radar | **Loại.** SQLite ở chế độ WAL: người đọc vẫn ghi dấu đọc vào tệp `-shm`. Đó là ghi vào tệp của Radar. Bằng chứng trên chính bản chép: `sweep.db-shm` có giờ sửa 03/12, sau ngày chép 28/11, tức có lượt đọc đã ghi vào nó **[đã xác minh, `ls -la`]**. |
| `immutable=1` trên DB Radar đang chạy | **Loại.** Cờ này bảo SQLite «tệp không bao giờ đổi»: bỏ qua khoá và bỏ qua `-wal`. Radar ghi mỗi ~2 phút, nên đọc ra dữ liệu thiếu phần còn trong `-wal` hoặc trang lẫn hai phiên bản. Chỉ dùng `immutable=1` cho tệp do TrueNest tự đặt và không bao giờ sửa (market.db, mục 1.1). |
| Sao lưu cả DB bằng API backup sang thư mục TrueNest rồi đọc | **Loại làm cách chính.** API backup vẫn mở Radar như một người đọc (cùng vấn đề `-shm`), chép ~570 MB mỗi đêm (tăng ~10 MB/ngày) chỉ để dùng vài MB, và giữ giao dịch đọc lâu hơn. |
| **`mode=ro` + kernel cấm ghi + chỉ chép cột cần** | **Chọn.** Xem dưới. |

Cách chọn, ba lớp, lớp dưới không tin lớp trên:
1. **Kernel cấm ghi.** Unit có `ProtectSystem=strict` (cả hệ tệp chỉ đọc), `ReadWritePaths=` chỉ có
   `/var/lib/truenest/<env>/market`. Nếu Radar nằm dưới `/home` thì `ProtectHome=read-only`. Mọi lệnh ghi vào tệp Radar,
   kể cả từ thư viện SQLite, nhận lỗi «hệ tệp chỉ đọc» — bất kể quyền tệp hay code viết gì.
2. **Quyền tệp.** `tnradar` chỉ có quyền đọc (ACL `r` trên tệp, `rx` trên thư mục). Lớp này đứng vững cả khi ai đó
   chạy tay script ngoài unit.
3. **SQLite.** URI `file:...?mode=ro`, sau khi mở `PRAGMA query_only=1`. Không `immutable`.

Khi không mở ghi được `-shm`, SQLite (từ bản 3.22) chuyển sang đọc `-wal` vào bộ nhớ riêng («shm không tin cậy»),
không ghi gì và không giữ dấu đọc. Hệ quả: nếu Radar checkpoint giữa lúc đọc, SQLite báo thử lại; script thử lại tối đa
5 lần, cách 2 giây.
- **[thiếu bằng chứng]** Hành vi này là theo tài liệu SQLite, chưa thử trên VPS. Hai chỗ có thể vấp: (a) SQLite trên VPS
  cũ hơn 3.22; (b) Radar đóng hết kết nối nên `-wal`/`-shm` không tồn tại lúc 03:30 → mở chỉ đọc có thể báo lỗi không mở
  được. Cổng 5.2 bước 1 thử đúng hai ca này. Nếu vấp: chuyển phương án B ở mục 6 (Radar tự xuất bản chụp).

**Chỉ chép cột cần, không chép bài.** Mỗi DB một giao dịch đọc:
- `supply.db`: `post_id, first_seen_date, kind, price_vnd, bedrooms, property_type, district, contract_term,
  availability, pets, amenities, price_includes, dup_of` của 35 ngày gần nhất.
- `sweep.db`: `post_id, creation_time, message_text` của `is_demand=1` từ 30/10/2026 16:49:36. Chữ bài **chỉ ở trong
  bộ nhớ** để chạy bộ đọc của TrueNest, không ghi xuống đĩa, không vào log.
- `sweep.db`: `max(finished_at)` của `runs` (để kiểm tươi).

### 1.5 Chứng minh không ghi Radar

- **Trước/sau mỗi lượt**, script ghi vào log của chính nó `stat` của `sweep.db`, `supply.db` và `-wal`, `-shm`
  (inode, cỡ, giờ sửa). **Inode phải không đổi.** Giờ sửa và cỡ thì Radar tự đổi mỗi ~2 phút, nên chỉ có nghĩa khi
  Radar đang im (lượt 03:30): khi `runs` không có lượt nào trong khoảng đọc thì giờ sửa của cả bốn tệp phải không đổi;
  khác thì script thoát lỗi và báo.
- **Một lần trên staging, dưới `strace`** (cổng 5.2 bước 2): mọi lệnh mở tệp Radar chỉ là chỉ đọc; lệnh mở ghi `-shm`
  (nếu có) phải trả lỗi «hệ tệp chỉ đọc»; không có `write`, `pwrite64`, `ftruncate`, `unlink`, `rename` nào trên tệp Radar.
- Quyền đọc do phiên Radar cấp (ACL trên tệp và ACL mặc định trên thư mục để tệp `-wal`/`-shm` Radar tạo lại vẫn đọc
  được) là **thay đổi siêu dữ liệu ở phía Radar**: phải do phiên Radar làm và đồng ý, TrueNest không tự làm.

### 1.6 Khoá đọc có làm Radar chậm không

Lý thuyết: ở chế độ WAL người đọc không chặn người ghi; người đọc ở chế độ «shm không tin cậy» còn không giữ dấu đọc
nên không chặn cả checkpoint. Thứ duy nhất tranh chấp là đĩa và bộ nhớ đệm trang (quét cả bảng ~570 MB).
**[chưa kiểm]** trên VPS. Đo như sau:
- Đo từ chính dữ liệu Radar (chỉ đọc): cột `finished_at − started_at` của bảng `runs`. So **lượt Radar chạy chồng lên
  khoảng đọc** với **cùng khung giờ 3 ngày trước**. Lượt 03:30 thường không chồng (Radar im), nên cổng còn chạy thêm
  **một lượt thử lúc 10:00** (giờ Radar bận nhất, ~54 giây/lượt) để đo ca xấu nhất.
- Cổng (theo mẫu cổng LF2 ở README): **Radar không chậm hơn 10%**; thời gian giữ giao dịch đọc mỗi DB ≤ 30 giây;
  cỡ `-wal` của Radar trước/sau không tăng bất thường.
- Unit đặt `Nice=10`, `IOSchedulingClass=idle`, `CPUQuota=50%` để nhường Radar.
- Nếu trượt: hỏi phiên Radar thêm chỉ mục trên `first_seen_date` và `(is_demand, creation_time)` (là ghi vào Radar,
  do Radar làm), hoặc chuyển phương án B.

---

## 2. Dữ liệu lưu ở TrueNest

### 2.1 Đặt ở đâu

Mỗi env một tệp `/var/lib/truenest/<env>/market/market.db`, do unit `truenest-market@<env>` dựng mới mỗi lượt.
- Web/bot đã thấy `/var/lib/truenest/<env>` nên **không phải sửa unit web/bot**.
- Staging chạy code khác prod mà không làm hỏng số của prod. Cái giá: Radar bị đọc hai lần mỗi đêm (cách 15 phút).
- Dựng vào `market.new.db` (journal DELETE, không WAL), kiểm `integrity_check` + số dòng, rồi `os.replace` thành
  `market.db`. Tệp đã đặt không bao giờ bị sửa, nên người đọc mở `?immutable=1` đúng nghĩa; ai đang mở tệp cũ vẫn đọc
  tệp cũ tới khi đóng. Giữ 3 bản trước (`market.YYYYMMDD.db`) để so và lùi.
- Ước cỡ: ~85.000 dòng giá chào 35 ngày + ~2.000 dòng khách + bảng tổng hợp: dưới 15 MB **[chưa kiểm]**.

### 2.2 Bảng thô đã làm sạch (không có chữ bài, tên, SĐT, link)

```sql
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
-- schema_version, data_day (ngày D, giờ VN), week_start, week_end, prev_week_start, built_at,
-- radar_last_run_at, demand_since ('2026-10-11'), demand_gap ('2026-10-18..2026-10-30'),
-- supply_from, supply_to, status ('ok' | 'thieu_cau'), code_release (hash)

CREATE TABLE supply_offer (            -- tin cho thuê, 35 ngày tới D, đã bỏ dup_of, kind='rent'
  k TEXT PRIMARY KEY,                  -- sha256(post_id)[:16], không giữ mã bài gốc
  day TEXT NOT NULL,                   -- first_seen_date
  district TEXT,                       -- tên tiếng Việt ('Sơn Trà'...), NULL nếu không rõ
  bed TEXT,                            -- 'studio' | '1' | '2' | '3+' | NULL
  ptype TEXT,                          -- property_type gốc
  price_m REAL,                        -- triệu, NULL nếu ngoài 1–100 tr
  has_term INT, has_avail INT, pets_ok INT, has_includes INT,
  has_wifi INT, has_ac INT, has_kitchen INT
);
CREATE INDEX supply_offer_day ON supply_offer(day);

CREATE TABLE demand_post (             -- bài khách tìm nhà, từ 11/10, đã qua bộ lọc tìm thuê của TrueNest
  k TEXT PRIMARY KEY,                  -- sha1 của khoá chữ (140 ký tự đầu đã gập dấu) = khoá bỏ trùng
  ts INTEGER NOT NULL,                 -- giờ đăng sớm nhất của các bản trùng
  day TEXT NOT NULL,                   -- ngày VN của ts
  source TEXT NOT NULL,                -- 'sweep' | 'pulse'
  bed TEXT, budget_m REAL,             -- budget_m NULL nếu tính theo đầu người hoặc ngoài 1–100 tr
  districts TEXT NOT NULL,             -- JSON danh sách quận
  topics TEXT NOT NULL,                -- JSON danh sách mã chủ đề (lease_term, wifi...)
  is_vi INT NOT NULL
);
CREATE INDEX demand_post_day ON demand_post(day);
```

### 2.3 Bảng tổng hợp (cho ba tab + tin bot)

```sql
CREATE TABLE price_lookup (            -- tab Số liệu «Tra giá» + thẻ giá/mốc giá/gửi khách
  district TEXT NOT NULL,              -- 8 quận + 'Tất cả'
  bed TEXT NOT NULL,                   -- 'studio' | '1' | '2' | '3+'
  supply_n INT, supply_p25 REAL, supply_median REAL, supply_p75 REAL,
  supply_hist TEXT,                    -- JSON % theo ô 2 tr (<6, 6–8 ... ≥40), như hist() của data.py
  demand_n INT, demand_budget_n INT, demand_median REAL,
  demand_ge TEXT,                      -- JSON {mức giá: % khách đủ ngân sách}, mức 5..40 tr
  week_supply_n INT, week_supply_median REAL, week_supply_le TEXT,  -- tuần này, cho thẻ «gửi khách»
  demand_day_n INT, demand_week_n INT, -- khách mới của ngày D / tuần, cho tin bot sáng
  PRIMARY KEY (district, bed)
);

CREATE TABLE market_week (             -- tab Số liệu «Số liệu tuần» + bản Thứ Hai; dạng dài, dễ thêm chỉ số
  week_start TEXT NOT NULL,            -- thứ Hai
  metric TEXT NOT NULL,                -- supply_n, demand_n, foreign_n, topic_pct, field_pct,
                                       -- district_supply_pct, district_demand_pct, apt_median, budget_median
  dim TEXT NOT NULL DEFAULT '',        -- mã chủ đề / tên trường / quận / số phòng
  value REAL, n INT,
  PRIMARY KEY (week_start, metric, dim)
);                                     -- chỉ hai dòng tuần: tuần vừa xong và tuần trước

CREATE TABLE topic_trend (             -- luật |z| ≥ 2 cho thẻ «xu hướng» và mũi tên tuần
  week_start TEXT NOT NULL, topic TEXT NOT NULL,
  pct REAL, prev_pct REAL, z REAL, n INT, prev_n INT,
  PRIMARY KEY (week_start, topic)
);

CREATE TABLE insight_week (            -- 5 phát hiện chung của tab Thị trường
  week_start TEXT NOT NULL, rank INT NOT NULL,
  kind TEXT NOT NULL,                  -- lease | gap | area | foreign | trend
  params TEXT NOT NULL,                -- JSON số điền vào câu mk2.ins.*
  PRIMARY KEY (week_start, rank)
);
```

Câu chữ không nằm trong DB: app và bot ghép câu đã duyệt (`mk2.*`) với `params`.

### 2.4 Thẻ «Nên làm»: tính khi mở, không tính sẵn

- Thẻ là hàm thuần `cards(listings, market) → [thẻ]`: đầu vào là căn đang chào của môi giới (DB env) và các bảng
  `price_lookup`, `topic_trend`, `market_week`. Một môi giới vài chục căn, mỗi căn vài lần tra theo khoá chính:
  mili-giây. **[chưa kiểm]** đo thời gian trên DB staging trước khi chốt.
- Gọi ở hai chỗ: khi mở tab (API) và khi dựng tin bot sáng / Thứ Hai. Cùng một hàm nên câu bot và màn app ra cùng số,
  trừ khi môi giới sửa căn giữa hai lúc — khi đó màn app đúng hơn (dùng giá mới). Không tính sẵn vì thẻ giá sai ngay
  khi môi giới sửa giá; tính sẵn thì phải có đường làm mới, thêm một chỗ lệch.
- Luật sinh thẻ theo `cau.md` «Luật sinh thẻ»: thẻ giá chỉ khi ≥ 30 khách có ngân sách cùng loại; thẻ mốc giá chỉ
  khi lùi ≤ 0,5 tr mà khách đủ ngân sách tăng ≥ 5 điểm; thẻ xu hướng chỉ khi |z| ≥ 2; dưới 10 bài khách ghi «ít số» và
  không đề nghị sửa giá; 0 thẻ thì tin sáng không có khối thị trường. Gói Miễn phí: chỉ thẻ số 1.
- Bảng duy nhất thêm vào DB env: nhật ký thẻ đã hiện, để sau này đo «làm theo có cho thuê nhanh hơn không»
  (`cau.md` mục 5 ghi đây là điều chưa ai kiểm):

```sql
CREATE TABLE market_card_log (
  broker_id INTEGER NOT NULL, data_day TEXT NOT NULL, kind TEXT NOT NULL,
  listing_id TEXT NOT NULL DEFAULT '', channel TEXT NOT NULL,   -- 'bot' | 'app'
  shown_at INTEGER NOT NULL, opened_at INTEGER,                 -- bấm nút của thẻ
  PRIMARY KEY (broker_id, data_day, kind, listing_id, channel)
);
```

---

## 3. Cửa sổ dữ liệu

| Phần | Cửa sổ | Ghi chú |
|---|---|---|
| Giá chào (Tra giá, thẻ) | 30 ngày D−29..D | căn hộ, condo, studio; 1–100 tr; `dup_of IS NULL`, `kind='rent'` — đúng `supply_grid()` của `data.py` |
| Giá chào tuần | thứ Hai..Chủ nhật | chép 35 ngày để đủ tuần này + tuần trước |
| Ngân sách khách, «khách cùng loại» | từ 11/10/2026 10:11:30 tới D, tăng dần | 287 bài pulse cũ (11–18/10) + bài hệ quét hiện tại từ 30/10 16:49:36 |
| Khách theo ngày / tuần | ngày D, tuần vừa xong, tuần trước | tuần không bao giờ vắt qua lỗ 18–30/10 |

- **[đã xác minh, đọc code]** `data.py` đặt tên khoá `..._30d` (`demand_30d`, `budget_share_30d`) nhưng thật ra tính
  trên **mọi bài từ 30/10 (+ pulse)**, không cắt 30 ngày (hàm `actions`). Thiết kế này giữ đúng như câu chân trang đã
  viết («từ 11/10») và đổi tên khoá thành `since_start` để khỏi hiểu nhầm. Khi chuỗi dài ra, có cần cắt (ví dụ 90 ngày
  gần nhất) hay không: câu hỏi 6.4.
- **287 bài pulse cũ — nhập một lần.** Chạy trên Windows từ `pulse_copy_20261018.db` (đường dẫn trong `cau.md` mục 5),
  cùng bộ lọc và bộ đọc, ra tệp dẫn xuất `pulse_demand_2026-10.json` chỉ có đúng các cột của `demand_post`
  (không chữ bài). Unit nạp tệp này vào mỗi lượt dựng (vì `market.db` dựng mới hoàn toàn). Đặt tệp ở
  `/var/lib/truenest/<env>/market/seed/` hay commit vào repo: câu hỏi 6.5.
- **Bỏ trùng.**
  - Khách: khoá = 140 ký tự đầu đã gập dấu, chỉ giữ chữ-số (`text_key` của `measure.py`), chung cho cả pulse và hệ
    quét; giữ **giờ đăng sớm nhất** (khớp cách `load_demand` sắp theo giờ rồi giữ bản đầu). Vì dựng lại toàn bộ mỗi
    đêm, bài cuộn ngược tới muộn vẫn được xếp đúng.
  - Tin cho thuê: dùng `dup_of` của Radar. **[thiếu bằng chứng]** (`cau.md` mục 5): một căn đăng lại nhiều ngày có bị
    đếm nhiều lần không — chưa ai đo; «tin» là số bài, chưa phải số căn.
- **Lỗ 18–30/10.** Ghi vào `meta.demand_gap`; câu chân trang `mk2.lk.foot` đã nói «thiếu 18–30/10». Không tuần nào
  vắt qua lỗ (tuần đầu tiên dùng được là 02/11). **[thiếu bằng chứng]** dữ liệu hệ pulse cũ 18–30/10 có thể còn trên
  VPS: nếu phiên Radar tìm được, nhập một lần như 287 bài kia, cùng kiểm lệch bộ phân loại (`cau.md` mục 5: hai hệ phân
  loại «tìm thuê» khác nhau ở bước đầu, **[chưa kiểm]** độ lệch).
- **Ranh giới ngày** theo giờ VN: khách theo giờ đăng (`creation_time`), tin theo `first_seen_date` của Radar
  (**[thiếu bằng chứng]** là ngày VN; `parsed_at` mang `+07:00`). Vì dựng lại mỗi đêm, số của các ngày cũ có thể nhích
  nhẹ khi Radar gom thêm bài cuộn ngược; số «hôm qua» chốt theo lượt 03:30.
- Bộ đọc hiện nằm trong `docs/research/renter-questions-2026-12-10/` (`measure.py`, `rules.py`): phải chuyển vào một
  module chính thức (ví dụ `db/market/`) trước khi unit dùng; mã nghiên cứu không chạy trên VPS.

---

## 4. Khi hỏng

### 4.1 Radar không chạy hoặc số cũ

Lượt dựng kiểm ba điều trước khi đặt `market.db` mới:
1. Lượt quét Radar cuối (`max(runs.finished_at)`) muộn hơn **23:00 ngày D**.
2. Số tin cho thuê ngày D ≥ 50% trung vị 7 ngày trước (ngày thường 1.728–2.787 tin, **[đã xác minh]** 15–28/11).
3. Số bài khách ngày D ≥ 15 (thường 44–74/ngày, **[đã xác minh]** từ 16/11).

- Trượt 1 hoặc 2: **không đặt tệp mới**, giữ `market.db` cũ, thoát mã 3 → `OnFailure` báo bot ops (một tin mỗi đêm,
  câu cần duyệt nguyên văn, câu hỏi 6.6). App thấy `meta.data_day` < hôm qua → màn **«Số hôm qua chưa về»**
  (`mk2.st.empty`, ảnh 12) cho tab Nên làm; tab Thị trường và Số liệu vẫn hiện bản tuần đã có, có dòng ngày cập nhật.
  Tin bot sáng: không có khối thị trường (giống luật «0 việc thì không có khối»).
- Trượt riêng 3: vẫn đặt tệp mới, `meta.status='thieu_cau'`; thẻ dựa vào số khách ngày D không sinh; báo ops mức nhẹ.
- Lượt bù 05:00 và 06:30 chạy lại; sau 06:30 vẫn trượt thì không thử nữa tới đêm sau.

### 4.2 Lỗi khác

- Mở Radar báo bận/thử lại: thử 5 lần cách 2 giây trong cùng lượt; hết thì thoát mã 4, lượt bù xử lý.
- `integrity_check` của `market.new.db` khác `ok` hoặc số dòng bằng 0: xoá tệp mới, giữ tệp cũ, thoát mã 5.

### 4.3 Chạy lại an toàn

- Mỗi lượt dựng **toàn bộ** từ Radar + tệp pulse, không có trạng thái cộng dồn, không có mốc «đã đọc tới đâu»: chạy
  lại bao nhiêu lần cũng ra cùng tệp với cùng dữ liệu Radar.
- Đầu lượt: nếu `market.db` đã có `data_day` = hôm qua và `status='ok'` thì thoát 0 ngay (lượt bù không làm lại việc
  đã xong). Chạy tay `--force` để dựng lại.
- Khoá tệp `flock` trên `market/.lock` để hai lượt không chồng nhau.

### 4.4 Trần

`TimeoutStartSec=900`, `MemoryMax=400M`, `CPUQuota=50%`, `Nice=10`, `IOSchedulingClass=idle`, `Slice=truenest-<env>.slice`.
Ước: chép ~85.000 dòng tin + ~2.000 bài khách, chạy bộ đọc trên ~2.000 bài: dưới 2 phút, dưới 200 MB **[chưa kiểm]**.
Script tự ghi `read_seconds` mỗi DB, `peak_rss`, tổng giây vào `market/logs/market.log` và vào `meta`.

---

## 5. Cổng kiểm

### 5.1 Test trên Windows (DB Radar mẫu nhỏ, test tự dựng)

Bộ dựng DB mẫu trong test: `sweep.db` + `supply.db` đúng tên bảng và cột như Radar, ở chế độ WAL, vài trăm dòng có số
tính tay được, và **một kết nối ghi giữ mở** trong lúc chạy (giống Radar thật). Mỗi test < 30 giây.
1. Số đúng: trung vị, p25/p75, % khách đủ ngân sách ở từng mức, số tin tuần/ngày, % chủ đề — so với số tính tay;
   thêm một test so với `data.py` trên cùng DB mẫu.
2. Bỏ trùng: hai bài khác giờ cùng khoá chữ → một dòng, giữ giờ sớm; bài pulse trùng bài hệ quét → một dòng.
3. Lỗ 18–30/10 không làm tuần nào vắt qua; `meta.demand_gap` có giá trị.
4. Tươi: lượt quét cuối cũ → thoát mã 3, `market.db` cũ không đổi (so băm); tin ngày D quá ít → như trên;
   khách ít → tệp mới với `thieu_cau`.
5. Chạy lại: hai lượt liên tiếp trên cùng dữ liệu ra cùng băm nội dung bảng; lượt bù khi đã xong thoát 0 không dựng.
6. Đặt nguyên tử: một kết nối đang mở tệp cũ vẫn đọc được sau khi tệp mới đặt vào.
7. Riêng tư: lược đồ `market.db` không có cột chữ bài; quét mọi giá trị chuỗi không có dãy ≥ 9 chữ số, không có `http`.
8. Chỉ đọc: kết nối Radar mở bằng `mode=ro` + `query_only` (thử lệnh ghi phải lỗi); băm tệp DB mẫu trước/sau bằng nhau.
   Phần «-shm chỉ đọc» không thử được trên Windows (Windows làm shm khác Linux): đánh dấu bỏ qua trên Windows, chạy ở 5.2.
9. Thẻ: hàm `cards()` với căn mẫu — đủ các ngưỡng 30 khách, 0,5 tr/5 điểm, |z| ≥ 2, < 10 bài, 0 thẻ, gói Miễn phí.
10. Cỡ: DB mẫu tổng hợp 800.000 dòng tin → lượt dựng dưới 120 giây, RSS dưới 300 MB (chạy đêm nếu > 30 giây).

### 5.2 Trên staging, trước khi bật timer

1. Kiểm môi trường: `sqlite3.sqlite_version` của venv ≥ 3.22; tại 03:30 có hay không `-wal`/`-shm` của hai DB Radar;
   chạy tay một lượt dưới `systemd-run` với đúng sandbox của unit, xác nhận mở được ở cả hai ca.
2. Một lượt dưới `strace -f -e trace=openat,write,pwrite64,ftruncate,unlink,rename`: lọc theo đường dẫn Radar —
   chỉ mở chỉ đọc, mở ghi `-shm` (nếu có) trả lỗi hệ tệp chỉ đọc, không có lệnh ghi nào.
3. `stat` inode + giờ sửa bốn tệp Radar trước/sau, lượt chạy lúc Radar im: không đổi.
4. Radar chậm: so `runs` như mục 1.6, một lượt 03:30 và một lượt thử 10:00; cổng ≤ 10%, giữ giao dịch đọc ≤ 30 giây.
5. Số: so `market.db` staging của một ngày với `data.py` chạy trên bản chép mới của cùng ngày (phiên Radar chép giúp):
   các số trên thẻ mẫu khớp tới 0,1.
6. Ba đêm liền: lượt 03:30 xong trước 04:00; tắt Radar giả lập không làm được nên thử tươi bằng `--radar-dir` trỏ
   tới bản chép cũ → phải ra màn «Số hôm qua chưa về» và tin ops.

---

## 6. Câu hỏi còn mở cho chủ dự án

1. **Quyền đọc Radar.** Cần phiên Radar: cho biết thư mục DB, chủ tệp, bản SQLite; cấp ACL đọc cho user `tnradar`
   (tệp + mặc định thư mục). Đây là thay đổi phía Radar — Khanh đồng ý để hỏi phiên Radar không?
2. **Phương án B nếu đọc chỉ-đọc vấp** (cổng 5.2 bước 1): Radar tự xuất mỗi đêm một bản chụp nhỏ (chỉ các cột ở
   mục 1.4, 35 ngày tin + bài cầu) vào `/var/lib/radar-export/market/` bằng `VACUUM INTO`/API backup của chính Radar,
   giống tệp số đếm hiện có; TrueNest mở bản chụp với `immutable=1`. An toàn nhất cho Radar nhưng là việc của phiên
   Radar. Chọn A (TrueNest đọc chỉ-đọc) trước, B khi A trượt — hay đi thẳng B?
3. **Chữ bài khách đi qua TrueNest.** Hợp đồng số đếm 29/11 ghi «không có nội dung bài nào đi vào TrueNest». Bản tin
   cần chạy bộ đọc của TrueNest trên chữ bài: thiết kế giữ chữ **chỉ trong bộ nhớ** của unit `tnradar`, không ghi đĩa,
   không log. Khanh chấp nhận, hay muốn Radar tự chạy bộ đọc và chỉ xuất số (phải chép bộ đọc sang Radar)?
4. **Cửa sổ ngân sách khách**: giữ «từ 11/10» tăng mãi, hay cắt 90 ngày gần nhất khi đủ dài (giá mùa khác nhau)?
5. **287 bài pulse**: tệp dẫn xuất (không chữ bài) commit vào repo hay chỉ chép lên VPS? Và nhờ phiên Radar tìm dữ
   liệu pulse 18–30/10 trên VPS để lấp lỗ?
6. **Câu báo ops** khi số chưa về / số khách ít: cần câu duyệt nguyên văn.
7. **Thẻ tính khi mở**: chấp nhận tin bot sáng nói «2 việc» mà app hiện 3 nếu môi giới vừa sửa căn?
8. **Staging và prod mỗi bên đọc Radar một lần mỗi đêm** (cách 15 phút), đổi lấy việc hai env không phụ thuộc nhau —
   được không, hay một lượt đọc chung rồi chép cho hai env?
