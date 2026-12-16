# Kế hoạch triển khai và hiện trạng

Nguyên tắc:
- Chỉ tạo công cụ, tài liệu, snapshot và báo cáo.
- Không sửa mã nguồn sản phẩm, không deploy, không áp bản vá.
- Không tự biên tập tiếng Việt hàng loạt.

| Pha | Việc | Trạng thái (15/12/2026) |
|---|---|---|
| 0 | Khảo sát repo, chọn nguồn, gán thành phần | Xong: `DISCOVERY.md`, `config/` |
| 1 | Bộ trích: Python (AST), JS (bộ đọc từ riêng: chuỗi, template lồng `${}`, regex, chú thích), HTML (chữ + thuộc tính + script nội tuyến), JSON (theo đường khoá), Markdown/txt (theo khối) | Xong. 18.944 vị trí, 85 ngoại lệ có loại |
| 2 | Snapshot bất biến: đọc qua git không checkout, băm tệp, manifest, từ chối ghi đè nội dung khác; không lưu trong git, tự dựng lại từ `snapshots/INDEX.json` | Xong. ~45 giây mỗi snapshot |
| 3 | Phụ thuộc kỹ thuật: khoá bảng dịch EN, test khẳng định, so khớp trong code, mảnh lồng, tham chiếu hằng | Xong |
| 4 | Nhập baseline cũ: giữ byte, kiểm SHA, chạy lại công cụ cũ để nối 5.645 mã S….. | Xong: 5.645/5.645, không mã nào nối hai bản ghi |
| 5 | Diff + mang phê duyệt: 10 loại thay đổi, mỗi thay đổi có lý do và bằng chứng; không khớp theo nghĩa | Xong |
| 6 | Phân nhóm A/B/C; Claude tự giải C1/C2 bằng đọc code | Xong. C1 121 → 0 (giải bằng đọc code). C2 886 còn lại là phụ thuộc thật, cần kỹ thuật làm cùng lúc |
| 7 | Gói biên tập theo luồng nghiệp vụ (md + jsonl + manifest) | Xong: 110 gói (snapshot 20261215-18cb10ce-r2) |
| 8 | Lược đồ phản hồi, bộ kiểm, bộ nhập | Xong, đã thử với dữ liệu mẫu |
| 9 | Bản vá dry-run: dựng trong bộ nhớ, parse lại, quét lại, `git apply --check`, bản lùi | Xong, đã thử với 3 câu trên repo thật: `git apply --check` qua, mã nguồn không đổi |
| 10 | Kiểm hồi quy `check` | Xong. Working tree hiện tại: 18.944 không đổi |
| 11 | Test của pipeline | 10 test trên repo giả lập |
| 12 | Gói bàn giao cho ChatGPT | `handoff/TrueNest-copy-audit-handoff-<snapshot>.zip` |

## Chưa làm, có chủ đích

- **Áp bản vá thật.** Là giai đoạn riêng, cần chủ sản phẩm cho phép. Mỗi đợt áp phải làm đủ:
  - sửa khoá bảng dịch EN cùng commit, sinh lại `i18n-en.js`;
  - sửa các test khẳng định nguyên văn;
  - chạy tầng test nhanh theo `CLAUDE.md`.
- **Gắn `check` vào CI hoặc hook.** Hiện chỉ chạy tay và chỉ cảnh báo. Bật `--strict` khi đội đã quen quy trình.
- **Ghép câu chạy lúc chạy.** Ví dụ `"\n".join(lines)` với `lines` dựng ở nơi khác. Hiện ghi theo từng mảnh.
- **Chữ AI sinh lúc chạy.** Không có trong code. Chỉ quét prompt và câu dự phòng.

## Rủi ro đã biết

- **Định danh dùng số thứ tự trong phạm vi.** Chèn một câu mới phía trước có thể đẩy số thứ tự. Bước 2 và 3 của diff xử lý việc này (cùng neo + cùng chữ; cùng chữ duy nhất). Khi cùng chỗ mà chữ không liên quan thì ghi DELETED + ADDED, không mang phê duyệt.
- **Gán người nhận theo đường dẫn.** Vài tệp dùng chung có thể gửi cho cả môi giới lẫn khách. Đã sửa bằng sự thật đọc code ở những chỗ biết. Chỗ khác thì biên tập trả `NEEDS_CONTEXT`.

## Sửa phạm vi 15/12 (snapshot 20261215-18cb10ce-r2, cùng commit mã nguồn 18cb10ce)

| Lỗi | Sửa | Số đo |
|---|---|---|
| Điều khoản `docs/legal/current/*.vi.md` bị luật loại `docs/*` che, 0 câu được quét | `force_include` trong `config/sources.json` thắng `exclude` | +60 đoạn, nhóm P (chỉ rà soát, có băm phiên bản) |
| Cả 1.817 câu landing bị khoá dù bản duyệt chỉ có A01–A11, B01–B10, C01 | `landing_approved.py`: khớp với mục duyệt → P; tệp demo/màn hình dựng lại (`home-1..4.js`, `demo.js`, `demos.json`) → P (tài liệu duyệt ghi không sửa lời thoại demo); trang Điều khoản `dk.*` → P; còn lại → biên tập | 29 câu khớp mục duyệt, 1.290 demo, 147 điều khoản; 351 câu landing chưa duyệt vào nhóm B |
| 5 câu báo hết lượt AI (`ai/ai_budget_text.py`) xếp vào «chỉ dẫn AI» | luật thành phần riêng → daisy, môi giới đọc | AI 35 → 30 |
| 4 nút tiếng Việt không dấu («Ghi deal», «Xem trong web app», «Cho pet») xếp vào «không có tiếng Việt» | `_vi_no_diacritics` | X_en 301 → 296 |
| «{number}. Xem» (nhắc việc tồn) đổi ngữ cảnh sau gộp nhánh | fact F-BACKLOG-1 sau khi đọc code | C1 1 → 0 |
