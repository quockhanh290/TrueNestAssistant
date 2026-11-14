# Màn so sánh đề xuất cho khách thuê (bot khách, mini app phía khách)

Ngày: 29/10/2026. Mẫu tĩnh dữ liệu giả: 4 môi giới (5, 3, 4, 1 căn), 2 căn bị trùng (Monarchy giữa Linh và Mai; Sơn Thuỷ giữa Linh và Tuấn). Dùng `webapp/static/v2/tokens.css` thật, phông tự lưu, khung 390px. Ảnh căn là ô giữ chỗ.

Tệp: `A-theo-moi-gioi.html`, `B-gop-mot-danh-sach.html`, `C-the-vuot-ngang.html`, `states.html` (bốn trạng thái + đã chọn + hết hạn), ảnh chụp `*-dark.png` (A thêm `-light`), `mock.css` dùng chung. Chụp bằng playwright trên cửa sổ 1360px (mỗi khung là 390px). Chưa mở trong Telegram thật.

## Nguyên tắc chung (cả ba phương án)
- Khung BotFather: tiêu đề do Telegram vẽ, BackButton, không tab dưới, không FAB.
- Hành động chính duy nhất = nút đáy tự vẽ "Chọn môi giới X" (đúng một nút). Tim "thích" là điều khiển trong nội dung, không phải nút đáy.
- Chọn môi giới là bước khó hoàn tác (môi giới nhận số) nên có tờ xác nhận nói rõ ai nhận số, ai bị báo (luật 12).
- Chạm một căn: tờ dưới tóm tắt, dẫn sang trang chi tiết căn đầy đủ (tái dùng trang /s/, không dựng lại).
- Tim: lưu theo khách; số căn đã thích hiện cạnh từng môi giới để giúp quyết.
- Căn trùng: phát hiện theo toà + diện tích + số phòng. KHÔNG tự xoá căn của ai: vì chọn môi giới là chọn cả đề xuất của người đó, mỗi căn phải còn gắn với môi giới sở hữu nó. Chỉ gắn nhãn, nêu giá bên kia.

## So sánh theo luật CLAUDE.md

| Tiêu chí | A. Khối theo môi giới | B. Một danh sách gộp | C. Thẻ vuốt ngang |
|---|---|---|---|
| Câu hỏi chính ở khung đầu (không cuộn) | Tốt: thấy cả 4 môi giới, giá thấp nhất, độ khớp | Trung bình: thấy 3-4 căn của 11, chưa thấy "ai là ai" | Yếu: thấy 1 môi giới trọn + mép thẻ kế |
| So sánh giữa môi giới | Tốt (cuộn dọc, cùng chuẩn thông tin) | Tốt nhất giữa các căn, vì xếp chung theo khớp/giá | Yếu: không đặt cạnh nhau; cần bảng nhanh phụ |
| Số chạm tới "chọn môi giới" | 1 (bấm nút đáy khi đã tích khối) | 1 khi đã lọc một môi giới; 2 khi ở "Tất cả" (thêm tờ chọn) | 1 (thẻ đang hiện = người được chọn) |
| Một hành động chính | Đạt | Đạt, nhưng nhãn nút đổi theo trạng thái lọc | Đạt, nhãn đổi theo thẻ |
| Cử chỉ/rủi ro máy thật (mục C) | Không có | Chip cuộn ngang nhẹ | Vuốt ngang có thể va vuốt cạnh quay lại iOS: phải thử máy thật |
| Xử lý căn trùng | Dải vàng trong khối, gộp không đụng | Gộp thành 1 thẻ "2 môi giới cùng căn" + tờ chọn: gọn nhất nhưng thêm một chạm và dễ gây hiểu nhầm là chọn căn chứ không phải môi giới | Dải nhãn ở dòng căn (chưa vẽ), khách ít thấy vì chỉ xem một thẻ |
| Mật độ/spam | 13 căn thu về 4 khối | 11-13 thẻ dài, cuộn nhiều | 4 thẻ |
| Độ phong phú (ảnh, số) | Ảnh 52px hàng ngang, ảnh 60px khi mở | Thẻ ảnh 104px giống Main.dc, đầy đủ nhất | Ảnh hero + hàng 48px |
| Cho môi giới 1 căn (Tuấn) | Khối nhỏ, hơi lạc lõng nhưng ổn | Tự nhiên | Thẻ gần trống |
| Dựng/ bảo trì | Thấp (khối + danh sách mở) | Trung bình (lọc, gộp trùng, tờ chọn) | Trung bình (snap ngang) |

## Đề xuất: A, bổ sung một phần của B
Dựng A làm màn chính. Lý do: khách đang quyết "chọn AI" (môi giới là đơn vị quyết định, người nhận số), không phải "chọn căn nào". A đặt đơn vị quyết định lên đầu, một chạm một nút đáy, không có cử chỉ chưa kiểm, tất cả hiện ở khung đầu. B tốt cho khách chỉ quan tâm giá, nhưng chọn-căn-rồi-suy-ra-môi-giới là mô hình sai với quyết định đã ghi (một đề xuất = một môi giới, chọn môi giới mới mở số). Nếu muốn B sau này, thêm nó như một tab "Xem theo căn" trong cùng màn, không phải màn mặc định. C không đề xuất: yếu đúng chỗ "so sánh".

Gợi ý chi tiết cho A:
- Xếp khối: độ khớp tốt nhất rồi giá thấp nhất; đề xuất hết hạn xuống cuối, mờ.
- Chưa chọn sẵn ai khi mở (mẫu A đang tích Linh để minh hoạ); nút đáy tắt tới khi tích.
- Căn trùng: dải vàng ở từng căn nêu môi giới kia và giá; trên khối đầu trang có chip "2 căn bị trùng".
- Vào từ bot bằng nút "So sánh đề xuất"; bot chỉ nhắn một tin tóm tắt ("Có 4 đề xuất, 13 căn") rồi tin cập nhật khi có đề xuất mới (sửa tin cũ, không gửi tin mới) để đỡ spam.

## Câu cần chủ dự án quyết
1. Chọn môi giới: khách chọn được 1 hay nhiều môi giới? (mẫu giả định 1; chọn 2 thì số của khách đến hai người).
2. Khách đổi ý sau khi chọn: có cho chọn lại không, trong bao lâu? Môi giới đã nhận số thì rút lại được không?
3. Căn trùng giữa hai môi giới: chỉ gắn nhãn (đề xuất) hay ẩn bản đắt hơn? Ẩn làm đề xuất của một môi giới ít căn đi mà họ không biết.
4. Đề xuất có hạn dùng không? (60 phút là của giữ suất liên môi giới, chưa có quyết định cho đề xuất tới khách.) Đề xuất đến sau khi khách đã chọn thì xử lý ra sao?
5. Khi khách chưa chọn, có hiện tên đầy đủ của môi giới hay chỉ tên gọi/nhãn (quyết định cũ: liên hệ chỉ mở cho môi giới được chọn; tên và avatar có tính là liên hệ không)?
6. Màn này có cho khách xem số môi giới/ảnh đầy đủ của căn hay chỉ ảnh + giá như /s/ hiện tại? (cần nhất quán với trang /s/ đã duyệt.)
7. Thêm tab "Xem theo căn" kiểu B ở bản đầu hay để sau?

## Quyết định 29/10 (chủ dự án) và cập nhật phương án A
1. Khách chọn KHÔNG GIỚI HẠN số môi giới. Mỗi khối có ô chọn; nút đáy (nút tự vẽ duy nhất) = "Liên hệ N môi giới đã chọn", ẩn khi N=0. Tờ xác nhận liệt kê ai nhận số. Chọn thêm sau được: khối đã liên hệ hiện nhãn "Đã gửi liên hệ". Môi giới chưa chọn không bị báo gì (đề xuất của tôi trong mẫu, cần xác nhận). Câu hỏi 1 ở trên coi như đã trả lời.
2. Bỏ nút quay lại '‹' tự vẽ: thanh đầu chỉ còn tiêu đề; BackButton do Telegram vẽ (CLAUDE.md A.3).
3. Khung A4: chỉ MỘT nút chính; khi tờ xác nhận mở thì nút đáy ẩn, "Xác nhận gửi liên hệ" nằm trong tờ.
4. Thêm khung A5: trang chi tiết căn mở từ nút "Xem chi tiết căn" (nút phụ viền) trong tờ A3: bộ ảnh, giá + cọc, chi phí, tiện ích, ô bản đồ giữ chỗ, nhãn giá bên kia, tim. BackButton Telegram về đúng vị trí trên màn so sánh.
5. Căn trùng giữ cả hai, nhãn "Cũng có ở <tên>: <giá>"; hiện tên + chữ đầu môi giới, ẩn liên hệ trước khi chọn.
Chưa xử lý trong mẫu: chọn lại/rút số (câu 2), hạn dùng đề xuất (câu 4).

## Bổ sung 29/10: so sánh căn giữa các môi giới (A1, A6, A7)
Nhận xét chủ dự án: mẫu A chưa cho thấy so sánh các căn giữa các môi giới. Thêm vào A, giữ nguyên A1-A5.

Luồng: A1 (khối theo môi giới) -> thả tim ở từng căn (A2/A3/A5) -> khi đã thích từ 2 căn, dải "Đã thích N căn · So sánh" hiện ở A1 (nằm trong nội dung, dưới thẻ yêu cầu; không phải FAB) -> A6 bảng so sánh -> tích "Liên hệ MG" ở cột -> nút đáy "Liên hệ N môi giới đã chọn" (cùng một nút, cùng bộ đếm với A1; chọn ở đâu cũng đồng bộ) -> tờ xác nhận A4. Chạm một cột -> trang chi tiết A5; BackButton Telegram về A6.

A6: cột = căn (ảnh nhỏ, tên căn, chữ đầu + tên môi giới); hàng = giá/tháng, cọc, diện tích, phòng ngủ · WC, khu, nội thất, thú cưng, ngày trống, khớp yêu cầu, căn trùng. Ô tốt nhất (rẻ nhất, rộng nhất, khớp nhất) tô bằng màu trạng thái "còn trống" của tokens; hoà thì cùng tô; hàng khác không tô vì không có thứ hạng rõ. Số dùng Space Grotesk + tabular-nums.

Vì sao không cuộn ngang: 390px đủ cho đúng 3 cột (mỗi cột khoảng 114px, nhãn hàng nằm trên dòng giá trị thay vì một cột nhãn riêng để tiết kiệm 60px). Vuốt ngang trong WebView va cử chỉ vuốt cạnh để quay lại của iOS (mục C, chưa thử máy thật). Khi có hơn 3 căn đã thích thì hàng 5 ảnh nhỏ trên cùng chọn 3 căn để so (chạm để thêm/bớt), bảng luôn 3 cột. Cuộn dọc thì chấp nhận được.

A7a: chỉ 1 căn đã thích: 1 cột + 2 ô trống nét đứt "Thả tim thêm căn", không tô "tốt nhất", nút đáy tắt tới khi tích môi giới. A7b: 2 căn cùng môi giới: một ô chọn ở cột đầu, cột sau ghi "Cùng môi giới", nút đáy đếm 1 (liên hệ theo người, không theo căn).

Giả định tự thêm (cần xác nhận): (1) dải "So sánh" chỉ hiện khi N >= 2; (2) tối đa 3 căn một lượt so; (3) môi giới đã gửi liên hệ hiện nhãn thay ô chọn; (4) độ khớp hiển thị dạng x/5 như ở khối; (5) căn trùng nêu giá bên kia, không ẩn căn nào; (6) trang chi tiết và danh sách tim cũng mở được A6; (7) tên + chữ đầu môi giới hiện, liên hệ ẩn như A5. Tệp sinh: `gen_a6.py` (chèn khung vào HTML và chụp ảnh: `python gen_a6.py shot`).
