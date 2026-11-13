# Dò màn so sánh đề xuất cho khách (31/10/2026, chỉ đọc)

Cây đọc: D:\TrueNest\TrueNestCB1 (df45526 = main). Nhãn: [XM] đã xác minh bằng đọc code/tệp; [THIẾU] thiếu bằng chứng; [CHƯA] chưa ai kiểm. Không chạy gì, không mở DB thật. Mọi số "chạm" là đếm tay trên mẫu, chưa thử máy thật.

Tệp mẫu: ui/mock-compare-2026-10-29/gen_d.py (sinh D-mot-man-nhieu-kieu-xem.html), mock.css, design.md, states.html. Lưu ý: design.md viết lúc 22:57 ngày 29/10, TRƯỚC mẫu D (23:33); phần so sánh trong design.md vẫn là mẫu A/A6. states.html chỉ có 6 khung cũ (A/B/C, chỉ nền tối). [XM] Mẫu D không có tệp mô tả riêng ngoài gen_d.py và hai dòng chú thích dưới ba khung.

## A. Màn gồm những gì

A1. Hai kiểu xem trong một màn, nút đổi ở đầu: "Theo môi giới" (mặc định, đúng quyết định 30/10) và "So sánh căn" (gen_d.py:48-55, 57-76, 78-109). Dưới nút là dải đếm "4 môi giới / 5 căn / Tuấn đã gửi" (gen_d.py:SUMMARY). Thanh đầu chỉ có tiêu đề + dòng phụ "4 đề xuất · 5 căn", không nút quay lại tự vẽ (class .top, không có .bk).
A2. Kiểu "Theo môi giới": mỗi môi giới một khối có chữ cái đầu màu nhấn, tên đầy đủ, "N căn · từ Xtr · khớp tốt nhất x/5", ô tròn chọn (hoặc nhãn "Đã gửi liên hệ"). Trong khối: dòng căn 52px ảnh giữ chỗ, tên, khu · m² · "Khớp x/5", giá Space Grotesk, mũi tên ›; căn đắt hơn bản trùng có dải vàng "Có môi giới đang đăng căn này rẻ hơn 500k, có thể thương lượng". Chạm khối đã chọn có viền primary.
A3. Kiểu "So sánh căn": bảng cột = căn (đủ 5 căn, không bước thả tim), cột nhãn ghim trái 76px, mỗi cột 118px, bảng cuộn ngang và dọc trong khung (max-height 470px) (gen_d.py:80, .tbl). Hàng: ảnh+tên căn, ô chọn môi giới (chữ đầu + tên ngắn + ô tích, hoặc "Đã gửi"), Giá/tháng, Khớp, Khu, Diện tích, PN·WC, Cọc, Nội thất, Thú cưng, Trống từ, Thương lượng ("Rẻ hơn 500k" hoặc —). Ô tốt nhất (giá thấp nhất, khớp cao nhất, diện tích lớn nhất) tô màu "còn trống"; hàng khác không tô. Dòng chú giải có câu "Vuốt bảng ngang để xem 2 căn còn lại" (gen_d.py:104).
A4. Thứ tự cột: popup 30/10 nói "theo độ khớp rồi giá thấp". Mẫu D2 đúng (a,c,b,d,e = khớp 5,5,4,4,4 và giá 11, 12,5, 10,5, 12, 12). Mẫu D1 SAI: thứ tự khối cứng ['L','M','T','H'] (gen_d.py:59), trong khi Tuấn có khớp tốt nhất 5/5 và đứng sau Mai (4/5). Theo design.md "độ khớp tốt nhất rồi giá thấp nhất" phải là Linh, Tuấn, Mai, Hùng. [XM] lỗi của mẫu, không phải của quyết định.
A5. Căn hết hạn / đã thuê: popup 29/10 không nói; design.md nói "đề xuất hết hạn xuống cuối, mờ" (cho mẫu A, chưa vẽ ở D). [THIẾU] Mẫu D không vẽ căn đã thuê hay đã gỡ.
A6. Chạm một căn (từ D1 hoặc D2) mở tờ dưới D3: ảnh 72px, tên, khu · m² · PN/WC · khớp, giá + cọc, dòng môi giới "đã chọn, liên hệ mở sau khi gửi", dải thương lượng, nút đặc "Xem chi tiết căn", nút viền "Bỏ chọn Linh Trần". Nút đáy ẩn khi tờ mở. "Xem chi tiết căn" mở trang chi tiết A5 (design.md: bộ ảnh, giá+cọc, chi phí, tiện ích, ô bản đồ, nhãn giá bên kia) — mẫu D KHÔNG vẽ lại A5, chỉ trỏ tới A5 của mẫu A (ảnh A-theo-moi-gioi). BackButton Telegram về đúng kiểu xem.
A7. Nút đáy duy nhất (D): "Liên hệ N môi giới đã chọn", ẩn khi N=0 (design.md "Quyết định 29/10" mục 1). Mẫu D chỉ vẽ trạng thái N=2. Tờ xác nhận "Xác nhận gửi liên hệ" (liệt kê ai nhận số, luật 12) được mô tả trong design.md A4 nhưng mẫu D KHÔNG có khung này.
A8. Trạng thái. CLAUDE.md B13 đòi bốn trạng thái (đang tải, rỗng, lỗi mạng, hết phiên 401). Mẫu D không có khung nào; states.html là của A/B/C: S1 đang tải, S2 rỗng, S3 lỗi mạng, S4 hết phiên 401, S5 đã chọn, S6 có đề xuất hết hạn — chỉ nền tối, chưa có bản cho D. Còn thiếu hẳn (không mẫu nào): yêu cầu đã đóng / hết hạn khi khách mở lại, chỉ 1 môi giới đề xuất, căn bị gỡ / đã thuê sau khi đề xuất, đề xuất mới đến khi đang xem, đã liên hệ hết mọi môi giới.
A9. Số chạm (đếm trên mẫu): mở màn từ bot = 1 chạm (chưa có nút, xem D). Trong màn: đổi kiểu xem 1; xem chi tiết một căn = chạm dòng + "Xem chi tiết căn" = 2 (3 tính cả mở màn); liên hệ = tích môi giới + nút đáy + "Xác nhận gửi" trong tờ = 3 (4 tính cả mở màn). CLAUDE.md A.3 đòi mọi hành động thường dùng ≤ 2 chạm từ trang chính. Phía khách không có "trang chính" kiểu môi giới nên điểm xuất phát hợp lý là chính màn này, khi đó liên hệ = 3 chạm vượt. Bước xác nhận bắt buộc (luật 12, chọn môi giới là khó hoàn tác) nên đây là điểm cần chủ dự án chấp nhận làm ngoại lệ hoặc gộp tích + nút (xem F.5).

## B. Bảng dữ liệu: thông tin trên mẫu -> nguồn trong code

Tất cả đề xuất lưu ở bảng match_responses (db/core.py:207-219): một dòng mỗi (yêu cầu, môi giới), listing_ids (JSON, tối đa 5, db/match.py:840), match_scores (JSON {mã căn: điểm 0-100} lưu lúc nộp), struck_listing_ids (căn bị gạch sau khi khách sửa yêu cầu, db/match.py:466), responder_username. Yêu cầu khách -> match_request qua renter_requests.match_request_ids (db/renter.py:40), thường chỉ một id (renter_rules.py:_match_state dùng ids[0]). "Đã đề xuất" = có dòng listing_ids != '[]' (renter_rules.py:_match_state); KHÔNG đọc từ status 'proposed' vì đó chỉ là "đã nối" (spec-cb2 mục 2.2).

| Thông tin trên mẫu | Có ở đâu | Thiếu gì |
|---|---|---|
| Danh sách môi giới đã đề xuất + căn | match_responses.listing_ids, trừ struck_listing_ids; đọc căn live bằng db.get_listing | Chưa có hàm "đọc đề xuất cho khách" nào. Phải lọc căn đã rented/deleted/draft (webapp/share.py:render_share_page đã có luật: chỉ submitted/uncertain/rented). Chưa quyết căn đã thuê hiện hay ẩn |
| Giá | tg_listings.parsed.price_vnd (một số, luôn VND, db/money.py + schema.py:10); webapp/share.py:_price_parts | Không có trường tiền tệ hay "giá đã gồm phí" |
| Cọc, diện tích, PN/WC, khu, nội thất, thú cưng, ngày trống | parsed: deposit_months, area_m2, bedrooms, bathrooms, district/ward, furnishing, pet_policy, available_from; webapp/share.py:_facts (217-283) đã đổi sẵn thành chữ và LỌC riêng tư (không đọc street, alley_info; khách chỉ thấy toà + quận, đúng quyết định "ẩn tới khi chọn") | _facts nằm trong webapp/share.py gắn trang /s/ theo token và HTML; cần tách phần dữ liệu để dùng chung, không sao chép |
| Ảnh | list_entries/web_url trong _facts, đường /media/ công khai; thumb qua photos.thumb_url | Không thiếu |
| Tên + chữ đầu môi giới | brokers.display_name (db/core.py:18); db.get_broker | Quyết định đã cho hiện tên + chữ đầu. Phải chặn rò: phone, zalo, username (match_responses.responder_username cũng không được trả) |
| Màu chữ đầu | mẫu dùng 4 màu nhấn theo thứ tự | Chưa có quy tắc gán màu ổn định theo môi giới (đề xuất: băm mã môi giới vào bộ 6 màu nhấn) |
| "Độ khớp x/5" | Hàm điểm dùng chung: db/matching.py:446 score() = min(100, raw_score) (raw_score 395-443: PN 40, giá 30, khu 20, >=3 ảnh 10, rồi x1,2 nếu hồ sơ >=80% đầy đủ hoặc x0,9 nếu <50%, rồi x hệ số độ tươi). Cùng hàm cho bot (responder_candidates) và web (webapp/api.py:1417-1420 lưu đúng điểm đã hiện). feat_match.py:72 score_match là mã chết (không ai gọi), công thức khác | Chưa có phép đổi 0-100 sang x/5 ở đâu cả (grep "/5" chỉ có trong mẫu). Điểm hiện tại trộn "hợp nhu cầu" với "chất lượng tin" (hồ sơ đầy đủ, độ tươi, ảnh) và bị cắt ở 100 nên nhiều căn cùng 5/5 (mẫu có 2/5 căn). Điểm lưu lúc nộp, không tính lại khi khách sửa yêu cầu: sau sửa dùng match_scores cũ là sai; phải tính lại bằng matching.score(căn, request_criteria(request)) (db/match.py:12 đọc đúng tiêu chí hiện hành). Phép đổi này chưa ai đo trên dữ liệu thật |
| Dải "Có môi giới đang đăng rẻ hơn 500k" | KHÔNG có | Xem B-trùng dưới |
| Thương lượng (hàng cuối bảng) | như trên | như trên |
| "Đã gửi liên hệ" | KHÔNG có bảng/cột lưu "khách đã liên hệ môi giới nào". Chỉ có renter_requests.chosen_broker_id (MỘT số, db/renter.py:42) và status 'chosen' | Quyết định là chọn KHÔNG GIỚI HẠN môi giới, nên cần bảng mới (yêu cầu, môi giới, thời điểm) |
| Dải đếm "4 môi giới / 5 căn" | tính được từ match_responses | trivial |
| "Số môi giới khách muốn nhận" | renter_requests.parsed_fields.max_brokers (3/5/10) | không cần cho màn này |

### Căn trùng: hiện biết hai căn của hai môi giới là một căn không?
- [XM] KHÔNG có hàm nào so căn của HAI môi giới khác nhau. Hàm duy nhất, db/listings.py:961 find_potential_duplicates(broker_id, parsed), chỉ quét căn của CHÍNH môi giới đó (WHERE broker_id = ?, dòng 976), điều kiện: cùng số PN (khi biết cả hai), giá lệch <= 10% (khi biết cả hai), cùng toà HOẶC cùng quận (chỉ cần một trong hai). Nó chỉ dùng để hỏi môi giới "có trùng không", không bao giờ tự gộp. Không dùng diện tích, tầng, số căn.
- [XM] Cột tg_listings.duplicate_of chỉ do môi giới chọn "liên kết" (feat_intake.py:1176/1374, webapp/api.py:746) và market.py:51 dùng để bỏ khỏi thống kê giá; không liên quan chéo môi giới.
- [XM] Tín hiệu có sẵn để làm hàm chéo: buildings.find_building (tên toà chuẩn hoá, buildings.py:76), parsed.unit_number, floor_number, area_m2, bedrooms (schema.py:33-35), và băm ảnh photo_hashes/photo_phashes lưu mỗi căn (db/listings.py:629). Chỉ có một nơi so băm ảnh giữa hai môi giới: db/referral.py:223 check_photo_duplicate (chống gian lận mời bạn, theo cả môi giới, không theo căn).
- Độ chính xác nếu làm: [THIẾU] chưa ai đo. Điểm yếu cấu trúc đọc được từ code: (1) một toà có hàng chục căn cùng mẫu (Monarchy 2PN 68 m2 trong mẫu), nên "toà + PN + diện tích" chưa chứng minh cùng căn; chỉ "toà + số căn" hoặc "toà + tầng + diện tích" mới chắc hơn; (2) số căn (unit_number) và tầng là trường tuỳ chọn, tỉ lệ có điền chưa ai đếm (DB TrueNest chỉ có 14 căn thật, chủ dự án đã nói không dùng DB thử để kết luận); (3) nhà phố/villa không có toà, địa chỉ nằm ở street/alley_info nên khách không được thấy, phải so ở máy chủ; (4) ảnh trùng băm là tín hiệu mạnh nhất nhưng môi giới hay chụp lại hoặc dùng ảnh chủ nhà. [CHƯA] Chưa có bộ căn trùng thật có nhãn để đo. Có nguồn cho việc đó ngoài cây này: nhatot-evidence.db (dedup_clusters, 3.096 căn riêng trên 3.443 bài đang đăng, theo ghi chú memory); chưa đọc, không thuộc phạm vi dò này.
- "Căn nào đắt hơn khi tiền tệ/phí khác nhau": [XM] tiền tệ không phải vấn đề, price_vnd luôn là VND. Phí khác nhau là vấn đề thật: phí quản lý (management_fee), điện nước (electricity_price, water_price) là trường riêng và KHÔNG có cờ "giá thuê đã gồm phí". Hai môi giới cùng căn có thể một người khai 10,5tr đã gồm phí quản lý, người kia 10tr chưa gồm. Chênh "rẻ hơn 500k" chỉ so được price_vnd; nói rõ "giá thuê" là an toàn nhất. Cọc khác nhau (deposit_months) cũng không vào chênh.
- Không lộ tên hay giá môi giới kia: dải chỉ cần ĐÚNG hai thứ: căn này có bản trùng rẻ hơn hay không, và chênh bao nhiêu. [XM] Nhưng về số học: giá bên kia = giá căn này trừ mức chênh, mà giá căn này khách thấy ngay cạnh. Chủ dự án duyệt câu có chênh ngày 30/10 và đã nói "không nêu giá" — thực chất giá bên kia lộ được bằng một phép trừ. Điều phối nên biết điều này; không đổi được nếu vẫn giữ mức chênh chính xác (xem F, mục điều phối tự áp: làm tròn chênh).
- Với mẫu: hàm `cheaper` (gen_d.py:30-33) chỉ hiện câu cho căn đắt hơn; căn rẻ nhất nhóm không hiện gì; làm tròn: dưới 1tr in "NNNk", từ 1tr in "x,xtr" (gen_d.py:35-42). Quy tắc làm tròn thật chưa có (ví dụ chênh 120k, 1,04tr).

### Độ khớp: đã có hàm chưa, chung bot và web chưa
[XM] Có hàm tính 0-100, một chỗ (db/matching.py:446), bot và web cùng dùng (bot qua responder_candidates, web webapp/api.py:407/474/1252/1417). Chưa có phép đổi sang x/5, chưa có mặt hàng "khớp" trong bất kỳ API nào phía khách. Màn so sánh chỉ có web (bot chỉ gửi tin tóm tắt), nên luật "bot = web" chỉ cần: phép đổi nằm trong một hàm thuần chung (ví dụ renter_rules.py), không viết lại trong JS.

## C. Chọn môi giới, hiện liên hệ, ranh giới với CB3

Hiện có:
- [XM] Tầng dữ liệu db/renter.py:288 choose_broker(request_id, broker_id, phone) (đặt status 'chosen', chosen_broker_id, xoá phone rồi set_phone) và set_phone (278). KHÔNG có nơi gọi nào trong code chạy (grep: chỉ tệp test). Không route, không nút bot.
- [XM] choose_broker chỉ nhớ MỘT môi giới và khoá sửa yêu cầu (renter_rules.py:399-407: status 'chosen' -> reason 'chosen'); create_request cũng chặn tạo yêu cầu mới khi còn 'chosen' (db/renter.py:215). Mâu thuẫn với "chọn không giới hạn, chọn thêm sau được". Cần bảng nhiều môi giới + quy ước khi nào status thành 'chosen'.
- [XM] Báo môi giới không được chọn: một nửa đã có. db/match.py:_close_notice_rows (268-316) khi yêu cầu khách đóng hoặc hết hạn gửi tin "Yêu cầu này đã đóng" cho mọi môi giới đã đề xuất, TRỪ một môi giới = chosen_broker_id (dòng 292-294). Tin bằng tiếng Việt, một chuỗi cố định. Hết hạn do khách kích: renter_rules.close_request_for gọi renter_owner.sync_closed. Chưa có: khi khách CHỐT (chọn xong) thì ai gọi đóng; lọc loại trừ nhiều môi giới thay vì một.
- [XM] Cửa sổ nhắc: không có gì cho "mời xem kho sau 2 giờ": grep không có đồng hồ 2 giờ, không có trang kho tổng hợp (webapp/server.py chỉ có /api/health, /s/{token}, texts là route public). Tin gửi khách chủ động: [XM] KHÔNG có gì. renter_message_queue có hàng nhưng bộ tiêu thụ duy nhất (db/renter_scan.py:393) chỉ đánh dấu xong loại renter_request_created, không gửi gì cho khách. propose_submitted (webapp/api.py:1470) tới feat_match.py:887 rồi _notify_new_response; với chủ ảo thì bỏ (feat_match.py:627 owner_delivery). Vậy khách hiện không biết có đề xuất.
- Thu số điện thoại: [XM] chưa có mã. design.md/quyết định C8: nút chia sẻ số Telegram + gõ tay + kênh khác. Nút chia sẻ số (request_contact) là bàn phím của chat bot, không phải mini app; mini app chỉ có Telegram.WebApp.requestContact (cần 6.9+). [CHƯA] chưa thử máy thật.

Đề xuất ranh giới (điều phối tự áp được nếu đồng ý; xem F.1 là câu hỏi quyết nếu muốn khác):
- Thuộc LƯỢT MÀN SO SÁNH: đọc đề xuất (API chỉ đọc), hai kiểu xem, tờ tóm tắt + trang chi tiết căn, trạng thái, nhãn rẻ hơn, nút đưa người dùng vào màn (nút "So sánh đề xuất" cạnh Sửa ở /my, /start, tin vừa lưu — cùng chỗ feat_renter.py:118/127 đang đặt nút Sửa), chọn môi giới trong màn + tờ xác nhận. Sau "Xác nhận" màn gọi một endpoint ghi ý định liên hệ (bảng mới: yêu cầu, môi giới, thời điểm, trạng thái "chờ số điện thoại"), KHÔNG mở liên hệ, KHÔNG báo ai.
- Thuộc CB3: bot hỏi số điện thoại (nút chia sẻ + gõ tay + Zalo/WhatsApp), mở liên hệ cho môi giới (đổi _reveal_contacts chặn id âm ở feat_match.py), tin tới môi giới được chọn, báo môi giới không được chọn khi yêu cầu đóng/hết hạn (sửa bộ lọc một -> nhiều môi giới), tin tóm tắt "Có N đề xuất" (gửi rồi sửa tin cũ — cần bộ gửi phía khách, hiện chưa có), nhắc khách, báo trễ, mời xem kho sau 2 giờ (+ chính trang kho, thuộc CB4/web công khai), khoá sửa sau khi đã liên hệ, khách chọn thêm môi giới sau đó, đề xuất đến muộn sau khi đã chọn.

## D. Mẫu lệch quy tắc giao diện và lệch quyết định

Lệch CLAUDE.md:
1. Màu hex: mock.css:32 `.av{color:#fff}` và dòng 34 (cùng bộ). Mẫu D (html, gen_d.py) không có hex. Trang thật phải dùng token (chữ trên avatar: --c-on-primary hoặc token tương đương). Cổng kiểm A.1 sẽ đỏ nếu chép mock.css.
2. Nút đáy `.bot` (mock.css:24): đệm đáy cứng 14px, không dùng --tg-safe-area-inset-bottom + --tg-content-safe-area-inset-bottom, không theo viewportStableHeight, không phông Be Vietnam Pro rõ ràng, không ẩn khi ô nhập focus (màn này không có ô nhập nhưng tờ xác nhận có thể). Đã có sẵn thanh .actionbar thật dùng ở trang request (spec-reqedit mục 11): dùng lại, không chép mock.
3. Nút đáy "ẩn khi tờ mở" và trong tờ có hai nút (đặc + viền): CLAUDE.md cho tối đa 2 nút (chính + phụ) — đạt; nhưng D3 là tờ "xem căn", nút chính là "Xem chi tiết căn" (đi trang khác) trong khi hành động chính của màn là "Liên hệ". Hai hành động chính cạnh tranh trong một màn: cần chủ dự án xác nhận (design.md A4 đã nói "Xác nhận gửi liên hệ" nằm trong tờ khác, mẫu D không vẽ).
4. Số chạm: liên hệ = 3 chạm trong màn (xem A9).
5. Bảng cuộn ngang trong WebView: CLAUDE.md mục C ghi "cử chỉ vuốt cạnh để quay lại" chưa thử máy thật. design.md A6 từng chọn "không cuộn ngang" chính vì lý do này (tối đa 3 cột); popup 30/10 chọn "so trực tiếp mọi căn" nên D2 cuộn ngang 5 cột. Bảng có cột nhãn ghim trái; chạm vào mép trái bảng gần vùng vuốt cạnh iOS. [CHƯA] cần thử iPhone thật.
6. Bốn trạng thái: D không có (A8). Vùng an toàn, thanh đầu do Telegram vẽ (mẫu tự vẽ .top để giả lập, hợp lệ), không tab dưới/FAB: đạt. Không thấy user-select:none toàn trang.
7. Mọi chữ trong mẫu là tiếng Việt viết cứng; trang thật phải lấy từ máy chủ 5 ngôn ngữ (spec-reqedit mục 11: tệp JS không được chứa chữ có dấu tiếng Việt).
8. Ảnh căn là ô giữ chỗ (.ph); trang thật dùng /media/ thumb; chưa có ảnh 390px khung đầu với ảnh thật.
9. Chữ trên mẫu dùng "Tuấn đã gửi" ở dải đếm vừa là nhãn vừa là trạng thái; chưa có text cho "Đã gửi liên hệ" ở bảng bằng 5 ngôn ngữ.

Lệch giữa mẫu và quyết định:
- Thứ tự khối D1 sai (A4).
- design.md còn câu "Căn trùng ... nêu giá bên kia"/"Cũng có ở <tên>: <giá>" và "Chọn môi giới KHÔNG báo ai khác" — bị popup 30/10 thay bằng câu không tên, không giá, có chênh. gen_d.py đã cập nhật nhưng design.md chưa; ai viết đặc tả phải lấy gen_d.py + memory, không lấy design.md.
- Mẫu hiển thị mọi căn một lần ở cả hai kiểu; quyết định 30/10 "bỏ thả tim" đã áp dụng (không có tim). Đúng.
- design.md giả định (4) khớp dạng x/5, (7) tên + chữ đầu hiện: popup 29/10 lần 4 đã chốt (7); (4) chưa được chủ dự án nói rõ nhưng mẫu D đã được duyệt có x/5.
- Mẫu không có "Bỏ chọn" sau khi đã gửi: nhãn "Đã gửi liên hệ" thay ô chọn, đúng giả định (3) của design.md, chưa phải quyết định chính thức nhưng không mâu thuẫn.

## E. API, xác thực, tệp

Đã có để dùng lại (đã xác minh, REQEDIT xong ở aa758db):
- Hai token: webapp/server.py: RENTER_BOT_TOKEN đọc lúc yêu cầu; route có role="renter" (Route(...,role="renter") ở server.py:293-299); _auth(role="renter") (server.py:582-589) kiểm initData ký bằng RENTER_BOT_TOKEN, 503 {"error":"renter_auth_not_configured"} khi thiếu hoặc trùng BOT_TOKEN, không note_bot_use, không chế độ demo.
- Chữ công khai: GET /api/renter/texts/{feature} (server.py:293). [XM] Điều bất ngờ: tham số tên "feature" thực ra là MÃ NGÔN NGỮ (renter_text.public_miniapp_texts(lang), renter_text.py:323; api2.js:285-288 truyền userLanguage) và trả cố định 6 khoá PUBLIC_MINIAPP_TEXT_KINDS (edit_loading, edit_error_network, edit_session_expired, edit_empty, edit_retry, edit_title). Không có khái niệm "chữ theo tính năng". Màn so sánh cần: hoặc thêm khoá so sánh vào danh sách công khai (đổi hàm một chỗ, giữ tương thích), hoặc đổi nghĩa đường dẫn. Ngôn ngữ ngoài 5 ngôn ngữ rơi về en. Lưu ý hai nguồn ngôn ngữ: công khai dùng ngôn ngữ Telegram của khách, còn các chữ sau xác thực dùng renter_requests.language (renter_rules.edit_page, edit: language = row.language); hai giá trị có thể khác nhau, màn phải chọn một (nên: đã xác thực thì dùng ngôn ngữ của yêu cầu; công khai chỉ cho tới lúc có dữ liệu — đúng như trang request đang làm).
- Quyền sở hữu: [XM] renter_rules.owned_request(tg_id, request_id) (renter_rules.py:437) trả None khi không phải của khách, API trả 404 not_found cùng mã cho "không tồn tại" và "không phải của bạn" (api_renter.py).
- Boot app: router.js:285 gọi TrueNestAPI.profile() (tuyến môi giới) khi mở; với initData của bot khách trả 401 và bị .catch(function(){}) nuốt, không có bộ xử lý 401 toàn cục (api2.js) -> không phá trang. [XM]
- startapp: router.js:363 đã có r_<12 hex> -> /request/rr:<12 hex>. Đã dùng: h dboard settings l c v d s x p t new_l new_c new_v và tiền tố l_ c_ x_ r_. Chưa dùng chữ đứng đầu hợp lý cho màn so sánh: đề xuất o_<12 hex> ("offers") -> /offers/rr:<12 hex> (chỉ chữ thường, số, gạch dưới, đúng B.16). Nút mở từ bot dùng WebAppInfo(url=webapp_url("/offers/"+id)) (cách feat_renter.py:118/127 đang làm); initData lúc đó do bot khách ký. startapp trực tiếp chỉ chạy nếu bot khách có Mini App chính cấu hình trong BotFather [CHƯA] — kênh đang dùng thật là nút web_app.

Cần thêm (đề xuất):
- GET /api/renter/offers/{request} (role renter, tham số `request` đã nằm trong UNOWNED_PARAMS, domain kiểm chủ) -> {request:{id,language,status,days_left,editable?}, view:{...}, brokers:[{key,name,initial,color,listings:[ids],contacted:bool,best_fit}], listings:[{id,broker_key,title,photo_thumb,price_vnd,price_text,deposit,area,bedrooms,bathrooms,district,furnishing,pet,available,fit(1-5),cheaper_by_vnd|null}], texts:{...}} — KHÔNG có phone/zalo/username/telegram id/địa chỉ phố; khoá môi giới là mã ngẫu nhiên theo yêu cầu, không phải broker_id.
- GET /api/renter/offers/{request}/home/{offer} cho chi tiết một căn. CẢNH BÁO [XM]: tên tham số phải KHÔNG là {listing} hay {client} v.v. vì server.py:182-195 _ownership_ok áp lên MỌI route có xác thực kể cả role renter, và kiểm "listing" theo bảng chủ môi giới -> khách sẽ nhận 404. Cũng không đặt khoá body tên listing_id/listing_ids/client_id (OWNED_BODY_KEYS, server.py:165-173) trong POST. Phải thêm kind mới vào UNOWNED_PARAMS (server.py:163) và giữ test ma trận quyền sở hữu xanh.
- POST /api/renter/offers/{request}/contact body {"broker_keys":[...]} -> ghi ý định liên hệ (theo C). Trả 409 khi yêu cầu đóng/hết hạn, 404 khi mã môi giới lạ. Idempotent theo cặp (yêu cầu, môi giới).
- Chữ: thêm khoá (ước tính 45-60 khoá x 5 ngôn ngữ: tiêu đề, hai nút đổi kiểu, nhãn hàng bảng, nhãn trạng thái, bốn trạng thái, tờ xác nhận, câu thương lượng có slot {gap}, tên đơn vị tr/k theo từng ngôn ngữ — renter_text.money đã có định dạng 5 ngôn ngữ, renter_text.py:331). Chữ bắt buộc có đủ 5 ngôn ngữ vi/en/ru/zh/ko theo kiểu test "tồn tại, khác nhau >= 3 ngôn ngữ, không còn slot trống" của REQEDIT. Câu thương lượng + mức chênh dùng money(); ru/zh/ko cần dịch ngược mù ở cổng như CB1 (memory 30/10).
- Tệp dự kiến: tạo mới renter_offers.py (hàm thuần: dựng đề xuất cho khách, x/5, nhóm trùng, làm tròn chênh; không import telegram/webapp), webapp/api_renter.py (thêm 3 hàm adapter mỏng), webapp/server.py (3 route + UNOWNED_PARAMS + khoá chữ công khai), renter_text.py (khoá mới), webapp/static/v2: pages-offers.js (mới), api2.js (thêm 3 hàm API.renterOffers..., chỉ nơi biết URL), router.js (một dòng cho o_), index.html (một thẻ script), app2.css (kiểu bảng nếu cần, chỉ token), db/renter.py (bảng liên hệ mới + migrate additive), feat_renter.py (nút "So sánh đề xuất" ở /my, /start, tin vừa lưu), tests/acceptance mới. Có thể cần db/match.py (một hàm đọc đề xuất theo yêu cầu).
- Đụng tệp bot môi giới: [XM] không bắt buộc. bot.py, feat_match.py, feat_intake.py không cần sửa cho phần chỉ đọc; db/match.py chỉ thêm hàm đọc (additive). Nếu tách logic nhóm trùng cần đọc tg_listings của MỌI môi giới: thêm hàm đọc ở db/listings.py (additive, không đổi find_potential_duplicates). CB3 mới đụng feat_match.py (_reveal_contacts) và db/match.py (_close_notice_rows). Lane môi giới đang sửa tệp nào cần hỏi điều phối trước khi giao (R25).

## F. Quyết định còn thiếu

Hỏi chủ dự án (thực sự chưa có trong tệp quyết định, ảnh hưởng code hoặc test):

F.1. Gửi liên hệ làm ở đâu? Hiện màn so sánh có nút "Liên hệ N môi giới đã chọn" nhưng việc xin số điện thoại, mở số cho môi giới, báo họ nằm ở lượt sau (CB3). Nút ấy khi bấm nên làm gì ở bản đầu?
  A. Ghi "khách muốn liên hệ các môi giới này" rồi bot nhắn riêng khách xin số ngay (nút chia sẻ số Telegram). Môi giới chưa nhận gì tới CB3. Khách thấy luồng liền mạch nhưng "Đã gửi liên hệ" tạm có nghĩa là "đã ghi nhận".
  B. Nút đáy chưa hoạt động ở bản đầu: màn chỉ xem và so sánh, liên hệ thêm ở CB3. Gọn nhưng khách thử bản đầu không đi tiếp được.
  C. Làm luôn xin số + mở liên hệ trong lượt màn so sánh (gộp CB3 vào, lượt dài gấp đôi).
  Đề xuất: A. Lý do: tách đúng ranh giới dữ liệu (không bao giờ mở số trước khi có số điện thoại của khách), thử được đường đi đầy đủ của khách, và CB3 chỉ thêm phần môi giới nhận.

F.2. Thế nào là "cùng một căn" khi xét căn trùng? Câu "có môi giới đang đăng rẻ hơn 500k" sai thì khách nghi ngờ cả hệ thống, bỏ sót thì mất ý nghĩa. Máy không có số căn chắc chắn ở nhiều tin.
  A. Chỉ khi cùng toà và cùng số căn (ví dụ A1502). Rất ít nhầm, nhưng ít khi có số căn nên gần như không bao giờ hiện.
  B. Cùng toà, cùng số phòng ngủ, diện tích lệch không quá 3%, và nếu cả hai có tầng thì cùng tầng (nếu có số căn thì phải trùng). Có thể nhầm hai căn cùng mẫu trong một toà.
  C. Như B và thêm bắt buộc ảnh giống nhau. Chắc hơn nhưng bỏ sót khi hai môi giới chụp ảnh khác nhau.
  D. Chỉ gắn nhãn bên môi giới (hiện trong màn) chứ chưa nói với khách tới khi đo được độ chính xác.
  Đề xuất: B kèm cổng đo trước khi bật cho khách thật (chạy thử trên căn trùng có nhãn, ngưỡng đặt trước, ví dụ nhầm không quá 5%), nhà phố/villa không xét ở bản đầu vì không có toà. Lý do: A gần như vô hiệu, C phụ thuộc cách chụp ảnh; cổng đo giữ ý chủ dự án "có gate đầy đủ".

F.3. Điểm "khớp x/5" hiện lấy từ điểm nội bộ của môi giới (đã cộng thưởng cho tin đầy đủ, mới, nhiều ảnh) nên nhiều căn đều 5/5, và khách hiểu "khớp" là hợp nhu cầu của mình. Dùng điểm nào?
  A. Dùng điểm hiện có, đổi sang 1-5 (>= 90 là 5, 75 là 4, 60 là 3, 40 là 2, dưới đó 1). Dễ, đồng nhất với môi giới, nhưng pha chất lượng tin.
  B. Chỉ tính phần hợp nhu cầu (số phòng, giá, khu) thành một hàm mới dùng riêng cho khách; không đổi điểm của môi giới. Công bằng với khách hơn, thêm một hàm và test.
  C. Bỏ x/5, chỉ nhãn chữ "Hợp ngân sách / Hợp khu / Hợp số phòng" từng ô.
  Đề xuất: B. Lý do: câu hỏi của khách là "căn nào hợp mình", chất lượng tin là chuyện của môi giới; hàm riêng không chạm bot môi giới nên không ảnh hưởng gì đang chạy.

F.4. Căn đã được thuê hoặc môi giới gỡ sau khi đã đề xuất: hiện hay ẩn?
  A. Ẩn hẳn, ghi "1 căn không còn". B. Hiện mờ ở cuối khối với nhãn "đã cho thuê" (như trang /s/ hiện nay). C. Ẩn, và nếu cả đề xuất của môi giới hết căn thì ẩn cả khối.
  Đề xuất: B hay C đều ổn; chọn B vì /s/ đã làm vậy và khách không nghĩ môi giới "biến mất". (Nếu chủ dự án không có ý kiến, điều phối áp B.)

F.5. Bước xác nhận gửi liên hệ làm tổng 3 chạm (tích môi giới, nút "Liên hệ", "Xác nhận gửi") trong khi quy tắc giao diện là không quá 2 chạm cho việc thường dùng.
  A. Giữ 3 chạm vì đây là việc khó đảo ngược (môi giới nhận số). B. Gộp: bấm nút đáy hiện tờ xác nhận, còn việc tích môi giới thực hiện ngay tại dòng môi giới trên màn (vẫn là 3). C. Bỏ tờ xác nhận, nút đáy gửi luôn và có nút "Hoàn tác trong 10 giây".
  Đề xuất: A, ghi ngoại lệ vào bản đồ trang. Lý do: luật 12 (không hoàn tác được thì hỏi lại) rõ hơn luật số chạm, và "hoàn tác" không thể thu hồi số điện thoại đã gửi.

Điều phối tự áp (có đáp án mặc định hiển nhiên, không đưa vào popup):
- Đã thuê/đã gỡ: nếu chủ dự án không trả lời F.4 thì áp B.
- Căn bị gạch sau khi khách sửa yêu cầu (struck_listing_ids): ẩn khỏi màn, không báo thêm (môi giới đã được báo ở sync_holder, db/match.py:464-466).
- Chọn lại / rút số (design.md Q2): không có rút; "Bỏ chọn" chỉ có trước khi xác nhận; sau xác nhận ô thành "Đã gửi liên hệ" và không đổi lại (số đã đến tay môi giới). Chọn thêm môi giới khác sau vẫn được (đã quyết 29/10).
- Đề xuất đến sau khi khách đã chọn: vẫn hiện, khối mới, chọn thêm được. Đề xuất không có hạn dùng riêng: sống tới khi yêu cầu đóng hoặc hết 7 ngày (60 phút chỉ là giữ suất của môi giới).
- Làm tròn mức chênh: hiện "rẻ hơn" chỉ khi chênh >= 100k, làm tròn XUỐNG tới 100k ("500k", "1,2tr"); dưới 100k không nói gì, vì chênh nhỏ không đáng thương lượng và làm tròn lên sẽ nói quá. Chênh chỉ tính trên giá thuê đã khai (price_vnd), câu nói rõ "giá thuê"; không so phí quản lý/điện nước/cọc.
- Chỉ một môi giới đề xuất: vẫn hiện hai kiểu xem; kiểu so sánh có tối đa 5 cột của môi giới đó.
- Yêu cầu đã đóng/hết hạn khi khách mở: màn đọc chỉ-xem, không có nút liên hệ, ghi câu trạng thái (khoá giống edit_locked_*). Chưa có đề xuất: trạng thái rỗng có câu "chưa có đề xuất, bot sẽ báo" (không mời xem kho; việc đó CB3).
- Màu chữ đầu môi giới: băm mã môi giới vào bộ 6 màu nhấn, ổn định theo yêu cầu.
- Tờ tóm tắt có "Xem chi tiết căn": dựng route chi tiết riêng cho khách (dựa dữ liệu _facts đã lọc riêng tư), KHÔNG tái dùng trang /s/ nguyên trạng, vì /s/ gắn token của MỘT môi giới và in thanh liên hệ môi giới (webapp/share.py:render_share_page, _contact_bar) — sẽ lộ số trước khi chọn, trái quyết định "ẩn liên hệ tới khi chọn". Tái dùng được: _facts và định dạng.
- Hai ngôn ngữ trong cùng một màn: chữ máy chủ theo ngôn ngữ của yêu cầu sau khi xác thực; mô tả căn do môi giới viết (tiếng Việt) giữ nguyên tiếng Việt ở bản đầu, chỉ hiện các trường có cấu trúc trong màn so sánh; mô tả dịch AI là việc của đa ngôn ngữ (memory 19/10).

## Việc cần đo/thử trước khi báo xong (chưa ai kiểm)
1. Đo độ chính xác nhóm căn trùng trên dữ liệu có nhãn (bộ cụm trùng của dữ liệu Nhà Tốt) trước khi bật câu thương lượng cho khách thật; đo tỉ lệ tin có unit_number/floor_number.
2. Phân bố khớp x/5 trên 14 căn thật (không phải để kết luận hành vi, chỉ để xem có toàn 5/5 không).
3. Bảng cuộn ngang trong WebView iOS/Android với vuốt cạnh quay lại; nút đáy với tờ dưới và bàn phím (chụp 390px theo cổng CLAUDE.md); mở bằng nút web_app của bot khách trên máy thật để xác nhận initData ký bằng token bot khách.
4. Mẫu cần sửa trước khi làm làm cổng ảnh: thứ tự khối D1, khung D cho bốn trạng thái + đã đóng + hết căn + chỉ một môi giới + tờ xác nhận + trang chi tiết A5 bản D, hex #fff, đệm đáy safe-area.
