# DEBTGATE: chặn đăng tin khi nợ phí quá hạn, màn `/v3/pay` (đặc tả 01/12/2026)

Trạng thái: CHỜ KHANH DUYỆT câu chữ và ảnh `ui/mock-debtgate-2026-12-01/` (16 ảnh 390×844, bộ màu `cl`). Chưa code. Quyết định gốc: Khanh chốt bằng popup 01/12/2026. Thay hướng nút bill gắn vào luồng ảnh (DEBTPHOTO, DEBTPHOTO2, BILLBTN2, ALBUMBILL): ảnh gửi vào bot không bao giờ là bill nữa, nút bill gỡ khỏi luồng ảnh căn.

## 1. Luật

1. **Khoản nợ:** khoản phí chốt thuê chưa trả quá **7 ngày** kể từ lúc chốt. Dưới 7 ngày không chặn.
2. **Chặn lúc đăng, không lúc nhận.** Môi giới (MG) nợ quá hạn vẫn gửi chữ, ảnh, chuyển tiếp bài như thường; bot vẫn giữ thành nháp. Khi bấm **Lưu tin** / Đăng thì thẻ nháp bị thay bằng tin đòi nợ (câu C1) kèm nút «Đã thanh toán».
3. **Mọi đường đăng đều qua một cổng:** bot Telegram, bot trong nhóm MG, cầu Zalo/WhatsApp, form mini app (đo: `listings/write_core.py` `submit_listing`). Trang web không có đường vòng.
4. **Ngoại lệ (MG nợ vẫn làm được):** trả lời khách và lịch xem; báo đã thuê / chốt; mở mini app để xem.
5. **Bill đã gửi, chờ duyệt vẫn chặn** cho tới khi admin duyệt.
6. **Một ảnh bill trả tất cả khoản quá hạn.** Màn hiện tổng tiền; bill kiểu nhiều khoản (group many) đã có sẵn.
7. **AI xét đúng 1 ảnh đó:**
   - là bill chuyển khoản → chuyển sang bot ops, admin xem và duyệt;
   - không phải bill → báo lỗi ngay trên màn (ảnh 05), không gửi admin;
   - AI lỗi / hết hạn mức → vẫn chuyển admin, ghi «AI chưa xem được» (MG thấy y hệt trạng thái chờ duyệt).
8. **Admin duyệt** → khoản nợ đóng, bot hiện lại **thẻ nháp chờ MG bấm Lưu** (không tự đăng).
9. **Admin từ chối** → nháp giữ nguyên, vẫn chặn, MG tải ảnh khác (ảnh 10, tin 12). Mặc định, Khanh chưa hỏi; cần duyệt.
10. **Lối vào chủ động:** dòng «Phí cần thanh toán» trên trang chính (chỉ hiện khi có khoản quá hạn) và nút «Thanh toán phí» trên tin nhắc nợ admin gửi MG.
11. **Đăng lại cũng qua cổng** (Khanh 01/12): căn đã thuê / hết hạn quay về đang đăng (đổi trạng thái, «Còn trống», làm mới) bị chặn như đăng mới; làm mới một nháp đi qua `submit_listing`. «Cập nhật căn cũ» trên căn đang đăng vẫn được.. **MG Premium còn hạn không bị chặn** (Khanh 01/12, `db.is_premium`): vẫn đăng và đăng lại như thường; vẫn thấy dòng «Phí cần thanh toán» và màn `/v3/pay`. Premium hết hạn bị chặn như MG Free. Ngừng gửi khách TrueNest cho MG nợ là việc riêng, không thuộc DEBTGATE.

## 2. Màn `/v3/pay`

- Route `/v3/pay`, mã `startapp` = `pay`. Mở từ: nút «Đã thanh toán» trên tin bot (web_app), dòng trang chính, tin nhắc nợ.
- Dữ liệu: danh sách khoản quá hạn, tổng, thông tin chuyển khoản (số tài khoản trong mẫu là GIẢ), trạng thái bill (không có / đã chọn / đang kiểm / chờ duyệt / bị từ chối). Máy chủ tính, trang không tự tính luật 7 ngày. Tải ảnh qua `api.js`, không `fetch` riêng.
- Khung đầu trả lời được: tổng tiền, các khoản, chuyển tới đâu, nơi tải ảnh, nút đáy; không cuộn (ảnh 02).
- Nút đáy tự vẽ, đúng một hành động: «Gửi bill» (tắt tới khi chọn ảnh) → «Đang kiểm tra…» → «Chọn ảnh khác» (khi lỗi/từ chối) → «Về trang chính» (khi chờ duyệt, khi không nợ).
- Bốn trạng thái chuẩn: ảnh 07a đang tải, 07b rỗng, 07c lỗi mạng, 07d hết phiên 401. BackButton Telegram, không tab dưới, không nút nổi.
- Chạm: trang chính › dòng «Phí cần thanh toán» = **1 chạm** tới màn. Từ tin bot: 1 chạm.

## 3. Bảng câu chữ vi đề xuất (Khanh duyệt)

| # | Chỗ | Câu chữ |
|---|---|---|
| C1 | Tin bot thay thẻ nháp khi bấm Lưu (ảnh 01) | **Em chưa đăng tin này được.** / Anh/chị còn 3 khoản phí quá 7 ngày, tổng 4.500.000 ₫ (khoản cũ nhất quá hạn 19 ngày). / Tin em đang giữ ở nháp. Thanh toán xong, em đăng tiếp tin này. |
| C2 | Nút dưới C1 (mở `/v3/pay`) | Đã thanh toán |
| C3 | Dòng phụ đầu màn pay | Thanh toán xong, em đăng tiếp tin đang chờ. |
| C4 | Ô tổng | Tổng cần chuyển · 4.500.000 ₫ · 3 khoản · 1 ảnh bill trả cả 3 khoản |
| C5 | Tiêu đề nhóm / dòng khoản | Các khoản quá hạn · «Căn 2PN · Mỹ An», «Chốt 12/11 · quá hạn 19 ngày», «1.500.000 ₫» |
| C6 | Khối chuyển khoản | Chuyển khoản tới · Ngân hàng · Số tài khoản · Chủ tài khoản · Nội dung · nút Chép |
| C7 | Ô tải ảnh | Chọn ảnh bill chuyển khoản / Chỉ 1 ảnh chụp màn hình giao dịch. |
| C8 | Nút đáy | Gửi bill · Đang kiểm tra… · Chọn ảnh khác · Về trang chính |
| C9 | Đã chọn ảnh | «1 ảnh · trả cả 3 khoản, 4.500.000 ₫» · nút Đổi ảnh · «1 ảnh này trả cả 3 khoản (4.500.000 ₫).» |
| C10 | Đang AI kiểm (04) | Đang kiểm tra ảnh, khoảng vài giây… / Em xem ảnh có phải bill chuyển khoản không. Đừng đóng app lúc này. |
| C11 | Không phải bill (05) | **Ảnh này không phải bill chuyển khoản** / Anh/chị chọn lại ảnh chụp màn hình giao dịch, có số tiền và nội dung chuyển. |
| C12 | Đã gửi chờ duyệt (06) | Đã gửi bill, chờ duyệt · 1 Đã gửi bill (4.500.000 ₫ cho 3 khoản) · 2 Chờ bên em duyệt (Duyệt xong em nhắn anh/chị ngay trong bot.) · 3 Bấm Lưu để đăng tin (Em hiện lại tin đang chờ, anh/chị bấm Lưu.) · «Trong lúc chờ duyệt, tin mới vẫn được giữ ở nháp, chưa đăng. Việc trả lời khách và lịch xem vẫn dùng bình thường.» |
| C13 | Rỗng, không nợ (07b) | Không có phí quá hạn / Anh/chị đang không nợ khoản nào quá 7 ngày. Cứ đăng tin như bình thường. |
| C14 | Lỗi mạng / 401 | Không tải được / Kiểm tra kết nối mạng rồi thử lại. · Thử lại — Phiên đã hết hạn / Đóng app rồi mở lại từ Telegram để tiếp tục. |
| C15 | Tin bot khi admin duyệt (11) | **Bill đã được duyệt.** Cảm ơn anh/chị. / Em hiện lại tin đang chờ. Anh/chị kiểm tra rồi bấm Lưu để đăng. · nút Lưu tin / Sửa |
| C16 | Tin bot khi từ chối (12) và khối lỗi ở màn (10) | **Bill chưa được duyệt.** Lý do: số tiền trong ảnh chưa khớp 4.500.000 ₫. Tin vẫn giữ ở nháp. Anh/chị gửi lại ảnh bill khác để em đăng tiếp. · nút Đã thanh toán |
| C17 | Dòng trang chính (08) | Phí cần thanh toán · 4.500.000 ₫ · «3 khoản quá hạn» (nền đỏ nhạt trạng thái, đứng trên nhóm Hôm nay, 1 dòng) |
| C18 | Tin nhắc nợ admin gửi MG (13) | **Nhắc phí chưa thanh toán.** / Anh/chị còn 3 khoản quá hạn, tổng 4.500.000 ₫ (cũ nhất quá 19 ngày). Từ lúc này tin mới sẽ được giữ ở nháp cho tới khi thanh toán. · nút Thanh toán phí |
| C19 | Bot ops báo admin (không có ảnh) | «Bill phí từ <MG>: 3 khoản, 4.500.000 ₫. AI: là bill / AI chưa xem được.» + Duyệt / Từ chối (nhập lý do, tuỳ chọn) |

## 4. Chưa chắc, cần Khanh trả lời
- Dòng «Phí cần thanh toán» trên trang chính hiện khi nào: chỉ khi có khoản **quá 7 ngày** (mẫu), hay cả khoản mới chốt chưa tới hạn.
- Nút trên tin nhắc nợ: «Thanh toán phí» (mẫu) thay vì «Đã thanh toán».
- Từ chối bill: lý do admin gõ tay hay chọn sẵn; MG có bị khoá thêm không (mặc định: không, chỉ giữ nháp).
- Số tài khoản, tên ngân hàng, cú pháp nội dung chuyển khoản (`TN 0901` là mẫu) lấy từ cấu hình nào.
- Bill thiếu tiền (trả một phần): luật này không bàn, mặc định admin từ chối kèm lý do.
