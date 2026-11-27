# V3CUT Bước 1 — máy quét route v3 môi giới 390px (Sonnet, 27/11/2026)

cwd: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\v3-leftovers-51d7c0`, nhánh `claude/v3-cutover-step01`. KHÔNG commit. Báo cáo tiếng Việt ≤ 40 dòng.
Không chạy code app ngoài pytest. Không DB thật. Chỉ tạo tệp trong `.coord/v3-cutover-step01/sweep/` và ảnh trong `ui/v3-cutover-sweep-2026-11-27/`.
Không sửa code sản phẩm hay test có sẵn (người khác đang sửa song song). Bối cảnh: `docs/design/v3-cutover-plan-2026-11-26.md` mục 1 + 4 Bước 1;
bản đồ trang `docs/design/v3-page-map-2026-11-23.md`; CLAUDE.md repo (4 trạng thái, BackButton).

Dựng một test pytest `.coord/v3-cutover-step01/sweep/test_sweep.py` (máy làm việc, người chỉ đọc tóm tắt):
- Thế giới bịa: tái dùng fixture `world` + `open_page` của `tests/acceptance/v3rest/test_v3rest_fix.py` qua importlib (xem cách làm ở
  `tests/acceptance/v3left/test_v3left.py`). Chromium 390x844, Telegram giả. Nếu cần thêm dữ liệu (deal, lịch xem, admin, bridge/zalo) thì tạo trong
  fixture của tệp mình bằng hàm db công khai, dữ liệu bịa.
- Danh sách route: TẤT CẢ route môi giới + admin đăng ký trong v3 (đọc `App.route(` trong webapp/static/v3/*.js và các v2/pages-*.js mà v3/index.html nạp;
  thay `:id` bằng id thật của thế giới). Ghi bảng route vào `routes.json`. Kế hoạch đếm 44 môi giới + 14 admin; số thật khác thì ghi số thật.
- Với mỗi route ghi vào `summary.md` (một dòng/route) và `summary.json`:
  1. Trắng: sau khi ổn định, `#app` không có chữ nhìn thấy hoặc chỉ có khung tải quá 6 s → TRẮNG.
  2. Lỗi console (`console.error`, `pageerror`), bỏ qua lỗi tải ảnh bản đồ ngoài.
  3. BackButton: Telegram giả ghi lại `BackButton.show/hide`; trang chính (hub) phải ẩn, mọi trang con phải hiện; bấm Back (gọi callback onClick đã đăng ký)
     → ghi URL sau khi bấm (không được ra trang trắng hay ra khỏi app).
  4. Nguồn route: bọc `App.route` (hoặc tương đương) bằng init_script để ghi tệp script đăng ký route đó (`document.currentScript.src`); route mở ra thuộc
     tệp `/static/v2/...` → cờ V2 (trừ lõi: platform/api2/router/ui2/forms/status-banner — ghi rõ danh sách lõi đã dùng).
  5. Ảnh 390x844 khung đầu: `ui/v3-cutover-sweep-2026-11-27/NN-<slug>.png` (NN = số thứ tự hai chữ số), sáng.
- Bốn trạng thái (đang tải, rỗng, lỗi mạng, hết phiên 401) cho các màn mới: V3REST 7 route (`/canxem`, `/canxem/:kind/:id`, `/send/clients`, `/clients`,
  `/clients/:id`, `/clients/:id/matches`, `/listings/:id/clients`), Cần xem bridge, dán bài, `/admin/zalo`: chặn API bằng `page.route` (treo / trả rỗng /
  abort / 401) và chụp `NN-<slug>-<trangthai>.png`.
- Thư mục `ui/v3-cutover-sweep-2026-11-27/chua-co-mau/`: chép ảnh của các màn CHƯA có mẫu duyệt (so với danh sách mẫu trong `ui/mock-v3-broker-2026-11-23/`
  và bản đồ trang; kể cả /admin/zalo), đánh số lại 01.., kèm `index.md` (số → route → ghi chú 1 dòng).
- Mỗi test ≤ 30 s (chia theo route bằng parametrize). Chạy: `python -m pytest .coord/v3-cutover-step01/sweep/test_sweep.py -n 4 -q -p no:cacheprovider`.
Đây là lượt nền (trước khi Codex sửa /v3/tools); điều phối sẽ chạy lại sau. Giới hạn ≤ 100 lượt công cụ.
Báo: số route, số TRẮNG / có lỗi console / Back sai / cờ V2 (liệt kê route), số ảnh, đường dẫn thư mục, thời gian chạy.
