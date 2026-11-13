# Cổng chốt COMPARE vòng 4: phán quyết (1/11/2026, 05:25 giờ máy Calgary)

**ĐẠT.** Ba lỗi chặn của vòng trước đã hết trên trình duyệt thật, hai mục sửa kèm và ba mục nhỏ cũng xong. Còn vài lỗi nhỏ, liệt kê bên dưới, không cái nào làm khách mất dữ liệu, tin sai trạng thái đã lưu, hay thấy được số liên lạc trong các dạng đã chốt.

Cây: D:\TrueNest\TrueNestCB1, nền main 30cbdaa, chưa commit. Tôi không sửa sản phẩm. Tôi sửa hai chỗ được phép: `test_compare_round4.py` (hai test mất mạng) và `MUTATIONS.md`. Phép thử chạy trên DB tạm qua `tests/conftest.py`: hai tệp chép tạm vào thư mục compare rồi xoá ngay, `git status` xác nhận không còn. `broker_bot.db` thật, cổng 8765, cloudflared, TrueNestProd không đụng.

## 1. Tám mục của vòng 4

| # | Mục | Đo | Nhãn |
|---|---|---|---|
| 1 | Lỗi cũ sau khi lưu được | Hỏng lần đầu, Thử lại, lưu được: 1 dòng ý muốn, 0 dải đỏ, dải xanh hiện. Tích tiếp: vẫn 0 dải đỏ | đã xác minh |
| 2 | Tên môi giới | Cả 5 tên trong bảng vòng 3 ra `Linh`. Số dính, số toàn khổ, số trong vòng tròn, chữ số toán học, zalo/fb/ig/tele, link: đều bị bỏ. Không còn gì thì ra "Môi giới TrueNest". Chữ đầu ở ảnh đại diện lấy từ tên đã lọc (đọc code) | đã xác minh |
| 3 | Mất mạng lúc mở | Màn chính và chi tiết đều có chữ và nút có nhãn. Chưa từng có chữ: câu tiếng Anh, đúng như đã chốt ở vòng 3. Đã từng tải được: tiếng Việt đúng ("Mạng đang gián đoạn", "Thử lại"), cả hai màn. Có mạng lại, bấm Thử lại: hai màn đều tải đủ | đã xác minh |
| 4 | Giữ vị trí cuộn ngang | `scrollLeft` 600 về 600 | đã xác minh |
| 5 | Hết phiên lúc lưu | Trạng thái `session`, không có nút đáy | đã xác minh |
| 6 | Phí kiểu chữ | "2tr" và `True` in "—", không lỗi 500 | đã xác minh |
| 7 | Thẻ theo mẫu D | Rộng 348px, cao 76px và 90px (cả vi lẫn ru, có 2 lý do), ảnh 52px, có khu, có `›`, trang rộng đúng 390 | đã xác minh |
| 8 | Chữ nhỏ | Tiếng Nga đúng ở 1, 2, 4, 5, 11, 12, 21, 22. Điện, nước có đơn vị. Không còn "— WC" (theo test) | đã xác minh |

## 2. R9: đã bắt
Hai test mất mạng giờ đo riêng thẻ chữ lỗi, không tính nhãn nút. Bản sản phẩm vẫn xanh 45/45, nên lỗi 3 đã hết thật. Đột biến R9 bị bắt: 10 đỏ của 45, đúng 5 test màn chính và 5 test chi tiết. Tệp: `compare-gate-out4\d_mutations_r9_gate.txt`. **Đã xác minh.**

## 3. R7: không tương đương trọn vẹn, nhưng không che lỗi sản phẩm
Câu hỏi "lỗi rồi tích tiếp mà không bấm gửi": dải đỏ mất ngay, do hàm tích tự xoá, không phụ thuộc dòng R7. Đo: 1 dải trước, 0 dải sau. **Đã xác minh.**

Ghi chú "tương đương" chưa đúng hẳn. Tờ xác nhận không chặn bấm hai lần. Chạm đúp, lần đầu hỏng, lần hai lưu được: 2 lần gửi, 1 dòng ý muốn.
- Bản thật: 0 dải đỏ, dải xanh hiện.
- Bản bỏ dòng R7: dải đỏ nằm cạnh dải xanh, đúng lỗi 1.

Dòng code đúng và đang có tác dụng; thứ thiếu là một test chạm đúp. Chạm đúp khi cả hai lần đều thành công: 1 dòng ý muốn, không báo lỗi, nên chạm đúp không gây ghi trùng. Tôi không thêm test vì việc này ngoài phần được phép sửa; đã ghi đúng vào `MUTATIONS.md`.

## 4. Xem ảnh bằng mắt
Đã xem reason-cards sáng và tối, six-photos, two-photos, detail-full (sáng), so với `D-moi-gioi-light.png`. Thẻ giờ là dòng ngang một căn một hàng, ảnh nhỏ, có khu, có `›`, đúng tinh thần mẫu; lưới 2 cột của vòng trước đã bỏ. Màu đúng palette ở cả hai chế độ. Ảnh tối chỉ xem reason-cards.

Khác mẫu, không chặn: giá nằm cùng dòng với khu thay vì dòng riêng, chữ giá nhỏ hơn mẫu. Ảnh chụp dùng dữ liệu giả nên tên là "Broker" và diện tích là "—", không phải lỗi hiển thị.
Trong khung ảnh detail-full, dòng Nước vẫn nằm dưới mép; giá trị đã có từ phép đo API. **Đã xác minh** phần nhìn thấy.

## 5. Số máy
- Bộ đầy đủ: dòng cuối tệp đúng 6648 đạt, 4 đỏ, 40 xfail, 48 lỗi. Bốn đỏ đúng 2 test trang chia sẻ tiếng Anh và 2 test workspace; 48 lỗi đều ở fwdfix. **Đối chiếu tệp: đã xác minh. "Có sẵn ở main": giữ theo báo cáo, tôi không chạy lại.**
- reqedit gate: 40 đạt. Sim: Q30 CHƯA ĐẠT có trong tệp; 148/149 và "đỏ cả main" giữ theo báo cáo.
- Ảnh: 28 tấm, 28 đạt.
- Đột biến, tổng 51: 49 bắt (46 + R6, R8, R9), 2 sống (19 tương đương, R7 như mục 3). Con số 17 đầu vào của mục 19 giữ theo báo cáo.
- R21: `find -newer _task_compare_r4.md` trong thư mục compare trước khi tôi sửa chỉ ra `MUTATIONS.md`, không tệp test nào. **Đã xác minh theo thời gian tệp.**

## 6. Lỗi nhỏ, không chặn (đều đã xác minh, trừ khi ghi khác)
- **Trang mở chậm thì trắng.** Trong lúc chờ chữ, màn chính chỉ có tiêu đề "Trang", chưa có trạng thái đang tải; màn chi tiết thì có. Lời gọi không có giới hạn thời gian, nên treo bao lâu là trắng bấy lâu. Tự hết khi có phản hồi hoặc mạng báo lỗi. Thời gian thật trên điện thoại: chưa ai kiểm. Sửa một dòng: gọi `state('loading', false)` trước khi tải chữ.
- **Nút Thử lại chết còn sót một đường.** Lưu hỏng, rồi bỏ chọn hết qua tờ căn: dải đỏ còn, bấm Thử lại không có gì xảy ra. Dải đỏ vẫn nói đúng là chưa lưu được, tích lại thì mất. Sửa một dòng: xoá `saveError` ở nút bỏ chọn trong tờ căn.
- **Tên bị lọc quá tay.** Tìm chuỗi con nên "ig" ăn cả tên có chữ đó: `Craig` thành "Môi giới TrueNest", `Tiger Lê` thành `Lê`, `Trần Bigg` thành `Trần`. `Nguyễn Văn A.` mất chữ `A.`, `Linh/Tuấn` thành tên trung tính. Không lộ gì, tên lưu không đổi; môi giới người nước ngoài có thể bị mất tên.
- **Tên vẫn lọt có chủ ý.** `Linh Zalo - linhtran` ra `Linh linhtran`, vì từ bị bỏ là dấu gạch. Cùng họ với `Linh linh_tran90` và `Linh chín không năm` mà vòng 3 đã chấp nhận (riêng `linh_tran90` nay bị bỏ vì có chữ số). Muốn kín phải kiểm lúc môi giới đặt tên, ngoài lượt này.
- **Phí 0.8** in "0,0000008000000000000001 triệu", dài và xấu hơn vòng trước. Chỉ ở trang chi tiết, và chỉ khi có dòng lưu giá trị như vậy; số dòng thật như thế: chưa ai kiểm.
- Thẻ thiếu diện tích in "Sơn Trà · —".
- Các lỗi nhỏ còn lại của vòng 3 không kiểm lại (nội thất lặp nhãn, 404 báo mạng, 409 không tải lại, `text-wrap:nowrap`).

## Chưa kiểm được
Telegram thật, máy iPhone/Android, bàn phím, cuộn ngang đụng cử chỉ vuốt cạnh: **chưa ai kiểm.** EXIF ảnh R2: **chưa ai kiểm.** Ràng buộc deploy giữ nguyên: không phát hành `btn_offers` cho khách thật trước CB3.

## Tệp để commit (đúng tên, tường minh, đã khớp `git status`: 31 tệp)
Sửa (14): db/match.py, db/renter.py, docs/design/navigation-2026-10-17.md, feat_renter.py, renter_text.py, tests/acceptance/reqedit/test_reqedit_bot_web.py, tests/acceptance/reqedit/test_reqedit_extra.py, tests/acceptance/reqedit/test_reqedit_gate.py, tests/test_backend_hardening.py, webapp/api_renter.py, webapp/server.py, webapp/static/v2/api2.js, webapp/static/v2/index.html, webapp/static/v2/router.js

Mới (17): renter_offers.py, webapp/static/v2/offers.css, webapp/static/v2/pages-offers.js, tests/acceptance/compare/MUTATIONS.md, tests/acceptance/compare/compare_harness.py, tests/acceptance/compare/test_compare_api.py, tests/acceptance/compare/test_compare_auth.py, tests/acceptance/compare/test_compare_cheaper.py, tests/acceptance/compare/test_compare_contact.py, tests/acceptance/compare/test_compare_fit.py, tests/acceptance/compare/test_compare_fit_reason.py, tests/acceptance/compare/test_compare_gate_new.py, tests/acceptance/compare/test_compare_more.py, tests/acceptance/compare/test_compare_privacy.py, tests/acceptance/compare/test_compare_round4.py, tests/acceptance/compare/test_compare_text_bot.py, tests/acceptance/compare/test_compare_ui.py

Không kèm: `_task_*`, `_norm/`, `__pycache__`.

Commit phải ghi: ngoại lệ 3 chạm; lý do tờ xác nhận tự vẽ thay `showConfirm` (phải liệt kê tên, luật B12); chưa thử trên Telegram thật; R7 sống và lý do.
