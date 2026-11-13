# Quét màn sửa yêu cầu của khách thuê — 30/10/2026

Cây đọc: D:\TrueNest\TrueNestCB1, commit 8802f90. Chỉ đọc code, không chạy gì.
Nhãn: [V] đã xác minh trong code · [T] thiếu bằng chứng · [C] chưa ai kiểm.
Đường dẫn bên dưới là tương đối so với TrueNestCB1.

Điểm gốc cần nhớ: bot sale thật ra là hai nửa. Nửa nói chuyện với khách là feat_renter.py (renter_bot.py chỉ là bộ khởi động 61 dòng). Nửa quét và báo môi giới chạy trong bot.py của bot môi giới (bot.py:114-116 đặt hai job feat_renter_dispatch.dispatch_tick mỗi 30 giây và send_tick mỗi 1 giây). Hai tiến trình dùng chung một DB.

## 1. Hiện có màn mini app phía khách không?

Không. [V]
- Không có tệp nào trong webapp/static/v2 nhắc khách thuê (tìm "renter" và "khách thuê" trong v2/*.js: 0 kết quả).
- feat_renter.py không có WebAppInfo, web_app hay startapp (tìm 0 kết quả). Bot sale hiện chỉ có nút inline callback `rb:...` (feat_renter.py:381-388: lệnh /start, /my, /cancel, callback ^rb:, text, media).
- Mọi trang v2 hiện có là trang của môi giới. Trang gần nhất là /xbroker/:id (pages-more.js:649) nhưng đó là trang môi giới đề xuất căn, không phải của khách.

Vậy đây là màn khách đầu tiên. Phải dựng:
1. Trang mới trong v2, ví dụ `/v2/request/:id` (router.js dùng App.route, pages-*.js). Router phải có nhánh cho khách: hiện router.js:360 chỉ ánh xạ startapp h, dboard, settings, l, c, v, d, s, x, p, t, new_*; cần thêm một mã mới, ví dụ `r_<id>` (chữ thường, số, gạch dưới; id yêu cầu dạng `rr:<12 hex>` có dấu hai chấm nên phải bỏ tiền tố như đang làm cho mr:, router.js:366-368).
2. Hàm gọi API trong api2.js (không được tự viết fetch ở trang): GET và PUT `/api/renter/request/<id>` (tên tạm).
3. Nút vào từ bot sale (xem mục 3), vì bot sale chưa có nút mở mini app nào.
4. Cách chạy trang khi người mở không phải môi giới: hiện trang chính, bản đồ trang, BackButton đều viết cho môi giới (hub có Hôm nay, Dashboard...). Khách chỉ có một trang, nên cần quyết "khách mở thì vào thẳng màn sửa, không hub" (đề xuất ở mục quyết định).
5. Bản đồ trang trong docs/design/ (CLAUDE.md bắt buộc khi thêm màn).

## 2. Xác thực và quyền sở hữu

Máy chủ chỉ kiểm chữ ký bằng token bot môi giới. [V]
- webapp/server.py:73-74: `BOT_TOKEN = TELEGRAM_BOT_TOKEN or BOT_TOKEN`. Hàm validate_init_data(init_data, bot_token) (server.py:96-122) nhận đúng một token. _auth (server.py:575-598) gọi nó với BOT_TOKEN duy nhất.
- Không đọc RENTER_BOT_TOKEN ở đâu trong webapp (tìm webapp/*.py: 0 kết quả). start-all.ps1:10-14 có đặt RENTER_BOT_TOKEN vào môi trường trước khi chạy các tiến trình, nên về mặt kỹ thuật webapp đọc được nhưng chưa ai đọc [T: chưa kiểm webapp có kế thừa biến môi trường từ start-all không].
- Hệ quả: initData từ nút mở trong bot sale ký bằng token bot sale, sẽ bị trả 401 "unauthorized". Đây cũng là tiền đề của màn so sánh mẫu D.

Chưa tách vai. [V]
- _auth chỉ trả `user["id"]` rồi coi là broker_id; mọi tuyến không public đều đi qua đó. Không có khái niệm "khách" hay "môi giới" gắn với token.
- _auth còn gọi db.gate.note_bot_use(user["id"]) (server.py:588-596): ghi khách vào bảng pilot_round_usage như một môi giới đã dùng thử (gate.py:200-209). Khách mở màn sẽ làm sai số đo đợt thử nếu không tách.
- Nếu thêm token thứ hai: validate_init_data phải trả cả "bot nào ký" để tuyến khách chỉ nhận chữ ký bot sale và tuyến môi giới chỉ nhận chữ ký bot môi giới (cùng một Telegram id có thể là cả hai, nhưng hai quyền khác nhau). Phần này nên có test chấp nhận riêng.

Quyền sở hữu yêu cầu của khách: [V]
- Bảng liên kết: `renter_requests.renter_telegram_id` (db/renter.py:31), kèm chỉ mục chỉ một yêu cầu `open` mỗi người (db/renter.py:46-47). Không có bảng khách riêng.
- Cách kiểm hiện nay (phía bot): renter_rules.set_max_brokers (renter_rules.py:175-186) và close_request_for (:189) so `row["renter_telegram_id"] != tg_id` thì trả not_yours.
- Phía web chưa có: OWNED_KINDS = db.OWNER_TABLES chỉ gồm bảng của môi giới; server.py:156-160 nói loại tham số mới phải được thêm vào danh sách sở hữu hoặc UNOWNED_PARAMS "nếu không bài kiểm ma trận sở hữu sẽ đỏ". Tuyến khách phải tự kiểm renter_telegram_id ở tầng xử lý, và trả 404 khi không phải của mình (như _ownership_ok).
- initData dùng đúng `user.id` làm telegram id khách; không cần tg_user_id hay start_param (đúng luật A5).

## 3. Khách vào màn bằng đường nào; câu tạm đang ở đâu

Hiện chưa có đường vào. [V]
- Chỗ sau khi có yêu cầu mở: on_start (feat_renter.py:196-213) và /my (:216-224) đều dựng _open_view (:108-113), chỉ có một nút "btn_close" (đóng yêu cầu). Không có nút sửa.
- Nút chọn số môi giới rb:nb chỉ nằm ở tin "saved + ask_brokers" ngay sau khi bấm Đăng (feat_renter.py:371-374). Tin này không dựng lại ở /my, nên khách muốn đổi 3/5/10 sau khi tin đó trôi đi thì không có cách nào (đã là một lỗ hổng, không riêng màn sửa).

Câu tạm "đóng rồi tạo mới" (edit_note_temp): [V]
- Có đủ 5 ngôn ngữ trong renter_text.py: en :43, vi :66, ru :89, zh :106, ko :124 (cả edit_note_miniapp cũng có đủ 5 ở các dòng kế bên).
- Hiện ở ba chỗ, đều qua cùng một hàm chọn text.edit_note_kind(rules.MINIAPP_EDIT_READY): lời mời viết yêu cầu (feat_renter.py:76), tin tóm tắt trước khi Đăng (:100), tin chào đầu /start (:209).
- Cờ MINIAPP_EDIT_READY = False ở renter_rules.py:8. Bật cờ thì cả ba chỗ tự chuyển sang câu "sửa trong ứng dụng nhỏ", nhưng câu đó không kèm nút nào. Phải thêm nút web_app vào ít nhất: tin đã lưu (saved), _open_view (/my và /start khi đã có yêu cầu). Cần sửa các tin đó: có, nhưng chỉ là thêm nút và bật cờ; chữ edit_note_miniapp đã sẵn sàng 5 ngôn ngữ.
- Tin edit_note_temp còn nhắc "tối đa 3 yêu cầu trong 7 ngày"; tin edit_note_miniapp thì không, chấp nhận được.

## 4. Trường nào của yêu cầu cần sửa được

Bảng renter_requests (db/renter.py:29-44) [V]: id, renter_telegram_id, name, phone (chỉ có sau khi khách chọn môi giới), parsed_fields (JSON), original_text, language (vi/en/ru/zh/ko), status (open/proposed/chosen/closed/expired), created_at, expires_at (mặc định tạo + 7 ngày, db/renter.py:178-185), match_request_ids, chosen_broker_id, board_message_id, board_closed_at. Cột `status` lên "proposed" ngay khi cầu nối tạo match_request (db/renter.py:283).

Khóa trong parsed_fields [V, từ parse_client_request client_request.py:963-1004 và bước hỏi của bot]:
- Số tiền: max_price (VND, số nguyên, bot hỏi 1-200 triệu, renter_rules.py:78-85), min_price, budget_approx, price_for_people..., period_price.
- Phòng ngủ: accepted_bedrooms (danh sách, nhiều lựa chọn: studio, 1, 2, 3, 4+; BEDROOM_OPTIONS), bedrooms (số nhỏ nhất, scalar, do _bedroom_scalar tính).
- Khu: areas (danh sách {name, district, ward}), district, ward; bot hỏi chọn nhiều trong 6 quận (AREA_KEYS renter_rules.py:13-16); excluded_areas.
- Khác từ chữ tự do: move_in, pets (none/not_allowed/allowed), furnishing, amenities, lease_months/lease_note, excluded_property_types.
- max_brokers: 3, 5 hoặc 10 (mặc định 5 khi đăng, submit_draft renter_rules.py:~165).

Cái nào thật sự đi vào ghép môi giới: [V] chỉ có các cột của hàng khách ảo trong bảng clients do _virtual_owner viết một lần lúc tạo (db/renter.py:130-176): budget_min, budget_max, bedrooms, accepted_bedrooms, district, ward, accepted_areas, property_type, và requirements_raw (cả JSON). Bộ ghép đọc client_criteria (db/matching.py:70-77) gồm cả excluded_areas và pets từ cột clients, nhưng hàng khách ảo không bao giờ ghi hai cột này. Nghĩa là hôm nay khu loại trừ và thú cưng của khách thuê không tác dụng khi ghép, kể cả lúc tạo (lỗi có sẵn, không phải do màn sửa; nhưng màn sửa mà cho sửa "nuôi thú cưng" thì lời hứa đó phải thật). move_in, lease_months, furnishing chỉ hiện trong chữ bài gửi môi giới (renter_post.py).

update_request_fields (db/renter.py:458-470) [V]: gộp một dict vào parsed_fields của đúng bảng renter_requests. Không kiểm khóa, không kiểm giá trị, không kiểm quyền sở hữu hay trạng thái, không đụng bảng clients, không đụng match_requests, không báo ai. Người gọi duy nhất ngoài test: set_max_brokers (renter_rules.py:185); đã tự kiểm n thuộc (3,5,10), chủ sở hữu và trạng thái mở. Hàm này không đủ cho màn sửa.

Kiểm hợp lệ dùng chung: [V]
- Bộ đọc và bước hỏi dùng apply_answer (renter_rules.py:78-117): chỉ chấp nhận ngân sách 1-200 triệu, phòng ngủ trong 5 lựa chọn, khu trong 6 quận. Đó là luật của bot khách, không phải luật của form.
- Form khách của môi giới dùng db.clients.update_client (clients.py:385, kiểm kiểu số, khoảng, ngày, danh sách lựa chọn; ném FieldError; budget_min ≤ budget_max đoạn trước :530) và validate_client_fields (client_rules.py:207). Hai bộ luật chưa dùng chung với nhau. Chưa có hàm "kiểm trường của yêu cầu khách thuê" dùng chung giữa bot, form và bộ đọc nhu cầu (ước lượng: viết một hàm thuần trong renter_rules.py, bot và web cùng gọi, theo luật "bot = web" đã chốt).

Sửa qua form có tính lượt AI không: không. [V] record_ai_call chỉ được gọi tại feat_renter.py:174 (lúc khách gõ chữ tự do trong lúc soạn nháp). Form không gọi demand_ai. Lưu ý trần "5 lượt": count_ai_calls (db/renter.py:443-455) đếm lượt từ lần lưu yêu cầu gần nhất của TÀI KHOẢN trong 24 giờ, không phải mỗi yêu cầu; sau khi yêu cầu lưu, bộ đếm về 0. Nếu sau này cho gõ chữ tự do ở màn sửa (đọc lại bằng AI) thì phải tính lại luật này; form có trường thì không cần.

## 5. Sửa yêu cầu đang mở: hệ thống phía sau xử lý ra sao

Tóm tắt: nếu màn sửa chỉ gọi update_request_fields, KHÔNG có gì phía sau thay đổi ngoài số môi giới tối đa và chữ hiển thị cho khách. Có sẵn một cơ chế đồng bộ của luồng môi giới-môi giới, nhưng nó chỉ chạy nếu sửa bảng clients bằng update_client.

Cơ chế sẵn có [V]: db.clients.update_client (clients.py:560-570) gọi match.mark_requirement_changed → đặt pending_sync trên match_request; feat_match tick (feat_match.py:~816-845, chạy trong bot.py) gọi sync_requirement_change (db/match.py:363-425): chờ 5 phút gom thay đổi, tính lại tóm tắt, chụp requirements_snapshot, báo người giữ chỗ/đã đề xuất ("sync_holder"), và gạch căn đã đề xuất nếu không còn khớp (struck_listing_ids).

Từng câu hỏi:

a) Môi giới đã được báo bản cũ, tin còn trong hàng đợi chưa gửi: [V] KHÔNG AI XỬ LÝ. Nội dung tin (payload.text) được chốt lúc xếp hàng (renter_scan.py:~110-117, send_queue.enqueue). lead_still_due (renter_scan.py:128-145) chỉ kiểm yêu cầu còn mở và số chỗ, không kiểm lại độ khớp hay viết lại chữ. Kịch bản sai: khách 15 triệu, 2 phòng ở Sơn Trà; bấm sửa thành 8 triệu, studio ở Liên Chiểu; môi giới có căn Sơn Trà 15 triệu vẫn nhận tin "15 triệu, 2 phòng, Sơn Trà", bấm nút thì trang đề xuất đọc tiêu chí mới (db/match.py:23 đọc snapshot/hàng khách) và báo không có căn hợp (webapp/api.py: lỗi no_eligible 422).

b) Môi giới mới khớp sau khi sửa: [V] ĐƯỢC báo, nhưng với hai lỗ. Quét 30 giây đọc tiêu chí qua request_criteria (db/match.py:12-31). Môi giới chưa có trong hàng đợi, chưa có match_notifications, chưa có match_responses (renter_scan.py:44-52) sẽ được xếp hàng với chữ mới (nếu bảng clients đã được sửa; nếu chỉ sửa parsed_fields thì KHÔNG, vì tiêu chí lấy từ bảng clients, xem mục 4). Lỗ 1, không báo trùng nhưng cũng không báo lại: chỉ mục duy nhất (request_id, broker_id, kind) của send_queue không tính trạng thái (db/renter.py:110-111) và enqueue dùng INSERT OR IGNORE (send_queue.py:19), nên môi giới đã từng có hàng, dù đã gửi, thất bại hay bị bỏ vì đủ chỗ, không bao giờ được báo lần nữa. Lỗ 2, không bao giờ báo hai lần: đúng như thiết kế, nhưng nghĩa là môi giới đã báo bản cũ và vẫn khớp bản mới chỉ biết bản cũ.

c) Đề xuất đã gửi theo bản cũ, sau sửa còn hiện không: [V] CÒN, trừ khi có đường qua sync. match_responses không bị xóa. Qua sync_requirement_change: nếu không còn căn nào khớp tiêu chí mới thì căn bị gạch (struck_listing_ids), môi giới được báo "Khách vừa đổi nhu cầu..." (db/match.py:398-424). Nhưng câu đó nói "đặt lại đủ 60 phút" trong khi yêu cầu khách thuê không có thời hạn giữ chỗ (giữ chỗ lúc bấm Gửi, quyết định 30/10). Chữ này sai với luồng khách thuê. Chưa xác định khách thấy đề xuất ở đâu (mẫu D chưa dựng), nên "còn hiện với khách" [C].

d) Số môi giới: [V]
- Giảm xuống dưới số đã đề xuất: request_cap đọc sống từ parsed_fields (renter_owner.py:33-47); take_slot_on_submit và propose_refusal so với số hàng match_responses (match.py:1210, 1264). Chỉ chặn người mới ("full", 410). Không ai bị gỡ. Khách thấy số mới nhưng hệ thống đã có nhiều đề xuất hơn. Không có thông báo cho khách.
- Tăng sau khi đã đủ: yêu cầu hết "full" ngay (cap đọc sống), nhưng các hàng đợi đã bị lead_still_due đánh failed (send_queue.py:~60-70) không sống lại do chỉ mục duy nhất ở điểm b. Môi giới nào đã mất tin vì đủ chỗ sẽ không bao giờ nhận lại, mặc dù khách vừa mở thêm chỗ. Môi giới chưa từng được xếp hàng thì được quét như thường. Vì scan_request không kiểm cap lúc xếp hàng (renter_scan.py:99-125), mọi môi giới khớp đều có hàng, rồi bị bỏ lúc gửi nếu đã đủ: nên tình huống "đủ chỗ rồi tăng" thực tế sẽ có nhiều môi giới bị bỏ.
- Đường bot hiện nay: rb:nb (set_max_brokers) có cùng các điểm trên, không ai xử lý.

e) Bài trên channel bảng tin: [V] code lưu board_message_id (db/renter.py:46-49, mark_board_posted renter_scan.py:~160) và chỉ SỬA một lần khi yêu cầu đóng (feat_renter_dispatch.py:~58-66, thêm "Yêu cầu đã đóng"). KHÔNG có đường sửa bài khi nội dung đổi: `_board_work` chỉ chọn yêu cầu chưa đăng hoặc đã đóng. Hạ tầng đủ (có message_id, cách sửa message đã dùng); thiếu một cờ "nội dung bài đã cũ" (ví dụ cột board_text_hash hoặc board_synced_at). Với channel chưa cấu hình thì không có gì sai ngay [C: chưa chạy thật].

f) Yêu cầu đã đóng/hết hạn có sửa được không: [V] hàm update_request_fields không kiểm; chỉ set_max_brokers kiểm (renter_rules.py:175-186: open/proposed/chosen). Màn sửa mới phải tự kiểm. Trạng thái "chosen" (khách đã chọn môi giới): sửa ở đây vô nghĩa vì match chuyển sang bước khác; đề xuất chặn. Thời hạn không được tính lại ở đâu: expires_at chỉ đặt lúc tạo (db/renter.py:179-181) và cầu nối chỉ chép sang match_requests.expires_at một lần (renter_scan.py:31-33). Hơn nữa việc hết hạn thật của match_request dựa trên created_at + 7 ngày (db/match.py:581-590 và request_open :1058-1069), không dựa expires_at. Vậy nếu muốn "sửa thì gia hạn" thì phải đổi cả hai nơi; nếu không, sửa không đổi hạn (đây là câu hỏi quyết định).

g) Hai lỗi nữa của cơ chế sync khi áp cho khách thuê:
- Giới hạn 3 lần sửa: [V] count > 3 (db/match.py:375-386): chỉ báo "đóng và mở mới" cho chủ là môi giới; với khách thuê (route renter_queue) trả danh sách rỗng và xóa pending_sync mà không cập nhật snapshot. Kịch bản sai: khách sửa lần thứ 4; hàng khách ảo và parsed_fields đã mới, nhưng request_criteria (match.py:23-31) vẫn đọc snapshot của lần 3 nên ghép và trang đề xuất vẫn theo bản cũ, khách không được báo. Phải quyết: khách sửa tối đa bao nhiêu lần.
- sync_owner/sync_holder chữ tiếng Việt cố định (match.py:~385-410), không có 5 ngôn ngữ cho khách (sync_owner không gửi cho khách thuê vì route không phải broker).
- Tin ghi nhật ký "đã đổi nhu cầu" cho khách về chính thay đổi: chưa có [T].

## 6. Năm ngôn ngữ

- Chữ bot khách: renter_text.py (Hàm get(kind, lang, **slots), KINDS dòng 5-12, 37 kind, đủ vi/en/ru/zh/ko). Ngôn ngữ lưu ở renter_requests.language (db/renter.py:34) và renter_drafts.language. Bot dựng ngôn ngữ qua _lang (feat_renter.py:27-33): ngôn ngữ của yêu cầu hoặc nháp, nếu không có thì language_code Telegram.
- Mini app v2 cho khách: không có i18n. Toàn bộ chuỗi v2 viết thẳng tiếng Việt trong JS (ví dụ pages-forms.js nhãn 'Số phòng ngủ', 'Ngân sách tối đa'); không có từ điển. [V]
- Có sẵn một từ điển 5 ngôn ngữ ở webapp/share_text.py (LANGS = vi, en, ko, zh, ru, dòng 3) dùng cho trang công khai /s/, nhưng đó là server render cho trang khách xem căn, không dùng được trực tiếp cho form (khác khóa, khác chức năng).
- Hướng làm: ngôn ngữ lấy từ renter_requests.language trả cùng dữ liệu yêu cầu từ API; chữ giao diện do một nguồn duy nhất: hoặc API trả sẵn bộ chữ của màn (từ renter_text.py mở rộng thêm kind cho màn sửa, bot=web dùng chung), hoặc nhúng từ điển vào tệp JS. Phương án đầu hợp luật "bot = web" và tránh lệch 5 ngôn ngữ; sẽ cần thêm khoảng 15-25 kind mới × 5 ngôn ngữ (nhãn trường, nút Lưu, lỗi, 4 trạng thái, xác nhận đóng form, cảnh báo ảnh hưởng). Đây là phần tốn công dịch nhất.

## 7. Ràng buộc giao diện và thành phần dùng lại

Ràng buộc từ CLAUDE.md của repo (đọc nguyên văn) [V]:
- Chỉ MỘT hành động chính: nút đáy tự vẽ (động từ + đối tượng, ví dụ "Lưu thay đổi"), tối đa 2 nút, ghim theo viewportStableHeight, chừa safe-area, ẩn khi ô nhập focus. Có sẵn `.actionbar`, `.actionbar__btn--main/--secondary`, `.view--has-actionbar` (app2.css:56-66).
- Đủ 4 trạng thái: đang tải, rỗng, lỗi mạng, hết phiên 401 (luật B13). Ngoài ra màn sửa phải có thêm: yêu cầu đã đóng/hết hạn/đã chọn môi giới (không sửa được), và "đã đủ môi giới" (410) là ca của trang môi giới, không phải màn khách.
- Xác nhận khi đóng form chưa lưu: platform.setClosingConfirm (platform.js:188-191) và cơ chế `dirty` của forms.js (:202).
- Màu qua token (tokens.css); không mã hex trong giao diện; khung BotFather; khổ 390px; phông Be Vietnam Pro / Space Grotesk.
- Điều hướng: BackButton của Telegram, không tự vẽ nút quay lại. Khách chỉ có 1 màn, nên BackButton ẩn hoặc đóng app.
- Hết phiên: bot khách là bot khác, Telegram cấp initData khi mở lại [C: C.7 CLAUDE.md, phải thử máy thật].
- Mở trong Telegram thật trước khi báo xong (cổng kiểm) và chụp ảnh 4 trạng thái.

Thành phần dùng lại (webapp/static/v2/forms.js, 657 dòng): [V]
- Bộ dựng form `create(ctx, cfg)` (forms.js:165) có: chip chọn nhiều (type 'chips', multi: true; ví dụ số phòng ngủ ở pages-forms.js:510 với CLIENT_BEDS), ô tiền (type 'money', moneyParse/moneyFormat/moneyHint: forms.js:26-90), theo dõi thay đổi/dirty (changedNames, updateDirty), lỗi theo trường (showFieldErrors forms.js:248, đọc FieldError {field, reason, error_vi} từ server), banner lỗi, khóa chống gửi lặp (API.newKey), lỗi 401 (setSessionError :350).
- Cấu hình form khách của môi giới (pages-forms.js:~500-545) là bản mẫu gần nhất: budget_min/max, accepted_bedrooms, district/ward... Nhưng khu của bot khách là chọn nhiều trong 6 quận (areas), còn form môi giới là một district + ward + accepted_areas; chip chọn khu đa lựa chọn chưa có component riêng [T: chưa đọc hết forms.js:100-165 xem type 'chips' có dùng cho khu được không; nhiều khả năng dùng được vì chung kiểu chip multi].
- Chưa có: chip chọn 3/5/10 môi giới (là chip đơn, dùng được type 'chips' không multi), chữ 5 ngôn ngữ, hiển thị số ngày còn lại.

Các thông báo ngôn ngữ trong form môi giới đều là tiếng Việt cứng (error_vi): với khách phải trả mã lý do và dịch phía client hoặc lấy từ renter_text.

## Phạm vi ước lượng

Số tệp [ước lượng, chưa viết]:
- Mới: 1 tệp trang v2 (pages-request.js hoặc thêm vào pages-forms.js), 1 mô-đun api khách (webapp/api_renter.py), 1 tuyến trong server.py ROUTES; test chấp nhận.
- Sửa: webapp/server.py (hai token + vai), webapp/static/v2/router.js (nhánh startapp r_, và đường dẫn), api2.js, renter_rules.py (hàm kiểm trường + hàm sửa yêu cầu dùng chung), renter_text.py (kind mới × 5 ngôn ngữ), feat_renter.py (nút web_app + bật cờ), db/renter.py (sửa đồng bộ hàng khách ảo), có thể db/renter_scan.py + db/send_queue.py + feat_renter_dispatch.py (sửa tin còn hàng đợi, báo lại, sửa bài channel), docs/design/ (bản đồ trang). Tổng khoảng 12-15 tệp.
- Cột mới: gần như chắc cần 1-2. Một cột để đánh dấu "bài channel đã cũ" (hoặc dùng so khớp chữ trong bộ nhớ) và có thể một cột đếm số lần sửa (change_count của match_requests đã có, dùng được). Bảng mới: không bắt buộc. Nếu chọn "sửa tin còn hàng đợi" thì cần quyết định cách phân biệt hàng đã gửi và hàng chưa gửi, đã có cột status nên không cần cột mới. Nếu chọn "báo lại môi giới đã báo" thì phải thay chỉ mục duy nhất của send_queue (thêm một cột phiên bản nội dung, ví dụ `rev`) — đó là thay đổi cấu trúc DB.

## Quyết định còn thiếu

Không hỏi lại: mục đã chốt 29/10 và 30/10 (bot chốt ở tin đầu; sửa qua mini app; khách mở bằng bot sale; giữ chỗ lúc bấm Gửi; số môi giới 3/5/10; đóng là đóng và tạo mới chỉ tạm).

### A. Cần chủ dự án quyết (đổi hành vi và chưa có trong tệp quyết định)

A1. Khách đã sửa thì các môi giới đã được báo bản cũ sẽ được cho biết thế nào?
  1) Báo lại cho mọi môi giới đã nhận tin, nói rõ yêu cầu đã đổi.
  2) Chỉ báo cho môi giới đã bấm Gửi hoặc đang có đề xuất (người đã bỏ công); những người chỉ nhận tin thì không.
  3) Không báo ai; môi giới mở trang sẽ thấy yêu cầu mới.
  Đề xuất: 2. Báo người đã bỏ công là cái đáng, tránh làm phiền người chưa động tay; cách 3 để tin cũ nói sai (15 triệu, Sơn Trà) còn nút mở ra trang khác, môi giới bị lừa một lượt. Cách 1 làm phiền người không liên quan. Riêng tin còn trong hàng đợi chưa gửi thì viết lại bằng chữ mới trước khi gửi (xem B1).

A2. Khi khách sửa, môi giới mới khớp có được nhận tin không, và môi giới đã bỏ qua tin cũ thì sao?
  1) Môi giới mới khớp nhận tin như yêu cầu mới; môi giới đã nhận tin bản cũ mà bản mới vẫn khớp được báo lại một lần.
  2) Chỉ môi giới mới khớp nhận; ai đã nhận tin cũ thì không báo lại.
  Đề xuất: 1 nhưng bản mới chỉ báo thêm cho người khớp mà chưa từng nhận, còn người đã nhận thì giữ như A1. Lý do: tránh gửi hai tin cho cùng một người.

A3. Khách được sửa tối đa mấy lần mỗi yêu cầu, và sau đó thì sao? (Cơ chế môi giới-môi giới đang giới hạn 3 lần rồi im lặng với khách.)
  1) 3 lần như luật cũ rồi nói "đóng và tạo mới" bằng 5 ngôn ngữ.
  2) Không giới hạn.
  3) 5 lần.
  Đề xuất: 3 lần, đúng luật hiện có của luồng môi giới (db/match.py:375), dễ giải thích; và chữ báo "hết lượt sửa" bằng ngôn ngữ của khách. Nếu chọn 2 thì phải sửa luật chung và môi giới bị làm phiền.

A4. Giảm số môi giới xuống dưới số đã đề xuất thì sao?
  1) Cho giảm, ai đã đề xuất được giữ; khách thấy dòng "đã có N đề xuất, sẽ không nhận thêm".
  2) Chặn không cho giảm dưới số đã có (ô chọn 3/5/10 bị khóa các mức nhỏ hơn).
  Đề xuất: 2. Khách không thể lấy lại đề xuất đã có, nên cho chọn nhỏ hơn chỉ gây hiểu nhầm; chặn bằng chữ rõ ràng thì đơn giản. 

A5. Tăng số môi giới sau khi đã đủ thì môi giới đã bị bỏ lúc đủ chỗ có được báo lại không?
  1) Có, mở lại cho họ nhận tin (tốn thay đổi cấu trúc hàng đợi).
  2) Không, chỉ môi giới mới khớp từ giờ nhận.
  Đề xuất: 1 nếu A2 chọn "báo lại" (cùng một thay đổi cấu trúc hàng đợi), nếu không thì 2 và nói rõ cho khách "chỉ môi giới mới sau thời điểm này".

A6. Sửa có gia hạn thời hạn 7 ngày không?
  1) Không, hạn giữ nguyên từ ngày tạo.
  2) Có, tính lại 7 ngày từ lúc sửa (tối đa một lần).
  Đề xuất: 1. Sửa không phải đăng lại; gia hạn mở đường để khách sửa liên tục mà không bao giờ hết hạn, đi ngược giới hạn 3 yêu cầu mỗi 7 ngày.

A7. Khách được sửa những trường nào?
  1) Chỉ 4 trường bot đã hỏi: ngân sách, phòng ngủ, khu, số môi giới (cộng ngày dọn vào).
  2) Thêm thú cưng, thời hạn thuê, nội thất, khu loại trừ.
  Đề xuất: 1 cộng ngày dọn vào. Lý do đo được: hai trường pets và excluded_areas hiện không đi vào ghép môi giới cho khách thuê (mục 4), nên cho sửa là hứa suông. Nếu chọn 2 thì phải sửa thêm hàng khách ảo để hai trường đó có tác dụng.

A8. Khách mở màn từ bot bằng cách nào? 
  1) Nút "Sửa yêu cầu" cạnh nút Đóng ở tin /my và /start (khi đã có yêu cầu) và ở tin đã lưu.
  2) Thêm lệnh /edit và nút menu.
  Đề xuất: 1 (đủ 2 chạm; khách không phải nhớ lệnh). Nếu chọn thêm lệnh thì tốn thêm một chút.

A9. Có cho khách sửa khi yêu cầu đã "chosen" (khách đã chọn môi giới) không?
  1) Không; màn chỉ hiện yêu cầu và nút đóng.
  2) Có.
  Đề xuất: 1, vì môi giới được chọn đã nhận SĐT, sửa lúc này vô nghĩa.

### B. Tôi (điều phối) có thể tự áp vì có mặc định hợp lý

B1. Tin còn trong hàng đợi chưa gửi: viết lại nội dung bằng bản mới ngay khi sửa (một hàm: cập nhật payload của hàng queued cùng yêu cầu); hàng nào môi giới không còn khớp thì đánh bỏ. Lý do: không có cách nào để gửi tin sai; chi phí nhỏ, một truy vấn.
B2. Màn sửa không có AI: chỉ form; không tính lượt AI; chỉ chạy kiểm hợp lệ dùng chung với bot (một hàm thuần trong renter_rules.py, bot=web).
B3. Bài channel bảng tin: sửa bài khi nội dung đổi, tối đa một lần mỗi tick 30 giây, lỗi thì bỏ qua và thử lại tick sau (đã có cách sửa bài khi đóng).
B4. Hai token: server nhận cả hai, mỗi tuyến chỉ nhận vai đúng; tuyến khách không chạy note_bot_use. Mặc định an toàn, không đổi hành vi nhìn thấy được.
B5. Mở màn: khách vào thẳng màn sửa yêu cầu (không hub), BackButton ẩn, nút đóng app của Telegram; hết phiên 401 hiện một câu 5 ngôn ngữ "mở lại từ bot".
B6. Sửa chữ "đặt lại 60 phút" trong tin báo thay đổi cho môi giới khi yêu cầu là của khách thuê (không có hạn giữ chỗ).
B7. Chữ giao diện: lấy từ renter_text.py mở rộng thêm kind (bot=web một nguồn); API trả bộ chữ theo language của yêu cầu.
B8. Bật MINIAPP_EDIT_READY chỉ trong cùng commit giao màn (không bật trước, để bot không hứa ra ngoài).
