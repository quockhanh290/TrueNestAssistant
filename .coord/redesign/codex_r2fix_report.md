Đã sửa xong, không commit.

- `app2.css:733`: nhóm thông số không co; giảm khoảng cách; trạng thái bên phải nhường chỗ/ellipsis trước.
- `pages-listings.js:348`: không trả nút chính khi chưa chọn; chọn đầu tiên hiện, bỏ chọn cuối cùng ẩn.
- L1 — `app2.css:733`; thiếu thay đổi sẽ đỏ 3 test hàng căn trong `test_redesign_r2fix.py`.
- L2 — `pages-listings.js:348`; thiếu thay đổi sẽ đỏ `test_select_mode_bottom_button_only_after_first_pick`.
- Hàm đổi: `buttons()` thuộc tầng UI; caller là `router.js:168`.
- Chromium acceptance: `test_redesign_r2fix.py` — **4 passed**.
- Renderer bắt buộc: `test_redesign_r2b2.py` — **17 passed**.
- Tổng đã chạy riêng: **356 passed, 8 xfailed, 47 failed, 66 errors**.
- 47 failed + 66 errors đều do sandbox: `C:\tmp\e2e_run` không ghi được hoặc Node không thể `lstat C:\Users\quock`; không có lỗi assertion mới liên quan thay đổi.
- Không chạy vì browser: không có; Chromium khởi động thành công.
- Test cũ bị quyết định 05/11 thay thế: `tests/acceptance/multi/test_multi_ui.py:72`, `tests/acceptance/uifix/test_uifix.py:257`.
- Self-check: không có hex, `window.Telegram`, `location.search`, hoặc `fetch(` mới.
- Worktree chỉ đổi hai file nêu trên.

Pregate đầy đủ:
```text
PASS C1 changed files: webapp/static/v2/app2.css, webapp/static/v2/pages-listings.js [0.62s]
PASS C2 per-file run: {} [0.00s]
PASS C3 clean Git clone ([]) [3.12s]
PASS C4 runxfail [0.00s]
PASS C5 manual merge [0.02s]
PASS C6 fake asserts [0.00s]
SKIP C7 claims: no --claims [0.00s]
PASS C8 separation exit=0: warning: unable to access 'C:\Users\quock/.config/git/ignore': Permission denied
warning: in the working copy of 'webapp/static/v2/app2.css', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'webapp/static/v2/pages-listings.js', LF will be replaced by CRLF the next time Git touches it
warning: unable to access 'C:\Users\quock/.config/git/ignore': Permission denied
warning: unable to access 'C:\Users\quock/.config/git/ignore': Permission denied [2.25s]
PASS C9 pronoun scanner diff [0.09s]
```