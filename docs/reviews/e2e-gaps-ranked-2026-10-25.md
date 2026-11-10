# Xếp hạng lỗ hổng sản phẩm từ sim E2E, 25/10/2026

Nguồn: kết quả chạy sim ở `C:\tmp\e2e_run\latest-report.json` (114 kịch bản, 45 mã báo "THIẾU SẢN PHẨM"), đặc tả `TrueNestE2E\docs\e2e-checks\*.md`, kế hoạch `e2e-sim-plan-2026-10-25.md`, các quyết định cũ trong bộ nhớ dự án.

## Cách đọc nhãn

Ba nhãn dùng cho mọi khẳng định:
- **đã xác minh**: có trong kết quả sim hôm nay, hoặc trong đặc tả kèm vị trí mã (đặc tả do phiên khác viết; người viết báo cáo này chưa tự mở mã).
- **thiếu bằng chứng**: ước lượng, chưa có số đo.
- **chưa kiểm**: chưa ai đọc hoặc đo.

Quy ước mỗi dòng: "Chuyện" và "Mức" = đã xác minh (từ sim) trừ khi ghi khác. "Tần suất" = thiếu bằng chứng (ước lượng theo cách môi giới dùng). "Cỡ" = chưa kiểm (đoán từ lời gap); tệp ghi kèm lấy từ ghi chú đặc tả sim, chưa tự đọc.

Mức: A = sai dữ liệu hoặc mất việc (khách, lịch, tiền). B = kẹt luồng hoặc thêm nhiều chạm. C = chữ nghĩa, thẩm mỹ. Cỡ: S nhỏ, M vừa, L lớn.

## Đã loại khỏi danh sách theo quyết định hôm nay 25/10

- T4 (bật lại công tắc không gửi bù): hành vi hiện tại đúng. Không còn là lỗ hổng.
- P5 (tin hết đợt thử chỉ gửi người đã dùng): hành vi hiện tại đúng. Không còn là lỗ hổng.
- T5: nhắc lịch xem luôn gửi kể cả sáng sớm, nên phần "nhắc lúc 06:05 trong giờ yên lặng" không còn là lỗ hổng. Còn lỗ hổng ở bản tin tối (việc số 5 dưới đây).
- L11: lỗ hổng thật (việc số 13).

## Bảng xếp theo mức rồi tần suất

| # | Việc (mã gom) | Môi giới gặp chuyện gì | Mức | Tần suất ước lượng | Cỡ |
|---|---|---|---|---|---|
| 1 | Xoá hoặc đổi trạng thái không hỏi lại (E3, E5, E6) | Gõ một con số là xoá ảnh ngay, kể cả xoá hết, còn 0 ảnh trong khi luật là không ảnh không lưu. Đổi căn sang "Đã cho thuê" là đổi ngay, không hỏi lại, không mời Ghi deal. Xoá căn qua máy chủ không có bước xác nhận (hộp hỏi ở màn có thể có, chưa kiểm). | A | thỉnh thoảng: ai cũng có lúc bấm nhầm, nhưng xoá không phải việc hằng ngày | M. Tệp theo đặc tả: feat_listings.py (khoảng dòng 481-499, 658-704), webapp/api.py (khoảng dòng 531, 617) |
| 2 | Lưu đè giá cũ (E10) | Sửa giá trên bot, 10 giây sau lưu trên mini app đang mở từ trước: giá cũ 9,5tr ghi đè giá mới, trả 200, không cảnh báo. | A | thỉnh thoảng: cần hai nơi sửa cùng một căn, nhưng môi giới dùng cả bot lẫn app | M. Chưa đọc code (cần dấu thời gian sửa hoặc số phiên bản) |
| 3 | Khách không đến không vào danh sách theo dõi (V6) | Ghi "khách không đến" thì lịch đóng ngay, bot không hỏi lại, khách không hiện ở mục theo dõi (hiện 0 mục). Mất khách. | A | thỉnh thoảng: khách vắng vài lần mỗi tháng | M. Chưa đọc code (feat_viewings.py, today) |
| 4 | Ảnh lỗi (Z12) | Byte rác khai là ảnh vẫn được nhận (201); khi kho ảnh lỗi, thân lỗi thiếu câu tiếng Việt cho người dùng. Căn có thể mang ảnh hỏng. | A | hiếm tới thỉnh thoảng: file hỏng và kho lỗi đều ít | S-M. Tệp theo đặc tả: webapp/server.py (_upload_photo) |
| 5 | Bản tin tối nằm trong giờ yên lặng, tin dồn sáng không gộp (phần còn lại của T5) | Bản tin tối ra lúc 21:05 trong khi luật yên lặng là từ 21 giờ. Hai tin (hỏi kết quả và bản tin sáng) ra riêng, không gộp. | B | hằng ngày | S. Tệp theo đặc tả: feat_reminders.py (hàm in_quiet_hours có nhưng không được gọi cho tin tối) |
| 6 | Quá nhiều tin tự gửi (T2, T3) | Một ngày bận ra 6 tin, 7 ngày liền mỗi ngày 5 tin (35 tin/tuần), mục tiêu 3 tin/ngày và khoảng 20 tin/tuần. Khách thử 05 bị nhắc lại ở 3 tin. Trưa và tối nhắc lại việc đã báo sáng. | B | hằng ngày | M-L. Chưa đọc code (hệ nhắc việc; ngưỡng đã chốt 24/10) |
| 7 | Đặt lịch xem quá nhiều chạm (V1, V11) | Đặt lịch trên bot mất 6 chạm (khách, ngày, giờ, căn, xong, xác nhận), kế hoạch 4 chạm và chọn căn trước giờ. Lịch xem rỗng chỉ có nút Menu, không có nút thêm lịch. | B | hằng ngày với người dùng lịch | M. Tệp theo đặc tả: feat_viewings.py (khoảng dòng 165-351) |
| 8 | Dán và nhập căn nhiều tin (L1, L2, L7) | Dán bài đủ 12 trường kèm 3 ảnh ra 5 tin (kế hoạch ≤ 3). Bài thiếu cọc: câu hỏi không nêu tên toà và giá, trả lời xong còn bị hỏi tiếp thú cưng, tổng 3 chạm. Gửi ảnh rồi chữ trong 2 giây vẫn bị hỏi "gửi đủ chưa". | B | hằng ngày: nhập căn là việc lõi | M. Chưa đọc code |
| 9 | Căn mới khớp khách cũ không báo ngay (S8) | Thêm căn khớp hai khách cũ: 0 tin báo, sửa lại cũng 0. Môi giới tự nhớ để gửi khách. | B | hằng ngày với người có nhiều khách (đây là cơ hội bán, thiếu bằng chứng về mức mất) | M-L. Chưa đọc code |
| 10 | Nhập khách bằng bot (C1, C2, C4) | Tóm tắt khách bỏ sót thú cưng (ngày dọn có hiện), nên không kiểm lại được điều đã gõ. Câu hỏi nhu cầu chỉ nhận chữ, không có nút số phòng và khu. Gặp khách trùng, bot hỏi chung chung, không liệt kê khách trùng mở được (web có). | B | hằng ngày | M. Chưa đọc code |
| 11 | Ngôn ngữ của khách (C6, S1, phần bot của S5) | Bảng khách không có cột ngôn ngữ. Khách nói tiếng Anh không ghi được; mỗi lần gửi vẫn hiện màn chọn ngôn ngữ; gửi khách từ thẻ khách tới tin gửi mất 5 chạm (kế hoạch ≤ 3). | B | thỉnh thoảng: tuỳ tỉ lệ khách nước ngoài (thiếu bằng chứng) | M-L, thêm cột dữ liệu rồi nối bot và app. Chưa đọc code |
| 12 | Trang /s/ không đổi ngôn ngữ (R9, phần trang của S5) | Link gửi bằng tiếng Anh vẫn ra trang `lang="vi"`, còn chuỗi tiếng Việt ("Đặt lịch xem", "Báo tin sai", "Gửi yêu cầu", "Gọi ngay", "Còn trống"), không có nút đổi sang tiếng Việt. Khách nước ngoài đọc trang tiếng Việt. | B | thỉnh thoảng, cùng nguồn với việc 11 | M. Tệp theo đặc tả: webapp/share.py, pages-more.js |
| 13 | Căn Hội An (L11) | Bài ở Hội An bị trả "Phường/xã chưa hợp lệ" thay vì một câu báo khu chung như khách thuê (quyết định Hội An 23/10). | B | hiếm: chỉ môi giới có căn Hội An | S. Chưa đọc code |
| 14 | Tin nhắc căn 14 ngày không có nút (E4) | Tin nhắc có 0 nút xác nhận còn trống (kế hoạch: 3 nút, 1 chạm mỗi căn). Phải mở màn riêng rồi từng căn một (2 chạm cho căn đầu). | B | hằng tuần | M. Chưa đọc code |
| 15 | Màn gửi khách còn thiếu (S6, S7, S9, S11) | Khách không có căn hợp: màn chỉ có "Quay lại", thiếu hai bước tiếp ("Nới tiêu chí", "Xem tất cả căn còn trống"). Gửi lại căn đã gửi hôm qua: không có nhãn "đã gửi ngày …". Hàng "Bài đăng sẵn" mất 3-4 chạm (kế hoạch 2). Màn khoá gói Pro chỉ có "Xem các gói" và "Menu", thiếu cách sao chép tay (câu khoá khác câu kế hoạch, xem mục mâu thuẫn). | B | hằng ngày với việc gửi khách | M. Chưa đọc code |
| 16 | Thứ tự và tên căn khi gửi, đặt lịch, ghi deal (S10) | Căn thiếu tên toà hiện tiêu đề rỗng; không có gợi ý "cùng toà"; thứ tự căn ở ba chỗ khác nhau, không theo thứ tự đã chọn gửi. | B | hằng ngày (dữ liệu thật có căn thiếu tên toà, thiếu bằng chứng về tỉ lệ) | M. Chưa đọc code |
| 17 | Báo tin sai từ khách (R4) | Tin báo sai chỉ có nút "Mở căn", không có "Đã cho thuê" / "Vẫn còn" (quyết định 21/10). Phải mở căn rồi tự đổi trạng thái. | B | thỉnh thoảng | S-M. Chưa đọc code |
| 18 | Hỏi kết quả sau buổi xem (V5) | Nút "Đã xem" mở luồng gõ chữ, chưa có nút "khách thích"; lịch còn mở sau 1 chạm. Buổi xem hôm nay mà tin hỏi in "Hôm qua". | B | hằng ngày với người dùng lịch | S-M. Tệp theo đặc tả: feat_viewings.py (khoảng dòng 551-625, chữ cứng "Hôm qua") |
| 19 | Lượt dùng thử liên môi giới (X8) | Gói Free đề xuất xong vẫn còn 3 lượt (không trừ); hết lượt vẫn giữ được suất; Pro không giới hạn trong kế hoạch nhưng mã đếm 3 lượt. Giới hạn đợt thử không có tác dụng. | B (chặn gói sai có thể thành A về tiền) | hiếm: liên môi giới đóng ở đợt thử (quyết định 21/10) | S-M. Tệp theo đặc tả: webapp/api.py (submit_propose), db/trial.py |
| 20 | Sửa nhu cầu khách và đóng yêu cầu không đồng bộ nhóm (X4, X6, X3) | Sửa nhu cầu không chạm yêu cầu liên môi giới: tin nhóm không có "đã cập nhật", người giữ suất không được báo và không được thêm 60 phút. Đóng yêu cầu chỉ sửa tin nhóm; người giữ suất và người đề xuất không nhận tin "đã đóng", chuyển tin qua bot vẫn chạy. Nút cũ sau khi hết giờ nói "chưa giữ suất" thay vì "đã hết giờ". | A (khách bị ghép sai, bên kia làm việc thừa) | hiếm: liên môi giới đóng ở đợt thử | L. Tệp theo đặc tả: db/clients.py, feat_match.py (match_request_close), db/match.py |
| 21 | Nút Kết nối liên môi giới hỏng (X5) | Mã yêu cầu thật chứa dấu hai chấm nhưng hàm tách chuỗi đòi đúng 4 phần, nên bấm Kết nối không ghi đồng ý; bên kia không nhận lời mời. Màn phản hồi chỉ có "Nhắn tin". | A | hiếm: liên môi giới đóng ở đợt thử | S-M. Tệp theo đặc tả: feat_match.py (match_connect_request) |
| 22 | Không báo khi gói Pro hết hạn (P6) | Hết hạn giữa ngày thì tính năng khoá nhưng không có tin báo nào. | B | thỉnh thoảng: theo số gói mua tay | M. Chưa đọc code |
| 23 | Mini app mở trước khi /start (O5) | Không có màn chào cùng nút mở bot; người lạ thấy trang trống. Quyết định 25/10 đã chốt có nút "Bắt đầu với Linh". | B | thỉnh thoảng: lúc nhận lời mời; mỗi người mới một lần | M. Chưa đọc code |
| 24 | Bot im lặng với sticker, tin thoại, tệp, vị trí (Z9) | Bot không có xử lý các kiểu tin này; môi giới gửi thì không thấy phản hồi. | B-C | thỉnh thoảng | S-M. Tệp theo đặc tả: bot.py (main chỉ đăng ký TEXT, PHOTO, lệnh) |
| 25 | Tin xác nhận sửa giá (E1) | Chỉ ghi "Em cập nhật giá thành 10tr/tháng rồi nhé", không có giá cũ → mới; còn gửi lại cả thẻ căn (16 dòng). Giá in "9.5tr" thay "9,5tr". | C | hằng ngày | S. Tệp theo đặc tả: feat_listings.py (_edit_confirm_text, khoảng dòng 1166), utils.py (fmt_price) |
| 26 | Câu dẫn của màn Hôm nay rỗng (O4) | Chỉ nói "chưa có việc", không dẫn tới "Thêm căn đầu tiên". | C | mỗi người mới một lần | S. Chưa đọc code |
| 27 | Chú thích platform.js (P7) | Chú thích nói nút gốc dẫn tới Hồ sơ, router đưa tới Cài đặt: chú thích sai, hành vi có thể đúng. | C | không thấy bởi môi giới | S. Tệp theo đặc tả: platform.js |
| 28 | Xưng hô khi soạn tin cho khách tên "Chị Lan" (S12) | Môi giới xưng "anh" soạn tin cho khách tên Chị Lan: tin gọi khách là "anh" vì xưng hô lấy của môi giới. Chờ chủ dự án quyết (xem mâu thuẫn). | C (nhưng xúc phạm khách) | hiếm: khách nữ, môi giới xưng anh, gửi qua mẫu | S sau khi quyết. Tệp theo đặc tả: client_pronoun |
| 29 | Việc mới: "thêm Hải Châu" là cộng khu, không phải đổi khu | Chưa có kết quả sim cho câu này. Kế hoạch C5 dặn gộp nhu cầu đúng READERFIX; C5 không nằm trong 45 mã nên hoặc đã đạt hoặc chưa kiểm. | chưa kiểm (nếu sai là A: khách mất khu cũ) | chưa kiểm | chưa đọc code. Cần viết kiểm riêng |

Ghi chú gom: 43 mã còn lại (45 trừ T4 và P5) sau khi bỏ T5 phần sáng sớm, gộp còn 28 việc có mã + 1 việc mới (số 29). Số 11 và 12 chung nguồn (S5 nằm ở cả hai); nếu chủ dự án muốn gộp thành một lượt thì thành 27 việc.

## Mâu thuẫn kế hoạch

1. **MG-A là Pro, đăng nhóm cần Max** (X1). Kế hoạch 2.10 cho MG-A (Pro) đăng nhóm; mã đòi tính năng `broadcast` ở gói Max. Quyết định đợt thử 21/10 cũng ghi "mở tới đúng gói Pro, không mở các phần riêng của Max (đăng nhu cầu lên nhóm)". Hai tài liệu cũ đã khớp với mã, kế hoạch sai. Nhãn: đã xác minh (đặc tả ghi vị trí bot.py:1343, db/gate.py).
2. **S12 gọi "Chị Lan" là "anh".** Kế hoạch dùng MG-C (xưng chị) cho ca này nên lỗi không thể xuất hiện, trong khi ví dụ mục 4.4 là môi giới xưng "anh". Q5 mới là đề xuất chưa được duyệt. Quyết định PRONOUN 23/10 chỉ quy định xưng hô gọi môi giới và "anh/chị" khi chưa chọn, không nói tên khách. Nhãn: đã xác minh là mâu thuẫn; kết luận cần chủ dự án quyết.
3. **H14 "Pro và Max không giới hạn" (21/10) so với mã.** Mã chỉ cho Max không giới hạn, Pro đếm 3 lượt, `/api/xbroker` trả `required_tier: "max"`. Nhãn: đã xác minh trong đặc tả; chưa tự đọc mã.
4. **X3 "nút cũ nói đã hết giờ".** Mã có hai câu: trước lượt tick xoá hàng thì "Hết giờ rồi ạ" (410), sau đó là "chưa giữ slot". Kế hoạch chỉ muốn một câu. Cần chủ dự án quyết câu nào đúng.
5. **Nút Kết nối (H8, X5).** Kế hoạch coi Kết nối là một bước, nhưng mã không có nút nào sinh ra lệnh kết nối trong màn phản hồi; lại có lỗi tách chuỗi. Đây là lỗi, không chỉ lệch kế hoạch.
6. **Số chạm đặt lịch xem (V1, V2).** Kế hoạch: chọn căn rồi giờ, ≤ 4 chạm, và "1 chạm tới form" từ lối tắt. Mã đi ngày, giờ, căn, xác nhận (6 chạm); trang chính theo CLAUDE.md chỉ có 5 dòng cố định nên 1 chạm không đạt được, thực tế 3 chạm. Kế hoạch tự mâu thuẫn với luật "≤ 2 chạm từ trang chính" nếu muốn lối tắt.
7. **V4 và V5.** Kế hoạch: tin nhắc có nút gọi khách / mở căn; "Đã xem, khách thích" ghi 1 chạm. Mã chỉ có "Xem lịch", "Tắt loại này", và "Đã xem" mở luồng gõ. V4 đang đạt theo sim hôm nay (không thuộc 45 mã) nhưng đặc tả ghi lệch.
8. **R5, R6, R7 (không thuộc 45 mã, ghi để chủ dự án biết).** Link chết cố ý không lộ liên hệ môi giới; căn đã thuê bị ẩn thay vì có nhãn "đã cho thuê"; lỗi tên và SĐT dùng chung một câu. Chủ dự án chưa quyết.
9. **S6 câu khoá.** Kế hoạch: "Gửi tin cho khách cần gói Pro." và một nút Nâng cấp. Mã: "là tính năng Pro 💎 (99k/tháng)", hai nút. Có thể chỉ là lời văn; cần chủ dự án quyết câu nào giữ. Quyết định 21/10 đợt thử mở Pro cho mọi người nên màn khoá chỉ hiện khi đợt thử tắt.
10. **L1, L2 so với quyết định 20/10 và 24/10.** Kế hoạch đòi "bot hỏi trong một tin" khi thiếu một trường, trong khi quyết định 24/10 chuyển nhắc thiếu thông tin sang mini app và 20/10 giữ chuyển dán sang mini app khi thiếu nhiều. Chưa rõ L2 (thiếu đúng một trường) còn hỏi tại bot hay chuyển sang app: cần chủ dự án xác nhận ngưỡng.
11. **T2, T3 so với quyết định 24/10.** Quyết định 24/10: tin trưa/tối chỉ khi có việc mới. Kế hoạch 25/10: ≤ 3 tin/ngày. Mã hiện ra 5-6 tin/ngày. Không mâu thuẫn về ý, nhưng cần quyết cách tính "tin" khi nhắc lịch xem luôn gửi (quyết định hôm nay 25/10): nhắc lịch có tính vào hạn 3 tin không? Chưa có quyết định.
12. **Kế hoạch ghi MG-P = "Free, đợt thử bật" (đặc tả T_P giải thích vậy).** Quyết định 21/10 nói "mở như Pro cho mọi môi giới". Hai cách hiểu cùng dẫn tới hành vi giống nhau; nhãn: thiếu bằng chứng rằng chúng khác nhau.
