# Landing v3 — kiểm kê tính năng và nỗi đau (29/11/2026)

Mỗi tính năng = một khối cao một màn hình (scroll-snap). Cấu trúc khối: tiêu đề là câu hỏi về nỗi đau → một đoạn ngắn nói tính năng làm gì → ảnh chat với bot → ảnh màn mini app.

**Nguồn nỗi đau.** «Khanh 29/11» = lời chủ dự án nói trong phiên này (không có khảo sát độc lập nào trong repo). Nỗi đau nào không có lời Khanh hoặc tài liệu thì ghi «chưa có nguồn» và KHÔNG đưa lên trang.
**Nguồn tính năng.** Tài liệu `docs/pilot/ten-mo-ta-bot-duyet-lan-cuoi.md` (mục 3, 6), `docs/pilot/huong-dan-moi-gioi.md`, bản đồ trang `docs/design/v3-page-map-2026-11-23.md`, code (dòng ghi ở cột nguồn).
**Trạng thái ảnh.** «có» = đã có ảnh thật, đúng nguồn ghi bên dưới. «chờ chụp» = chưa chụp, trang để khung đánh dấu rõ, không vẽ giả.

## A. Daisy — môi giới

| # | Nỗi đau (tiêu đề khối) | Tính năng | Ảnh chat | Ảnh mini app | Nguồn |
|---|---|---|---|---|---|
| 1 | Vẫn còn quản lý tin đăng cho thuê thủ công? | Chuyển tiếp tin đăng (hoặc thêm Daisy vào nhóm Telegram sẵn có), Daisy đọc ra thẻ căn, bổ sung chỗ thiếu 1–2 chạm, hoặc tự sửa trong app | Daisy «Em tóm tắt lại tin này nhé» + nút Đúng rồi, lưu tin / Sửa | Quản lý căn (`/listings`) | Khanh 29/11 (đề bài khối 1); `intake/feat_intake.py`, `bot.py:986`; nhóm: `.coord/test7/8-2026-11-29` |
| 2 | Giới thiệu căn không hợp, mất công mà không chốt được khách? | Nhập nhu cầu khách, Daisy xếp căn hợp nhất trong kho, chọn tới 3 căn để gửi | chờ chụp (bot: nút «Tìm tin phù hợp», `feat_clients.py:784`) | Căn hợp với khách (`/clients/:id/matches`) | Khanh 29/11; `db/matching.py:711-727` |
| 3 | Có khách mà thiếu căn, lại phải đăng Facebook ngồi chờ? | Đăng tìm liên môi giới: chỉ hiện nhu cầu, không lộ tên và số khách; chủ căn khác được báo | chờ chụp (bot: nút «Đăng tìm liên môi giới», `feat_clients.py:1757-1783`) | Căn hợp với khách, màn «Chưa có căn khớp» | Khanh 29/11; `v3/pages-matches.js:153`; `db/xbroker.py:143-181` |
| 4 | Căn đã thuê rồi mà vẫn bị chuyển tiếp khắp nhóm? | Căn quá 60 ngày chưa xác nhận tự ẩn khỏi danh sách gửi; công tắc «Hiện cả căn cũ» | chờ chụp (tin nhắc xác nhận còn trống) | Căn hợp với khách, công tắc «Hiện cả căn cũ — 3 căn quá 60 ngày…» | Khanh 29/11; `db/matching.py:39-47`. Số «3 căn» trên ảnh là dữ liệu mẫu |
| 5 | Một căn đăng nhiều nơi, nhiều giá khác nhau? | Chuyển tiếp lại căn đã có: Daisy nhận ra trùng, hỏi Cập nhật căn cũ (tick từng trường đổi) thay vì tạo căn thứ hai | chờ chụp | Cập nhật căn cũ (`/dupupdate/:id`) | Khanh 29/11; `v3/pages-dupupdate.js`; `ui/mock-v3-all-2026-11-19/16-dupupdate` |
| 6 | Gửi căn bằng ảnh và tin rời rạc, trông thiếu chuyên nghiệp? | Gửi căn bằng một link: khách xem ảnh, bản đồ, giá, đặt lịch xem; môi giới theo dõi ở «Căn đã gửi» | chờ chụp (tin chia sẻ link) | Chọn căn để gửi / Căn đã gửi (`/shares`) | Khanh 29/11 (môi giới thiếu chuyên nghiệp, phía khách); `server.py:547-558` |
| 7 | Hẹn lịch xem qua cả chục tin nhắn qua lại? | Khách tự chọn giờ rảnh, môi giới chốt; nhắc trước buổi xem; hỏi cảm nhận sau xem | chờ chụp (tin nhắc giờ xem) | Lịch xem (`/viewings`) | Khanh 29/11 (khách «tự hẹn giờ»); `reminders/feat_remind_viewings.py`; `bot.py:321` |
| 8 | Tin nằm rải ở Zalo, WhatsApp, Telegram? | Nối Zalo / WhatsApp: tin gửi từ đó vào thẳng Daisy | chờ chụp | Cài đặt › Cầu Zalo/WhatsApp (`/settings/bridges`) | Khanh 29/11 (listing «nhiều nơi»); `intake/feat_zalo.py:16`, `feat_whatsapp.py:29` |
| 9 | Chưa có nỗi đau có nguồn | Bài đăng sẵn / mẫu tin nhắn | — | `/tools/marketing`, `/tools/templates` | **chưa có nguồn** → không lên trang |
| 10 | Chưa có nỗi đau có nguồn | Giao dịch và hoa hồng, Dashboard | — | `/deals`, `/dashboard` | **chưa có nguồn** → không lên trang |

Nỗi đau Khanh nêu mà chưa có tính năng tương ứng đã xác minh, KHÔNG lên trang: tin đăng không chính chủ; lấy tin đăng của nhau.

## B. Ember — người thuê (VI + EN)

| # | Nỗi đau (tiêu đề khối) | Tính năng | Ảnh chat | Ảnh mini app | Nguồn |
|---|---|---|---|---|---|
| 11 | Hỏi đi hỏi lại từng môi giới cùng một việc? | Nói nhu cầu một lần; bot gửi tới môi giới có căn | chờ chụp | Màn nhu cầu thuê | Khanh 29/11; `ten-mo-ta-bot-duyet-lan-cuoi.md:126` (Ember, mục 6) |
| 12 | Không có nguồn tin cậy, toàn spam không liên quan? | Chỉ nhận căn khớp khu, giá, số phòng; xếp theo độ hợp; mỗi lượt tối đa 5 môi giới; môi giới không nhắn thẳng | chờ chụp | Màn Đề xuất | Khanh 29/11; `ten-mo-ta…md:124-125`; `db/settings.py:143`; `renter/renter_notify.py:18` |
| 13 | Tự hẹn giờ xem nhà với từng người? | Chọn giờ rảnh trong app, môi giới chốt; nhắc trước giờ xem | chờ chụp | Chọn giờ rảnh (`/schedule/:id`) | Khanh 29/11; `renter/renter_schedule.py`; `renter_notify.py:162-171` |
| 14 | Môi giới không nói được ngôn ngữ của mình? | Dùng bot bằng 5 ngôn ngữ: English, Tiếng Việt, Русский, 中文, 한국어 | chờ chụp | Trang chính Ember (EN) | Khanh 29/11; `renter/renter_prep.py:12`, `renter_rules.py:18` |
| 15 | Không biết giá tốt nhất cho cùng một căn, dễ bị hớ? | Giữ lại các căn ưng ý, xem cạnh nhau | — | So sánh | Khanh 29/11 nêu nỗi đau; tính năng chỉ giải quyết một phần (so sánh) → **chờ Khanh quyết có lên trang không** |
| 16 | Không nắm giá thị trường theo loại 1/2/3PN, khu vực? | **Chưa có tính năng cho khách thuê đã xác minh** | — | — | Khanh 29/11; không lên trang |

## C. Sắp có (nằm trên nhánh chưa gộp — đặt cuối, ghi «sắp có»)

| # | Nỗi đau | Tính năng | Nguồn |
|---|---|---|---|
| 17 | chưa có nguồn | Gõ @bot ở bất kỳ chat nào, ra căn dạng dòng (inline) | `.coord` / memory 29/11 «Inline + Guest + Secretary» |
| 18 | chưa có nguồn | Chế độ khách: trang /s/ tự theo khách | như trên |
| 19 | chưa có nguồn | Trợ lý soạn sẵn tin, môi giới bấm gửi | như trên |

## Ghi chú trạng thái ảnh (khi nộp)

- Ảnh mini app khối 1 (Quản lý căn), 2, 3, 4: chụp từ code v3 trên máy này, dữ liệu mẫu trong DB tạm (không đụng staging/VPS).
- Ảnh chat khối 1, 2, 3: **dựng lại theo layout Telegram** (`v3/chat.py`, Khanh 29/11: không dùng ảnh chụp Telegram), chữ bot lấy từ chuỗi thật trong code/e2e (b1: `.coord/chatshots/c01.json`; b2: `feat_clients.py:812-830`; b3: `feat_match.py:421-428`). Câu đầu của MG ở b2 («Chị Lan cần thuê…») và tin gốc ở b1 là **mẫu minh hoạ**, không phải chuỗi đã xác minh.
- Chưa có ảnh chat: khối 4 và mọi khối Ember (khung «Ảnh chờ dựng»). Khối 5–8 chưa dựng thành khối trên trang, chỉ nằm trong bảng.
- Màu khung chat là minh hoạ Telegram, không phải UI sản phẩm; CSS trang chỉ dùng token (0 mã hex), tương phản 0 cặp trượt.

## Đầu trang và dải end-to-end (Khanh 29/11)

- Hero VI: «Giải pháp toàn diện cho thuê bất động sản» / «Từ đăng tin đến chốt deal, cho môi giới và người tìm thuê.» EN: «The end-to-end solution for rental agents and renters».
- Dải cuối trang: Đăng căn → Khớp khách → Gửi căn → Lịch xem → Chốt deal.
- **Về chữ «chốt»:** code có luồng thật: đổi căn sang «đã thuê» thì bot đề nghị ghi deal (`db/deals.py:31 offer_deal_after_status`, `create_deal` dòng 154), có trang `/deals` và nút «Ghi deal». Code chỉ **ghi nhận deal và hoa hồng**, không có hợp đồng. Vì vậy dùng «chốt deal», KHÔNG ghi «chốt hợp đồng». Chưa có ảnh/khối riêng cho bước này (mục 10, chưa có nguồn nỗi đau).

## Vì sao TrueNest ra đời + lời kêu gọi cuối trang (Khanh 29/11, qua phiên Sân thử)

- Khối «Vì sao TrueNest ra đời»: **bản nháp suy từ tính năng** (memory project-todo-khanh.md, Việc để sau), KHÔNG phải động cơ cá nhân của Khanh; Khanh chưa duyệt. Chỉ 3 ý ngắn: tin rải rác, người thuê hỏi từng MG, TrueNest gom kho + khớp đúng MG. Không có số liệu (chưa ai viết thành số).
- Cuối trang đúng hai lối: «Nhập nhu cầu thuê» → bot Ember; «Xem kho tin TrueNest» → `/kho` (route công khai có thật, `webapp/server.py:562`). Đường dẫn tương đối `/kho`: khi đưa lên tên miền thật phải đổi thành URL đầy đủ. Khối «Sắp có» không còn nút. Hero vẫn có Mở Daisy / Mở Ember (đầu trang, không phải phần cuối).

## Cập nhật chat dựng lại (29/11, theo điều phối)

Tất cả ảnh chat dựng bằng HTML/CSS theo layout Telegram (`chat.py`, `ember_chats.py`); câu chữ bot lấy đúng câu thật, không chế câu mới:
- b1 `.coord/chatshots/c01.json` (tin gốc của MG là mẫu minh hoạ); b2 `c10.json` «Em tìm được 3 tin phù hợp…»; b3 `feat_match.py:421-428`; b4 `reminders/feat_notify.py:318-325` (tin nhắc tin cũ >14 ngày; tên căn là dữ liệu mẫu).
- Ember b11 `renter_text.py` (xác nhận nhu cầu + đã lưu), b12 `feat_renter_outbox.py:142-169` (đề xuất mới), b13 `renter_text.py:829-840` + `feat_renter_outbox.py:185-204` (đã chốt giờ + nhắc 30 phút), b14 `feat_renter.py:166` (chọn ngôn ngữ). Chuỗi **tiếng Anh**, dùng cho cả trang VI và EN (chưa lấy bản vi). Mã nhu cầu abc123, tên MG Lan Anh, SĐT, giờ xem là ví dụ thay {placeholder}.
- Bot khách trong code tên «TrueNest», không có chữ «Ember»; tiêu đề khung chat ghi «TrueNest · Renter assistant». Bot KHÔNG gửi thẻ căn từng cái trong chat (chỉ nút mở mini app); không có nút Shortlist/Skip trong chat.
- Chưa xác nhận: nhãn nút inline 6 quận (có dấu hay không), câu en của tin huỷ/đổi giờ.
- Ảnh trang: `shots/V3-NN-<390|1280>-<sang|toi>-<khối>.png`, 13 màn × 4 = 52 ảnh, mỗi màn một ảnh.

## Màu khung chat = token bộ cl (29/11, Khanh)

Chat dựng lại dùng đúng token `webapp/static/v3/tokens.css` bộ `cl`, sáng và tối (nền `--b-bg`, bong bóng bot `--b-surface`, bong bóng khách `--b-primary` chữ `--b-on-primary`, nút inline `--b-surface-2`, tiêu đề `--b-bar`); không còn xanh Telegram, 0 mã hex. Độ tương phản đo bằng cùng công thức WCAG (token đọc trực tiếp): sáng — chữ trên bong bóng bot 17,65; giờ 6,31; chữ trên bong bóng khách 5,06; nút inline 15,17; tiêu đề 16,73; link forward 5,99. Tối — 14,17; 5,23; 5,95; 12,53; 15,80; 6,32. Thấp nhất 5,06 ≥ 4,5, 0 cặp trượt.

## Trang thật (29/11, Khanh duyệt mẫu: «duyệt rồi code đi»)

- Route công khai `GET /gioi-thieu` (`webapp/landing_public.py`, template `webapp/landing_template.html`, tài nguyên `webapp/static/landing/`). Không dùng `/` vì `GET /` đã là chuyển hướng cho link bot cũ (`server.py` `_legacy_v1_redirect`); slug riêng không đụng `/v2`, `/v3`, `/s/`, `/kho`, `/api`.
- Song ngữ vi/en qua `?lang=` (mặc định theo Accept-Language), nút VI/EN và sáng/tối trong trang. Chỉ phông tự lưu `static/v2/fonts`, màu qua `static/v3/tokens.css`; og:image `static/landing/og.jpg` (1200×630), meta mô tả.
- Hai nút cuối trang: Ember (`https://t.me/<RENTER_BOT_USERNAME>`) và `/kho`. Nút Daisy ở đầu trang dùng `core.config.BOT_USERNAME`. Thiếu tên bot thì nút đó bị bỏ, không trỏ vào trống.
- Dòng liên hệ «[chờ Khanh]» KHÔNG đưa lên trang thật (chưa có thông tin liên hệ).
- Khối «Vì sao TrueNest ra đời» vẫn là bản nháp suy từ tính năng; Khanh duyệt mẫu có khối này.
- Ảnh trang thật: `ui/mock-landing-2026-11-29/real/LP-NN-<390|1280>-<sang|toi>-<khối>.png`.
