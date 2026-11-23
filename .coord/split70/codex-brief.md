# Đề bài Codex — SPLIT70 (bài gom nhiều loại căn)

Worktree: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\intake-70-draftcount-c49cf7`, nhánh `claude/intake-70-draftcount-c49cf7`.
Không commit, không merge, không push, không deploy, không chạy `start-all`.

## Đọc trước
1. `D:\TrueNest\codex_rules.md` (luật R1–R19, bắt buộc).
2. `.coord/split70/spec.md`: đặc tả đầy đủ. Mục 2 là luật nhận biết, kể cả 2.6b và 2.7. Mục 3 là câu chữ, mục 4 là bot, mục 5 là mini app.
3. `tests/acceptance/split70/test_split70.py` và `posts.json`: 88 test chấp nhận, hiện 81 đỏ và 7 xanh.
   - KHÔNG sửa hai tệp này.
   - Test sai thì DỪNG và báo, ghi tên test và lý do.
4. Mẫu giao diện đã duyệt: `ui/mock-split70-2026-11-23/ask-2.html` (2 loại) và `ask-3-tick.html` (từ 3 loại, có tick và nút đáy "Đăng N căn"). Ảnh 390px nằm trong `shots/`.

## Tệp được sửa
- `intake/bundle70.py` (tệp mới, chứa `unit_options`, `question`, `apply`)
- `intake/feat_intake.py`
- `intake/review_queue.py`
- `webapp/api_canxem.py`
- `webapp/api_clients_deals.py` (chỉ hàm `parse_text_api`)
- `webapp/static/v2/pages-canxem.js` (và CSS của màn đó nếu cần)
- `bot.py`, chỉ khi cần đăng ký callback `b70:`

## Tệp KHÔNG được đụng
- Phiên kho đang giữ: `db/same_unit.py`, `db/same_home.py`, `db/kho*.py`, `db/public_stock.py`, `db/unit_pick.py`, `db/kho_review.py`, `geo/market.py`, `webapp/server.py`, `renter/*`.
- Phiên OPSACT đang giữ: `account/*`, `tgkit/ops_report.py`, `deploy/vps/ops_bot/*`.
- Route web tự sinh từ `api_canxem.ACTIONS`, nên không cần sửa `server.py`.

## Luật quan trọng
- Bot và web gọi `intake.bundle70.apply` qua thuộc tính module, không import thẳng hàm, vì test thay hàm này.
- Giao diện:
  - màu chỉ dùng token, không có mã hex;
  - không gọi `fetch` ngoài `api.js`, không đọc `window.Telegram` ngoài lớp bọc nền tảng;
  - nút đáy theo luật CLAUDE.md của repo: ghim theo `viewportStableHeight`, chừa safe-area, ẩn khi bàn phím mở;
  - đủ bốn trạng thái: đang tải, rỗng, lỗi mạng, hết phiên 401.
- Không chạy code app ngoài pytest, vì setUp sẽ xoá DB thật.
- Không in số điện thoại, tên thật, token.

## Test phải chạy trước khi nộp (ghi số thật)
1. `python -m pytest tests/acceptance/split70 -q -p no:cacheprovider` → 88 xanh.
2. Tầng nhanh: `python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ })`.
3. `python -m pytest tests --ignore=tests/acceptance -n 4`, vì `feat_intake.py` là tệp dùng chung.
4. Lệnh tìm, mỗi lệnh phải ra 0 kết quả:
   - `#[0-9a-fA-F]{3,6}` trong `pages-canxem.js`;
   - `window.Telegram`, `location.search`, `fetch(` trong tệp giao diện đã sửa.

## Nộp
Báo cáo ≤ 30 dòng tiếng Việt gồm:
- tệp đã sửa;
- số đạt/trượt của từng lệnh test;
- test nào chậm hơn 1,5 giây (tên + số giây);
- chỗ đặc tả chưa rõ và mình đã chọn gì.

Hết hạn mức thì DỪNG và báo ngay, không để việc dở mà không ghi.
