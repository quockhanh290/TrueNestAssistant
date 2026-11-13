# Đặc tả CB3: khách chọn căn, khai giờ rảnh, môi giới chốt giờ

Gốc đo: main dd08164, 1/11/2026. Quyết định: memory project-cb3-decisions-01-11. Nghiên cứu: booking-research-2026-11-01.md. Thay mục "mở liên hệ ngay" trong spec-compare.md.

## 0. Luồng một câu
Khách tích nhiều căn trên màn so sánh, bấm "Đặt lịch xem N căn", khai giờ rảnh + liên hệ một lần cho cả yêu cầu. Mỗi môi giới có căn được chọn nhận tin, mở màn chốt, chọn một giờ trong các giờ khách rảnh. Lúc đó riêng môi giới ấy nhận tên + liên hệ khách, có khách thật + lịch xem trong app; khách nhận giờ hẹn + liên hệ môi giới.

## 1. Quyết định chủ dự án (không được đổi)
- D1 Chọn theo CĂN, nhiều môi giới, không chọn duy nhất một người.
- D2 Thông tin khách chỉ mở cho đúng môi giới đã chốt giờ, không mở cho ai khác, không mở sớm.
- D3 Xin liên hệ lúc khách gửi giờ rảnh. Trước khi chốt môi giới chỉ thấy căn của mình được chọn + giờ rảnh; không tên, không số, không chữ gốc của khách.
- D4 Sau khi gửi giờ rảnh: khoá sửa yêu cầu, ngừng phát môi giới mới. Khách vẫn thêm căn từ đề xuất đã có, sửa giờ rảnh, đóng yêu cầu. Môi giới đã nhận tin vẫn gửi đề xuất được trong hạn chỗ.
- D5 Giờ rảnh: 7 ngày (hôm nay + 6), 3 buổi, mỗi buổi một chạm; mở ngày để chọn giờ lẻ. Môi giới chọn một giờ cụ thể.
- D6 Báo trước tối thiểu 4 giờ. Hai môi giới chốt cùng một khách phải cách nhau ít nhất 1 giờ, máy CHẶN, giờ xung quanh hiện xám. Một buổi của môi giới gồm mọi căn được chọn của họ, tối đa 5.
- D7 Nhịp tin: "Có N đề xuất" sau 15 phút từ đề xuất đầu, sau đó tối đa 1 tin/3 giờ; không gửi 22:00–07:00 giờ VN (dời tới 07:00); nhắc 1 lần sau 24 giờ nếu chưa chọn căn; 1 tin khi hết hạn; môi giới không được chọn nhận 1 tin khi yêu cầu kết thúc.
- D8 Môi giới chưa chốt: nhắc sau 12 giờ, báo khách sau 24 giờ; môi giới vẫn chốt được nếu giờ còn.
- D9 Mốc 2 giờ: chưa có đề xuất nào thì gửi đúng 1 tin "chưa có đề xuất" kèm nút sửa yêu cầu. Trang kho và nút mời xem kho là LƯỢT RIÊNG, không làm ở đây, không để sẵn nửa vời. Lệch quyết định 29/10 (C3) tới khi có lượt kho.

## 2. Điều phối tự áp (ghi rõ để chủ dự án bác được)
- Giờ yên lặng áp cho mọi tin chủ động tới khách và tin nhắc tới môi giới, gồm cả tin "đã chốt giờ" tới khách. Tin môi giới nhận lúc chốt thì tức thời vì chính họ vừa bấm.
- Tin đóng yêu cầu tới môi giới giữ đúng hành vi hiện có: không xét notify_match (đây không phải lead, họ đã đề xuất).
- Giữ `renter_contact_intents` làm trạng thái theo từng môi giới, thêm bảng căn riêng.
- Khách ngoại quốc: số quốc tế được nhận; `normalize_phone` chỉ nhận số VN.
- Buổi: sáng 09,10,11; chiều 13,14,15,16; tối 18,19. Mỗi ô là một giờ bắt đầu, giờ VN cho mọi ngôn ngữ.
- Nhắc khách trước buổi xem: chưa có quyết định, không làm. Môi giới vẫn được nhắc theo đường lịch xem có sẵn.

## 3. Dữ liệu (`db/renter.py` trong migrate, chạy lại được)
Thêm:
- `renter_shortlist(request_id, broker_id, listing_id, created_at, PRIMARY KEY(request_id, listing_id, broker_id))`.
- `renter_availability(request_id, slot_at REAL, PRIMARY KEY(request_id, slot_at))`. slot_at = dấu thời gian đầu giờ VN.
- `renter_contact_share(renter_telegram_id PRIMARY KEY, phone, created_at)`: số nhận từ nút chia sẻ, chỉ dùng trong 1 giờ.
- `renter_notice_log(request_id, kind, ref, created_at, PRIMARY KEY(request_id, kind, ref))`: chống gửi trùng.

Sửa:
- `renter_requests`: thêm `contact_channel TEXT`, `phone_verified INTEGER DEFAULT 0`, `availability_sent_at REAL`. Cột `phone` giữ giá trị liên hệ.
- `renter_contact_intents`: thêm `listing_count`, `notified_at`, `reminded_at`, `renter_told_at`, `slot_at`, `viewing_id`, `updated_at`. `status` nhận: `pending`, `booked`, `declined`, `cancelled`, `lapsed`.
- `renter_message_queue`: thêm `attempts INTEGER DEFAULT 0`, `next_try_at REAL DEFAULT 0`, `failed_at REAL`.

`chosen` nghĩa mới: khách đã gửi giờ rảnh. `chosen_broker_id` luôn NULL, không dùng. `choose_broker`, `set_phone` cũ để nguyên, không gọi.

## 4. Gửi tin cho khách
Hiện không ai gửi: `renter_message_queue` không có bên gửi, `renter_bot.py` không có job.
- Tệp mới `renter_notify.py`: hàm thuần `plan(now, path=None)` xác định tin đến hạn, ghi vào `renter_message_queue` + `renter_notice_log`; không gọi Telegram.
- Tệp mới `feat_renter_outbox.py`: `renter_tick(ctx)` 30 giây một lần gọi `plan`, rồi gửi các dòng đến hạn bằng bot sale. `renter_bot.py` đăng job này. Bot môi giới không gửi tin cho khách.
- BẪY: dòng kind `renter_request_created` có sẵn trong hàng đợi là của `dispatch_once` (db/renter_scan.py). Bên gửi chỉ đọc kind tiền tố `notice:`, không đụng dòng cũ. `db/renter.py:438` đọc chung phải thêm lọc.
- Gửi lại: `RetryAfter` đặt next_try_at theo Telegram, không tính lần; lỗi mạng tăng attempts, lùi dần, tối đa 5 rồi failed_at; `Forbidden` failed_at ngay, không thử lại. Một dòng lỗi không chặn dòng sau. Tin luôn dựng theo `language` của yêu cầu.
- Trước khi gửi kiểm lại điều kiện còn đúng (ví dụ tin 2 giờ dời tới 07:00 mà đã có đề xuất thì bỏ).

Bảng tin (kind, ref):
| Tin | Điều kiện | ref |
|---|---|---|
| `notice:proposals` | Có căn hiển thị được chưa báo. Lần đầu: ≥15 phút từ đề xuất đầu. Lần sau: ≥3 giờ từ tin trước. N = số căn đang hiện theo offers_page, không tính căn đã ẩn. N=0 không gửi. Nút web_app `/offers/<id>`. **OFFERNEW2 (Khanh 12/11, main a17c07f): N = số căn MỚI thật (renter_offers.offer_stats(after=lần báo đã gửi cuối)), bỏ điều kiện "tổng tăng"; tin chưa gửi thì không xếp thêm.** | số thứ tự |
| `notice:no_offer` | ≥2 giờ từ created_at, chưa có đề xuất, status open. Nút sửa yêu cầu. | `1` |
| `notice:nudge` | ≥24 giờ từ tin proposals đầu, chưa có shortlist. | `1` |
| `notice:expired` | status expired. Không gửi khi khách tự đóng. | `1` |
| `notice:booked` | Môi giới chốt. Giờ, các căn, tên + liên hệ môi giới. | broker_id |
| `notice:declined` | Môi giới từ chối. Không nêu tên. Nút màn so sánh. | broker_id |
| `notice:broker_silent` | Intent pending ≥24 giờ từ notified_at. Không nêu tên. | broker_id |
| `notice:slots_gone` | Mọi giờ rảnh đã qua hoặc dưới 4 giờ, còn intent pending. Nút sửa giờ rảnh. | số thứ tự giờ gửi |
| `notice:viewing_changed` | Môi giới đổi giờ hoặc huỷ sau khi chốt. | viewing_id + scheduled_at |

Chỉ gửi khi yêu cầu chưa closed/expired, trừ `notice:expired`. Giờ VN 22:00–07:00 không gửi, dòng giữ next_try_at = 07:00 kế tiếp. Tính bằng `vntime`, nhận `now` tiêm vào; không đọc đồng hồ trong hàm thuần.

Tin tới môi giới đi `send_queue` trong tiến trình bot môi giới: `renter_viewing_ask` (sau khi khách gửi), `renter_viewing_nudge` (12 giờ, ngoài giờ yên lặng), đặt trong `feat_renter_dispatch.dispatch_tick`. Môi giới có `_lead_refusal` (khoá) thì không nhận; intent của họ không tạo.

## 5. Màn so sánh (`/v2/offers/<id>`)
- Chọn theo căn ở cả hai kiểu xem: mỗi căn một ô tích. Bỏ chọn theo khối môi giới.
- Nút đáy: "Đặt lịch xem N căn" (khoá chữ mới 5 tiếng, thay `btn_contact_n`). N=0 không có nút. Bấm: lưu shortlist rồi sang `/v2/schedule/<id>`. Không nói gì với ai ở bước này.
- `POST /api/renter/offers/{request}/shortlist` body `{"keys":[mã căn]}`, thay tuyến `/contact`. Một mã lạ từ chối cả danh sách. Lặp mã tính một. Dùng mã `kind='home'` có sẵn ở `renter_offer_codes`. Thay toàn bộ shortlist nhưng không bỏ được căn của môi giới đã `booked`.
- Ở `chosen`: màn so sánh vẫn chọn được, nút `btn_offers` vẫn hiện trong `_open_view`; `btn_edit_request` ẩn. `selectable` không tắt ở chosen. Căn đã gửi hiện nhãn trạng thái: chờ môi giới / đã hẹn + giờ / môi giới từ chối.

## 6. Màn khai giờ (`/v2/schedule/<id>`, startapp `av_<12hex>`)
Mẫu: ui/mock-cb3-2026-11-01/schedule.html (chủ dự án duyệt 1/11). Cấu trúc: tóm tắt "N căn của M môi giới"; 7 dòng ngày, mỗi dòng 3 nút buổi, `›` mở giờ lẻ; khối liên hệ; nút đáy "Gửi lịch rảnh".
- Nút buổi có ba trạng thái: trống, chọn cả, chọn một phần. Chạm buổi bật tắt cả buổi. Ô dưới 4 giờ nữa hoặc đã qua thì khoá; buổi hết ô thì khoá. Ô đã có môi giới chốt: khoá, hiện dấu đã hẹn.
- Liên hệ: chọn kênh `phone`, `zalo`, `whatsapp`, `telegram`. Ô nhập theo kênh. Nút "Dùng số Telegram" qua `platform.js` khi `isVersionAtLeast('6.9')`, không có thì ẩn, vẫn gõ tay được. Sau khi gửi xong, màn sửa chỉ hiện giờ rảnh + liên hệ đã che.
- `renter_rules.clean_contact(channel, value)`, một hàm cho bot và web: phone/zalo/whatsapp: `normalize_phone` trước, không ra thì nhận `+` + 8–15 chữ số; telegram: `@name` hoặc username từ initData. Sai thì trả lỗi trường, không lưu gì.
- `GET /api/renter/schedule/{request}`: ngày, ô, trạng thái ô, tóm tắt shortlist, liên hệ đã che, số đã chia sẻ còn hạn (chỉ của chính khách).
- `POST /api/renter/schedule/{request}` body `{"slots":[ts],"channel":..,"contact":..}`. Một giao dịch `BEGIN IMMEDIATE`: kiểm chủ yêu cầu, status open/proposed/chosen, shortlist khác rỗng, ≥1 ô hợp lệ, ô trong 7 ngày + ≥4 giờ, liên hệ hợp lệ; ghi availability, phone, status `chosen`, `availability_sent_at`, tạo intent `pending` cho từng môi giới có căn trong shortlist chưa có intent, xếp `renter_viewing_ask` chỉ cho intent mới. Lỗi thì không dòng nào đổi. Gửi lại chỉ sửa giờ rảnh và thêm môi giới mới; ô đã booked luôn giữ; môi giới cũ không nhận tin lại. Intent `declined` không tạo lại.
- Nút chia sẻ số: bot sale thêm handler `filters.CONTACT` TRƯỚC `on_media` (hiện `~filters.TEXT` nuốt mọi loại tin). Chỉ nhận khi `contact.user_id == from.id`, ghi `renter_contact_share`, phone_verified=1 nếu dùng số đó, không trả lời trong chat. Trang đọc lại GET tối đa 3 lần cách 1 giây, không có thì mời gõ tay.
- Bốn trạng thái: tải, lỗi mạng, hết phiên, rỗng (chưa có shortlist: dẫn về màn so sánh). Thêm trạng thái khoá khi closed/expired.

## 7. Màn môi giới chốt (`/v2/pick/<id>`, startapp `pk_<12hex>`)
Mẫu: ui/mock-cb3-2026-11-01/pick.html (chủ dự án duyệt 1/11; ô xám chú thích "giờ này không chọn được", không nói vì sao). Role broker, ký `BOT_TOKEN`. Quyền: có intent (request, broker). Không intent trả 404 giống không tồn tại.
- `GET /api/renter-viewing/{request}`: chỉ căn của chính họ trong shortlist (tiêu đề của họ), ô rảnh theo ngày, trạng thái ô: `free`, `too_soon`, `taken`. KHÔNG trả tên, liên hệ, chữ gốc, ngân sách ngoài trường đã có ở tin lead, số môi giới khác hay căn của họ. Ô `taken` không nói ai. Không có ô chọn được thì hiện câu rỗng + nút Từ chối.
- `POST /api/renter-viewing/{request}/confirm` body `{"slot_at":ts}`: nút đáy "Xác nhận <thứ ngày giờ>", phụ "Từ chối". Trong `BEGIN IMMEDIATE`: status chosen, intent pending, ô thuộc availability, ≥4 giờ, cách mọi intent booked của yêu cầu ≥3600 giây (đúng 1 giờ được phép). Thua đua: 409 `slot_taken`, trang tải lại ô, không mở gì. Thắng: intent `booked` + slot_at. Sau đó tạo khách qua `client_rules.find_duplicate_clients` + `clients.create_client(name, phone, ...)` như `booking_pending_viewing`, tạo viewing `scheduled` qua `schedule_viewing` với `listing_ids`, ghi viewing_id. Tạo khách/lịch lỗi thì trả intent về pending, không lộ thông tin, báo lỗi. Trả về tên + liên hệ + kênh để hiện ngay, xếp `notice:booked`.
- Kênh không phải số (`telegram`, Zalo bằng tên): `phone` của khách để trống, ghi vào ghi chú khách.
- `schedule_viewing`: thêm tham số `max_listings=VIEWING_MAX_LISTINGS`, đường này truyền 5. Mặc định không đổi. `db/viewings.py`, write_core chỉ thêm.
- `POST .../decline`: `showConfirm`, intent `declined`, xếp `notice:declined`.
- Không tạo `share_bookings`. Không dùng đường `/s/` (mở số ngay lúc đặt, trái D2).

## 8. Sau khi chốt
- Môi giới huỷ hoặc đổi giờ ở đường lịch xem có sẵn (bot và web đều đi write_core): thêm móc chung trong `close_viewing`, `reschedule_viewing`, `decline_viewing`: viewing có trong intent thì xếp `notice:viewing_changed`; huỷ/từ chối: intent `cancelled`, ô mở lại. Đổi giờ: cập nhật slot_at, không ép khoảng cách, báo khách.
- Khách huỷ một hẹn: `POST /api/renter/schedule/{request}/cancel` body `{"key":mã môi giới}`, `showConfirm`: viewing cancelled qua write_core, intent `cancelled`, môi giới nhận tin. Môi giới không nhận thêm thông tin.
- Khách đóng yêu cầu: `close_request_for` huỷ mọi hẹn tương lai và báo các môi giới đó một tin, không gộp với tin không được chọn.

## 9. Kết thúc yêu cầu
- `expire_requests` gồm `chosen`. Có hẹn tương lai thì chưa hết hạn: hết hạn = max(expires_at, giờ hẹn muộn nhất + 1 ngày).
- `sync_closed` hiện chỉ xét open/proposed: mở rộng `chosen`, cùng luật hẹn tương lai. `match_requests` tự đóng sau 7 ngày nên có thể đóng trước; không được xoá số hay huỷ hẹn trong trường hợp đó.
- Xoá phone, contact_channel ở `_finish`, `expire_requests`, `sync_closed` mọi trạng thái. Số trong dòng `clients` của môi giới đã chốt giữ nguyên. `renter_contact_share` xoá sau 1 giờ.
- Tin không được chọn: `_close_notice_rows` hiện lọc theo `chosen_broker_id`, đổi sang loại môi giới có intent `booked`. Vẫn một lần nhờ `close_notified_at`. Tin cho khách ảo vẫn không có.

## 10. Khoá sửa
`edit_status` đã trả `chosen`; `save_shortlist` không đổi status. `set_max_brokers` đi qua `edit_request` nên khoá theo. `close_request_for` mở ở chosen. Web và bot dùng cùng hàm. Thêm kiểm: PUT sửa yêu cầu ở chosen trả not_editable, kể cả khi trang đã mở từ trước.

## 11. Tệp được sửa (danh sách đóng)
Mới: `renter_notify.py`, `feat_renter_outbox.py`, `renter_schedule.py` (luật mục 5–9), `webapp/static/v2/pages-schedule.js`, `webapp/static/v2/schedule.css`.
Sửa: `renter_bot.py`, `feat_renter.py`, `feat_renter_dispatch.py`, `renter_offers.py`, `renter_rules.py`, `renter_text.py`, `db/renter.py`, `db/renter_owner.py`, `db/renter_scan.py` (chỉ lọc kind nếu cần), `db/match.py` (chỉ `_close_notice_rows`), `db/write_core.py`, `db/viewings.py` (chỉ thêm), `webapp/api_renter.py`, `webapp/server.py`, `webapp/static/v2/api2.js`, `webapp/static/v2/platform.js`, `webapp/static/v2/router.js`, `webapp/static/v2/index.html`, `webapp/static/v2/pages-offers.js`, `webapp/static/v2/offers.css`, `tests/test_backend_hardening.py`, `docs/design/navigation-2026-10-17.md`.
Không sửa: `bot.py`, `feat_intake.py`, `feat_match.py`, `tests/acceptance/`, `webapp/share.py`, trang `/s/`.

## 12. Bài kiểm phải giữ
- Chạm: trang danh sách → căn → giờ → gửi vượt 2 chạm là ngoại lệ, ghi bản đồ trang cùng lý do như COMPARE.
- CLAUDE.md: màu qua token, không hex; không fetch ngoài api; nút đáy tự vẽ; bốn trạng thái; chụp 390px sáng tối, có bàn phím mở.
- Chữ ru/zh/ko dịch ngược mù ở cổng.

## 13. Ngoài phạm vi
Trang kho, nút mời xem kho, tin rẻ hơn, nhắc khách trước buổi xem, nút đổi giờ một chạm từ phía khách (khách đổi giờ bằng cách huỷ rồi khai lại theo 13d), lịch ICS.

## 13b. Chốt sau vòng test (điều phối 1/11, thắng mọi câu trái nghĩa ở trên)
- Đường dẫn đúng: `write_core.py` ở gốc, không phải `db/write_core.py`. `db/renter.py:435` đã có tham số `kinds`, dùng nó, không thêm lọc mới.
- `notice:no_offer`: status open hoặc proposed (bắc cầu đổi open thành proposed ở `db/renter.py:329`), không có căn nào được đề xuất.
- Zalo/WhatsApp chỉ nhận số. Kênh duy nhất không phải số là `telegram`: nhận `@name`, ô trống thì lấy username từ initData, không có thì lỗi trường.
- Ghi chú liên hệ vào khách qua `update_client` sau `create_client`.
- Tạo khách lúc chốt: tìm trùng CHỈ theo số trùng khít sau chuẩn hoá của mục 6, gồm số quốc tế. Không dùng nhánh theo tên của `find_duplicate_clients` (nó gộp người khác trùng tên và bỏ sót số quốc tế). Không có số thì tạo khách mới.
- Móc mục 8 đặt ở `close_viewing` (outcome cancelled) và `reschedule_viewing`. `decline_viewing` chỉ chạy với pending rồi gọi `close_viewing`. Outcome done, no_show: không tin, intent giữ `booked`.
- Không được chọn: loại mọi môi giới có intent từng có `viewing_id`, kể cả đã `cancelled`. Họ chỉ nhận tin huỷ hẹn, tổng đúng một tin.
- `feat_renter_dispatch.py` dựng nút riêng `/pick/<id>` cho `renter_viewing_ask`, không dùng nút `/xbroker/`.
- Một môi giới tối đa 5 căn trong shortlist: quá thì `POST /shortlist` từ chối cả danh sách, lỗi `too_many_homes`, không đổi gì.
- `POST /shortlist` rỗng hợp lệ: xoá các căn chưa booked. `POST /schedule` với shortlist rỗng bị từ chối.
- Mọi môi giới trong shortlist bị khoá: `POST /schedule` trả `no_broker`, không dòng nào đổi.
- `notified_at` ghi trong giao dịch tạo tin. Tin `renter_viewing_ask` đi ngay, không theo giờ yên lặng; `renter_viewing_nudge` theo giờ yên lặng.
- `match_requests` đóng khi yêu cầu khách còn `chosen`: hoãn tin không được chọn tới khi yêu cầu khách kết thúc. Môi giới pending vẫn chốt được.
- `POST /schedule` lần sau được bỏ `channel`, `contact`: giữ liên hệ đã lưu. Gửi kèm thì thay, kiểm như lần đầu. Lần đầu bắt buộc có.
- `offers_page` giữ `contacted`, `summary.contacted`: nghĩa mới là môi giới có intent khác `declined`; thêm `viewing_state`, `viewing_at`.
- Khoảng cách 1 giờ giữa hai môi giới chỉ áp lúc chốt (mọi ô là giờ tròn). Đổi giờ không ép, ô quanh giờ mới tự xám.
- Hợp đồng JSON ở đầu `tests/acceptance/cb3/cb3_harness.py`, hợp đồng DOM ở đầu `test_cb3_ui.py` là chuẩn cho tên trường.
- Mẫu nằm ở `D:\TrueNest\TrueNestAssistant\ui\mock-cb3-2026-11-01\`, không có trong cây làm việc.

## 13c. Chốt sau cổng vòng 4 (cổng 1/11, thắng mọi câu trái nghĩa ở trên; test: `tests/acceptance/cb3/test_cb3_gate_r4.py`)
- Chữ tin khách: mỗi loại một khoá riêng trong `renter_text`, đủ 5 tiếng, không hai loại trùng chữ: `notice_proposals` {n}, `notice_no_offer`, `notice_nudge`, `notice_expired`, `notice_booked` {details}, `notice_declined`, `notice_broker_silent`, `notice_slots_gone`, `notice_viewing_changed` {at}, `notice_viewing_cancelled` {at}.
- Giờ trong tin và nhãn dạng `HH:MM dd/mm` giờ VN.
- `notice:nudge` có nút màn so sánh. `notice:expired` không có nút sửa yêu cầu.
- Huỷ hẹn vẫn là kind `notice:viewing_changed`, phân biệt bằng payload, dùng chữ `notice_viewing_cancelled`, nêu giờ đã huỷ.
- ref của `notice:viewing_changed` là số thứ tự thay đổi của viewing, thay `viewing_id + scheduled_at`: đổi qua lại hoặc đổi rồi huỷ đều báo khách.
- Khách tự huỷ hẹn thì khách không nhận tin huỷ.
- `notice:slots_gone`: một tin cho mỗi lần gửi giờ, tick lặp không sinh tin mới; ref vẫn là số thứ tự `1`, `2`.
- Giờ yên lặng kiểm cả lúc gửi trong `renter_tick`: mọi đường xếp hàng, gồm đổi giờ, huỷ hẹn và lần gửi lại, không đi trong 22:00–07:00.
- Trước khi gửi tin đã dời: nudge bỏ nếu đã có shortlist; broker_silent bỏ nếu intent hết pending; slots_gone bỏ nếu đã có giờ dùng được; proposals dựng N lúc gửi, N=0 thì bỏ; viewing_changed chỉ gửi tin mới nhất của viewing đó.
- Tin tới môi giới khi khách huỷ hẹn hoặc đóng yêu cầu: `BROKER_VIEWING_TEXT["cancelled"]` {at}, không nút `/xbroker/`, không tên, không số.
- `renter_viewing_ask`, `renter_viewing_nudge` đã xếp hàng mà yêu cầu không còn `chosen` hoặc intent không còn pending thì bỏ lúc gửi. `queue_viewing_nudges` chỉ xét yêu cầu `chosen`. Thêm `db/send_queue.py` vào danh sách đóng mục 11.
- Chốt hỏng ở bất kỳ bước nào sau khi giành giờ: không còn dòng khách mới, không còn viewing, intent về pending, không tin; khách môi giới đã có từ trước giữ nguyên.
- Màn so sánh tích sẵn căn trong shortlist (`in_shortlist` mỗi căn), trừ căn đã mất; nút đáy đếm cả các căn đó. `POST /shortlist` vẫn là thay toàn bộ.
- Bỏ hết căn của môi giới pending: intent `cancelled`, không tin ngay, không nhắc, confirm trả 409 `not_available`; họ nhận tin không được chọn khi yêu cầu kết thúc.
- Thêm lại căn của môi giới ấy rồi gửi giờ: intent `cancelled` chưa từng có `viewing_id` về `pending`, xếp một `renter_viewing_ask` mới. Intent đã có `viewing_id` không mở lại.
- Nhãn căn: chỉ căn trong shortlist có `viewing_state`; màn hiện `offer_viewing_pending`, `offer_viewing_booked` {at}, `offer_viewing_declined`, chữ do máy chủ dựng.
- Màn khai giờ chỉ gửi ô trạng thái `free`; ô booked do máy chủ giữ.
- Khách huỷ hẹn ở màn khai giờ: `GET schedule` thêm `bookings` [{`key`, `broker_name`, `broker_phone`, `slot_at`}]; DOM `[data-booking=key]`, `[data-cancel-booking=key]`, hỏi lại bằng `showConfirm` chữ `schedule_cancel_confirm`, nút `schedule_cancel_booking`.
- Lỗi trên màn: `[data-schedule-error]`, `[data-pick-error]`, `role=alert`, chữ `schedule_error_contact`, `schedule_error_no_broker`, `schedule_error_send`, `pick_error_confirm`, `pick_error_decline`; giữ nguyên điều đã nhập.
- Màn chốt mở lại khi intent hết pending hoặc yêu cầu không còn `chosen`: `[data-pick-state=closed]`, chữ `pick_closed`, không nút. Tên và số vẫn xem ở khách của môi giới.
- `/api/viewing/{viewing}/cancel` và `/reschedule` trả lại `idempotent=True`. `KeyedHttp` trong `cb3_harness.py` tự gửi khoá như điện thoại.

## 13d. Hẹn lại và tin huỷ ban đêm (chủ dự án quyết 1/11, thắng mọi câu trái nghĩa ở trên, kể cả 13c)
- Khách huỷ hẹn rồi đổi ý: gửi lại giờ rảnh (`POST /schedule`, được bỏ liên hệ) đưa intent `cancelled` do khách huỷ về `pending`, xoá `slot_at`, `viewing_id`, `reminded_at`, `renter_told_at`, ghi lại `notified_at`; môi giới nhận đúng một tin hỏi mới.
- Thêm cột intent `cancelled_by` (`renter`, `broker`), `reopen_count`, `client_id`. Môi giới tự huỷ thì không mở lại, khách không hỏi lại được.
- Mỗi môi giới được hỏi lại tối đa 1 lần trên một yêu cầu, gộp cả đường hẹn lại và đường bỏ rồi thêm căn của 13c. Quá hạn: intent giữ `cancelled`, không tin, `POST /schedule` vẫn 200 kèm `rebook_refused` là số môi giới bị từ chối; màn hiện chữ `schedule_rebook_limit` trong `[data-schedule-error]`.
- Liên hệ đã mở giữ nguyên: dòng khách của môi giới không xoá; tin hỏi và màn chốt lần sau vẫn không có tên, số, chữ gốc (D3).
- Chốt lại dùng lại `client_id` đã lưu, kể cả kênh telegram, không tạo khách trùng. Khách đổi số khi gửi lại thì số mới chỉ vào dòng khách lúc môi giới chốt lại (D2).
- `send_queue` có chỉ mục duy nhất: hỏi lại, nhắc lại, huỷ lần hai đưa dòng cũ cùng kind về `queued` với payload mới, không chèn dòng thứ hai.
- ref của `notice:booked`, `notice:declined`, `notice:broker_silent` thêm `:<reopen_count>` khi `reopen_count` > 0; lần đầu giữ nguyên `broker_id`.
- Môi giới có `client_id` không nhận tin không được chọn, kể cả khi intent đang pending (nối tiếp 13b).
- Tin khách huỷ hẹn hoặc đóng yêu cầu tới môi giới (`renter_viewing_cancelled`) đi ngay cả 22:00–07:00, ngoại lệ của giờ yên lặng. Mọi tin chủ động tới khách, kể cả `notice:viewing_changed`, và tin nhắc tới môi giới vẫn dời 07:00.
- `renter_viewing_ask` vẫn đi ngay theo 13b, kể cả tin hỏi lại ban đêm: đây là tin trả lời việc khách vừa làm, không phải tin nhắc.
- Khách tự huỷ thì không xếp `notice:viewing_changed` về chính khách: màn đã báo kết quả. Chỉ móc từ phía môi giới mới báo khách.
- Chốt lại không xoá chỗ môi giới đã sửa trên dòng khách: khách gửi lại cùng số hoặc cùng tài khoản telegram thì số, tên, ghi chú của dòng khách giữ nguyên.
- Khách đổi số thật (khác số khách đã giao ở lần chốt trước) thì số mới vào cột số lúc chốt lại; ghi chú của môi giới vẫn giữ.
- Kênh telegram: ghi chú thêm dòng `Telegram: <tài khoản>` nếu dòng đó chưa có, không thay chữ cũ; đổi tài khoản thì thêm dòng mới.
- `db/send_queue.enqueue` chỉ đưa dòng cũ về `queued` cho `renter_viewing_ask`, `renter_viewing_nudge`, `renter_viewing_cancelled`; mọi kind khác giữ luật cũ: đã có dòng (kể cả đã gửi) thì không xếp lại, trả False, payload không đổi.

## 14. Thử máy thật
Nút `requestContact`; tin liên hệ có tới bot sale; chạm chip 390px; cuộn đụng vuốt; hai bot cùng initData; giờ hiển thị cho khách nước ngoài; bot sale chạy thật cần token + channel.
