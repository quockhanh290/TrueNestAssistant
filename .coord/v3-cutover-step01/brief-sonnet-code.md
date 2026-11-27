# V3CUT Bước 0 — code (Sonnet, 27/11/2026; Khanh: "Giao sonnet làm cho xong đi ko chờ codex nữa")

cwd: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\v3-leftovers-51d7c0`, nhánh `claude/v3-cutover-step01`. KHÔNG commit. Báo cáo tiếng Việt ≤ 40 dòng. ≤ 100 lượt công cụ.
Không chạy code app ngoài pytest. Không chạy cả bộ, không `-n 4` cả bộ (chỉ `-n 4` trên nhóm tệp nêu dưới). Đọc tệp lớn theo đoạn.

CHỈ được sửa: `db/kho_review.py`, `db/kho_age.py`, `account/ops_signals_data.py`, `webapp/static/v3/index.html`, `webapp/static/v3/pages-tools3.js`
(hoặc `webapp/static/v3/pages-listings.js` nếu route /tools hợp đặt ở đó hơn — chọn MỘT), `docs/design/v3-page-map-2026-11-23.md`.
KHÔNG sửa test nào (test chấp nhận do Opus viết: `tests/test_v3_cutover_step0.py` + 5 tệp test cổng đã sửa trong cây). KHÔNG đụng renter/*,
tests/acceptance/renterui1, tests/acceptance/xbfix, tests/test_matching_ranges.py, tests/acceptance/v3_schedule_2026_11_25, `.coord/v3-cutover-step01/sweep/`, `ui/`.

Đặc tả (Opus viết, để `tests/test_v3_cutover_step0.py` xanh):
1. `db/kho_review.py`: thêm `webapp_path(path)` trả `"/" + config.WEBAPP_UI + "/" + path.lstrip("/")`, đọc công tắc LÚC GỌI, giá trị lạ → v2
   (xem `core/config.py:88`, `core/utils.py:25`; dùng lại logic chọn tiền tố của `core/utils.webapp_url` nếu có hàm tách được, đừng nhân đôi luật).
2. `REVIEW_PATH = "/admin/khoreview"`; `digest_due` (~dòng 624) ghép `base.rstrip("/") + webapp_path(REVIEW_PATH)`.
3. `db/kho_age.py`: `KHOAGE_PATH = "/admin/khoage"`; `_notify_holds` (~dòng 183) ghép bằng `kho_review.webapp_path(KHOAGE_PATH)`.
4. `account/ops_signals_data._kho_review_url` (~dòng 42): dùng `kho_review.webapp_path(kho_review.REVIEW_PATH)`.
5. Grep mọi nơi đọc `REVIEW_PATH`/`KHOAGE_PATH` (cả tests/): `tests/acceptance/khoreview` mong `/v2/...` ở mặc định v2 — vẫn phải như trước
   (lưu ý test_age/test_pair khoreview đã đỏ sẵn trên main trước lượt này: so số đỏ TRƯỚC và SAU, không được tăng).
6. `webapp/static/v3/index.html`: bỏ nạp `/static/v2/pages-tools.js` (và tên trong BROKER_ONLY nếu chỉ dành cho tệp đó). Trước khi bỏ: liệt kê mọi
   `App.route(` trong `webapp/static/v2/pages-tools.js`, với mỗi route ghi v3 đã có bản riêng chưa; route nào v3 chưa có mà vẫn mở được từ v3 → DỪNG báo.
7. Route v3 `/tools` → `/listings` bằng thay thế lịch sử (`App.replace` hoặc tương đương có sẵn trong router), không thêm mục lịch sử, không lỗi console.
   `/tools/templates*`, `/tools/marketing` v3 vẫn chạy.
8. Bản đồ trang: `/tools` thành lối chuyển hướng (căn cứ TOOLSREGROUP 6a746ab9, Khanh 23/11); sửa câu "v3 chạy song song v2" (Khanh 27/11 chuyển v3
   qua công tắc WEBAPP_UI, kế hoạch docs/design/v3-cutover-plan-2026-11-26.md), luật "hub 5 dòng" và các hàng 12, 16, 54, 55 theo kế hoạch mục 3.2.4 —
   chỉ sửa khi đã đọc code thật thấy lệch; mỗi sửa 1 dòng căn cứ.

Kiểm (dán lệnh + dòng kết quả):
- `python -m pytest tests/test_v3_cutover_step0.py -q -p no:cacheprovider` → 7/7 xanh.
- 9 tệp `tests/test_bot_menu.py tests/test_btnfit.py tests/test_button_cap.py tests/test_listing_manage_parity.py tests/test_miniapp_cleanup.py tests/test_morning_brief.py tests/test_renter_menu.py tests/test_required_listing_specs.py tests/test_webapp_ui_prefix.py` `-n 4` với `$env:WEBAPP_UI='v2'` và `'v3'` (PowerShell) → 0 đỏ cả hai.
- `python -m pytest tests/acceptance/khoreview -q -p no:cacheprovider` trước và sau (số đỏ không tăng); `tests/test_kho*.py tests/test_ops*.py` (tệp nào có).
- `python -m pytest tests/test_v3_*.py -n 4 -q -p no:cacheprovider` → 0 đỏ.
- Tầng nhanh (PowerShell): `python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ })` → 0 đỏ.
- `git grep -n "/v2/admin" -- db account` rỗng; `git status --short`.
Chạy lệnh dài thì chạy nền rồi chờ thông báo, không sleep.
