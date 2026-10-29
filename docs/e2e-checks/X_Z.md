# Đặc tả phép kiểm họ X (liên môi giới) và Z (lỗi và nhập sai)

Nguồn: `docs/reviews/e2e-sim-plan-2026-10-25.md` (mục 2.10, 2.11, 4, 5, 8), đặc tả `docs/design/xbroker-v1-spec-2026-10-21.md`
(H1-H16, N1-N10) và mã sản phẩm của cây này (trạng thái XB0: chưa có đồng bộ nhu cầu). Mã kiểm: `scripts/e2e/scenarios/x.py`, `z.py`.
Nhãn: [CỨNG] = `Checks.hard` (đỏ); [THIẾU] = `Checks.missing` (đỏ, câu bắt đầu "THIẾU SẢN PHẨM:"); [MỀM] = `soft`; [QS] = `qs` (chỉ ghi nhận).
Nhãn bằng chứng trong báo cáo: đã xác minh (chạy thật, thấy số) / thiếu bằng chứng / chưa kiểm.

## Quy ước chung
- Không gọi mạng thật, không chạm `broker_bot.db`. Mỗi mã dựng lại DB sạch (Simulation) và đồng hồ giả (thứ Hai 26/10/2026 07:00 VN).
- Họ X dựng `World` (x.py): MG-A = người đăng (broker seed, **gói Max**, xưng "anh", 10 tin submitted, các tin seed bị đưa về "rented" để khách không khớp kho của chính A, nên màn khớp là màn "không có tin" có nút Đăng lên nhóm); MG-X (Max, "chị", 3 tin hợp có ảnh + 1 tin sai quận + 1 tin 4PN); MG-F (gói free, "anh", 1 tin hợp); MG-N (Max, chỉ có tin 1PN, không hợp). Nhóm môi giới là chat -1001234500.
- Tin chỉ được xếp hạng khi có ≥1 ảnh (`db/matching.py:352 is_sendable`); tin của người đăng không cần ảnh (chỉ cần ≥10 tin submitted cho `can_broadcast`).
- `FakeBot` không có `edit_message_text` nên sửa tin nhóm bị nuốt; x.py gắn tạm một hàm ghi vào outbox với loại `gedit` (không sửa harness chung).
- Trình duyệt (Z1, Z5, Z6, Z13): Chromium 390 px, initData có chữ ký thật (không dùng `?demo=1`, vì runner đặt `WEBAPP_DEV=0`); mọi yêu cầu ngoài máy cục bộ bị huỷ. Gọi bot (asyncio.run) xong rồi mới mở trình duyệt.
- Xưng hô: người nhận "chị" không được thấy chữ "Anh" (trừ "anh em"), kiểm bằng regex `\b[Aa]nh\b(?! em)`.

## MÂU THUẪN với kế hoạch (chủ dự án cần quyết)
1. **MG-A là Pro nhưng đăng nhóm cần Max.** Kế hoạch 2.10 để MG-A Pro đăng; `bot.py:1343` đòi tính năng `broadcast` = Max (`db/gate.py` FEATURE_TIER). X1 dựng A là Max và thêm phép kiểm: Pro bấm đăng bị chặn bằng câu "Match liên broker là tính năng Max", không có tin ra nhóm. Nếu kế hoạch đúng thì sản phẩm sai, và ngược lại.
2. **X3 "nút cũ -> đã hết giờ".** Sau khi tick xoá hàng slot, nút cũ nhận "chưa giữ slot" (`db/match.py` kind `no_slot`), còn "Hết giờ rồi ạ" (`slot_expired`, 410) chỉ ra ở khoảng giữa phút 60 và lần tick kế tiếp. X3 kiểm cả hai: 410 trước tick (CỨNG), "hết giờ" sau tick (THIẾU).
3. **H14 = B (Pro và Max không giới hạn)** mâu thuẫn `db/trial.py check_trial`: chỉ Max là không giới hạn, Pro còn đếm 3 lượt; `/api/xbroker` trả `required_tier:"max"`.
4. **Kết nối (H8, X5).** Kế hoạch coi "Kết nối" là bước của luồng, nhưng không có nút nào sinh ra `mresp:connect:` (`feat_match.py:328-356` chỉ có "Nhắn tin"). Cả ba trình xử lý còn bị lỗi tách chuỗi (xem dưới).

## THIẾU SẢN PHẨM / LỖI sản phẩm đã đọc mã, kèm vị trí
| # | Mô tả | Vị trí | Mã kiểm |
|---|---|---|---|
| 1 | Sửa nhu cầu khách không chạm `match_requests` (không đồng bộ tin nhóm, người giữ slot, dòng nhu cầu, đếm 3 lần, N8) | `db/clients.py` (không có gọi nào), `match_requests` không có cột snapshot/đếm | X4 [THIẾU] |
| 2 | Đóng yêu cầu chỉ sửa tin nhóm, không báo người giữ slot/người đã đề xuất | `feat_match.py:538 match_request_close` | X6 [THIẾU] |
| 3 | Chuyển tin qua bot vẫn chạy sau khi đóng | `feat_match.py:1105 match_relay_prompt`, `1160 _handle_relay_message` | X6 [THIẾU] |
| 4 | Lỗi tách ":" ở Kết nối/Đồng ý/Từ chối: mã yêu cầu `mr:<hex>` chứa ":" nhưng bộ xử lý đòi đúng 4 (connect) hoặc 3 (accept/decline) phần -> im lặng, không ghi đồng ý | `feat_match.py:1208-1235, 1258-1275, 1284-1290`; định tuyến `bot.py:1370-1375` | X5 [CỨNG] |
| 5 | Không có nút "Kết nối" ở màn phản hồi | `feat_match.py:328-356 _responses_text_kb` | X5 [THIẾU] |
| 6 | Câu từ chối cố định chữ "Anh" gửi cả cho người "chị" (công nợ, hạn chế, chưa giữ slot) | `db/match.py:771 REFUSAL_TEXT_VI` và các khoá cạnh nó | X3, X7 [CỨNG] |
| 7 | Không trừ lượt dùng thử khi đề xuất; hết lượt vẫn giữ được slot; Pro không "không giới hạn" | `webapp/api.py:1117 submit_propose`, `1106 hold_xbroker_slot`, `db/trial.py check_trial` | X8 [THIẾU] |
| 8 | Bước nhập giá: câu lỗi không có nút thoát; "-5tr" được lưu thành 5.000.000 | `feat_listings.py:1248 _handle_edit_answer` (`reply_text(err)` không markup), `_validate_edit` | Z8 [CỨNG] |
| 9 | Dán bài mới khi đang chờ nhập giá: giá lấy từ bài dán (15tr) ghi đè tin đang sửa | `bot.py on_text` nhánh `editing` | Z10 [CỨNG] |
| 10 | Không có handler cho sticker, voice, document, location, video_note | `bot.py:1546-1583 main()` | Z9 [THIẾU] |
| 11 | Nút cũ không còn đích: 4/11 cách bấm im lặng, 1 không `answer()`, 1 không có nút thoát | `feat_match.py` (view/close/msg trả im lặng), `bot.py on_callback` nhánh cuối | Z4 [CỨNG] |
| 12 | Lỗi ảnh không có `error_vi`; byte rác khai báo image/jpeg vẫn được lưu 201 | `webapp/server.py:500-533 _upload_photo`, `photos.store_photo_bytes` | Z12 |

---
# Họ X

## X1 Đăng nhu cầu lên nhóm
- **Dựng:** World; khách 2PN, quận 1 trong danh mục, giá 8tr-13tr, mức "Bình thường"; tin của A không khớp.
- **Bước:** A chạm thẻ khách (`client:<id>:0:a:a`) -> `client:match:<id>` -> nút "Đăng lên nhóm" (3 chạm); sau đó bấm đăng lại; rồi hạ A xuống Pro và đăng khách thứ hai.
- **Phép kiểm:** [CỨNG] ≤3 chạm; đúng 1 tin ra nhóm có dòng "2PN Hải Châu 8tr-13tr" và "Bình thường", không có tên/SĐT khách, không có SĐT A; đúng 1 hàng `match_requests` (open, đúng broker/khách/tóm tắt, có `group_message_id`); xác nhận cho A có "báo anh ngay"; X (chị) nhận đúng 1 tin lead có "của chị!", liệt kê căn hợp, không liệt kê căn sai quận/4PN, nút Đề xuất ngay mở `/xbroker/<mr>`; F nhận 1 tin có "Anh còn 3 lượt dùng thử"; N và A không nhận; đăng lần 2 không tạo yêu cầu/tin nhóm; Pro đăng bị chặn (không tin nhóm, không hàng mới). [QS] câu chặn của Pro.
- **Phép bẻ:** tắt bộ lọc cứng của kho (N sẽ nhận lead); bỏ kiểm Max (Pro đăng được); `can_broadcast` bỏ chặn trùng (hàng thứ hai).

## X2 Nhận lead, giữ slot, đề xuất
- **Dựng:** như X1, đã đăng.
- **Bước:** X trả lời tin nhóm (đường bot thật `on_group_reply`) -> GET `/api/propose/<mr>` -> POST tin sai quận -> POST tin của F -> POST 2 tin hợp -> chạy hàng đợi thông báo -> POST lại.
- **Phép kiểm:** [CỨNG] hàng `match_responses` tạo đúng lúc, `listing_ids=[]`; tin riêng "Chị đã giữ slot" + "60 phút"; nhóm nhận câu "tin nhắn riêng"; danh sách web đúng 3 tin hợp (không có sai quận/4PN), điểm giảm dần, `slot_minutes_left` 59-60; tin sai quận -> 422 `no_eligible` với đúng câu "Không có tin nào đạt tiêu chí cứng của lead."; tin của F -> 404 `not_found`; 2 tin hợp -> 200, DB lưu đúng thứ tự; A nhận đúng 1 tin "(1/3)" có tên khách và nút `mresp:view:<mr>`; đề xuất lại không báo A lần nữa.
- **Phép bẻ:** `_passes_hard` luôn True (đã chạy, đỏ vì danh sách có 5 tin, tin sai quận được lưu).

## X3 Hết 60 phút không đề xuất
- **Dựng:** X giữ slot qua web (`/api/xbroker/<mr>/hold`).
- **Bước:** tick +59 phút -> +2 phút (phút 61) POST đề xuất -> tick -> tick +1 phút -> F giữ slot -> X chạm nút cũ.
- **Phép kiểm:** [CỨNG] phút 59 không nhả, không báo; phút 61 trước tick: 410 `expired` có "Hết giờ"; sau tick: đúng 1 tin cho X ("Hết 60 phút", "chị chưa gửi đề xuất", có dòng nhu cầu, không chữ Anh), hàng slot bị xoá, nhóm nhận đúng 1 "Slot vừa mở lại", tick lần hai không báo lại, F giữ được slot; nút cũ bị từ chối (403/410). [THIẾU] câu nút cũ nói "hết giờ"; [CỨNG] câu từ chối không có "Anh" gửi "chị".
- **Phép bẻ:** đổi hằng `SLOT_HOLD_SECONDS` lên 7200 (phút 61 vẫn giữ, đỏ ở bước 410).

## X4 Sửa nhu cầu 4 lần sau khi đăng
- **Dựng:** đã đăng, X đang giữ slot.
- **Bước:** `PUT /api/client/<id>` bốn lần cách nhau 6 phút (ngân sách 14tr; thêm 3PN; thú cưng; ngân sách 15tr), tick sau mỗi lần.
- **Phép kiểm:** [CỨNG] mỗi lần 200 và hồ sơ khách lưu đúng; lần 4 không tự đóng yêu cầu. [THIẾU] lần 1-3: tin nhóm được sửa kèm "✏️ Đã cập nhật nhu cầu", người giữ slot nhận "đặt lại đủ 60 phút", dòng nhu cầu của yêu cầu có "14tr"/"3PN"; lần 4: A nhận N8 có nút "🔁 Đóng và mở yêu cầu mới".
- **Phép bẻ:** khi sản phẩm có đồng bộ: bỏ `touch` thời hạn slot (đỏ ở "đặt lại đủ 60 phút").

## X5 Xem phản hồi, nhắn qua bot, Kết nối
- **Dựng:** X đã giữ slot và đề xuất 1 tin.
- **Bước:** A `mresp:view` -> `mresp:msg` + gõ tin -> X `mresp:back` + trả lời -> N (chưa phản hồi) thử nhắn -> A `mresp:connect:<mr>:<X>` (gõ tay, vì không có nút) -> X `mresp:accept:<mr>`.
- **Phép kiểm:** [CỨNG] màn phản hồi có nút nhắn tới X, có dòng "2PN Hải Châu 11tr", không lộ SĐT; X nhận đúng 1 tin chuyển tiếp "(qua TrueNest)" có nút Trả lời, không lộ SĐT/username/tên khách; luồng ghi 1 tin; A nhận trả lời; N không nhắn được; `requester_consent=1` sau Kết nối; X nhận lời mời có nút Đồng ý; `responder_consent=1`; mỗi bên nhận 1 thẻ liên hệ, thẻ của A có SĐT của X (SĐT chỉ lộ sau khi cả hai đồng ý). [THIẾU] nút "Kết nối" trên màn phản hồi.
- **Phép bẻ:** khi lỗi 4 được sửa: làm `set_match_consent` coi một bên đồng ý là đủ (thẻ liên hệ lộ sớm, đỏ ở số thẻ sau chỉ một đồng ý).

## X6 Chủ đóng yêu cầu
- **Dựng:** X giữ slot, F đề xuất.
- **Bước:** X chạm đóng (không phải chủ) -> A đóng -> API hold/propose -> N reply nhóm -> A bấm nút nhắn cũ.
- **Phép kiểm:** [CỨNG] người lạ không đóng được; sau đóng: `status=closed`, `closed_reason=closed_by_owner`; một lần sửa tin nhóm bắt đầu "✅ ĐÃ ĐÓNG" đúng `message_id`; A nhận "Em đã đóng yêu cầu"; đề xuất 410 với đúng câu "Yêu cầu này đã đóng rồi ạ."; giữ slot 410; reply nhóm nhận đúng câu đó; yêu cầu không mở lại sau tick, hồ sơ khách không đổi. [THIẾU] X và F mỗi người nhận đúng 1 tin "đã đóng"; bot ngừng chuyển tin sau đóng.
- **Phép bẻ:** `close_match_request` không ghi `closed_reason` (đỏ).

## X7 Nợ phí và hạn chế
- **Dựng:** X có 1 deal chưa trả (hoa hồng 5tr); F bị `refresh_cooldown_until` = +3 ngày.
- **Bước:** X giữ slot qua web và reply nhóm; trả nợ; F giữ slot; +4 ngày; F giữ lại.
- **Phép kiểm:** [CỨNG] web 403 `debt`; bot trả đúng cùng câu "công nợ"; không có hàng slot, không tin riêng; trả nợ xong giữ được; F bị 403 `banned` có đúng ngày dd/mm/YYYY tính độc lập; hết hạn chế giữ được; câu nợ phí gửi "chị" không có chữ Anh (lỗi 6, đỏ ở bản này).
- **Phép bẻ:** `has_unpaid_debt` luôn False (đỏ ở bước 403).

## X8 Lượt dùng thử
- **Dựng:** F gói free (3 lượt), N sẽ nâng Pro.
- **Bước:** GET `/api/xbroker` -> F giữ slot + đề xuất -> GET -> đề xuất lại -> tiêu hết lượt -> đăng yêu cầu thứ hai -> F giữ slot -> N Pro GET.
- **Phép kiểm:** [CỨNG] ban đầu `remaining=3`, `allowed`; đề xuất lại không đổi số lượt; hết lượt `remaining=0,allowed=false`; F hết lượt không nhận lead. [THIẾU] sau 1 đề xuất còn 2; hết lượt bị chặn giữ slot (H15); Pro `remaining=-1`.
- **Phép bẻ:** khi sản phẩm có trừ lượt: trừ ở mỗi lần gửi lại (đỏ ở "đề xuất lại").

---
# Họ Z

## Z1 Phiên hết hạn
- **Dựng:** broker seed; initData ký đúng nhưng `auth_date` cách 24h01.
- **Bước:** 9 route GET + 1 POST với phiên cũ; mốc 23h59 / 24h01; mở 4 màn trong Chromium 390 px.
- **Phép kiểm:** [CỨNG] mọi route 401 `{"error":"unauthorized"}`; POST không ghi khách; 23h59 -> 200, 24h01 -> 401; mỗi màn có "Phiên đã hết hạn", không có "Thử lại", không trắng, không lộ "unauthorized"/"401", không lỗi JavaScript.
- **Phép bẻ:** `INIT_DATA_MAX_AGE=10^9` (đã chạy, đỏ vì `/api/profile` trả 200).

## Z2 Giả danh
- **Bước:** hash bị sửa, ký bằng token khác, thiếu header, chuỗi rác (GET + POST); `?demo=1&broker_id=` khi tắt dev; `tg_user_id`/`broker_id` trong URL.
- **Phép kiểm:** [CỨNG] mọi trường hợp 401 `unauthorized`, DB không thêm khách; initData của A không đọc được tin của B (404); demo không xác thực/không ghi; tham số URL không đổi danh tính.
- **Phép bẻ:** bỏ so khớp hash (đỏ ở "hash bị sửa").

## Z3 Dùng id của người khác
- **Dựng:** B có tin, khách, deal, trang chia sẻ, lịch xem.
- **Bước:** A gọi 19 route (đọc, sửa, đổi trạng thái, huỷ, tạo lịch/chia sẻ/deal bằng id của B) và cùng lời gọi với id không tồn tại.
- **Phép kiểm:** [CỨNG] cả 19 lời gọi trả 404 `{"error":"not_found"}` và y hệt lời gọi id không tồn tại; toàn bộ bảng của B không đổi; danh sách của A không có tin/khách của B. Chưa kiểm: màn "không tìm thấy" trong Chromium.
- **Phép bẻ:** `_ownership_ok` luôn True (đã chạy, đỏ 5/19: lớp trong còn chặn nhưng thân lỗi khác).

## Z4 Nút cũ
- **Bước:** 11 callback trỏ đích không còn (khách, đề xuất, yêu cầu, tin, nút lạ) chạm thật qua `on_callback`, `FakeQuery.answer` được bọc để ghi nhận.
- **Phép kiểm:** [CỨNG] không lỗi; mọi chạm có `answer()`; mọi chạm có tin trả lời; tin có nút thoát; ≤3 dòng; không lộ mã/ngoại lệ. Kết quả hiện tại: đỏ (lỗi 11).
- **Phép bẻ:** khi sửa: bỏ `q.answer()` ở một nhánh (đỏ ở "không answer").

## Z5 Mất mạng khi lưu khách
- **Bước:** Chromium mở `/clients/new`, điền tên + SĐT, huỷ mạng cho POST `/api/clients`, bấm lưu, bỏ huỷ, bấm lại.
- **Phép kiểm:** [CỨNG] đúng 1 yêu cầu gửi lần đầu; có "Không kết nối được máy chủ"; ô giữ giá trị; DB chưa có khách; sau thử lại đúng 1 khách.
- **Phép bẻ:** để giao diện xoá ô khi lỗi (đỏ ở "mất dữ liệu").

## Z6 Một khối lỗi 500
- **Bước:** Chromium trả 500 cho `/api/today`, mở trang chính, bấm "Quản lý khách".
- **Phép kiểm:** [CỨNG] trang không trắng; vẫn có "Quản lý khách", "Quản lý căn"; khối lỗi có "Thử lại"; không lộ "server_error"/"500"; không lỗi JS; điều hướng vẫn vào `/clients`.
- **Phép bẻ:** để lỗi 500 làm hỏng cả trang (đỏ).

## Z7 Bấm đúp
- **Bước:** POST khách cùng khóa hai lần; cùng khóa khác nội dung; 4 luồng song song cùng khóa; hai lần khác khóa cùng nội dung.
- **Phép kiểm:** [CỨNG] phát lại có `Idempotent-Replay: true`, cùng thân, 1 hàng; khác nội dung 422 `key_reused`; song song 1 hàng, mã chỉ 2xx/409; khác khóa cùng SĐT vẫn đúng 1 khách.
- **Phép bẻ:** tắt bảng khóa idempotency (đỏ ở số hàng).

## Z8 Gõ giá sai trong bot
- **Bước:** vào bước sửa giá, gõ "13", "abc", "tám triệu rưỡi", "mười hai triệu", "-5tr", "0" (mỗi lần một tin mới).
- **Phép kiểm:** [CỨNG] hoặc đọc được đúng (8.500.000; 12.000.000) hoặc báo lỗi ≤2 dòng có "VD", có nút thoát, không lộ mã thô; giá không đổi khi lỗi; "-5tr" không được lưu thành giá dương. Hiện đỏ: lỗi 8.
- **Phép bẻ:** khi sửa: bỏ ví dụ khỏi câu lỗi.

## Z9 Tin không phải chữ/ảnh
- **Bước:** đọc các `MessageHandler(...)` từ `bot.py` bằng `ast`, dựng Update thật cho sticker, voice, document, location, video_note; hỏi `check_update`; đối chứng bằng tin chữ.
- **Phép kiểm:** [THIẾU] có handler cho cả 5 loại; [CỨNG] đối chứng chữ khớp một handler.
- **Phép bẻ:** thêm handler `filters.ALL` (xanh) / bỏ handler chữ (đỏ ở đối chứng).

## Z10 Dán bài mới giữa bước hỏi
- **Bước:** vào bước nhập giá của tin 12tr, dán bài 2PN 15tr/60m2.
- **Phép kiểm:** [CỨNG] giá tin cũ vẫn 12tr; có phản hồi; diện tích/phòng ngủ tin cũ không bị trộn; số tin tăng không quá 1. [QS] câu bot trả lời. Hiện đỏ: lỗi 9.

## Z11 Quá nhiều yêu cầu (429)
- **Bước:** 5 lần đặt lịch trên trang `/s/` từ 5 IP khác nhau; 1 lần GET và 1 lần ghi khách của môi giới; đọc `forms.js`.
- **Phép kiểm:** [CỨNG] 3 lần đầu 2xx, lần 4-5 là 429 `rate_limited` với "thử lại sau ít phút"; chỉ 3 dòng `share_bookings`; câu 429 cho khách thuê không có Anh/Chị; môi giới không bị ảnh hưởng; `forms.js` xử lý 429 kèm `line_vi`. Chưa kiểm: 429 của tạo tin (`webapp/api.py:592`) cần thân hợp lệ đầy đủ; cửa sổ 10 phút dùng `time.monotonic` nên đồng hồ giả không đẩy được.
- **Phép bẻ:** `_RATE_MAX=100` (đỏ ở lần 4).

## Z12 Kho ảnh lỗi
- **Bước:** tải ảnh thường; patch `store_photo_bytes` trả ("","","") và None; tải `image/gif`; tải byte rác khai là jpeg; đọc bảng lỗi JS.
- **Phép kiểm:** [CỨNG] đối chứng 201; 503 `photo_store_failed`; 400 `invalid_image`; 415; byte rác phải 400; dữ liệu không đổi. [THIẾU] `error_vi` trong thân lỗi ảnh; mã lỗi có câu tiếng Việt trong JS.
- **Phép bẻ:** `store_photo_bytes` không kiểm ảnh thật (đã đúng ở bản này: byte rác được lưu 201).

## Z13 Thanh nút đáy và ô nhập
- **Bước:** Chromium 390x400 (thay bàn phím), mở `/clients/new`, focus từng ô nhập.
- **Phép kiểm:** [CỨNG] có `.actionbar`; thanh không che ô đang nhập; không cuộn ngang; cuối trang cuộn hết không bị thanh che. Chưa kiểm: bàn phím thật iOS/Android.
- **Phép bẻ:** đặt `.actionbar{position:fixed;height:50vh}` (đỏ ở "che ô").
## SIMFIX overrides (26/10/2026)

- X3: tin tự động vẫn dùng câu “Hết 60 phút”; chỉ lần bấm nút cũ mới phải trả câu “Hết giờ”.
