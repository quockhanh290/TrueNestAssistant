Đọc D:\TrueNest\codex_rules.md trước và tuân thủ.
TIẾP TỤC CONCUR trong D:\TrueNest\TrueNestCC (lần r3 dừng vì hết hạn mức sau khi 169 test listing xanh). Xem git diff, không làm lại từ đầu.
1. Hoàn tất kiểm r3: pregate + test nhắc tệp đã sửa; ghi số thật.
2. CỔNG MỚI (chủ dự án quyết 04/11, xem D:\TrueNest\TrueNestAssistant\.coord\concur\t1_regression.md): sửa bộ đo D:\TrueNest\TrueNestAssistant\.coord\concur\mb_harness_wd.py (sao ra bản mới mb_harness_v2.py, không sửa bản cũ):
   - ghi t_first = lúc gửi phần ĐẦU của tin; T_ack = phản hồi đầu tiên tới uid có t >= t_first; ngưỡng p95(T_ack) < 2 s.
   - T2 = thẻ xác nhận (cfm:save:) đầu tiên sau t_last; T2_net = T2 − cửa sổ gom cố ý theo loại tin (đọc giá trị thật COLLECT_WINDOW / MEDIA_GROUP_WINDOW từ code của cây đang đo); ngưỡng p95(T2_net) < 5 s.
3. Chạy A/B XEN KẼ cùng tải máy: bản cũ (MB_TREE=C:\tmp\mbtree-2b8, MB_CONCURRENT=256) và CONCUR (MB_TREE=D:\TrueNest\TrueNestCC, không đặt MB_CONCURRENT), cấu hình burst 20/50 × AI off/on, mỗi cấu hình 2 lần, thứ tự cũ-mới-mới-cũ. DB làm việc trong vùng ghi được. Ghi JSON + bảng vào D:\TrueNest\TrueNestCC\_mb_gate_v2\ và bảng tóm tắt vào cuối câu trả lời: p50/p95 T_ack, T2, T2_net, stall, cpu mỗi lần.
Đạt khi: CONCUR đạt cả hai ngưỡng ở mọi cấu hình VÀ không tệ hơn bản cũ (p95 T_ack và p95 T2_net) ở cấu hình nào. Không đạt thì báo số, không tự đổi ngưỡng. Không commit.
