# Đo mục 8 và 9 (báo cáo UI 30/10), main bbb810e, chỉ đọc

Cách đo: dựng DB tạm (script ở C:\tmp\m89\m8.py và m9.py), gọi hàm thật. Không đụng broker_bot.db ngoài một lần đọc `mode=ro`.

## Mục 8. Màn "Căn hợp với khách" (/clients/:id/matches)

### 8a. "9 căn khớp" và "12 căn phù hợp" (ĐÃ XÁC MINH, tái tạo được)
Ca dựng: 1 khách (2PN Sơn Trà dưới 15tr), 9 căn khớp, 3 căn khác khu (Hải Châu 3PN), 1 căn đã thuê.
Đường thật của trang: `API.sendListings` -> `webapp/api.py:949` -> `db/send_rules.py:send_listing_options` (147-199).
Kết quả đo: total=9, matched_count=9, len(items)=12, cờ matched=9.
- Con số 9 = ô số liệu "căn khớp": `pages-more.js:217` đọc `d.total`; `send_rules.py:177,192` đặt total = len(kết quả `matching.client_matches`) (luật khớp cứng + giá sàn + bỏ nháp, db/matching.py:459-507).
- Con số 12 = dòng đếm "N căn phù hợp": `pages-more.js:224-225` dùng `items.length`. Nhưng `items` trên đường này là TOÀN BỘ kho gửi được của môi giới (send_rules.py:161-165, 184-188: mọi căn status gửi được và có ảnh), căn khớp xếp trước, cờ `matched`.
- Hai số cùng một trang, cùng một lần gọi; chỉ khác tập đếm: 9 = tập khớp, 12 = tập khớp + chưa khớp (3 căn). Không phải hai luật khớp.
- Đường cũ `GET /api/client/<id>/matches` (`api.py:380`, `get_client_matches`) gọi cùng `matching.client_matches`; đo ra total=9, len(items)=9. Trang v2 không còn dùng đường này nếu `API.sendListings` có (pages-more.js:273); đường cũ chỉ là dự phòng.
- Bot dùng cùng hàm: `feat_sendclient.py:184 _candidates` gọi `send_listing_options` (bộ chọn căn); màn "Tìm tin phù hợp" của bot (`feat_clients.py:1702,1719`) gọi trực tiếp `matching.client_matches` và đếm "N tin phù hợp" = chỉ căn khớp. Luật khớp bot = web (một hàm). Cách đặt tên số đếm thì khác: bot "phù hợp" = khớp; web "căn phù hợp" = cả kho.
- Ý định thiết kế: CÓ cho việc có hai nhóm. `docs/design/multi-send-2026-10-23.md:26-27` quyết bộ chọn chung: nhóm "Hợp với khách" đứng trước, rồi "Tất cả căn còn trống". Memory project-picker-order-decisions-29-10 quyết một thứ tự chung. Nhãn "N căn phù hợp" là THIẾU BẰNG CHỨNG là có ai chủ ý đặt: dòng đếm `countLine(count)` có từ ec6c300 (17/10, danh sách một nhóm) và không được sửa khi MULTI tách hai nhóm (23/10). Suy luận: tàn dư nhãn, không phải định nghĩa thứ hai được thiết kế.
- Phụ: dòng "Hiện N căn khớp nhất trong M" (pages-more.js:224) cũng dùng `items.length` so với `total`; trên đường send_listing_options, items (cả kho) thường lớn hơn total nên điều kiện `total > items.length` sai, dòng này không bao giờ báo cắt. Chưa chạy ca này (thiếu bằng chứng, nhưng đọc code là rõ).

Đề xuất 8a: đổi nhãn/đổi số đếm ở giao diện, không đụng luật khớp. Dòng đếm dùng `matchedItems.length` cho nhóm khớp ("9 căn hợp với khách") và thêm số riêng cho nhóm "Tất cả căn còn trống (3)". Máy chủ giữ nguyên.
Câu hỏi cho chủ dự án: dòng đếm đứng đầu nên đếm căn khớp hay cả kho? Đề xuất: căn khớp, kho có tiêu đề nhóm riêng.

### 8b. Không hiện tên khách (ĐÃ XÁC MINH bằng đọc code)
`pages-more.js:215` chỉ vẽ avatar chữ cái (`UI.avatar(c.name)`) và thẻ nhu cầu (`tagsHtml`); không có chỗ in `c.name` thành chữ, không gọi `ctx.setTitle`. Payload có tên: `send_rules.py:198` trả `client: {id, name}`. Lỗi hiển thị thuần giao diện. Sửa: in tên làm tiêu đề thẻ định danh. Chưa chụp lại màn.

### 8c. Tên căn bị cắt và lặp giá (ĐÃ XÁC MINH bằng đọc code, chưa chụp)
- Thẻ căn `pickCard` (pages-more.js:54-65) in giá lớn (`.tn-price`) rồi tên (`.tn-pk__t`) với CSS `white-space:nowrap; overflow:hidden; text-overflow:ellipsis` (app2.css:583): tên dài bị cắt "...".
- Máy chủ ghi đè tên bằng `picker_labels` (send_rules.py:189-190; db/listing_rules.py:65-98): khi hai căn trùng tên thì nối " · <giá>", rồi " · <m²>", rồi " · đăng dd/mm". Nhãn này làm cho bộ chọn dạng chữ (bot). Thẻ web đã có giá riêng, nên giá bị lặp, và hậu tố làm tên dài hơn khiến bị cắt đúng đoạn phân biệt.
- Là thiết kế có chủ ý (memory B4 29/10: trùng tên thêm giá -> diện tích -> ngày) cho bộ chọn chung; không tính đến thẻ web có giá riêng.
Đề xuất: web hiển thị tên thật (`listing_display_name`) và, nếu trùng tên, phần phân biệt xuống dòng phụ (không cắt, không lặp giá); hoặc gửi thêm trường `title_plain` + `title_hint`. Câu hỏi: giữ một nhãn chung cho bot+web (cắt giá ở web) hay hai trường?

## Mục 9. Số liệu Dashboard và Hồ sơ

### 9a. "12 trống + 2 thuê = 14" và "đang đăng 11/14" (ĐÃ XÁC MINH định nghĩa; dữ liệu ảnh CHƯA tái tạo được)
- Dashboard: `/api/today` -> `status_counts = db.listing_status_counts` (api.py:1515; db/webreads.py:8, mọi trạng thái trừ deleted). Donut (pages-hub.js:38-43): "Còn trống" = submitted + uncertain + active; "Đang chốt" = negotiating + deposited; "Đã thuê" = rented; giữa vòng = tổng mọi trạng thái.
- Hồ sơ: `profile_listing_counts` (db/brokers.py:437-446) + `PROFILE_ACTIVE_STATUSES = draft, pending_info, submitted, uncertain` (utils.py:196). "Căn đang đăng" = số này; "trên N căn" = mọi trạng thái trừ deleted.
- Hai định nghĩa "đang" khác nhau: dashboard tính `active` và không tính nháp/chờ bổ sung; hồ sơ tính nháp/chờ bổ sung và không tính `active`.
- Ca dựng: 11 submitted + 1 active + 2 rented. Đo: status_counts = {active 1, rented 2, submitted 11} nên dashboard "12 trống + 2 thuê, 14"; hồ sơ stats = active_listings 11, total_listings 14. Khớp đúng ba số trên ảnh (12, 2, 14, 11/14). Đây là cách duy nhất khớp: nếu lệch do nháp thì tổng giữa donut sẽ là 15.
- Nhưng trong DB thật, `active` là giá trị không còn ai ghi: ghi chú db/listings.py:14-19 "0 rows hold it in the real DB"; đọc ro broker_bot.db hôm nay: 14 submitted, 0 active. Vậy lệch 12/11 trên ảnh nhiều khả năng do dữ liệu thử/fixture có trạng thái `active`, không xảy ra với môi giới thật. Không tìm được script dựng dữ liệu ảnh, nên CHƯA tái tạo được dữ liệu gốc của ảnh.
- Nhãn cho kết luận: lệch định nghĩa giữa hai màn là có thật (ĐÃ XÁC MINH); lệch đó có hiện ra ở dữ liệu thật hay không là THIẾU BẰNG CHỨNG (DB thật hiện không có hàng `active`).
Đề xuất: đổi định nghĩa cho một nguồn: lấy "Căn đang đăng" ở hồ sơ = cùng tập "Còn trống" của dashboard (submitted+uncertain+active), hoặc thêm `active` vào PROFILE_ACTIVE_STATUSES. Đổi nhãn không đủ vì cùng chữ "đang đăng/trống" hai nghĩa. Lưu ý PROFILE_ACTIVE_STATUSES còn là tập tính điểm uy tín (9b), nên đổi nó đổi cả điểm; cần chủ dự án quyết nháp có tính vào điểm hay không.
Câu hỏi: nháp và chờ bổ sung có được tính là "đang đăng" ở hồ sơ không? (hiện có; dashboard không.)

### 9b. Điểm uy tín 82 so với 70% và 100% (ĐÃ XÁC MINH: khớp, không phải lệch)
Công thức `utils.broker_profile_score` (utils.py:201-261): điểm = round(0,6 x độ đầy đủ trung bình + 0,4 x % tin mới) trừ 10 điểm mỗi lần báo "xác nhận giả" (false_refresh_reports). Chỉ tính căn thuộc PROFILE_ACTIVE_STATUSES. Tin mới = xác nhận trong 7 ngày (FRESHNESS_WINDOW_DAYS = 7, utils.py:198).
Kiểm số học: 0,6 x 70 + 0,4 x 100 = 82. Đúng bằng số trên ảnh. Ca dựng của mình (độ đầy đủ 50, mới 100) ra 70 = 0,6x50 + 0,4x100, đúng công thức.
Vì sao nhìn như lệch: màn hồ sơ (pages-lists.js:668-671) hiện điểm tổng và hai thanh nhưng KHÔNG hiện trọng số 60/40 và không hiện khoản trừ 10 điểm/lần báo giả (API có trả `false_refresh_reports`, màn không vẽ). Người đọc tự trung bình hai thanh sẽ ra 85, không phải 82, nên thấy mâu thuẫn. Nếu có khoản trừ thì điểm thấp hơn công thức hai thanh mà không có giải thích nào.
Đề xuất: giữ công thức; đổi nhãn hai thanh thành "Tin đầy đủ (60%)" và "Độ mới của tin (40%)", và hiện dòng "Trừ N điểm do báo xác nhận giả" khi N > 0. Câu hỏi: chủ dự án có muốn lộ trọng số không? (quyết định sản phẩm, không phải lỗi.)

## Tóm tắt nhãn
- ĐÃ XÁC MINH: 9 vs 12 do hai tập đếm khác nhau trên cùng trang (khớp vs cả kho); luật khớp bot=web một hàm; tên khách không được vẽ; tên căn bị cắt do CSS nowrap + nhãn máy chủ nối giá; 12 vs 11 do hai định nghĩa "đang" (active vs nháp); 82 = 0,6x70 + 0,4x100.
- THIẾU BẰNG CHỨNG: ai chủ ý đặt nhãn "căn phù hợp" cho cả kho (suy luận là tàn dư); dữ liệu gốc của ảnh 12/11 (không có script dựng; DB thật không có `active`); dòng "Hiện N khớp nhất trong M" có sai trên đường mới hay không (đọc code, chưa chạy).
- CHƯA AI KIỂM: các màn trên Telegram thật; chụp lại 390px sau khi sửa.
