# Bảng duyệt câu chữ lượt 2 + lượt 3 (VIEWINGTIME, 03/12/2026) — CHỜ DUYỆT

Soạn theo mẫu `docs/spec/approve-copy-luot1-2026-12-03.md`. Câu lấy từ `docs/spec/viewing-time-copy-2026-12-03.md` (mục 3, 4, 7), có thêm câu mới đánh dấu **MỚI**.
- Lượt 2 (phía khách): tin bot khách (Ember) sau khi đặt lịch, nhắc trước giờ xem 2 tiếng đúng một lần, nút mời mở bot khách trên /s/, dòng cho khách không có Telegram.
- Lượt 3 (căn tương tự trên /s/): tiêu đề mục, dòng báo MG, nút bật/tắt trong Cài đặt MG.
- Không gồm lượt 1a/1b (đã có bảng riêng) và lượt 4 (luồng khách không ưng căn, `s-page-fallback-flow-2026-12-03.md`).
- Ảnh nhỏ của căn trong tin báo đặt lịch (gửi MG) là ảnh xem trước của Telegram, không thêm câu chữ nào.

Cách đọc biến:
- `{at}` giờ Việt Nam: vi `T5 04/12 15:00`, en `Thu 04/12 15:00`.
- `{home}` tên công khai của căn trên /s/ (cùng hàm thẻ căn, không địa chỉ chính xác).
- `{area}` khu vực công khai.
- `{you}` cách xưng hô thật của MG (anh/chị); `[[you]]`/`[[You]]` là đại từ gọi khách theo luật chung của bot khách (không viết cứng chữ «bạn» trong `renter/`, bộ quét `tests/test_pron_check.py` bắt).
- Trang /s/ (`webapp/share_text.py`) được viết «bạn» vì thuộc nhóm câu gửi khách đã miễn quét.
- Khách ko/zh/ru: tin bot khách và tin chép cho khách dùng bản en. Trang /s/ giữ 5 thứ tiếng như hiện nay.
- Cột «thiếu biến» ghi câu khi biến rỗng.

## A. Tin bot khách sau khi đặt lịch (lượt 2) — `renter/feat_share_guest.py`, vi + en

| Mã | Nơi hiện | vi | en | Thiếu biến / ghi chú |
|---|---|---|---|---|
| G1 | Dòng thêm vào tin «đã chốt giờ» và «dời giờ», ngay sau dòng đầu | `Căn: {home}` | `Home: {home}` | Thiếu `{home}` (buổi không gắn căn): bỏ cả dòng. |
| G1b **MỚI** | Dòng ngay sau G1, khi có khu vực | `Khu vực: {area}` | `Area: {area}` | Thiếu `{area}`: bỏ dòng. Chỉ khu vực, không địa chỉ chính xác (Khanh quyết 03/12). |
| G2 | Tin nhắc, gửi đúng một lần trước giờ xem 2 tiếng | `Nhắc lịch: [[you]] có hẹn xem nhà lúc {at}.` | `Reminder: your viewing is at {at}.` | Có `{home}` thì G1 nối ngay dưới. Không gửi nếu MG chốt sát giờ, khách huỷ, hoặc đang giờ yên lặng. |
| G3 | Dòng cuối của tin nhắc | `Không đi được thì [[you]] hủy trên trang đặt lịch giúp môi giới nhé.` | `If you can't make it, please cancel on your booking page.` | |
| G4 | Trả lời khi khách mở bot từ nút trên /s/, môi giới chưa chốt giờ | `Đã nhận. Môi giới chốt giờ là em báo [[you]] ngay tại đây.` | `Got it. I'll message you here as soon as the agent confirms the time.` | |
| G5 | Trả lời khi khách mở bot, giờ đã chốt sẵn | `Đã nhận. Lịch xem của [[you]]: {at}, {home}.` | `Got it. Your viewing: {at}, {home}.` | Thiếu `{home}`: `Đã nhận. Lịch xem của [[you]]: {at}.` / `Got it. Your viewing: {at}.` |
| G6 | Trả lời khi liên kết sai, hết hạn hoặc đã dùng | `Liên kết này đã hết hạn. [[You]] mở lại trang đặt lịch để lấy liên kết mới nhé.` | `This link has expired. Open your booking page again to get a new one.` | Một câu cho mọi lý do, không lộ lý do nào. |

Tên khách: các câu trên không gọi tên khách, nên khách không có tên vẫn đọc đủ nghĩa.

## B. Trang /s/ phía khách (lượt 2) — `webapp/share_text.py`, 5 thứ tiếng

| Mã | Nơi hiện | vi | en | ko | zh | ru |
|---|---|---|---|---|---|---|
| H1 `r_bk_confirmed_home` | Dòng trạng thái khi MG đã chốt giờ | `Lịch xem đã xác nhận: {at}, {home}.` | `Viewing confirmed: {at}, {home}.` | `방문 일정 확정: {at}, {home}.` | `看房已确认：{at}，{home}。` | `Просмотр подтверждён: {at}, {home}.` |
| H2 `r_sent_home` | Thẻ «Đã gửi yêu cầu», dòng căn | `Căn: {home}` | `Home: {home}` | `매물: {home}` | `房源：{home}` | `Жильё: {home}` |
| H3 `r_tg_btn` | Nút sau khi đặt lịch | `Nhận báo giờ qua Telegram` | `Get the time on Telegram` | `텔레그램으로 시간 알림 받기` | `通过 Telegram 接收时间通知` | `Узнать время в Telegram` |
| H4 `r_tg_hint` | Dòng dưới nút H3 | `Môi giới chốt giờ là bạn nhận tin ngay, kèm nhắc trước giờ xem.` | `You get a message as soon as the agent confirms, plus a reminder before the viewing.` | `중개인이 시간을 확정하면 바로 알림을 받고, 방문 전에 다시 알려 드립니다.` | `经纪人确认时间后您会立即收到消息，看房前还会提醒您。` | `Сообщим, как только агент подтвердит время, и напомним перед просмотром.` |
| H5 `r_tg_done` | Khách đã mở bot, nút H3 ẩn | `Đã bật báo giờ qua Telegram.` | `Telegram updates are on.` | `텔레그램 알림이 켜졌습니다.` | `已开启 Telegram 通知。` | `Уведомления в Telegram включены.` |
| H6 `r_tg_none` **MỚI** | Dưới nút H3, cho khách không có Telegram | `Không dùng Telegram? Nhắn môi giới ở trên để biết giờ xem.` | `No Telegram? Message the agent above to get your viewing time.` | `텔레그램을 쓰지 않나요? 위의 중개인에게 연락해 방문 시간을 확인하세요.` | `不用 Telegram？请联系上方经纪人确认看房时间。` | `Нет Telegram? Напишите агенту выше, чтобы узнать время просмотра.` |

Thiếu biến: không có `{home}` (buổi không gắn căn) thì H1 là `Lịch xem đã xác nhận: {at}.` và H2 bỏ dòng. Không có bot khách (`RENTER_BOT_USERNAME` trống) thì ẩn H3, H4, H5, chỉ hiện H6.

## C. Căn tương tự trên /s/ (lượt 3) — `webapp/share_text.py`, 5 thứ tiếng

| Mã | Nơi hiện | vi | en | ko | zh | ru |
|---|---|---|---|---|---|---|
| R1 `r_similar` | Tiêu đề mục dưới các căn MG chọn (tối đa 3 căn) | `Căn tương tự` | `Similar homes` | `비슷한 집` | `相似房源` | `Похожие варианты` |
| R2 `r_similar_sub` | Dòng phụ dưới R1 | `Cùng môi giới, gần giá và khu vực` | `Same agent, similar price and area` | `같은 중개인, 비슷한 가격과 지역` | `同一经纪人，价格和区域相近` | `Тот же агент, похожие цена и район` |

Không có căn hợp thì không hiện mục (không có câu «trống»). Mọi gói đều có mục này.

## D. Phía MG (lượt 3) — bot + mini app MG, vi + en

| Mã | Nơi hiện | vi | en | Ghi chú |
|---|---|---|---|---|
| B12 | Tin báo đặt lịch gửi MG, khi căn khách chọn là căn gợi ý | `✨ Khách chọn từ mục Căn tương tự` | `✨ Client picked this from Similar homes` | |
| T1 **MỚI** | Cài đặt mini app MG, nhãn công tắc (bật sẵn) | `Gợi ý căn tương tự trên trang gửi khách` | `Show similar homes on client pages` | |
| T2 **MỚI** | Cài đặt, dòng giải thích dưới T1 | `Hiện tối đa 3 căn của {you}, gần giá và khu vực với căn khách đang xem. Căn đã gửi khách này sẽ không hiện lại.` | `Shows up to 3 of your own homes near the price and area of the one the client is viewing. Homes already sent to this client are left out.` | `{you}` là xưng hô MG đã chọn. |
| T3 **MỚI** | Thông báo nhỏ khi tắt công tắc | `Đã tắt. Trang gửi khách không còn hiện căn tương tự.` | `Turned off. Client pages no longer show similar homes.` | |
| T4 **MỚI** | Thông báo nhỏ khi bật công tắc | `Đã bật. Trang gửi khách sẽ hiện tối đa 3 căn tương tự.` | `Turned on. Client pages will show up to 3 similar homes.` | |

## Câu không chắc (cần Khanh nhìn kỹ)

1. G1b «Khu vực» là câu thêm, bảng gốc chưa có; nếu thấy thừa với G1 thì bỏ.
2. H6 mượn ý F4 của luồng khách không ưng căn nhưng đổi mục đích (biết giờ xem, không phải tìm thêm căn): cần Khanh duyệt riêng.
3. T1 đến T4 (công tắc Cài đặt MG) là câu mới hoàn toàn; chưa có trong bảng copy gốc.
4. H4 viết «bạn» (đúng chuẩn câu khách trên /s/), còn tin bot khách dùng `[[you]]` nên cùng một ý nhưng hai cách gọi; đây là hiện trạng, không phải lỗi mới.
5. Bản ko/zh/ru của H6 do agent dịch, chưa người bản ngữ đọc (cùng mức các câu ko/zh/ru đang có).

Tổng: 7 + 6 + 2 + 5 = 20 câu (vi/en), kèm 8 câu có đủ ko/zh/ru (H1 đến H6, R1, R2).
