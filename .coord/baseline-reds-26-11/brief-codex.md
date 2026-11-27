# BASELINE-REDS 26/11 — đề bài Codex

cwd: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\v3-leftovers-51d7c0` (nhánh `claude/baseline-reds-26-11`). Đọc `D:\TrueNest\codex_rules.md`.
Báo cáo tiếng Việt ≤ 40 dòng. KHÔNG commit. Không xoá / skip / xfail test, không bỏ assert. Bảng căn cứ: `.coord/baseline-reds-26-11/classify.md`.
CẤM sửa: renter/renter_schedule.py, mọi tệp cầu (bridge*), `_xbroker_item` và code XBROKER2, màn /v3/schedule, db/renter.py.
Chỉ được sửa đúng các tệp sau:

B (code):
1. `renter/feat_renter_dispatch.py:65`: câu hết hạn gửi môi giới dùng `db.brokers.broker_pronoun(<id môi giới nhận tin>)` thay "anh/chị" (đầu câu viết hoa nếu đứng đầu; ở đây giữa câu → chữ thường như mẫu `{pn}`). Xem cách các tệp khác dùng `broker_pronoun`.
2. `renter/feat_renter_dispatch.py:103`: `webapp_url("/viewings", tab="pending", ui="v2")`.
3. `db/today.py:247`: "Khách đã gửi giờ xem, chờ {who} xác nhận" với `who = broker_pronoun(broker_id)` (lấy giống nhánh `held` ngay trên; gọi một lần).

A (test lệch thiết kế mới, chỉ đổi kỳ vọng, giữ ý gốc):
4. `tests/test_api_reads.py::test_enriched_reads_and_booking_list_are_owned_and_side_effect_free`: trước `before = snapshot(...)` migrate lược đồ khách thuê vào DB tạm (như DB thật đã migrate lúc khởi động), vd `from db import renter; renter._ensure(self.path)` hoặc hàm migrate công khai nếu có. Ghi chú 1 dòng: PENDVIEW 23/11 cho /api/today đọc bảng khách thuê.
5. `tests/test_v3_gap.py::test_profile_tiles_gap_to_next_row`: dòng "Đã chốt tháng này" đã bỏ (TOOLSREGROUP 6a746ab9); phần tử kế ô số liệu nay là tiêu đề nhóm "Điểm uy tín". Đo khoảng cách tới phần tử kế mới; khẳng định > 0 và bằng giá trị CSS thật của phần tử đó (đọc v3.css, không đoán). Sửa docstring. Giữ `test_css_tiles_followed_by_rows_have_margin` nếu luật CSS còn; nếu đỏ thì báo, đừng xoá.
6. `tests/test_v3_qa1.py` `VIEW_ACTS["v4"]`: thêm hai nút PENDVIEW (Ghi phản hồi cấp nhẹ, Ghi deal cấp chính) — lấy tên `data-vw` + cấp từ code webapp/static/v3 thật, đối chiếu docs/design/v3-page-map-2026-11-23.md dòng 30b.
7. `tests/test_v3_qa1.py::test_q1_clients_nav_group_rows`: danh sách `data-go` theo bản đồ trang dòng 17 (nhóm Quản lý khách sau TOOLSREGROUP 6a746ab9 + 33562b4c). Đối chiếu code thật; nếu code và bản đồ trang lệch nhau thì DỪNG báo, đừng chọn.

Kiểm (dán lệnh + dòng kết quả):
- `python -m pytest "tests/test_api_reads.py" tests/test_pron_check.py tests/test_v3_gap.py tests/test_v3_qa1.py tests/test_webapp_ui_prefix.py -q -p no:cacheprovider` → xanh hết.
- Tầng nhanh: `python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ })` (PowerShell) → 0 đỏ.
- `git status --short` chỉ có các tệp trên (+ .coord/baseline-reds-26-11/).
