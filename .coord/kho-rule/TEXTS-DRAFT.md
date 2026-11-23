# Câu chữ luật kho căn trùng

Cập nhật 22/11/2026 theo quyết định 34, 35, 36, 38, 39. Mỗi mục ghi **ĐÃ DUYỆT** hoặc **CHƯA DUYỆT**.
**Test chỉ ghim câu vi đã duyệt.** Câu chưa duyệt thì người code không được dùng.

Mỗi mục ghi bản tiếng Anh (en) trước, bản tiếng Việt (vi) sau. Câu cho khách còn phải dịch ru, zh, ko sau khi en và vi được duyệt.

Ví dụ dùng chung:
- Căn X: A rao 11 triệu, B rao 12 triệu, khách thấy 11.
- Căn Y: của B, 9 triệu, không ai rao khác giá.

Quyết định 33: phải sửa hàm thay đại từ, nó đang đổi "Anh/chị" (viết hoa ở đầu câu) thành "Bạn/chị".

## Đổi theo câu 54–62

- `kho.lowest_shown` "Giá thấp nhất đang hiện": **HẾT HIỆU LỰC** theo 54.
- Câu thay "Giá đang hiện ở trên": **CHƯA DUYỆT, chờ Khanh**. Test không ghim, Codex không dùng.
- 57, 62 và hai câu của 65 (thay 56, 61): bản vi ĐÃ DUYỆT, nguyên văn ở tệp quyết định, test ở lượt 3C. Chưa có en/ru/zh/ko. **59 và chữ cũ của 56, 61 HẾT DÙNG.**

## A. Tin môi giới và nhãn

### A0. Môi giới tăng giá chính tin mình sau khi khách bấm: ĐÃ DUYỆT (38)
- vi: `Khách muốn xem căn {home} của anh/chị. Lúc khách yêu cầu, tin ghi {quoted}, giờ ghi {own}. Nếu đồng ý thì nhận khách này ở giá {quoted}, tin vẫn ghi {own}. Không theo được giá thì bỏ qua.`
- Bản en và ba ngôn ngữ còn lại: chưa có.

### A1. Tin hỏi môi giới giá cao, một căn: `broker_viewing.price_ask` (ĐÃ DUYỆT 34; theo 54 + 55 chỉ gửi người rao cao hơn giá chính)
- en: `A renter wants to view your home {home}. Another broker lists this home at {quoted}, you list it at {own}. You can take this renter at {quoted}. This applies to this renter only, your listing stays at {own}. If that does not work for you, skip it.`
- vi: `Khách muốn xem căn {home} của anh/chị. Có môi giới khác đang rao căn này {quoted}, tin của anh/chị ghi {own}. Nếu đồng ý thì nhận khách này ở giá {quoted}. Chỉ áp cho khách này, tin vẫn ghi {own}. Không theo được giá thì bỏ qua.`
- Ví dụ: "Khách muốn xem căn 2PN Hải Châu của anh/chị. Có môi giới khác đang rao căn này 11 triệu, tin của anh/chị ghi 12 triệu. Nếu đồng ý thì nhận khách này ở giá 11 triệu. Chỉ áp cho khách này, tin vẫn ghi 12 triệu. Không theo được giá thì bỏ qua."

### A2. Tin hỏi nhiều căn, chọn từng căn: `broker_viewing.price_ask_many` (ĐÃ DUYỆT 35; dòng lệch giá chỉ cho người rao cao hơn giá chính)
- en, đầu tin: `A renter chose {n} of your homes. You can take some and skip the others.`
- en, dòng căn lệch giá: `{i}. {home}: another broker lists it at {quoted}, you list it at {own}. Take this renter at {quoted}, for this renter only.`
- en, dòng căn thường: `{i}. {home}: {own}.`
- vi, đầu tin: `Khách chọn {n} căn của anh/chị. Có thể nhận căn này và bỏ căn kia.`
- vi, dòng căn lệch giá: `{i}. {home}: có môi giới khác rao {quoted}, tin của anh/chị ghi {own}. Nhận thì nhận ở {quoted}, chỉ cho khách này.`
- vi, dòng căn thường: `{i}. {home}: {own}.`
- Ví dụ: "Khách chọn 2 căn của anh/chị. Có thể nhận căn này và bỏ căn kia. 1. 2PN Hải Châu: có môi giới khác rao 11 triệu, tin của anh/chị ghi 12 triệu. Nhận thì nhận ở 11 triệu, chỉ cho khách này. 2. 1PN Sơn Trà: 9 triệu."

### A2b. Dòng căn cho ca 38 và ca không còn ai rao giá xin: CHƯA DUYỆT, không test, không code
Một dòng cho cả hai ca, vì dòng A2 "có môi giới khác rao" sai sự thật ở đó.
- en: `{i}. {home}: the renter asked at {quoted}, you list it at {own}. Take this renter at {quoted}, for this renter only.`
- vi: `{i}. {home}: khách yêu cầu ở giá {quoted}, tin của anh/chị ghi {own}. Nhận thì nhận ở {quoted}, chỉ cho khách này.`

### A3. Nút dưới tin A2: ĐÃ DUYỆT (35)
Hai nút cạnh nhau: `Chọn căn ({n})` (`broker_viewing.choose_homes`, en `Choose homes ({n})`) và "Chọn giờ xem" đã có.

### A4. Tin nhắc sau 12 giờ: `broker_viewing.price_nudge` (ĐÃ DUYỆT 34)
- en: `The renter is still waiting for your answer. {home}: take this renter at {quoted} (your listing says {own}), or skip it.`
- vi: `Khách vẫn đang chờ câu trả lời của anh/chị. {home}: nhận khách này ở {quoted} (tin ghi {own}) hoặc bỏ qua.`
- Ví dụ: "Khách vẫn đang chờ câu trả lời của anh/chị. 2PN Hải Châu: nhận khách này ở 11 triệu (tin ghi 12 triệu) hoặc bỏ qua."
- Giá vẫn là giá khách đã thấy lúc bấm (quyết định 22, 31).

### A5. Màn /pick: CHƯA DUYỆT, test không ghim

| Key | en | vi | Ví dụ |
|---|---|---|---|
| `pick.price_note` | `Another broker lists this home at {quoted}. If you take it, it is {quoted} for this renter only. Your listing stays at {own}.` | `Có môi giới khác rao căn này {quoted}. Nếu nhận, bạn nhận {quoted} chỉ cho khách này. Tin của bạn vẫn ghi {own}.` | dưới căn X: 11 và 12 triệu |
| `pick.home_take` | `Take` | `Nhận` | căn Y 9 triệu: Nhận |
| `pick.home_skip` | `Skip` | `Bỏ căn này` | căn X 11 triệu: Bỏ căn này |
| `pick.agree_button` (một căn) | `Take at {quoted}, {time}` | `Nhận giá {quoted}, {time}` | "Nhận giá 11 triệu, 14:00 T5" |
| `pick.take_button` (nhiều căn) | `Take {k} of {n} homes, {time}` | `Nhận {k}/{n} căn, {time}` | "Nhận 1/2 căn, 14:00 T5" |
| `pick.error_none_chosen` | `Choose at least one home, or skip this renter.` | `Chọn ít nhất một căn, hoặc bỏ qua khách này.` | bỏ cả X 11 và Y 9 |
| `pick.error_price_agreement` | `Confirm the price of {quoted} for this home first.` | `Bạn cần đồng ý giá {quoted} cho căn này trước.` | chưa đồng ý 11 triệu |
| `pick.error_changed` | `This request has changed. The page was reloaded.` | `Yêu cầu đã thay đổi. Trang đã tải lại.` | khách bỏ X, còn Y 9 triệu |
| `pick.skip_confirm` | `Skip this renter for all {n} homes?` | `Bỏ qua khách này ở cả {n} căn?` | 2 căn: 11 và 9 triệu |

Cách đánh dấu sẵn khi mở màn cũng chưa duyệt. Khuyên: căn không lệch giá được chọn sẵn, căn phải hạ giá thì không.

### A6. Nhãn nhiều môi giới: ĐÃ DUYỆT (36)
- vi: `Yêu cầu được gửi tới mọi môi giới đang rao căn này`
- en (nháp): `Your request goes to every broker listing this home`
- Chỗ đặt nhãn chờ mẫu, test không ghim.

### A7. Khách được hỏi lại khi giá đổi: ĐÃ DUYỆT (26, 40)
- vi: `Giá căn {home} vừa đổi từ {old} sang {new}. Bạn vẫn muốn xem chứ?` Hai nút: `Có`, `Không`.
- Bản en và ba ngôn ngữ còn lại: chưa có.

### A8. Hai câu bot tuổi tin: ĐÃ DUYỆT (50)
- `Đã đánh dấu chưa chắc. Khi chắc căn còn trống, bấm Còn trống.`
- `{n} tin của {tên} đã quá 14 ngày chưa xác nhận. Căn còn trống không?`

## B. Phía khách

| Key | en | vi | Ví dụ |
|---|---|---|---|
| `renter.agreed_price` | `{broker} takes you at {quoted}.` | `{broker} nhận bạn ở giá {quoted}.` | CHƯA DUYỆT |
| `renter.other_prices` | `Also listed at {prices}` | `Còn được rao ở {prices}` | "Còn được rao ở 12 triệu" |
| `renter.stock_empty` | `No home in the kho fits your request yet.` | `Chưa có căn nào trong kho hợp yêu cầu của bạn.` | ngân sách 8 triệu, kho thấp nhất 9 triệu |
| `renter.home_not_taken` (ĐÃ DUYỆT 39) | `{broker} takes your viewing of {taken}, but not {skipped}.` | `{broker} nhận cho bạn xem {taken}, không nhận {skipped}.` | nhận Y 9 triệu, không nhận X 11 triệu |

## Chưa có nháp, phải vẽ màn trước
- Bản chính thiếu ô trên thẻ kho.
- Nhãn "giá có thể sai": chỗ đặt và bản dịch.
- Bốn trạng thái (tải, rỗng, lỗi mạng, hết phiên) của màn Quản trị mới và của bước chọn căn ở /pick.
- Các dạng "Khác nhau" khi admin chấm căn.
