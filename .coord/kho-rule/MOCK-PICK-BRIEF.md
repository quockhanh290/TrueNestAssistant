# Đề bài mẫu: màn /pick chọn căn + nhóm B (22/11/2026)

Người làm: Sonnet, tối đa 60 lượt công cụ. Đây là mẫu để Khanh duyệt, KHÔNG code giao diện thật.

## Chỉ được ghi
`D:\TrueNest\TrueNestAssistant\.claude\worktrees\nifty-davinci-80c25c\UI\mock-kho-pick-2026-11-22\**`
Codex đang sửa code trong cùng cây: không đụng tệp nào khác, không chạy pytest, không chạy app, không lệnh git ghi, không tải gì.
Bị chặn thì dừng và báo.

## Đọc trước (theo đoạn)
- `CLAUDE.md` của cây, `docs/research/tma-design-2026-10-17.md` mục 0–3.
- Màn hiện tại: `webapp/static/v2/pages-schedule.js` dòng 113–135, CSS `schedule-*` / `pick-*`, `webapp/static/v2/tokens.css`.
  Mẫu phải là màn này thêm phần mới, không vẽ lại màn khác.
- Quyết định: `C:\Users\quock\.claude\projects\D--TrueNest-TrueNestAssistant\memory\project-kholabel-scope-decision-22-11.md` mục 14, 18, 22, 23, 26–41.
- Chữ: `.coord/kho-rule/TEXTS-DRAFT.md`. Quyết định 34–39, 41 thay nháp. A5 và nhóm B còn lại là chữ đề xuất.
- Mẫu đã duyệt, chỉ đọc, được chép ảnh và cách chụp sang thư mục mẫu mới:
  `D:\TrueNest\TrueNestAssistant\.claude\worktrees\truenest-coordinator-session-712c85\ui\mock-kho-lf-2026-11-22`

## Phải có (khổ 390px, mỗi ca sáng và tối, chữ tiếng Việt)
Ưu tiên 1, màn /pick:
1. Hai căn X (B rao 12, nhận ở 11) và Y (9), lúc mới mở: Y chọn sẵn, X chưa (đề xuất).
2. Chọn 1/2 căn (chỉ Y) + giờ: nút đáy "Nhận 1/2 căn, {giờ}".
3. Chọn 2/2, đã đồng ý 11.
4. Một căn lệch giá: nút "Nhận giá 11 triệu, {giờ}".
5. A tự nâng 11 lên 11,5: dòng giải thích theo câu 38, KHÔNG nói "có môi giới khác rao".
6. Không chọn căn nào; yêu cầu vừa thay đổi; hỏi lại khi bỏ qua khách.
7. Bốn trạng thái: đang tải, rỗng, lỗi mạng, hết phiên.
Ưu tiên 2, gửi cùng đợt:
8. Phía khách: hỏi lại giá (câu 41, nút Có / Không) trong app và trong bot; tin đã đặt có câu 39; giá đã nhận; giá khác; kho rỗng.
9. Quản trị, đúng khung hai tờ dashboard đã duyệt: đã giữ giá, nhiều giá chờ, căn tạm rời kho, và bốn trạng thái.

## Luật
- Câu hỏi chính (nhận căn nào, giá bao nhiêu) trả lời được ở khung đầu không cuộn. Tối đa 2 nút đáy, không nút Quay lại tự vẽ.
- Màu chỉ qua token, ba phông tự lưu, không CDN. Ảnh RID thật từ mẫu đã duyệt, không ảnh canvas.
- Không lộ tên môi giới rao thấp, không lộ khách. Tên và số là giả.
- Chữ chưa duyệt đánh dấu "đề xuất" ở tờ ghép, không đánh dấu trong khung điện thoại.

## Nộp
- `shots/` ảnh từng ca, 2–4 tờ ghép `sheet-*.png` đọc được khi gửi qua điện thoại, `TEXTS.md` liệt kê chữ xin duyệt.
- Mở từng tờ ghép xem bằng mắt: không cụt chữ, không nút che nội dung.
- Báo cáo tối đa 25 dòng tiếng Việt: đường dẫn ảnh, ca thiếu, chỗ khó, số lượt công cụ.
