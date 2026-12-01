# Trợ giúp: mục "Các cách dùng bot" (MẪU 29/11/2026, chưa code thật)

## BỎ KHỐI "BỐN VIỆC THƯỜNG LÀM" (Khanh 29/11): bốn việc chuyển vào danh mục, dòng đầu hoặc gộp. Thêm căn = dòng chế độ chuyển tiếp/dán (Đăng căn, dòng đầu); Gửi cho khách = dòng mini app gửi (Gửi căn cho khách, dòng đầu); Đặt lịch xem và Giữ tin mới = hai dòng đầu của Quản lý (bằng chứng: pages-settings.js:715-719, core/config.py:27 NUDGE_DAYS=7). Số dòng: 6, 4, 2, 8. Trang đầu chỉ còn 4 danh mục + Tất cả lệnh.

## BẢN GOM DANH MỤC (Khanh: "hơi dài, gom lại theo danh mục"), thay bố cục mô tả bên dưới
- Trang đầu: 4 danh mục + dòng "Tất cả lệnh ›", vừa khung 390x844 không cuộn (test đo): Đăng căn (chuyển tiếp/dán, bot trong nhóm, cầu Zalo/WA, /macdinh /edit /huy), Gửi căn cho khách (@bot inline, mini app chọn căn để gửi, /shares /templates), Trả lời khách (Guest, Thư ký), Quản lý (mini app căn/khách/lịch, /menu /clients /viewings /contacts /thongbao).
- Chạm danh mục: mỗi chế độ hoặc lệnh một dòng. Chạm chế độ: 3 bước + 1 dòng giới hạn, mỗi dòng vừa 1 dòng 390px (test đo không bị cắt "…"). Lệnh: một dòng, chạm để chép. Lệnh còn lại (/commission, /matchstats, /phone, /moi, /help, /link…) ở trang con "Tất cả lệnh" = danh sách lệnh cũ.
- Mini app tách hai chế độ: "chọn căn để gửi" (danh mục Gửi) và "quản lý căn, khách, lịch" (danh mục Quản lý). Vẫn chạm trong trang Trợ giúp: Trang chính › Cài đặt › Trợ giúp = 2 chạm, mở danh mục/chế độ là mở rộng tại chỗ. Câu chữ rút gọn nằm ở `modes.json`; bằng chứng tệp:dòng bên dưới vẫn đúng vì ý không đổi, chỉ bỏ chữ.

Vị trí: trang `/v3/help`, ngay dưới tiêu đề, TRƯỚC "Bốn việc thường làm"; "Tất cả lệnh" (bảng `account/help_commands.py`) giữ nguyên bên dưới.
Dạng: 7 dòng (icon + tên + một câu + `›`), chạm mở rộng tại chỗ (không thêm trang con, không thêm chạm: vẫn Trang chính › Cài đặt › Trợ giúp = 2 chạm).
Mỗi mục: một câu "làm gì", đúng 3 bước, một khung "giới hạn", rồi "Lệnh liên quan" (cùng dòng chép-được như danh sách lệnh, lấy từ cùng bảng nên bot = web).
Ba mục chưa gộp vào main mang nhãn "Sắp có". Câu chữ không dùng đại từ "bạn", "anh", "chị". Nguồn câu chữ: `modes.json` (cùng nội dung bên dưới).
Ảnh: `png/01..10` (390x844, bộ màu cl sáng), chụp bằng `test_shoot.py`.

Nguồn đối chiếu "tệp:dòng" tính trên origin/main 19f572b5, riêng mục 4, 5, 6 trên nhánh chưa gộp (hash ghi kèm).

## 1. Chuyển tiếp hoặc dán tin đăng (đã có)
- Làm gì: bài đăng vào chat bot thành căn trong kho. `docs/pilot/huong-dan-moi-gioi.md:11-18`
- Bước 1, gửi bài: chuyển tiếp hoặc dán chữ; ảnh trước hay sau chữ đều được. Bot báo "Đã nhận ảnh, em đang đọc tin…" `intake/feat_intake.py:117-124`. Ảnh không chữ: bot xin chữ, giữ bài 5 ngày `intake/feat_intake.py:749-752`, `db/paste_drafts.py:10` (PASTE_DRAFT_TTL = 5 ngày). Ảnh đến sau chữ: ghép vào bài đang giữ (LATEPHOTO) `intake/feat_intake.py:2768-2780`.
- Bước 2, thẻ tóm tắt có nút "Đúng rồi, lưu tin", "Thêm điểm nổi bật", "Sửa", "Sửa trong app" `core/utils.py:988-998`.
- Bước 3, phần thiếu: tối đa 2 câu hỏi `core/config.py:28` (MAX_MISSING_QUESTIONS = 2); mỗi câu có hàng nút (Studio/1PN…, Cọc, Thuê tối thiểu, Thú cưng, Ngày trống) `intake/feat_intake.py:5994-6027`; nhiều hơn thì "Căn còn thiếu: …" + nút "Mở form bổ sung" `intake/feat_intake.py:6093-6120`. Gõ ngắn "13tr" nhận được `core/utils.py:986`.
- Câu mặc định: `/macdinh` đặt Cọc, Thuê tối thiểu, Thú cưng, Ngày trống `db/listing_defaults.py:14-21`; thẻ ghi "(mặc định)" cạnh dòng được điền `intake/feat_intake.py:353-371`.
- Giới hạn: chỉ lưu khi bấm Đúng rồi (trạng thái draft/pending_info mới lưu được) `intake/feat_intake.py:4558-4559`; tin tuyển dụng, tin không phải cho thuê bị từ chối `intake/feat_intake.py:1553-1558`.
- Lệnh liên quan: `/macdinh`, `/edit`, `/huy`.

## 2. Thêm bot vào nhóm Telegram (đã có trong main)
- Làm gì: bot im trong nhóm; bài cho thuê vào kho của người gửi, thẻ tóm tắt về chat riêng của người đó `core/group_intake.py:1-20`.
- Bước 1: thêm bot vào nhóm; người thêm phải là môi giới đã đăng ký `core/group_intake.py:336-344`.
- Bước 2: bot nhắn riêng một dòng "Em đã vào nhóm … trong nhóm em không nói gì" `core/group_intake.py:313-319, 346-351`.
- Bước 3: ai đăng bài (chữ + ảnh) thì thẻ về chat riêng của người đó; ảnh không chữ chờ chữ của cùng người 5 phút `core/group_intake.py:42` (HOLD_WINDOW = 300); ảnh theo sau bài trong 10 phút vào cùng bài `core/group_intake.py:34`.
- Giới hạn: người chưa đăng ký thêm bot thì bot rời nhóm lặng lẽ `core/group_intake.py:338-344`; bỏ qua reply, tin sửa, quản trị ẩn danh, bot, người chưa đăng ký `core/group_intake.py:251-263`; chỉ nhập tin của người đã Start bot `core/group_intake.py:317-319`.
- "Sắp có" (nhánh grouppack caa413b2, chưa gộp, không đưa vào mẫu): thẻ ghi "Từ nhóm"; cùng bài ở nhóm thứ hai trong 24 giờ bị bỏ qua im lặng; lời khuyên khi có nhóm thứ hai.
- Lưu ý ngoài màn: Telegram mặc định chỉ cho bot trong nhóm thấy lệnh và tin nhắc tới bot; muốn thấy mọi tin cần tắt Group Privacy (BotFather `/setprivacy`, rồi thêm lại bot) hoặc đặt bot làm quản trị viên. Nguồn: https://core.telegram.org/bots/features (mục privacy mode). Trong repo KHÔNG có ghi chú deploy về việc này (đã grep `docs`, `deploy`, `core`).
- Lệnh liên quan: không có (mục để trống).

## 3. Cầu Zalo và WhatsApp (đã có)
- Làm gì: bài chuyển tiếp vào số TrueNest trên Zalo/WhatsApp thành căn; bot hỏi phần thiếu ngay tại đó `docs/pilot/huong-dan-moi-gioi.md:44-47`.
- Bước 1: `/linkzalo`, `/linkwhatsapp`, hoặc Cài đặt › Liên kết Zalo / WhatsApp `account/help_commands.py:43-48`, `webapp/static/v3/pages-settings.js:55`.
- Bước 2: Zalo "chép mã rồi bấm Mở Zalo… dán mã rồi gửi"; WhatsApp "Bấm Mở WhatsApp gửi mã… Bấm Gửi"; "Đã liên kết" là xong `db/bridge_links.py:90-109`.
- Bước 3: chuyển tiếp vào Zalo/WhatsApp; `LUU` lưu ngay, `BO` bỏ `whatsapp_bridge/batch.py:8-33, 409-411`, `account/help_commands.py:59-64`.
- Giới hạn: mã dùng một lần, 15 phút `intake/feat_bridge_link.py:53, 104`, `db/bridge_links.py:142-145`; nhắc một lần nếu chưa dùng `intake/feat_bridge_link.py:109-122`; hủy: `HUY LINK`, `/unlinkzalo`, `/unlinkwhatsapp` `account/help_commands.py:55-58`.
- Lệnh liên quan: `/linkzalo`, `/linkwhatsapp`, `LUU`, `BO`, `HUY LINK`.

## 4. Gõ @bot trong mọi chat (SẮP CÓ, nhánh inlinemode f6535f31)
- Làm gì: chèn thẻ căn của chính mình (ảnh + tóm tắt + link /s/) vào chat bất kỳ `broker_clients/feat_inline.py:1-6`.
- Bước 1: gõ tên bot + từ khóa (tên tòa, đường, quận, mã căn, hoặc "2pn sơn trà", "12tr hải châu"); để trống = 10 căn mới nhất `feat_inline.py:54-94`, `:28`.
- Bước 2: 10 căn một trang, tối đa 20 `feat_inline.py:26-27`; đuôi `en ko zh ru` đổi ngôn ngữ thẻ `feat_inline.py:162-170`.
- Bước 3: thẻ kèm nút "Xem căn" và xem trước link lớn `feat_inline.py:151-160`.
- Giới hạn: chỉ căn của chính môi giới, đang đăng, có giá, có ít nhất 1 ảnh (`matching.is_sendable`) `feat_inline.py:46-51`; chưa đăng ký thấy nút "Đăng ký TrueNest" `feat_inline.py:31, 218-221`; 1 truy vấn / 0,5 giây `feat_inline.py:33`. Cần chủ dự án bật `/setinline` ở BotFather (`/setinlinefeedback` tùy chọn) `deploy/vps/README.md:300-301` (trên nhánh).
- Lệnh liên quan: không.

## 5. Gọi @bot trả lời khách, Guest mode (SẮP CÓ, nhánh guestmode e03c7459)
- Làm gì: bot không ở trong chat; gọi tên bot, bot đăng MỘT câu trả lời ngay trong chat với tối đa 3 căn hợp của kho `broker_clients/feat_guest_wire.py:1-8, 60-65`, `db/guest_reply.py:1-5, 16`.
- Bước 1: trong chat với khách, trả lời tin khách bằng @bot (có thể gõ thêm nhu cầu) `db/guest_reply.py:44-48` (đọc tin được trả lời trước, chữ gõ thêm sau).
- Bước 2: đọc nhu cầu, so với kho của chính môi giới, không đọc lịch sử chat `feat_guest.py:3-5`, `db/guest_reply.py:51-73`.
- Bước 3: câu trả lời "Em gợi ý {n} căn hợp…" kèm link /s/; không hợp căn nào: câu "chưa có căn hợp" trong chat + tin riêng cho môi giới có nút "Lưu khách này" `renter/renter_text.py` (GUEST_TEXTS, cuối tệp), `feat_guest.py:19-23, 49-67`.
- Giới hạn: câu trả lời hiện cho CẢ khách, tiếng Việt hoặc Anh `db/guest_reply.py:36-41`; một câu mỗi lần gọi, cách nhau 3 giây `db/guest_reply.py:17, 23-33`. Telegram yêu cầu bật "Guest Mode" trong cài đặt bot ở BotFather Mini App (https://core.telegram.org/bots/features); trong nhánh chưa có ghi chú deploy việc này.
- Lệnh liên quan: không.

## 6. Thư ký, Telegram Business (SẮP CÓ, nhánh secretary f85456f6)
- Làm gì: bot đọc tin khách nhắn vào tài khoản trong các chat đã chọn, soạn sẵn câu hỏi thiếu hoặc căn hợp; môi giới bấm mới gửi `broker_clients/feat_secretary.py:1-9, 26-30`.
- Bước 1: Cài đặt Telegram › Telegram Business › Chatbots › chọn bot, cấp quyền, chọn chat `feat_secretary.py:30, 36` (chính bot cũng nói câu này). Nguồn chính thức: có "Settings > Telegram Business" (https://telegram.org/blog/telegram-business); tên mục con "Chatbots" và quyền trả lời KHÔNG xác minh được trên các trang chính thức đọc được (xem phần chỗ lệch).
- Bước 2: bot nhắn riêng "Thư ký đã bật ✅"; khách nhắn xong im 60 giây (tối đa 5 phút) thì có thẻ `db/secretary.py:21-22`, `feat_secretary.py:26-30, 57-72`.
- Bước 3: nút "Gửi câu hỏi", "Gửi căn hợp" (tối đa 3 căn), "Lưu khách", "Bỏ qua" `feat_secretary.py:46, 75-87`, `db/secretary.py:25`.
- Giới hạn: chỉ trả lời trong 24 giờ kể từ tin cuối của khách; quá hạn bot đưa tin để môi giới chép `db/secretary.py:23`, `feat_secretary.py:44, 157-174`; bot không tự gửi `feat_secretary.py:3-4, 71`; tin chào hỏi bỏ qua `feat_secretary.py:29`; tắt bằng "Tắt thư ký" `feat_secretary.py:46, 194-196`; thẻ giữ 3 ngày `db/secretary.py:24`; câu cho khách vi, en `db/secretary.py:30`.
- Ngoài màn: Telegram nói chủ bot phải bật Secretary Mode cho bot ở BotFather (https://core.telegram.org/bots/features); trong nhánh chưa có ghi chú deploy việc này.
- Lệnh liên quan: không.

## 7. Mini app (đã có)
- Làm gì: xem, sửa, gửi căn, đặt lịch bằng nút bấm.
- Bước 1: nút Menu hoặc `/menu`; trang chính có Quản lý căn, Quản lý khách `webapp/static/v3/pages-hub.js:89-90`, `account/help_commands.py:68`.
- Bước 2: Quản lý căn › căn › "Gửi khách" `pages-listings.js:985`, hoặc "Sao chép link" dán Zalo/WhatsApp `pages-listings.js:729`; Quản lý khách › khách › "Gửi căn" `pages-clients.js:223` › chọn căn › "Gửi N căn cho {khách}" `pages-matches.js:233`.
- Bước 3: "Hẹn xem" trong căn `pages-listings.js:976, 986`; "Đặt lịch xem" trong khách `pages-clients.js:224`.
- Giới hạn: bot và app không tự nhắn khách `docs/pilot/huong-dan-moi-gioi.md:42`.
- Lệnh liên quan: `/menu`, `/clients`, `/viewings`.

## Chỗ code khác mô tả của đề bài, và chỗ chưa xác minh
1. Nhóm: không cần "làm gì" ngoài thêm bot, nhưng bot chỉ thấy tin nhóm khi Group Privacy tắt hoặc bot là quản trị viên (Telegram); repo không ghi. Nhãn "Từ nhóm" và bỏ trùng 24 giờ nằm ở nhánh grouppack, chưa gộp.
2. Guest mode: câu trả lời cho khách xưng "anh/chị" cố định (không theo xưng hô của môi giới) và hứa "em tìm thêm rồi báo anh/chị" (`renter/renter_text.py`, GUEST_TEXTS vi.none), trong khi bot chỉ nhắn riêng môi giới, không nhắn lại khách. Nên sửa câu trước khi gộp.
3. Thư ký: tên mục "Chatbots" lấy từ chính câu của bot; trang chính thức đọc được chỉ ghi "Settings > Telegram Business". Giới hạn 24 giờ lấy từ chú thích code (`db/secretary.py:23`), trang Telegram đọc được không nêu.
4. Ảnh gửi SAU chữ trong chat riêng: code có cửa sổ ghép (`feat_intake.py:2780` QUIET_PHOTO_WINDOW = 5 phút, LATEPHOTO), màn viết "ảnh đến trước thì bot giữ chờ chữ" và không nêu con số cho ảnh đến sau; con số 10 phút chỉ đo được ở nhóm.
5. Mini app: số căn tối đa mỗi lần gửi KHÔNG tìm thấy hằng số trong mã app; hướng dẫn pilot nói tối đa 5 căn trong bot. Màn không nêu số.
6. Inline và Guest cần chủ dự án bật trong BotFather; Thư ký cần bật Secretary Mode: ba việc này chưa có người nhận.
