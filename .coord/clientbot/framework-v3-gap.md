# Bản đồ khoảng trống: khung bot sale v3 so với TrueNest (2/11/2026, main 2f82b9b)

Chỉ đọc. Nguồn khung: framework-v3-2026-10-31.md (778 dòng, bị cắt giữa mục 4C). Mục 5-9 và Mục 10 (Ý 1-8) KHÔNG có nguồn: chưa có nguồn, không đối chiếu. Mọi chỗ khung nói "theo Mục 10" (ví dụ tỷ lệ hoa hồng) chưa kiểm được.
Nhãn bằng chứng: "đọc" = đã đọc đặc tả/mã ở tệp:dòng nêu; "chưa kiểm" = không đọc mã đủ để kết luận.
Commit các lượt đã có: CB1 9b3cacb · CB2a aaea554 · CB2b 8802f90 · REQEDIT aa758db · COMPARE dd08164 · CB3 55b422d. Tệp chính: renter_bot.py, feat_renter.py, feat_renter_dispatch.py, feat_renter_outbox.py, renter_notify.py, renter_schedule.py, renter_offers.py, renter_rules.py, renter_text.py, db/renter.py, db/renter_owner.py, db/renter_scan.py, db/send_queue.py, webapp/api_renter.py, webapp/static/v2/pages-offers.js, pages-schedule.js. Đặc tả: .coord/clientbot/spec-cb1/cb2/cb3/compare/reqedit.md.
Lưu ý gốc: "Linh" trong khung = bot môi giới bot.py của TrueNest (bot.py:1, config.py:5). Bot sale của khung = renter_bot.py.

## (a) Bảng từng mục

| Mục | Nhãn | Bằng chứng / phần thiếu | Khung ghi CHƯA CHỐT? |
|---|---|---|---|
| S0 chào + ngôn ngữ | ĐÃ CÓ | feat_renter.py:217 on_start; 5 ngôn ngữ vi/en/ru/zh/ko (spec-cb1 §7-8); CB1 9b3cacb | không |
| S1 intake | CÓ MỘT PHẦN | Có: gõ tự do (đọc bằng AI/luật) + hỏi từng nút, nháp lưu DB bảng renter_drafts (spec-cb1 §7, §10). Thiếu: đường "form Mini App" để TẠO brief (mini app chỉ SỬA brief, REQEDIT aa758db). Khác khung: chỉ hỏi 3 trường ngân sách/phòng/khu, "không bao giờ hỏi" ngày vào, thú cưng (spec-cb1 §3 DECIDED 30/10); khung hỏi 5 câu gồm ngày vào + yêu cầu thêm | không |
| S2 xác nhận + insight | CÓ MỘT PHẦN | Có: thẻ tóm tắt + [OK][Sửa][Huỷ] (rb:ok/edit/no). Thiếu: snapshot trung vị + p25-p75 của ô brief, khối "sao không tự đăng Facebook". market.py:28 get_market_insight đã tính median/p25/p75 nhưng cho trang /s/ theo căn, không cho brief, và không có cửa sổ 30 ngày (grep market.py không thấy days/30) | không |
| S3 matching nền | LỆCH QUYẾT ĐỊNH | Xem (c) nghi ngờ 1 và 3. 5 reserve/1 giờ/xếp hạng/top 3/15 căn không tồn tại; thay bằng D10-D13 spec-cb2 | không |
| S3b gói giá trị lúc chờ | CHƯA CÓ | Không có thẻ "chi phí thật của ô", không cảnh báo khan hiếm. Gần nhất: notice:no_offer lúc 2 giờ (renter_notify.py:91) chỉ kèm nút sửa yêu cầu, không mang số liệu; notice:nudge 24 giờ (renter_notify.py:115). Câu hỏi tuỳ chọn pet/ô tô: không có | không |
| S4 review proposal | LỆCH QUYẾT ĐỊNH | Có: ảnh, giá, "khớp x/5" (renter_offers.py:100-123), shortlist, thứ tự theo độ khớp rồi giá (renter_offers.py:395). Lệch: hiện tên + chữ đầu môi giới (renter_offers.py:205 public_broker_name), khung ẩn danh; căn trùng giữ cả hai, khung gộp một. Thiếu: "rẻ hơn trung vị X%", điểm uy tín môi giới, "giá thấp nhất từng rao" (renter_offers.py:128 cheaper_by_vnd luôn trả None, "extension point") | không |
| S5 release theo booking | LỆCH QUYẾT ĐỊNH | Khớp: contact chỉ mở khi môi giới chốt giờ (renter_schedule.py:270 confirm). Lệch: huỷ hẹn KHÔNG đóng phạm vi, dòng khách của môi giới giữ nguyên (spec-cb3 §13d). Thiếu: tin xác nhận "{Broker} sẽ nhận SĐT, Đồng ý?" cho từng release, bước Đồng ý điều khoản, trang "Ai đã nhận contact của tôi", nút báo lạm dụng/strike. GET schedule có `bookings` kèm broker_phone nhưng đó không phải nhật ký release | không |
| S6 chốt căn đi xem | CÓ MỘT PHẦN | Có: tích từng căn, nút đáy "Đặt lịch xem N căn" mở /v2/schedule (spec-cb3 §5; pages-offers.js). Thiếu: dòng "vị thế giá so trung vị" mỗi căn; nút [Yêu cầu thêm căn] (TrueNest khoá sửa yêu cầu sau khi gửi giờ rảnh, spec-cb3 D4) | không |
| S7 Book a meeting | LỆCH QUYẾT ĐỊNH | Xem (c) nghi ngờ 2. Không có vòng 1 giờ, nhịp 0/30/50, lưới 45 phút, khoá slot khi môi giới khác book; có khung rảnh buổi + giờ lẻ, môi giới chọn một giờ | không |
| S8 pack trước khi xem | CHƯA CÓ | grep renter_text.py/renter_*.py không có scam/checklist. spec-cb3 §2: "Nhắc khách trước buổi xem: chưa có quyết định, không làm" | không |
| S9 debrief | CHƯA CÓ | Phía khách: không có. Phía môi giới có kết quả buổi xem done/no_show (db/viewings.py:15, :252) và hỏi phản hồi (db/remind_viewings.py:31 feedback_viewings), nhưng không gắn listing_id + brief_id của khách | không |
| S9b follow-up sau debrief | CHƯA CÓ | Không có trạng thái từng căn (loại/cân nhắc/đang chốt...) cho khách | CÓ (khung ghi "chờ Khanh chốt") |
| S10 đàm phán + chốt deal | CHƯA CÓ | Phía khách: không có bộ đàm phán, biên bản xác nhận, đối chiếu 2 phía. Phía môi giới có sẵn deal + hoa hồng nhập tay (bot.py:865, 1741; feat_deals.py:76 cmd_commission; config.py:52-53 PLATFORM_FEE_RATE 0.20), không nối với yêu cầu khách. Giá thấp nhất từng rao: cheaper_by_vnd None; add_photo_hash/find_photos_by_hash có (db/listings.py:668, :705) nhưng đường web chưa ghi hash. Chưa kiểm sâu feat_deals | không (nhưng khung mục 4 ghi toàn bộ phần xác nhận/commission chưa chốt) |
| S11 RENTED | CHƯA CÓ | Không lưu hạn hợp đồng từ phía khách thuê | không |
| S12 CANCELLED | CÓ MỘT PHẦN | Có: khách đóng yêu cầu (close_request_for), tự hết hạn 7 ngày (db/renter.py:317 expire_requests), tin hết hạn notice:expired. Thiếu: hỏi giữ wishlist một lần, "follow-up 30 ngày không chốt" | không |
| S13 RENEWAL | CHƯA CÓ | Không thấy trong mã renter. Nhắc hết hợp đồng phía môi giới: chưa kiểm | không |
| 2C Mini App phía khách | CÓ MỘT PHẦN | Có: Brief của tôi (màn sửa yêu cầu, REQEDIT), Proposal (/v2/offers, COMPARE dd08164), Lịch (/v2/schedule, CB3). Màn môi giới /v2/pick tách riêng thay vì một màn Book dùng chung hai vai; vai quyết ở máy chủ theo token (spec-cb3 §7). Thiếu: tab Tổng quan, tab Riêng tư & hồ sơ (log release, hợp đồng) | CÓ ("CHƯA CHỐT") |
| 3 bản đồ insight | CHƯA CÓ | Không điểm nào trong luồng khách thuê nhét insight; market.py chỉ phục vụ /s/ | không |
| 4 follow-up 7/14/30 + commission | CHƯA CÓ | Nhịp 7/14/30, cờ mâu thuẫn, warning 1/2/3, STK + bill + Khanh duyệt: không có cho yêu cầu khách. Hoa hồng 20% nhập tay phía môi giới có (xem S10). Điểm đã phán trong khung (broker báo chốt thì tính, giá theo broker) chưa kiểm có mã tương ứng hay không | CÓ (khung: "CHƯA CHỐT ĐIỂM NÀO", nhiều điểm con đã phán) |
| 4B đảm bảo xác nhận sau release | CHƯA CÓ | Không giảm hoa hồng theo xác nhận khách, không đếm mẫu hình 3 deal, không khoá reserve theo công nợ cho luồng khách | CÓ |
| 4C hồ sơ thuê nhà + review | CHƯA CÓ | Không có. Nguồn bị cắt giữa mục này | CÓ |
| 0.1 hai bot riêng, DB chung | ĐÃ CÓ | renter_bot.py tiến trình/token riêng (CB1 9b3cacb); bot môi giới không nhắn khách (spec-cb3 §4); hàng đợi renter_message_queue + send_queue | không |
| 0.2 không thêm friction | ĐÃ CÓ | Môi giới nộp đề xuất 2 chạm, không thu lịch khi nộp (D10, spec-cb2). Khách phải cho liên hệ lúc gửi giờ rảnh (spec-cb3 D3) | không |
| 0.3 ẩn danh trước release | ĐÃ CÓ | Tin tới môi giới chỉ dựng từ trường đã lưu, không chữ gốc khách; kênh bảng tin che số (spec-cb2 Q3, D4); màn chốt không trả tên/số/chữ gốc (spec-cb3 §7). Xem (c) nghi ngờ 6 về chỗ lệch nhỏ | không |
| 0.4 khách chọn căn, môi giới đi theo căn | ĐÃ CÓ | spec-cb3 D1; CB3 55b422d; renter_shortlist(request, broker, listing) | không |
| 0.5 book = cam kết = điểm release | CÓ MỘT PHẦN | Có: chốt giờ = release (renter_schedule.py:270). Thiếu: "cam kết" không ghi vào độ phản hồi/uy tín; huỷ không đóng release (xem S5) | không |
| 0.6 sau release hai bên tự liên hệ; bot giữ log, nhắc, pack, debrief, commission | CÓ MỘT PHẦN | Có: hai bên tự liên hệ, tạo khách + lịch xem cho môi giới (log); môi giới được nhắc theo đường lịch xem sẵn. Thiếu: nhắc khách (spec-cb3 §2 không làm), pack, debrief, commission luồng khách | không |
| 0.7 người đồng hành, hỏi gì đáp nấy kèm số | CHƯA CÓ | Văn bản tự do trong renter_bot được đọc như yêu cầu thuê (spec-cb1 §7; feat_renter.py:258 on_text); không có hỏi đáp thị trường | không |
| 0.8 số liệu 30 ngày + n + mức bằng chứng | CÓ MỘT PHẦN | market.py có n tối thiểu (MIN_COMPARABLES=5, insufficient_data). Không có cửa sổ 30 ngày, không gắn mức bằng chứng (đo/suy luận/chưa biết) | không |
| 0.9 honour system | CHƯA CÓ | Không có điều khoản đồng ý trước release nào | CÓ (cơ chế thuộc 4B) |
| 0.10 5 ngôn ngữ | ĐÃ CÓ | vi/en/ru/zh/ko đủ, tin dựng theo language của yêu cầu (spec-cb1 §8, spec-cb3 §4). Mẫu "EN trước": chưa kiểm | không |
| 0.11 lối thoát | ĐÃ CÓ | /cancel, /my + nút đóng, rb:no (feat_renter.py:421-423). Tên lệnh /timnha không có: chỉ khác tên | không |
| 0.12 hệ thống gánh phức tạp | CÓ MỘT PHẦN | (a) môi giới dán bài, bot bóc tách, xác nhận/sửa: có (INTAKE2 cec17f3, BF2 d117cb5). (b)(c) hỏi gộp, một câu lý do: có từng phần (BF2 hỏi lại thay vì đổi), chưa kiểm toàn bộ. (d) Linh gợi ý 2-3 slot trong chat: không, môi giới chọn trong /v2/pick. Ba chỉ số đo broker thật: chưa kiểm | không |

## (b) Đếm theo nhãn (tổng 33 mục = 16 stage + 2C + 3 + 4 + 4B + 4C + 12 nguyên tắc)

| Nhãn | Số | Mục |
|---|---|---|
| ĐÃ CÓ | 7 | S0, 0.1, 0.2, 0.3, 0.4, 0.10, 0.11 |
| CÓ MỘT PHẦN | 9 | S1, S2, S6, S12, 2C, 0.5, 0.6, 0.8, 0.12 |
| LỆCH QUYẾT ĐỊNH | 4 | S3, S4, S5, S7 |
| CHƯA CÓ | 13 | S3b, S8, S9, S9b, S10, S11, S13, 3, 4, 4B, 4C, 0.7, 0.9 |
| Cộng | 33 | 7 + 9 + 4 + 13 = 33, khớp |

Khung tự ghi CHƯA CHỐT: 4, 4B, 4C, S9b, 2C (5 mục) + 0.9 (cơ chế nằm ở 4B). Chưa kiểm sâu (ghi rõ): cửa sổ 30 ngày của market.py (chỉ grep), feat_deals.py, nhắc hết hợp đồng phía môi giới, ba chỉ số 0.12, mẫu EN-trước.

## (c) Sáu nghi ngờ

1. S3 - ĐÚNG, kèm sắc thái.
   - Khung: "5 broker reserve -> submit tối đa 5 căn/broker trong 1 giờ -> ranking -> top 3 broker, tối đa 15 căn" (framework dòng 126-128).
   - TrueNest: spec-cb2 D11 "every broker with a matching listing is told, no cap and no batches. The renter's cap only decides who may answer." D10 "the slot is taken at submit... 2 taps". D2 "at most 5 listings" mỗi môi giới một đề xuất. Memory project-cb2b-hold-at-submit-30-10: "nhắn mọi môi giới có căn khớp, không trần, không theo đợt".
   - Sắc thái: có trần, nhưng ở phía TRẢ LỜI: khách chọn 3/5/10 môi giới được trả lời, mặc định 5 (parsed_fields max_brokers, spec-cb2 "Question 1"), ai bấm Gửi trước chiếm chỗ (không xếp hạng). Không có hạn 1 giờ: yêu cầu sống 7 ngày. Việc "khách chọn không giới hạn số môi giới" đúng ở phía CHỌN CĂN (spec-cb3 D1; memory project-client-bot-decisions-29-10 lần 4: "khách chọn KHÔNG GIỚI HẠN số môi giới để liên hệ"). Thứ tự hiển thị theo độ khớp rồi giá rồi thời điểm (renter_offers.py:395), không có điểm hồ sơ môi giới.
2. S7 - ĐÚNG cả năm ý.
   - spec-cb3 D5 "7 ngày (hôm nay + 6), 3 buổi, mỗi buổi một chạm; mở ngày để chọn giờ lẻ. Môi giới chọn một giờ cụ thể". D6 "Báo trước tối thiểu 4 giờ. Hai môi giới chốt cùng một khách phải cách nhau ít nhất 1 giờ, máy CHẶN"; §13b "đúng 1 giờ được phép". D8 "nhắc sau 12 giờ, báo khách sau 24 giờ". Mã: renter_notify.py:134 (86400 broker_silent). Một buổi gồm mọi căn được chọn, tối đa 5.
   - Khác thêm: không có đồng hồ đếm ngược, không tô sáng slot cùng khu, ô xám không nói lý do (spec-cb3 §7), "báo trước 4 giờ" là của TrueNest, khung không có con số tương ứng.
3. Mốc 72 giờ so với 2 giờ - ĐÚNG, và khác về nội dung.
   - Khung: quá 72 giờ không proposal -> xin lỗi + [Nới tiêu chí] (gợi ý từ dữ liệu) [Chờ tiếp] [Huỷ].
   - TrueNest: 2 giờ chưa có đề xuất thì gửi một tin "chưa có đề xuất" kèm nút sửa yêu cầu (spec-cb3 D9; renter_notify.py:91 `created_at + 7200`). Quyết 29/10 C3 là mời xem kho TrueNest sau 2 giờ; spec-cb3 D9 "Trang kho và nút mời xem kho là LƯỢT RIÊNG... Lệch quyết định 29/10 (C3) tới khi có lượt kho". Không có mốc 72 giờ nào; không có nút Chờ tiếp/Huỷ trong tin này; hết hạn là 7 ngày.
4. Tiền - chỉ ghi lệch.
   - Khung: 20% mỗi deal (S10, mục 4); 4B nói beta 3 tháng FREE và có thể giảm tỷ lệ khi khách xác nhận; Mục 10 (nguồn cuối quyết tỷ lệ) không có.
   - TrueNest: hai nguồn tiền: (i) thuê bao Free/Premium 149k/tháng, dùng thử 14 ngày (memory project-tier-decisions-30-10); (ii) hoa hồng nền tảng 20% khi môi giới chốt deal, nhập tay, tự chuyển khoản, admin duyệt ảnh biên lai (config.py:52-53, feat_deals.py:76). Hai nguồn này chưa nối với yêu cầu của khách thuê. Khung không có thuê bao cho môi giới; TrueNest không thu hoa hồng qua luồng xác nhận hai phía.
5. Nguồn dữ liệu của khung - MỘT PHẦN đúng.
   - "Linh" = bot.py: ĐÚNG (bot.py:1 "Telegram bot 'Linh' for broker listing management"; config.py:5 BOT_NAME = "Linh"). "Radar", "supply.db", "broker-bot": grep trong mã .py/.js của repo = 0 dòng (chỉ xuất hiện trong framework-v3, vài báo cáo .coord/docs). `~/workspace/broker-bot` không tồn tại (workspace chỉ có rental-leads); không tìm thấy tệp supply*.db ở độ sâu 4 dưới workspace và D:/RentInDanang. Vì vậy khung dựa trên một repo/CSDL không có trong cây này: chưa kiểm được các con số "40 comment/bài, 79% pitch, 4,4 phút" (thiếu bằng chứng).
   - Thay thế trung vị ô 30 ngày trong TrueNest: (1) bảng tg_listings qua market.py get_market_insight (cùng quận + cùng số phòng, trạng thái submitted/uncertain, mọi môi giới, ra median/p25/p75/count, MIN_COMPARABLES=5; thiếu cửa sổ 30 ngày và mốc ngày); (2) dữ liệu Nhà Tốt D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db (8.076 tin, 1.331 tài khoản; memory reference-nhatot-seller-data, .coord/photohash/same-unit-measure.md) cho giá thị trường và giá thấp nhất; (3) RID/demand_leads chỉ dùng nội bộ + dashboard admin (memory project-rid-reuse-decisions-19-10) nên số cầu kiểu A4 chỉ hiện cho khách là chưa được duyệt. Hiển thị cho khách cần quyết định mới.
   - Cụm trùng cho "giá thấp nhất từng rao": đo 2/11 nói luật ứng viên "khớp >= 2 ảnh dHash <= 5 giữa hai môi giới" cho ~93% đúng, bỏ sót ~12% (mẫu 60 cặp, 28% không xem được, nhãn thiếu bằng chứng); tiêu chí "cùng một căn" CHƯA CHỐT (memory project-compare-decisions-31-10). Cụm của kho nhatot là vòng tròn, không dùng làm đáp án.
6. Ẩn danh trước release (0.3, S5) - KHỚP ở lõi, LỆCH ở ba chỗ.
   - Khớp: spec-cb3 D2 "Thông tin khách chỉ mở cho đúng môi giới đã chốt giờ, không mở cho ai khác, không mở sớm"; D3 "Trước khi chốt môi giới chỉ thấy căn của mình được chọn + giờ rảnh; không tên, không số, không chữ gốc". Memory project-cb3-decisions-01-11: "môi giới chốt giờ thì riêng họ nhận tên + số + kênh... lúc đó mới tạo khách thật + lịch xem". Mã: renter_schedule.py:202 broker_page (không trả tên/số), :270 confirm (trả tên + liên hệ).
   - Lệch 1: TrueNest xin và LƯU số/kênh của khách ở bước gửi giờ rảnh (trước khi biết môi giới nào chốt; renter_requests.phone, contact_channel, spec-cb3 §3), không xin lúc release; không có tin "Đồng ý?" từng lần. Lệch 2: huỷ không thu hồi (§13d). Lệch 3: khách thấy tên môi giới ở màn so sánh trước release (memory project-client-bot-decisions-29-10 lần 4: "hiện tên + chữ đầu môi giới, ẩn liên hệ tới khi chọn"); khung S4 ẩn danh môi giới tới release.

## (d) Phần CHƯA CÓ / CÓ MỘT PHẦN không dính chỗ lệch và không thuộc mục chưa chốt (4, 4B, 4C, S9b, 2C; 0.9 phụ thuộc 4B nên để ngoài)

Xếp theo phụ thuộc của mục 1 "Bản đồ flow" (S0 -> S1 -> S2 -> S3 -> S4 -> S6 -> S7 -> S8 -> S9 -> S10 -> S11 -> S13):

1. Nền dữ liệu thị trường theo ô brief, cửa sổ 30 ngày, n + mốc ngày, mức bằng chứng (0.8, nuôi S2, S3b, S6, S10, 3). Tệp chính sửa: market.py (thêm cửa sổ + ô theo quận/phòng/ngân sách từ brief), db/listings.py (cần trường ngày đăng đáng tin: chưa kiểm).
2. S1 đường form Mini App để tạo brief (nhỏ). Tệp: webapp/static/v2 (router.js, pages mới), webapp/api_renter.py, renter_rules.py.
3. S2 snapshot ô + khối "sao không tự đăng Facebook" (phụ thuộc mục 1 và nguồn số Radar: chưa có trong cây này). Tệp: feat_renter.py (_saved_view :126, _step_view :69), renter_text.py.
4. S3b ba chạm lúc chờ (phụ thuộc 1, 3). Tệp: renter_notify.py (plan :69), renter_text.py.
5. S6 dòng vị thế giá mỗi căn (phụ thuộc 1). Tệp: renter_offers.py (_public_home :247), pages-offers.js.
6. 0.6/S8 nhắc khách trước buổi xem + pack hai nhịp (cần quyết định mới vì spec-cb3 §2 ghi "không làm"). Tệp: renter_notify.py, renter_text.py, db/renter.py (renter_notice_log).
7. S9 debrief khách theo từng căn (nền cho S10, S11, S13). Tệp: renter_notify.py, feat_renter.py, db/renter.py (bảng debrief mới), liên hệ db/viewings.py.
8. S10 bộ đàm phán (phụ thuộc 1 và lượt mã ảnh cho "giá thấp nhất từng rao"). Tệp: renter_offers.py:128 cheaper_by_vnd, db/listings.py:668-705, feat_intake.py, webapp upload ảnh.
9. 0.7 hỏi đáp thị trường trong chat (phụ thuộc 1). Tệp: feat_renter.py on_text :258.
10. S11 lưu hạn hợp đồng; S13 nhắc gia hạn 45 ngày (phụ thuộc S10 hoặc nhập tay); S12 hỏi giữ wishlist. Tệp: db/renter.py, renter_notify.py.
11. 0.12(d) gợi ý 2-3 slot trong chat cho môi giới (khung coi là đường mặc định). Tệp: feat_renter_dispatch.py, bot.py. Chỉ làm khi quyết định S7 (đã lệch) được xem lại.
12. 0.5/0.6 phần "cam kết" (ghi book hụt vào độ phản hồi, "đo trước, chưa phạt") phụ thuộc chốt 4B. Tệp: db/renter.py, db/brokers.py.


## Mục 5–10 (bổ sung 02/11)

Chỉ đọc, main 2f82b9b. Nguồn: framework-v3-2026-10-31.md dòng 796–1109 (mục 10 thắng phần trước). Nhãn: ĐÃ CÓ / CÓ MỘT PHẦN / CHƯA CÓ / LỆCH QUYẾT ĐỊNH / chưa kiểm. "PHẦN CÒN MỞ" cuối khung (trục thu tiền, im lặng, 4C, S9b, 2C, thành phần điểm listing, tên/domain, kênh reach) không đếm: khung tự ghi chưa chốt.

| Ý | Nhãn | Bằng chứng / phần thiếu |
|---|---|---|
| M5 hợp đồng 2 bot | LỆCH QUYẾT ĐỊNH | Dòng S3 và S7 của bảng đã lệch (xem bảng S3, S7 ở trên: spec-cb2 D10-D13, spec-cb3 D5-D6). |
| M6 concierge ngoài luồng | ĐÃ CÓ | Khung không build; mã cũng không: feat_metrics.py:65 "Concierge: 0 job (chưa triển khai)". |
| M7 góp ý Tana (G1,G5,G7,G8,G9 chờ duyệt; G6 trừ độ tin cậy) | CHƯA CÓ | Không có debrief khách (S9 chưa có), không điểm broker tổng hợp. Chỉ có phạt làm mới giả (db/core.py:959 _migrate_refresh_reputation, db/refresh.py), không phải điểm từ hành trình. |
| M8 trạng thái build + giá | LỆCH QUYẾT ĐỊNH | Khung: hoa hồng 30%, beta 3 tháng free. Mã: config.py:54 PLATFORM_FEE_RATE mặc định 0.20; feat_payment.py:78,86 dùng tỷ lệ đó; thêm gói Premium 149k (memory project-tier-decisions-30-10). |
| M9 truy vết cơ chế đã chết | chưa kiểm | Không grep từng cơ chế (phòng chờ, itinerary, nhắc 24h). |
| Ý1 cold reach từ lead Radar | LỆCH QUYẾT ĐỊNH | Xem xung đột D. Không có mã reach; "Radar" không có trong repo. |
| 2.1 cổng submit bằng điểm listing | CÓ MỘT PHẦN | Có chặn cứng theo trường bắt buộc: db/listing_rules.py:269 REQUIRED_LISTING_FIELDS, :281 missing_required_fields, :604-608 draft/pending_info không lên submitted; reserve = CB2b 8802f90. Điểm số ĐÃ CÓ: điểm listing thang 100 (db/listing_rules.py:563 listing_quality → schema.quality_score v5 = chung 75 + khối loại 25; app tô xanh từ 80, vàng từ 50: pages-listings.js:438, pages-lists.js:668, ui2.js:587); từ 2/11 S3 dùng mốc 50 cho cửa sổ 30 phút (LEADPRIO). Thiếu: điểm chưa chặn lúc nộp căn (cổng chặn cứng theo điểm chưa chốt, lệch "1 ảnh là đăng"), xác thực SĐT broker. (Sửa 2/11: bản trước ghi nhầm "điểm số chưa có".) |
| 2.2 share contact + CCCD + STK | CHƯA CÓ | Share contact chỉ ở bot khách: feat_renter.py:274 on_contact, :426. bot.py phía broker không có; grep cccd/citizen = 0. |
| 2.3 1 số = 1 tài khoản, hợp nhất CCCD, "liên kết kho" | CHƯA CÓ | Có dò trùng căn (db/listings.py:1000 find_potential_duplicates, :1065 trùng hash) nhưng không nhãn liên kết kho, không hợp nhất hồ sơ, không luật "một căn một tài khoản trong một brief". Dò xuyên môi giới: chưa kiểm. |
| 2.4 onboarding duyệt từng căn từ bản nháp Radar | CHƯA CÓ | Không có nguồn kho Radar trong repo; paste_drafts là nháp bài dán của chính môi giới, không phải Radar. |
| 2.5 điểm hồ sơ khởi điểm trung lập | CHƯA CÓ | Không có điểm hồ sơ môi giới. |
| 2.6 không gắn đòn bẩy giấy tờ | CHƯA CÓ | Khớp vì không có đòn bẩy, nhưng cơ chế 2.2 (nhắc 2 lần, hàng chờ Khanh) chưa có nên ý này chưa có chỗ áp. |
| Ý3 Zalo phía broker | CÓ MỘT PHẦN | Mã ở origin/feat-zalo-bridge, KHÔNG nằm trên main (dd28629 không phải tổ tiên main; main không có bridge_save.py, feat_zalo.py, zalo_bridge/). Nhánh có feat_zalo.py, db/zalo.py, zalo_bridge/*, bridge_save.py (tạo listing status draft, :134), Bridge V2 dd28629 31/10. Thiếu: handler trong bot.py main, duyệt từng căn mới vào kho (nhánh: "Zalo asks nothing - auto-save", 39a2a7c), ghi nhóm/người đăng gốc (bridge_save chỉ ghi source "bridge", :110), check số Zalo. Chưa chạy live. |
| 4.1 chỉ thu khi có pháp nhân + 30% | LỆCH QUYẾT ĐỊNH | Xem xung đột A. |
| 4.2 luật chơi: cổng cứng 1 lần | CHƯA CÓ | Không có cổng đồng ý luật chơi/phiên bản luật. Cột requester_consent/responder_consent (db/core.py:226, db/match.py:126) là consent ẩn danh xbroker 16/10, khác thứ. |
| 4.3 chỉ lưu số CCCD + tên | CHƯA CÓ | Không có CCCD trong mã. |
| 4.4 consent release gộp vào mở vòng Book | CÓ MỘT PHẦN | Xem xung đột B: số khách lưu lúc gửi giờ rảnh, release chỉ sau môi giới chốt giờ (renter_schedule.py:270). Thiếu: câu báo 1 dòng trước khi đăng giờ rảnh (không thấy trong spec-cb3), lưu vết mỗi lần release, trang "Ai đã nhận contact" (grep = 0). |
| 4.5 trách nhiệm hai chiều trong luật chơi | CHƯA CÓ | Không có văn bản luật chơi. |
| 5.1 gate cung (10 broker, 50 căn, 3 quận) | CÓ MỘT PHẦN | feat_metrics.py:54-56 đếm brokers_active, listings_total (admin). Thiếu: "kích hoạt" (đồng ý luật), "đạt chuẩn", đếm theo quận. |
| 5.2 gate phễu 30 brief | CHƯA CÓ | Không có tầng brief, proposal trong 72h, booking, buổi xem thật. |
| 5.3 gate ≥3 deal / 90 ngày | CÓ MỘT PHẦN | feat_metrics.py:66 đếm deals_count (cửa sổ WINDOW_DAYS), deal do broker báo: db/deals.py. Thiếu: mốc từ brief thật đầu tiên, 90 ngày. |
| 5.4 kill/pivot theo tầng | CHƯA CÓ | Luật vận hành, phụ thuộc 5.2; không có mã. |
| 6.1 check-in/out tự nguyện, block 45 phút | CHƯA CÓ | grep check-in trong bot khách = 0. Không có "block 45 phút"; xem xung đột C. |
| 6.2 báo sự cố hai lớp | CHƯA CÓ | Phía khách không có. Có /baocao báo vi phạm giữa môi giới (feat_metrics.py:189 _baocao_message) khác phạm vi. |
| 6.3 luật cứng tiền tại buổi xem | CHƯA CÓ | Không có pack S8 (spec-cb3 §2 ghi không nhắc trước buổi xem). |
| 6.4 no-show hai phía, ≥3/90 ngày | CÓ MỘT PHẦN | Có kết quả buổi xem "Khách không đến": db/viewings.py:252 is_no_show, db/today.py. Thiếu: no-show phía broker, hồ sơ phía khách, ngưỡng ≥3/90 ngày hiện cho Khanh. |
| 7.1 chủ nhà ngoài hẳn | chưa kiểm | Không đọc schema listing để xác nhận có/không trường chủ nhà. |
| 8.1 digest sáng hàng chờ xử tay | CÓ MỘT PHẦN | Có digest sáng cho MÔI GIỚI (db/remind_digests.py:64 build_morning_brief) và admin tự kéo /metrics, /baocao. Thiếu: hàng chờ ca xử tay và 1 tin sáng cho Khanh. |
| 8.2 ca treo nhắc theo tuổi | CHƯA CÓ | Không có hàng chờ ca. |
| 8.3 phán quyết đề xuất duyệt/bác/sửa | CHƯA CÓ | Không có. |

### Đếm theo nhãn (30 ý: M5-9 là 5, Ý1 là 1, Ý2 là 6, Ý3 là 1, Ý4 là 5, Ý5 là 4, Ý6 là 4, Ý7 là 1, Ý8 là 3)
| Nhãn | Số | Ý |
|---|---|---|
| ĐÃ CÓ | 1 | M6 |
| CÓ MỘT PHẦN | 7 | 2.1, Ý3, 4.4, 5.1, 5.3, 6.4, 8.1 |
| LỆCH QUYẾT ĐỊNH | 4 | M5, M8, Ý1, 4.1 |
| CHƯA CÓ | 16 | M7, 2.2, 2.3, 2.4, 2.5, 2.6, 4.2, 4.3, 4.5, 5.2, 5.4, 6.1, 6.2, 6.3, 8.2, 8.3 |
| chưa kiểm | 2 | M9, 7.1 |
| Cộng | 30 | 1 + 7 + 4 + 16 + 2 = 30, khớp |

### Xung đột mục 10 với quyết định TrueNest
**A. 4.1 (30%, chỉ thu khi có pháp nhân) và gói Free/Premium 149k: ĐÚNG, hai tầng.**
- Tỷ lệ: khung 30% "thay mức 20% cũ"; mã config.py:54 vẫn 0.20; memory project-write-api-decisions: "phí sàn 20% (PLATFORM_FEE_RATE)". Không memory nào chốt 30% cho TrueNest.
- Nguồn tiền: khung chỉ có commission (beta 3 tháng free, "không thu qua cá nhân trong giai đoạn validate"); project-tier-decisions-30-10: "Premium 149.000đ/tháng ... thử 14 ngày", thu qua PAYMENT_BANK/PAYMENT_MOMO (config.py). Khung không nhắc thuê bao; nếu đọc 4.1 rộng thì thuê bao Premium cũng bị chặn tới khi có pháp nhân. Cần Khanh phán, không tự suy.

**B. 4.4 consent gộp vào mở vòng Book và CB3: MỘT PHẦN.**
- Giống: cả hai đặt tại bước khách gửi giờ rảnh; release chỉ sau chốt giờ. project-cb3-decisions-01-11: "xin số + kênh lúc khách gửi lịch, giữ kín ... môi giới chốt giờ thì riêng họ nhận tên + số + kênh".
- Khác: CB3 lưu số ngay lúc gửi lịch (renter_requests.phone), không có bước "báo 1 câu rồi bấm tiếp tục"; chưa thấy câu báo nào, chưa có log "Ai đã nhận contact" (grep = 0). Khung không mâu thuẫn quyết định CB3, chỉ thêm câu báo và nhật ký.

**C. 6.1 "block 45 phút" và CB3 một giờ: SAI cặp so sánh.**
- CB3 không có "block": 1 giờ là khoảng cách tối thiểu giữa hai môi giới chốt cùng khách (renter_schedule.py:241, :291 abs < 3600; memory: "1 giờ là mức tạm chưa có số đo") và báo trước 4 giờ (MIN_NOTICE, :16). Khung 45 phút là độ dài khối book + mốc hỏi thăm. Hai con số khác đại lượng nên không xung đột; nếu thêm check-in thì khoảng cách 60 phút vẫn chứa được 45 phút. Phần "hỏi thăm sau 45 phút" chưa có mã.

**D. Ý1 cold reach từ lead Radar: ĐÚNG, lệch.**
- project-rid-reuse-decisions-19-10: "số tổng hợp từ lead Facebook: dùng NỘI BỘ + DASHBOARD ADMIN (không hiện cho môi giới thường / khách); chỉ số gộp, không chép từng lead".
- project-lead-channel-decisions-30-10: lead chỉ đi tới môi giới (Premium ngay, Free sau 1 giờ), "không SĐT, không ảnh", chỉ tên gọi.
- Khung: tìm đến chính tác giả lead để mời vào bot sale, điền sẵn brief từ bài của họ. Dùng lead để liên hệ ngược tác giả là hướng chưa có quyết định nào cho phép.

**E. Ý3 / 2.4 nguồn forward và BROKERFIN, FWDFIX: ĐÚNG với Ý3, không với 2.4.**
- Ý3 "ghi nguồn gốc nội bộ: nhóm/người đăng gốc" vs project-brokerfin-decisions-01-11: "KHÔNG lưu nguồn forward lâu dài ... bỏ Q30". Mã main: forward_source chỉ là cột của paste_drafts (db/core.py:86) để ghép ảnh trong cửa sổ 5s/120s (db/paste_drafts.py:11-12; project-fwdfix-decisions-31-10), nháp hết hạn theo TTL; không lưu lâu dài.
- Ý3 "hàng forward là nháp chờ duyệt như Radar" vs INTAKE2/FWDFIX (forward qua bước kiểm cho thuê rồi tóm tắt xác nhận, như dán tay) và nhánh Zalo "auto-save, asks nothing": ba mô hình khác nhau cho cùng đầu vào.
- 2.4 (nháp từ Radar) không dính BROKERFIN vì không phải forward.

**F. 2.1 cổng điểm listing chặn cứng và luật nhận tin: MỘT PHẦN.**
- Đã có chặn cứng theo trường bắt buộc (REQUIRED_LISTING_FIELDS, pending_info) kèm chỗ thiếu. Điểm listing thang 100 đã có (listing_quality, xanh ≥80, vàng ≥50) nhưng chỉ để hiển thị và, từ 2/11, xếp ưu tiên nhận lead S3; không chặn lúc nộp. Ngưỡng đã quyết 1/11: "1 ảnh là đăng được" (project-brokerfin-decisions-01-11).
- feedback-intake-is-backbone-01-11: không cắt phạm vi nhận tin, phủ mọi trường hợp. Một điểm số cao hơn ngưỡng "đủ trường + 1 ảnh" sẽ siết cửa mà BROKERFIN vừa nới; khung ghi thành phần điểm "còn để thiết kế", nên chưa thể kết luận lệch. Cần quyết ngưỡng trước khi làm.
