# Hồ sơ hai bot — Khanh duyệt lần cuối (27/11/2026)

Số ký tự đếm theo đơn vị UTF-16 (cách Telegram đếm; emoji tính 2) trên đúng chuỗi trong `deploy/vps/set_bot_profile_staging.py`. Giới hạn của Telegram: tên 64, mô tả 512, mô tả ngắn 120. Dấu ⏎ là chỗ xuống dòng.
Chưa đặt lên bot (chưa chạy `--apply`). Mọi tệp:dòng đều đọc ở code main 0715a2b2.

## 0. Tên, mô tả, mô tả ngắn

### Bot môi giới @truenest_assistant_stagingbot: Daisy (một bản dùng cho mọi ngôn ngữ)

| Mục | Chữ | Ký tự |
|---|---|---|
| Tên, phương án A (đề xuất) | Daisy · Trợ lý ảo TrueNest | 26/64 |
| Tên, phương án B | Daisy · Trợ lý ảo môi giới Đà Nẵng | 34/64 |
| Mô tả | Em là Daisy, trợ lý ảo môi giới cho thuê Đà Nẵng (bản thử). ⏎⏎ 📥 Chuyển tiếp tin từ Telegram, Zalo, WhatsApp, em lên thẻ căn. ⏎ 🏠 Trang căn chuyên nghiệp đầy đủ hình ảnh, thông tin để gửi khách. ⏎ 📅 Khách tự hẹn, em hỗ trợ chốt lịch xem. ⏎ 👥 Có khách, ghi nhu cầu ở Quản lý khách, em lọc căn hợp. ⏎ 🤝 Kho chưa có, em nhắn môi giới có căn hợp giúp anh/chị. ⏎ 🔒 Thông tin liên hệ khách mới chỉ mở khi đã chốt lịch. ⏎ 📱 Làm hết trong mini app. ⏎ ✍️ Tin càng đủ chi tiết càng dễ khớp. ⏎⏎ ⚠️ Chưa xử lý tin đăng trên Facebook. | 510/512 |
| Mô tả ngắn | Em lo việc vặt cho môi giới cho thuê Đà Nẵng: thẻ căn, trang căn gửi khách, tìm căn hợp, chốt lịch xem. | 103/120 |

### Bot khách @truenest_sale_stagingbot: Ember (bản en làm chuẩn; Telegram để ngôn ngữ khác sẽ thấy bản en)

| Ngôn ngữ | Tên (ký tự) | Mô tả (ký tự) | Mô tả ngắn (ký tự) |
|---|---|---|---|
| en (mặc định) | Ember · TrueNest Rental Assistant (33) | Hi, I'm Ember, your Da Nang rental helper (beta). ⏎⏎ 😩 Posted in a group and got buried in agent comments, DMs and homes that don't fit? ⏎ 📝 Tell me your needs once. ⏎ 🏠 Only homes matching your area, budget and bedrooms, from up to 5 agents at a time. ⏎ 🖼️ Photos and comparison in one place: keep what you like, skip the rest. ⏎ 📅 Book a viewing in the app; the agent confirms the time. ⏎ 🔒 Both sides' contact details show once it's confirmed. ⏎ ✏️ Check or update your request in the mini app. ⏎⏎ Free for renters. (508) | Rent in Da Nang without digging through comments: only homes that fit your needs, with photos, viewings booked in-app. (118) |
| vi | Ember · Trợ lý ảo thuê nhà TrueNest (35) | Chào bạn, mình là Ember, trợ lý thuê nhà ở Đà Nẵng (bản thử). ⏎⏎ 😩 Đăng tìm nhà trên nhóm là ngập bình luận, tin nhắn môi giới và căn không đúng ý? ⏎ 📝 Bạn chỉ cần nói nhu cầu một lần. ⏎ 🏠 Chỉ nhận căn khớp khu vực, ngân sách, số phòng, mỗi lượt tối đa 5 môi giới. ⏎ 🖼️ Ảnh và bảng so sánh ở một chỗ. Giữ căn ưng, bỏ qua căn không ưng. ⏎ 📅 Đặt lịch xem ngay trong app, môi giới chốt giờ. ⏎ 🔒 Thông tin liên hệ hai bên chỉ hiện khi đã chốt lịch. ⏎ ✏️ Xem và cập nhật nhu cầu trong mini app. ⏎⏎ Miễn phí cho người thuê. (507) | Thuê nhà Đà Nẵng không cần lục bình luận: chỉ căn hợp nhu cầu, có ảnh, hẹn xem ngay trong app. (94) |
| ko | Ember · TrueNest 임대 도우미 (23) | 안녕하세요, 다낭 집 구하기 도우미 Ember예요 (테스트 버전). ⏎⏎ 😩 그룹에 글을 올렸다가 중개인 댓글, DM, 맞지 않는 매물에 파묻히셨나요? ⏎ 📝 원하는 조건을 한 번만 알려 주세요. ⏎ 🏠 지역, 예산, 침실 수에 맞는 매물만, 한 번에 최대 5명의 중개인에게서 받아요. ⏎ 🖼️ 사진과 비교표를 한곳에서 보고, 마음에 드는 집은 저장, 나머지는 건너뛰세요. ⏎ 📅 앱에서 집 보기를 예약하면 중개인이 시간을 확정해요. ⏎ 🔒 양측 연락처는 일정이 확정된 뒤에만 보여요. ⏎ ✏️ 미니 앱에서 요청을 확인하고 수정할 수 있어요. ⏎⏎ 세입자는 무료예요. (307) | 댓글 뒤질 필요 없는 다낭 집 구하기: 조건에 맞는 매물만, 사진과 함께, 앱에서 바로 집 보기 예약. (57) |
| zh | Ember · TrueNest 租房助手 (21) | 你好，我是 Ember，你在岘港的租房小帮手（测试版）。 ⏎⏎ 😩 在群里发了找房帖，结果被中介评论、私信和不合适的房源淹没？ ⏎ 📝 只需告诉我一次你的需求。 ⏎ 🏠 只收到符合你区域、预算和卧室数的房源，每轮最多 5 位中介。 ⏎ 🖼️ 照片和对比表集中在一处，喜欢的收藏，其余跳过。 ⏎ 📅 在应用内预约看房，由中介确认时间。 ⏎ 🔒 看房时间确认后，双方才能看到彼此的联系方式。 ⏎ ✏️ 可在小程序中查看和更新需求。 ⏎⏎ 租客免费使用。 (214) | 在岘港租房，不用翻评论：只看符合需求的房源，附照片，在应用内直接预约看房。 (37) |
| ru | Ember · помощник TrueNest по аренде (35) | Привет, я Ember, помощник по аренде в Дананге (тестовая версия). ⏎⏎ 😩 Написали в группу и утонули в сообщениях агентов и неподходящих вариантах? ⏎ 📝 Расскажите, что нужно, один раз. ⏎ 🏠 Только жильё по вашему району, бюджету и числу спален, до 5 агентов за раз. ⏎ 🖼️ Фото и сравнение в одном месте, сохраняйте нужное. ⏎ 📅 Запись на просмотр в приложении, агент подтверждает время. ⏎ 🔒 Контакты обеих сторон видны после подтверждения просмотра. ⏎ ✏️ Запрос можно менять в мини-приложении. ⏎⏎ Для арендаторов бесплатно. (507) | Аренда в Дананге без поиска по комментариям: только подходящее жильё с фото и запись на просмотр в приложении. (110) |

Khanh cần chọn hoặc lưu ý:
- Chọn tên bot môi giới: A hay B.
- Mô tả Daisy là bản của điều phối (kiểu icon đầu dòng), đã thay dòng 🔔 bằng dòng 🔒 (mục 11). Mô tả Ember vi đúng 512/512.
- Bản ko/zh/ru do máy dịch từ bản en, chưa có người bản ngữ đọc lại.
- Đặt tên bằng API chỉ đổi tên hiển thị, @username giữ nguyên. Tên hiện tại "TrueNest Assistant Staging" / "TrueNest_Sale_Staging" sẽ không còn chữ Staging.
- Trong chat, bot vẫn tự xưng "Linh" cho tới khi sửa code (`bot.py:409`, `zalo_bridge/core.js:33`, `whatsapp_bridge/bridge.py:498`; danh sách đủ ở mục E của `docs/pilot/ho-so-bot-de-duyet.md`). Nên sửa cùng lúc với lần đặt tên.

## 1. Ý "nhập đủ thông tin để dễ khớp khách": đưa vào những chỗ nào
- **Mô tả bot môi giới:** có dòng "✍️ Tin càng đủ thông tin càng dễ khớp."
- **Hướng dẫn:** mục 3b mới trong `docs/pilot/huong-dan-moi-gioi.md`. Bảng dưới đây đọc từ code:

| Trường của căn | Vai trò khi khớp khách | Căn thiếu trường này | Code |
|---|---|---|---|
| Giá | Bắt buộc | Không bao giờ được gửi cho khách | `db/matching.py:412` |
| Ảnh | Bắt buộc ≥1; ≥3 ảnh được cộng điểm | 0 ảnh thì không được gửi | `:413`, `:613` |
| Khu (quận/phường) | Điều kiện cứng | Bị loại nếu khách có yêu cầu khu | `:356-361` |
| Số phòng ngủ | Điều kiện cứng (trừ studio) | Bị loại nếu khách có yêu cầu số phòng | `:349-355` |
| Loại nhà | Điều kiện cứng | Bị loại nếu khách có yêu cầu loại nhà | `:365-367` |
| Diện tích, nội thất, số điện thoại, mô tả gốc, thú cưng | Tính vào độ đầy đủ: ≥80 thì điểm khớp ×1,2, <50 thì ×0,9 | Xếp thấp hơn | `:617-626`, `core/utils.py:147-181` |
| Ngày trống, thời hạn thuê, nhận khách nước ngoài, xe điện, tiện ích, view | Cộng điểm khi khách hỏi đúng ý đó | Được nửa điểm hoặc 0 điểm | `:453-538` |
| Ngày xác nhận còn trống | Nhân hệ số 1,0 / 0,9 / 0,7 / 0,5 theo tuổi tin | Quá 60 ngày thì bị ẩn | `:39-47`, `:426-437` |

- **Tin mời mẫu:** thêm câu "Bài nhập càng đủ thông tin (giá, khu, số phòng, ảnh, diện tích…) thì căn càng dễ được khớp với khách."
- **Khanh cần biết: hiện có hai thước điểm khác nhau.**
  - Thước dùng để xếp hạng khi khớp khách là độ đầy đủ (`core/utils.py:147`). Môi giới không nhìn thấy thước này.
  - Thước môi giới nhìn thấy là "điểm tin X/100" và "Độ đầy đủ X%", tính bằng `listing_quality` (`core/schema.py`). Thước này quyết định căn có lên kho chung `/kho` hay không: phải trên 65 điểm (`db/public_stock.py:21`).
  - Hai thước gần giống nhau nhưng không trùng.
  - Bot đang nói "tin điểm cao được ưu tiên cho khách thấy trước" (`intake/feat_intake.py:7437`). Câu này chỉ đúng một phần.

## 2. Đường "nhập nhu cầu khách → gợi ý căn → chưa có căn thì đăng tìm liên môi giới": ĐÃ CÓ, lệch 3 điểm
| Bước | Trạng thái | Code |
|---|---|---|
| Tạo khách và nhu cầu (bot và mini app v3) | Đã có | `broker_clients/feat_clients.py:742-795`; `v3/pages-forms-client.js:103-153` |
| Gợi ý căn hợp | Đã có nhưng **không tự hiện**. Môi giới phải bấm "🔍 Tìm tin phù hợp" (bot) hoặc "Gửi căn" ở chi tiết khách (v3) | `feat_clients.py:784`; `v3/pages-clients.js:218` |
| Căn được gợi ý lấy từ đâu | **Chỉ kho của chính môi giới đó**, không lấy kho chung | `db/matching.py:711-727` |
| 0 căn khớp thì gợi ý đăng tìm liên môi giới | Đã có. Bot có nút "📣 Đăng tìm liên môi giới"; v3 hiện "Chưa có căn khớp" kèm nút. Nút này hiện cả khi CÓ căn khớp | `feat_clients.py:1757-1783`; `v3/pages-matches.js:147-154` |
| Môi giới đăng căn mới hợp khách của chính mình → được báo | Đã có. Cần gói Premium; đợt thử bật pilot nên ai cũng có | `db/listing_match_notice.py:23-65`; `db/gate.py:43` |
| Môi giới đăng căn mới hợp nhu cầu liên môi giới đang mở → chủ căn được báo | Đã có, tối đa 5 tin mỗi ngày cho mỗi môi giới | `db/xbroker.py:143-181`, `:228-231` |
| Giới hạn | Gói Free có 3 lượt đăng tìm; đợt thử bật pilot thì không giới hạn. Nhu cầu khách phải có khu, ngân sách hoặc số phòng | `db/trial.py:124`; `db/matching.py:111-128` |

Mô tả và hướng dẫn viết đúng như code: "nhập nhu cầu… Daisy gợi ý căn hợp **trong kho**". Hướng dẫn ghi rõ bấm nút nào. Không hứa tự gợi ý ngay khi lưu khách.

## 3. Tính năng có thật trong code và đã nằm trong mô tả chưa
| Tính năng (code) | Có trong mô tả bot? | Nếu chưa thì nói ở đâu |
|---|---|---|
| MG: chuyển tiếp tin/ảnh để tạo căn (`bot.py:986`, `:2443`) | Có | |
| MG: nối Zalo/WhatsApp (`intake/feat_zalo.py:16`, `feat_whatsapp.py:29`) | Có | |
| MG: trang chia sẻ `/s/`, khách tự đặt lịch (`webapp/server.py:547-558`) | Có | |
| MG: quản lý khách, gợi ý căn, liên môi giới | Có | |
| MG: báo khi có khách cần căn hợp kho | Không: dòng 🔔 đã thay bằng dòng 🔒 (mục 11) | Hướng dẫn mục 3 |
| MG: lịch xem (`bot.py:2410`, `v3/pages-viewings.js`) | Không, bỏ vì không vừa 512 ký tự | Hướng dẫn mục 4; menu /viewings |
| MG: mẫu tin nhắn, hoa hồng/deal, Cần xem, Dashboard, thông báo, mời bạn /moi, Premium, mặc định căn /macdinh | Không, bỏ vì không vừa | Có trong mini app (trừ /macdinh); xem mục 4 |
| MG: kho chung công khai `/kho` | Không, bỏ vì chưa chắc nên hứa trong đợt thử | |
| Khách: tìm nhà bằng 5 ngôn ngữ (`renter/renter_menu.py:14`) | Có (mô tả viết đủ 5 thứ tiếng) | |
| Khách: nhận căn, giữ lại căn ưng ý (`server.py:486-507`, `v2/pages-kept.js`) | Có ("shortlist") | |
| Khách: đặt lịch xem (`v2/pages-schedule.js:112`) | Có | |
| Khách: được nhắc trước giờ xem (`renter/renter_notify.py:162-171`) | Không, bỏ để nhường chỗ cho ý chống tin rác | Mục 8 |
| Khách: hỏi cảm nhận sau buổi xem (`renter/renter_debrief.py`) | Không, bỏ vì không phải lý do để khách bấm Bắt đầu | |
| Khách: kho căn cho khách (`server.py:502-505`) | Không | |

"Xin coi căn" phía môi giới: không có chuỗi này trong code. Chỉ có khách xin xem căn trong kho (`server.py:504`). Vì vậy không ghi vào mô tả.

## 4. Menu lệnh "/": đề xuất
Đây là sửa code (`account/feat_menu.py:17`, `renter/renter_menu.py:16`), không đặt bằng `--apply`, vì bot ghi đè menu mỗi lần khởi động.

- **Bot môi giới.** Hiện có 6 lệnh: menu, clients, viewings, premium, thongbao, help.
- Đề xuất 9 lệnh: **menu, clients, viewings, linkzalo, linkwhatsapp, macdinh, thongbao, premium, help**.
- Ba lệnh thêm vào là ba lệnh **không có lối vào nào khác**: không nút bấm, không trang mini app.

| Lệnh ngoài menu | Có lối vào khác? | Đề xuất |
|---|---|---|
| /linkzalo, /linkwhatsapp | **Không có** | Thêm vào menu |
| /unlinkzalo, /unlinkwhatsapp | **Không có** | Giữ ngoài menu: ít dùng, hướng dẫn mục 5 đã ghi |
| /macdinh | **Không có** trên giao diện; chỉ có API (`server.py:795-798`) | Thêm vào menu, hoặc làm trang trong Cài đặt |
| /contacts, /phone | Có (`v3/pages-settings.js:379`) | Giữ ngoài menu |
| /edit | Có (`v3/pages-forms-listing.js:551`); chưa kiểm lối vào từ chi tiết căn | Giữ ngoài menu |
| /templates, /commission, /shares, /moi | Có (`pages-clients.js:31-32`, `pages-listings.js:214`, `pages-settings.js:375`) | Giữ ngoài menu |
| /skip, /huy | Lệnh dùng giữa luồng hỏi đáp; chưa kiểm nút tương đương | Giữ ngoài menu |
| /matchstats | Chưa kiểm | Giữ ngoài menu |
| /approve, /pilotmode, /metrics, /deallog, /baocao (admin); /testtier (test) | Không cần | Giữ ngoài menu |

- **Bot khách.** Hiện có: start, me. **Đề xuất giữ nguyên**: /my trùng với /me, còn /cancel đã có nút Huỷ (`renter/feat_renter.py:250`).

## 5. Chỗ nên nhắc "thêm thông tin để dễ khớp khách" (CHƯA sửa code)
1. **Tin sau khi bấm Lưu** (`intake/feat_intake.py:3657-3660`).
   - Hiện tại chỉ gợi ý giá điện, giá nước, phí quản lý. Ba trường này không ảnh hưởng gì tới việc khớp khách.
   - Đề xuất câu: "Để dễ khớp khách hơn, thêm: {trường còn thiếu trong: diện tích, nội thất, ảnh (dưới 3), ngày trống, tiện ích}."
2. **Chi tiết căn trong bot** (`listings/feat_listings.py:437`).
   - Đề xuất thêm dòng: "🎯 Thiếu {khu / số phòng / loại nhà}: căn sẽ không hiện cho khách đang tìm theo mục này."
   - Chỉ hiện khi căn thiếu một trong ba trường đó.
3. **Chi tiết căn mini app v3** (`webapp/static/v3/pages-listings.js:712`).
   - Thêm dòng phụ dưới "Thiếu N mục", cùng câu với đề xuất 2.
   - Nghi có lỗi: v3 có sẵn bảng "Vì sao X/100" (`:871-874`) nhưng không có nút nào mở bảng đó. v2 thì có nút "Điểm AI". Chưa mở app để xác nhận.


## 6. Bot khách Ember: mỗi lời hứa trong mô tả phải có cơ chế thật
Mô tả Ember (mục 0) viết theo **nỗi khổ của khách**, mỗi ý một icon đầu dòng. Đăng tìm nhà trên nhóm thì bị:
- ngập bình luận, tin nhắn và spam từ môi giới;
- nhận toàn căn không đúng nhu cầu;
- phải mở từng bình luận để xem ảnh và nhắn riêng từng môi giới để hỏi.

| Lời hứa trong mô tả | Cơ chế trong code | Trạng thái |
|---|---|---|
| Gửi nhu cầu một lần | Khách tạo một yêu cầu trong bot. Mỗi khách tối đa 3 yêu cầu trong 7 ngày | Đã có |
| Chỉ nhận căn khớp khu vực, ngân sách, số phòng | Môi giới chỉ gửi được căn qua `submit_propose`. Máy chủ tự tính lại điều kiện cứng; căn không khớp thì báo lỗi 422 (`webapp/api.py:1734-1785`; `db/matching.py:808`) | Đã có. Ngoại lệ là căn "gần khớp" (lệch một tiêu chí: giá vượt tối đa 20% hoặc quận liền kề), và chỉ hiện khi khách tự bấm mời (`db/near_match.py:50-82`) |
| Xếp theo độ hợp | Thứ tự: căn còn trống trước, rồi điểm hợp giảm dần, rồi giá tăng dần (`renter/renter_offers.py:564-571`) | Đã có |
| Mỗi lượt tối đa 5 môi giới | `LEAD_BROKERS_PER_ROUND` = 5 (`db/settings.py:143`; `db/renter_owner.py:54-71`). Khách muốn thêm vòng thì tự bấm | Đã có |
| Môi giới không nhắn thẳng cho khách | Không có kênh nhắn tự do giữa môi giới và khách; mọi tin đi qua bot. Tin báo căn mới được gom: 15 phút sau đề xuất đầu, các tin sau cách nhau ít nhất 3 giờ, không nhắn từ 22:00 tới 07:00 giờ VN (`renter/renter_notify.py:18`, `:229-251`) | Đã có |
| Số của khách được giấu | Khách chỉ đưa số khi đặt lịch. Số chỉ mở cho môi giới đã chốt giờ xem (`renter/renter_schedule.py:381-430`, `:855-911`) | Đã có |
| Ảnh ngay trên thẻ căn | Màn Đề xuất: 1 ảnh trên mỗi thẻ (`v2/pages-offers.js:80-87`). Trang `/s/` có ảnh lớn và thư viện ảnh (`webapp/share.py:526`, `:836`) | Đã có |
| So sánh căn cạnh nhau | Màn Đề xuất có nút chuyển sang so sánh, cần từ 2 căn; so 9 trường (`v2/pages-offers.js:149-194`). Trang `/s/` so 17 trường (`share.py:927-981`) | Đã có |
| Giữ (shortlist) / Bỏ qua | `skip_home` ẩn căn và cả bản trùng do môi giới khác gửi; có nút Hiện lại (`renter/renter_offers.py:541-549`, `:788`) | Đã có. Chỉ trong một yêu cầu: không chặn căn tương tự, không nhớ sang yêu cầu sau |
| Đặt lịch xem trong app, không cần nhắn môi giới | Mục 8 | Đã có |
| Xem và cập nhật nhu cầu trong mini app | Mục 7 | Xem và sửa: đã có. Đóng và tạo mới: CHƯA CÓ trong mini app |
| Miễn phí cho người thuê | Lời chào hiện tại đã nói vậy (`renter/renter_text.py:101`) | Đã có |

**Không hứa trong mô tả**, vì code chưa làm:
- "Không bao giờ nhận căn không đúng nhu cầu": vẫn có nhánh căn gần khớp, dù chỉ mở khi khách bấm.
- "Chỉ căn chất lượng / đã kiểm duyệt": ngưỡng 50 điểm chỉ áp trong 30 phút ưu tiên đầu (`db/lead_priority.py:222-254`).
- "Tối đa N tin mỗi ngày": CHƯA CÓ trần tổng số tin bot gửi khách mỗi ngày.
- "Chỉ căn khớp tốt nhất": môi giới tự chọn căn để gửi. Máy chỉ chọn sẵn 5 căn điểm cao nhất (`api.py:1628`). Ở màn khách, CHƯA CÓ ngưỡng điểm và CHƯA CÓ trần tổng số căn cho mỗi yêu cầu (mỗi môi giới tối đa 5 căn, `db/match.py:935`). Vì vậy mô tả viết "xếp theo độ hợp", không viết "chỉ căn tốt nhất".
- Báo cáo căn hay môi giới ngay trong bot: CHƯA CÓ. Chỉ trang `/s/` có nút báo cáo (`share.py:1630`).

## 7. Mini app khách: quản lý nhu cầu
| Thao tác | Trạng thái | Code |
|---|---|---|
| Xem nhu cầu | Đã có. Trang chính `/v2/me` có dòng Yêu cầu và chọn được giữa các yêu cầu; màn `/request/:id` | `v2/pages-me.js:77-99`; `v2/pages-request.js:11` |
| Sửa nhu cầu | Đã có, tối đa 3 lần mỗi yêu cầu (`RENTER_EDITS_MAX`), chỉ khi yêu cầu còn mở | `server.py:485` (PUT); `renter/renter_rules.py:580-591`; `db/settings.py:141` |
| Đóng nhu cầu | **CHƯA CÓ trong mini app.** Chỉ đóng được trong bot (`renter/feat_renter.py:1565`). Yêu cầu tự hết hạn sau 7 ngày | `db/settings.py:137` |
| Tạo nhu cầu mới | **CHƯA CÓ trong mini app.** Chỉ tạo trong bot (/start) | Không có route POST tạo yêu cầu trong `server.py` |

Mô tả chỉ hứa "xem và cập nhật nhu cầu trong mini app". Không hứa đóng hay tạo mới trong mini app.

## 8. Đặt lịch xem: hai đường
| Bước | Trạng thái | Code |
|---|---|---|
| Đặt lịch ngay trong chat bot | **CHƯA CÓ luồng chọn giờ trong chat.** Nút "Đặt lịch" trong bot mở mini app | `renter/feat_renter.py:294-295`; `feat_renter_outbox.py:184`, `:210` |
| Đặt lịch trong mini app | Đã có. Màn Đề xuất có nút "Đặt lịch xem {n} căn", dẫn sang `/schedule/:id`. Chọn trong 7 ngày tới, đặt trước ít nhất 4 giờ | `v2/pages-offers.js:50`; `v2/pages-schedule.js:112`; `db/viewing_bands.py:16-19` |
| Đặt lịch qua link môi giới gửi (`/s/`) | Đã có | `server.py:550`; `share.py:711` |
| Môi giới chốt giờ | Đã có. Môi giới nhận tin, chốt hoặc từ chối; chốt thì mở số cho nhau | `renter_schedule.py:471`, `:855`, `:1001`; `server.py:542-545` |
| Nhắc trước buổi xem | Đã có: 20:00 tối hôm trước và 30 phút trước giờ xem; 1 giờ sau giờ xem hỏi cảm nhận | `renter/renter_notify.py:162-181` |

Vì vậy mô tả viết "đặt lịch xem trong app". Câu "đặt lịch qua bot" chỉ đúng theo nghĩa bấm nút trong bot thì mở app.

## 9. Thông tin thị trường cho khách: **staging chưa có dữ liệu → chưa hứa trong mô tả**
- Code: `geo/market_cells.py`. Mỗi ô là quận × số phòng ngủ, tính riêng hai nguồn RID (facebook) và Nhà Tốt. Ô cần ít nhất 10 tin trong 30 ngày (`MIN_N`, `:25`). Thiếu tệp hoặc thiếu một nguồn thì hiện "chưa đủ dữ liệu" (`:366-393`).
- Số này hiện ở ba chỗ: thẻ xác nhận yêu cầu trong bot (`renter/feat_renter.py:242`, `:301`); nhãn rẻ hơn/đắt hơn giá vùng trên thẻ Đề xuất (`renter_offers.py:555-559`); tin kho 2 giờ. Mini app v2 có nhận số này nhưng không vẽ ra.
- **Đo 27/11:** staging trỏ `MARKET_CELLS_PATH=/var/lib/truenest/staging/market_cells.db` nhưng **tệp không có**. Trên cả VPS không có tệp `market_cells*.db` nào, prod cũng vậy. Nghĩa là khách staging **luôn thấy "chưa đủ dữ liệu"**. Làm mới DB không ảnh hưởng gì tới việc này.
- Bot Windows có tệp `data/market_cells.db` dựng ngày 11/11, dữ liệu mới nhất: RID 25/10, Nhà Tốt 12/10. Số ô đạt ngưỡng ≥10 tin: RID 44/63 ô, Nhà Tốt 37/73 ô.
- Muốn hứa ý "so sánh với giá thị trường" thì phải chọn một trong hai cách:
  - chép tệp này lên staging (số cũ khoảng 1 tháng);
  - dựng lại bằng `scripts/build_market_cells.py` từ dữ liệu mới.
- Sau đó mới thêm dòng vào mô tả, ví dụ en: "📊 See local market prices for each offer." Mô tả en chỉ còn 4 ký tự trống, nên phải bớt chữ khác.

## 10. Câu giới thiệu khi khách bấm Bắt đầu (sửa code `renter/renter_text.py`, CHƯA sửa)
Câu hiện tại (en, `:101`): "Hello! TrueNest's renter service is free. Contact details go only to the agent you choose."
Đề xuất, mỗi ý đều đã có cơ chế ở mục 6–8:
- en: "Hi, I'm Ember! Send me your rental needs once: you get only homes that match, from up to 5 local agents, with photos to compare and book viewings in the app. Your contact goes only to the agent you book with. You can check or update your request in the mini app (Menu button). Free for renters."
- vi: "Chào bạn, mình là Ember! Bạn gửi nhu cầu một lần: chỉ nhận căn khớp, từ tối đa 5 môi giới địa phương, có ảnh để so sánh và đặt lịch xem ngay trong app. Số của bạn chỉ tới môi giới bạn đặt lịch. Bạn xem và cập nhật nhu cầu trong mini app (nút Menu). Miễn phí cho người thuê."
- ko: "안녕하세요, Ember입니다! 조건을 한 번만 보내 주세요. 최대 5명의 현지 중개인에게서 조건에 맞는 매물만 사진과 함께 받아 비교하고, 앱에서 바로 집 보기를 예약할 수 있습니다. 연락처는 예약한 중개인에게만 전달됩니다. 요청은 미니 앱(메뉴 버튼)에서 확인하고 수정할 수 있습니다. 세입자는 무료입니다."
- zh: "你好，我是 Ember！只需提交一次租房需求：你只会收到最多 5 位当地中介发来的匹配房源，附照片可对比，并可在应用内预约看房。你的联系方式只发给你预约的中介。可在小程序（菜单按钮）中查看和更新需求。租客免费。"
- ru: "Привет, я Ember! Отправьте запрос один раз: вы получите только подходящее жильё от не более чем 5 местных агентов, с фото для сравнения и записью на просмотр в приложении. Ваш контакт получит только агент, к которому вы записались. Запрос можно смотреть и менять в мини-приложении (кнопка «Меню»). Для арендаторов бесплатно."
- Bản ko, zh, ru do máy dịch, chưa có người bản ngữ soát.


## 11. Số liên lạc chỉ mở khi hai bên đã chốt lịch: đúng ở đâu, ngoại lệ ở đâu
| Đường | Số khách tới môi giới | Số môi giới tới khách | Code |
|---|---|---|---|
| Khách từ bot khách (Ember) với môi giới | Khách đưa số lúc đặt lịch, nhưng số **chỉ mở khi môi giới chốt giờ** (ghi `contact_released_at`) | Khách **chỉ thấy số môi giới ở lịch đã chốt** (trạng thái `booked`) | `renter/renter_schedule.py:855-911` (chốt giờ); `:175-188`, `:330-342` (khách thấy số khi `status='booked'`) |
| Khách lạ đặt lịch qua link `/s/` môi giới gửi | **Che** tới khi môi giới xác nhận. Tin báo môi giới ghi "số hiện sau khi anh/chị xác nhận" | **Hiện ngay** trên trang (thẻ môi giới có số, nút Gọi) | `db/share.py:491-495`, `:650-658`; `db/viewings.py:199-202`; `webapp/share.py:686`, `:820` |
| Khách quen (link gắn khách của môi giới, hoặc số trùng khách sẵn có của môi giới) đặt qua `/s/` | **Hiện ngay** (luật UX-FIX 24/11) | Hiện ngay | `db/share.py:491` (`contact_open` từ `_resolve_booking_client`) |
| Môi giới với môi giới (liên môi giới) | Không có số khách. Bài đăng chỉ hiện nhu cầu | Hai môi giới thấy số nhau khi **cả hai đồng ý kết nối**, không theo lịch xem | `broker_clients/feat_match.py:1611` (`_reveal_contacts`); `db/match.py:147-161` |

Mốc chung của đường Ember: **môi giới chốt giờ xem**. Hai chiều mở cùng lúc.

Viết câu theo đúng phạm vi đó:
- **Daisy:** thay dòng 🔔 bằng dòng "🔒 Thông tin liên hệ khách mới chỉ mở khi đã chốt lịch." (Khanh duyệt 27/11: đổi "số" thành "thông tin liên hệ") Câu này đúng với khách từ Ember và khách lạ qua `/s/`. Câu không nói số môi giới bị che, vì `/s/` hiện số môi giới ngay.
  - Hệ quả: bỏ dòng 🔔 thì mô tả Daisy không còn ý "khách cần căn, em báo ngay". Ý này vẫn có trong hướng dẫn, mục 3.
- **Ember:** "🔒 Thông tin liên hệ hai bên chỉ hiện khi đã chốt lịch." (en: "Both sides' contact details show once it's confirmed.", ngay sau dòng 📅 "the agent confirms the time") Đúng trong bot khách và mini app khách.
  - Ember không hứa gì về link `/s/` vì đó là trang môi giới gửi, không phải trang của Ember.
- **Ngoại lệ, không hứa:** khách quen của môi giới thấy số ngay; trang `/s/` luôn hiện số môi giới; liên môi giới mở số theo đồng ý kết nối.
