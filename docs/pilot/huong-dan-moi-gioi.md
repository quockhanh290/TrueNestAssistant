# TrueNest — hướng dẫn nhanh cho môi giới thử

Đối chiếu với code bản `a585f4fe` ngày 27/11/2026. Các câu trong ngoặc kép là chữ bot hiện ra thật.

## 1. Bắt đầu (1 phút)
1. Mở Telegram, tìm **@truenest_assistant_stagingbot**, bấm **Bắt đầu**.
2. Bot hỏi xưng hô: chọn **Anh** hoặc **Chị**.
3. Bot hỏi số điện thoại để khách gọi. Gõ số, hoặc bấm **Bỏ qua**. Tên lấy theo tên Telegram của anh/chị.
4. Xong. Nút **Menu** cạnh ô chat mở ứng dụng: Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt.

## 2. Đưa căn vào: chuyển tiếp bài đăng
- Chuyển tiếp (forward) bài trong nhóm Zalo/Facebook/Telegram vào bot, **cả ảnh lẫn chữ**, như khi đăng nhóm. Không cần sửa gì.
- Bot báo "Đã nhận ảnh, em đang đọc tin…" rồi gửi **thẻ tóm tắt**. Kiểm nhanh giá, khu vực, số phòng ngủ.
  - Đúng: bấm **✅ Đúng rồi, lưu tin**.
  - Sai chỗ nào: bấm **✏️ Sửa**.
- Thiếu thông tin (giá, cọc, ngày trống…) thì bot hỏi từng câu. Gõ ngắn là được, ví dụ `13tr`. Thiếu nhiều thì bấm **Mở form bổ sung**.
- Chỉ gửi ảnh mà không có chữ: bot sẽ xin thêm phần chữ.
- Gửi nhiều bài liền nhau thì bot hiện từng thẻ một: xác nhận thẻ trước, thẻ sau tự hiện.

## 3. Thêm khách
- Bấm **/clients** hoặc vào Menu › **Quản lý khách** › **Thêm khách**.
- Có sẵn tin nhắn của khách thì bấm **✅ Có, em gửi luôn** rồi dán nguyên đoạn, ví dụ "Anh Tuấn 0901234567 cần 2PN dưới 15tr ở Sơn Trà".
- Chưa có thì chọn **Hỏi từng câu**. Bot hỏi tên, số điện thoại (bỏ qua được), khách cần gì, gấp không.

## 4. Gửi căn cho khách
- Mở thẻ khách, bấm **📤 Gửi tin cho khách**, chọn tối đa 5 căn.
- Bot soạn sẵn tin nhắn có link **"Xem ảnh và chi tiết"**: trang có ảnh, bản đồ, và nút cho khách đặt lịch xem.
- Bấm **📋 Copy tin nhắn**, dán cho khách qua Zalo/WhatsApp như bình thường, rồi bấm **✅ Đã gửi cho khách**.
- Bot không tự nhắn cho khách. Anh/chị luôn là người gửi.

## 5. Nối Zalo / WhatsApp (để gửi bài từ đó vào thẳng)
- **Zalo:** gõ `/linkzalo`. Bot trả một mã, hiệu lực 15 phút. Dùng Zalo gửi mã đó cho tài khoản Zalo TrueNest: **{SỐ ZALO NHẬN TIN — Khanh điền}**. Zalo báo "Đã liên kết" là xong. Từ đó, bài chuyển tiếp vào Zalo TrueNest sẽ thành căn của anh/chị. Bot hỏi phần còn thiếu ngay trong Zalo.
- **WhatsApp:** gõ `/linkwhatsapp`, rồi gửi mã cho số WhatsApp TrueNest: **{SỐ WA — Khanh điền}**. Đợt thử này số WhatsApp chỉ nhận tin từ những số đã đăng ký trước, nên báo Khanh số WhatsApp của anh/chị trước khi nối.
- Muốn huỷ: Zalo gửi `HUY LINK`; Telegram gõ `/unlinkzalo` hoặc `/unlinkwhatsapp`.

## 6. Cần biết trong đợt thử
- Đây là **bản thử**. Mở ứng dụng có thể chậm 1–4 giây. Dữ liệu được sao lưu mỗi đêm.
- Mọi tính năng mở đủ, không mất phí trong đợt thử.
- Lỗi, chỗ khó hiểu, ý muốn có thêm gì: chụp màn hình gửi Khanh. Không cần viết dài.
- Nếu nút Menu hoặc link khách không mở được: báo Khanh, đóng bot rồi mở lại sau vài phút.

---

## Tin mời mẫu (Khanh gửi qua Zalo)

> Chào anh/chị [tên], em là Khanh. Em đang làm một trợ lý Telegram cho môi giới cho thuê ở Đà Nẵng: chuyển tiếp bài đăng vào là có thẻ căn đầy đủ, lưu khách, gửi khách một link có ảnh + bản đồ để khách tự đặt lịch xem.
>
> Em mời anh/chị dùng thử 1–2 tuần, miễn phí hoàn toàn. Chỉ cần mở Telegram, tìm **@truenest_assistant_stagingbot**, bấm Bắt đầu, rồi chuyển tiếp 3–5 bài căn đang có vào bot. Hướng dẫn ngắn em gửi kèm.
>
> Anh/chị thấy chỗ nào vướng hay cần thêm gì cứ nhắn em, em sửa trong ngày. Cảm ơn anh/chị nhiều!
