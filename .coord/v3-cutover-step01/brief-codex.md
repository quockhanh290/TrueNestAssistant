# V3CUT Bước 0 — đề bài Codex (27/11/2026)

cwd: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\v3-leftovers-51d7c0`, nhánh `claude/v3-cutover-step01` (từ origin/main 55562600).
Đọc `D:\TrueNest\codex_rules.md` (kể cả R20b: KHÔNG chạy cả bộ, không `-n 4` cả bộ). Báo cáo tiếng Việt ≤ 40 dòng. KHÔNG commit.
Bối cảnh: `docs/design/v3-cutover-plan-2026-11-26.md` mục 3.2, 4 (Bước 0), phụ lục A. Khanh quyết 27/11 chuyển mini app môi giới sang v3.

CHỈ được sửa: `db/kho_age.py`, `db/kho_review.py`, `account/ops_signals_data.py`, `webapp/static/v3/index.html`, tệp trang v3 cần cho mục 2,
`docs/design/v3-page-map-2026-11-23.md`. KHÔNG sửa test nào (Opus đang viết cổng ở tests/test_bot_menu.py, test_button_cap.py,
test_listing_manage_parity.py, test_miniapp_cleanup.py, test_morning_brief.py, tests/test_v3_cutover_step0.py — R21).
CẤM: renter/*, bot khách thuê, tests/acceptance/renterui1, tests/acceptance/xbfix, tests/test_matching_ranges.py, tests/acceptance/v3_schedule_2026_11_25.

1. Hai đường dẫn admin của bot ops theo công tắc: `db/kho_age.py:31 KHOAGE_PATH = "/v2/admin/khoage"`, `db/kho_review.py:29 REVIEW_PATH = "/v2/admin/khoreview"`
   (dùng ở kho_age.py:183, kho_review.py:624, account/ops_signals_data.py:42). Dựng tiền tố từ `config.WEBAPP_UI` LÚC GỌI (không lúc nạp module),
   tốt nhất qua cùng hàm `core.utils.webapp_url` hoặc một hàm nhỏ dùng chung; giữ tên hằng nếu nơi khác import (grep cả tests/ để biết ai đọc;
   nếu test đọc hằng thì giữ hằng tương thích, vd hằng là phần đuôi "/admin/khoage" + hàm path()). WEBAPP_UI=v2 → y như cũ; v3 → "/v3/admin/...".
   Kiểm `/v3/admin/khoage` và `/v3/admin/khoreview` có route trong v3 (grep webapp/static/v3); thiếu thì DỪNG báo.
2. `/v3/tools`: Khanh bỏ trang Công cụ 23/11 (TOOLSREGROUP 6a746ab9). Trong v3: route `/tools` chuyển về Quản lý căn (`/listings`, thay thế lịch sử,
   không để BackButton quay lại /tools). Bỏ nạp `/static/v2/pages-tools.js` khỏi `webapp/static/v3/index.html` (dòng ~99 và tên trong BROKER_ONLY nếu chỉ
   dành cho tệp đó) CHỈ KHI không route v3 nào còn cần route/hàm do tệp đó đăng ký: liệt kê mọi `App.route(` trong v2/pages-tools.js và với mỗi route
   ghi v3 đã có bản riêng chưa (grep v3). Route nào v3 chưa có bản riêng mà vẫn mở được từ v3 → DỪNG báo danh sách, đừng bỏ.
3. Bản đồ trang `docs/design/v3-page-map-2026-11-23.md`: sửa cho khớp code thật (đọc router/route v3): câu "v3 chạy song song v2", luật "hub 5 dòng" (lệch),
   các hàng trỏ /tools, và hàng 12, 16, 54, 55 theo kế hoạch mục 3.2.4. Mỗi sửa ghi 1 dòng căn cứ (commit/quyết định). Không sửa CLAUDE.md.

Kiểm (dán lệnh + dòng kết quả): `python -m pytest tests/test_kho_age*.py tests/test_kho_review*.py tests/test_ops* -q -p no:cacheprovider` (tệp nào có);
`python -m pytest tests/test_v3_*.py -n 4 -q -p no:cacheprovider`; tầng nhanh (lệnh trong CLAUDE.md, PowerShell); `grep -n "/v2/admin" db account` rỗng; `git status --short`.
