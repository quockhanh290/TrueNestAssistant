# Review dịch ngược 06/11: SALEFIX (faa6b05), S5+S12 (3511945), KHO (f416ddf)
Bản en là chuẩn. 52 khoá renter (8 + 11 + 33) x ru/zh/ko = 156 câu, cộng vi kiểm biến. Thêm 5 khoá vi-only của BROKER_VIEWING_TEXT (debrief_summary_partial/none, debrief_guest, closed, expired): đủ {name} {seen} {total} {at}, giọng anh/chị nhất quán.
Biến ({n} {x} {price} {area} {beds} {median} {p25} {p75} {date} {details}) đủ ở cả 4 bản, không thừa, không sót tiếng Việt/Anh. Bản vi có đủ biến và [[you]] ở các câu cần.

| khoá | ngôn ngữ | vấn đề | đề xuất sửa |
|---|---|---|---|
| schedule_home_many | ru | LỆCH: "{n} объектов" dùng cho cả n=2..4 (đúng: 2-4 объекта, 21 объект); số nhiều sai | cần dạng 3 (one/few/many) hoặc đổi cách ghi: "объектов: {n}" |
| schedule_broker_many | ru | LỆCH: "{n} риелторов" cùng lỗi (2-4 риелтора) | "риелторов: {n}" hoặc thêm dạng few |
| kho_sort | en | NÊN XEM: "{n} homes" khi n=1 thành "1 homes" (ru/zh/ko tránh được nhờ "Вариантов: {n}", "{n} 套", "{n}개") | đổi "Homes: {n} · lowest..." hoặc có dạng số ít |
| kho_btn_ask | ru | NÊN XEM: "Запросить просмотр: {n}" không nói {n} là gì (en: {n} homes) | "Запросить просмотр жилья: {n}" |
| market_beds / market_line_noffers | ru | NÊN XEM: "спален: 2 в районе X обычно..." gượng, dễ đọc nhầm | market_beds "{n}-комн." hoặc đổi câu noffers: "Обычно в районе {area} ({beds}) цена {p25}–{p75}/мес..." |
| schedule_home_one/many | zh | NÊN XEM: "套房" thường nghĩa căn hộ suite/studio, không phải "căn nhà" nói chung | "{n} 套房源" (hoặc "{n} 个房源") |
| kho_expired_body | ko | NÊN XEM: "다시 여세요" là mệnh lệnh thô hơn các câu khác (-습니다/주세요) | "이 페이지를 닫고 봇 메시지에서 다시 열어 주세요." (tương tự kho_hint "선택하세요" -> "선택해 주세요") |
| schedule_summary_counts | ru/zh/ko | GHI CHÚ: en "{homes} from {brokers}", vi "của"; ru/zh/ko chỉ ngăn bằng dấu, mất quan hệ "từ" nhưng không đổi hành động | chấp nhận; nếu muốn sát: ru "{homes} от {brokers}" |
| close_confirm_viewing | en/ru/zh/ko | GHI CHÚ: "viewing" số ít, nhưng {details} có thể nhiều dòng; vi cũng số ít | thêm "(s)" hoặc đổi "Confirmed viewings below will also be cancelled" nếu code nối nhiều lịch |
| open_need_first, cannot_answer | ru/zh/ko | Dịch ngược khớp en, lịch sự, đủ ý (/my giữ nguyên) | không |
| contacts_*, keep_* (11 khoá) | ru/zh/ko | Dịch ngược khớp en. Chỉ lưu ý nhỏ: ru "понравившихся вариантов" rộng hơn "homes" nhưng đúng ngữ cảnh | không |
| kho_* còn lại, market_line, market_none, price_*, btn_kho, notice_no_offer_stock(_ask) | ru/zh/ko | Khớp ý en; market_line đủ 7 biến ở cả 3 ngôn ngữ | không |
| market_date (hàm) | ru/vi | GHI CHÚ: ru dùng "%d/%m" như vi, chấp nhận được | không |

## Tổng
- Số khoá soát: 52 renter (156 câu ru/zh/ko) + 52 vi kiểm biến + 5 khoá vi-only.
- LỆCH (đổi nghĩa/sai ngữ pháp thật): ru 2, zh 0, ko 0, en 0, vi 0.
- NÊN XEM: ru 2 (kho_btn_ask, market_beds/noffers), zh 1 (套房), ko 1 (kho_expired_body, nhẹ: kho_hint), en 1 (kho_sort "1 homes").
- GHI CHÚ không tính lỗi: summary_counts (mất "từ"), close_confirm_viewing (số ít).
- Việc cần kiểm trong code (ngoài phạm vi chỉ đọc bản dịch): nơi gọi schedule_home_one/many có chọn theo n==1 hay không, và ru có cần dạng few hay không.
