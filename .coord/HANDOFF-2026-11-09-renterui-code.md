# Bàn giao RENTERUI-CODE — 09/11 04:55 Calgary (09/11 18:55 VN)
Thay tệp HANDOFF-2026-11-08-renterui-code.md (đọc tệp đó chỉ khi cần chi tiết cũ).

## Lượt 2 — ĐÃ LÊN MAIN a1c3859, đã start-all
- So bộ đầy đủ cây vs main ee200ac, chạy lại tuần tự 6 tệp nghi: lỗi do lượt 2 duy nhất là reqedit_gate public_words → viết lại theo nghĩa (thêm 4 nhãn chung), 78 xanh.
- Đỏ CÓ SẴN trên main (không phải lượt 2): tests/test_api_templates.py::test_t1_skips_deleted_listing_and_foreign_context (TPLEN thêm context.default_lang/lang_requested) → báo phiên môi giới. Mốc main 00a5ee0 còn 165 error ở 15 tệp broker (11 mỗi tệp).
- Chưa làm: Khanh thử /v2/me + Đề xuất + chi tiết căn trên Telegram thật (sáng/tối); bản đồ trang không đổi (lượt 2 không thêm đường dẫn; /v2/me, /offers, /offers/.../home đã có trong navigation-2026-10-17.md mục renter).

## Việc kế tiếp (Codex đặt lại 06:15 Calgary; Codex hết thì Sonnet theo lời Khanh)
1. SLANG pha B — D:\TrueNest\TrueNestSLANG (88722ff pha A, có thể còn code dở chưa commit): rebase lên main a1c3859, nối share.py, sửa /s/ thiếu "Xem thêm" (phiên môi giới báo). Prompt cũ scratchpad phiên fdf5550c: codex_slangB.txt.
2. Lượt 4 — D:\TrueNest\TrueNestRUI4 (cd14c4a): rebase lên main, chạy lại kiểm (codex_rui4b.txt). Bước 4b chờ s9b.
3. Lượt 5 — D:\TrueNest\TrueNestRUI5 (vòng 0 2467aa8, code dở chưa commit): rebase, Codex làm tiếp (codex_rui5.txt).
4. Lượt 3 — D:\TrueNest\TrueNestRUI3 (vòng 0 4ae8fee): sửa RUI2_REF trong rui3_harness.py thành a1c3859, rebase, giao Codex code.
5. Lượt 6 chờ s9b lên main.
6. Công cụ — D:\TrueNest\TrueNestTOOLS nhánh tools-baseline 8d446f7 (gate_prep sửa TIMEOUT + full_compare.py): CHƯA merge; full_compare có 2 lỗi: phần so "lỗi MỚI" báo không có dù cây có 26 lỗi riêng, chạy lại tuần tự chạy 0 ca. Giao Codex sửa rồi mới merge.

## Luật đã trả giá phiên này
- Bộ đầy đủ: đếm pytest -n của phiên khác trước; hạ worker thì nới timeout; xem % sau 15 phút (memory feedback-long-runs-check-early-09-11).
- TrueNestBASE là của phiên khác; mốc main dùng D:\TrueNest\TrueNestMAINREF (detached).
