# Bàn giao RENTERUI-CODE — 08/11 22:15 Calgary (09/11 12:15 VN)

Codex hết hạn mức, đặt lại 09/11 01:14 Calgary. Cả 3 lượt dưới đây đứt giữa chừng, code CHƯA commit nằm trong cây, CHƯA chạy kiểm.
**08/11 22:20: Khanh giao Sonnet làm tiếp cả 3 cây (3 agent nền). Kiểm báo cáo của họ trước khi mở cổng.**
Lệnh giao Codex: `codex exec --sandbox workspace-write -C <cây> - < prompt.txt` (chạy nền). Prompt cũ ở scratchpad phiên fdf5550c: codex_rui2c.txt, codex_slangA.txt, codex_rui4.txt — giao tiếp bằng cách bảo "tiếp tục công việc còn dở trong cây, giữ thay đổi chưa commit".

## Lượt 2 — D:\TrueNest\TrueNestRUI2 nhánh renterui2 (HEAD 894ab93)
- Spec _spec_renterui2.md (gồm 8c P7/P7b phẳng, ≤4 ô thông số). Codex đã sửa: renter_hub/offers/text, api_renter, server, share.py (data-renter + P7), index.html, pages-me.js, pages-offers.js, renter.css, tokens.css (--sh-card/--sh-bar:none).
- Lỗi đã biết: pages-me.js dòng 8 `root.document.head.appendChild` cần chặn khi không có head (đỏ gd_s5_web_send 2 test, regen_web_ui 4 test).
- Còn: chạy xong C8 + P7 → pregate → cổng chốt Opus (ảnh 390 sáng/tối 4 trạng thái + đột biến) → full suite cây vs main (junit; flaky test_sales_flow_fixes, test_send_parity, uirow) → commit danh sách tệp → ff-merge → start-all → bản đồ trang docs/design → thử Telegram thật.

## SLANG pha A — D:\TrueNest\TrueNestSLANG nhánh slang (HEAD 24b80f5)
- 8 tệp đã sửa (db/matching, send_rules, translations, listing_codes, listing_labels, market, translate, webapp/share_text). share.py cấm ở pha A.
- Pha B (nối share.py, bỏ _translate_fixed) sau khi lượt 2 lên main.

## Lượt 4 — D:\TrueNest\TrueNestRUI4 nhánh renterui4 (HEAD b0aa95b = vòng 0, 41 test)
- Codex đã sửa renter_schedule, renter_text, api_renter, server, api2.js, router.js + pages-booked.js mới.
- Bước 4b (dòng Hôm nay hub, nút Xem lịch S8) chờ lượt 2 + s9b. Rebase sau lượt 2 (đụng server.py, api_renter.py, index.html).
- Khanh 08/11: gói S8 chỉ thẻ lịch gần nhất (khớp spec).

## Lượt 3 / 5 / 6
- Lượt 3 (so sánh, giữ một nút): vòng 0 sau lượt 2 lên main.
- Lượt 5: quyết định đã chốt trong memory project-renterui-code-08-11.md; vòng 0 sau lượt 2.
- Lượt 6: chờ s9b (97e0068, chưa code) lên main.

## Khác
- Khanh chưa thử /s/ trên điện thoại. chip ngôn ngữ gạch chân renter.css:24; dọn rác D:\TrueNest\TrueNestRUI.
- Claude: ĐỐT PHÍ, dự kiến chạm trần ~09/11 14:30 Calgary — không mở agent Claude ngoài cổng chốt.

## Cập nhật 09/11 ~01:10 Calgary
- renterui2 rebase lên main c703757 → c6e81c8 (gỡ xung đột server.py giữ cả location-suggest). gate_prep: scratchpad\gate_rui2 (lưu ý --lane là ĐƯỜNG DẪN cây, --mutations cần tệp .py). Cổng chốt Opus đang chạy. Khi merge: gỡ nhãn xfail strict trong tests/acceptance/renterui2 (76 XPASS).
- slang rebase lên renterui2; Codex pha B (share.py) đang chạy. renterui4 rebase lên renterui2 → cd14c4a (renter_text giữ cả hai khối); Codex kiểm lại đang chạy.
- Cây mới từ renterui2: TrueNestRUI3 (renterui3, vòng 0 so sánh, Opus), TrueNestRUI5 (renterui5, vòng 0 liên hệ/riêng tư/hồ sơ, Opus).
- Thứ tự merge: renterui2 → renterui4 → slang → (3,5 sau code).
