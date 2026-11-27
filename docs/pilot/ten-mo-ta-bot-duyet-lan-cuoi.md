# Hồ sơ hai bot — Khanh duyệt lần cuối (27/11/2026)

Số ký tự đếm bằng Python `len()` trên đúng chuỗi trong `deploy/vps/set_bot_profile_staging.py`. Giới hạn của Telegram: tên 64, mô tả 512, mô tả ngắn 120. Dấu ⏎ là chỗ xuống dòng.
Chưa đặt lên bot (chưa chạy `--apply`). Mọi tệp:dòng đều đọc ở code main 0715a2b2.

## 0. Tên, mô tả, mô tả ngắn

### Bot môi giới @truenest_assistant_stagingbot: Daisy (một bản dùng cho mọi ngôn ngữ)

| Mục | Chữ | Ký tự |
|---|---|---|
| Tên, phương án A (đề xuất) | Daisy · Trợ lý ảo TrueNest | 26/64 |
| Tên, phương án B | Daisy · Trợ lý ảo môi giới Đà Nẵng | 34/64 |
| Mô tả | Daisy - Trợ lý ảo, hỗ trợ môi giới cho thuê nhà ở Đà Nẵng (bản thử). ⏎⏎ • Kho hàng: chuyển tiếp tin đăng (ảnh + chữ) vào đây hoặc qua Zalo/WhatsApp là có thẻ căn. ⏎ • Gửi khách trang căn hộ chuyên nghiệp có ảnh, bản đồ; khách tự đặt lịch xem. ⏎ • Có khách: nhập nhu cầu ở Quản lý khách, Daisy gợi ý căn hợp trong kho; chưa có căn thì đăng tìm liên môi giới. ⏎ • Báo ngay khi có khách cần căn hợp kho của anh/chị. ⏎ • Tin càng đủ thông tin (giá, khu, số phòng, ảnh, diện tích…) càng dễ khớp khách. ⏎⏎ Bấm Bắt đầu để dùng thử. | 512/512 |
| Mô tả ngắn | Trợ lý ảo cho môi giới cho thuê Đà Nẵng: quản lý kho hàng và khách, gợi ý căn hợp, gửi khách trang căn. | 103/120 |

### Bot khách @truenest_sale_stagingbot: Ember (bản en làm chuẩn; Telegram để ngôn ngữ khác sẽ thấy bản en)

| Ngôn ngữ | Tên (ký tự) | Mô tả (ký tự) | Mô tả ngắn (ký tự) |
|---|---|---|---|
| en (mặc định) | Ember · TrueNest Rental Assistant (33) | Ember - virtual assistant for renting a home in Da Nang (test version). ⏎⏎ • Tell Ember what you need: area, budget, bedrooms, move-in date. ⏎ • Local agents send matching homes with photos and a map; shortlist the ones you like. ⏎ • Book a viewing right here and get a reminder before it. ⏎⏎ Free for renters. Tap Start to begin. (322) | Rent a home in Da Nang: tell Ember what you need, local agents send matching homes. (83) |
| vi | Ember · Trợ lý ảo thuê nhà TrueNest (35) | Ember - Trợ lý ảo giúp bạn thuê nhà ở Đà Nẵng (bản thử). ⏎⏎ • Cho Ember biết nhu cầu: khu vực, ngân sách, số phòng ngủ, ngày vào ở. ⏎ • Môi giới địa phương gửi căn phù hợp có ảnh và bản đồ; bạn giữ lại căn ưng ý. ⏎ • Đặt lịch xem nhà ngay tại đây, được nhắc trước giờ xem. ⏎⏎ Miễn phí cho người thuê. Bấm Bắt đầu để dùng. (313) | Thuê nhà Đà Nẵng: nói nhu cầu với Ember, môi giới địa phương gửi căn hợp kèm ảnh. (81) |
| ko | Ember · TrueNest 임대 도우미 (23) | Ember - 다낭에서 집 구하기를 돕는 가상 비서입니다 (테스트 버전). ⏎⏎ • 원하는 조건을 Ember에게 알려 주세요: 지역, 예산, 침실 수, 입주일. ⏎ • 현지 중개인이 사진과 지도가 있는 맞춤 매물을 보내 드립니다. 마음에 드는 집은 저장하세요. ⏎ • 여기에서 바로 집 보기를 예약하고, 방문 전에 알림을 받으세요. ⏎⏎ 세입자는 무료입니다. 아래 버튼을 눌러 시작하세요. (209) | 다낭 집 구하기: Ember에게 조건을 알려 주면 현지 중개인이 맞춤 매물을 보내 드립니다. (51) |
| zh | Ember · TrueNest 租房助手 (21) | Ember - 帮你在岘港租房的虚拟助手（测试版）。 ⏎⏎ • 告诉 Ember 你的需求：区域、预算、卧室数、入住日期。 ⏎ • 当地中介为你发送匹配的房源，附照片和地图；喜欢的可以收藏。 ⏎ • 在这里直接预约看房，看房前会收到提醒。 ⏎⏎ 租客免费使用。点击下方按钮开始。 (131) | 岘港租房：告诉 Ember 你的需求，当地中介为你发送匹配房源。 (32) |
| ru | Ember · помощник TrueNest по аренде (35) | Ember - виртуальный помощник по аренде жилья в Дананге (тестовая версия). ⏎⏎ • Расскажите Ember, что вам нужно: район, бюджет, число спален, дата заезда. ⏎ • Местные агенты пришлют подходящие варианты с фото и картой; сохраняйте понравившиеся. ⏎ • Записывайтесь на просмотр прямо здесь и получайте напоминание перед ним. ⏎⏎ Для арендаторов бесплатно. Нажмите кнопку внизу, чтобы начать. (378) | Аренда жилья в Дананге: расскажите Ember, что нужно, местные агенты пришлют варианты. (85) |

Khanh cần chọn hoặc lưu ý:
- Chọn tên bot môi giới: A hay B.
- Mô tả bot môi giới đã dùng đúng 512/512 ký tự. Muốn thêm chữ nào thì phải bớt chữ khác.
- Bản ko/zh/ru do máy dịch từ bản en, chưa có người bản ngữ đọc lại.
- Đặt tên bằng API chỉ đổi tên hiển thị, @username giữ nguyên. Tên hiện tại "TrueNest Assistant Staging" / "TrueNest_Sale_Staging" sẽ không còn chữ Staging.
- Trong chat, bot vẫn tự xưng "Linh" cho tới khi sửa code (`bot.py:409`, `zalo_bridge/core.js:33`, `whatsapp_bridge/bridge.py:498`; danh sách đủ ở mục E của `docs/pilot/ho-so-bot-de-duyet.md`). Nên sửa cùng lúc với lần đặt tên.

## 1. Ý "nhập đủ thông tin để dễ khớp khách": đưa vào những chỗ nào
- **Mô tả bot môi giới:** thêm dòng "Tin càng đủ thông tin (giá, khu, số phòng, ảnh, diện tích…) càng dễ khớp khách."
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
| MG: báo khi có khách cần căn hợp kho | Có | |
| MG: lịch xem (`bot.py:2410`, `v3/pages-viewings.js`) | Không, bỏ vì không vừa 512 ký tự | Hướng dẫn mục 4; menu /viewings |
| MG: mẫu tin nhắn, hoa hồng/deal, Cần xem, Dashboard, thông báo, mời bạn /moi, Premium, mặc định căn /macdinh | Không, bỏ vì không vừa | Có trong mini app (trừ /macdinh); xem mục 4 |
| MG: kho chung công khai `/kho` | Không, bỏ vì chưa chắc nên hứa trong đợt thử | |
| Khách: tìm nhà bằng 5 ngôn ngữ (`renter/renter_menu.py:14`) | Có (mô tả viết đủ 5 thứ tiếng) | |
| Khách: nhận căn, giữ lại căn ưng ý (`server.py:486-507`, `v2/pages-kept.js`) | Có ("shortlist") | |
| Khách: đặt lịch xem, được nhắc trước giờ xem (`renter/renter_notify.py:167`, `:292`) | Có | |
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
