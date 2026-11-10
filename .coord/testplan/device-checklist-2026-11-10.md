# Danh sách tự thử trên Telegram thật (10/11/2026)

Dành cho anh Khanh. Thử trên một iPhone (ưu tiên có tai thỏ) và một Android. Mỗi dòng: làm gì, mong thấy gì. Ghi "Đạt / Lệch + một câu" vào cột cuối. Đây là các mục "C: chưa có nguồn" trong CLAUDE.md của repo mà mô phỏng không đo được.

Chuẩn bị: bản chạy là commit 240852d (main = Prod). Mở mini app từ nút menu của bot, không mở bằng trình duyệt.

## 1. Vùng an toàn, toàn màn hình (iPhone tai thỏ)
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 1.1 | Mở app lần đầu | App vào toàn màn hình; tiêu đề "TrueNest" và nội dung không nằm dưới đồng hồ / tai thỏ / nút Đóng của Telegram | | |
| 1.2 | Cuộn trang chính xuống cuối | Dòng cuối không bị thanh Home của iPhone che | | |
| 1.3 | Xoay ngang rồi xoay lại | Nội dung vẫn chừa chỗ, không bị cắt cạnh | | |
| 1.4 | Mở một màn có nút đáy (Thêm căn) | Nút đáy nằm trên thanh Home, không sát mép, nội dung cuối form không bị nút che | | |

## 2. Bàn phím che ô nhập và nút đáy
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 2.1 | Thêm căn, chạm ô Giá, rồi ô Mô tả | Bàn phím lên: ô đang gõ vẫn nhìn thấy, nút đáy ẩn (chỉ ẩn khi ô nhập đang focus VÀ bàn phím mở) | | |
| 2.2 | Đóng bàn phím (chạm ngoài / nút Xong) | Nút đáy hiện lại, rộng hết khung | | |
| 2.3 | Thêm khách, gõ tên rồi chuyển sang ô SĐT | Không giật khung, không nút đáy lơ lửng giữa màn hình | | |
| 2.4 | Gõ giá "145" ở ô tiền | Bàn phím số hiện; gõ "145" bị hỏi lại theo triệu, "14,5" lưu 14.500.000 | | |
| 2.5 | Thoát form đã gõ dở (nút Back) | Hỏi xác nhận trước khi thoát | | |

## 3. Gọi điện bằng tel:
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 3.1 | Chi tiết căn, chạm nút Gọi | Bật bàn phím gọi của máy với số chủ nhà; không báo lỗi, không mở trình duyệt trắng | | |
| 3.2 | Chi tiết khách, chạm số khách | Như trên | | |
| 3.3 | Sau cuộc gọi quay lại app | App còn đúng màn cũ, không tải lại về trang chính | | |

## 4. startapp (mở thẳng một màn)
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 4.1 | Bấm nút mở căn / khách trong tin nhắc của bot | Mở đúng màn đó (không phải trang chính) | | |
| 4.2 | Bấm liên kết mở căn của môi giới khác (nếu có thể lấy id) | Báo không thấy / không có quyền, không lộ dữ liệu | | |
| 4.3 | Bấm liên kết app cũ trong tin đã gửi từ hôm trước | Vẫn mở được hoặc báo rõ vì sao không | | |
| 4.4 | Dán liên kết `startapp` dài bất thường (nhiều ký tự) | Ghi lại giới hạn độ dài: tới bao nhiêu ký tự thì Telegram cắt | | |

## 5. Vuốt cạnh và nút Back
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 5.1 | Trang chính, chạm Quản lý căn, chạm một căn, bấm Back của Telegram hai lần | Về danh sách rồi về trang chính; ở trang chính Back ẩn | | |
| 5.2 | Như 5.1 nhưng dùng cử chỉ vuốt từ cạnh trái | Cùng kết quả với nút Back | | |
| 5.3 | Ở trang chính vuốt từ cạnh trái | Không thoát app, không rơi màn lạ | | |
| 5.4 | Vuốt dọc từ đầu trang để đóng app | App KHÔNG đóng (đã tắt vuốt-dọc-đóng) | | |
| 5.5 | Đang gõ dở form, bấm nút Đóng của Telegram | Hỏi xác nhận đóng | | |

## 6. Mở lại app và màn hết phiên (401)
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 6.1 | Thoát hẳn app, mở lại ngay | Vào bình thường, dữ liệu đúng | | |
| 6.2 | Để app nền hơn 24 giờ rồi mở lại ngay từ nút cũ trong cuộc trò chuyện (không mở lại từ menu bot) | Hoặc vào bình thường (Telegram cấp initData mới) hoặc hiện màn "hết phiên" có hướng dẫn mở lại từ bot, KHÔNG có nút Thử lại. Ghi lại cái nào xảy ra | | |
| 6.3 | Từ màn hết phiên, mở lại từ menu bot | Vào bình thường | | |

## 7. Sáng / tối và theme màu nút
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 7.1 | Đổi Telegram sang chế độ Sáng, mở app | Nền, chữ, nút theo bộ màu cố định sáng; thanh đầu và đáy cùng màu nền | | |
| 7.2 | Đổi sang Tối khi app đang mở | App đổi theo ngay (không cần mở lại), thanh đầu / đáy khớp | | |
| 7.3 | Đổi theme Telegram sang màu nút khác xanh (vd cam, hồng) | App KHÔNG đổi màu nút: vẫn bộ màu cố định | | |
| 7.4 | Mở màn có ô số liệu màu nhấn, biểu đồ | Màu nhấn đọc được ở cả sáng lẫn tối | | |

## 8. Chia sẻ căn cho khách (shareMessage)
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 8.1 | Chi tiết căn, nút Chia sẻ, chọn một chat | Hộp chọn chat của Telegram hiện; gửi xong khách thấy tin có nút mở trang /s/ | | |
| 8.2 | Bấm huỷ ở hộp chọn chat | App báo nhẹ hoặc im lặng, không văng lỗi | | |
| 8.3 | Chia sẻ lần thứ hai ngay sau đó, và thử lại sau vài giờ | Vẫn gửi được. Ghi lại nếu bị từ chối (thời hạn PreparedInlineMessage chưa biết) | | |
| 8.4 | Mở trang /s/ trên máy khách | Giá, ảnh, nút Gọi / Đặt lịch đúng; không lộ số chủ nhà ngoài chỗ đã duyệt | | |
| 8.5 | Nút "Sao chép link" ở chi tiết căn | Báo đã chép; dán ra ghi chú thấy liên kết /s/ | | |

## 9. Hai việc đang chờ anh thử (HANDOFF 10/11)
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 9.1 | Forward tin "MT An Hải Bắc" vào bot, mở form Sửa căn vừa tạo, nhìn ô Đường | Ô Đường để TRỐNG (An Hải Bắc là tên phường, không phải đường); phường ghi An Hải Bắc | | |
| 9.2 | Mở chi tiết một khách có ghi chú, nhìn chữ tiêu đề "Ghi chú" | Cỡ 16px, đậm vừa, giống các tiêu đề nhóm khác (không to hơn / nhỏ hơn). Chụp màn hình gửi lại nếu nghi lệch | | |

## 10. Luồng chính từ đầu đến cuối bằng tay
Làm một mạch trên máy thật, bấm đồng hồ. Tin dùng: một bài cho thuê thật có ảnh (hoặc album 3 ảnh).
| # | Bước | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 10.1 | Forward tin có ảnh vào bot | Bot báo đã nhận ảnh trong ~2 giây; sau đó hiện thẻ tóm tắt đúng giá / quận / số phòng | | |
| 10.2 | Bấm lưu (và trả lời câu hỏi nếu bot hỏi thiếu trường) | Ra một căn, không có bản trùng; vào Quản lý căn thấy căn đó đủ ảnh | | |
| 10.3 | Forward lại đúng tin đó | Bot hỏi trùng, có nút Cập nhật căn cũ; không tạo căn thứ hai | | |
| 10.4 | Thêm khách (dán một mô tả nhu cầu hợp với căn vừa tạo) | Tóm tắt đúng; lưu được; không báo trùng nếu SĐT mới | | |
| 10.5 | Vào khách, mở Căn hợp với khách | Căn vừa tạo nằm trong danh sách, kèm lý do hợp; số căn ở huy hiệu khớp | | |
| 10.6 | Tích căn đó, bấm nút đáy gửi | Có màn chọn ngôn ngữ / xem lại; gửi xong báo thành công | | |
| 10.7 | Mở tin ở phía khách (máy thứ hai) rồi mở /s/ | Đúng căn, giá, ảnh; Mô tả chỉ hiện khi anh đã xác nhận; nút Đặt lịch hoạt động | | |
| 10.8 | Khách đặt lịch trên /s/ | Anh nhận thẻ trong bot, xác nhận được ở bot và ở app, khách nhận báo | | |
| 10.9 | Đóng app, mở lại | Hôm nay có buổi xem vừa đặt; không còn nhắc cũ đã làm | | |
| 10.10 | Đánh dấu căn Đã thuê | Căn biến khỏi danh sách gửi; link /s/ cũ không cho đặt lịch nữa | | |

Số chạm / thời gian: ghi lại tổng thời gian từ 10.1 đến 10.7 và số chạm; so với kỳ vọng "mọi hành động thường dùng ≤ 2 chạm từ trang chính" (ngoại lệ đã duyệt: Căn hợp với khách 3 chạm).

## 11. Tiện thử thêm (nếu còn thời gian)
- Bật chế độ máy bay giữa lúc lưu khách: có thông báo lỗi, chữ đã gõ còn, bật mạng lại bấm lưu thì chỉ một khách được tạo.
- Mở app khi hơn một thiết bị cùng đăng nhập (iPhone + Android): hai bên cùng thấy một dữ liệu sau khi tải lại.
- Màn Cần xem: có ít nhất một ảnh lạc hoặc bài giữ, mở từng dòng và xử lý thử (mở / giữ / xoá).

## 12. Thêm 10/11 (bản b, main 941d26a): BANDHOUR, OLDDEFAULT, WAITFIX, SFIX
Chuẩn bị: lấy bản chạy là main 941d26a trở đi, không phải 240852d.
| # | Làm gì | Mong thấy | iPhone | Android |
|---|---|---|---|---|
| 12.1 | Khách đặt buổi chiều trên /s/; trong bot mở thẻ "Khách vừa đặt lịch xem" | Có một nút cho từng giờ trong buổi (13, 14, 15, 16), không có nút chọn sai buổi; bấm 14 thì lịch thành 14:00 và khách nhận báo đúng giờ | | |
| 12.2 | Cùng buổi đặt đó, mở lịch chờ trong mini app | Bảng chọn giờ hiện đúng các giờ trong buổi, chạm một giờ chọn được bằng ngón tay (vùng chạm đủ lớn), nút đáy xác nhận không bị bàn phím/thanh Home che | | |
| 12.3 | Khách đặt buổi sáng / tối | Bảng giờ đổi theo buổi; giờ ngoài buổi không chọn được | | |
| 12.4 | Khách có ít nhất một căn cũ (>60 ngày) trong kho: mở Căn hợp với khách ở mini app | Danh sách mặc định ẩn căn cũ; số "N căn hợp" khớp số dòng thấy; có công tắc "Hiện cả căn cũ" | | |
| 12.5 | Chạm công tắc "Hiện cả căn cũ" ở Căn hợp với khách rồi ở Chọn để gửi | Căn cũ hiện thêm với nhãn cũ, tick đã chọn giữ nguyên; chạm lần nữa thì ẩn lại; căn Đã thuê không bao giờ hiện | | |
| 12.6 | Trong bot: Gợi ý tin cho khách đó, bấm nút Hiện/Ẩn căn cũ | Nhãn nút có số căn cũ; danh sách bot = danh sách mini app ở cả hai trạng thái | | |
| 12.7 | Khách mà mọi căn khớp đều cũ | Màn trống ghi rõ "toàn căn cũ" và chỉ tới công tắc, không báo "không có căn hợp" | | |
| 12.8 | Bot đang hỏi giá (nhập giá), dán một bài đầy đủ khác | Bot báo "vừa dán bài mới", tạo căn mới, câu hỏi giá cũ không bị bài mới nuốt; gõ lại "12tr" sau đó vẫn là giá của căn cũ nếu còn hỏi | | |
| 12.9 | Đang sửa giá một căn, gõ "12 triệu/tháng" | Giá thành 12.000.000, không bị coi là bài mới | | |
| 12.10 | Mở một trang /s/ trên máy khách, đổi lần lượt sang tiếng Anh, Hàn, Trung, Nga | Giá là số lớn + "đ" nhỏ, ko hiện /월 cho phí tháng, ru đúng số nhiều, nút đổi ngôn ngữ cùng phông, tiêu đề danh sách không bị cắt cạnh chip | | |

Chỉ kiểm được trên máy thật (không có e2e thay thế): 12.2, 12.5 (cảm giác chạm và bàn phím), 12.10 (phông, cắt chữ). Bàn phím trên trình duyệt giả lập 390px (Z13) không thay được mục 2.
