# V3CUT Bước 0 — cổng "nút bot theo công tắc" (Opus viết, 27/11/2026)

cwd: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\v3-leftovers-51d7c0`, nhánh `claude/v3-cutover-step01`. KHÔNG commit. Báo cáo tiếng Việt ≤ 40 dòng.
Không chạy code app ngoài pytest (setUp có thể xoá DB thật). Không chạy cả bộ, không `-n 4` cả bộ; chỉ chạy các tệp của mình.
Bối cảnh: `docs/design/v3-cutover-plan-2026-11-26.md` mục 2 (đoạn "Đo thêm"), 3.1, 3.5, phụ lục C. Khanh quyết 27/11 chuyển mini app môi giới sang v3
bằng công tắc `WEBAPP_UI` (core/config.py:88, mặc định v2); bot khách thuê VẪN ghim v2 (không đụng renter/* và test_webapp_ui_prefix::test_renter_calls_pin_v2).

CHỈ sửa: tests/test_bot_menu.py, tests/test_button_cap.py, tests/test_listing_manage_parity.py, tests/test_miniapp_cleanup.py, tests/test_morning_brief.py,
và tệp mới tests/test_v3_cutover_step0.py. Codex đang sửa code song song (db/kho_age.py, db/kho_review.py, account/ops_signals_data.py,
webapp/static/v3/index.html, trang v3 /tools, bản đồ trang) — đừng sửa các tệp đó.

Hiện trạng đo 27/11 (WEBAPP_UI=v3, 9 tệp, -n 4): 8 đỏ, 167 xanh —
test_button_cap::test_list_overflow_uses_exact_web_pages_and_paste_choices_are_kept; test_bot_menu::test_direct_mini_app_buttons_use_the_v2_routes;
test_bot_menu::test_post_init_sets_short_commands_and_menu_button_despite_an_error; test_listing_manage_parity::ListingManageParity::test_owned_edit_menu_has_full_mini_app_editor_button;
test_miniapp_cleanup::TestMiniAppCleanup::test_old_view_urls_redirect_to_v2_and_keep_parameters; test_miniapp_cleanup::TestMiniAppCleanup::test_bot_links_use_the_single_v2_helper;
test_morning_brief::test_today_matches_shared_items_and_buttons_have_six_three_limits; test_morning_brief::test_all_web_app_buttons_use_registered_mini_app_routes.

Việc:
1. Viết lại 8 test trên để đúng ở CẢ HAI giá trị: kỳ vọng tiền tố lấy từ công tắc (vd parametrize v2/v3 bằng monkeypatch `config.WEBAPP_UI`, hoặc đọc giá trị
   đang đặt), không viết cứng "/v2". Giữ nguyên ý mỗi test (đúng route, đúng tham số, một hàm dựng link chung, giới hạn 6/3...). Không xoá/skip/xfail, không bỏ assert.
   Mỗi test đổi: docstring/ghi chú 1 dòng căn cứ (Khanh 27/11 chuyển v3 qua công tắc; kế hoạch v3-cutover-plan-2026-11-26).
   `test_all_web_app_buttons_use_registered_mini_app_routes`: đọc tới cơ chế trước — bảng route "đã đăng ký" của test lấy từ đâu? Nếu v3 thiếu route mà bot
   gửi ra thật → đó là LỖI CODE, ghi rõ route nào, đừng nới test; nếu bảng chỉ đọc router v2 → cho nó đọc bảng route của tiền tố đang bật.
2. Tệp mới tests/test_v3_cutover_step0.py (test chấp nhận cho việc Codex đang làm; đỏ tới khi Codex xong là đúng):
   a. Đường dẫn admin bot ops: với WEBAPP_UI=v2 link kho_age/kho_review (tin báo + ops_signals_data) chứa "/v2/admin/khoage", "/v2/admin/khoreview";
      với v3 chứa "/v3/admin/...". Công tắc đọc lúc gọi (đổi monkeypatch sau khi import vẫn có hiệu lực). Đọc code thật để gọi đúng hàm dựng link.
   b. `/v3/tools` (Playwright 390x844, dùng thế giới bịa + open_page của tests/acceptance/v3rest/test_v3rest_fix.py qua importlib như tests/acceptance/v3left/test_v3left.py):
      mở /v3/tools → URL cuối là /v3/listings, thấy màn Quản lý căn, không lỗi console, history không còn /tools (BackButton không quay lại /tools).
   c. `webapp/static/v3/index.html` không còn nạp `/static/v2/pages-tools.js`.
   d. Công tắc ở cả hai giá trị: test_renter_calls_pin_v2 vẫn xanh khi WEBAPP_UI=v3 (bot khách thuê ghim v2).
   Mỗi test ≤ 30 giây.
3. Chạy: 9 tệp (test_bot_menu, test_btnfit, test_button_cap, test_listing_manage_parity, test_miniapp_cleanup, test_morning_brief, test_renter_menu,
   test_required_listing_specs, test_webapp_ui_prefix) `-n 4` với `$env:WEBAPP_UI='v2'` và `'v3'` (PowerShell) → mục tiêu 0 đỏ cả hai; tests/test_v3_cutover_step0.py → ghi đỏ/xanh từng test.
   Đột biến: cho một test đã viết lại trỏ cứng "/v2" trong code sản phẩm tạm (vd core/utils.webapp_url bỏ qua công tắc) → test phải đỏ; trả lại.
Giới hạn ≤ 100 lượt công cụ. Đọc tệp lớn theo đoạn. Báo: test nào đổi, căn cứ, số đỏ/xanh ở v2 và v3, kết quả đột biến, lỗi code phát hiện (nếu có).
