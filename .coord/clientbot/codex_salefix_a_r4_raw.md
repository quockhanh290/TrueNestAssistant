Đã hoàn tất SALEFIX A vòng 4, không commit.

- Thêm 8 key debrief cho đủ 5 ngôn ngữ.
- Tách riêng trạng thái hết phiên, lỗi tải và lỗi lưu.
- Khôi phục lời giải thích trạng thái rỗng và dòng `Answered all {n} homes.`
- Không có literal tiếng Việt trong `pages-debrief.js`; các câu tiếng Việt mới không có “bạn”.
- Các suite được yêu cầu đều xanh; pregate C1–C6, C8–C9 đều PASS.
- R26 40-module bị timeout hạ tầng ở 39% mà không có assertion failure; đã ghi rõ trong báo cáo.
- Không sửa acceptance test vì R21 cấm chỉnh `tests/acceptance/`.

Báo cáo đầy đủ: [codex_salefix_a_r4_report.md](D:\TrueNest\TrueNestSF\codex_salefix_a_r4_report.md)

Lưu ý: `webapp/server.py` hiện bị `git status` báo modified do stat/line-ending, nhưng hash working tree và HEAD giống hệt nhau; không có content diff.