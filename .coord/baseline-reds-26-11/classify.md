# 8 test đỏ nền trên main 40833329 — phân loại (B1, 26/11/2026)

Chạy lẻ từng test trên nhánh `claude/baseline-reds-26-11` (từ 40833329): cả 8 đều đỏ (`run1.txt`).

| # | Test | Loại | Căn cứ | Việc |
|---|------|------|--------|------|
| 1 | test_api_reads::test_enriched_reads_..._side_effect_free | A (thế giới test chậm hơn code) | PENDVIEW a6343c69 (23/11) cho trang chính đọc yêu cầu của khách thuê: `db/today.py:_pending_viewing_count` → `renter.pending_viewing_requests` → `renter._ensure` → migrate. DB tạm của test chưa có lược đồ khách thuê nên GET /api/today **tạo 28 bảng** (lead_rounds, near_invites, renter_* …), chỉ ghi đúng 1 dòng mốc `renter_migrate_mark`; 0 bảng có sẵn bị đổi (đo bằng `test_probe_today.py`). DB thật đã migrate lúc khởi động nên GET không ghi gì. | Sửa test: migrate lược đồ khách thuê trước khi chụp `before` (như DB thật). Không sửa db/renter.py (vùng khách thuê đang có phiên khác). |
| 2 | test_bridge_qa2_23_11::test_first_answer_offers_default_once_... | ĐỂ LẠI | Test chấp nhận viết đỏ trước code (fa974a09 "BRIDGEQA2 … 10 test chấp nhận (đỏ)"); code nằm ở bridge_save / tệp cầu Zalo — tệp cầu bị cấm trong lượt này (phiên cầu đang sửa). | Không đụng. |
| 3 | test_pron_check::test_product_python_sources_have_no_pronoun_rows | B (code sai) | Luật PRONOUN-1 (f677b207, chủ dự án 21/10 + 23/10): tin gửi môi giới dùng từ môi giới chọn (`broker_pronoun`), cổng quét giữ vĩnh viễn. Hai câu mới vi phạm: `renter/feat_renter_dispatch.py:65` "anh/chị" (d6fcee72, 24/11) và `db/today.py:247` "chờ bạn xác nhận" (a6343c69, 23/11; dòng trên cùng hàm đã dùng `who = broker_pronoun`). | Sửa code: dùng `broker_pronoun`. |
| 4–5 | test_v3_gap::test_profile_tiles_gap_to_next_row[dark/light] | A | TOOLSREGROUP 6a746ab9 (23/11) bỏ dòng "Đã chốt tháng này" khỏi /profile; phần tử kế ô số liệu nay là tiêu đề nhóm "Điểm uy tín" (bản kế hoạch chuyển v3, docs/design/v3-cutover-plan-2026-11-26.md dòng 39). | Sửa test: đo khoảng cách tới phần tử kế mới, vẫn phải > 0 (ý gốc "không dính thẻ"). |
| 6 | test_v3_qa1::test_c2_viewing_detail_keeps_three_level_buttons[v4] | A | PENDVIEW a6343c69 (23/11) thêm "Ghi phản hồi" (cấp nhẹ) + "Ghi deal" (cấp chính) cho buổi xem đã xong; bản đồ trang dòng 30b. | Sửa test: bộ nút v4 thêm hai nút này. |
| 7 | test_v3_qa1::test_q1_clients_nav_group_rows | A | TOOLSREGROUP 6a746ab9 + 33562b4c: nhóm Quản lý khách đổi hàng (Deal và hoa hồng, Mẫu tin nhắn, Yêu cầu đang tìm); bản đồ trang dòng 17. | Sửa test: danh sách hàng theo bản đồ trang. |
| 8 | test_webapp_ui_prefix::test_renter_calls_pin_v2 | B | Bot khách thuê phải ghim `ui="v2"` (kế hoạch chuyển v3 dòng 52). `renter/feat_renter_dispatch.py:103` (d86adaa8, 24/11) gọi `webapp_url("/viewings", tab="pending")` thiếu `ui="v2"`. | Sửa code: thêm `ui="v2"`. |

Tổng: A 4 test (5 ca), B 2, để lại 1 (cầu).

## C phát sinh khi sửa mục 8 (hỏi điều phối 26/11)
Ghim `ui="v2"` cho nút /viewings ở `renter/feat_renter_dispatch.py` (dòng 104, 118) làm xanh `test_renter_calls_pin_v2` (1fb03faf, 23/11 00:26)
nhưng làm ĐỎ MỚI `tests/test_v3_pending_viewings.py::test_bot_chot_gio_button_opens_viewings_pending_tab` (PENDVIEW d7e93a21, Khanh 23/11 08:53),
test này đòi nút Chốt giờ đi theo WEBAPP_UI (v3). Hai test không cùng xanh được. Sự thật: `send_tick` chạy trong job của bot môi giới
(bot.py:306) và gửi tới chat môi giới; nút mở app môi giới. Đề xuất (b): test pin_v2 miễn tường minh hai nút /viewings gửi môi giới, bỏ ghim.

## 9. test_web_photo_upload::test_listing_codes_late_then_failure_has_chips_and_retry — chập chờn, lỗi đua trong test
Đỏ khi: `tests/test_web_photo_upload.py:175` `assert page.locator(".tn-form").count() == 1` → 0 (bản chạy `-n 4` trên 40833329).
Cơ chế (đo bằng `test_probe_form_race.py`, ghi mốc trong trang): trang v2 nạp ~25 tệp JS tuần tự bằng `await` trong script module
(`webapp/static/v2/index.html:152-175`), form chỉ được vẽ SAU khi nạp xong. Sau `goto(wait_until="domcontentloaded")` test đếm ngay, không chờ.
Số đo 8 lần: `.tn-form` có lúc DCL **0/8**; form xuất hiện sau DCL 35–373 ms (CPU thường) và 387–532 ms (CPU chậm ×6).
`count()` ngay sau DCL: CPU thường 3/4 lần thấy form (vì vòng hỏi của Playwright chậm hơn 35 ms), CPU ×6 **0/4**.
→ Test chỉ xanh khi Playwright chậm hơn trang; máy tải thì đỏ. Khác biệt 95345dfd ↔ 40833329 (webapp/api.py, server.py: route near +
initData ở /s/ booking) không chạm đường /v2/listings/new hay /api/listing-codes, /api/profile; 2/4 vs 4/4 là nhiễu tải, không phải route mới.
Sửa (test, giữ ý gốc "form không đứng chờ danh mục mã"): thay count ngay bằng `page.locator(".tn-form").wait_for(timeout=2000)` trước
`release.set()`: máy chủ giữ /api/listing-codes tới 3 s kể từ lúc trang gọi (sau DCL), nên form hiện trong 2 s vẫn chứng minh form vẽ khi mã còn
đang chờ. Không nới timeout chung, không đụng code sản phẩm.
Không đụng: renter/renter_schedule.py, tệp cầu, code giữ chỗ XBROKER2 (`_xbroker_item`), màn /v3/schedule.
