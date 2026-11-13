Đã sửa SALEFIX A vòng 5, không commit và không chỉnh acceptance test R21.

Nguyên nhân: lần tải đầu cache đúng text tiếng Anh. Sau khi clock tăng, request-language lookup trả 401 vì init data hết hạn; code tải `debrief-vi` theo điện thoại và ghi đè cache tiếng Anh. `t()` không có default tiếng Việt và endpoint `debrief-en` có đủ key mới.

Fix tại [pages-debrief.js](D:\TrueNest\TrueNestSF\webapp\static\v2\pages-debrief.js:4):

- Cache text riêng theo request ID.
- Khi language lookup lỗi, giữ cache của request nếu có.
- Chỉ fallback ngôn ngữ điện thoại khi chưa có cache.

Kết quả:

- SALEFIX: 21 passed
- S9: 56 passed
- Pron check: 1 passed
- Pronoun acceptance: 349 passed
- Bottom bar: 7 passed
- Tổng các nhóm yêu cầu: 434 passed
- Pregate: tất cả check triển khai đều PASS
- `git diff --check` và syntax checks đều sạch

Báo cáo đầy đủ: [codex_salefix_a_r5_report.md](D:\TrueNest\TrueNestSF\codex_salefix_a_r5_report.md).