# Đầu vào lượt test 3C, bản sau câu 64–67 (22/11 tối VN, phiên luật kho)

Nguồn thắng: memory `project-kholabel-scope-decision-22-11.md` câu 54–67. Chữ lấy nguyên văn ở đó.

## Ghim: giá nhận (55, 58, 64)
- Nhận = min(giá khách xin, giá thấp nhất của mình trong thẻ lúc xin, giá thấp nhất hiện tại). Mỗi căn một min riêng.
- Rao 5, khách xin 12: nhận 5. Sau đó sửa 5 thành 12 hoặc 15: vẫn 5. Hạ 5 thành 4: nhận 4.
- Có 5 và 12: hỏi một lần (một lời mời, một dòng /pick, một tin), nhận 5. Gỡ tin 5 còn tin 12: vẫn 5.
- Người một tin cũng khoá. Khách xin sau khi sửa giá thì theo giá mới.
- Giá khách xin và giá riêng lúc xin ghi một lần: xin lại, gửi lại, đổi giờ, đổi nhãn không ghi đè.
- Căn không nhận thì không ghi giá. Hai bấm cùng lúc chỉ ghi một giá. Bot = web, một hàm tính.
- Báo Đã thuê tin của căn, kể cả tin trùng của chính mình: người đó không nhận được (49), căn không bị ẩn vì báo trái nhau.

## Ghim: chữ và chống lộ (57, 62, 65)
- Câu thay 56 và câu thay 61 đúng chữ vi của 65, {own} = giá nhận. 59 bỏ hẳn.
- 38: lúc xin bằng giá xin rồi tự nâng. 34: rao cao hơn.
- 57 chỉ khi giá nhận < giá xin, trong tin đã đặt, đi cùng được câu 39.
- 62: tin nhắc 12 giờ cho người rao thấp hơn, không có giá.
- Giá nhận < giá xin: không thấy giá xin ở tin, tin nhắc, /pick, mọi trường thân API. Không ngoại lệ cho mọi thứ dựng ra từ lúc đó. Tin 34 đã gửi trước khi họ hạ giá thì không tính.
- Tin gửi trễ, gửi lại, mời lại, tin nhắc: giá lấy từ hàm của 64 lúc gửi, không lấy thẳng giá tin hiện tại.

## Ghim: gộp (63, 66, 67)
- A1, A2 trùng từ 2 ảnh, không cần người nối: một thẻ, đủ giá. "Vẫn tạo mới" không đổi gì. Cả 2 tin và 3 tin.
- Trùng đúng 1 ảnh: hai thẻ, vào hàng chấm, admin chấm được cặp cùng môi giới. Đã chung thẻ thì không gửi chấm.
- Các chốt của luật cùng môi giới: khác số PN, khác tên toà, khác mã căn, ảnh một màu, ảnh chung của các căn khác hẳn.
- 0 ảnh trùng mà trùng chữ hoặc ô: không gộp, không gửi chấm (SUY RA).
- Khác căn vẫn tách. A1–B–A2, A1–B–C–A2 một thẻ. Thứ tự nhập tin không đổi kết quả khi không có nhãn; có nhãn Khác căn thì theo thứ tự nối của 2.0.
- Bản thiếu đi nhờ bản đủ của chính môi giới đó, được làm giá chính (SUY RA từ 2 + 66).
- Trong app của A vẫn hai tin, luồng nhập tin vẫn hỏi như cũ. Luật khác môi giới không đổi.
- Kho, kho bot khách, bảng giá khu: cùng một cách gộp.

## Chưa ghim
- Hạ dưới giá khoá rồi nâng lại trước khi nhận (5, 4, 6).
- Tin nhiều căn: chữ dòng căn của ca 38 và ca không còn ai khác rao giá xin. Giá nhận của hai ca vẫn ghim.
- Ba chỗ chờ ở spec mục 10: từ 4 tin cùng căn; gỡ hết tin; chiều so.
- Trung vị ô nào khi các bản của một căn khác quận / phòng ngủ / loại.
- Bản dịch, mẫu /pick và chữ mới, chữ Quản trị cho cặp cùng môi giới.

## Ca đầu-cuối
Tin và ảnh RID thật (`khorule_rid_harness.py`): dòng 5 và 12 của bảng 54, và một môi giới có cả 5 và 12.
