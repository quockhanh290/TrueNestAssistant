# Rà "chủ ảo" bot khách thuê: 30/10/2026

Gốc: main 63fea7d. Chỉ đọc code sản phẩm. Chủ ảo = dòng `brokers.user_id = -900000001` (`PLATFORM_BROKER_ID`, `db/renter.py:15`, tên hiển thị "R3 virtual owner"), kèm `clients.id = "renter-client:<rid>"`, `clients.broker_id = -900000001` (`db/renter.py:80-108`). Chưa có cột `user_id` ở `match_requests`/`clients`: cột chủ là `broker_id` (cả hai bảng); ở `brokers` là `user_id`.

Nhãn xác minh: **CHẠY** = đã chạy `.coord/clientbot/phantom_probe.py` (DB tạm, chủ ảo tạo bằng `renter.create_request` + `match.create_match_request(PLATFORM_BROKER_ID, ...)` + 2 môi giới thật 111, 222). **ĐỌC** = chỉ đọc code.

Điều kiện nền (đã grep): trong main hiện CHƯA có đường sản phẩm nào gọi `renter.create_request` hay tạo `match_requests` với chủ ảo (`create_match_request` chỉ gọi ở `feat_match.py:434` với `uid` thật). Nên mọi dòng LỘ dưới đây là LỘ TIỀM ẨN: nổ ngay khi CB1/CB2 nối yêu cầu khách thuê vào `match_requests`. Mục "job nhắc việc gửi 2 tin/ngày tới mã âm" của bản 20/10 đã cũ: `remindlog.active_broker_ids` và `list_brokers` nay đã lọc `user_id > 0`.

Cột "Lượt đang sửa": đối chiếu `git -C D:\TrueNest\TrueNestNAME status --short` (worktree PLANRULES, đang sửa: bot.py, config.py, db/brokers.py, db/core.py, db/gate.py, db/listing_match_notice.py, db/match.py, db/matching.py, db/premium.py, db/referral.py, db/send_rules.py, db/trial.py, feat_clients/match/premium/referral/reminders/sendclient/stale/templates.py, hints.py, webapp/api.py, api_clients_deals.py, api_templates.py, server.py, static/v2/*). `P` = PLANRULES đang sửa tệp này. `-` = không ai sửa (CB1 sạch). Lưu ý đề bài PLANRULES §6 cho `db/match.py` chỉ sửa "chữ và hạng thử".

## A. LỘ (16 hàm): mức cao (gửi tin hoặc hiện cho môi giới thật), 8

| # | Hàm | Tệp:dòng | Bảng đọc | Hậu quả cụ thể nếu chủ ảo tồn tại | Nhãn | Lượt |
|---|---|---|---|---|---|---|
| 1 | `_close_notice_rows` | db/match.py:251-289 | match_requests | Yêu cầu hết hạn: tạo thông báo `closed` + `relay_closed` với `broker_id` = chủ ảo (id âm); probe ra `('closed', -900000001)` | CHẠY | P |
| 2 | `pending_close_notices` | db/match.py:519-525 | match_requests | Chọn mọi yêu cầu `closed` chưa báo, không lọc chủ; vòng nền gửi cho id âm | CHẠY | P |
| 3 | `sync_requirement_change` | db/match.py:337-397 | match_requests | Khi khách đổi nhu cầu: thông báo `sync_owner` / `change_limit` tới id âm; probe ra `('sync_owner', -900000001)` | CHẠY | P |
| 4 | Job nền (tick) tiêu thụ 1-3 | feat_match.py:780-832 | match_requests, brokers | `send_message(chat_id=<id âm>)` (Telegram lỗi, chỉ log) và, khi hết hạn, **đăng vào nhóm môi giới** nhãn chủ lấy từ `get_broker` = "R3 virtual owner" (dòng 792-798, 813-822); probe in `owner_label='R3 virtual owner'` | CHẠY (nhãn) / ĐỌC (lệnh gửi) | P |
| 5 | `_reveal_contacts` | feat_match.py:1424-1445 | match_requests, brokers | Sau 2 bên đồng ý: môi giới THẬT nhận danh thiếp "👤 R3 virtual owner" (không SĐT khách), chủ ảo nhận tin ở id âm, `bump_match_stats` cộng cho chủ ảo; probe xác nhận cả hai | CHẠY | P |
| 6 | `_notify_new_response` | feat_match.py:617-635 | match_requests | `send_message(chat_id=r["broker_id"])` = id âm mỗi lần có người đề xuất (kích bởi `propose_submitted` ở api.py:1409) | ĐỌC | P |
| 7 | `_send_full_summary` | feat_match.py:369-380 | match_requests | Gửi danh sách người đề xuất kèm nút chuyển tin cho `r["broker_id"]` = id âm; khách thật không nhận gì | ĐỌC | P |
| 8 | `match_connect_decline` (tin thông báo) | feat_match.py:1395-1420 | match_requests | Báo "đã từ chối kết nối" gửi `r["broker_id"]` = id âm | ĐỌC | P |

## B. LỘ (mức thấp/trung: đếm, xếp hạng, danh sách), 8

| # | Hàm | Tệp:dòng | Bảng đọc | Hậu quả | Nhãn | Lượt |
|---|---|---|---|---|---|---|
| 9 | `expire_old_requests` | db/match.py:547-557 | match_requests | Đóng cả yêu cầu chủ ảo (7 ngày) mà KHÔNG đồng bộ `renter_requests`; là cò súng của #1/#2. Gọi từ rất nhiều đường đọc | CHẠY (chuỗi) | P |
| 10 | `list_open_requests` | db/match.py:475-489 | match_requests | Trả cả yêu cầu chủ ảo; nuôi vòng sync ở tick (feat_match.py:803) và `update_client` (clients.py:564, chỉ để đóng đúng client) | CHẠY | P |
| 11 | `list_requests_for` | db/match.py:1256-1299 | match_requests, clients | HIỆN yêu cầu chủ ảo cho mọi môi giới (`broker_id != me`). Đây là ý đồ (môi giới phải thấy yêu cầu khách để nhận); chỉ lộ tóm tắt + ngân sách/quận, KHÔNG lộ tên chủ. Ghi LỘ vì không có cờ phân biệt yêu cầu khách vs yêu cầu môi giới (ô giao diện/đếm "xbroker_pending" api.py:1517 trộn chung) | CHẠY | P |
| 12 | `list_open_xbroker_requests` | db/match.py:897-928 | match_requests, clients | Bản cũ không còn caller; trả yêu cầu chủ ảo. Tiềm ẩn nếu ai gọi lại | CHẠY | P |
| 13 | `top_match_requesters` | db/match.py:200-210 | brokers | Xếp hạng theo `match_requests_sent`; `create_match_request` gọi `bump_match_stats(chủ ảo)` nên "R3 virtual owner" lên bảng (probe `ids=[-900000001]`). Không còn caller ngoài `db/__init__` | CHẠY | P |
| 14 | `match_overview_stats` | db/match.py:171-197 | match_requests | Đếm yêu cầu tuần/tháng gồm cả yêu cầu khách (probe `requests=1` chỉ của chủ ảo). Không còn caller ngoài `db/__init__` | CHẠY | P |
| 15 | `get_metrics_summary` | db/core.py:1139-1264 | brokers, clients, match_requests | `/metrics` admin: `brokers_new`, `brokers_active` (+1 chủ ảo: probe 3 thay vì 2) và `match_broadcast` đếm yêu cầu khách như yêu cầu môi giới. Công nợ/doanh thu không dính (chủ ảo không có deal). Caller: feat_metrics.py:45 | CHẠY | P |
| 16 | `scripts/dry_run_studio_migration.py` (2 truy vấn) | scripts/dry_run_studio_migration.py:23,29 | clients | Thống kê chạy tay cho migration studio, đếm cả client ảo; chỉ lệch số, không hiện cho môi giới | ĐỌC | - |

## C. ĐÃ AN TOÀN (7)

| # | Hàm | Tệp:dòng | Điều kiện lọc | Lượt |
|---|---|---|---|---|
| 17 | `list_brokers` | db/brokers.py:488-493 | `WHERE user_id > 0` (probe: ids=[111,222]) | P |
| 18 | `active_broker_ids` | db/remindlog.py:90-94 | `b.user_id > 0` (probe: ids=[]) | - |
| 19 | `consume_first_proposal_trial` | db/match.py:1226-1246 | nhánh `broker_id == PLATFORM_BROKER_ID` miễn lượt thử (môi giới thật khỏi bị trừ) | P |
| 20 | `submit_propose` nhánh legacy | webapp/api.py:1383-1395 | `req.broker_id != PLATFORM_BROKER_ID` mới trừ thử | P |
| 21 | `notify_matching_brokers` | feat_match.py:639-720 | lấy người nhận từ `list_brokers` đã lọc; `requester` ảo bị chặn bởi `requires_tier(requester, "auto_match")`. Giả định ghi rõ: nhờ chủ ảo có tier mặc định free thì hàm trả 0, nên yêu cầu khách KHÔNG được gửi báo lead cho môi giới trừ khi bật đợt thử chung (khi đó `effective_tier` = pro và hàm chạy). Là chỗ CB2 cần quyết, không phải lộ chủ | P |
| 22 | `sweep_stale_listings` | feat_notify.py:280-310 | qua `list_brokers` | - |
| 23 | vòng nhắc việc | feat_remind_digests.py:285 | qua `active_broker_ids` | - |

## D. KHÔNG ẢNH HƯỞNG (50): đọc theo khoá cụ thể

Giả định chung G1: không đường nào đưa id yêu cầu/khách của chủ ảo (`rr:...`, `renter-client:...`) hoặc id âm vào tham số. G2: mọi gọi `get_client`/`update_client`/`add_note`/`link_listing`/`record_sent_listings`/`delete_client` từ web đều truyền `broker_id` (tham số tuỳ chọn, mặc định None = tìm theo id). Ca nào dựa thêm giả định riêng ghi cạnh.

- db/match.py (13, khoá = request_id / broker_id thật / client_id): `may_connect` 238 (G1), `mark_requirement_changed` 302 (G1; client ảo chỉ bị sửa nếu ai gọi `update_client` lên nó), `delete_match_request` 421, `get_match_request` 435, `get_match_request_by_group_message` 444, `list_broker_requests` 457 (CHẠY: chủ thật không thấy yêu cầu ảo), `request_by_group_message` 528, `broadcast_stats` 560, `open_request_for_client` 581, `unseen_match_responses` 735, `get_propose_request` 787, `hold_slot` 1127 (môi giới thật giữ chỗ yêu cầu ảo là ý đồ; giả định: `req["broker_id"] == broker_id` không bao giờ đúng), `release_expired_slots` 1302 (thông báo đi tới người giữ chỗ thật, không tới chủ). Tệp: P.
- db/remind_backlog.py (3): `unseen_match_responses` 52, `idle_new_clients` 21, `clients_awaiting_choice` 34, khoá `broker_id` thật. Tệp: -.
- db/clients.py (12): `get_client` 289 (G2), `list_clients` 303 và `count_clients` 329 (CHẠY: khách ảo không vào danh sách MG thật), `stale_clients` 347, `idle_new_clients` 366, `clients_awaiting_choice` 703, `followup_clients` 818, `update_client` 385, `add_note` 573, `link_listing` 603, `record_sent_listings` 633, `delete_client` 733. Tệp: -.
- db/webreads.py (3): `client_status_counts` 14, `share_pages_for_client` 54, `share_detail` 69 (khoá broker_id). db/today.py:66 (1), db/deals.py:124 (1), db/viewings.py:152 (1), `db/core.py:_migrate_clients` 474 (chạy một lần lúc khởi động, chỉ điền `ward` cho client ảo, vô hại). Tệp: - (trừ core.py: P).
- Đọc `brokers` theo `user_id`: `get_or_create_broker` brokers.py:69, `get_broker` 113, `effective_tier` gate.py:92, `get_notify_prefs` notify.py:41, `post_settings` 9, `flag_false_refresh` refresh.py:59, `get_refresh_cooldown` 103, `revoke_report_penalty` share.py:599 (8 hàm). Tệp: brokers/gate P; còn lại -.
- `expired_pro_brokers` premium.py:11: lọc `tier='pro'`; giả định: chủ ảo không bao giờ được `set_tier` pro (đợt thử chung là hiệu lực ảo, không ghi tier). P.
- Join `brokers` qua dòng của môi giới: `db/listings.py:929`, `followup.py:82`, `list_unreviewed_reports` share.py:513, `list_recent_reports` share.py:569, `due_viewings` viewings.py:262, `due_feedback_viewings` viewings.py:278 (6 hàm). Giả định: chủ ảo không có tin đăng/lượt xem/báo cáo. Tệp: -.

## Tổng (tự kiểm)

Nhóm D đếm từng tên: db/match 13 + remind_backlog 3 + clients 12 + webreads 3 + today 1 + deals 1 + viewings.py:152 1 + `_migrate_clients` 1 + đọc brokers theo khoá 8 + `expired_pro_brokers` 1 + join qua dòng môi giới 6 = 50.

| Loại | Số hàm |
|---|---|
| LỘ mức cao (gửi tin / hiện cho môi giới) | 8 |
| LỘ mức thấp/trung (đếm, xếp hạng, danh sách) | 8 |
| ĐÃ AN TOÀN (có lọc/miễn trừ) | 7 |
| KHÔNG ẢNH HƯỞNG (đọc theo khoá) | 50 |
| **Tổng đã rà** | **73** |

## Chưa rà được / giới hạn

- Hàm không có SQL thô mà đọc bảng gián tiếp qua gói `db` (feat_*.py, bot.py) chỉ rà theo chuỗi gọi `list_brokers`, `list_open_requests`, `get_match_request`... không đọc từng trình xử lý lệnh bot. Các trình xử lý nút (`mreq:*`, `match_*`) chỉ chạm yêu cầu theo id.
- Trang admin web và `feat_referral`/`feat_payment`/`feat_premium`: không thấy truy vấn thô vào ba bảng; chỉ rà theo grep, chưa đọc thân từng hàm.
- Biến thể SQL viết bằng f-string đổi tên bảng hoặc chuỗi `FROM` nối nhiều dòng có thể lọt grep (đã tìm theo `FROM|JOIN <bảng>`).
- `feat_match.py:434-455` (tạo yêu cầu) ghi theo `uid` thật nên không dính; chưa có luồng khách thuê trong main để chạy end-to-end.

## Đề xuất cho lượt CB2 (không tự sửa code)

Đo thấy khả thi gom về hai chốt, thay vì rải 16 chỗ:

1. **Một hàm danh tính** trong `db/renter.py`: `is_virtual_owner(broker_id)` (so với `PLATFORM_BROKER_ID`) và một hằng đoạn SQL `REAL_BROKER_SQL = "user_id > 0"`.
2. **Một chốt gửi tin** trong `db/match.py`/`feat_match.py`: mọi nơi gửi tới chủ yêu cầu (#4, #6, #7, #8, và hai đầu của #5) đi qua một hàm `owner_delivery(request)` trả `None` (bỏ qua) hoặc đường riêng của khách thuê (hàng đợi `renter_message_queue`, đã có `queue_message` ở renter.py). Phía db: `_close_notice_rows` (#1) và `sync_requirement_change` (#3) chỉ cần bỏ dòng thông báo có `broker_id` ảo hoặc gắn `route="renter"`; `pending_close_notices` (#2) kế thừa. Gồm 2 hàm db + 4 điểm gửi trong feat_match + `_reveal_contacts` = 7 chỗ.
3. **Thống kê** (#13, #14, #15, #16): thêm `WHERE broker_id > 0` / `user_id > 0` (4 truy vấn; #15 có 3). Ở `top_match_requesters` đổi `WHERE match_requests_sent > 0` thành `... AND user_id > 0`.
4. **Quyết định thiết kế (hỏi chủ dự án)**: #11 `list_requests_for` có hiện yêu cầu khách cho mọi môi giới như yêu cầu môi giới không (ý đồ có vẻ có); nếu có thì thêm cột/nhãn `source='renter'` để giao diện và đếm tách được. #21: yêu cầu khách có gửi báo lead cho Free/Pro không và dùng `requires_tier` của ai (hiện gate bằng tier của chủ ảo).
5. **Cổng kiểm cho CB2**: dùng lại `phantom_probe.py` làm test chấp nhận (mọi dòng `[LO ]` phải thành `[AN TOAN]`, trừ #11 nếu quyết giữ hiện); thêm mutation "bỏ lọc ở `top_match_requesters`" phải làm test đỏ.
6. **Va chạm tệp**: #1-#15 nằm trong `db/match.py`, `feat_match.py`, `db/core.py`, đều đang được PLANRULES sửa (worktree NAME). CB2 nên chờ PLANRULES merge, hoặc chỉ chạm đúng các hàm trên.
