# Câu chữ tiếng Việt: bot và mini app so với landing (05/12/2026)

Chỉ đọc, **chưa sửa code**. Cơ sở: commit `d4f55a48`. Mọi câu đề xuất cần Khanh duyệt nguyên văn trước khi vào code.
`{pn}` / `{Pn}` là chỗ bot tự điền «anh» hoặc «chị».

**Bản làm chuẩn:** bản landing đang nằm trong `ui/mock-landing-2026-11-29/v8/web/` (trang chính, Hỏi đáp, Điều khoản). Ở ba chỗ, bản này đã khác tệp copy gốc của Khanh vì bản gốc hứa quá hành vi: tin có dấu hiệu đã thuê (tạm ẩn, không tự đổi trạng thái), quyền chọn thông tin hiển thị (chỉ chọn căn), và số điện thoại trên trang gửi riêng.

**Cách rà:** tra theo thuật ngữ và lời hứa, không đọc hết mọi câu. Câu nào không chứa các từ khoá thì chưa ai kiểm. Chưa rà chính tả toàn bộ; các lượt tra không gặp lỗi chính tả nào. Không chạy thử trên Telegram, mọi kết luận là từ đọc code.

---

## (a) Thuật ngữ chuẩn rút từ landing

| Chủ đề | Landing dùng | Bot / mini app đang dùng thêm |
|---|---|---|
| Trợ lý | Daisy (môi giới), Ember (người thuê); «trợ lý AI» | khớp |
| Gói | **Miễn phí**, **Premium**; «dùng thử 14 ngày một lần» | Free, Pro |
| Giá gói | **149.000 ₫/tháng**, trả trước cho kỳ 30 ngày, không tự gia hạn, không hoàn tiền | 149k/tháng, 149.000 đ «mỗi tháng» |
| Phí | **Phí giới thiệu khách**, 30% hoa hồng thực nhận, 90 ngày; «giai đoạn thử nghiệm miễn phí này» | phí sàn, 20% platform, «chế độ dùng thử» |
| Hợp đồng đã chốt | **giao dịch** | deal |
| Người làm nghề | **môi giới** | broker, MG |
| Người tìm nhà | **khách thuê** / **người đi thuê** (trang môi giới gọi gọn là «khách») | khớp |
| Một chỗ ở | **căn**; cả tập là **nguồn nhà**, **danh sách**; bài rao là **tin đăng** | kho tin, kho |
| Chữ «kho» | chỉ dùng cho **kho căn công khai** và **trang kho căn riêng** | còn dùng cho danh sách riêng của môi giới |
| Trang gửi khách | **trang giới thiệu căn** (đường dẫn 30 ngày, tối đa 5 căn) | trang chia sẻ |
| Môi giới với nhau | **liên môi giới**, «kết nối mạng lưới môi giới» | Liên kết broker, Match liên broker, ghép liên môi giới |
| Lịch | **lịch xem** (nhà), **buổi xem** | khớp |
| Trạng thái căn | **còn trống**, **đang giao dịch**, **đã cho thuê** | Đang trống, Đang chốt, Đã thuê |
| Xưng hô | landing viết «bạn» | bot: «em» và «anh/chị»; mini app: trộn «bạn», «anh/chị» và cách gọi đã chọn |

Lời hứa về hành vi landing đang nêu: số khách thuê chỉ hiện khi môi giới xác nhận giờ xem (trang gửi riêng: khách sẵn của môi giới thì thấy ngay); trang gửi riêng hiện tên, số, Zalo của môi giới; kho công khai ẩn số, Zalo, số nhà, tên đường; tin quá hạn xác nhận không vào gợi ý; 10 / 30 căn mới mỗi giờ, 500 ảnh mỗi ngày, 5 căn mỗi lần gửi.

---

## (b1) Landing hứa mà code KHÔNG làm hoặc làm khác (quan trọng nhất)

| # | Tình huống | Landing nói | Code làm | Bằng chứng | Đề xuất |
|---|---|---|---|---|---|
| H1 | Môi giới gói Miễn phí gửi tin qua Zalo / WhatsApp | Nằm trong gói **Miễn phí**; Hỏi đáp: «Được. Gõ /linkzalo hoặc /linkwhatsapp»; danh sách quyền lợi Premium ở Hỏi đáp, Điều khoản không có mục này | Mặc định **chỉ Premium**. Đang thử nghiệm thì ai cũng dùng được; tắt thử nghiệm thì người Miễn phí bị chặn (người đã nối có 30 ngày chuyển tiếp) | `db/gate.py:53`, `db/gate.py:148`, `db/bridge_tier.py:16`, `db/brokers.py:548`, `db/settings.py:104` | **Khanh chọn:** (A) sửa landing: ghi Zalo/WhatsApp là Premium; (B) giữ landing, bật cầu cho Miễn phí ở trang quản trị. Giá trị đang lưu trên bản thật: **chưa ai kiểm** |
| H2 | Màn xem lại trước khi gửi căn cho khách (mini app) | Trang gửi riêng hiện tên, số, Zalo của môi giới | Màn này nói ngược: «Khách chỉ thấy số điện thoại của bạn sau khi chốt lịch xem.» Trong khi trang khách mở ra có nút gọi với số đầy đủ | câu: `webapp/static/v3/pages-post3.js:241`; trang khách: `webapp/share.py:723-731` | «Trang gửi khách hiện tên, số điện thoại và Zalo của bạn để khách liên hệ trực tiếp.» |
| H3 | Môi giới mở mục Hoa hồng lần đầu | Phí 30% | Bot nói **20%**: «Em tính 20% platform tự động, {pn} chỉ cần up bill.» | `core/hints.py:38`, mức thật `db/settings.py:84` | «Theo dõi hoa hồng từ các giao dịch đã chốt. Khách do TrueNest giới thiệu có phí 30% trên hoa hồng thực nhận; giai đoạn thử nghiệm được miễn.» (câu cuối phải đổi khi hết thử nghiệm) |
| H4 | Thẻ gói Miễn phí (bot và mini app) | Miễn phí có gợi ý căn hợp với từng khách | Thẻ ghi «Chọn tin thủ công cho khách», trong khi gợi ý tự động đang mở cho Miễn phí | `db/brokers.py:547`, `db/gate.py:42` | xem dòng 1 ở bảng (b2) |
| H5 | Lời giới thiệu gói Premium lần đầu | Gợi ý căn có ở Miễn phí | Ghi «gợi ý tự động» là quyền mở khoá của Premium | `core/hints.py:52-53`, `db/gate.py:42` | xem dòng 4 ở bảng (b2) |
| H6 | Có căn mới, muốn biết khách nào hợp | Bước 2: «hệ thống tự động rà soát danh sách khách đang tìm», không nói gói | Tin **báo** khách khớp chỉ gửi cho Premium. Bảng gói trên cùng trang thì ghi đúng | `db/listing_match_notice.py:25` | Sửa landing, thêm cuối bước 2: «(thông báo tự động thuộc gói Premium)» |
| H7 | Quyền lợi Premium | Không nhắc | App quảng cáo «Được báo khách mới trước (vài giây)» | `db/brokers.py:548`, `db/bridge_tier.py:18` | Khanh chọn: thêm vào landing, hoặc bỏ khỏi app. Việc báo sớm có chạy thật không: **chưa ai kiểm** |
| H8 | «tự động nhắc lịch cho các bên» | Bước 4 trang môi giới | Người thuê qua Ember có tin nhắc kèm câu nên hỏi. Khách đặt trên trang gửi riêng, không dùng Telegram: **chưa tìm thấy** đường nhắc | có: `renter/renter_text.py:941-949` | Nếu đúng là không nhắc: «tự động nhắc lịch cho bạn và khách dùng Ember» |
| H9 | Khách đặt lịch trên trang gửi riêng | Số chỉ hiện cho môi giới khi xác nhận giờ | Hành vi **đúng** (`db/share.py:682-694`), nhưng trang đặt lịch không nói gì với khách, còn báo «Môi giới sẽ liên hệ lại sớm» | `webapp/share_text.py:30`, `:52` | xem dòng 35, 36 ở bảng (b2) |

**Đã đối chiếu và khớp** (đọc hằng số hoặc nhánh code): đường dẫn 30 ngày (`db/share.py:23`); 5 căn mỗi lần (`db/send_rules.py:10`); 10 / 30 căn mỗi giờ (`db/settings.py:117-120`); 500 ảnh mỗi ngày (`db/settings.py:126`); dùng thử 14 ngày một lần (`db/settings.py:101`); mỗi lần kích hoạt 30 ngày (`db/brokers.py:268`); phí 30% / 90 ngày (`db/settings.py:84-86`); quá 60 ngày chưa xác nhận thì không vào gợi ý (`db/matching.py:41`, `:713`); kho công khai hỏi lại rồi ẩn tin cũ, ẩn căn bị báo trái nhau (`db/kho_age.py`); Dashboard Hôm nay / 7 / 30 ngày (`webapp/static/v3/pages-hub.js:193`).

**Chưa ai kiểm:** gọi Daisy ngay trong cuộc trò chuyện (code có đăng ký, chưa kiểm công tắc bên BotFather); «không giới hạn tổng số tin» (chỉ thấy cột trần cũ không còn đặt giá trị); tin của thành viên nhóm chưa đăng ký bị bỏ qua.

---

## (b2) Câu lệch trong bot và mini app, kèm đề xuất

Loại: **TN** = thuật ngữ khác · **HỨA** = hứa khác hành vi · **XH** = xưng hô khác.
Xếp theo mức người dùng thấy nhiều (ước theo vị trí màn, không có số đo lượt xem).

### Gói và giá

| # | Nơi thấy | Câu hiện tại | Câu đề xuất | Loại | Tệp |
|---|---|---|---|---|---|
| 1 | Thẻ gói Miễn phí (bot /premium + màn Nâng cấp) | «Không giới hạn số tin · Quản lý tin/khách cơ bản · Chọn tin thủ công cho khách · Viết bài Việt + Anh» | «Không giới hạn tổng số tin quản lý · Quản lý nguồn nhà và khách hàng · Gợi ý căn hợp với từng khách · Soạn tin tiếng Việt và tiếng Anh · Tối đa 10 tin mới mỗi giờ» | HỨA, TN | `db/brokers.py:547` |
| 2 | Thẻ gói Premium | «Chuyển tin từ Zalo/WhatsApp về bot · Được báo khách mới trước (vài giây) · Thông báo căn mới khớp khách · Tìm kiếm bằng ngôn ngữ tự nhiên · Viết bài 5 ngôn ngữ · Đăng yêu cầu liên môi giới · Tạo mẫu tin nhắn riêng» | «Toàn bộ tính năng gói Miễn phí · Cảnh báo ngay khi có nguồn nhà mới phù hợp · Tìm kiếm bằng ngôn ngữ tự nhiên · Hỗ trợ thêm tiếng Trung, Hàn và Nga · Liên môi giới không giới hạn · Mẫu tin nhắn có sẵn và tự soạn · Trang kho căn riêng mang tên bạn · Tối đa 30 tin mới mỗi giờ» (hai mục đầu hiện tại tuỳ H1, H7) | TN, thiếu quyền lợi | `db/brokers.py:548` |
| 3 | Dưới thẻ gói | (không có điều kiện thanh toán) | «Thanh toán trước theo chu kỳ 30 ngày, không tự động gia hạn và không hoàn tiền cho kỳ đã thanh toán.» | thiếu so landing | `webapp/static/v3/pages-settings.js:916`, `account/feat_premium.py:147` |
| 4 | Giải thích Premium lần đầu | «Mở khóa: tìm kiếm nâng cao bằng ngôn ngữ tự nhiên, bài đăng đa ngôn ngữ (Hàn/Trung/Nga), gợi ý tự động.» | «Thêm: cảnh báo khi có nguồn nhà mới phù hợp, tìm kiếm bằng ngôn ngữ tự nhiên, soạn tin tiếng Trung, Hàn và Nga.» | HỨA | `core/hints.py:52-53` |
| 5 | Tên gói trong bot và mini app | «Free» | «Miễn phí» | TN | `account/feat_premium.py:16`, `webapp/static/v3/pages-settings.js:8` |
| 6 | Hết hạn Premium | «Từ nay tài khoản dùng gói Free; xem lại các gói bên dưới nhé.» | «Từ nay tài khoản dùng gói Miễn phí; xem lại các gói bên dưới nhé.» | TN | `reminders/feat_reminders.py:37` |
| 7 | Hướng dẫn /help | «Gói Free viết bài gửi khách bằng tiếng Việt và tiếng Anh; Premium thêm tiếng Hàn, Trung, Nga.» | «Gói Miễn phí soạn tin tiếng Việt và tiếng Anh; Premium thêm tiếng Trung, Hàn và Nga.» | TN | `bot.py:434` |
| 8 | Hết lượt thử liên môi giới | «Đã dùng hết 3 lượt thử đăng tìm liên môi giới. Nâng gói Pro để đăng tiếp nhé.» | «Đã dùng hết 3 lượt thử đăng tìm liên môi giới. Nâng gói Premium để đăng tiếp nhé.» | TN (gói Pro không còn) | `db/xbroker.py:93` |
| 9 | Giá trong lời mời nâng cấp | «149k/tháng» | «149.000 ₫/tháng» | TN | `db/gate.py:400`, `account/feat_premium.py:143` |
| 10 | Giá trên thẻ gói mini app | «149.000 đ» · «mỗi tháng» ; «0 đ» · «mãi mãi» | «149.000 ₫» · «mỗi tháng» ; «0 ₫» · bỏ «mãi mãi» | TN, HỨA («mãi mãi» landing không hứa) | `webapp/static/v3/pages-settings.js:869` |

### Phí và giao dịch

| # | Nơi thấy | Câu hiện tại | Câu đề xuất | Loại | Tệp |
|---|---|---|---|---|---|
| 11 | Màn Giao dịch, ô số | «Phí sàn còn nợ» | «Phí giới thiệu còn nợ» | TN | `webapp/static/v3/pages-deals.js:71-72` |
| 12 | Màn Giao dịch, ô đang ẩn | «đang ẩn» · «đợt dùng thử chưa tính phí sàn» | «được miễn» · «giai đoạn thử nghiệm miễn phí giới thiệu» | TN | `pages-deals.js:72` |
| 13 | Các bước một giao dịch | «Phí sàn» · «Đã nộp phí sàn, admin đã xác nhận» · «Chưa nộp phí sàn · gửi ảnh hóa đơn chuyển khoản cho bot» · «Không có phí sàn phải nộp» | «Phí giới thiệu» · «Đã trả phí giới thiệu, TrueNest đã xác nhận» · «Chưa trả phí giới thiệu · gửi ảnh chứng từ chuyển khoản cho bot» · «Không có phí giới thiệu phải trả» | TN | `pages-deals.js:19-35` |
| 14 | Tiêu đề nhóm giao dịch | «Còn nợ phí sàn» · «Đã trả phí sàn» · «Không còn nợ phí sàn» | «Còn nợ phí giới thiệu» · «Đã trả phí giới thiệu» · «Không còn nợ phí giới thiệu» | TN | `pages-deals.js:74-75` |
| 15 | Bot ghi xong giao dịch lúc thử nghiệm | «Giao dịch trong chế độ dùng thử được miễn phí sàn ạ.» | «Đã ghi nhận giao dịch. Trong giai đoạn thử nghiệm, TrueNest miễn phí giới thiệu khách ạ.» | TN («chế độ dùng thử» dễ lẫn với dùng thử Premium) | `account/feat_payment.py:113-115`, `webapp/static/v3/pages-forms-more.js:196` |
| 16 | Hết giai đoạn thử nghiệm | «Chế độ dùng thử đã kết thúc… Các giao dịch {pn} ghi nhận trong thời gian dùng thử vẫn được miễn phí sàn» | «Giai đoạn thử nghiệm đã kết thúc… Các giao dịch {pn} ghi trong giai đoạn thử nghiệm vẫn được miễn phí giới thiệu» | TN | `account/feat_payment.py:105-106` |
| 17 | Tóm tắt và chi tiết giao dịch trong bot | «Phí sàn: …» · «Phí sàn đã trả: … / còn nợ: …» | «Phí giới thiệu: …» · «Phí giới thiệu đã trả: … / còn nợ: …» | TN | `broker_clients/feat_deals.py:184, 247, 307, 848`; `listings/write_core.py:829` |
| 18 | Thông báo khoản không tính phí, sửa giao dịch đã trả | «Khoản này không tính phí sàn.» · «Giao dịch này đã trả phí sàn nên không sửa được.» · «Deal này không có phí sàn phải nộp.» | «Khoản này không tính phí giới thiệu.» · «Giao dịch này đã trả phí giới thiệu nên không sửa được.» · «Giao dịch này không có phí giới thiệu phải trả.» | TN | `db/deal_source.py:155`, `broker_clients/feat_deals.py:136`, `webapp/server.py:1176, 1188`, `pages-deals.js:93` |

### Chào hỏi, menu, hướng dẫn

| # | Nơi thấy | Câu hiện tại | Câu đề xuất | Loại | Tệp |
|---|---|---|---|---|---|
| 19 | Câu chào /start | «Em là Daisy, trợ lý quản lý tin cho thuê.» | «Em là Daisy, trợ lý AI cho môi giới cho thuê tại Đà Nẵng.» | TN | `bot.py:535` |
| 20 | Ba gạch đầu dòng /start | «Lưu tin nhanh (gửi text/ảnh là xong) · Quản lý khách + nhắc follow-up · Kết nối với môi giới khác khi cần» | «Chuẩn hóa nguồn nhà (chuyển tiếp tin và ảnh) · Đối chiếu khách thuê với căn · Điều phối lịch xem và theo dõi giao dịch» (gửi xong vẫn phải bấm Lưu, nên bỏ «là xong») | TN, HỨA | `bot.py:537-539` |
| 21 | /help mục Khách | «Em sẽ nhắc khi khách cần follow-up.» | «Em sẽ nhắc khi khách cần liên hệ lại.» | TN | `bot.py:442` |
| 22 | /help | «Kho tin của {pn} là mọi căn đã lưu, xem ở Quản lý căn.» | «Nguồn nhà của {pn} là mọi căn đã lưu, xem ở Quản lý căn.» | TN («kho» là trang công khai) | `bot.py:435` |
| 23 | Màn Hôm nay khi chưa có việc | «Thêm căn đầu tiên để bắt đầu quản lý kho.» | «Thêm căn đầu tiên để bắt đầu quản lý nguồn nhà.» | TN | `webapp/static/v3/pages-hub.js:64` |
| 25 | Nút menu và giới thiệu liên môi giới | «Liên kết broker» · «Kết nối với broker khác để trao đổi tin.» | «Liên môi giới» · «Kết nối với môi giới khác để trao đổi nguồn nhà.» | TN | `core/utils.py:76`, `core/hints.py:41-42`, `broker_clients/feat_match.py:552` |
| 26 | Tên tính năng trong lời từ chối theo gói | «Match liên broker» · «Viết bài tiếng Hàn/Trung/Nga» · «Trang kho riêng» · «Cầu Zalo/WhatsApp» | «Liên môi giới» · «Soạn tin tiếng Trung, Hàn, Nga» · «Trang kho căn riêng» · «Gửi tin qua Zalo/WhatsApp» | TN | `db/gate.py:59-68` |
| 27 | Lượt thử liên môi giới | «Còn {n} lượt dùng thử Match liên broker.» · «đã dùng hết 3 lượt thử Match liên môi giới» · «ghép liên môi giới» · «Liên kết môi giới: trả lời yêu cầu…» | một tên chung «liên môi giới»: «Còn {n} lượt thử liên môi giới.» v.v. | TN | `feat_match.py:799`, `db/match.py:1207`, `webapp/api.py:1921`, `pages-settings.js:724, 862` |
| 28 | Hướng dẫn sau khi giữ chỗ | «Em mở web app để chọn tin nhé.» · «Dùng Match liên broker trong web app để tìm tin» | «Em mở mini app để chọn căn nhé.» · «Dùng Liên môi giới trong mini app để tìm căn» | TN | `broker_clients/feat_match.py:664, 1632` |
| 29 | Hồ sơ, danh sách lọc trạng thái | «Đang trống» | «Còn trống» | TN | `core/utils.py:156` |
| 30 | Vành trạng thái Dashboard | «Còn trống · Đang chốt · Đã thuê» | «Còn trống · Đang giao dịch · Đã cho thuê» | TN | `pages-hub.js:178-180` |
| 31 | Chữ «trang chia sẻ» trong mini app (16 chỗ) | ví dụ «Khách đặt xem qua trang chia sẻ», «Hiện trên trang chia sẻ» | «trang giới thiệu căn»: «Khách đặt xem qua trang giới thiệu căn», «Hiện trên trang giới thiệu căn» | TN | `pages-settings.js:183-352, 720`, `pages-shares.js:34-180`, `pages-clients.js:17`, `pages-forms-more.js:230` |

### Xưng hô

| # | Nơi thấy | Hiện tại | Đề xuất | Loại | Tệp |
|---|---|---|---|---|---|
| 32 | Mini app: Cài đặt, nâng cấp, liên kết Zalo | «Bạn đang dùng…», «tin bạn chuyển tiếp…» | Khanh chọn một trong hai (xem câu hỏi 2) | XH | `pages-settings.js:130-447, 903`, `pages-post3.js:241`, `pages-hub.js:147` |
| 33 | Mini app: màn phí quá hạn, điều khoản | «anh/chị», «em» | theo cùng lựa chọn | XH | `pages-pay.js:84-96`, `pages-terms.js:9-35` |

### Người thuê: bot Ember, trang gửi riêng, trang cũ

| # | Nơi thấy | Câu hiện tại | Câu đề xuất | Loại | Tệp |
|---|---|---|---|---|---|
| 34 | Câu chào bot khách | «Dịch vụ tìm nhà thuê của TrueNest miễn phí. Thông tin liên hệ chỉ gửi cho môi giới {bạn} chọn.» | «TrueNest miễn phí cho người đi thuê. Số điện thoại của {bạn} chỉ được chia sẻ sau khi môi giới xác nhận giờ xem.» | HỨA (thiếu điều kiện chính) | `renter/renter_text.py:137` |
| 35 | Ô đặt lịch trên trang gửi riêng | (không có ghi chú) | «Số điện thoại được ghi nhận và chỉ hiển thị cho môi giới sau khi họ xác nhận giờ xem (hoặc hiển thị ngay nếu bạn đã là khách của môi giới đó).» | thiếu so landing | `webapp/share_text.py:25` |
| 36 | Sau khi gửi yêu cầu | «Đã gửi! Môi giới sẽ liên hệ lại sớm.» | «Đã gửi! Môi giới sẽ xác nhận giờ xem.» | HỨA (trước khi xác nhận môi giới chưa thấy số) | `webapp/share_text.py:30, 52` |
| 37 | Đầu và chân trang gửi riêng | «Thuê nhà Đà Nẵng tin cậy» · «Nền tảng thuê nhà tin cậy tại Đà Nẵng» | «Kết nối môi giới và người thuê tại Đà Nẵng» | TN (lời tự khen landing đã bỏ) | `webapp/share_text.py:18, 34` |
| 38 | Trang `/gioi-thieu` trên tên miền app | «Giải pháp toàn diện cho thuê bất động sản» · «Từ đăng tin đến chốt deal…» | chuyển hướng về truenest.vn, hoặc dùng «Kết nối môi giới và người thuê. Tối ưu hóa hành trình tìm và cho thuê bất động sản.» | TN, trang cũ | `webapp/landing_public.py:17-18` |

Ghi chú thêm, không tính là đề xuất: trong bot khách có hai bản của câu giải thích «Ai có số của bạn» (bản cũ nói huỷ lịch **không** thu hồi số, bản đè sau nói **gỡ**): `renter/renter_text.py:743` và `:874`. Bản đè và câu hỏi huỷ lịch trên trang đặt (`share_text.py:408`) cùng nói «gỡ». Nên xoá bản cũ khi dọn.

---

## Bản tiếng Anh (chỉ ghi nhận, chưa rà)

- Lệch H1 có cả ở tiếng Anh: landing xếp Zalo/WhatsApp vào gói Free, bot nói là Premium (`db/bridge_tier.py:25`).
- Hỏi đáp nói ứng dụng môi giới «hiện chỉ có tiếng Việt», trong khi đang có phiên dịch app sang tiếng Anh. Khi phát hành phải sửa câu này.
- Nhiều câu tiếng Anh dùng chính câu tiếng Việt làm khoá tra. Đổi câu tiếng Việt thì phải đổi khoá, nếu không bản tiếng Anh sẽ rơi về tiếng Việt (`webapp/broker_text.py`, `webapp/static/v3/i18n-en.js`).

---

## Câu cần Khanh quyết

1. **Zalo/WhatsApp là Miễn phí hay Premium?** (H1)
2. **Xưng hô:** đề xuất giữ «em – anh/chị» trong tin bot (hội thoại), và đổi chữ «bạn» trong mini app sang cách gọi môi giới đã chọn; landing và Hỏi đáp giữ «bạn». Cách còn lại là đổi tất cả sang «bạn», phải sửa hàng trăm chỗ gọi tên xưng hô.
3. **«Được báo khách mới trước (vài giây)»:** đưa lên landing hay bỏ khỏi app? (H7)
4. **Nên sửa ngay, không chờ cả đợt:** H2 (câu nói ngược về số môi giới) và H3 (20% thay vì 30%).
