# Bàn giao RENTERUI-CODE — 10/11 17:05 Calgary

Phiên điều phối luồng khách thuê (bot + mini app). Main = 16442a6, đã start-all 17:04. Phiên cũ b4585852 DỪNG.
Đọc kèm: memory project-renterui-code-08-11.md, project-renterui-owner-08-11.md, bàn giao cũ HANDOFF-2026-11-09-renterui-code-2.md.
Scratchpad phiên cũ (gate, log, resolve_rt.py): C:\Users\quock\AppData\Local\Temp\claude\22bc2b4d8afdcdbd\b4585852-4ddc-4f00-ba37-bb507712b6e4\scratchpad

## Lên main 10/11
- Lượt 5 a5dfedd (Hồ sơ/Riêng tư/Đã giữ/Ai có số). Guard lượt 5 chỉ chạy trên nhánh renterui5: c05da59.
- SFIX 484e320, POL2 fc2d86f (/s/), POL1 3cdf7d6 (việc nhỏ lượt 3/4/5/Offers; 222 đạt, CHƯA cổng Opus).
- S9B 16442a6 (bot hỏi khách sau xem T1–T5, renter_followup.py). Cổng Opus bắt S9BFIX-1 (hai câu hỏi tiến triển cùng căn
  cùng lượt outbox) → test 4cf23c3 → Sonnet sửa renter_notify.py outbox_batch. Sau rebase: s9b+s9one+s9+cb3+deal30+s8+s5s12
  812 đạt 0 đỏ. Hồi quy nhóm B 2816 đạt (1 chập chờn compare_more B12, chạy riêng đạt). Đột biến M32–M34 ghi trong
  tests/acceptance/s9b/MUTATIONS.md CHƯA chạy. Khanh duyệt: deploy gửi 3 tin tóm tắt cũ cho môi giới thử (3 yêu cầu đóng có buổi 'booked').

## Việc kế tiếp (theo thứ tự)
1. LƯỢT 6 + 4b — cây D:\TrueNest\TrueNestRUI6 nhánh renterui6 (từ a5dfedd), code Sonnet CHƯA COMMIT.
   - Màn deal_check /v2/deal/:id/:home, startapp dc_, renter_deal_screen.py, pages-dealcheck.js; 4b: dòng Hôm nay → /booked, S8 "Xem lịch" → /v2/booked.
   - renterui6: 28 đạt, 6 xfail RUI6-WAIT-S9B. Hồi quy: 872 đạt; R26 1084 đạt + 1 chập chờn (multi test_deleted_after_tick, chạy riêng đạt).
   - Lệch hợp đồng với S9B thật: renter_followup.record(tg_id, request_id, home_key, kind, VALUE, seen, source, now=None, path=None)
     (tham số 5 tên value, không phải code; lỗi 400 bad_answer/404 not_found/409 stale). renter_followup.web_state CHƯA CÓ
     (S9B chỉ bot) → lượt 6 phải thêm (đặc tả lượt 6 quyết, chủ test Opus). Có sẵn: history, current, seen_count, home_context, asked_today.
   - Làm: commit liệt kê tệp → rebase main 16442a6 (renter_text xung đột → scratchpad\resolve_rt.py) → gỡ xfail → Sonnet code nốt
     → chụp 390px → cổng Opus (xem cả: Sonnet đã sửa test lượt khác c2/test_c2_hub_api.py:128, memulti/test_memulti_api.py:94,
     s8/test_s8.py:50,137 và bỏ skip renterui4/test_renterui4_4b.py; POL1 đã sửa renterui4 A20 + renterui5 F8) → full compare → lên main.
2. Việc nhỏ cổng S9B (không chặn): màn kết căn có thêm nút [Gõ thêm ghi chú] ngoài đặc tả mục 5; close_due/plan_followups chạy mọi
   yêu cầu đóng mỗi tick (chưa đo chi phí); nút deal_check không có bộ đếm {n} (hỏi Khanh?).
3. Tuỳ chọn: ẩn chip Điểm nổi bật trên /s/ khi chưa dịch (Khanh chưa hỏi).

## Việc của Khanh
Thử Telegram thật sáng/tối: /v2/me, Hồ sơ, Riêng tư, Đã giữ, Ai có số, Lịch đã đặt, /s/ đổi ngôn ngữ; bot: chuỗi chấm sau buổi xem (T1–T3).

## Lưu ý
- Token tuần ĐỐT PHÍ (~4,8 tỷ): agent Opus chỉ cho cổng; Sonnet code.
- Lần chạy -n 3 đầu của Sonnet từng báo 383 đỏ không rõ lý do, chạy lại sạch, lần thứ ba sau rebase 812 đạt → nghi môi trường.
- Guard merge-base của lượt mới phải tự skip khi không ở nhánh của lượt (mẫu 4f9aa3f, c05da59).
- Merge ff bị chặn bởi tệp .coord chưa track trùng tên: so nội dung rồi mới xoá.
