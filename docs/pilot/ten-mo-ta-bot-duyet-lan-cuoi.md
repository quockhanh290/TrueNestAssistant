# Tên và mô tả hai bot — Khanh duyệt lần cuối (27/11/2026)

Số ký tự đếm bằng Python `len()` trên đúng chuỗi trong `deploy/vps/set_bot_profile_staging.py`. Giới hạn Telegram: tên 64, mô tả 512, mô tả ngắn 120. Ký hiệu ⏎ là xuống dòng.
Chưa đặt lên bot (chưa `--apply`).

## Bot môi giới @truenest_assistant_stagingbot — Daisy (một bản cho mọi ngôn ngữ)

| Mục | Chữ | Ký tự |
|---|---|---|
| Tên — phương án A (đề xuất) | Daisy · Trợ lý ảo TrueNest | 26/64 |
| Tên — phương án B | Daisy · Trợ lý ảo môi giới Đà Nẵng | 34/64 |
| Mô tả | Daisy - Trợ lý ảo, hỗ trợ môi giới cho thuê nhà ở Đà Nẵng (bản thử). ⏎⏎ • Quản lý kho hàng: chuyển tiếp tin đăng cho thuê (ảnh + chữ) vào đây, Daisy tự tạo thẻ căn. ⏎ • Tạo trang chia sẻ thông tin căn hộ chuyên nghiệp để gửi khách. ⏎ • Quản lý khách và nhu cầu của khách. ⏎ • Báo ngay khi có khách tìm căn phù hợp với căn trong kho hàng của anh/chị. ⏎⏎ Bấm Bắt đầu để dùng thử. | 367/512 |
| Mô tả ngắn | Trợ lý ảo cho môi giới cho thuê nhà Đà Nẵng: quản lý kho hàng, khách, gửi khách trang căn chuyên nghiệp. | 104/120 |

## Bot khách @truenest_sale_stagingbot — Ember (en là bản chuẩn, Telegram tiếng khác ngoài 4 thứ tiếng dưới thấy bản en)

| Ngôn ngữ | Tên | Mô tả | Mô tả ngắn |
|---|---|---|---|
| en (mặc định) | Ember · TrueNest Rental Assistant (33) | Ember - virtual assistant for renting a home in Da Nang (test version). ⏎⏎ • Tell Ember what you need: area, budget, bedrooms, move-in date. ⏎ • Get matching homes from local agents, with photos and a map. ⏎ • Book a viewing right here. ⏎⏎ Free for renters. Tap Start to begin. (269) | Rent a home in Da Nang: tell Ember what you need, local agents send matching homes. (83) |
| vi | Ember · Trợ lý ảo thuê nhà TrueNest (35) | Ember - Trợ lý ảo giúp bạn thuê nhà ở Đà Nẵng (bản thử). ⏎⏎ • Cho Ember biết nhu cầu: khu vực, ngân sách, số phòng ngủ, ngày vào ở. ⏎ • Nhận căn phù hợp từ môi giới địa phương, có ảnh và bản đồ. ⏎ • Đặt lịch xem nhà ngay tại đây. ⏎⏎ Miễn phí cho người thuê. Bấm Bắt đầu để dùng. (270) | Thuê nhà Đà Nẵng: nói nhu cầu với Ember, môi giới địa phương gửi căn hợp kèm ảnh. (81) |
| ko | Ember · TrueNest 임대 도우미 (23) | Ember - 다낭에서 집 구하기를 돕는 가상 비서입니다 (테스트 버전). ⏎⏎ • 원하는 조건을 Ember에게 알려 주세요: 지역, 예산, 침실 수, 입주일. ⏎ • 현지 중개인이 사진과 지도가 있는 맞춤 매물을 보내 드립니다. ⏎ • 여기에서 바로 집 보기를 예약하세요. ⏎⏎ 세입자는 무료입니다. 아래 버튼을 눌러 시작하세요. (177) | 다낭 집 구하기: Ember에게 조건을 알려 주면 현지 중개인이 맞춤 매물을 보내 드립니다. (51) |
| zh | Ember · TrueNest 租房助手 (21) | Ember - 帮你在岘港租房的虚拟助手（测试版）。 ⏎⏎ • 告诉 Ember 你的需求：区域、预算、卧室数、入住日期。 ⏎ • 当地中介为你发送匹配的房源，附照片和地图。 ⏎ • 在这里直接预约看房。 ⏎⏎ 租客免费使用。点击下方按钮开始。 (114) | 岘港租房：告诉 Ember 你的需求，当地中介为你发送匹配房源。 (32) |
| ru | Ember · помощник TrueNest по аренде (35) | Ember - виртуальный помощник по аренде жилья в Дананге (тестовая версия). ⏎⏎ • Расскажите Ember, что вам нужно: район, бюджет, число спален, дата заезда. ⏎ • Местные агенты пришлют подходящие варианты с фото и картой. ⏎ • Записывайтесь на просмотр прямо здесь. ⏎⏎ Для арендаторов бесплатно. Нажмите кнопку внизу, чтобы начать. (318) | Аренда жилья в Дананге: расскажите Ember, что нужно, местные агенты пришлют варианты. (85) |

## Cần Khanh chọn / để ý
- Tên bot môi giới: A hay B.
- Bản ko/zh/ru do máy dịch từ bản en, chưa có người bản ngữ soát.
- Đặt tên bằng API chỉ đổi tên hiển thị; @username giữ nguyên. Tên hiện tại "TrueNest Assistant Staging" / "TrueNest_Sale_Staging" sẽ mất chữ Staging.
- Trong chat bot vẫn tự xưng "Linh" tới khi sửa code (danh sách chỗ sửa: `docs/pilot/ho-so-bot-de-duyet.md` mục E). Nên sửa cùng lúc với lần đặt tên, để người mới không thấy hai tên khác nhau.
