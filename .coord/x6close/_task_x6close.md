# X6CLOSE — tin nhóm đã đóng không còn mời trả lời (chủ dự án quyết 29/10)

Đọc trước: D:\TrueNest\codex_rules.md (R1–R26).

## Vì sao
Sim X6: chủ đóng yêu cầu → tin nhóm sửa thành "✅ ĐÃ ĐÓNG — " + nguyên tin gốc, nên vẫn còn câu
"Ai có căn phù hợp thì reply tin này nhé! 🤝"; ai trả lời sẽ nhận "Yêu cầu này đã đóng rồi ạ.".

## Làm
- Tin nhóm của một yêu cầu đã đóng (mọi đường đóng có sửa/gửi tin nhóm: chủ bấm đóng trong
  feat_match.match_request_close, hết giờ trong vòng tick, và bất kỳ đường nào khác có sửa tin nhóm
  khi đóng) KHÔNG chứa câu mời trả lời; vẫn giữ "✅ ĐÃ ĐÓNG", tóm tắt nhu cầu, tên môi giới như hiện tại.
- Một hàm dựng tin nhóm duy nhất (_broadcast_text hoặc hàm mới cạnh nó) có chế độ "đã đóng";
  không viết chuỗi tin thứ hai bằng tay.
- Tin nhóm khi còn mở (gửi lần đầu, "✏️ Đã cập nhật nhu cầu") giữ nguyên câu mời.

## Cổng
- tests/acceptance/x6close/test_x6close.py do điều phối viết; KHÔNG sửa (R21); phải xanh hết.
- R26: chạy tests/test_xbroker_*.py, tests/acceptance/xbfix, tests/acceptance/xbcommit (nếu có),
  mọi test nhắc feat_match. Bài cũ đỏ vì bỏ câu mời có chủ đích → G2/G10, liệt kê.
- pregate.py --base <main hiện tại> PASS. Không commit. Báo ≤ 12 dòng tiếng Việt.
