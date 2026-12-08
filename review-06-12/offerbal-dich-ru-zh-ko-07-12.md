# OFFERBAL: bản dịch ru / zh / ko chờ Khanh duyệt (07/12/2026)

Nguồn: `renter/renter_text.py` dòng 4036-4063 (`_OFFERBAL`, `OFFERBAL_UNTRANSLATED_KEYS`), main 03531f47. 9 khoá. Hiện ru/zh/ko đang đọc bản en.
Giọng theo các câu offer_* đã dịch (dòng 580-680): ru dùng «Вы», «риелтор», «объект»; zh dùng 您, 经纪人, 房源; ko dùng văn lịch sự 해요/합니다, 중개인, 매물. {price} là chuỗi giá đã định dạng sẵn kiểu bản địa ở nơi gọi (12.5M ₫/month, 1,250만), bản dịch chỉ giữ nguyên {price}, không tự viết số.
Số nhiều tiếng Nga: dùng dạng «Ещё риелторов: {n}» và «Показать ещё объекты: {n}» (đứng trước số, không phải chia theo số) để khỏi sai dạng số nhiều với mọi n.

| khoá | vi | en | ru | zh | ko | ghi chú |
|---|---|---|---|---|---|---|
| offer_more_n | Xem thêm {n} căn | Show {n} more homes | Показать ещё объекты: {n} | 再显示 {n} 套 | {n}개 더 보기 | ru tránh chia số nhiều; zh «套» như offer_block_meta; ko «개» như offer_block_meta |
| offer_other_agents | +{n} môi giới khác · từ {price} | +{n} more agents · from {price} | Ещё риелторов: {n} · от {price} | 另有 {n} 位经纪人 · {price} 起 | 중개인 {n}명 더 · {price}부터| ru bỏ dấu «+» để tránh sai số nhiều; «от/起/부터» đúng như offer_block_meta |
| offer_agents_title | Môi giới có căn này | Agents offering this home | Риелторы с этим объектом | 提供该房源的经纪人 | 이 매물을 보유한 중개인 | |
| offer_lowest_price | Giá thấp nhất | Lowest price | Самая низкая цена | 最低价 | 최저가 | |
| offer_pick_agent | Chọn môi giới này | Choose this agent | Выбрать этого риелтора | 选择这位经纪人 | 이 중개인 선택 | nút bấm nên ko dùng dạng danh từ như các nút khác |
| notice_auto_more | Chưa đủ căn hợp, TrueNest đã mời thêm môi giới cho bạn. | Not enough matching homes yet, so TrueNest has invited more agents for you. | Подходящих объектов пока недостаточно, поэтому TrueNest пригласил ещё риелторов для Вас. | 目前匹配的房源还不够，TrueNest 已为您邀请更多经纪人。 | 맞는 매물이 아직 부족해서 TrueNest가 중개인을 더 초대했어요. | ru viết «Вас» hoa theo giọng lịch sự như các câu offer_* đã duyệt (kiểm lại nếu bản đã duyệt viết thường); ko dùng 해요 |
| notice_auto_none | Hiện chưa có thêm môi giới nào có căn hợp yêu cầu của bạn. TrueNest sẽ báo ngay khi có căn mới. | There are no more agents with homes matching your request right now. TrueNest will tell you as soon as a new home comes in. | Сейчас нет других риелторов с объектами, подходящими под Ваш запрос. TrueNest сообщит, как только появится новый объект. | 目前没有其他经纪人有符合您需求的房源。有新房源时 TrueNest 会立即通知您。 | 지금은 요청하신 조건에 맞는 매물을 가진 다른 중개인이 없어요. 새 매물이 들어오면 TrueNest가 바로 알려 드릴게요. | |
| request_more_invited | Đã mời thêm môi giới cho bạn. TrueNest sẽ báo khi có căn mới. | We've invited more agents for you. TrueNest will let you know when new homes arrive. | Мы пригласили для Вас ещё риелторов. TrueNest сообщит, когда появятся новые объекты. | 已为您邀请更多经纪人。有新房源时 TrueNest 会通知您。 | 중개인을 더 초대했어요. 새 매물이 들어오면 TrueNest가 알려 드릴게요. | |
| request_more_nobody | Hiện chưa còn môi giới nào khác để mời. TrueNest vẫn theo dõi và sẽ báo khi có căn mới. | There are no other agents to invite right now. TrueNest keeps watching and will tell you when a new home comes in. | Сейчас больше нет риелторов, которых можно пригласить. TrueNest продолжает следить и сообщит, когда появится новый объект. | 目前没有其他可邀请的经纪人。TrueNest 会持续关注，有新房源时通知您。 | 지금은 초대할 다른 중개인이 없어요. TrueNest가 계속 지켜보다가 새 매물이 들어오면 알려 드릴게요. | |

## Nghĩa ngược sang tiếng Việt (để Khanh kiểm)

| khoá | ru -> vi | zh -> vi | ko -> vi |
|---|---|---|---|
| offer_more_n | Hiện thêm căn: {n} | Hiện thêm {n} căn | Xem thêm {n} căn |
| offer_other_agents | Thêm môi giới: {n} · từ {price} | Còn {n} môi giới khác · từ {price} | Thêm {n} môi giới · từ {price} |
| offer_agents_title | Môi giới có căn này | Môi giới cung cấp căn này | Môi giới đang giữ căn này |
| offer_lowest_price | Giá thấp nhất | Giá thấp nhất | Giá thấp nhất |
| offer_pick_agent | Chọn môi giới này | Chọn môi giới này | Chọn môi giới này |
| notice_auto_more | Hiện chưa đủ căn hợp, nên TrueNest đã mời thêm môi giới cho Quý khách. | Hiện số căn hợp còn chưa đủ, TrueNest đã mời thêm môi giới cho bạn (kính ngữ). | Căn hợp còn thiếu nên TrueNest đã mời thêm môi giới rồi nhé. |
| notice_auto_none | Hiện không còn môi giới nào có căn hợp với yêu cầu của Quý khách. TrueNest sẽ báo ngay khi có căn mới. | Hiện không có môi giới nào khác có căn hợp nhu cầu của bạn. Có căn mới TrueNest sẽ báo ngay. | Hiện không có môi giới khác nào giữ căn hợp điều kiện bạn yêu cầu. Có căn mới vào TrueNest sẽ báo ngay nhé. |
| request_more_invited | Chúng tôi đã mời thêm môi giới cho Quý khách. TrueNest sẽ báo khi có căn mới. | Đã mời thêm môi giới cho bạn. Có căn mới TrueNest sẽ báo. | Đã mời thêm môi giới rồi nhé. Có căn mới vào TrueNest sẽ báo. |
| request_more_nobody | Hiện không còn môi giới nào để mời. TrueNest vẫn tiếp tục theo dõi và sẽ báo khi có căn mới. | Hiện không còn môi giới khác để mời. TrueNest sẽ tiếp tục theo dõi, có căn mới sẽ báo. | Hiện không có môi giới khác để mời. TrueNest vẫn theo dõi và có căn mới vào sẽ báo nhé. |

## Ghi chú chung

- Đã giữ nguyên mọi placeholder: {n}, {price}.
- Chưa duyệt, chưa sửa code. Sau khi Khanh duyệt, chỉ cần thêm `"ru"/"zh"/"ko"` vào `_OFFERBAL` và đặt `OFFERBAL_UNTRANSLATED_KEYS = ()`.
- Chưa kiểm: «Вас» viết hoa (xem ru offer_* hiện dùng «Вы» hoa trong «Вы выбрали», đã khớp) và cách hiển thị {price} bằng ngôn ngữ nào (người gọi phải truyền chuỗi giá đúng ngôn ngữ; tôi không đọc nơi gọi).
