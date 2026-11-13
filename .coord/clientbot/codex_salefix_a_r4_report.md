# Báo cáo SALEFIX A — vòng 4

## Kết quả

- Nhánh: `salefix-a`; HEAD ban đầu `82caea7`; base kiểm tra `00865bc`.
- Không commit.
- Ba tệp có diff nội dung: `renter_text.py`, `webapp/static/v2/api2.js`, `webapp/static/v2/pages-debrief.js`.
- Không sửa tệp acceptance. Brief yêu cầu thêm test vào `tests/acceptance/salefix/test_salefix_a2_debrief.py`, nhưng quy tắc bắt buộc R21 nói Codex không được sửa bất kỳ tệp nào dưới `tests/acceptance/`; vì vậy mục test acceptance mới là **NOT DONE theo R21**. Hành vi sản phẩm đã được kiểm tra qua các test acceptance hiện có và sẽ sẵn sàng cho test gate do owner thêm.

## Các mục sửa

### SALEFIX-A-R4-1 — bốn trạng thái debrief có nội dung riêng

- `renter_text.py:63-72, 789-918`: thêm 8 key title/body/count vào `DEBRIEF_KINDS`, đủ vi/en/ru/zh/ko; 8 câu tiếng Việt mới không có “bạn”.
- `webapp/static/v2/api2.js:293-296`: thêm lời gọi bootstrap debrief có ngôn ngữ tùy chọn, dùng endpoint public text hiện hữu theo opt-in `debrief-<lang>`; đầu ra 12 key cũ không đổi.
- `webapp/static/v2/pages-debrief.js:99, 112-114`: 401 dùng title/body hết phiên; lỗi tải dùng title/body lỗi tải; lỗi lưu dùng title/body lỗi lưu.
- Test sẽ đỏ nếu bỏ sửa: test 401/503 mà brief yêu cầu owner thêm vào `tests/acceptance/salefix/test_salefix_a2_debrief.py`; các hook/state hiện có còn được kiểm tra bởi `tests/acceptance/s9/test_s9_ui.py`.

### SALEFIX-A-R4-2 — khôi phục lời giải thích trạng thái rỗng

- `renter_text.py:819,843,868,890,915`: `debrief_empty_body` đủ 5 ngôn ngữ.
- `webapp/static/v2/pages-debrief.js:106`: render body dưới title rỗng.
- Test sẽ đỏ nếu bỏ sửa: test acceptance mới do owner/gate thêm; `test_empty_before_the_asking_hour` trong `tests/acceptance/s9/test_s9_ui.py` kiểm tra đường trạng thái rỗng hiện hữu.

### SALEFIX-A-R4-3 — khôi phục “Answered all N homes”

- `renter_text.py:820,844,869,891,916`: `debrief_done_count` đủ 5 ngôn ngữ, placeholder `{n}` đồng nhất.
- `webapp/static/v2/pages-debrief.js:100-103`: render dòng đếm bằng tổng số căn của debrief.
- Test sẽ đỏ nếu bỏ sửa: test summary mới do owner/gate thêm; đường summary hiện hữu được chạy bởi `tests/acceptance/s9/test_s9_ui.py` và `tests/acceptance/s9/test_s9_data.py`.

## Quyết định/spec đã giữ

- CLAUDE.md quy tắc 13: loading, empty, network error, session expired là bốn trạng thái riêng.
- codex R13: mọi chữ công khai lấy từ client-text map, không có literal tiếng Việt trong `pages-debrief.js`.
- S9 mục 6: giữ nguyên hook `data-debrief-state=loading|ready|empty|error|session`, retry và flow debrief.
- S9FIX: các key tiếng Việt mới không dùng “bạn”.
- SALEFIX A2: request tiếng Anh giữ tiếng Anh dù Telegram của điện thoại báo ngôn ngữ khác; page lấy `request.lang` trước khi gọi bootstrap, còn response debrief thành công vẫn là nguồn text chính.
- R25: `public_miniapp_texts("en")` vẫn trả đúng 12 key cũ; debrief chỉ opt-in bằng prefix riêng.

## Caller và tầng (R1/R24)

- `renter_text.public_debrief_texts` — tầng text/domain thuần, mới; caller: `public_miniapp_texts` khi feature có prefix `debrief-`; test liên quan: S9 data, compare text, clientbot text, pronoun.
- `renter_text.public_miniapp_texts` — tầng text/domain thuần; caller cũ: route `/api/renter/texts/{feature}` trong `webapp/server.py`; caller mới gián tiếp: `API.renterDebriefTexts`; hành vi cũ giữ mặc định.
- `API.renterDebriefTexts` — tầng API client; caller duy nhất: `pages-debrief.js`.
- `savedTexts`, `rememberTexts`, `t`, `failSave`, `paintSummary`, `paint`, `loadTexts` trong `pages-debrief.js` — tầng UI/render; caller nội bộ từ route debrief, promise load/save, retry và chrome buttons. Không thêm rule/query/domain state vào handler server.

## Kiểm tra đã chạy

Mỗi lệnh dưới đây dùng `BOT_DB_PATH` là một tệp temp mới.

- `python -m pytest -q tests/acceptance/salefix/test_salefix_a2_debrief.py` → `2 passed in 9.91s`; chạy lại sau language preflight → `2 passed in 9.35s`.
- `python -m pytest -q tests/acceptance/s9/test_s9_ui.py` → `15 passed in 42.30s`; chạy lại → `15 passed in 45.83s`.
- `python -m pytest -q tests/acceptance/s9/test_s9_data.py` → `26 passed in 60.20s`.
- `python -m pytest -q tests/test_pron_check.py` → `1 passed in 2.21s`.
- `python -m pytest -q tests/test_bottom_bar.py` → `7 passed in 10.32s`.
- `python -m pytest -q tests/acceptance/salefix` → `20 passed in 70.08s`.
- `python -m pytest -q tests/acceptance/s9` → `56 passed in 136.53s`.
- `python -m pytest -q tests/acceptance/pronoun` → `349 passed in 53.91s`.
- Static: `python -m py_compile renter_text.py`; `node --check webapp/static/v2/api2.js`; `node --check webapp/static/v2/pages-debrief.js`; `git diff --check` → đều exit 0.
- Kiểm tra trực tiếp map: 37 debrief key cho từng ngôn ngữ vi/en/ru/zh/ko; 8 key mới tiếng Việt không có “bạn”; bootstrap cũ vẫn 12 key.

## R26 và điều màu đỏ

- Search R26 cho `pages-debrief.js|renter_text|api2.js` tìm 40 test module.
- Một lệnh pytest chứa đủ 40 module chạy 15 phút, tới 39% (hơn 500 test) không có failure rồi bị timeout của runner: **không tính pass**.
- Chia thành hai batch 10 module song song làm lộ leak tiến trình của test runner: 13 Python child bắt đầu đúng 01:28:03–01:28:16 tiếp tục chạy sau khi wrapper dừng. Đã xác minh và chỉ dừng đúng 13 PID do lệnh test tạo; không đụng dịch vụ có trước.
- Vì không có summary hoàn tất, R26 40-module là **đỏ do timeout/hạ tầng, không có assertion failure**. Các suite trực tiếp mà brief chỉ định đều xanh như số liệu phía trên.
- Không có assert/test mới hoặc tệp test đã sửa, nên R23 không có hit fake-assert trong tệp test touched.

## Pregate R20

Sẽ dán nguyên văn output ở cuối báo cáo sau khi chạy.

```text
PASS C1 changed files: codex_salefix_a_r4_report.md, db/renter.py, feat_renter.py, renter_debrief.py, renter_offers.py, renter_rules.py, renter_schedule.py, renter_text.py, tests/acceptance/salefix/salefix_harness.py, tests/acceptance/salefix/test_salefix_a1_reload.py, tests/acceptance/salefix/test_salefix_a2_debrief.py, tests/acceptance/salefix/test_salefix_a2_language.py, tests/acceptance/salefix/test_salefix_a4_titles.py, webapp/static/v2/api2.js, webapp/static/v2/index.html, webapp/static/v2/pages-contacts.js, webapp/static/v2/pages-debrief.js, webapp/static/v2/pages-schedule.js [0.11s]
PASS C2 per-file run: {'tests/acceptance/clientbot/test_cb1.py': {'passed': 115, 'failed': 0, 'xfailed': 0, 'skipped': 0, 'error': 0}, 'tests/acceptance/money2/test_money2.py': {'passed': 308, 'failed': 0, 'xfailed': 0, 'skipped': 0, 'error': 0}, 'tests/acceptance/multicity1/test_multicity1.py': {'passed': 115, 'failed': 0, 'xfailed': 0, 'skipped': 0, 'error': 0}, 'tests/acceptance/salefix/test_salefix_a1_reload.py': {'passed': 3, 'failed': 0, 'xfailed': 0, 'skipped': 0, 'error': 0}, 'tests/acceptance/salefix/test_salefix_a2_debrief.py': {'passed': 2, 'failed': 0, 'xfailed': 0, 'skipped': 0, 'error': 0}, 'tests/acceptance/salefix/test_salefix_a2_language.py': {'passed': 11, 'failed': 0, 'xfailed': 0, 'skipped': 0, 'error': 0}, 'tests/acceptance/salefix/test_salefix_a4_titles.py': {'passed': 4, 'failed': 0, 'xfailed': 0, 'skipped': 0, 'error': 0}, 'tests/test_renter_db.py': {'passed': 17, 'failed': 0, 'xfailed': 0, 'skipped': 0, 'error': 0}, 'tests/test_xbroker_trial.py': {'passed': 10, 'failed': 0, 'xfailed': 0, 'skipped': 0, 'error': 0}} [627.20s]
PASS C3 clean Git clone (['tests/acceptance/salefix/test_salefix_a1_reload.py', 'tests/acceptance/salefix/test_salefix_a2_debrief.py', 'tests/acceptance/salefix/test_salefix_a2_language.py', 'tests/acceptance/salefix/test_salefix_a4_titles.py']) [78.14s]
PASS C4 runxfail [2.00s]
PASS C5 manual merge [0.02s]
PASS C6 fake asserts [0.17s]
SKIP C7 claims: no --claims [0.00s]
PASS C8 separation exit=0: warning: unable to access 'C:\Users\quock/.config/git/ignore': Permission denied
warning: in the working copy of 'renter_text.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'webapp/server.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'webapp/static/v2/api2.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'webapp/static/v2/pages-debrief.js', LF will be replaced by CRLF the next time Git touches it
warning: unable to access 'C:\Users\quock/.config/git/ignore': Permission denied
warning: unable to access 'C:\Users\quock/.config/git/ignore': Permission denied [2.62s]
PASS C9 pronoun scanner diff [1.39s]
```
