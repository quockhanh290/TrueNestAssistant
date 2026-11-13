# S5 + S12 — mất số khi huỷ / khi nhu cầu kết thúc, và hỏi giữ danh sách căn (đặc tả 05/11/2026)

Quyết định: chủ dự án 04/11/2026 (memory project-s5-s12-decisions-04-11). Luật chung: CLAUDE.md repo, D:\TrueNest\codex_rules.md,
bot = web một hàm chung; tiếng Anh là bản chuẩn câu chữ, đủ 5 ngôn ngữ vi/en/ru/zh/ko; khách thuê không liên quan tiền;
trang khách theo ngôn ngữ nhu cầu, trang/tin môi giới tiếng Việt. KHÔNG dựng deal/hoa hồng/tiền (4, 4B, 4C, S9b, 2C).
Test chấp nhận: tests/acceptance/s5s12/ (s5s12_harness.py, test_s5.py, test_s12.py) — Codex không sửa (R21).

## 1. S5 — một hàm "rút số"
Hàm chung (module mới, ví dụ renter_contact_revoke.py): `revoke_contact(conn, request_id, broker_id)` và `revoke_all(conn, request_id)`.
"Mất số" = trên thẻ khách của môi giới đó (bảng clients, hàng theo renter_contact_intents.client_id): cột phone về rỗng/NULL, và
mọi chỗ khác trên thẻ có số hoặc tên người dùng Telegram của khách (dòng "Telegram: …" trong notes) bị xoá khỏi thẻ. Test quét
cả hàng clients, không chỉ cột phone. Đồng thời renter_contact_intents.confirmed_contact = NULL (để lần chốt lại sau mở lại
ghi số lại; renter_schedule.confirm đang so request.phone với confirmed_contact).
Giữ nguyên: hàng viewings (trạng thái cancelled/…), hàng intents (status, contact_released_at, reopen_count, slot_at),
tin "Lịch xem lúc … đã bị khách thuê hủy" cho môi giới, dòng trong trang liên hệ của khách. Không thêm cột nếu không cần.
- Khi gọi: (a) cancel_booking (đường renter_schedule.cancel_booking → close_viewing origin renter), (b) đường huỷ khác của khách
  nếu có (renter_offers.py ~602, renter_rules.close_request_for), (c) mọi đường kết thúc nhu cầu (mục 2).
- Ngoại lệ "còn lịch khác đã chốt với cùng môi giới": thẻ khách được tìm theo (môi giới, số điện thoại) nên hai nhu cầu cùng số
  dùng chung một thẻ. Chỉ rút số khi KHÔNG còn intent nào status='booked' (của nhu cầu nào) trỏ cùng client_id. Huỷ lịch cuối
  cùng thì rút. Chốt lại (confirm) sau khi mở lại thì số về lại thẻ như hiện nay.
- Môi giới khác của cùng nhu cầu không bị đụng.
- Huỷ bởi môi giới (origin broker) không đổi gì (xem câu hỏi 2).

## 2. S5 — buổi xem đã diễn ra, rồi nhu cầu đóng/hết hạn
- Buổi đã diễn ra (slot_at < now) mà nhu cầu còn mở: môi giới GIỮ số (không có việc gì chạy).
- Mọi đường kết thúc nhu cầu gọi `revoke_all`: renter_rules.close_request_for, renter.expire_requests, renter.expire_request,
  db.renter_owner.sync_closed (nhánh đóng theo match). Lịch chưa tới giờ vẫn bị huỷ như hiện nay (close_request_for) rồi
  số cũng mất. Mọi môi giới có thẻ (đã chốt hoặc từng chốt) mất số; môi giới chưa từng chốt không có thẻ nên không có gì để rút.
- Nhật ký giữ: viewings, intents, trang "Ai đã nhận liên hệ của tôi" vẫn liệt kê (slot_at, căn).
- Hàm phải chạy lặp lại vô hại (đóng rồi hết hạn, sync_closed gọi lại).

## 3. S5 — màn liên hệ của khách (GET /api/renter/contacts/{rid}, pages-contacts.js)
- Thêm trường mức thân (KHÔNG thêm trường vào items, vì test CONTACTLOG giới hạn khoá của items): `"ended": bool` = nhu cầu closed/expired.
- Hàng "đang giữ số" = state active và không ended. Hàng cancelled, pending (mở lại, chờ giờ mới) hoặc mọi hàng khi ended: số KHÔNG còn.
- DOM: mỗi [data-contact-row] có `data-contact-held="yes|no"`; hàng không giữ có phần tử `[data-contact-removed]` (chữ khoá contacts_removed);
  khi ended thêm một dòng chú thích chữ contacts_ended (một lần trên trang).
- Sửa câu SAI nay: contacts_kept, contacts_pending ("… vẫn giữ liên hệ"), contacts_hint ("Huỷ lịch hẹn không thu hồi…") ở đủ 5 ngôn ngữ
  (test quét các cụm cũ). Khoá mới contacts_removed, contacts_ended (cùng chỗ trống {…} ở cả 5 ngôn ngữ), nằm trong renter_text.SCHEDULE_KINDS.

## 4. S12 — hỏi giữ danh sách (dữ liệu)
- Cột mới renter_requests.keep_choice TEXT NULL ('keep'|'drop'|NULL) — migration trong db/renter.py (ALTER an toàn, theo mẫu cột đã có).
  Không có bản chụp danh sách: danh sách tính lúc đọc = mọi căn trong renter_shortlist của nhu cầu (căn khách đã tick; kèm verdict S9 nếu có,
  liked/may_close đều nằm trong tập này vì S9 chỉ hỏi căn đã tick). Câu hỏi 1 bên dưới.
- Hàm chung (module mới, ví dụ renter_kept.py): `page(tg_id, rid)` → None nếu không phải chủ; ngược lại
  `{request, status, choice, homes:[{title, gone, verdict}]}`; homes = [] khi nhu cầu chưa kết thúc hoặc choice='drop'. `title` theo safe_title
  ngôn ngữ nhu cầu. `gone` = listing.status không còn cho thuê (rented/deleted/expired/…).  `answer(tg_id, rid, choice)` → (body, status):
  409 khi nhu cầu còn mở, 400 khi choice khác keep/drop, 404 không phải chủ. Cho phép đổi ý (ghi đè).
- API: GET/POST /api/renter/kept/{rid} (kiểm chủ ở máy chủ; thêm vào allowlist tests/test_backend_hardening.py). Bot và web gọi cùng hai hàm.
- "Không giữ" = ẩn khỏi mọi màn của khách (/my, trang kept); không xoá hàng renter_shortlist/renter_debrief (viewings của môi giới còn dùng).

## 5. S12 — tin cho khách
- Loại "notice:keep_ask", ref = request_id (renter_notice_log: đúng một lần mỗi nhu cầu). Đi qua renter_notify.plan + renter_message_queue +
  outbox_batch như S9/S8 (giờ yên lặng 22:00–07:00 dời tới 07:00; _still_due: chỉ đi khi nhu cầu vẫn closed/expired và keep_choice còn NULL).
- Điều kiện xếp: nhu cầu closed/expired VÀ danh sách khác rỗng. Danh sách rỗng → không hỏi, không ghi log.
- Tin có đúng 2 nút callback, THỨ TỰ CỐ ĐỊNH: nút 1 = giữ, nút 2 = không giữ (callback_data ≤ 64 byte, mẫu rb:…). Chạm lần hai không đổi (đã trả lời → sửa tin bỏ nút).
- Không trả lời = giữ (không có tin nhắc).
- /my: yêu cầu closed/expired có danh sách khác rỗng và keep_choice != 'drop' hiện thêm một khối chỉ đọc: tiêu đề + mỗi căn một dòng; căn gone ghi
  "đã cho thuê" (khoá keep_gone); không nút hành động. Yêu cầu còn mở không đổi. Thời hạn hiển thị: câu hỏi 3.
- Trang mini app /v2/kept/<rid> (startapp kp_<12hex>): [data-kept-page], [data-kept-state=loading|ready|empty|error|session], mỗi căn [data-kept-home],
  căn gone thêm [data-kept-gone]; hai nút giữ/không giữ chỉ khi choice còn NULL. Luật CLAUDE.md (token màu, api2.js, BackButton, 390 px).
- Khoá renter_text mới (5 ngôn ngữ, cùng chỗ trống): keep_ask, keep_yes, keep_no, keep_title, keep_gone ("đã cho thuê" ở vi), keep_empty.

## 6. S12 — tin cho môi giới
- MỘT tin cho mỗi môi giới có (lịch xem đang đứng — gồm lịch bị huỷ chính vì đóng) hoặc (đang giữ số tại lúc kết thúc). Môi giới chỉ nhận căn
  (chưa chốt, không lịch, không số) và môi giới không dính nhu cầu: không báo.
- Văn bản (chỉ tiếng Việt, BROKER_VIEWING_TEXT): "closed": "Khách {name} đã đóng nhu cầu."  "expired": "Nhu cầu của khách {name} đã hết hạn."
  {name} = từ đầu của tên (cùng luật S9). Không nêu lý do, không số điện thoại, không mã yêu cầu. Gửi qua send_queue + feat_renter_dispatch.sender (kind mới, vd renter_request_ended).
- Môi giới có lịch chưa tới giờ: tin hiện có "Lịch xem … đã bị khách thuê hủy" LÀ tin duy nhất của họ (không thêm tin đóng thứ hai) — câu hỏi 4.
- Mỗi (nhu cầu, môi giới) đúng một lần (UNIQUE như send_queue hiện có).

## 7. Ca biên đã có test
Huỷ rồi đặt lại → số về khi chốt giờ mới; huỷ khi cùng thẻ còn lịch chốt của nhu cầu khác → giữ; buổi đã xem + nhu cầu còn mở → giữ;
đóng khi lịch còn ở phía trước → huỷ lịch + mất số + một tin; đóng hai lần / hết hạn sau đóng → không tin thứ hai; danh sách rỗng → không hỏi;
đóng lúc 23:00 → hỏi lúc 07:00; nhu cầu tiếng Anh → câu hỏi tiếng Anh; căn đã gỡ ghi "đã cho thuê".

## 8. Kiểm
Codex chạy tests/acceptance/s5s12, contactlog, cb3, s9, s8, salefix, unlimited và mọi test nhắc tệp đã sửa (R26). Test CONTACTLOG/CB3 cũ mâu thuẫn:
cb3/test_cb3_after.py::test_the_number_stays_in_the_client_of_the_broker_who_booked (closed, expired one) — khẳng định số còn trên thẻ sau khi đóng;
trái quyết định S5/S12. Điều phối sẽ sửa/bỏ test đó trong lượt riêng, Codex không đụng (R21).

## CÂU HỎI CHO CHỦ DỰ ÁN (mặc định đề xuất, chưa chốt)
1. "Căn S9 chấm Ưng/Có thể chốt + căn khách đã tick": S9 chỉ hỏi căn đã tick, nên danh sách thực chất = mọi căn đã tick (kể cả căn chấm Không ưng).
   Mặc định đề xuất: nếu khách chấm "Không ưng" thì bỏ khỏi danh sách (đúng ý "căn ưng"); căn tick nhưng chưa xem vẫn vào. Test hiện CHỈ khẳng định:
   liked + tick-chưa-xem đều có, căn môi giới không ai tick thì không có.
2. Môi giới tự huỷ lịch (origin broker): mặc định không đổi gì (vẫn giữ số như CONTACTLOG). Có muốn rút số ở đây không?
3. Nhu cầu đã kết thúc hiện trong /my bao lâu? Mặc định đề xuất 30 ngày kể từ lúc kết thúc, sau đó ẩn (dữ liệu vẫn nằm).
4. Môi giới có lịch chưa tới giờ khi khách đóng: mặc định một tin duy nhất = tin huỷ hiện có (không báo "đóng" thêm). Hay muốn tin "đóng" thay tin huỷ?
5. Khách huỷ lịch SAU giờ hẹn (buổi coi như đã diễn ra, nút huỷ vẫn bấm được?): mặc định không rút số (theo "đã diễn ra thì giữ tới khi đóng"); không có test.
6. Môi giới đã mất số vì huỷ lịch rồi nhu cầu đóng sau đó: có nhận tin "đã đóng" không? Mặc định: không (không còn lịch hay số). Không có test.
7. `expire_request` (hàm đóng cứng từng nhu cầu) khi còn lịch tương lai: các job thường giữ nhu cầu mở tới 1 ngày sau lịch cuối nên không xảy ra; mặc định
   hàm này cũng huỷ lịch tương lai + báo như close_request_for. Không có test.

## 9. Chủ dự án đã trả lời (popup 05/11/2026) — thay mục "CÂU HỎI" ở trên
1. Danh sách giữ = căn chấm Ưng / Có thể chốt + căn đã tick mà chưa xem; BỎ căn chấm "Không ưng". Thêm test: căn Không ưng không có trong danh sách.
2. Môi giới TỰ huỷ lịch đã chốt cũng mất số như khách huỷ (phạm vi liên hệ gắn với buổi hẹn: không còn buổi đã chốt với khách thì không giữ số, dù ai huỷ). Thêm test.
3. Nhu cầu đã kết thúc mà khách chọn giữ: hiện trong /my 30 ngày kể từ lúc kết thúc, sau đó tự ẩn. Thêm test.
4. Môi giới có lịch chưa tới giờ khi khách đóng nhu cầu: chỉ một tin huỷ lịch như hiện nay, không thêm tin "đóng" (test đã có).
5–7 theo mặc định đề xuất: khách huỷ sau giờ hẹn không rút số; môi giới đã mất số rồi nhu cầu mới đóng thì không báo thêm; expire_request khi còn lịch tương lai thì huỷ lịch và báo như close_request_for.
Test cũ trái quyết định: tests/acceptance/cb3/test_cb3_after.py::test_the_number_stays_in_the_client_of_the_broker_who_booked — điều phối sửa test này theo S5 trong cùng lượt (Codex không sửa tests/acceptance).
