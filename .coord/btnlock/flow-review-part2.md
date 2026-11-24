# Rà trải nghiệm MG phần 2: khớp/gửi khách, lịch xem, giao dịch, liên MG
Nhãn: [X] đã xác minh (đọc mã, chưa chạy máy thật), [S] suy ra. Đường dẫn tính từ gốc repo; mốc dòng ở cây btnlock-b7bb49.
Ca thường (đếm từ mã): Gửi căn từ kết quả khớp = 5 chạm sau thẻ khách, 2 bong bóng (1 tin sửa dần + 1 tin Copy). Đặt lịch từ thẻ khách = 4 chạm, 1 tin. Đặt lịch từ căn = 6 chạm. Ghi deal từ menu = 4 chạm + gõ tiền. Sửa 1 trường deal = 3 chạm + gõ. Sửa 1 trường khách = 4-5 chạm + gõ.

## Luồng 1. Khớp khách + gửi căn
1.1 [X] Nút gửi bị cắt: `feat_clients.py:1947-1951,1994-1996`. 5 kết quả + Xem khách + Trang chính = 7 > 6 nút nên cap_rows còn 3 nút "Gửi cho khách" dù chữ liệt kê 5; có lời mời "Cập nhật ngay/Để sau" thì mất luôn Xem khách/Trang chính. Căn 4-5 chỉ gửi được qua app. Sửa: 3 kết quả/trang + ➡️ Xem thêm, bỏ khối enrich dài (1934-1946,1986) xuống 1 dòng.
 TRƯỚC: "Em tìm được 5 tin... Chọn tin để gửi cho khách nhé 👇" (chỉ 3 nút 1-3). SAU: "Em tìm được 5 tin (xem 1-3). Anh bấm số để gửi cho chị Lan." [Gửi 1][Gửi 2][Gửi 3] [➡️ Thêm 2 tin].
1.2 [X] Màn chọn thừa: `feat_clients.py:2352-2354` đã chọn đúng 1 căn nhưng vẫn dựng màn "đã chọn 1/3" rồi bắt bấm "Xong, tạo tin nhắn" (`feat_sendclient.py:452`). Sửa: gọi thẳng _compose. Tiết kiệm 1 chạm, 1 màn.
1.3 [X] Màn chọn nhiều căn chỉ 1 căn/trang khi >2 căn (`feat_sendclient.py:317`): chọn 3/5 căn = 3 chạm tick + 2 chạm trang + Xong. Sửa [S]: hàng 3 nút số "⬜1 ⬜2 ⬜3" + ➡️ + Xong + Quay lại = 6 nút, 3 căn/trang.
1.4 [X] Bàn phím không nhất quán: `s2c_backtpl` (`feat_sendclient.py:633-638`) thiếu "Chọn lại" và dòng "Tin nhắn đã soạn xong (ngôn ngữ)" so với `_show_composed` (505-515); `s2c_tpl` (670-676) có nút nhưng mất dòng chú thích. Dùng chung 1 hàm vẽ.
1.5 [X] Nhãn mơ hồ: `feat_sendclient.py:713-721` "📝 Cập nhật ngay" ngay sau khi vừa gửi mở câu "chị Lan đã chọn căn nào chưa ạ?" (khách chưa kịp trả lời).
 TRƯỚC: "Đã lưu: gửi 2 tin cho Lan ✓ [📝 Cập nhật ngay]". SAU: "Em đã ghi gửi 2 căn cho chị Lan ✓. Khi chị ấy trả lời, anh bấm [Khách đã chọn căn]. Em sẽ nhắc lại sau 2 ngày."
1.6 [X] Ghi trước khi xác nhận: `feat_sendclient.py:822-844` s2c_chose đã đổi khách sang "Chờ chốt xem", ghi căn khách chọn, gắn căn TRƯỚC khi MG gõ giờ; nút ❌ Hủy chỉ quay về thẻ, không hoàn lại. Câu hai ý liền nhau.
 TRƯỚC: "Khách chốt căn này ạ? 🏠 ... Chốt đi xem ngày giờ nào ạ?". SAU: "Chị Lan chọn căn 2PN An Thượng 12tr đúng không ạ? Anh gõ ngày giờ đi xem giúp em (vd: mai 9h sáng)." + [Chưa có giờ, lưu căn đã chọn][Hủy]; chỉ ghi khi bấm/ gõ xong.
1.7 [X] Đặt giờ bằng chữ tự do, kết quả không nút sửa: `feat_sendclient.py:894-899` chỉ có menu; "thứ 7 2h chiều" parse sai thì phải mò vào Lịch xem. Thêm [🕙 Đổi giờ][❌ Hủy lịch] như `_save_scheduling` (feat_viewings.py:454-458).
1.8 [X] Đăng liên MG 1 chạm không xác nhận, xong chỉ "Quay lại": `feat_match.py:482-496`. Gửi nhu cầu khách cho MG khác mà không có màn xem trước; không có nút "📢 Yêu cầu đã đăng" (broadcast cũ có, 463-469). Chỉ hiện ở màn "không có tin khớp" (`feat_clients.py:1761-1764`), còn có tin khớp mà muốn nhờ thêm thì bot không có đường ([X] `_client_more_kb` 1362-1371 không có). Nhánh `client:broadcast:` không còn nút nào tạo ra (grep chỉ thấy bot.py:1985 + test) [X]: nhánh chết.

## Luồng 2. Lịch xem
2.1 [X] Hai đường đặt lịch lệch nhau: từ khách lưu ngay, có giờ + Hủy/Đổi giờ (`feat_viewings.py:220-222,454-458`); từ căn (`vw_from_listing` 117) vẫn hiện lại màn chọn căn dù căn đã chọn sẵn, rồi "Xong, tiếp tục" rồi "Xác nhận" (349-391,463) = 6 chạm; kết quả `vw_confirm` (509) thiếu giờ và thiếu nút.
 TRƯỚC: "Đã đặt lịch xem 1 căn ✓". SAU: "Đã đặt lịch xem ✓ Thứ 7, 14:00 với chị Lan, căn 2PN An Thượng." [❌ Hủy lịch][🕙 Đổi giờ]. Sửa: nếu listing_ids đã có 1 căn thì dùng nhánh single_listing.
2.2 [X] Hủy lịch không hỏi lại ở 3 chỗ (`feat_viewings.py:595-597` vw_delete; nút danh sách 1001-1002; màn lưu 455), trong khi nút trong tin nhắc có hỏi (`vw_cancelrem` 775-778). Không nhất quán. SAU: "Hủy lịch xem chị Lan 14:00 thứ 7? [Hủy lịch][Giữ lại]".
2.3 [X] Tin nhắc sau xem: 3 nút một hàng, "👍 Đã xem, khách thích" 22 ký tự > giới hạn 12 cho hàng 3 nút (`reminders/feat_remind_viewings.py:143-150`, `tgkit/keyboard_policy.py:23`) nên bị cắt trên máy hẹp. Sửa 2 hàng: [✅ Đã xem][👍 Khách thích] / [🚫 Không đến][❌ Hủy lịch].
2.4 [X] "Đã xem" (vw:seen) bắt gõ ý kiến từng căn (`feat_viewings.py:656-662,787-830`): N căn = N tin hỏi, MG muốn bỏ qua phải gõ chữ "bỏ qua", không có nút. Thêm [Không có ý kiến, ghi đã xem].
2.5 [X] Câu hỏi cũ còn nút sống: nút ❌ Hủy ở tin hỏi feedback đầu (829-830,833-840) vẫn bấm được sau khi đã lưu, trả "Ok, để sau nhập cũng được ạ" dù đã lưu xong. Kiểm trạng thái, nếu đã lưu thì báo "Đã lưu rồi ạ".
2.6 [X] "Để sau" sau khi ghi khách không đến (682-687) trả lại đúng câu "Đã ghi khách không đến ạ." lần nữa, không có việc mới. Chỉ nên gỡ nút, hoặc đổi: "Ok, em để đó, khi nào cần hẹn lại anh mở thẻ khách nhé."
2.7 [X] Tin nhắc trước giờ chỉ có [Xem lịch] (`feat_remind_viewings.py:138-141`): đổi giờ/hủy cần 3-4 chạm. [S] thêm [🕙 Đổi giờ][❌ Hủy].
2.8 [X] Khách từ TrueNest: `vw_outcome_happened` (`feat_viewings.py:1046-1065`) hỏi "Buổi xem có diễn ra không?" rồi mới gửi tin hỏi riêng từng căn: 1 căn = 2 tin + 2 chạm cho 1 thông tin; N căn = N tin riêng. Nên hỏi 1 tin: [Chốt][Sắp chốt][Còn cân nhắc][Loại][Khách không đến].
2.9 [X] "Ghi deal luôn nhé?" sau khi đánh dấu căn đã thuê (`listings/feat_rented_by.py:48-49`) mở `deal:new` (danh sách chung, thêm 1-2 chạm) dù đã biết khách + căn; `deal:tn` (feat_deals.py:482) đã có sẵn đường điền sẵn.

## Luồng 3. Giao dịch
3.1 [X] "Ghi deal mới" nằm sau "Thêm thao tác" (`feat_deals.py:756,106-107`): Hoa hồng → Thêm thao tác → Ghi deal mới → chọn cặp = 4 chạm. Đưa [➕ Ghi deal mới] lên hàng đầu màn Hoa hồng.
3.2 [X] 1 câu trả lời sinh 3 tin: `feat_deals.py:617-629` "Đã lưu deal ✓", "Đã chuyển căn sang Đã cho thuê.", rồi hướng dẫn trả phí. Gộp: "Đã lưu deal chị Lan: hoa hồng 15tr 🎉 Căn 2PN An Thượng đã chuyển sang Đã cho thuê." + tin phí (giữ riêng vì có ảnh/nút).
3.3 [X] Ví dụ tiền khác nhau/khó đọc: tin tự hỏi sau chốt (`feat_deals.py:705-706`) "vd: 7500000"; màn thủ công (518) "vd: 15tr". SAU: "Hoa hồng deal này bao nhiêu ạ? (vd: 7tr5, hoặc bấm Bỏ qua)".
3.4 [X] Sửa deal: xem phần Nhóm 4 (preview là tin mới, nút "Lưu" cũ lưu giá trị mới nhất).
3.5 [X] Chỉ 4 deal/tháng sửa được trong bot: `feat_deals.py:753-754`; handler `cms:page:` (123) có nhưng không nút nào tạo ra (grep chỉ thấy cms:m: ở 108). Deal thứ 5 trở đi phải vào app; nên có [➡️ Xem thêm] hoặc nói rõ "xem/sửa trong app".
3.6 [X] Ngõ cụt nhẹ: `feat_rented_by.py:52` "Em đã ghi nhận ạ." không nút; sau khi lưu deal chỉ có menu, không có [Xem hoa hồng tháng này].

## Luồng 4. Liên môi giới
4.1 [X] Ngõ cụt chính: Kết nối/Nhắn tin/Hủy biến tin danh sách phản hồi thành 1 dòng không nút (`feat_match.py:1537-1538,1405-1410,1417`); mất nút của MG khác. Màn "Yêu cầu đang mở" (544-573) chỉ có "Đóng yêu cầu", không có "Xem phản hồi"; đường về danh sách chỉ là tin báo cũ (`mresp:view`, tin 3 phản hồi hay nhắc nợ 45). Sửa: giữ danh sách, đổi nút MG đó thành "⏳ Đã gửi lời mời"; thêm [👀 Xem phản hồi] vào 525-535 và 561-568; `match_responses_view` rỗng (1353-1356) thêm [Quay lại].
4.2 [X] Câu cứng ở lời mời kết nối (`feat_match.py:1525-1527`).
 TRƯỚC: "🤝 🔍 Cần tìm listing muốn kết nối với anh! Yêu cầu: ... Anh đồng ý chia sẻ thông tin liên hệ không?". SAU: "🤝 Môi giới đang tìm căn [2PN Sơn Trà dưới 15tr] muốn kết nối trực tiếp với anh. Liên hệ chỉ hiện khi cả hai bên đồng ý. Anh đồng ý không ạ?"
 Từ chối (1593): TRƯỚC "🏠 Có listing đã từ chối kết nối. Anh thử với tin khác nhé!" SAU "Môi giới bên kia chưa muốn kết nối lúc này ạ. Anh vẫn nhắn qua em được."
4.3 [X] Đóng yêu cầu 1 chạm, không hỏi lại (`feat_match.py:576-614`) dù yêu cầu đã "đủ phản hồi" và việc đóng báo hết người đã đề xuất. SAU: "Đóng yêu cầu này? Có 3 môi giới đã đề xuất, em sẽ báo họ. [Đóng][Giữ lại]".
4.4 [X] Câu hướng dẫn sai tên nút: `feat_match.py:551-554` "chọn khách → 📢 Nhờ broker khác tìm" nhưng không có nút đó; nút thật là "📣 Đăng tìm liên môi giới" ở màn không khớp.
4.5 [X] Báo phản hồi nhiều tin: `feat_match.py:644-672,365-379` 3 phản hồi = 2 tin "(1/3), (2/3)" + 1 tin tổng. [S] sửa dần 1 tin, hoặc chỉ báo lần đầu + lần tổng.
4.6 [X] Chuyển tin qua bot (`feat_match.py:1458-1459`) xong chỉ "Em đã chuyển tin nhắn tới ... ✓" không nút về danh sách; cùng gốc 4.1.

## Nhóm 4: nút xử lý thông tin nhiều bước (sau khi cập nhật 1 mục bot làm gì)
| Luồng | callback, tệp:dòng | Sau 1 mục hiện nay |
|---|---|---|
| Ghi deal mới | deal:new (`feat_deals.py:348`) → deal:pick 404 / deal:mc 421 → deal:ml 460 / deal:tn 482 → hỏi tiền 510 → nhận chữ 540 | Lưu xong: 2-3 tin lẻ (3.2), chỉ nút menu; không có "ghi deal khác" |
| Tự hỏi sau chốt | `prompt_commission_for_client` 673 (từ `client_set_status` feat_clients.py:1509) | Tin mới tách khỏi thẻ khách; nút Bỏ qua deal:skip_auto 726 |
| Sửa deal | deal:ed 167 → deal:amt/dt/nt 198 → gõ 214 → deal:save 256 / nosave 340 | Preview là tin MỚI; tin hỏi cũ còn nút Hủy. Sửa 2 lần liền thì "Lưu" ở preview cũ lưu giá trị mới nhất (state ở 230,259), không phải giá trị trên tin đó [X]. Lưu xong chỉ "Đã sửa ✓ [💰 Hoa hồng]", không về thẻ deal để sửa trường kế (3 chạm lại) |
| Xóa deal | deal:del 279 → delok 298 → deal:st 323 | Có hỏi lại đủ; xong chỉ "Hoa hồng". (deal:st đã biết) |
| Thêm khách | clients:new 484 → addmode 506 → tên 635 → SĐT 665 → nhu cầu 689 → mức gấp 710 → `_finish_add_client` 742 | Mỗi bước là tin MỚI; nút "Bỏ qua" SĐT (660), nút phòng ngủ (680) và nút mức gấp (541) ở tin cũ vẫn sống. Câu "đã có thông tin viết sẵn chưa?" (494) là hỏi thừa: nhận chữ dán luôn, nút phụ [Hỏi từng câu] |
| Dán thông tin khách | clients:pasteok 942 → extrareq 993 | Lưu khách rồi hỏi "yêu cầu đặc biệt gì thêm?" bắt bấm Bỏ qua mới ra kết quả (980-989); xong kết quả không nhắc đã lưu |
| Sửa khách | client:more 1374 → client:edit 1522 (3 trường/trang, 8 trường) → client:editfield 1551 → gõ 1642 | Xong: thẻ khách + "Cập nhật xong ✓" (tốt), nhưng sửa trường kế = Thêm thao tác → Sửa → (trang 2-3) lại; Mức gấp/Giới tính/Trạng thái chọn nút xong về thẻ ngay (1607,1625,1485) |
| Đổi trạng thái khách | client:status 1459 → client:setstatus 1485 | 3 trường/trang, 9 trạng thái = 3 trang; nhãn "Chờ chốt xem" vs "Đã chốt xem" (db/client_rules.py:170-171) khó phân biệt |
| Đặt lịch | vw:c 90 → lpick 247/309 → date 167 → time 194 → vw:ok 463 | Từ khách lưu ngay; từ căn qua màn xác nhận (2.1) |
| Feedback buổi xem | vw:fb 647 → gõ từng căn 843 | Mỗi căn 1 tin mới, tin đầu còn nút Hủy sống (2.5) |

## Tổng
Đã xác minh (X) 29 điểm, suy ra (S) chỉ ở đề xuất cách sửa. Chưa chạy thử trên Telegram, chưa đọc kỹ `send_outbox_notifications` (feat_match.py:918-1240, nhiều loại tin do db/ tạo câu chữ) và `feat_shares.py`.
