# Báo cáo hiệu quả từng căn — mẫu chờ Khanh duyệt (11/12/2026)

Ảnh 390×844, chụp từ màn chi tiết căn THẬT (webapp demo cục bộ, DB demo bịa), thẻ báo cáo chèn vào.
Mọi con số trong ảnh là số bịa cho mẫu. Chụp lại: xem đầu `shoot.py`.

Lượt 2 (Khanh 11/12: thẻ bị hẹp, muốn bấm vào xem chi tiết hơn, thay hẳn mục «Hoạt động»): gộp A + B.
Thẻ tóm tắt đứng đúng chỗ mục «Hoạt động» cũ trong chi tiết căn; bấm vào mở màn chi tiết báo cáo.

## Báo cáo trang cá nhân `/m/` (Khanh 11/12: «Làm thêm 1 màn báo cáo riêng trong trang cá nhân»)
Script `shoot_m.py`, ảnh `m01`–`m08`. Số trong ảnh là số bịa.

| Ảnh | Nội dung |
|---|---|
| m01 / m02 | Màn «Trang Môi giới cá nhân của tôi»: ngay dưới thẻ «Xem như khách / Chia sẻ link» thêm mục **Hiệu quả trang**: 3 ô (Mở trang · Khách xem · Xem căn) + gợi ý đầu tiên + «Xem báo cáo trang ›» |
| m03 | Miễn phí: 6 ô, hiện số 3 ô đầu, che 3 ô (Liên hệ · Lịch xem · Chốt thuê); câu khoá + «Xem gói Premium ›» |
| m04 / m07 | Màn **Hiệu quả trang cá nhân**: 7 ngày / 30 ngày / Tất cả; 6 ô (Mở trang · Khách xem · Xem căn · Liên hệ · Lịch xem · Chốt thuê); Gợi ý cho bạn |
| m05 / m08 | Khách đến từ đâu (Facebook · Zalo · Google · Telegram · Mở trực tiếp · Không rõ: lượt mở + liên hệ); Căn được xem nhiều nhất (5 căn, chạm mở báo cáo từng căn) |
| m06 | Liên hệ theo kênh (donut); Khách làm gì trên trang (bản đồ · lọc/tìm · so sánh · lưu căn · chia sẻ trang); Lượt mở theo ngày |

| m09 / m10 | **Hiệu quả từng căn** (Khanh 11/12: «cần chi tiết thì link qua báo cáo từng căn»): mọi căn trên trang, xếp theo Lượt xem / Liên hệ / Chưa ai xem; mỗi dòng lượt xem · liên hệ · lịch xem, nhãn Đã chốt; chạm một căn mở báo cáo của căn đó |

Nối sang báo cáo từng căn (không lặp chi tiết căn trên màn trang): chạm một căn ở «Căn được xem nhiều nhất» → báo cáo căn
đó; «Tất cả 22 căn» → màn Hiệu quả từng căn (m09); gợi ý «4 căn không ai mở 14 ngày» có `›` → màn đó, lọc sẵn «Chưa ai xem».
Báo cáo từng căn đã có nguồn «Trang cá nhân» trong «Nguồn lượt xem», nên lượt mở căn từ `/m/` và từ link gửi khách cộng chung.

Đếm chạm: trang chính → chip «Trang cá nhân» (1) → «Xem báo cáo trang» (2). Đạt ≤ 2.

Dữ liệu phải thêm (đọc code 11/12, xem mục «Trang cá nhân `/m/`: đang ghi gì»):
- Đếm lượt mở trang danh sách `/m/<tên>` (chống trùng 30 phút theo khách, bỏ lượt môi giới tự mở và bot xem trước, như `/s/`).
- «Khách xem» = số khách khác nhau (khoá khách đã có: `funnel.visitor_key`).
- Nguồn lượt mở: cùng ba tín hiệu đã duyệt cho `/s/` (bot xem trước, trình duyệt trong ứng dụng, mã nguồn gắn vào link «Chia sẻ link»).
- Sự kiện hành vi: mở tab bản đồ, lọc/tìm, so sánh, lưu căn, chia sẻ trang.
- Gợi ý: cùng luật và ngưỡng đã duyệt (≥ 10 lượt, ≥ 5 mỗi nguồn); thêm luật «căn không ai mở 14 ngày» (ngưỡng 14 ngày là đề xuất, chưa duyệt).

Câu mới chờ Khanh duyệt nguyên văn: tiêu đề «Hiệu quả trang», «Hiệu quả trang cá nhân», «Xem báo cáo trang», 6 nhãn ô,
«Khách đến từ đâu», «Mở trực tiếp», «Căn được xem nhiều nhất», «Tất cả 22 căn», «Khách làm gì trên trang» + 5 nhãn hành vi,
«Lượt mở theo ngày», câu khoá Miễn phí, 3 câu gợi ý, câu chú thích cuối màn.

**Khanh DUYỆT mẫu báo cáo trang cá nhân 11/12** (m01–m10, mốc 14 ngày, câu chữ trong bảng trên). Thêm yêu cầu: «Những căn
không ai mở thì phải xem thử có đề xuất cải thiện được không».

### Nút chia sẻ trên trang `/m/` (Khanh Q2 11/12: thêm nút) — script `shoot_share.py`, ảnh s01–s09, **Khanh chọn A2 11/12** (s07/s08: nút chỉ icon, cao bằng «Liên hệ», cùng viền và bo góc)
| Ảnh | Nội dung |
|---|---|
| s01 / s02 | PA A: nút vuông chỉ có icon chia sẻ ngay cạnh «Liên hệ» (nhãn đọc màn hình «Chia sẻ trang») |
| s07 / s08 | PA A2 (sau khi Khanh chê «nút chia sẻ to»): nút vuông chỉ icon, cao đúng bằng «Liên hệ» (36 px đo trên ảnh), cùng bo góc |
| s09 | PA A3: chỉ icon, không viền, 32 px (vùng bấm phải nới tới 44 px bằng đệm trong code) |
| s03 | PA B: viên «Chia sẻ» trên dải bìa, cạnh nút ngôn ngữ |
| s04 / s05 | Bấm nút: trên điện thoại mở bảng chia sẻ của máy (Web Share, kiểm `navigator.share`); máy không có thì mở bảng này: «Chia sẻ trang của {tên}», link trang, 4 nút Zalo / Facebook / WhatsApp / Telegram, nút «Chép link» |
| s06 | Sau «Chép link»: «Đã chép link trang.» |
Ghi chú: chữ Z/f/W/T trong ảnh là chỗ giữ icon; code dùng icon thương hiệu có sẵn (`UI.ICON.zalo`, `whatsapp`...). Mỗi lượt
bấm nút / chọn kênh ghi sự kiện «Chia sẻ trang» (đặc tả mục 3) kèm kênh. Trang `/m/` có tiếng Anh: câu tiếng Anh dịch
sau khi duyệt câu Việt.

**Khanh DUYỆT nguyên văn 11/12:** «Chia sẻ trang» (nhãn) · «Chia sẻ» (PA B) · «Chia sẻ trang của {tên}» · «Chép link» ·
«Đã chép link trang.»

### Câu Q7 còn thiếu — ảnh m14–m16, **Khanh DUYỆT nguyên văn 11/12**
| Chỗ | Câu |
|---|---|
| Lý do 4 (m14) | «Còn thiếu **{trường}, {trường}**» · «Điền đủ để khách so được căn này với căn khác.» · «Sửa thông tin ›» · dòng m11: «Thiếu {trường}, {trường}» |
| Lý do 5a lâu chưa xác nhận | «Lần cuối xác nhận còn trống **{N} ngày trước**» · «Xác nhận lại để khách biết căn vẫn còn.» · «Xác nhận còn trống ›» · dòng m11: «Xác nhận còn trống {N} ngày trước» |
| Lý do 5b căn ẩn | «Căn đang **ẩn** khỏi trang cá nhân» · «Khách mở trang của bạn không thấy căn này.» · «Hiện lại trên trang ›» · dòng m11: «Đang ẩn khỏi trang» |
| Lý do 6 thẻ hiện mà không ai bấm | «Thẻ căn hiện **{N} lần** trên trang nhưng chưa ai bấm» · «Thử đổi ảnh bìa hoặc ghi giá rõ hơn.» · «Đổi ảnh bìa ›» · dòng m11: «Hiện {N} lần, chưa ai bấm» |
| Dòng căn không ai mở (Q13) | «Chưa ai xem {N} ngày» — N tính từ lúc đăng, tối đa 14 |
| Trang chưa có lượt mở (m15) | «Trang chưa có lượt mở nào» · «Chia sẻ link trang lên Zalo, Facebook để khách tìm tới. Số liệu hiện ở đây khi có khách mở trang.» · «Chép link trang ›» |
| Ghi chú dữ liệu cũ (m15) | «Số liệu nguồn và lượt mở trang có từ {ngày}. Trước ngày đó chỉ có lượt xem từng căn.» |
| Lọc Chưa ai xem rỗng (m16) | «Căn nào cũng có khách xem» · «Mọi căn đang hiện trên trang đều đã có ít nhất một lượt xem.» |
| Gợi ý P1 nguồn khác Zalo/Facebook | «Khách từ **{Nguồn}** liên hệ nhiều nhất: {X} trên {N} lượt mở trang. Chia sẻ trang qua {Nguồn} nhiều hơn.» |
| Tên khoá gói (Quản trị) | «Báo cáo hiệu quả căn và trang» |
**Khanh quyết 11/12:** căn đăng chưa đủ 1 ngày không xét «chưa ai xem»; từ ngày thứ 2 hiện «Chưa ai xem 1 ngày».

### Căn không ai mở: gợi ý cải thiện (m11–m13, **Khanh DUYỆT 11/12**)
- m11: màn Hiệu quả từng căn, lọc «Chưa ai xem»: mỗi căn một dòng lý do (màu chính, có icon).
- m12 / m13: báo cáo của căn đó: 6 ô số 0 + mục **Vì sao chưa ai xem?** tối đa 3 gợi ý, mỗi gợi ý một lối sửa
  («Sửa giá ›», «Thêm ảnh ›», «Gửi 3 khách ›») mở đúng màn sửa / màn gửi.

Luật (thứ tự ưu tiên, lấy tối đa 3; số nào đã có trong code ghi rõ):
1. Giá cao hơn giá giữa thị trường ≥ 10% khi có ≥ 5 căn tương tự (cùng quận, số phòng, loại) — **đã có**:
   `db/funnel.py` `_hint` + `geo.market.get_market_insight` (`PRICE_OVER_PCT = 10`, `PRICE_MIN_COMPARABLES = 5`).
2. Ít hơn 5 ảnh — **đã có**: `FEW_PHOTOS = 5` cùng chỗ.
3. Thiếu trường thông tin (diện tích, nội thất, ngày trống...) — có dữ liệu (`guessed_fields`, `db/secretary.missing_fields`),
   chưa nối vào gợi ý.
4. Chưa gửi khách nào mà có khách hợp — có dữ liệu (màn «Khách hợp với căn» `/listings/:id/clients`, bảng gửi), chưa nối.
5. Căn đang ẩn khỏi trang cá nhân hoặc lâu chưa xác nhận còn trống — có dữ liệu (căn ẩn, nhãn tuổi xác nhận 11/12),
   chưa nối.
- **Thiếu bằng chứng:** chưa đo được căn ít ảnh / giá cao có thật sự ít được mở hơn không. Câu gợi ý vì vậy không khẳng
  định nhân quả (đã bỏ câu «căn có từ 5 ảnh được mở nhiều hơn»). Đo được sau khi có dữ liệu mở từng căn: so tỉ lệ mở
  của căn < 5 ảnh với căn ≥ 5 ảnh.
- **Chưa ghi:** trên `/m/` không biết khách có *thấy* thẻ căn trong danh sách mà không bấm, hay căn nằm quá xa không ai
  cuộn tới. Đề xuất ghi thêm lượt hiện thẻ căn (thẻ vào màn hình ≥ 1 giây) để tách «không ai thấy» khỏi «thấy mà không
  bấm» (lý do thứ hai mới gợi ý đổi ảnh bìa / giá).

**Khanh quyết 11/12 (lượt 6):**
- Liên hệ theo kênh = biểu đồ vành (donut) + chú thích mỗi kênh một dòng (tên + số), giữa vành ghi tổng lượt.
  Màu: Zalo `--brand-zalo`, Telegram `--brand-tg`, WhatsApp `--brand-wa`, Gọi `--b-primary`. Bộ kiểm màu (dataviz
  validate_palette, mọi cặp): sáng — mù màu ĐẠT (ΔE thấp nhất 14,2), mắt thường ĐẠT (16,1), tương phản Telegram 2,89 và
  WhatsApp 1,9 dưới 3:1 nên bắt buộc chú thích có chữ + số (đã có); tối — Zalo/Gọi/WhatsApp ΔE 8,0 (sát ngưỡng, được vì
  có chú thích), WhatsApp sáng hơn dải một chút. **Lưu ý cho đặc tả:** Gọi không được dùng `--b-primary`, vì ở bộ màu
  `clm` màu chính gần đen (độ đậm màu 0,002, trượt kiểm); cần một token cố định riêng cho Gọi trong `tokens.css`.
- Bản Miễn phí hiện số 3 ô (Đã gửi, Lượt xem, Liên hệ), che 3 ô (Lịch xem, Chốt thuê, TrueNest) + liên hệ theo kênh,
  nguồn lượt xem, gợi ý, từng khách.
- Link không gắn khách (Sao chép link, @bot): không cộng vào số khách, nhưng vẫn ghi đủ lượt xem, nguồn, liên hệ theo kênh,
  lịch xem.
- Danh sách từng khách hiện đủ khách, kể cả khách TrueNest giới thiệu (thay luật phễu H7 8.1 cho màn này).
- Link nhiều căn: không ghi chú «tính cho mọi căn». Khách mở căn nào thì tính căn đó: thêm sự kiện mở từng căn trong
  trang `/s/` nhiều căn (hiện chỉ ghi lượt mở cả link).
- Khoảng mặc định 30 ngày.
- Khanh hỏi thêm: làm báo cáo tương tự cho cả trang cá nhân `/m/` — xem mục dưới.

### Trang cá nhân `/m/`: đang ghi gì (đọc code 11/12)
- Đã ghi: mở chi tiết một căn trên `/m/` (`funnel_opens` nguồn `m`, có mã căn; `broker_page_views` theo ngày theo căn);
  bấm liên hệ và đặt lịch trên căn đó (đi qua mã chia sẻ riêng của căn, có mã căn).
- Chưa ghi: lượt mở chính trang danh sách `/m/<tên>` (chưa có bộ đếm nào), nguồn (Facebook / Zalo...), khách xem tab
  bản đồ, lọc, so sánh, lưu căn.

**Khanh chọn phương án A 11/12:** bảng tóm tắt là lưới 3 cột × 2 hàng, mỗi ô icon màu + nhãn + số (cao 156 px), không
dòng phụ, không biểu đồ; ô thứ sáu ghi «TrueNest». Áp cho thẻ trong chi tiết căn (ảnh 01/02), bản Miễn phí (03/04: chỉ ô
Đã gửi hiện số, 5 ô kia mờ số) và đầu màn chi tiết (06/09). Các dòng phụ của lượt 4 («6/8 khách đã xem»...) bỏ khỏi ô.

Lượt 5 (Khanh 11/12: «Dashboard to quá, làm gọn lại, cho options»). Chiều cao bảng tóm tắt đo trên ảnh 390 px
(bản lượt 4, 6 ô Dashboard 2 cột: ≈ 460 px):

| Ảnh | Phương án | Cao |
|---|---|---|
| 11 / 15 | A: lưới 3 cột, ô nhỏ: icon màu + nhãn + số; bỏ dòng phụ và biểu đồ | 156 px |
| 12 / 16 | B: 2 cột, ô ngang thấp: icon màu trái, nhãn + dòng phụ giữa, số phải | 172 px |
| 13 | C: một ô lớn «Lượt xem» có biểu đồ nhỏ + hàng 5 số nhỏ bên dưới | 151 px |
| 14 | D: một hàng 5 số + dòng «3/8 khách từ TrueNest» | 99 px |

Lượt 4 (Khanh 11/12): bảng tóm tắt dựng theo kiểu ô số Dashboard (dùng đúng ô `v3-tile` của Dashboard, 2 cột, có
biểu đồ nhỏ); liên hệ theo kênh tách thành mục riêng trên màn chi tiết, mỗi kênh một dòng.
**Khanh đã duyệt 11/12:** làm cả ba tín hiệu nguồn lượt xem; ngưỡng gợi ý ≥ 10 lượt xem mỗi căn, ≥ 5 lượt xem mỗi nguồn,
«chưa xem sau 3 ngày».

| Ảnh | Nội dung |
|---|---|
| 01 / 02 | Chi tiết căn, Premium: 6 ô số (Đã gửi · Lượt xem · Liên hệ · Lịch xem · Chốt thuê · Từ TrueNest) + gợi ý đầu tiên + «Xem chi tiết ›» |
| 03 / 04 | Miễn phí: ô Đã gửi hiện số, 5 ô kia mờ số và dòng phụ ghi «Premium»; khối khoá + «Xem gói Premium» |
| 05 | Căn chưa gửi khách nào |
| 06 / 09 | Màn chi tiết, đầu: chọn 7 ngày / 30 ngày / Tất cả + 6 ô số |
| 07 / 10 | Màn chi tiết: Liên hệ theo kênh (Zalo, Gọi, Telegram, WhatsApp, mỗi kênh một dòng có thanh) + Gợi ý cho bạn + Nguồn lượt xem |
| 08 | Màn chi tiết cuối: lượt xem theo ngày + từng khách |

Bề ngang: lượt 1 thẻ rộng 326 px trong khi các nhóm khác 358 px, vì khung trang đã chừa lề 16 px và thẻ tự thêm lề
16 px nữa. Đã sửa, đo lại: thẻ 16 + 358 px, khớp nhóm dòng. Thẻ «Hoạt động» đang chạy trong app cũng bị đúng lỗi này
(đo: 326 px).

Ảnh 06–08 có thanh «TrueNest / Trang trước» vì chụp ngoài Telegram; trong Telegram không có thanh này.
Màn chi tiết là màn mới: khi code phải có đủ bốn trạng thái (đang tải, rỗng, lỗi mạng, hết phiên).
Số chạm: trang chính → Quản lý căn → căn = 2 chạm thấy thẻ tóm tắt; màn chi tiết là chạm thứ 3 (xem thêm, không phải hành động).

## Số nào đã có, số nào phải thêm (đã đọc code)

| Số | Hiện trạng | Phải làm |
|---|---|---|
| Khách đã được gửi căn | Hàm hoạt động của căn đếm số LINK chứa căn, không đếm khách. Link không gắn khách («Sao chép link», @bot) không có khách | Đếm khách khác nhau trên các link đã gửi chứa căn; link không gắn khách tính riêng (cần quyết, câu hỏi 3) |
| Khách mở link | Bộ đếm phễu đã loại môi giới tự mở và bot xem trước link, nhưng chỉ gắn với căn khi link có MỘT căn. Link nhiều căn chỉ biết «link được mở», không biết căn nào được xem | Đếm khách mở link có chứa căn. Muốn đúng từng căn trong link nhiều căn phải thêm sự kiện «mở căn» trên trang khách (việc mới) |
| Bấm liên hệ theo kênh | Mỗi lượt bấm đã lưu kênh + căn đang mở (từ 07/12). Dashboard chỉ cộng theo kênh, chưa cộng theo căn | Chỉ cần thêm phép cộng theo căn. Lượt bấm trước 07/12 không có căn |
| Lịch xem | Có: lịch không huỷ có căn này | Giữ |
| Deal | Bảng deal có cột căn; chưa có số nào hiện theo căn | Thêm phép đếm |
| Khách do TrueNest giới thiệu | Khách đến từ bot khách thuê có đánh dấu nguồn riêng; bot khách thuê còn ghi riêng lượt khách bấm xem từng căn | Chưa có ở đâu; mẫu hiện dòng «3/8 khách do TrueNest giới thiệu» (câu hỏi 4) |

Phát hiện phụ: dòng «N lượt xem trang» đang hiện ở chi tiết căn lấy từ bộ đếm cũ, tăng MỖI lần trang được mở,
kể cả môi giới tự mở và bot Telegram/Zalo tạo ảnh xem trước link, và cộng lượt mở của link nhiều căn cho mọi căn
trong link. Số này đang cao hơn thực tế. Báo cáo mới nên thay hẳn dòng đó.

Chưa kiểm: số liệu thật trên staging (bao nhiêu link nhiều căn so với một căn, bao nhiêu lượt bấm có căn).
DB Windows chỉ có 12 link (10 một căn, 2 nhiều căn), 0 lượt mở, 0 lượt bấm, 0 deal — quá ít để kết luận.

## Nguồn lượt xem: đo được gì (đã đọc code)

Hôm nay trang khách `/s/` KHÔNG ghi nguồn nào. Trang kho `/kho` đã có bộ phân loại nguồn (Facebook / Zalo / Google /
trực tiếp) dựa trên thẻ `utm_source` và trang giới thiệu (Referer), dùng lại được.
Biết sẵn: link được TẠO bằng đường nào (gửi khách qua Telegram, @bot trong Telegram, «Sao chép link», trang cá nhân).
«Sao chép link» thì không biết môi giới dán vào đâu.

Ba tín hiệu phải thêm, xếp theo độ tin:
1. **Bot xem trước link.** Khi link được dán vào Zalo, Facebook, WhatsApp, Telegram, máy chủ của ứng dụng đó tải trang
   để vẽ ảnh xem trước. Hôm nay các lượt này bị loại khỏi lượt xem (đúng) và không ghi lại. Ghi lại thì biết link đã
   được dán vào ứng dụng nào, kể cả link chép tay. Đây là lượt dán, không phải lượt xem.
2. **Trình duyệt trong ứng dụng.** Facebook, Messenger, Instagram, Zalo mở link trong trình duyệt riêng, có dấu trong
   chuỗi nhận diện trình duyệt; Facebook còn gửi trang giới thiệu l.facebook.com. WhatsApp và Telegram thường mở
   trình duyệt của máy, không có dấu → rơi vào «Không rõ», trừ khi link đã mang nguồn từ lúc tạo (ý 3).
3. **Gắn nguồn vào link lúc tạo.** Link gửi qua Telegram, @bot, trang cá nhân, bài đăng Facebook do app tạo đều biết
   đích nên gắn nguồn được, không thêm chạm nào cho môi giới.

Chưa kiểm (mục C, phải thử máy thật): chuỗi nhận diện của trình duyệt Zalo và bot xem trước của Zalo; WhatsApp và
Telegram trên iOS/Android mở link ra sao. Ước lượng phần «Không rõ»: chưa có số, phải đo sau khi bật ghi nguồn.

## Tư vấn cho môi giới: luật cố định, không dùng AI

Tối đa 3 gợi ý, chỉ hiện khi đủ số (đề xuất: căn có ≥ 10 lượt xem trong khoảng đang chọn, nguồn có ≥ 5 lượt xem;
ngưỡng chốt trước khi đo, không chỉnh theo kết quả). Thứ tự:
1. Khách chưa xem link sau 3 ngày → «N khách chưa xem link sau 3 ngày. Nhắc lại họ.» (đo được ngay hôm nay)
2. Nguồn có ≥ 5 lượt xem mà 0 liên hệ → «{Nguồn} mang N lượt xem nhưng chưa ai liên hệ. …» + lý do theo luật «xem
   nhiều, chưa ai đặt lịch» đang có (giá cao hơn thị trường > ít ảnh > ghi rõ giá trong bài).
3. Nguồn có tỉ lệ liên hệ / lượt xem cao nhất → «Khách xem qua {Nguồn} liên hệ nhiều nhất: X trên N lượt xem. Gửi
   căn này cho khách qua {Nguồn} trước.»
Gợi ý 2 và 3 cần tín hiệu nguồn ở trên; chưa có nguồn thì chỉ hiện gợi ý 1 và gợi ý giá/ảnh đã có.

## Câu chữ chờ duyệt nguyên văn

| Chỗ | Câu |
|---|---|
| Tiêu đề mục / màn | Hiệu quả của căn |
| Chọn khoảng | 7 ngày · 30 ngày · Tất cả |
| Dòng 1 | Đã gửi tới — N khách |
| Dòng 2 | Lượt xem — N lượt; dòng phụ: X/N khách đã xem |
| Dòng 3 | Liên hệ bạn — N lượt; dòng phụ: K khách; dòng kênh: Gọi N · Telegram N · Zalo N · WhatsApp N |
| Kênh | Gọi · Telegram · Zalo · WhatsApp |
| Dòng 4 | Lịch xem — N |
| Dòng 5 | Chốt thuê — N deal |
| Ô TrueNest | X/N khách do TrueNest giới thiệu qua bot khách thuê |
| Ghi chú dưới thẻ | Link gửi nhiều căn: lượt xem link được tính cho mọi căn trong link. Nguồn «Không rõ»: khách mở link mà không biết từ ứng dụng nào. |
| Rỗng | Chưa gửi căn này cho khách nào / Gửi căn cho khách hợp để xem ai mở link, ai liên hệ bạn. |
| Miễn phí (khoá) | Xem bao nhiêu khách mở link, bấm gọi, Telegram, Zalo, WhatsApp, đặt lịch xem và chốt thuê từ căn này. |
| Nút | Xem gói Premium (câu đã có sẵn trong app) |
| Ô số | Đã gửi «8» khách, 2 chưa xem · Lượt xem «32» 6/8 khách đã xem · Liên hệ «5» từ 4 khách · Lịch xem «2» 1 buổi sắp tới · Chốt thuê «1» deal · Từ TrueNest «3» trên 8 khách đã gửi; góc phải «30 ngày qua»; chân «Xem chi tiết» |
| Liên hệ theo kênh | tiêu đề + «5 lượt · 4 khách»; dòng: Zalo · Gọi · Telegram · WhatsApp, xếp nhiều xuống ít |
| Màn chi tiết | Lượt xem theo ngày; ô số: lượt xem · khách xem · lượt liên hệ |
| Màn chi tiết: từng khách | Từng khách (N); dòng «Gửi 02/12 · xem 3 lần · Telegram»; nhãn Chưa xem / Đã xem / Đã liên hệ / Xem 14/12 / Đã chốt; khách TrueNest giới thiệu: logo TrueNest 16 px cạnh tên, không ghi chữ (Khanh 11/12) |
| Mục mới | Gợi ý cho bạn · Nguồn lượt xem · Lượt xem theo ngày |
| Nguồn | Zalo · Facebook · Telegram · WhatsApp · Trang cá nhân · Không rõ; dòng: «14 xem · 3 liên hệ», «9 xem · chưa liên hệ» |
| Gợi ý | ba câu ở mục «Tư vấn cho môi giới» trên |

## Câu hỏi cho Khanh

1. Môi giới Miễn phí: giữ số «Đã gửi» (hôm nay họ đang thấy «Đã gửi N lần») + khoá 4 số còn lại, hay khoá cả thẻ?
2. Link không gắn khách (Sao chép link, @bot): đề xuất không tính vào số khách, chỉ cộng lượt mở và lượt bấm.
3. Ô «X/N khách do TrueNest giới thiệu» và huy hiệu TrueNest trong danh sách: luật phễu 08/12 (mục 8.1) chỉ cho hiện
   dòng từng khách với khách của chính môi giới, không hiện khách từ bot khách thuê. Hiện khách TrueNest trong danh
   sách thì phải đổi luật đó; giữ luật thì khách TrueNest chỉ góp vào số đếm.
4. Link nhiều căn: chấp nhận ghi chú «tính cho mọi căn trong link», hay làm thêm sự kiện mở từng căn trên trang khách?
5. Khoảng mặc định 30 ngày?
6. Thẻ đứng đúng chỗ mục «Hoạt động» cũ (dưới nhóm Khách phù hợp / Sửa / Bài đăng / Sao chép link). Đưa lên cao hơn không?
7. (Đã duyệt 11/12) Làm cả ba tín hiệu nguồn; ngưỡng gợi ý như đề xuất.
