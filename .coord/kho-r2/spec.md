# KHO lượt 2 (câu 79): tin "Xin xem" gửi môi giới ghi giá thấp nhất trên thị trường (23/11/2026)

Nguồn: Khanh popup 23/11 "Đổi tin gửi MG, bỏ 65" (memory project-kholabel-scope-decision-22-11.md câu 79). Ví dụ duyệt:
X rao 11tr, Y rao 13tr → tin gửi Y ghi thêm "Giá thấp nhất trên thị trường cho căn này hiện là 11tr" (không nêu tên X).
Test chấp nhận: `tests/acceptance/kho_rule/test_kr_n79_market.py` (6, 3 đỏ), `tests/acceptance/kho_public/test_kho_n79_note.py`
(2 đỏ). Sửa một câu kiểm trong `test_kr_n65_words.py::test_n65_who_is_dearer_does_not_get_those_words` (người viết test
sửa theo câu 79: vẫn cấm chữ của câu 65 "đã đăng", không còn cấm cụm "giá thấp nhất").

## Luật
- Giá thị trường của căn = giá chính của thẻ kho (`entry["price_vnd"]`: giá rẻ nhất hợp lý, không tính giá nghi sai),
  đọc LÚC TIN ĐI (cùng `renter_stock.kho_cards` mà `renter_schedule.broker_lines` đã đọc). Thẻ không còn → không có.
- Dòng thị trường chỉ có khi giá thị trường < giá tin của chính môi giới lúc tin đi (`own_now`). Người rẻ nhất không bị
  nhắc lại giá mình; giá khách xin (câu 65) không bao giờ lộ qua dòng này.
- Câu (vi, nguyên văn): `Giá thấp nhất trên thị trường cho căn này hiện là {market}.` `{market}` viết như các giá khác
  của tin (`money_vi`, vd "11 triệu"). Không tên, không số điện thoại môi giới khác.
- Tin một căn: thêm câu sau câu hiện có (cách một dấu cách hoặc xuống dòng). Tin nhiều căn: một dòng riêng ngay dưới
  dòng căn đó; dòng các căn giữ nguyên chữ (test câu 65 đọc nguyên dòng `^...$`).
- Không lộ giá khách xin: nếu giá thị trường == giá khách xin (quoted) và dòng căn đó không tự nêu quoted (kiểu khác
  RAISED), THAY câu thị trường bằng câu không có số (Khanh đảo 23/11): `Các môi giới khác đang đăng căn này ở mức giá
  khách xin.` (cùng chỗ đặt: tin một căn nối sau, tin nhiều căn một dòng riêng dưới dòng căn đó). Kiểu RAISED đã nói
  quoted thì giữ câu có số. Tin môi giới hiện chỉ có tiếng Việt (BROKER_VIEWING_TEXT), nên câu mới chỉ cần vi.
  Test: `test_kr_n79_market.py::test_n79_when_the_market_is_the_price_asked_...` + `..._is_the_number_when_...`;
  câu 64 (`test_kr_n64_silence`) vẫn phải xanh.
- Tin nhắc (nudge) không đổi.
- `broker_lines` thêm khoá `market_vnd` (int hoặc None) cho mỗi dòng; `/pick` có thể đọc, không bắt buộc hiện.

## /kho
Trang chi tiết thêm câu "Yêu cầu xem căn gửi đến môi giới sẽ ghi rõ giá thấp nhất trên thị trường hiện có" (khoá i18n
riêng, đủ vi/en/ko/zh/ru), đặt cạnh câu "Yêu cầu được gửi tới mọi môi giới đang rao căn này".

## Tệp được sửa
`renter/renter_schedule.py` (broker_lines), `renter/renter_text.py` (BROKER_VIEWING_TEXT + broker_ask_message; KHÔNG
đụng các dòng offer_shortlist/shortlisted — phiên ui-v3-renter đang sửa), `webapp/static/kho/kho-i18n.js`,
`webapp/static/kho/kho-ui.js`.

## Cổng
test_kr_n79_market + test_kho_n79_note xanh; `tests/acceptance/kho_rule`, `kho`, `kho_public` không thêm đỏ so với gốc
0d17da32; tầng nhanh xanh; vì sửa renter_text.py (dùng chung) thêm `python -m pytest tests --ignore=tests/acceptance -n 4`.
