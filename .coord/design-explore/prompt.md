Phiên này: THĂM DÒ THIẾT KẾ mini app môi giới TrueNest — xem có làm đẹp hơn được không. Chỉ làm mẫu, KHÔNG sửa code sản phẩm.

Trả lời mình bằng tiếng Việt. Việc cần mình quyết thì hỏi bằng popup.

1. Đọc trước, theo đoạn, không đọc nguyên tệp lớn:
   - CLAUDE.md của repo, nhất là phần thiết kế, A1–A7, B8–B16 và cổng kiểm.
   - docs/research/tma-design-2026-10-17.md, mục 0–3.
   - docs/design/navigation-2026-10-17.md.
   - webapp/static/v2/tokens.css.
   - UI/Main.dc.html: chỉ để xem bố cục thẻ căn và phông.

2. Nhìn hiện trạng trước khi đề xuất:
   - Chụp ảnh khổ 390px, cả sáng lẫn tối, các màn: trang chính, danh sách căn, chi tiết căn, form sửa căn, Dashboard.
   - Bật bằng ?demo=1 với WEBAPP_DEV=1 trên một cổng riêng, không đụng bản đang chạy.
   - Ghi 5–10 chỗ trông xấu hoặc rối. Mỗi chỗ có ảnh và một câu vì sao. Nói cụ thể (khoảng cách, cỡ chữ, độ tương phản, thứ bậc thông tin, ảnh căn), không viết chung chung kiểu "chưa hiện đại".

3. Đề xuất TRONG khung đã chốt. Hướng 18/10: khung BotFather tối giản, nội dung phong phú ở chi tiết căn và Dashboard; palette cố định; ba phông Be Vietnam Pro, Space Grotesk, JetBrains Mono; màu chỉ đi qua token.
   - Muốn đổi khung thì phải có lý do đo được, và tách thành mục riêng.
   - Làm mẫu HTML tĩnh cho 3 màn, đặt trong ui/mock-polish-<ngày>/: chi tiết căn, danh sách căn, trang chính.
   - Mỗi màn có ảnh 390px trước/sau, đặt cạnh nhau.

4. Cổng của mẫu:
   - Không có mã hex ngoài tokens.css.
   - Không có tab dưới, không có nút nổi.
   - Câu hỏi chính của màn thấy được ở khung nhìn đầu tiên, không cần cuộn. Với chi tiết căn là giá + liên hệ.
   - Mọi hành động thường dùng ≤ 2 chạm từ trang chính.
   - Màu ngoài theme chỉ thuộc bộ trạng thái hoặc bộ 6 màu nhấn.

5. Phân việc:
   - Dựng mẫu và chụp ảnh: giao Sonnet. Mỗi Agent phải ghi model.
   - Nếu mình duyệt mẫu: viết đặc tả + test chấp nhận để Codex code ở phiên sau (đọc D:\TrueNest\codex_rules.md).
   - Phiên này KHÔNG giao Codex sửa webapp/static/v2/.

6. Không đụng:
   - webapp/static/v2/app2.css và forms.js: TRIALFIX đang sửa ở cây TrueNestTRF, chưa commit.
   - Các tệp của luồng khách thuê: renter_*, pages-debrief.js, router.js.
   - Cây TrueNestTRF, TrueNestCC, TrueNestSF.
   - Không commit lên main, không deploy, không chạy start-all.

7. Kết thúc phiên bằng:
   - Đường dẫn thư mục mẫu.
   - Bảng trước/sau từng màn.
   - Danh sách tệp sản phẩm sẽ phải sửa nếu duyệt.
   - Một popup hỏi mình duyệt màn nào.
