# Đề bài Codex — OPSACT lượt 2, vòng sửa 1

Báo cáo tiếng Việt, ≤ 40 dòng. Mọi ràng buộc của `.coord/opsact/codex-r2.md` còn nguyên (danh sách tệp, Giữ nguyên,
Cấm). Đọc `D:\TrueNest\codex_rules.md`, đề bài đó, đặc tả 2.2, 2.4, 2.5, 2.7 và
`tests/acceptance/opsact/test_opsact_r2_robust.py`. Code lượt 2 đang nằm chưa commit trong cây này: sửa tiếp trên đó.

## Phải sửa
1. `ops_act.act`: tiến trình chết lúc `acting` thì kẹt vĩnh viễn. Quá 300 giây về `open` rồi xét lại điều kiện;
   trong 300 giây không ai được cướp; tiền đã ghi thì không làm lại, không nhắn môi giới lần hai.
2. `ops_act.scan`: chết lúc `notified_at=-1` thì không bao giờ gửi. Quá 300 giây gửi lại; trong 300 giây không gửi đôi.
3. Đọc lỗi lúc bấm đang thành `stale`: phải `failed`, dòng vẫn `open`, trả nút gốc, không ghi nghiệp vụ.
4. Câu hỏi lại: tin gốc + dòng trống + `Xác nhận «<chữ trên nút>»? Không hoàn tác được.`
5. Màn hỏi của remind: tin gốc + dòng trống + `Sẽ gửi tới môi giới:` + xuống dòng + câu sẽ gửi.
6. Dòng open chưa báo: mỗi lần quét cập nhật `data` theo số hiện tại.
7. `on_act_callback` gọi `audit` theo đặc tả 2.5.
8. `confirm_bill` và `reject_bill` khi không truyền mốc: mã trả về y như `6af238e0` (R1), kể cả deal bị xoá giữa chừng.
   So bằng `git diff 6af238e0 -- account/admin_billing.py db/deals.py`.
9. UPDATE lúc hỏi lại phải xét rowcount: dòng vừa đóng thì trả `already`, không vẽ nút.
10. Nhãn nút `Huỷ` đổi thành `Hủy` (đặc tả và test đã sửa; `tests/test_display_xoa_spelling.py` đang đỏ vì dòng này).

Cần cột mới cho mốc giành thì chỉ thêm trong `db/ops_act.py`. Không mở rộng việc khác, không thêm trừu tượng.

## Trước khi báo xong
1. `python -m pytest tests/acceptance/opsact tests/acceptance/opsbot2b tests/test_display_xoa_spelling.py -q`
2. Tầng nhanh theo `CLAUDE.md`.
3. `python scripts/dev/pregate.py --base 6af238e0`, dán tóm tắt. Mục nào hỏng vì sandbox thì nói rõ, không báo là đạt.

Đặc tả và test mâu thuẫn: dừng ở chỗ đó, báo `tệp:dòng`.
