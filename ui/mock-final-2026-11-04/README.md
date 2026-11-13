# Bản ghép cuối, 04/11/2026 (mẫu HTML tĩnh, chưa đụng code sản phẩm)

**Ý tưởng chính:** môi giới làm việc theo một vòng: có căn → ghép với khách → gửi → hẹn xem → chốt. Màn nào cũng phải giúp vòng này đi nhanh hơn.

Sáu màn: `home.html`, `matches.html` (mới), `matches-selected.html` (matches đã chọn 2 căn, quyết 4/11), `detail.html`, `detail-free.html`, `list.html` (chép nguyên polish 4/11). Dựng lại bằng `python build.py`, chụp `python shot_after.py`, cổng `python check_gates.py` (Windows cần `PYTHONIOENCODING=utf-8`). Ảnh ở `shots/<màn>-<light|dark>-<first|full>.png`, số đo ở `shots/measure.json` và `shots/gates.json`.

## Cổng G1–G6: TẤT CẢ ĐẠT (sau khi sửa 1 lần)
- G1 không hex/rgb: 0 kết quả (6 tệp). G4 không biến lạ, `--mk-*` chỉ dựng từ `--st-`/`--acc-`/`--c-surface`.
- G2 fixed/sticky ở đáy: detail 1, detail-free 1, home/matches/matches-selected/list 0 (nút gửi gộp nằm trong nội dung, không sticky).
- G3 (cả detail và detail-free): giới hạn y=772, đều đạt (số đo bên dưới). Lần chạy đầu G3b đỏ vì ô khoá thấp hơn khối khách 2px (638 so với 640); đã sửa mẫu (ô khoá cao 182px), không nới cổng.
- G5 ảnh sáng khác tối, không trùng hash (20 ảnh), data-scheme đúng, 3 phông đã nạp. Không chữ < 12px, mọi nút chạm >= 44px.
- G8 (mới 4/11): nhãn/chip trong thẻ (matches, matches-selected, list) cách mép trong thẻ >= 8px và không bị cắt chữ (scrollWidth <= clientWidth); in danh sách vi phạm. Đột biến thử: đẩy nhãn "Đã gửi" chạm mép phải thẻ (minEdge 2px) -> G8 ĐỎ; hoàn nguyên -> XANH.
- G6 tách ngưỡng: list thẻ cao 148px (<= 150); matches thẻ cao 156px (<= 164, quyết 4/11).
- G7 (mới): nút nền đặc cách mép thẻ/hàng (dưới, phải) >= 8px: matches dưới 8px (trước 0) và trên 8px (trước 0 so với ảnh, ~4px so với địa chỉ; nay 8px so với ảnh, 9px so với địa chỉ), home "Gửi căn" 8px, detail "Gửi" 8px; 0 vi phạm. Đột biến: `.card--m{padding-bottom:0}` -> G7 ĐỎ (dB=0); `.card--m .card__foot{margin-top:0}` -> G7 ĐỎ (vế trên); hoàn nguyên -> XANH.

## Số đo (390x844)
| Màn | Số đo |
|---|---|
| detail | đáy giá y=298; đáy thẻ liên hệ y=370; đáy hàng Sửa/Bài đăng y=422; đáy biểu ngữ "Thiếu 3 mục" y=474 (chữ không bị cắt); dòng số đo "Đã gửi 5 lần · 12 lượt xem · 1 lịch hẹn" thêm 26px; đáy khối khách (3 khách) y=718 (trước 692; < 772, không cần rút xuống 2 khách); nút đáy cao 72 |
| detail-free | cùng số kể cả biểu ngữ y=474, riêng đáy khối khoá y=718 (khớp khối khách, G3b 718 = 718); không lộ tên hay số khách |
| list | 6 thẻ cao 148px; 3 thẻ trọn khung đầu; cao trang 1208 |
| matches | 6 thẻ cao 156px (148 + 8px trống trên hàng nút); 4 thẻ trọn khung đầu; cao trang 1148 |
| matches-selected | 6 thẻ cao 156px; 3 thẻ trọn khung đầu (nút "Gửi 2 căn" trong nội dung chiếm 64px dưới khối đầu trang); 0 phần tử fixed/sticky |
| home | đáy nội dung y=734; % màn trống = (844-734)/844 = 13,0%; không cuộn (cao trang 844) |

## Đếm chạm (từ trang chính) — cập nhật 5/11
Hai cột: "tới màn bắt đầu hành động" (luật ≤ 2, chủ dự án quyết đếm kiểu này) và "đủ tới khi xong". Luồng thật đọc từ webapp/static/v2/pages-listings.js:336-344 (nút share = enterSelect) và pages-more.js:106-206 (/send/clients, /send/review, /clients/:id/matches). Chạm "Telegram chọn chat" nằm ngoài app nhưng vẫn đếm vào cột đủ.

| Việc | Tới màn bắt đầu | Đủ tới khi xong | Đường đi |
|---|---|---|---|
| Gửi 1 căn cho khách (từ trang chính) | **2** | **4** | Gửi căn (dòng khách) → Gửi (thẻ) → màn Xem lại (đã biết khách) → Gửi cho khách → Telegram chọn chat |
| Gửi nhiều căn cho khách (3 căn) | **2** (vào chế độ chọn) | **8** (N căn = N + 5) | Gửi căn → Chọn nhiều → Chọn x3 → Gửi 3 căn → Xem lại: Gửi cho khách → Telegram chọn chat |
| Gửi từ danh sách căn (1 căn) | **2** (Gửi = vào chế độ chọn, căn đó chọn sẵn) | **6** | Quản lý căn → Gửi (thẻ) → Gửi N căn → Chọn khách → Xem lại: Gửi cho khách → Telegram chọn chat |
| Gọi chủ nhà / số trong tin | **2** (gọi luôn) | **2** | Quản lý căn → Gọi (thẻ). Từ chi tiết 3. Từ Căn hợp: 2 (Gửi căn, Gọi) |
| Hẹn xem | **2** (mở form) | **6** (ước lượng) | Quản lý căn → Hẹn xem → chọn khách → chọn ngày → chọn giờ → Xác nhận (form bookSheet, số bước theo mô tả, chưa đọc hết mã) |
| Sửa căn | **3** (ngoại lệ đã duyệt) | **4** tối thiểu | Quản lý căn → thẻ → Sửa → (sửa) → Lưu |
| Bài đăng | **3** (ngoại lệ); "Bài đăng sẵn" trên list = **2** | **4** | Quản lý căn → thẻ → Bài đăng → Sao chép/Gửi |
| Thêm căn / mở chi tiết | **2** | **2** | Quản lý căn → Thêm căn / thẻ |
| Dashboard, Quản lý khách, Hồ sơ, Cài đặt | **1** | **1** | dòng điều hướng |

## Thay đổi so với hướng C và polish
- Home: khối "Khách đang chờ căn" đổi thành **"Khách cần căn"**, dòng phụ "N ngày chưa liên hệ" (đúng nghĩa `followups`). Bỏ "Xem hết 7"; vào danh sách đầy đủ bằng dòng "Quản lý khách" sẵn có. "Gửi căn" dẫn sang `matches.html`.
- matches: đầu trang avatar chữ cái đầu + tên + tóm tắt nhu cầu + số căn hợp; thẻ y hệt polish 148px, hàng icon thay bằng nút "Gửi cho Chị Lan" nền nhìn thấy 36px (vùng bấm 44px qua ::before) + icon Gọi 44px; trên nền nút cách đáy ảnh 8px (hàng đáy margin-top 8px) và dưới cách mép thẻ 8px (padding-bottom 8px, hàng đáy 36px), tổng 156px (quyết 4/11, thay 148px); điểm "Hợp N" trên dòng tên, nhãn cảnh báo ("Vượt 3tr") trên dòng thông số. Không nút đáy, không fixed.
- detail: thêm hàng "Sửa" + "Bài đăng" dưới thẻ liên hệ; tiêu đề khối khách "7 khách" là tổng thật `total`, bỏ link "Xem hết".
- detail-free: khối khoá "Ghép khách tự động có trong Premium" + nút "Xem gói Premium".

## Trường API đã dùng (có thật) và còn thiếu
- `GET /api/client/<id>/matches` (api.py:385): `client{id,name,budget_min,budget_max,bedrooms,accepted_bedrooms,district,ward,property_type,area_label,bedroom_choice_labels}`, `items[]` = listing_summary (`id,title,price,price_vnd,bedrooms,area_m2,bathrooms,district,ward,street,available_from,availability,status,photos[],photo_count,...`) + `match_score, savings_vnd, age_days, freshness_label, warning_label, sent_at, sent_label_vi, pet_note?, over_budget_note?, title_plain, title_hint`; `total, hidden_*`. Gói Free nhận 403 (tier refusal).
- Mẫu dùng: `match_score` ("Hợp 92"), `over_budget_note`/`warning_label` ("Vượt 3tr"), `availability`, `photos`, `price`, `title`. Chưa vẽ trong mẫu nhưng có: `sent_label_vi` (căn đã gửi cho khách này), `pet_note`, `freshness_label`.
- `GET /api/listing/<id>/clients` (api.py:461): `items[{id,name,status,urgency,match_score,warning_label,pet_note,over_budget_note}], total`; Free nhận 403 -> dựng khối khoá, không hiện tên.
- `GET /api/today`: `followups[{id,name,summary,urgency,days_since_update}]` cho khối "Khách cần căn".
- **Còn thiếu / chỉ là số mẫu:** (1) tóm tắt nhu cầu ở đầu matches: `/matches` không trả một chuỗi `summary` sẵn, phải ghép từ `client.bedroom_choice_labels`, `area_label`, `budget_max` (hoặc dùng `_client_summary` ở phía máy chủ rồi thêm vào payload); (2) số "7 khách" ở chi tiết lấy từ `total` nhưng nhãn "Hợp N" chỉ có điểm, không có tên khối; (3) chữ cái đầu avatar tự lấy từ `name`, API không có ảnh khách; (4) số 291 căn, 12 khách trên home là số mẫu (`counts.clients` là tổng mọi trạng thái, không phải "đang tìm"); (5) không có tên chủ nhà (đúng theo API).

## Tệp sản phẩm sẽ phải sửa (chỉ biết tên, chưa sửa)
- `webapp/static/v2/pages-hub.js` (trang chính: đổi nhãn khối followups, bỏ "Xem hết", nút Gửi căn sang `/clients/:id/matches`).
- `webapp/static/v2/pages-more.js` (màn `/clients/:id/matches` đã có theo chú thích đầu tệp: đầu trang khách, nút "Gửi cho <tên>" trên thẻ, bỏ hàng 3 icon).
- `webapp/static/v2/pages-listings.js` (chi tiết căn: hàng Sửa/Bài đăng, khối khách hợp trong khung đầu, trạng thái khoá cho Free; thẻ list giữ nguyên).
- `webapp/static/v2/app2.css` (lớp mới: `dact`, `m-head`, `mscore`, `sendm`, `lockbox`) và `webapp/static/v2/api2.js` chỉ nếu thêm trường `summary`.
- `webapp/api.py` `get_client_matches` nếu chọn thêm `summary` vào `client`.
- `webapp/static/v2/tokens.css`: không cần token mới (mock.css dùng lại bộ `--mk-*` của polish dựng từ `--acc-*`/`--c-surface`).

## Quyết định chủ dự án 4/11
- Sửa căn và Bài đăng ở 3 chạm là ngoại lệ được chấp nhận (sửa gắn với một căn cụ thể, nên phải vào chi tiết căn trước).
- Chi tiết căn có biểu ngữ "Thiếu 3 mục: Tầng, Tiền cọc, Thú cưng · Bổ sung ›" ngay dưới hàng Sửa/Bài đăng (kiểu biểu ngữ của polish: chấm --st-attn-fg, nền trạng thái, cao 44px). Biểu ngữ chỉ hiện khi căn thiếu thông tin.
- Design đã chốt. Cổng sau khi thêm biểu ngữ: G3 (đo thêm đáy biểu ngữ + chữ không cắt), G3b (692 = 692), G1-G6 đều đạt.
- Phông số: PA3 — Be Vietnam Pro cho giá/ô số (600, số tự nhiên), JetBrains Mono chỉ cho SĐT, bỏ Space Grotesk; khi code phải sửa luật B15 + phần phông trong CLAUDE.md và --f-num trong tokens.css. Đo sau đổi: 34 phần tử giá/số đều Be Vietnam Pro, chữ dùng JetBrains Mono chỉ "0905 123 456"; y giá/liên hệ không đổi (G3: 298/370, đáy khối khách 692), G1-G6 đạt.

## Quyết định 4/11 (sau nghiên cứu, docs/research/ui-benchmark-2026-11-04.md)
1. **Gửi nhiều căn một tin (matches, matches-selected).** Mỗi thẻ có ô chọn đè góc trên-trái ảnh (vùng bấm 44px, thẻ vẫn 156px). Nút "Gửi cho Chị Lan" trên từng thẻ giữ nguyên để gửi 1 căn. Khi chọn >= 1 căn, hiện nút "Gửi 2 căn cho Chị Lan" trong nội dung, ngay dưới khối đầu trang; không thanh đáy, không fixed, không sticky; thẻ được chọn có viền màu nút. **Máy chủ ĐÃ hỗ trợ**: `POST /api/share` (webapp/server.py:404) nhận `listing_ids` là danh sách, `create_share` (api.py:1028) dedupe rồi `send_rules.prepare_send(broker_id, valid, client_id, ...)`; trang chia sẻ trả `listings[]` (api.py:1158-1170). Chưa kiểm số căn tối đa mỗi trang chia sẻ (không đọc trong lượt này).
2. **Nhãn đã gửi.** 2 thẻ đầu/giữa có nhãn "Đã gửi ngày 02/11" và "Đã gửi ngày 03/11", nguồn `sent_label_vi` (db/send_rules.py:117, trả đúng chuỗi "đã gửi ngày dd/mm", chữ thường, KHÔNG chứa tên khách; tên "Chị Lan" đã có ở đầu trang). Chữ trong mẫu viết hoa chữ đầu; khi code phải viết hoa ở giao diện. Thẻ đã gửi: nút chính đổi thành dạng phụ "Gửi lại" (nền chip). Nhãn thay chỗ nhãn cảnh báo trên dòng thông số, nên thẻ vừa đã gửi vừa vượt ngân sách chưa có chỗ (cần quyết khi code).
3. **Dòng số đo ở detail và detail-free:** "Đã gửi 5 lần · 12 lượt xem · 1 lịch hẹn", đặt dưới biểu ngữ thiếu, trên khối khách hợp. **SỐ MẪU**: API hiện chỉ có `view_count`/`booking_count` theo từng trang chia sẻ (api.py ~1139), chưa có tổng theo căn; cần truy vấn mới cộng qua các trang chia sẻ chứa căn đó (kể cả đếm "đã gửi N lần" từ lịch sử gửi). Khối khách hợp vẫn đáy 718 <= 772.
Cổng sau thay đổi: G1-G7 TẤT CẢ ĐẠT (matches-selected đã thêm vào shot_after và check_gates; G7 mở rộng cho cả khung nút gửi gộp). Không đột biến lần này.

## Quyết định chủ dự án 4/11 (lượt sau): một nút gửi
1. **matches-selected:** khi có >= 1 căn được chọn, mọi thẻ ẩn nút gửi lẻ ("Gửi cho Chị Lan" / "Gửi lại"). Thẻ đã chọn ghi chữ "Đã chọn" ở chỗ của nút; thẻ chưa chọn để trống, chỉ còn icon Gọi. Màn chỉ còn nút gộp "Gửi 2 căn cho Chị Lan". matches (chưa chọn) giữ nút gửi lẻ. Số chạm không đổi.
2. **Nhãn "Đã gửi ngày dd/mm"** chuyển xuống hàng đáy, bên trái (chỗ cũ của "Trống ngay"), cùng hàng nút Gửi lại. Dòng thông số chỉ còn nhãn cảnh báo ("Vượt 3tr"), nên thẻ vừa đã gửi vừa vượt ngân sách giờ có chỗ cho cả hai. Trạng thái trống (Trống ngay / Trống từ dd/mm) thành chip nhỏ góc dưới-trái ảnh 96px (`--mk-photo-chip`, chữ 12px, không chấm màu, cao 20px, cách mép ảnh 4px); ô chọn vẫn góc trên-trái. Vừa đủ chỗ: "Trống từ 01/12" không bị cắt (G8 xanh).
3. Kết quả đo: thẻ matches và matches-selected cao 156px (<= 164); list 148px; đủ 11 cổng xanh (G1-G8).
- 4/11 G9: icon Gọi luôn sát phải hàng đáy thẻ (mock.css, .card__foot--m .tap margin-left:auto); check_gates.py thêm G9 (lệch mép phải <= 1px, cách mép thẻ <= 16px; ở list đo nhóm 3 icon). Đột biến bỏ sửa: đỏ; hoàn nguyên: xanh.

## Quyết định chủ dự án 4/11 (lượt sau nữa): gộp thông số vào dòng giá, dòng phụ ở chi tiết
Trước: thẻ căn có giá "18tr" 38px trên dòng riêng rộng 236px, bên phải trống 198px; chi tiết có hàng "21tr /tháng … Trống từ 15/11" hở giữa (giá chỉ rộng 54/334px).
1. **Thẻ (list, matches, matches-selected):** dòng thông số gộp vào dòng giá: "18tr" (Be Vietnam Pro 600, 20px như cũ) rồi "2PN · 2WC · 60 m²" (13px, màu hint, căn baseline, khoảng cách 8px). Thông số dài thì cắt bằng "…" ở phần thông số, giá không co (`flex:none`). Nhãn "Vượt 3tr" chuyển sang dòng địa chỉ, bên phải (địa chỉ cắt "…" trước, nhãn không cắt, G8 xanh). Dữ liệu mẫu Villa đổi "4PN" thành "4PN · 4WC · 220 m²" để dòng giá không trống.
   Đo sau: list thẻ cao 148px (trước 148) / 3 thẻ trọn khung đầu; matches 156px (trước 156) / 4 thẻ; matches-selected 156px / 3 thẻ. Chiều cao không đổi vì khung thẻ cố định 96px, dòng giá vẫn là một hàng.
2. **Chi tiết (detail, detail-free):** thêm dòng phụ dưới hàng giá: "Tối thiểu 6 tháng · Điện 3.500đ/kWh · Phí QL 200k" (13px, màu hint, một dòng, "…" nếu quá dài; bản đầu "Thuê tối thiểu" bị rớt dòng ở 390px nên rút thành "Tối thiểu"). Trường thật (webapp/api.py, `listing_detail`): `min_lease_months`, `electricity_price` + `electricity_unit`, `management_fee`. **Trường rỗng thì bỏ khỏi dòng; rỗng hết thì ẩn cả dòng** (khi code). Ba mục này bỏ khỏi "Thông tin thêm" (còn Loại hình, Tiền nước) để không hiện hai lần. Đo: đáy khối khách 738 (trước 718; <= 772), G3b 738 = 738.
3. **G6:** list <= 150, matches <= 164, vẫn >= 3 thẻ trọn khung đầu (không nới).
4. **G10 (mới):** ở mọi thẻ, khoảng trống bên phải hàng giá (tính tới hết chữ thông số) <= 50% chiều rộng cột chữ, và giá không bị cắt. Đo: matches 75/76/59/76/102/79px, list 76/98/99/60/90/76px (cột ~ 236px, ngưỡng ~ 118px); 0 vi phạm.
Kết quả: G1-G10 TẤT CẢ ĐẠT. Ảnh đã xem: list-light-first, detail-dark-first, matches-light-first.

## Biến thể so sánh 4/11: dòng thông số có icon (chưa thay bản hiện tại)
`list-icons.html` và `matches-icons.html` (sinh bởi build.py, hàm `with_icons`) giống list/matches, chỉ khác dòng giá: "21tr" rồi icon giường + 2, icon bồn tắm + 2, icon diện tích + "65 m²" (Studio: giường + "Studio"). Icon nét `bed`/`bath`/`area` 15px, màu muted (token --c-muted, chính là màu chữ thông số), khoảng giữa các cặp 10px, căn baseline với giá. Cùng phông, thẻ cao y hệt (list 148, matches 156). Ảnh so 4 cột: `shots/cmp-icons-light.png`, `shots/cmp-icons-dark.png` (tạo bằng cmp_icons.py). Cả hai màn đã vào MEN của shot_after.py và các cổng; G1-G10 TẤT CẢ ĐẠT, không nới cổng.
Đo (thẻ 1, "2PN · 2WC · 65 m²"): chữ trơn rộng 114px, trống phải 75,5px; có icon rộng 131,6px, trống phải 57,9px. Trống phải nhỏ nhất ở list-icons 41,9px (Villa), lớn nhất 103,8px (matches-icons, thẻ "2PN · 2WC" không có diện tích); ngưỡng G10 ~118px nên không cổng nào sát. Dữ liệu mẫu không đổi.

## Đề xuất từ khảo sát 5/11 (trang mới *-prop, trang cũ giữ nguyên để so trước/sau)
Ảnh: shots/cmp-prop-light.png, cmp-prop-dark.png (sinh bởi cmp_prop.py). Ba trang đã thêm vào shot_after.py và check_gates.py; G1-G11 TẤT CẢ ĐẠT.
1. **home-prop.html:** tiêu đề nhóm "Khách cần căn · 7" (số mẫu 7; nguồn thật là độ dài followups trong /api/today, nhóm chỉ hiện 3 dòng). Nút "Gửi căn": chỉ dòng khách đầu là nút đặc, dòng 2-3 nút nhẹ (nền chip, vùng bấm vẫn 44px). Đáy nội dung 734/844 (trống 13%), như trang cũ.
2. **matches-selected-prop.html:** thẻ CHƯA chọn bỏ hàng đáy, icon Gọi đặt cuối dòng giá (sau nhãn "Hợp xx", vùng bấm 44px, lùi âm để dòng vẫn 26px); nhãn "Đã gửi ngày" chuyển xuống dòng thông số, căn phải. Thẻ chưa chọn cao 112px (trước 156); thẻ đã chọn giữ 156. Khung đầu trọn 4 thẻ (trước 3).
3. **detail-prop.html:** chip xanh (--st-open-*) "Thấp hơn 12% so với trung bình khu vực" đặt thành hàng riêng ngay dưới dòng giá, trên dòng điều kiện thuê (không vừa trên dòng giá). Số 12% là mẫu; nguồn market.get_market_insight / insight_badge_text, API chi tiết căn chưa trả. Đáy khối khách 738 -> 768 (<= 772, dư 4px).
4. **Thiếu dữ liệu thị trường:** không hiện chip (không có trang riêng); trang trông như detail.html.

## Bản gộp sau soát 5/11
Làm theo quyết định chủ dự án 5/11 (REVIEW-2026-11-05.md). build.py sinh thẳng 6 màn; tệp *-prop, list-icons, matches-icons không còn trong MEN (giữ nguyên tệp). Ảnh trước: shots/before-0511/; so sánh: shots/cmp-final-{light,dark}.png (cmp_final.py).
- **Danh sách**: bỏ hàng đáy; ảnh 112x132, 3 icon Gọi/Chia sẻ/Đặt lịch xếp dọc mép phải (3x44px); "Thiếu N" thành chip ở góc ảnh; dòng 5 = hợp đồng + nội thất (12px); thẻ 148px, 3 thẻ trọn khung đầu. Địa chỉ bỏ tên đường đã có trong tiêu đề. Giữ "Studio" và số phòng ngủ trong dòng thông số (bỏ đi thì dòng thông số của căn thiếu diện tích gần rỗng, đỏ G13). Tên/địa chỉ dài vẫn bị cắt bằng "…" (tên do máy chủ sinh).
- **Căn hợp**: ô tích luôn hiện là điều khiển chọn duy nhất, viền khi chọn, bỏ "Đã chọn" và nút gửi lẻ. Nút gửi tổng dính ĐỈNH (sticky top): 0 căn = "Chọn căn để gửi cho Chị Lan" (chưa bấm được), N căn = "Gửi N căn cho Chị Lan". Gọi một icon mép phải trên cùng. Thẻ 112px, 5 thẻ trọn khung đầu. Nhãn "Đã gửi ngày .." đặt ở cuối dòng địa chỉ (cùng chỗ "Vượt 3tr"); thẻ không có diện tích thì đặt ở dòng thông số.
- **Chi tiết**: nút đáy chính "Đặt lịch xem" + phụ "Gửi khách khác" (Free: "Gửi cho khách" + "Đặt lịch xem"); khối khách 3 dòng + "Xem cả 7 ›"; tiêu đề trang "Chi tiết căn" (hết lặp tên), bỏ chip "Còn trống" (chỉ còn "Trống từ 15/11"); "Điểm AI 60"; Sửa/Bài đăng thành 2 icon trên ảnh (vùng bấm 44px); ảnh 136px; chip giá thị trường có ở cả Free (để G3b so cùng chiều cao); lưới ghi "Còn 14 ô trống", băng giữ "Thiếu 3 mục". Khối khoá cao 226px bằng khối khách.
- **Trang chính**: "Khách cần căn · 7", chỉ dòng đầu nút đặc, "Xem cả 7 ›", bỏ "Gói Premium"; không cuộn.
- **Đếm chạm đổi**: gửi 1 căn từ trang chính = 3 (Gửi căn, tích, Gửi) — NGOẠI LỆ chủ dự án đã chấp nhận. Gọi từ danh sách căn hợp: 1 chạm (giữ). Xem cả 7 khách: 1 chạm từ trang chính.
- **Sửa cổng (nêu rõ)**: G2 chỉ coi sticky là lỗi khi dính đáy (bottom khác auto), vì nút gửi tổng dính đỉnh; G3 đo đáy khối khách thêm hàng "Xem cả 7" (.mmore); G11 list cần 5 dòng (matches vẫn 4). Thêm G12, G13 (đã thử đột biến ra đỏ rồi trả lại).

## Vòng 5/11 (chiều): quyết định chủ dự án theo app thật — GHI ĐÈ các mục cũ ở trên khi mâu thuẫn
- **Danh sách (phương án A, theo 99co 02, Meey 09, Realtor.com Pro)**: bỏ cột icon dọc. Ảnh 96px trái (chip "Thiếu N" góc ảnh), cột chữ rộng hết: tên, giá + trạng thái bên phải, thông số icon (+ "HĐ N tháng" căn phải của cùng dòng để dòng không gần rỗng, G13), địa chỉ; khe dòng 2px. Hàng đáy: đường kẻ mảnh + 3 nút chữ "Gọi | Gửi | Hẹn xem" chia đều, cao 44px, kiểu nhẹ (chữ màu nút, không nền), có vạch ngăn. Bỏ dòng điều khoản/nội thất (còn lại ở chi tiết). **G6 list đổi theo quyết định 5/11: thẻ ≤ 168px (đo 157) và ≥ 3 thẻ trọn khung đầu (đo 3)**; G11 list 4 dòng.
- **Nút Gọi trên thẻ list**: gọi số chủ nhà nếu có (`landlord_phone`), không có thì gọi số trong tin; nếu số đó trùng số của chính môi giới (`phone_is_mine`) thì ẨN nút Gọi, thẻ còn "Gửi | Hẹn xem" chia đều. Mẫu: thẻ "Mỹ Khê Riverside" ở trạng thái ẩn Gọi; aria "Gọi chủ nhà" chỉ khi là số chủ nhà (Hiyori, Studio, An Thượng), "Gọi số trong tin" ở Khuê Mỹ Đông 3 và Villa (chưa có số chủ nhà).
- **Căn hợp (Meey 09 / Compass / Realtor.com Pro)**: bỏ ô tích đè ảnh. Thẻ: ảnh 96, tên, giá + "Hợp N", thông số, địa chỉ (+ "Vượt 3tr" / "Đã gửi ngày dd/mm" cuối dòng địa chỉ, hoặc dòng thông số khi thẻ không diện tích); hàng đáy 2 nút 44px chia đều: "Gửi" (nút chính, đi thẳng màn Xem lại vì đã biết khách) | "Gọi" (nhẹ); thẻ 164px, 3 thẻ trọn khung đầu. Đầu danh sách: nút nhẹ "Chọn nhiều". Chế độ chọn nhiều: "Gửi" đổi thành "Chọn" (nhẹ) / "Đã chọn" (kiểu chính) cùng chỗ, "Gọi" giữ; đầu danh sách là nút chính dính ĐỈNH "Gửi 2 căn cho Chị Lan" + nút chữ "Huỷ". Không viền/tích thêm: chỉ trạng thái nút.
- **Chi tiết (Zumper 03, Compass 03, BoldTrail 05)**: MỘT nút đáy (Premium "Đặt lịch xem", Free "Gửi cho khách"). Hàng chữ "Sửa" + "Bài đăng" về dưới thẻ liên hệ, bỏ 2 icon đè ảnh. Khối khách cuối có hai lối "Xem cả 7 ›" | "Gửi khách khác ›". Thẻ liên hệ có HAI số trong một khối hai dòng: "Chủ nhà" 0912 345 678 (nút Gọi chính, aria "Gọi chủ nhà") và "Số trong tin" 0905 123 456 (nút Gọi nhẹ, aria "Gọi số trong tin"); số chủ nhà riêng tư, không gửi khách. **Đánh đổi chiều cao**: để G12 (≥ 24px) vẫn đạt, ảnh hero 112px (không phải 150) và khối khách hiện 2 khách thay vì 3 (đo: đáy khối khách y=747, đỉnh nút đáy 772, cách 25px; 3 khách cần thêm 60px nên không vừa). Khối khoá Free cao 166px = khối khách (G3b 747 = 747).
- **Trường API cần thêm**: `listing.landlord_phone` (mới: cột DB + ô trong form sửa căn, môi giới tự nhập, riêng tư); cờ `phone_is_mine` (so số trong tin/số chủ nhà với số môi giới đã lưu) để ẩn nút Gọi. Số trong tin vẫn là `contact_phone` hiện có.
- **Cổng**: G9 (icon Gọi cùng mép phải) thay bằng **G9b**: nút trong hàng đáy thẻ chia đều (lệch bề rộng ≤ 2px), cao ≥ 44px, đúng số nút (list 2 hoặc 3 và có ít nhất 1 thẻ 2 nút, matches 2). Đột biến: đổi flex nút đầu 1.6 -> ĐỎ (lệch 77px); hạ cao nút 40px -> ĐỎ; hoàn nguyên -> ĐẠT. G13 bỏ qua nhãn căn giữa bên trong `.fbtn` (nhãn nút nằm giữa nút là đúng thiết kế, không phải hàng rỗng; ghi rõ là chỉnh công cụ). G5 mono: regex chỉ số và dấu cách (9-13 ký tự) nên hai SĐT đều qua, không nới gì khác. G3/G12 đo thêm `.mmore2`.
- Đã gỡ: `chk`, sticky "Chọn căn để gửi cho Chị Lan", hero__acts, nút phụ ở thanh đáy chi tiết. Ảnh: shots/before-0511b/ (trước), shots/cmp-final2-{light,dark}.png (2 hàng x 6 màn).

## Cỡ nút 5/11
Chủ dự án chê "nút to quá". Đo bằng measure_btn.py (phần NHÌN THẤY, px CSS khổ 390) và đo ảnh app thật. Ảnh app là ảnh store có khung máy: đo bề rộng màn trong khung (mép trắng trong viền đen) rồi nhân 390/bề rộng màn. ĐÂY LÀ ƯỚC LƯỢNG (sai số vài px do đọc toạ độ bằng mắt trên lưới 20px).
| Nút | Trước (nhìn thấy) | Sau | App thật (ước lượng, quy 390) |
|---|---|---|---|
| Thẻ list Gọi/Gửi/Hẹn xem | 44 cao | 36 | Compass 05 "Request a tour/Comment" ~156x32 (màn 414); Realtor.com Pro 03 "Call/Text/Email" ~95x36 (màn 405) |
| Thẻ matches Gửi/Gọi/Chọn | 44 | 36 | 99co 02 "Call" ~75x38 (màn 370); Meey CRM 09 "Gọi điện" ~86x26, "Nhắn tin" ~65x26 (màn 365) |
| Nút trong khối khách (Gửi), trang chính (Gửi căn), Xem gói Premium | 44 | 36 | như trên |
| Sửa / Bài đăng, Trang đã chia sẻ / Bài đăng sẵn, Chọn để gửi, Thêm căn, Chọn nhiều, thanh dính | 44 | 36 | như trên |
| Gọi tròn (thẻ liên hệ) | 44 | 36 (ô bấm 44 bằng padding) | không có tham chiếu trực tiếp |
| Nút đáy chi tiết | 48 | 48 (giữ; thanh đáy 72 -> 68) | Zumper 03 "Check availability" ~187x50 (màn 463); Redfin 02 pill 20-28 cao, độ tin cậy thấp (không rõ bề rộng màn) |
Vùng bấm: phần nhìn thấy 36 + ::before inset -4px (trên/dưới) = 44; nút Gọi tròn dùng padding 4px + background-clip content-box. Dải ::before của hai nút liền nhau chỉ kéo dọc nên không chạm nhau ngang. Cổng G15 đo hình chữ nhật vùng bấm của mọi nút/dòng bấm: >= 44 mỗi chiều, không chồng nhau (2 cạnh chỉ chạm, không chồng).
Ảnh so: shots/cmp-buttons.png (thẻ list, thẻ matches, thẻ liên hệ của mẫu mới cạnh crop 99co/meeycrm/zumper/compass/realtorpro cùng khổ 390).
Kết quả: list thẻ 157 -> 153px (3 thẻ trọn khung đầu, như trước); matches thẻ 164 -> 156px (4 thẻ trọn khung đầu; trước 3-4). Chi tiết: ảnh hero 112 -> 144px; khách hợp vẫn 2 (khách thứ 3 cần thêm 53px, còn dư 25 -> 3 khách vi phạm G12); G12 = 25 (>= 24).
Sửa lỗi nhỏ: thanh dính matches-selected: nút "Gửi 2 căn cho Chị Lan" nowrap 14px, 278px rộng; "Huỷ" là nút nhẹ (nền chip) cùng cao 36. "Chọn" = viền màu nút (chưa chọn) / nền đặc "✓ Đã chọn"; "Gọi" trong thẻ matches = chữ, không nền, không viền.
G14 (mới): mọi nút (và nhãn chip/trạng thái) không xuống dòng và không tràn, đo ở 390 và 320 (nút). Lần đầu bắt được "Trang đã chia sẻ" xuống 2 dòng ở 320 -> sửa (gap/padding nhỏ, nowrap). Đột biến: (1) bỏ nowrap nút gửi tổng ở 390 -> vẫn XANH (chữ 14px vừa một dòng; nowrap chỉ là bảo hiểm); (2) bỏ nowrap + Huỷ rộng 150px -> ĐỎ ("Gửi 2 căn cho Chị Lan" 2 dòng ở 320). Đã trả lại, TẤT CẢ ĐẠT (G1-G15).
