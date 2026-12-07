# Đặc tả P2 — chép DB staging sang prod lúc cắt (Khanh quyết 07/12/2026)

Nguồn đo: `side-session-notes/.../dbcopy-measure-07-12.md` (agent đọc code, tệp:dòng) + đếm trên DB staging thật
07/12 ~14:40 giờ VN (chỉ đọc). Bản đồ bảng: `docs/plan/db-table-map-2026-12-07.md`. Commit đo: `70957ec5`.

Quyết định Khanh (popup 07/12): chép DB staging; cắt sau cổng thoát pilot; **giữ nhóm MG cũ** (chép mã nhóm + link,
Khanh thêm bot prod làm quản trị viên nhóm trước giờ cắt); **giữ yêu cầu khách đang mở** + báo khách đổi bot trước giờ cắt.

Tệp được tạo/sửa (chỉ những tệp này): `deploy/vps/promote_staging_db.sh` (mới), `deploy/vps/promote_fixup.py` (mới, phần
sửa dữ liệu bằng Python), `tests/acceptance/p2/` (Opus viết trước), một mục trong `deploy/vps/README.md`.
Không sửa code sản phẩm trong lượt này.

## 1. Đo được
| Điều | Kết quả | Nhãn |
|---|---|---|
| Ảnh căn | mỗi mục ảnh có `telegram_file_id` (gắn với bot) và `web_url`; staging `tg_listings`: 9/9 mục có `web_url`, 0 mục chỉ có file_id | đã xác minh (đếm 07/12) |
| Bot gửi lại ảnh | `media/listing_photos.py:152 telegram_media()` ưu tiên file_id, không lùi sang `web_url` khi Telegram từ chối | đã xác minh |
| Hàng chờ tự chạy lúc khởi động | `outbox_notifications` (17 dòng, 0 chưa gửi), `send_queue` 0, `pending_asks` 6, `bot_user_state` 1, `reminder_log` 4 | đã xác minh (đếm 07/12) |
| Lỗi Forbidden | coi là vĩnh viễn (`db/notify.py:275`); `db/outbox_block.py` ghi `broker_bot_blocked`, tự gỡ khi MG nhắn/bấm; `feeblock_debt_state.notified_at` và `reminder_log` (`skipped_blocked`) không tự gỡ | đã xác minh theo agent; dòng 275 + `telegram_media` tôi đọc lại |
| Cấu hình trong DB | `settings` staging: `AI_DAILY_BUDGET_USD`, `AI_NEW_BROKER_DAILY_USD`, `CONSENT_GATE_ENABLED`, `GROUPGATE_CHAT_ID`, `GROUPGATE_INVITE_LINK`; bảng `pilot_mode` bật | đã xác minh |
| URL/tên bot lưu trong DB | không có cột lưu; link dựng lúc hiển thị từ env | đã xác minh theo agent; nội dung `payload` outbox và `bot_reply_log` chưa grep |
| Migrate chạy lại | an toàn trên DB đã mới nhất, nhưng gọi `consent.detect_version_change` có thể xếp tin vào outbox | đã xác minh theo agent |
| Hàng chờ phía bot khách (`renter_*`) | chưa đọc | **chưa kiểm — Codex phải đo và ghi vào báo cáo trước khi viết phần này** |

## 2. Hành vi `promote_staging_db.sh`

Cách gọi (root trên VPS):
`promote_staging_db.sh --src staging --dst prod [--into DIR] [--dry-run] [--apply]`
- Mặc định `--dry-run`: không ghi gì ngoài thư mục tạm; in báo cáo.
- `--into DIR`: diễn tập — kết quả ghi vào DIR thay vì `/var/lib/truenest/prod/` (dùng cho diễn tập T−3).
- `--apply` chỉ ghi vào `/var/lib/truenest/prod/` khi **mọi** điều kiện sau đúng, thiếu một thì từ chối, thoát 1:
  `truenest-bot@prod`, `truenest-web@prod`, `truenest-renter@prod` đều inactive; `truenest-bot@staging`,
  `truenest-renter@staging` inactive (đã dừng ở bước 2 của trình tự cắt); `/var/lib/truenest/prod/broker_bot.db` không
  tồn tại hoặc rỗng, trừ khi có `--overwrite` (khi đó đổi tên bản cũ thành `broker_bot.db.before-promote-<stamp>`).

Các bước:
1. Chụp bản sao DB nguồn bằng `scripts/backup_db.py backup_database()` (đã có integrity_check + so số dòng); lưu số dòng mọi bảng.
2. Chép `photos/` của nguồn sang đích bằng `rsync -a` (đủ mọi tệp, kể cả `.thumb.jpg`); không chép `bridge/`, `bridge_inbox/`,
   `backups/`, `logs/`, tệp heartbeat.
3. `promote_fixup.py` sửa **bản sao** (không bao giờ sửa DB nguồn), trong một giao dịch:
   - Ảnh: mọi mục ảnh có `web_url` → xoá `telegram_file_id` (và phần tử tương ứng ở cột cũ `photo_file_ids` nếu có) trong
     mọi bảng có cột ảnh JSON. Mục chỉ có file_id → giữ nguyên, **đếm và in** (đích đến: 0; khác 0 thì in danh sách căn).
   - `outbox_notifications`: mọi dòng chưa gửi → đặt `sent_at` = lúc chép (KHÔNG xoá: id là khoá chống trùng).
   - `send_queue`: dòng đang chờ → trạng thái thất bại với lý do `promoted`.
   - `pending_asks`: đóng hết (trạng thái/cột đóng hiện có trong code).
   - Xoá: `bot_user_state`, `rate_hits`, `broker_bot_blocked` (nếu có), dòng `photo_retry` lý do `fetch` (nếu bảng có).
   - `bridge_relay_out`: đánh dấu xong.
   - GIỮ nguyên: `reminder_log`, `ops_counters` (kể cả `VERSION_MARK`), `settings`, `pilot_mode`, mọi bảng dữ liệu
     môi giới/khách/căn/deal/kho/đồng ý, yêu cầu khách đang mở.
   - Hàng chờ phía bot khách: theo kết quả đo ở mục 1 (cùng nguyên tắc: không gửi lại tin cũ, không xoá khoá chống trùng).
4. Chạy `python -m db.migrate` trên bản sao (code của `current/prod`), rồi lặp lại bước 3 phần outbox để chặn tin
   `detect_version_change` vừa xếp — **trừ** khi Khanh muốn MG nhận lại câu đồng ý điều khoản (mặc định: chặn, in số tin đã chặn).
5. Kiểm: integrity_check; với mọi bảng, số dòng đích = nguồn, trừ các bảng bước 3 xoá (in rõ chênh lệch từng bảng);
   0 dòng outbox/send_queue đang chờ; in khoá `settings` có mặt.
6. `--apply`: đặt tệp vào chỗ (chủ `truenest`, quyền như staging), in hướng dẫn bước tiếp theo của trình tự cắt.
Báo cáo cuối in tiếng Việt, không in giá trị bí mật hay nội dung tin.

## 3. Ngoài script (ghi vào trình tự cắt, không code ở đây)
- Khanh thêm bot prod làm quản trị viên nhóm «TrueNest – Môi giới thử nghiệm» trước giờ cắt; kiểm bằng `getChatMember`.
- Trước giờ cắt: bot staging gửi MG và bot khách staging gửi khách đang mở một tin báo đổi bot (câu Khanh duyệt nguyên văn).
- P4 (sửa code): Forbidden do «chưa Start bot mới» không được đóng vĩnh viễn `reminder_log`/`feeblock_debt_state`; và
  `telegram_media()` lùi sang `web_url` khi Telegram từ chối file_id. Hai việc này là lượt code riêng.

## 4. Cổng kiểm
- Test chấp nhận `tests/acceptance/p2/` (Opus, đỏ trước khi code) dựng DB giả từ schema thật (`db.core` init) có đủ:
  ảnh có/không `web_url`, outbox chờ, send_queue chờ, pending_asks, bot_user_state, reminder_log, ops_counters VERSION_MARK,
  settings GROUPGATE; kiểm từng luật bước 3, bước 5 và điều kiện từ chối `--apply`.
- Đột biến: bỏ xoá file_id → đỏ; xoá outbox thay vì đánh dấu → đỏ; xoá reminder_log → đỏ; bỏ kiểm dịch vụ đang chạy → đỏ.
- Diễn tập trên VPS: `--dry-run` rồi `--into /var/lib/truenest/scratch/promote-test` với DB staging thật (chỉ đọc nguồn),
  Khanh duyệt lệnh trước; xoá thư mục thử sau khi đọc báo cáo.

## 5. Kết quả (07/12/2026)
- Code: `2b7a026d` (Codex). Test chấp nhận 38/38 xanh (tôi chạy lại); đột biến 3/3 đỏ (xoá reminder_log, bỏ xoá file_id — đỏ dạng lỗi fixture, bỏ kiểm dịch vụ).
- **Diễn tập trên VPS 07/12 15:34 giờ VN** (Khanh duyệt; `--into` thư mục scratch, DB staging thật, mã staging `f9699da5`): thoát 0, **3 giây**;
  167/167 bảng; số dòng khớp nguồn trừ `bot_user_state` 1→0 và `rate_hits` 33→0 (đúng luật); 9 ảnh bỏ file_id, 0 ảnh chỉ có file_id;
  outbox chờ 0, pending_asks mở 0; ảnh 18/18 tệp; integrity ok; `/var/lib/truenest/prod/` không bị đụng. Đã xoá thư mục thử + tệp tạm.
  Kiểm chéo bằng script riêng (không dùng báo cáo của script): khớp.
- **Lỗi phụ phát hiện khi diễn tập:** bước chụp nguồn dùng `backup_database()` nên tạo tệp `broker_bot.daily-<giờ>.db` trong `staging/backups`
  và tỉa theo giữ-14 → mỗi lần chạy đẩy mất 1 bản «daily» cũ nhất (07/12 đã mất 1 bản; R2 vẫn giữ 30 bản đêm). Lỗi do đặc tả bắt dùng hàm này.
  Sửa: chụp bằng sqlite backup API vào thư mục làm việc của script, không đụng `staging/backups` — lượt Codex nhỏ, trước diễn tập T−3.
