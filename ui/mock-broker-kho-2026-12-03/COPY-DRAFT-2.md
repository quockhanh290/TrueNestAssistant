# COPY-DRAFT-2: 6 nhóm câu của trang kho riêng. Khanh duyệt nguyên văn 18 câu ngày 03/12/2026

Nguồn duy nhất trong code: `webapp/broker_page_copy.py`, từ điển `APPROVED_2`. Trạng thái: ĐÃ DUYỆT (Khanh duyệt 03/12). Sửa câu chỉ ở đó. `{you}` = đại từ của môi giới như các câu đã duyệt.

| Mã | Hiện ở đâu | vi | en | Lý do |
|---|---|---|---|---|
| P1 | Tin bot gửi môi giới khi bấm "Xác minh số qua Telegram" | Để xác minh số, {you} bấm nút bên dưới. Telegram chỉ gửi số của chính {you}. | To verify your number, tap the button below. Telegram only sends your own number. | Nói rõ vì sao có nút, và rằng không gửi số người khác |
| P2 | Nhãn nút xin số (request_contact) dưới tin P1 | Chia sẻ số của tôi | Share my number | Nút của Telegram, ngắn, nói đúng hành động |
| P4 | Toast trong mini app sau khi bấm xác minh | Đã gửi tin vào bot. Bấm nút chia sẻ số ở đó. | Sent to the bot. Tap the share-number button there. | Việc xác minh xảy ra ở bot, môi giới cần biết đi đâu tiếp |
| P3 | Tin bot sau khi số khớp hồ sơ | Đã xác minh số. Trang kho của {you} hiện dấu «Đã xác minh». | Number verified. Your page now shows the "Verified" mark. | Báo kết quả và hệ quả nhìn thấy được |
| R1 | Tiêu đề nhóm cuối của trang /m/ (các căn không thuộc nhóm nổi bật hay nhóm của môi giới) | Các căn còn lại | More homes | Cần tên cho phần còn lại khi trang có nhóm khác |
| PKG | Tên gói trong thông báo khoá/hết hạn (`FEATURE_NAME_VI["s_stock"]`) | Trang kho riêng | Your own listings page | Khớp C1/C37, gom mọi mã `kho_*` về một `s_stock` |
| G1 | Nút thêm trong Nhóm căn | Thêm nhóm | Add group | Động từ + đối tượng |
| G2 | Ô nhập tên nhóm mới | Tên nhóm | Group name | Nhãn ô |
| G3 | Nhãn ô tên khi sửa nhóm | Đổi tên nhóm | Rename group | Đọc cho trình đọc màn hình, rõ việc đang làm |
| G4 | Nút xoá trong chi tiết nhóm | Xoá nhóm | Delete group | Động từ + đối tượng |
| G5 | Hỏi xác nhận trước khi xoá nhóm | Xoá nhóm «{title}»? Các căn vẫn ở trang, chỉ bỏ khỏi nhóm. | Delete the group "{title}"? The homes stay on the page, only the group goes. | Thao tác không hoàn tác, nói rõ không mất căn |
| G6 | Trạng thái rỗng của Nhóm căn | Chưa có nhóm nào. Thêm nhóm để xếp căn theo ý {you}. | No groups yet. Add a group to arrange your homes. | Chỉ bước tiếp theo |
| G7 | Ghi chú dưới ô tên nhóm | Tên nhóm tối đa 40 ký tự. | Group names are up to 40 characters. | Giới hạn máy chủ ép |
| H1 | Trạng thái rỗng của Căn ẩn khỏi trang | Chưa có căn nào bị ẩn. | No hidden homes. | Trạng thái rỗng |
| H2 | Nhãn công tắc từng căn trong Căn ẩn khỏi trang | Hiện lại | Show again | Công tắc bật = hiện |
| H3 | Dòng đầu màn Căn ẩn khỏi trang | Căn ẩn không hiện trên trang kho. Vẫn thấy trong Quản lý căn. | Hidden homes don't show on the page. You still see them in Manage listings. | Tránh hiểu nhầm là xoá căn |
| U1 | Toast khi tải ảnh đại diện/ảnh bìa lỗi | Chưa tải được ảnh. Thử ảnh khác hoặc thử lại. | Couldn't upload the photo. Try another one or try again. | Có sẵn câu cùng nghĩa trong repo? Không tìm thấy câu dùng chung nên soạn mới |
| U2 | Nút bỏ ảnh đại diện/bìa | Bỏ ảnh | Remove photo | Ngắn |
