# Đối chiếu danh sách việc luồng môi giới — main f05f05c, 09/11/2026 (chỉ đọc)

Nguồn: project-todo-archive.md (mục "LUỒNG MÔI GIỚI — CÒN LẠI", danh sách 47, dòng 195/196/247/469/481/491), project-todo-khanh.md hiện hành.
Bỏ qua: luồng khách thuê (bot khách, /s/, renter_*, mục 17, 23-26, 37-38), tên miền K2 và sao lưu K3 (chờ Khanh), dữ liệu thật cần máy thật.
Cách kiểm: Grep/đọc code, `git log --grep`, chạy trực tiếp hàm parser trên chuỗi mẫu (python -I, DB tạm ngoài repo). KHÔNG chạy pytest (bị chặn), nên mọi mục "XONG" đều dựa vào code + commit, chưa chạy lại test.

Nhãn: XONG / CÒN MỞ / ĐÃ BỎ-THAY / KHÔNG RÕ

| # | Mục | Nhãn | Bằng chứng |
|---|---|---|---|
| 1 | B1 LISTNAME (tên căn thống nhất) | XONG | 41d894a |
| 2 | B2 L2 (câu hỏi trường thiếu nêu tên căn + giá) | XONG | cfd1cd1 |
| 3 | B3 L9 ngày dọn tiếng Anh "600 usd" | XONG | 7f5479a; kiểm tay parser: ra ngày dọn vào |
| 4 | B4 S10 thứ tự bộ chọn căn | XONG | 916933d, 52859c8 |
| 5 | B5 R6 | XONG | lỗi ở bộ kiểm sim, 713fc90 |
| 6 | B6a Ô "Khác" không tính điểm | XONG | schema.py:230, 9ecab7e |
| 7 | B6b Điểm nổi bật lặp trường bị nhắc, không tính | XONG | schema.py:183-190,223-227 (highlight_repeats_field), 9ecab7e |
| 8 | B6c Gộp điểm quận+phường một mục | XONG | schema.py:20 và :72-73 (ward 0 điểm, chung dòng district 9 điểm) |
| 9 | B6d Icon Gym thiếu 2 nét chéo | CÒN MỞ (nhẹ) | webapp/static/v2/ui2.js:104 và webapp/share.py:384 chỉ có 5 nét (thiếu "m3 10 7-7", "m14 21 7-7" của bộ Lucide cũ). Chưa nhìn bằng mắt, suy từ đường vẽ |
| 10 | B7 AUD1 mức vừa: bot/web đọc trường khác nhau | XONG | f350a6f (29/10) |
| 11 | B7 phần changed_by là chữ | CÒN MỞ (nhẹ, hoãn có chủ ý) | db/core.py:75 `changed_by TEXT`; Khanh 29/10 "để sau đợt thử" |
| 12 | B8 thú cưng + thời hạn tiếng Anh; bấm lưu 2 lần | XONG | 7f5479a; write_core.py:64-68 trả already_submitted |
| 13 | B9 banner sau Tạo lại | XONG | 7f5479a |
| 14 | B10 bộ kiểm sim | XONG | 713fc90 (mã sim vào repo) |
| 15 | X6 tin nhóm sau đóng yêu cầu | XONG | 1e491fd |
| 16 | B11 toạ độ → quận (cả mục 39 "Trần Bạch Đằng") | ĐÃ BỎ-THAY | Khanh popup 29/10, thay bằng "đoán rồi hỏi" GUESSASK 83e38e2 |
| 17 | B12 / mục 10 bản đồ khoanh vùng | ĐÃ BỎ-THAY → XONG | đổi sang Google Static: 6f525b8 (GMAP) + MAPFIX1/2 (d7e897c, c763c1a); OSM bỏ |
| 18 | Dòng 195 STALE6: phiên kiểm tin cũ mất khi restart; Viết lại ở căn cuối | XONG | STALE7 ca8cff1 (lưu DB, bảng stale_review_rounds), STALE8 a4df103; feat_stale.py:467-473 giữ hàng Viết lại |
| 19 | Dòng 196 INTAKEREQ: submit_listing gọi 2 lần → 2 việc chờ | XONG | write_core.py:64-68 chặn khi status=submitted |
| 20 | Dòng 196 MAX_MISSING_QUESTIONS không ai dùng | XONG | feat_intake.py:3855 đọc config.MAX_MISSING_QUESTIONS (3d84d4a) |
| 21 | Dòng 247 / mục 40 studio: "không phải studio" | XONG | kiểm tay parse_listing: ra apartment, 1PN; 03ef898 |
| 22 | Mục 40: "không cần studio" | XONG | kiểm tay: property_type None, bedrooms 2; khách: không ra studio; 03ef898 + 3d84d4a (STUDIO_NEGATION) |
| 23 | Mục 40: "1PN hoặc studio" | XONG (có chủ ý) | tin cho thuê: studio, số phòng ngủ để trống rồi bot hỏi (quyết định vòng 4, tests/acceptance/readerfix/test_rf_gate_r1.py:48-53); khách: giữ cả hai lựa chọn (matchfix_b2_paste test, 03ef898). Lưu ý: parse_query thô vẫn trả studio/0PN, đường lưu khách mới là nơi giữ cả hai |
| 24 | Dòng 469 CLIENTGENDER | XONG | e68eef6 (db/clients.py:23-36 clean_gender) |
| 25 | Dòng 481 AUD1 feat_match gửi nhóm trước khi ghi match_requests | XONG | feat_match.py:438 create_match_request trước :441 send_message, xoá nếu gửi lỗi; 0cb3c63 |
| 26 | Dòng 491 sim 9 ca chưa đạt (L2 L9 S10 X3 X6 C2 V6 V1 R6) | XONG (theo commit) | mỗi ca có commit/sửa bộ kiểm ở các dòng 1-5, 14-15. Chưa thấy chạy lại cả 114 ca sau 29/10: KHÔNG có số mới |
| 27 | Mục 5 AMEN (tổng) | XONG trừ Gym | dòng 6-8 |
| 28 | Mục 6 ô phường trong form khách | XONG | pages-forms.js:642 (clientSections, ô ward) |
| 29 | Mục 13 ngày trống bot/web lệch | XONG | feat_listings.py:1239 dùng normalize_available_from chung (db/listing_rules.py:491) |
| 30 | Mục 15 (xem dòng 19-20) | XONG | như trên |
| 31 | Mục 16 5 test test_remind_viewings hỏng sẵn | KHÔNG RÕ | file đã sửa theo ngày/ý nghĩa (c9143cc, b183050, 57668a7) nhưng không chạy được pytest để xác nhận xanh |
| 32 | Mục 29 nguồn tên phường trước 2024 | XONG (còn sót chữ) | docs/research/danang-wards-sources-2026-10-18.md đã có nguồn chinhphu.vn (NQ 1251, 1659); data/danang_ward_map.json:52,98,152 vẫn ghi source=hoatieu.vn (nhẹ) |
| 33 | Mục 32 cờ "ảnh Facebook xoá được" cho rental-images | XONG | docs/data/r2-legacy-rental-images.md ghi nguồn Facebook, "có thể xóa", cấm hiển thị |
| 34 | Mục 33 dọn worktree/nhánh cũ | CÒN MỞ (nhẹ) | wt1-20 và cổng 8092 đã hết; còn 136 nhánh (codex10..codex19 vẫn còn), 26 worktree (git worktree list); 09/11 đã dọn 54 và sao lưu |
| 35 | Mục 34 tài liệu chưa commit | CÒN MỞ (nhẹ) | docs/design/client-bot-b1-2026-10-19.md, send-share-link-2026-10-21.md, xbroker-v1-spec-2026-10-21.md… vẫn `??`; 409 mục chưa theo dõi (git status) |
| 36 | Mục 35 NORM "dò kĩ thêm trường chuẩn hoá, ghép theo mã chuẩn" | KHÔNG RÕ | normalize.py/listing_codes.py được dùng rộng (bot.py, db/*), nhưng không có danh sách trường cần "dò kĩ"; thiếu đặc tả để so |
| 37 | Mục 36 thiếu quận 36,5% bài | ĐÃ BỎ-THAY | DISTFIX f57c419, GUESSASK 83e38e2, LOCCREATE, AIFIELDS 1cf9ce0; chưa có số đo mới tỉ lệ thiếu quận |
| 38 | Mục 41 ValueError _quantity số ngắt dòng | XONG | 3d84d4a ("_quantity returns None instead of raising") |
| 39 | Mục 42 ba lỗi mã căn: "Khu vực linh hoạt", "water not included", "100k/p" | XONG | kiểm tay: "khu vực linh hoạt" không ra flexible; "water not included" không ghi nước; "nước 100k/p" → 100000 per_person |
| 40 | Mục 43 dán "14.5" thành 145 | XONG | 3d84d4a db/money.parse_price_answer |
| 41 | 16b Hội An không lưu được khách | XONG | e68eef6 (DECIDE25) |
| 42 | 16b "đến 5 triệu" → min=0 | XONG | kiểm tay: max_price 5,000,000 |
| 43 | 16b nhập khách không lấy ngày dọn/thú cưng/thời hạn | XONG | db/client_rules.py:404 read_move_in; 7f5479a (thú cưng, lease en). Kiểm tay parse_query vẫn không trả các trường này, nhưng đường lưu khách đã đọc qua client_request |
| 44 | 16b ghép lệch 141 cặp khách đã đóng | XONG | MATCHFIX A de86d61 |
| 45 | Mục 18-22 chuỗi liên môi giới (một nguồn tiêu chí, sửa nhu cầu, nút Kết nối, trừ lượt thử, đóng yêu cầu) | XONG | e68eef6 (XBFIX X3-X8, bỏ 46+ xfail); feat_match.py:363 nút mresp:connect |
| 46 | Mục 2 shareMessage | ĐÃ BỎ-THAY | thay bằng openTelegramShare trong MULTI (ceefb48) |
| 47 | Mục 1 MULTI, 3 DETAILFIX, 4 AMENCLEAN, 7 REGEN, 8 DESCFROMPOST, 11 MORNING2, 12 BTN6 | XONG | ceefb48; 8e63d62; 9bac7bc; 82cea2b; 0db6ccc; 955dd64; test_btn6_* + 955dd64 |
| 48 | Mục 44 nghỉ dưỡng ngắn ngày / 45 Hội An vào danh mục | ĐÃ BỎ-THAY | 44 không giao (kiểm kê 23/10); Hội An đã vào qua DECIDE25 (e68eef6) |
| 49 | Mục 46 cập nhật bản đồ trang cho MULTI | CÒN MỞ (nhẹ) | docs/design/navigation-2026-10-17.md:20 chỉ trỏ sang multi-send-page-map-r1.md; test xf "item 18" trong tests/acceptance/multi/test_multi_clean_open.py:79 vẫn đánh dấu đỏ |
| 50 | Mục 47 / U3 chụp 390px bốn trạng thái cho 270d77d | KHÔNG RÕ | cổng kiểm theo từng lượt, không thấy bản ghi tổng cho 270d77d |
| 51 | U1 hai căn ảnh data: 342 ký tự; U2 căn mẫu phường "An Hải Bắc" | KHÔNG RÕ | DB trong cây này chỉ 23 căn thử (tg_listings, không có cột ward); DB Prod (TrueNestProd) không mở được để đo |

## Việc mở mà danh sách cũ không ghi rõ (tìm thấy khi đối chiếu)

| # | Mục | Nhãn | Bằng chứng |
|---|---|---|---|
| 52 | HOIAN-AFTER-AB G-HS: "đường Hóa Sơn 7" bị đọc thành xã Hòa Sơn → Hòa Khánh/Liên Chiểu | CÒN MỞ (vừa) | kiểm tay locations.guess_client_area → {'district':'Liên Chiểu','ward':'Hòa Khánh'}; xfail strict tests/acceptance/hoian/test_hoian_after_ab.py:35 |
| 53 | HOIAN-AFTER-AB G-BN: "view biển hoặc Bà Nà Hills" thành khu Hòa Vang | CÒN MỞ (vừa) | kiểm tay → {'district':'Hòa Vang'}; test_hoian_after_ab.py:42 |
| 54 | HOIAN-AFTER-AB G-P: "P. Thanh Khê" không ra phường | CÒN MỞ (nhẹ) | kiểm tay → ward None; test_hoian_after_ab.py:50 |
| 55 | MULTI dọn sau A+B: 8 xfail clean_open (khoá bận không nhả, đường /api/share đặc biệt, ô gợi ý theo danh sách trạng thái, vòng setdefault vi, bản đồ trang, bật/tắt tin cũ) + 6 xfail gate r5 (số nhiều tiếng Nga, tên khách trong tin trả lời, link bản đồ bị nhận làm link chia sẻ, haptic, hàng chọn khách thiếu avatar, câu trang chết là chuỗi cứng) | CÒN MỞ (nhẹ) | tests/acceptance/multi/test_multi_clean_open.py (8 @xf), test_multi_gate_r5.py (6 @xf); vết còn trong code: db/send_message.py:75 setdefault vi |
| 56 | UISTATES: khách chỉ có quận+ngân sách bị gọi "khách chưa có nhu cầu" | CÒN MỞ (nhẹ) | xfail strict tests/acceptance/clientbr_web/test_cbw_gate_r1.py:194 |
| 57 | Todo hiện hành: tin Gửi khách bản tiếng Anh còn tiện ích tiếng Việt | CÒN MỞ (nhẹ, chưa xác minh) | project-todo-khanh "ngoài lề chưa hỏi Khanh"; AMENEN 6e52580 dịch tiện ích nhưng chưa kiểm lại trường hợp này |
| 58 | Todo hiện hành: bật cờ DESC_AI (mô tả AI) | CÒN MỞ (chờ Khanh) | project-todo-khanh; câu hỏi treo "#44 High floor 2 có chặn không" |
| 59 | Todo hiện hành: ô đường trống với "MT An Hải Bắc"; "Ghi chú" chi tiết khách 16px | KHÔNG RÕ | PARSER4 3a86c17 (tên phường không đọc là đường) có thể đã sửa phần đầu; chờ Khanh thử iPhone |

## Đếm theo hàng (59 hàng): XONG 37, CÒN MỞ 12, ĐÃ BỎ-THAY 5, KHÔNG RÕ 5. Một số hàng gộp nhiều mã nhỏ (hàng 47, 45).
