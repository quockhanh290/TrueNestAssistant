# Bản đồ bảng DB SQLite TrueNest — 07/12/2026

## Cơ sở đo
- Thời điểm: 07/12/2026 (giờ máy chủ phiên, lúc quét 06/12 tối Calgary).
- DB: `/var/lib/truenest/staging/broker_bot.db` trên VPS, mở `mode=ro`, 166 bảng, 51 bảng có dữ liệu (>0 dòng) theo tệp đếm, 115 bảng 0 dòng. `/var/lib/truenest/staging/market_cells.db`: **không tồn tại** (chưa kiểm DB khác).
- Mã nguồn: worktree `prod-plan-0707-8a4dfb`, commit `e80c352d`; quét *.py/*.js/*.sh/*.sql, bỏ tests/, .coord/, .claude/, node_modules. Thư mục scripts/, tools/, review-*, deploy/, docs/ được quét nhưng KHÔNG tính là «code sản phẩm» khi phân loại.
- Cách đo: script `scan3.py` (khớp ranh giới từ, không phân biệt hoa thường): CREATE TABLE / INSERT|REPLACE INTO|UPDATE|DELETE FROM = ghi / FROM|JOIN (trừ DELETE FROM) = đọc. Mỗi chỗ ghi/đọc được gắn với hàm bao ngoài; nếu hàm đó không có nơi gọi nào trong code sản phẩm thì tính là «hàm chết».
- Giới hạn đã biết: (1) schema staging do chính code tạo nên mọi bảng đều có CREATE trong repo; loại «KHÔNG THẤY TRONG CODE» vì vậy chắc chắn rỗng, không phải bằng chứng sạch. (2) «hàm có nơi gọi» chỉ khớp theo tên, hàm tên chung chung có thể che hàm chết. (3) SQL ghép chuỗi/f-string không bắt được; chỗ nghi ngờ nằm ở cột «nhắc khác». (4) Gọi qua framework (như PTB persistence) bị báo oan là chết.

## Bảng tổng theo loại
| Loại | Số bảng | Trong đó 0 dòng |
|---|---|---|
| DÙNG | 157 | 107 |
| CHỈ GHI | 5 | 4 |
| CHỈ ĐỌC | 1 | 1 |
| CHỈ CÓ HÀM CHẾT | 3 | 3 |
| CHỈ TẠO | 0 | 0 |
| KHÔNG THẤY | 0 | 0 |
| Tổng | 166 | 115 |

(Đã chỉnh tay: `bot_user_state` script báo «hàm chết» nhưng thực tế DÙNG qua PTB; số trên đã tính lại.)

## Bảng chi tiết (1 dòng mỗi bảng)
Cột ghi/đọc = số chỗ trong code sản phẩm; T = số lần nhắc tên trong tests/.

| Bảng | Nhóm (tệp chính) | Dòng staging | Loại | Tệp tạo | Ghi/Đọc | T | Ghi chú |
|---|---|---|---|---|---|---|---|
| pilot_feedback | account/feat_pilotbug.py | 0 | DÙNG | db/pilot_bugs.py | 2/2 | 10 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| ops_alerts | account/ops_act.py | 6 | DÙNG | db/ops_act.py | 27/14 | 34 | 12 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| cred_probe | account/ops_signals_creds.py | 4 | DÙNG | account/ops_signals_creds.py | 3/1 | 0 | 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| ai_budget_notices | ai/ai_budget.py | 0 | DÙNG | ai/ai_budget.py | 1/2 | 3 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| ai_calls | ai/ai_budget.py | 2 | DÙNG | ai/ai_budget.py | 2/12 | 27 | 7 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| ai_failures | ai/ai_health.py | 0 | DÙNG | ai/ai_health.py | 2/4 | 4 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| ai_health | ai/ai_health.py | 1 | DÙNG | ai/ai_health.py | 1/1 | 34 | 40 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| choice_locks | core/choice_lock.py | 0 | DÙNG | core/choice_lock.py | 5/1 | 5 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| group_advice_sent | core/group_intake.py | 0 | DÙNG | db/core.py | 1/1 | 3 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| group_listing_origin | core/group_intake.py | 0 | DÙNG | db/core.py | 3/1 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| group_memberships | core/group_intake.py | 0 | DÙNG | db/core.py | 4/4 | 2 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| group_post_seen | core/group_intake.py | 0 | DÙNG | db/core.py | 8/3 | 5 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| bot_user_state | core/state_persistence.py | 1 | DÙNG | core/state_persistence.py | 3/1 | 2 | [đã xác minh tay] script báo hàm chết nhưng PTB gọi qua IntakeStatePersistence (bot.py:2893) -> THỰC RA DÙNG |
| album_listing_links | db/album_links.py | 1 | DÙNG | db/album_links.py, db/core.py | 1/1 | 0 |  |
| bot_heartbeat | db/bridge.py | 1 | DÙNG | db/bridge.py | 1/1 | 1 | 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| bridge_relay_out | db/bridge.py | 22 | DÙNG | db/bridge.py | 8/11 | 51 | 6 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| bridge_review_notice | db/bridge.py | 0 | DÙNG | db/bridge.py | 1/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| bridge_sessions | db/bridge.py | 0 | DÙNG | db/bridge.py | 3/5 | 10 | [đã xác minh tay] dùng thật (admin_brokers, bridge.py) |
| bridge_source | db/bridge.py | 19 | DÙNG | db/bridge.py | 1/2 | 14 | 23 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| bridge_text_wait | db/bridge.py | 0 | DÙNG | db/bridge.py | 1/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| bridge_link_reminders | db/bridge_links.py | 2 | DÙNG | db/bridge_links.py | 3/1 | 2 | 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_page_aliases | db/broker_page.py | 0 | DÙNG | db/broker_page.py | 3/1 | 4 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| broker_page_group_items | db/broker_page.py | 0 | DÙNG | db/broker_page.py | 3/1 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| broker_page_groups | db/broker_page.py | 0 | DÙNG | db/broker_page.py | 4/6 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_page_handoff | db/broker_page.py | 0 | DÙNG | db/broker_page.py | 2/3 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_page_hidden | db/broker_page.py | 0 | DÙNG | db/broker_page.py | 2/5 | 3 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_page_meta | db/broker_page.py | 1 | DÙNG | db/broker_page.py | 1/1 | 1 |  |
| broker_page_share | db/broker_page.py | 0 | DÙNG | db/broker_page.py | 1/2 | 2 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_page_views | db/broker_page.py | 0 | DÙNG | db/broker_page.py | 1/1 | 3 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_pages | db/broker_page.py | 0 | DÙNG | db/broker_page.py | 4/8 | 13 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_phone_verifications | db/broker_page.py | 0 | DÙNG | db/broker_page.py | 1/1 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| broker_terms_acceptance | db/broker_terms.py | 2 | DÙNG | db/broker_terms.py | 2/5 | 20 | 6 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| feeblock_debt_state | db/broker_terms.py | 0 | DÙNG | db/broker_terms.py, db/core.py | 6/2 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu); 4 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| brokers | db/brokers.py | 2 | DÙNG | db/core.py | 24/76 | 946 | 524 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| pending_checklist | db/brokers.py | 0 | DÙNG | db/core.py | 4/1 | 22 | 0 dòng trên staging (tính năng chưa có dữ liệu); 3 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| premium_requests | db/brokers.py | 0 | DÙNG | db/core.py | 2/5 | 54 | 0 dòng trên staging (tính năng chưa có dữ liệu); 6 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| clients | db/clients.py | 0 | DÙNG | db/core.py | 30/43 | 1642 | hàm đọc không ai gọi: hidden_contact_client_ids; 0 dòng trên staging (tính năng chưa có dữ liệu); 814 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| templates | db/clients.py | 0 | DÙNG | db/core.py | 3/3 | 285 | 0 dòng trên staging (tính năng chưa có dữ liệu); 140 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_consent | db/consent.py | 4 | DÙNG | db/consent.py | 2/7 | 18 | 9 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| consent_texts | db/consent.py | 2 | DÙNG | db/consent.py | 1/1 | 5 | 6 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| ops_counters | db/consent.py | 6 | DÙNG | db/consent.py, db/ops_act.py | 7/8 | 8 | 4 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| deal_outcomes | db/deal_outcome.py | 0 | DÙNG | db/core.py | 1/5 | 4 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| deal_review_flags | db/deal_outcome.py | 0 | CHỈ GHI | db/core.py | 1/1 | 0 | [đã xác minh tay] có INSERT (deal_outcome.py:365) nhưng review_flags() không ai gọi |
| deal_silence | db/deal_outcome.py | 0 | DÙNG | db/core.py | 2/3 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| deal_viewing_state | db/deal_outcome.py | 0 | DÙNG | db/core.py | 5/3 | 7 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| deal_audit | db/deals.py | 0 | DÙNG | db/core.py | 1/3 | 7 | 0 dòng trên staging (tính năng chưa có dữ liệu); 3 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| deals | db/deals.py | 0 | DÙNG | db/core.py | 12/35 | 582 | 0 dòng trên staging (tính năng chưa có dữ liệu); 286 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| pilot_fee_waivers | db/gate.py | 0 | DÙNG | db/gate.py | 1/2 | 11 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| pilot_mode | db/gate.py | 1 | DÙNG | db/gate.py | 1/5 | 56 | 25 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| pilot_mode_audit | db/gate.py | 1 | CHỈ GHI | db/gate.py | 1/0 | 15 |  |
| pilot_off_confirmations | db/gate.py | 0 | DÙNG | db/gate.py | 3/1 | 10 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| pilot_round_usage | db/gate.py | 2 | DÙNG | db/gate.py | 2/3 | 29 | hàm đọc không ai gọi: pilot_was_used |
| group_notice_sent | db/group_notice.py | 0 | DÙNG | db/group_notice.py | 1/1 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_group_status | db/group_status.py | 0 | DÙNG | db/group_status.py | 1/8 | 3 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| intake_batches | db/intake_events.py | 0 | CHỈ GHI | db/core.py | 1/0 | 9 | [đã xác minh tay] chỉ có CREATE + DELETE purge (intake_events.py:74), không INSERT nào trong code |
| intake_events | db/intake_events.py | 10 | DÙNG | db/core.py | 2/2 | 35 | 15 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| kho_age_asks | db/kho_age.py | 0 | DÙNG | db/kho_age.py | 7/3 | 14 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| kho_age_holds | db/kho_age.py | 0 | DÙNG | db/kho_age.py | 4/5 | 6 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| kho_events | db/kho_metrics.py | 94 | DÙNG | db/kho_metrics.py | 2/2 | 5 | 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| kho_request_links | db/kho_metrics.py | 0 | DÙNG | db/kho_metrics.py | 1/1 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| kho_salts | db/kho_metrics.py | 1 | DÙNG | db/kho_metrics.py | 2/2 | 2 |  |
| kho_entry_aliases | db/kho_review.py | 1 | DÙNG | db/kho_review.py | 2/1 | 0 |  |
| kho_review_labels | db/kho_review.py | 0 | DÙNG | db/kho_review.py | 3/11 | 13 | hàm đọc không ai gọi: offer_pairs; 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| kho_review_merges | db/kho_review.py | 0 | DÙNG | db/kho_review.py | 2/3 | 5 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| kho_review_meta | db/kho_review.py | 1 | DÙNG | db/kho_review.py | 1/1 | 1 |  |
| kho_review_pairs | db/kho_review.py | 0 | DÙNG | db/kho_review.py | 6/7 | 11 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| kho_source_snapshot_ids | db/kho_sources.py | 1 | DÙNG | db/kho_sources.py | 1/4 | 0 | 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| kho_source_snapshots | db/kho_sources.py | 1 | DÙNG | db/kho_sources.py | 1/3 | 0 |  |
| lead_rounds | db/lead_priority.py | 0 | DÙNG | db/renter.py | 6/3 | 5 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| broker_listing_default_offer_optout | db/listing_defaults.py | 0 | DÙNG | db/listing_defaults.py | 1/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| broker_listing_default_offers | db/listing_defaults.py | 3 | DÙNG | db/listing_defaults.py | 1/1 | 1 |  |
| broker_listing_default_onboarding | db/listing_defaults.py | 0 | DÙNG | db/listing_defaults.py | 1/2 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| broker_listing_defaults | db/listing_defaults.py | 0 | DÙNG | db/listing_defaults.py | 2/2 | 2 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| listing_duplicate_holds | db/listing_dupupdate.py | 0 | DÙNG | db/core.py, db/listing_dupupdate.py | 15/14 | 25 | 0 dòng trên staging (tính năng chưa có dữ liệu); 8 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| listing_change_ctx | db/listing_history.py | 0 | DÙNG | db/listing_history.py | 3/5 | 2 | 0 dòng trên staging (tính năng chưa có dữ liệu); 3 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| listing_changes | db/listing_history.py | 0 | DÙNG | db/listing_history.py | 1/1 | 13 | 0 dòng trên staging (tính năng chưa có dữ liệu); 3 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| tg_events | db/listings.py | 3 | DÙNG | db/core.py | 4/8 | 42 | 10 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| tg_listings | db/listings.py | 1 | DÙNG | db/core.py, scripts/dev/photo_measure/test_measure.py | 32/127 | 461 | hàm ghi không ai gọi: dedupe_stored_highlights, test_real_kh, test_shoot_en; hàm đọc không ai gọi: dedupe_stored_highlights, detect_amenity_gaming, listings_created; 63 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| web_photo_hashes | db/listings.py | 0 | DÙNG | db/core.py | 1/1 | 3 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| match_requests | db/match.py | 0 | DÙNG | db/core.py | 16/39 | 116 | 0 dòng trên staging (tính năng chưa có dữ liệu); 14 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| match_responses | db/match.py | 0 | DÙNG | db/core.py | 13/58 | 79 | 0 dòng trên staging (tính năng chưa có dữ liệu); 18 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| match_slot_history | db/match.py | 0 | DÙNG | db/core.py | 1/2 | 12 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| match_waitlist | db/match.py | 0 | DÙNG | db/core.py | 3/1 | 21 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| near_invites | db/near_match.py | 0 | DÙNG | db/renter.py | 1/2 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| match_notifications | db/notify.py | 0 | DÙNG | db/core.py | 1/5 | 12 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| outbox_notifications | db/notify.py | 17 | DÙNG | db/core.py | 13/6 | 93 | hàm ghi không ai gọi: release_notification; 7 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| ops_action_log | db/ops_act.py | 0 | DÙNG | db/ops_act.py | 1/1 | 8 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| ops_events | db/ops_events.py | 14 | DÙNG | db/ops_events.py | 3/3 | 29 | 40 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| pair_events | db/pair_events.py | 0 | DÙNG | db/pair_events.py | 1/5 | 68 | 0 dòng trên staging (tính năng chưa có dữ liệu); 80 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| paste_drafts | db/paste_drafts.py | 0 | DÙNG | db/core.py, scripts/dev/tgtrial/test_grade_run.py | 15/15 | 189 | hàm ghi không ai gọi: remove_photo_from_drafts; 0 dòng trên staging (tính năng chưa có dữ liệu); 195 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| paste_expiry_notice | db/paste_drafts.py | 0 | DÙNG | db/paste_drafts.py | 1/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| paste_photo_holds | db/paste_drafts.py | 0 | DÙNG | db/core.py, scripts/dev/tgtrial/test_grade_run.py | 13/12 | 39 | hàm ghi không ai gọi: remove_photo_from_holds; 0 dòng trên staging (tính năng chưa có dữ liệu); 7 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| pending_album_photos | db/pending_albums.py | 0 | DÙNG | db/pending_albums.py | 3/3 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| pending_asks | db/pending_asks.py | 6 | DÙNG | db/pending_asks.py | 8/9 | 7 | hàm ghi không ai gọi: close_kinds; hàm đọc không ai gọi: skipped_refs; 11 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| photo_embed_queue | db/photo_embeddings.py | 9 | DÙNG | db/photo_embeddings.py | 4/2 | 0 | hàm đọc không ai gọi: queue_counts; 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| photo_embeddings | db/photo_embeddings.py | 9 | DÙNG | db/photo_embeddings.py | 1/3 | 8 | hàm đọc không ai gọi: list_embeddings; 18 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| photo_upload_retries | db/photo_retry.py | 0 | DÙNG | db/photo_retry.py | 3/3 | 1 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| pilot_bug_reports | db/pilot_bugs.py | 1 | DÙNG | db/pilot_bugs.py | 4/6 | 7 | hàm đọc không ai gọi: open_counts; 3 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| pilot_group_drafts | db/pilot_bugs.py | 0 | DÙNG | db/pilot_bugs.py | 3/1 | 6 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| bot_reply_log | db/pilot_log.py | 37 | DÙNG | db/pilot_log.py | 1/3 | 3 | 8 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| pilot_errors | db/pilot_log.py | 3 | DÙNG | db/pilot_log.py | 1/5 | 6 | 12 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| quiet_photo_holds | db/quiet_photos.py | 0 | DÙNG | db/quiet_photos.py | 2/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| rate_hits | db/rate_limit.py | 33 | DÙNG | db/rate_limit.py | 5/1 | 3 | 3 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| desc_ai_calls | db/rawdesc.py | 0 | CHỈ GHI | db/core.py | 1/2 | 10 | hàm đọc không ai gọi: _already_called, _today_calls; 3 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| read_counts | db/read_counts.py | 4 | DÙNG | db/read_counts.py | 2/1 | 7 | 7 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| referral_rewards | db/referral.py | 0 | DÙNG | db/core.py | 1/2 | 20 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| referrals | db/referral.py | 0 | DÙNG | db/core.py | 3/3 | 22 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| listing_refresh_log | db/refresh.py | 0 | DÙNG | db/core.py | 1/2 | 24 | 0 dòng trên staging (tính năng chưa có dữ liệu); 5 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| reminder_log | db/remindlog.py | 4 | DÙNG | db/core.py | 11/7 | 48 | 8 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_ai_calls | db/renter.py | 0 | CHỈ CÓ HÀM CHẾT | db/renter.py | 1/2 | 15 | [đã xác minh tay] record_ai_call/count_ai_calls chỉ có def, không gọi ngoài tests |
| renter_contact_share | db/renter.py | 0 | DÙNG | db/renter.py | 4/2 | 11 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| renter_drafts | db/renter.py | 0 | DÙNG | db/renter.py | 6/2 | 34 | 0 dòng trên staging (tính năng chưa có dữ liệu); 3 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_migrate_mark | db/renter.py | 1 | DÙNG | db/renter.py | 1/1 | 0 |  |
| renter_offer_codes | db/renter.py | 0 | DÙNG | db/renter.py | 1/15 | 12 | 0 dòng trên staging (tính năng chưa có dữ liệu); 4 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_page_events | db/renter.py | 0 | DÙNG | db/renter.py | 2/1 | 13 | hàm ghi không ai gọi: record_page_event; 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_phone_notice | db/renter.py | 0 | DÙNG | db/renter.py | 1/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| renter_requests | db/renter.py | 0 | DÙNG | db/renter.py | 23/97 | 144 | hàm ghi không ai gọi: update_request_fields; hàm đọc không ai gọi: count_ai_calls, update_request_fields; 0 dòng trên staging (tính năng chưa có dữ liệu); 35 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_shadow_runs | db/renter.py | 0 | CHỈ CÓ HÀM CHẾT | db/renter.py | 1/0 | 13 | [đã xác minh tay] record_shadow_run chỉ có def, không nơi nào gọi ngoài tests |
| renter_suggestion_pages | db/renter.py | 0 | DÙNG | db/renter.py | 2/3 | 14 | hàm ghi không ai gọi: create_suggestion_page; 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_wants_backfilled | db/renter.py | 0 | DÙNG | db/renter.py | 1/1 | 5 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| card_reply_log | db/reply_log.py | 0 | DÙNG | db/reply_log.py | 3/2 | 3 | [đã xác minh tay] dùng thật (reply_log.py) |
| business_cards | db/secretary.py | 0 | DÙNG | db/secretary.py | 11/5 | 25 | 0 dòng trên staging (tính năng chưa có dữ liệu); 4 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| business_connections | db/secretary.py | 0 | DÙNG | db/secretary.py | 2/3 | 12 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| business_inbox | db/secretary.py | 0 | DÙNG | db/secretary.py | 7/2 | 13 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| business_optout | db/secretary.py | 0 | DÙNG | db/secretary.py | 4/2 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| send_queue | db/send_queue.py | 0 | DÙNG | db/renter.py | 33/18 | 196 | [đã xác minh tay] dùng thật nhiều nơi |
| settings | db/settings.py | 5 | DÙNG | db/core.py, db/settings.py | 2/6 | 661 | 463 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| settings_audit | db/settings.py | 64 | DÙNG | db/core.py, db/settings.py | 1/3 | 10 | 4 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| listing_reports | db/share.py | 0 | DÙNG | db/core.py | 3/9 | 23 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| report_penalties | db/share.py | 0 | DÙNG | db/core.py | 4/3 | 38 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| share_booking_locks | db/share.py | 0 | CHỈ GHI | db/core.py | 3/0 | 6 | [đã xác minh tay] KHÔNG chết: bảng khoá, INSERT-xung-đột + DELETE, không cần SELECT |
| share_bookings | db/share.py | 0 | DÙNG | db/core.py | 9/22 | 69 | 0 dòng trên staging (tính năng chưa có dữ liệu); 26 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| share_pages | db/share.py | 0 | DÙNG | db/core.py | 8/17 | 77 | 0 dòng trên staging (tính năng chưa có dữ liệu); 14 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| listing_softreq | db/softreq.py | 0 | DÙNG | db/softreq.py | 1/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| spam_events | db/spam.py | 0 | DÙNG | db/core.py | 4/4 | 20 | [đã xác minh tay] dùng thật (spam.py, ops_signals_ai) |
| spam_strikes | db/spam.py | 0 | DÙNG | db/core.py | 10/9 | 56 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| stale_review_rounds | db/stale_review.py | 0 | DÙNG | db/stale_review.py | 7/2 | 30 | hàm ghi không ai gọi: delete_broker, purge_expired; 0 dòng trên staging (tính năng chưa có dữ liệu); 4 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| summary_card_listing_links | db/summary_links.py | 1 | DÙNG | db/core.py, db/summary_links.py | 1/3 | 8 |  |
| support_events | db/support.py | 6 | DÙNG | db/support.py | 1/7 | 7 | 6 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| support_tickets | db/support.py | 2 | DÙNG | db/support.py | 2/12 | 9 | 7 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| trial_usage | db/trial.py | 0 | DÙNG | db/core.py | 4/3 | 18 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| viewings | db/viewings.py | 0 | DÙNG | db/core.py | 4/54 | 797 | 0 dòng trên staging (tính năng chưa có dữ liệu); 440 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| wa_links | db/whatsapp.py | 1 | DÙNG | db/whatsapp.py | 2/3 | 4 | 5 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| wa_pairing_codes | db/whatsapp.py | 1 | DÙNG | db/whatsapp.py | 3/3 | 3 | 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| zalo_links | db/zalo.py | 1 | DÙNG | db/zalo.py | 2/3 | 8 | 4 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| zalo_pairing_codes | db/zalo.py | 1 | DÙNG | db/zalo.py | 3/1 | 1 | 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| draft_nudges | intake/review_queue.py | 0 | DÙNG | db/paste_drafts.py | 1/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| renter_broker_review | renter/broker_review.py | 0 | DÙNG | db/renter.py | 3/8 | 11 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_deal_checks | renter/renter_deal_check.py | 0 | DÙNG | db/renter.py | 1/3 | 14 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_debrief | renter/renter_debrief.py | 0 | DÙNG | db/renter.py | 3/27 | 142 | 0 dòng trên staging (tính năng chưa có dữ liệu); 58 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_debrief_closed | renter/renter_debrief.py | 0 | DÙNG | db/renter.py | 1/7 | 3 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_note_wait | renter/renter_debrief.py | 0 | DÙNG | db/renter.py | 3/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu) |
| renter_home_states | renter/renter_followup.py | 0 | DÙNG | db/renter.py | 2/6 | 16 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_page_seen | renter/renter_hub.py | 0 | DÙNG | db/renter.py | 1/1 | 7 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_notice_log | renter/renter_listing_watch.py | 0 | DÙNG | db/renter.py | 9/9 | 6 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_message_queue | renter/renter_notify.py | 0 | DÙNG | db/renter.py | 20/20 | 67 | 0 dòng trên staging (tính năng chưa có dữ liệu); 9 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_offer_skips | renter/renter_offers.py | 0 | DÙNG | db/renter.py | 3/4 | 11 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_ask_prices | renter/renter_schedule.py | 0 | DÙNG | db/renter.py | 6/10 | 37 | 0 dòng trên staging (tính năng chưa có dữ liệu); 4 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_availability | renter/renter_schedule.py | 0 | DÙNG | db/renter.py | 3/8 | 9 | 0 dòng trên staging (tính năng chưa có dữ liệu); 2 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_contact_intents | renter/renter_schedule.py | 0 | DÙNG | db/renter.py | 20/99 | 38 | hàm đọc không ai gọi: revoke_all; 0 dòng trên staging (tính năng chưa có dữ liệu); 6 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| renter_shortlist | renter/renter_schedule.py | 0 | DÙNG | db/renter.py | 11/42 | 32 | 0 dòng trên staging (tính năng chưa có dữ liệu); 5 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| write_keys | webapp/server.py | 2 | DÙNG | db/core.py | 6/2 | 15 |  |
| wa_batch_listing | whatsapp_bridge/state.py | 0 | CHỈ CÓ HÀM CHẾT | whatsapp_bridge/state.py | 1/2 | 0 | [đã xác minh tay] record_listing/listing_for_batch chỉ có def; bridge.py không gọi |
| wa_bridge_state | whatsapp_bridge/state.py | 0 | DÙNG | whatsapp_bridge/state.py | 1/2 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| wa_outbox | whatsapp_bridge/state.py | 0 | DÙNG | whatsapp_bridge/state.py | 3/1 | 0 | 0 dòng trên staging (tính năng chưa có dữ liệu); 1 chỗ nhắc khác (chuỗi/danh sách, không chắc) |
| wa_pending | whatsapp_bridge/state.py | 0 | CHỈ ĐỌC | whatsapp_bridge/state.py | 3/2 | 0 | [đã xác minh tay] put/get/pop_pending chỉ có def trong whatsapp_bridge/state.py; bridge.py không gọi |

## Bảng nghi chết
Không đề xuất xoá, chỉ ghi nhận. Tất cả đều 0 dòng trừ khi nêu khác.

- `renter_shadow_runs` (0 dòng): [đã xác minh tay] record_shadow_run chỉ có def, không nơi nào gọi ngoài tests. Nhãn: **đã xác minh** (đọc code/grep tay).
- `renter_ai_calls` (0 dòng): [đã xác minh tay] record_ai_call/count_ai_calls chỉ có def, không gọi ngoài tests. Nhãn: **đã xác minh** (đọc code/grep tay).
- `wa_pending` (0 dòng): [đã xác minh tay] put/get/pop_pending chỉ có def trong whatsapp_bridge/state.py; bridge.py không gọi. Nhãn: **đã xác minh** (đọc code/grep tay).
- `wa_batch_listing` (0 dòng): [đã xác minh tay] record_listing/listing_for_batch chỉ có def; bridge.py không gọi. Nhãn: **đã xác minh** (đọc code/grep tay).
- `intake_batches` (0 dòng): [đã xác minh tay] chỉ có CREATE + DELETE purge (intake_events.py:74), không INSERT nào trong code. Nhãn: **đã xác minh** (đọc code/grep tay).
- `deal_review_flags` (0 dòng): [đã xác minh tay] có INSERT (deal_outcome.py:365) nhưng review_flags() không ai gọi. Nhãn: **đã xác minh** (đọc code/grep tay).
- `pilot_mode_audit` (1 dòng) và `desc_ai_calls` (0 dòng): chỉ có ghi trong code sản phẩm (`pilot_mode_audit` chỉ được tham chiếu thêm trong `deploy/vps/pilot_reset_staging.sh`; `desc_ai_calls` đọc trong `db/rawdesc.py`). Đây là nhật ký/đối soát, không phải chết. Nhãn: **theo script**, chưa kiểm tay.
- Mẫu hình «có thể chết» khác: bảng loại DÙNG nhưng 0 dòng (107 bảng) chỉ là tính năng chưa chạy trên staging, KHÔNG phải chết. Nhãn: **thiếu bằng chứng** về việc tính năng có được bật ở prod hay không.

Đã kiểm tay (đọc code thật): renter_shadow_runs, renter_ai_calls, wa_pending, wa_batch_listing, intake_batches, deal_review_flags, bot_user_state, share_booking_locks, bridge_sessions, card_reply_log, send_queue, spam_events (12 bảng). Chưa kiểm tay: 154 bảng còn lại, phân loại theo script.

## Lưu ý cho việc chép DB staging -> prod
- Staging hiện chỉ có 51 bảng có dữ liệu; phần lớn là dữ liệu thử của 2 tài khoản thử, không phải dữ liệu môi giới thật. Khanh chốt 07/12 (thay ý «DB prod mới trống» 05/12): lúc cắt sẽ CHÉP DB staging sang prod (kế hoạch `prod-launch-2026-12-07.md` mục 4). Vì vậy các nhóm ở trên áp dụng thật: script chép phải so số dòng mọi bảng và xử lý riêng nhóm nhật ký/hàng chờ.
- Dữ liệu thật của môi giới/khách cần giữ nguyên nếu có chép: `brokers`, `broker_consent`, `broker_terms_acceptance`, `consent_texts`, `broker_page_meta`, `broker_listing_default_offers`, `write_keys`, `tg_listings`, `album_listing_links`, `summary_card_listing_links`, `support_tickets`, `pilot_bug_reports`, `wa_links`/`zalo_links` (liên kết cầu, kèm `*_pairing_codes` có hạn dùng ngắn), `kho_*` (kho tin: `kho_entry_aliases`, `kho_source_snapshots`, `kho_source_snapshot_ids`, `kho_review_meta`, `kho_salts`; `kho_salts` là muối băm, đổi là hỏng khớp), `photo_embeddings`.
- Bảng cấu hình: `settings`, `pilot_mode` (+`pilot_mode_audit`), `ai_health`, `cred_probe`: không chép nguyên; prod có cài đặt riêng (cổng nhóm, trần AI, chế độ pilot).
- Nhật ký/hàng chờ nên xử lý riêng, không chép: `outbox_notifications` (17 dòng — chép sang prod có thể gửi lại tin cũ cho người thật), `bridge_relay_out` (22), `photo_embed_queue` (9), `send_queue`, `pending_asks` (6), `rate_hits` (33, hết hạn nhanh), `bot_heartbeat`, `bot_user_state` (trạng thái hội thoại PTB), `read_counts`, `ops_alerts`/`ops_events`/`ops_counters`, `kho_events` (94), `intake_events`, `settings_audit` (64), `bot_reply_log` (37, lưu 30 ngày), `tg_events`, `support_events`, `reminder_log`, `pilot_errors`, `pilot_round_usage`, `renter_migrate_mark`, `ai_calls`, `bridge_source`, `bridge_link_reminders`.
- Trước khi chép: dừng bot ghi vào DB (tránh chép giữa lúc ghi) và dùng sao lưu SQLite nhất quán (`.backup`), không chép tệp thô khi có tệp -wal. Nhãn: **chưa kiểm** tệp wal trên VPS.
- `bridge_sessions` có đoạn migration DROP + tạo lại trong `db/bridge.py` (dòng ~120): bảng cũ/mới khác schema nếu chép chéo phiên bản code.
