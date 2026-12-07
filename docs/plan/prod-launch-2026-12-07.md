# Kế hoạch đưa TrueNest lên bản chính thức (prod) — 07/12/2026

Viết bởi phiên prod-plan, chỉ đo và viết, không deploy, không ghi DB, không sửa code.
Đo lúc **13:08 thứ Hai 07/12/2026 giờ Việt Nam** (VPS in `+07`; máy Windows lúc đó 23:08 Chủ nhật 06/12 giờ Calgary).
Main = staging = `e3955e4b`.

Ba nhãn dùng suốt tài liệu: **[đã xác minh]** = đo trên VPS/máy hoặc đọc code · **[thiếu bằng chứng]** = có dấu hiệu nhưng
chưa đọc hết đường chạy · **[chưa kiểm]** = chưa ai đo.

Hai quyết định Khanh chốt trong phiên này (popup 07/12):
- **Chép DB staging sang prod lúc cắt** — môi giới thử không phải gửi lại tin. Quyết này THAY ý «DB prod mới trống» ngày 05/12.
- **Cắt sau khi đạt cổng thoát pilot** — không cắt giữa đợt thử.

---

## 1. Hiện trạng prod và staging (đo 07/12 13:08 giờ VN)

| Mục | Staging | Prod | Nhãn |
|---|---|---|---|
| Dịch vụ | web, bot, bot khách, embed, cầu Zalo, cầu WA, hầm tên miền: đều chạy | web/bot/bot khách/hầm/Zalo/WA `@prod`: đều **tắt, chưa enable** | đã xác minh |
| Bản code | `current/staging → e3955e4b` | **chưa có `current/prod`** (chưa chạy `deploy-prod.ps1` lần nào) | đã xác minh |
| Tệp env | `staging.env` đủ khoá: 2 token bot, token ops, WA 4 khoá, Maps, AI | `prod.env` có (640 root:truenest), `WEBAPP_URL=https://app.truenest.vn`, `WEBAPP_DEV=0`, `WEBAPP_TRUSTED_PROXIES=127.0.0.1`, AI + Maps có giá trị. **Thiếu:** `TELEGRAM_BOT_TOKEN` (trống), `RENTER_BOT_TOKEN` (trống), `OPS_BOT_TOKEN` (không có dòng), `BOT_USERNAME` (không có dòng), 4 khoá WA (trống) | đã xác minh (chỉ in tên khoá + có/trống, không in giá trị) |
| Khoá AI prod | — | có giá trị; **chưa thử gọi** (`set-ai-key.ps1 -Target prod` có bước gọi `/v1/models`) | thiếu bằng chứng |
| DB | `broker_bot.db` 1,97 MB; 2 môi giới (2 tài khoản Kevin), `pilot_mode` bật (round 1) | thư mục `/var/lib/truenest/prod/` có, **chưa có DB** | đã xác minh |
| Tên miền | `staging.truenest.vn` → 200 | `app.truenest.vn` → **không trả lời** (curl mã 000); chưa có tệp token hầm prod trong `/etc/truenest/` | đã xác minh |
| Bot Telegram prod | `@truenest_assistant_stagingbot`, `@truenest_sale_stagingbot` | dùng lại token 2 bot Windows (quyết 05/12). **Bot Windows vẫn đang chạy** (bot.py, renter_bot.py, server.py, khởi động 06/12 23:01 giờ Calgary); task `TrueNest-run` = Ready | đã xác minh |
| Sao lưu ngoài máy (R2) | **ĐÃ BẬT 07/12 14:02 giờ VN** (sau lúc đo 13:08): bucket riêng `truenest-backup`, khoá chỉ đọc/ghi bucket này + chỉ IP VPS; bản đầu `truenest-staging-20261207-140235` (87.520 byte mã hoá, 435 dòng) + 18 ảnh; khôi phục thử ĐẠT; timer sao lưu mỗi đêm (~03:30) + khôi phục thử mỗi tháng đã bật. Bản sao `backup.key` ở máy Khanh | prod: chưa (bật lúc cắt, P1 phần prod) | đã xác minh |
| Sao lưu trong máy | 79 tệp trong `staging/backups` (127 MB): bản trước migrate mỗi lần deploy (giữ 10, gần nhất 07/12 13:05), `pre-pilot-20261206-233757`, bản «daily» do bot tự chạy 03:00 giờ VN mỗi ngày (giữ 14, gần nhất `daily-20261207-030000`). Cùng nằm trên một đĩa VPS | — | đã xác minh (sửa 07/12: bản đầu ghi nhầm «daily dừng từ 28/11» do đọc lệnh `ls -t` lẫn tệp `-shm`) |
| Giám sát / bot ops | `truenest-ops` chạy từ `current/staging`; timer `ops-act`, `ops-report`, `alert-check`, `khoreview` `@staging` bật; `OPS_HOST_ENV=staging` | timer `@prod` chưa có; `cutover-prod.sh` (đã có trong repo) chuyển 5 chỗ + bật timer prod | đã xác minh |
| Nhật ký pilot | `pilot_errors`: 3 dòng, cả 3 `NetworkError` từ bot lúc 08:13 VN 07/12; `bot_reply_log`: 34 câu, 2 MG | — | đã xác minh |
| Chi phí AI | `ai_calls`: 1 lời gọi, 0,001 USD (DB vừa dọn 06/12, chưa có số thật); trần đặt 5 USD MG mới / 10 USD hệ thống mỗi ngày | chưa có DB | đã xác minh; chi phí/ngày khi có MG thật: **chưa kiểm** |
| Tài nguyên VPS | RAM 7,9 GB, dùng 2,36 GB, còn khả dụng 5,5 GB; **không có swap**; đĩa 21/77 GB (27%); load 0,83–1,40 trên 4 nhân; slice truenest ~0,85 GB, slice staging ~0,81 GB | prod sẽ thêm ~0,8 GB nếu giống staging → còn ~4,7 GB | đã xác minh (prod là ước lượng từ staging) |
| Tường lửa | ufw bật, chỉ 22/80/443 | — | đã xác minh; chặn truy cập IP gốc ngoài Cloudflare (Khanh làm tay): chưa kiểm |

**Ba điều nổi lên từ phép đo:**
1. **Staging đang nhận môi giới thật mà không có sao lưu ngoài máy.** VPS không có Auto Backup (đo 12/11). Hỏng đĩa = mất dữ liệu đợt thử, mà đợt thử sẽ được chép sang prod. Việc này nên làm **trước khi mời đợt 2**, không chờ prod.
2. **Bot Windows còn chạy bằng chính 2 token sẽ dùng cho prod.** Hai tiến trình cùng token không chạy song song được, nên tắt Windows là một bước của ngày cắt, không làm trước.
3. **Chép DB giữa hai bot khác nhau có hai bẫy** (mục 4): ảnh lưu bằng `file_id` của Telegram gắn với từng bot; và bot prod không được nhắn người chưa bấm Start với nó — mã hiện coi lỗi `Forbidden` là lỗi vĩnh viễn (`db/notify.py:275`).

---

## 2. Cổng vào prod

Ai làm: **Codex** (code theo đặc tả) · **Agent** (Sonnet đo/kiểm, Opus viết test chấp nhận) · **Khanh** (việc tay) · **Luật sư**.

### 2a. Phải xong trước ngày cắt

| # | Việc | Cách kiểm máy chạy được | Ai |
|---|---|---|---|
| P1 | Sao lưu R2 chạy thật cho **staging ngay** (rồi prod lúc cắt) | `r2.env`, `backup.key` có; cất 1 bản `backup.key` ngoài VPS; `systemctl enable --now truenest-backup.timer truenest-restore-test.timer`; sáng hôm sau `cat /var/lib/truenest/staging/logs/backup_r2.last_ok` có ngày hôm nay; `restore_r2.sh staging --latest` ghi `restore_r2.last_ok` | Khanh cấp khoá R2 (`set-r2-keys.ps1`) · Agent kiểm |
| P2 | Script chép DB staging → prod (`deploy/vps/promote_staging_db.sh`, chưa có) | Chạy trên bản sao vào thư mục thử: integrity_check ok, số dòng từng bảng khớp nguồn, migrate chạy; in số căn có ảnh tự lưu và số căn chỉ có `file_id` | Codex viết · Opus viết test chấp nhận |
| P3 | Ảnh sau khi đổi bot | Diễn tập: bot prod (hoặc bot thử thứ ba) gửi lại ảnh của 5 căn lấy từ DB chép; mini app + `/s/` hiện ảnh. Ảnh chỉ còn `file_id` mà bot mới không gửi được → script phải tải về từ bot cũ trước khi tắt staging | Agent đo · Codex sửa nếu hỏng |
| P4 | Bot prod nhắn MG/khách chưa bấm Start | Đọc đường `Forbidden` ở `db/notify.py` và OUTBOXDROP: lỗi này có đánh dấu «MG chặn bot» và ngừng gửi vĩnh viễn không. Nếu có → thêm trạng thái «chưa Start bot mới», tự gỡ khi MG bấm Start. Test: MG chưa Start → tin giữ lại, Start → tin đi | Agent đo (thiếu bằng chứng hiện tại) · Codex sửa |
| P5 | Link `/s/` và Menu cũ trỏ `staging.truenest.vn` | Sau cắt, `staging.truenest.vn/s/<token>` chuyển sang `app.truenest.vn/s/<token>` (redirect 301) trong ít nhất 90 ngày; kiểm bằng `curl -I` 3 token thật | Codex · Khanh sửa route hầm nếu cần |
| P6 | Hạ tầng prod | `cutover-prod.sh --dry-run` báo «du dieu kien --apply»; `curl https://app.truenest.vn/api/health` = 200 sau khi enable web@prod; `set-ai-key.ps1 -Target prod` in `http=200` | Khanh: hầm prod + token (`set-tunnel-token.ps1`, `set-bot-tokens.ps1`, dán `OPS_BOT_TOKEN`) |
| P7 | Ưu đãi đã hứa công khai: Premium 3 tháng + «Môi giới sáng lập» ưu tiên trên Premium | Hiện **0 dòng code** (`grep founder/sang_lap`: 0). Phải có cờ MG đợt đầu + cấp Premium + thứ tự ưu tiên trong `db/lead_priority.py`; test: MG sáng lập nhận báo trước MG Premium | Opus test · Codex. Cần trước ngày **chính thức thu phí**, không chặn ngày cắt nếu prod vẫn `PILOT_MODE` |
| P8 | Cổng đồng ý khách thuê (RENTERCONSENT, đặc tả 07/12) | Đặc tả đo: bot khách ghi nháp + gửi AI trước mọi đồng ý; Điều khoản ghi «Ember chưa mở» trái với RENTERGATE. Test chấp nhận theo đặc tả xanh + Khanh duyệt câu chữ nguyên văn | Opus test · Codex · Khanh duyệt câu |
| P9 | Bill chuyển khoản không qua AI (quyết Q1 04/12) | `account/bill_vision.py` **vẫn gọi Anthropic** (đã xác minh dòng 22, 62). Đổi: ảnh bill chỉ tới admin qua bot ops; test: không có lời gọi `api.anthropic.com` trên đường bill | Codex. Bắt buộc trước khi **thu tiền thật** |
| P10 | Lỗi nhỏ đã biết: phiếu báo lỗi ghi version «unknown», form «Mã môi giới —», dòng phí lệch thẻ | Mỗi lỗi 1 test đỏ→xanh + ảnh 390px | Codex |
| P11 | Tầng test | Tầng nhanh 57 tệp xanh + `pytest tests --ignore=tests/acceptance -n 4` xanh trên commit cắt; bộ đêm gần nhất không có đỏ mới so với bộ trước | Máy (bộ đêm) · Agent đọc tóm tắt |
| P12 | Phục hồi khi VPS chết, phương án A (Khanh chọn 07/12): sao lưu `/etc/truenest` mã hoá lên R2, DB mỗi giờ, `RESTORE.md` + `rebuild_host.sh`, diễn tập 1 lần trên VPS thuê theo giờ | Diễn tập ra số phút thật; `restore_r2` đạt trên máy mới; xem `vps-down-recovery-2026-12-07.md` | Codex · Khanh duyệt thuê VPS thử |
| P12 trạng thái 07/12 16:00 VN | **Staging đã bật** (main `f091b0ab`): DB mỗi giờ phút 17 qua tệp tạm `truenest-backup-hourly.service.d/staging.conf` (nguồn `deploy/vps/r2-staging-backup-hourly.conf`); chạy tay lần đầu 16:00:44 đạt, `staging/db-hourly/` 1 bản, `staging/db/` 2 bản; gói bí mật `host/etc-truenest-20261207-160047` 10 tệp, không có `backup.key`, giải mã thử được [đã xác minh] | Lúc cắt prod (bước 8): xoá **cả hai** thư mục `truenest-backup.service.d` và `truenest-backup-hourly.service.d` + daemon-reload để unit về prod | Agent kiểm |
| P13 | Thư mục ops bị sandbox che trên prod (điều phối báo 07/12): TGFIX 2b (main `aa4a8792`) cho unit web/bot/renter/wa `TemporaryFileSystem=/var/lib/truenest:ro` + `BindReadOnlyPaths` thư mục alerts + `OPS_TOPICS_FILE` — đã sửa cho staging; `prod.env` có `OPS_ALERT_DIR` [đã xác minh có khoá], prod chưa kiểm tiến trình có thấy/ghi được thư mục đó không | Sau khi dựng mỗi dịch vụ prod: `nsenter -t $(systemctl show -p MainPID --value <unit>) -m ls -la <OPS_ALERT_DIR>` thấy thư mục; ghi được tệp đánh dấu (không có lỗi ghi trong log 10 phút đầu); sửa drop-in/env nếu thiếu | Agent đo lúc diễn tập T−3 · Codex sửa nếu cần |

### 2b. Nên xong (không chặn cắt, chặn «mở rộng»)

| Việc | Cách kiểm | Ai |
|---|---|---|
| OFFERBAL (khách thấy 10 căn, gộp cùng căn, tự mở thêm MG sau 2 giờ) | Test theo đặc tả `offer-balance-dac-ta-07-12.md` xanh | Codex |
| Co giãn UI (nhánh `claude/ui-wide-0707-f07f67`, hơn main 2 commit) | Ảnh 390/768/1024px, cổng hex/`fetch(` của CLAUDE.md | Agent chụp · Khanh duyệt |
| Câu `dk.017` của Điều khoản | Khanh duyệt nguyên văn | Khanh |
| Chặn IP gốc VPS ngoài dải Cloudflare | `curl --resolve app.truenest.vn:443:103.82.26.218` từ ngoài trả lỗi; Radar không đổi | Khanh tay (đã nhận) |
| Swap 2 GB | `free -m` có Swap | Khanh duyệt lệnh ghi VPS |

### 2c. Để sau prod
Căn tài trợ trả credit (nhánh `claude/sponsored-credit-research-195b01`, hơn main 10 commit; sau OFFERBAL + cổng đồng ý khách, sau công tắc PAYSAFE và pháp nhân); cầu WA prod (cổng 18090 cứng cho mọi env — bật prod sẽ đụng staging); KHOREVIEW `@prod`; dịch bot MG sang tiếng Anh; nhãn hiệu (đăng ký nhãn «TrueNest» — việc pháp lý, không chặn kỹ thuật).

---

## 3. Tiêu chí thoát pilot (đề xuất — chưa có số thật để hiệu chỉnh)

Căn cứ hiện có: staging chưa có ngày nào có MG thật (DB dọn 06/12); trần AI đặt 5/10 USD/ngày; ước tính trước đây ~14 ₫/căn cho AI.
Mọi ngưỡng dưới đây là **đề xuất đặt trước** để không nới sau; đo xong đợt 1 (3 ngày) thì xem lại một lần, ghi lý do nếu đổi.

| Tiêu chí | Ngưỡng đề xuất | Đo bằng |
|---|---|---|
| Số MG | ≥ 10 MG «hoạt động» = gửi ≥ 3 tin hoặc lưu ≥ 1 căn trong 7 ngày | `intake_events` theo `broker_id` |
| Số ngày | Đợt 2 chạy ≥ 7 ngày liên tiếp, 3 ngày cuối không deploy sửa lỗi CHẶN | lịch sử `current/staging` |
| Lỗi hệ thống | `pilot_errors` nguồn `bot`/`webapp`/`outbox` không kể `NetworkError`: trung bình ≤ 1 dòng/MG hoạt động/ngày, và 0 lỗi lặp cùng `kind` ≥ 3 MG khác nhau chưa có bản sửa | `pilot_errors` |
| Lỗi AI | `pilot_errors` nguồn `ai` ≤ 2% số lời gọi `ai_calls` | hai bảng |
| Không im lặng | 100% tin MG trong `intake_events` có câu trả lời trong `bot_reply_log` ≤ 30 giây (luật «không bao giờ im lặng» 01/12) | ghép hai bảng theo MG + thời điểm |
| Chi phí AI | Trung bình 3 ngày cuối ≤ 50% trần hệ thống (≤ 5 USD/ngày), không ngày nào chạm trần | `SUM(cost_usd)` theo `vn_day` |
| Sao lưu | ≥ 7 bản R2 liên tiếp + 1 lần khôi phục thử đạt | `backup_r2.last_ok`, `restore_r2.last_ok` |

Cần một script chỉ đọc in bảng này mỗi sáng (`scripts/pilot_exit_report.py`, chưa có) — **Codex**, tránh agent đếm tay lặp lại.

---

## 4. Trình tự cắt chuyển

Giờ đề xuất: **06:30 giờ Việt Nam** (MG ít gửi tin; Calgary 16:30 hôm trước). Mỗi bước có điểm dừng; hỏng thì lùi theo cột phải.

| Bước | Làm | Kiểm đạt | Lùi |
|---|---|---|---|
| T−3 ngày | Diễn tập P2+P3 trên bản sao; `deploy-prod.ps1 <hash>` (chưa enable gì: chỉ tạo `current/prod`, migrate DB trống) | script in số khớp; `cutover-prod.sh --dry-run` chỉ thiếu điều kiện «web@prod đang chạy» | không ảnh hưởng ai |
| T−1 ngày | Staging + bot Windows gửi trước tin báo MG: tên bot mới + nút mở (câu Khanh duyệt) | — | — |
| 0. | Đóng băng: không merge/deploy staging từ T−1 | `readlink current/staging` = hash cắt | — |
| 1. | Tắt bot Windows: tệp `.bot_stop`, rồi **tắt task `TrueNest-run`** (để máy khởi động lại không bật lại) | không còn `pythonw` bot.py/renter_bot.py/server.py | `.\run-bots.ps1` |
| 2. | Dừng bot + web + cầu staging (tắt êm) | `systemctl is-active` = inactive | `systemctl start ...@staging` |
| 3. | Sao lưu cuối staging lên R2 + bản trong máy | `backup_r2.last_ok` mới | — |
| 4. | `promote_staging_db.sh` chép DB + photos sang `/var/lib/truenest/prod/` | integrity ok, số dòng khớp | xoá DB prod, bật lại staging |
| 5. | `deploy-prod.ps1 <hash cắt>` (migrate DB vừa chép) | in 4 unit, không lỗi | như bước 4 |
| 6. | `systemctl enable --now truenest-tunnel-named-prod truenest-web@prod` | `https://app.truenest.vn/api/health` = 200 | `disable --now` |
| 7. | `enable --now truenest-bot@prod truenest-renter@prod truenest-embed@prod` | bot ops không báo lỗi 5 phút; `getMe` đúng tên bot prod | `disable --now`, quay bước 2 |
| 8. | `cutover-prod.sh --apply` (bot ops, cảnh báo, sao lưu, dọn rác sang prod; bật timer prod) | script in «XONG» | `cutover-prod.sh --rollback` |
| 9. | Kiểm `pilot_mode` bật, công tắc phí tắt, mã nhóm GROUPGATE còn (đi theo DB chép); BotFather nút Menu 2 bot prod → `app.truenest.vn` | đọc bảng cài đặt; mở Menu trên điện thoại | — |
| 10. | Khanh gửi thử 1 bài + mở 1 `/s/` cũ trên điện thoại thật; 1 MG pilot bấm Start bot mới, tin giữ lại tới được | có thẻ nháp, ảnh hiện, link cũ chuyển đúng | — |
| 11. | Staging: bật lại với **DB riêng mới** cho thử nghiệm sau này (không để 2 nơi giữ dữ liệu thật) | staging health 200, 0 MG thật | — |
| 12. | Sửa CLAUDE.md: bỏ bước `run-bots.ps1` sau mỗi commit; quy trình prod = `deploy-prod.ps1` sau khi Khanh duyệt trên staging | — | — |

**Lùi toàn bộ về staging** (trong 24 giờ đầu): bước 7→2 ngược lại (`disable --now *@prod`, `cutover-prod.sh --rollback`, `start *@staging`).
DB staging còn nguyên ở bước 3, nhưng **dữ liệu MG nhập trên prod sau giờ cắt sẽ không có ở staging** — muốn giữ phải chép ngược bằng cùng script. Lùi mã không lùi schema: dùng bản `pre-migrate` trong `prod/backups`.
Lùi về Windows không còn là đường chính: DB Windows là dữ liệu thử, MG pilot không có ở đó.

---

## 5. Pháp lý tối thiểu

| | Trước khi mở prod miễn phí (PILOT_MODE, phí tắt) | Trước khi thu tiền thật (phí 30%, Premium, credit tài trợ) |
|---|---|---|
| Danh tính bên kiểm soát dữ liệu | Quyết 04/12: không đăng chính sách lên prod khi chưa có danh tính → cần **pháp nhân** (đang làm) hoặc ghi rõ cá nhân chịu trách nhiệm. Nếu chưa có: giữ nhãn «thử nghiệm» như staging | **Bắt buộc pháp nhân** + tài khoản ngân hàng đứng tên pháp nhân (`PAYMENT_BANK` hiện trống) |
| Đồng ý dữ liệu | Cổng MG đã có (`CONSENT_GATE_ENABLED`); cổng khách thuê (P8) | như trái |
| Dữ liệu nhạy cảm | — | Bill không qua AI (P9) |
| Lưu giữ / xoá | Có xoá câu bot trả sau 30 ngày (`db/reply_log.py`); **chưa thấy** job báo trước rồi xoá tài khoản không hoạt động 24 tháng, chưa có công cụ xoá dữ liệu một MG (chưa kiểm hết, grep không ra) | Lưu giao dịch 5 năm (luật sư chốt) |
| 8 câu luật sư (04/12) | Không chặn nếu không thu tiền | **Chặn**: TrueNest là sàn TMĐT trung gian hay môi giới BĐS (vì phí 30%); hoá đơn điện tử; bán Premium/credit trong bot Telegram (rủi ro điều 3.1.3(g) của Telegram + NĐ 52/2024 đã nêu ở nghiên cứu credit) |
| Ưu đãi đã hứa | Ghi trong Điều khoản đúng câu U2/U3 | Cờ «Môi giới sáng lập» + Premium 3 tháng có code (P7) trước ngày tắt PILOT_MODE |
| Nhãn hiệu | Không chặn | Nên nộp đơn trước khi quảng bá rộng |

---

## 6. Mốc thời gian đề xuất (giờ Việt Nam)

| Ngày | Việc |
|---|---|
| T2 07/12 | Mời đợt 1 (5 MG) trên staging. **Khanh cấp khoá R2 → bật sao lưu staging (P1)** |
| T3 08/12 – T4 09/12 | Đo đợt 1 bằng bảng mục 3; Codex: P2, P4, P10, script báo cáo pilot |
| T4 09/12 tối | Mời đợt 2 (10–15 MG) nếu 48 giờ đợt 1 không có lỗi CHẶN và sao lưu R2 đã chạy ≥ 1 đêm |
| 09/12 – 15/12 | Codex: P3, P5, P7, P8, P9 nối tiếp theo tệp; Khanh: hầm + token prod (P6), duyệt câu tin báo đổi bot, dk.017 |
| T3 15/12 | Diễn tập chép DB + `deploy-prod.ps1` không enable (T−3 nếu cắt thứ Sáu) |
| T5 17/12 | Chấm cổng thoát pilot trên 7 ngày đợt 2 (09–16/12) |
| **T6 18/12 06:30** | Cắt chuyển nếu đạt; không đạt thì lùi 3–4 ngày, không nới ngưỡng |
| Sau pháp nhân + luật sư | Tắt PILOT_MODE, bật thu phí (không có ngày: phụ thuộc pháp nhân) |

---

## 7. Rủi ro chính

1. **Mất dữ liệu đợt thử trước khi kịp cắt** — staging không có sao lưu ngoài máy, VPS không Auto Backup. Giảm: P1 hôm nay.
2. **Ảnh và tin nhắn sau khi đổi bot** — `file_id` gắn với từng bot; bot prod không nhắn được người chưa Start; lỗi `Forbidden` đang bị coi là vĩnh viễn. Hỏng ở đây = MG thấy căn mất ảnh và không nhận tin. Giảm: P3, P4 + diễn tập.
3. **Link cũ chết** — mọi `/s/` khách đã nhận trỏ `staging.truenest.vn`. Giảm: P5.
4. **RAM không swap** — thêm prod (~0,8 GB) còn ~4,7 GB khả dụng; Radar dùng chung; một tiến trình phình là OOM giết bừa (có thể trúng Radar). Giảm: swap + giới hạn trong slice `truenest-prod`.
5. **Lời hứa ưu đãi chưa có code** (P7) và **pháp nhân chưa có** — không chặn ngày cắt nếu giữ PILOT_MODE, nhưng chặn ngày thu tiền.
6. **Tệp đánh dấu ops của web/bot prod ghi lỗi âm thầm** — sandbox systemd che `/var/lib/truenest/ops`; staging đã sửa (TGFIX 2b), prod chưa đo. Giảm: P13.
7. **Ngưỡng thoát pilot đặt trên 0 ngày dữ liệu thật** — có thể quá chặt hoặc quá lỏng; chỉ cho xem lại một lần sau đợt 1, ghi lý do.

Chưa ai kiểm trong tài liệu này: hành vi BotFather khi một token đổi máy chủ (getUpdates bên cũ phải dừng hẳn); độ trễ app.truenest.vn qua hầm (staging chưa đo p95 từ VN sau 03/12); cổng 8080 và các tiến trình Radar khi prod chạy thật.
