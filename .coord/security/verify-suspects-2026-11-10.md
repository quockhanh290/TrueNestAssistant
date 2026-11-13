# Xác minh các nghi vấn bảo mật — 10/11/2026 (chỉ đọc, main 16442a6)

Nhãn: CÓ LỖ / KHÔNG LỖ / VẪN THIẾU BẰNG CHỨNG. Số # theo bảng "Lỗ hổng nghi ngờ" của surface-map-2026-11-10.md (có chỗ nhiệm vụ đánh số khác bảng; ghi rõ từng mục).

## #3 `_auth` — initData hợp lệ của người chưa đăng ký / bị cấm
**Kết luận: CÓ LỖ (mức vừa). Bị cấm chỉ bị chặn ở đúng MỘT chỗ.**
- Đường code: `server.py:746-755` (`_auth`) trả `user["id"]` mà không tra bảng `brokers` hay `spam_strikes`. Tầng sở hữu (`server.py:855`) chỉ kiểm id trong đường dẫn/thân bài thuộc chủ.
- `db.is_muted_or_banned` (`db/spam.py:32`) trong `webapp/` + `db/` chỉ được gọi tại `listing_rules.py:620` (`listing_create_gate`), nên chỉ POST /api/listings (`api.py:770`) và các đường tạo tin đi qua `listing_rate_limit_attempt` bị chặn với người bị cấm/tắt tiếng. Mọi route còn lại không kiểm.
- Không thấy `PRAGMA foreign_keys` trong `db/` (grep 0) dù schema có `REFERENCES brokers(user_id)` (`db/core.py:47,135...`) → SQLite mặc định KHÔNG ép khóa ngoại, nên người chưa có dòng `brokers` vẫn ghi được hàng với `broker_id` của mình (chưa chạy thử, suy từ code: THIẾU BẰNG CHỨNG ở bước "ghi thành công").
- Việc làm được chắc chắn (đọc code, không cần đăng ký): `POST /api/listings/parse` gọi `listing_ai.read_listing` (`api_clients_deals.py:25-33`) — không kiểm đăng ký, bị cấm, gói hay trần lượt (xem #2 trong bảng nghi vấn, ĐÃ XÁC MINH). `POST /api/photos` (không trần). Tạo khách/lịch xem/chia sẻ: không có kiểm đăng ký ở tầng route; chưa chạy nên hiệu ứng DB là suy luận.
- Kịch bản: tài khoản Telegram bất kỳ (hoặc môi giới đã bị cấm vì spam) mở mini app qua bot → initData hợp lệ → gọi lặp `/api/listings/parse` 5000 ký tự để đốt chi phí AI, hoặc tải ảnh 10MB liên tục. Người bị cấm vẫn tạo khách, chia sẻ link, nhận lead xbroker nếu qua được `propose_refusal` (chỉ chặn nợ phí và cooldown refresh, không chặn spam ban: `db/match.py:1204-1215`).
- Mức: Trung bình (chi phí/lạm dụng, không lộ dữ liệu người khác).

## #6 /api/propose/{request}, /api/xbroker
**Kết luận: CÓ LỖ (mức thấp-vừa, rò rỉ nội dung yêu cầu cho môi giới không có slot).**
- `GET /api/propose/{request}` → `api.get_propose` (`api.py:1236-1359`). Không kiểm môi giới có slot hay liên quan. Chỉ từ chối khi `upfront_refusal.kind` thuộc closed/expired/debt/banned/full (`:1250`); với yêu cầu của môi giới thường (không phải nền tảng) và môi giới chưa có slot, `propose_refusal` trả `no_slot` (`db/match.py:1373-1376`) — không nằm trong danh sách chặn nên đi tiếp.
- Dữ liệu trả: `requirements` = `xmatch.request_criteria` (`db/match.py:13-36`): các khóa `client_criteria` gồm `id` khách, `broker_id` chủ khách, ngân sách, phòng, khu, thú cưng, ngày dọn vào... (KHÔNG có tên, SĐT). Và `requirements_raw` = văn bản gốc của khách (`api.py:1326`, lấy từ `clients.requirements_raw`, `db/match.py:923`) — môi giới nhập tự do, có thể chứa tên/SĐT. Với yêu cầu của khách thuê (nền tảng) dùng bản công khai đã lọc (`public_request_criteria`, `:104-112`, `requirements_raw=""`) → KHÔNG LỖ phần đó.
- `GET /api/xbroker` (`api.py:1388-1417`): chỉ summary, ngân sách, phòng, khu, số người trả lời; không SĐT/tên. `list_requests_for` là danh sách phát chung theo thiết kế. KHÔNG LỖ.
- `POST /api/xbroker/{request}/hold` → `xmatch.hold_slot` dùng cổng chung với bot (`propose_refusal`/`inventory_refusal`): chưa đọc thân hàm, VẪN THIẾU BẰNG CHỨNG.
- Kịch bản: môi giới B (không có slot) lấy id `mr:<12 hex>` từ `/api/xbroker` → `GET /api/propose/mr:...` → đọc `requirements_raw` của khách môi giới A, id khách, id môi giới A, bỏ qua cổng slot/lượt dùng thử xbroker (trial chỉ trừ ở hold/submit đầu). Id 48 bit nên không đoán được, nhưng `/api/xbroker` đã liệt kê id cho mọi môi giới.
- Mức: Thấp-vừa.

## #7 /api/renter/history/{request}
**Kết luận: KHÔNG LỖ.**
- `api_renter.py:84-86` → `renter_hub.history` (`renter_hub.py:110-116`) gọi `renter_rules.owned_request(tg_id, request_id)` (`renter_rules.py:471-473`: `renter_telegram_id == tg_id`) và trả None → 404 nếu sai chủ.
- Bổ sung: các route `/api/renter/*` còn lại cũng KHÔNG LỖ: `schedule_page/booked_page/contacts_page/save_schedule/cancel_booking` (`renter_schedule.py:153,208,283,352,599`), `renter_kept.page/answer` (`:78,97`), `renter_debrief.page/record` (`_owned`, `:168,317`), `request_more` → `can_request_more` kiểm `renter_telegram_id` (`db/lead_priority.py:291`), còn lại dùng `owned_request` (`api_renter.py:17,29,52,92,99,114,121,130,136`). Route tham số `{offer}` đi sau `owned_request` (`:112-114`).

## #11 canxem + xóa ảnh (nhiệm vụ gọi "#11"; trong bảng là #8)
**Kết luận: KHÔNG LỖ.**
- `DELETE /api/listing/{listing}/photo/{entry}`: `{listing}` qua tầng sở hữu chung; `delete_listing_photo` (`api.py:697-705`) kiểm `usable_listing(broker_id, listing_id)`; `write_core.delete_listing_photos` (`write_core.py:409-429`) chỉ xóa `entry_id` trong danh sách ảnh của chính căn đó. entry lạ → `photo_not_found`.
- `/api/canxem/{kind}/{entry}/*`: `get_item` lọc trên `_collect(broker_id, ...)` (chỉ mục của môi giới này, `review_queue.py:260-266`). Mọi hành động: `claim_paste_draft/get_paste_draft(broker_id=...)`, `get_photo_hold(broker_id,...)`, `get_duplicate_hold(broker_id,...)`, `_own_draft`, `delete_draft` kiểm `broker_id` (`review_queue.py:420-868`); `attach` kiểm căn đích `broker_id` (`:493-496`); `dup_update` chỉ nhận `old_id` thuộc `hold.old_ids` (`:580`). Sai chủ → `_gone_or_foreign`.

## Thêm: review_queue.get_item, api_posts.py, api_templates.py, UNOWNED_PARAMS
**Kết luận: KHÔNG LỖ (IDOR).**
- `get_item`: xem trên.
- `api_posts.py`: chỉ có `list_posts_api(broker_id)` lọc theo môi giới (`:50-54`); các route `/api/post/{listing}` nằm sau tầng sở hữu `listing`.
- `api_templates.py`: `/api/template/{template}` thuộc `OWNED_KINDS` (kiểm `db.owner_of`); route danh sách/tạo theo `r.broker`.
- `UNOWNED_PARAMS = feature, request, entry, offer` (`server.py:167`): `feature` = khóa tính năng thử, không phải dữ liệu; `request` xử lý như trên (#6, #7); `entry` xử lý (#11); `offer` đứng sau `owned_request`. Chưa đọc: `POST /api/propose/{request}` (submit) và `/release`, chỉ thấy `propose_refusal` chặn no_slot (`db/match.py:1373`) và kiểm listing thuộc người gửi (`api.py:1465-1469`) → phần này KHÔNG LỖ về dữ liệu; `decline` của `/api/renter-viewing` chưa đọc, VẪN THIẾU.
- Khóa thân bài ngoài 7 khóa được gác (`broker_id`, `template_id`, `shortlist`...): không quét thêm, VẪN THIẾU.

## #9 (bảng: #10) route admin khi KHÔNG bật WEBAPP_DEV
**Kết luận: KHÔNG LỖ trên đường thật; phần môi trường chạy thật VẪN THIẾU.**
- `PUT /api/admin/test-tier` → `db.brokers.set_test_tier` kiểm `actor_id == config.ADMIN_TELEGRAM_ID` (`db/brokers.py:235-238`); `pilot-mode` → `gate.set_pilot_mode` cùng kiểm (`db/gate.py:251-254`); `reports` kiểm `!= ADMIN_TELEGRAM_ID` → 403 (`api.py:1535`). Với WEBAPP_DEV tắt, `actor_id` đến từ initData đã ký (`server.py:746-755`), không giả được.
- `DEV_MODE = environ.get("WEBAPP_DEV") == "1"` (`server.py:82`). `.env` không có dòng WEBAPP_DEV (grep 0), `start-all.ps1` không đặt (grep 0). Biến có thể nằm trong môi trường Windows của máy: không xem được mà không đọc tiến trình → THIẾU BẰNG CHỨNG. Nếu bật: `?demo=1&broker_id=<id admin>` qua được cả ba route (không dùng cờ `signed`), tức là chiếm admin; nặng, nhưng chỉ khi cấu hình sai.
- Khuyến nghị kiểm nhanh: `GET <url>/api/profile?demo=1&broker_id=1` từ ngoài, 401 là tắt.

## #10 (bảng: #11) XSS trong webapp/static/v2/*.js
**Kết luận: KHÔNG tìm thấy chỗ khai thác được; phép quét có tính heuristic (VẪN THIẾU BẰNG CHỨNG cho cam đoan toàn phần trên 173 chỗ innerHTML).**
- Hàm thoát có sẵn: `esc(s)` ở `ui2.js:10-14` (thoát `& < > " '`). Các hàm dựng HTML dùng chung đều thoát đầu vào: `UI.row` (label/sub/val/badge/to, `ui2.js:533-538`), `UI.pill` (`:519`), `UI.avatar` (`:510`), `UI.sec` (`:522`), `statTile/shortcut` (`:550-555`), ảnh (`:758`, `esc(src)`).
- Quét theo mẫu `' + x.name|note|original_text|requirements_raw|raw_text|summary|description|caption|... + '` không qua `esc(`: không có dòng nào chèn dữ liệu người khác kiểm soát; các kết quả `f.name` ở `forms.js:217-269` là tên trường tĩnh trong mã. Tên khách (`c.name`, `d.client_name`, `v.client_name`) đều đi vào `UI.row/avatar` (đã thoát): `pages-forms.js:520,722`, `pages-lists.js:447`, `pages-hub.js:56`. `original_text`, `requirements_raw`, `raw_text`, `private_note`: 0 lần dùng trong JS v2 (không được in ra).
- Điểm rủi ro còn lại (không thoát, hiện chỉ nhận chuỗi tĩnh hoặc chuỗi máy chủ): `UI.note(icon, text)` KHÔNG thoát tham số `text` (`ui2.js:834-835`, comment ghi `text` là HTML). Gọi không qua `esc`: `pages-lists.js:523` (`lockedText`, chuỗi tĩnh), `pages-lists.js:545` và `:650` (`UI.errorText(e)` = `error_vi` của máy chủ, `ui2.js:303-311`; các `error_vi` máy chủ hiện là chuỗi soạn sẵn, nhưng `FieldError` có thể kèm `suggested_value` do người nhập: chưa đọc `listing_error_text`). Mức: thấp, là bẫy cho lần sửa sau chứ chưa có ca khai thác.
- Cũng cần: không có CSP (surface-map, grep 0) nên nếu sau này lọt một chỗ thì không có lớp hai.
- Hạn chế quét: grep theo tên trường, chưa đọc từng trong 173 chỗ `innerHTML`; các chỗ gán biến trung gian (`html += ...`) khó bắt.
