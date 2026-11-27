# BASELINE-REDS lượt 2 — đề bài Codex (26/11/2026)

cwd: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\v3-leftovers-51d7c0` (nhánh `claude/baseline-reds-26-11`, đã có sửa lượt 1 chưa commit — giữ nguyên).
Đọc `D:\TrueNest\codex_rules.md`. Báo cáo tiếng Việt ≤ 40 dòng. KHÔNG commit. Không xoá/skip/xfail test, không bỏ assert.
CẤM sửa: renter/renter_schedule.py, tệp cầu, code XBROKER2, /v3/schedule, db/renter.py, tests/test_v3_pending_viewings.py.
Căn cứ: `.coord/baseline-reds-26-11/classify.md` (mục "C phát sinh" + mục 9). Điều phối chọn (b) 26/11.

1. `renter/feat_renter_dispatch.py`: BỎ `ui="v2"` ở hai nút `webapp_url("/viewings", tab="pending")` (nhánh `renter_viewing...` ~dòng 104 và nhánh `rr:` ~dòng 118):
   nút gửi MÔI GIỚI, `send_tick` chạy trong job bot môi giới (bot.py:306) → đi theo WEBAPP_UI. `/pick` và `/xbroker` GIỮ ghim v2.
2. `tests/test_webapp_ui_prefix.py::test_renter_calls_pin_v2`: thêm danh sách miễn TƯỜNG MINH (khoá theo tệp + đường dẫn hằng của đối số đầu,
   vd `("renter/feat_renter_dispatch.py", "/viewings")`, không theo số dòng) kèm chú thích: nút /viewings gửi môi giới, theo WEBAPP_UI,
   quyết định PENDVIEW d7e93a21 (Khanh 23/11). Lời gọi miễn phải KHÔNG có `ui` (assert), để không ai ghim lại nhầm. Mọi lời gọi khác vẫn phải ghim v2.
   Sửa `total >= 17` nếu cần cho khớp số đếm thật (đếm cả lời gọi miễn hay không — ghi rõ trong code).
3. Test mới trong `tests/test_webapp_ui_prefix.py`: với WEBAPP_UI mặc định (đọc `core.config` gốc, không monkeypatch thành v3; monkeypatch WEBAPP_URL được)
   nút Chốt giờ của `send_tick` (payload `{"request_id": "rr:abc123", "listing_count": 1}`) ra `.../v2/viewings?tab=pending`.
   Dựng giống `tests/test_v3_pending_viewings.py::test_bot_chot_gio_button_opens_viewings_pending_tab` (đọc, không sửa tệp đó).
   Đột biến: ghim tạm `ui="v3"` → test mới phải đỏ; trả lại.
4. `tests/test_web_photo_upload.py:175`: thay `assert page.locator(".tn-form").count() == 1` bằng `page.locator(".tn-form").wait_for(timeout=2000)`
   (vẫn TRƯỚC `release.set()`), thêm 1 dòng chú thích: form vẽ sau khi index.html nạp tuần tự ~25 tệp JS, sau DCL 35–530 ms; máy chủ giữ
   /api/listing-codes tới 3 s nên form hiện trong 2 s chứng minh form không đứng chờ mã. Không đổi gì khác trong test.

Kiểm (dán lệnh + dòng kết quả):
- `python -m pytest tests/test_webapp_ui_prefix.py tests/test_v3_pending_viewings.py tests/test_pron_check.py tests/test_api_reads.py tests/test_v3_gap.py tests/test_v3_qa1.py -q -p no:cacheprovider` → 0 đỏ.
- `tests/test_web_photo_upload.py::test_listing_codes_late_then_failure_has_chips_and_retry` chạy 5 lần (`--count` nếu có, không thì vòng PowerShell) → 5/5 xanh.
- Tầng nhanh (lệnh trong CLAUDE.md) → 0 đỏ.
- `git status --short`.
