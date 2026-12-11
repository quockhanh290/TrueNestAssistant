# Bản tin thị trường (gói Premium): mẫu + câu NHÁP — 10/12/2026

**Đây là bản nháp, chưa có câu nào được Khanh duyệt.** Câu tới môi giới phải được duyệt nguyên văn trước khi code.
Chưa code tính năng. Ảnh 390×844 đánh số 01–15 nằm cùng thư mục.

## 1. Số trên ảnh lấy từ đâu

- **Phần thị trường (ảnh 01–07, 10, 15): số thật**, tính bằng `data.py` từ bản chép Radar 28/11
  (`D:\TrueNest\radar-backup-2026-11-28`, mở chỉ đọc), chỉ dữ liệu từ lượt chạy đầu của Radar
  (30/10/2026 16:49 giờ VN). Ngày mẫu = 28/11 (ngày đủ cuối cùng của bản chép), tuần mẫu = 22–28/11 so với 15–21/11.
  `build.py` dựng HTML từ `data.json` và assert các số chính, nên ảnh không lệch số đo.
- **Phần «Của bạn» (ảnh 08, 09 và khối 👤 trong ảnh 05): SỐ MINH HOẠ**, ảnh có dải ghi rõ. Chưa nối dữ liệu môi giới.
- Tin bot ngày (ảnh 01) gắn vào bản tin sáng H7 đã có (khối 📌 và 👀 là câu H7 đã duyệt, số H7 minh hoạ).

Chạy lại: `PYTHONIOENCODING=utf-8 python ui/market-bulletin-2026-12-10/data.py --radar D:/TrueNest/radar-backup-2026-11-28`
rồi `PYTHONIOENCODING=utf-8 python ui/market-bulletin-2026-12-10/build.py` (từ gốc repo, ~1 phút).

## 2. Ảnh

| # | Màn | Ghi chú |
|---|---|---|
| 01 | Tin bot sáng, thêm khối «📊 Thị trường hôm qua» | gộp vào bản tin H7, không thêm tin riêng |
| 02 / 03 / 04 | Mini app, tab «Hôm qua»: khung đầu / cuộn hết / tối | câu kết luận + 2 ô số + giá chào theo số phòng (khung đầu) |
| 05 | Tin bot Thứ Hai: bản tuần | thay cho khối thị trường ngày của sáng Thứ Hai |
| 06 / 07 / 15 | Tab «Tuần»: khung đầu / cuộn hết / tối | khách hỏi gì; ngân sách khách so với giá chào; khu |
| 08 / 09 | Tab «Của bạn»: khung đầu / cuộn hết | số minh hoạ |
| 10 | Gói Miễn phí: thấy câu kết luận, phần còn lại khoá | |
| 11–14 | Bốn trạng thái: đang tải / số hôm qua chưa về / lỗi mạng / hết phiên | |

Đường dẫn đề xuất `/v3/market`, startapp `market` (nút «Xem thị trường» trong tin bot = 1 chạm).
Từ trang chính: Trang chính › Dashboard › dòng «Thị trường» = 2 chạm. Không thêm dòng mới ở trang chính.

## 3. Câu nháp tới môi giới (chờ duyệt nguyên văn)

Số trong ngoặc nhọn đọc từ dữ liệu; số trong ví dụ là số thật ngày 28/11 hoặc tuần 22–28/11.

### Tin bot ngày (gắn cuối bản tin sáng)
- **mk.day.title** — «📊 Thị trường hôm qua ({dd/mm})»
- **mk.day.supply** — «• {2.075} tin cho thuê mới, {ít hơn|nhiều hơn} trung bình 7 ngày {7}%»
- **mk.day.demand** — «• {55} khách đăng tìm nhà»
- **mk.day.price** — «• Căn hộ {2 phòng ngủ} chào giá {20} triệu (30 ngày qua: {18} triệu)» — chỉ hiện khi đổi ≥ 5% và đủ 30 tin; không thì bỏ dòng.
- **mk.btn.open** — nút «Xem thị trường»

### Tin bot tuần (sáng Thứ Hai)
- **mk.week.title** — «📈 Bản tin thị trường tuần {22–28/11}»
- **mk.week.demand** — «• {411} khách đăng tìm nhà (tuần trước {397}), {59}% viết tiếng nước ngoài»
- **mk.week.top** — «• Khách nhắc nhiều nhất: {thời hạn thuê 57%, ngày vào ở 36%, xin ảnh kèm giá 28%}»
- **mk.week.gap** — «• Chỉ {8}% tin cho thuê ghi thời hạn thuê»
- **mk.week.budget** — «• Khách tìm {2 phòng ngủ} chịu trả {16} triệu; căn hộ {2 phòng ngủ} chào {20} triệu»
- **mk.week.mine.title** — «👤 Của bạn»
- **mk.week.mine.match** — «• {23} khách tìm đúng loại căn bạn có»
- **mk.week.mine.missing** — «• {5} căn chưa ghi {wifi}, {9} căn chưa ghi {giá đã gồm điện nước}»
- **mk.btn.week** — nút «Xem bản tin tuần»; **mk.btn.fill** — nút «Bổ sung căn thiếu»

### Mini app
- **mk.title** «Thị trường cho thuê» · **mk.sub** «Đà Nẵng · số từ các nhóm Facebook TrueNest theo dõi»
- **mk.tab** «Hôm qua» / «Tuần» / «Của bạn»
- **mk.day.lead** «Hôm qua tin cho thuê mới {ít hơn} trung bình 7 ngày {7}%; căn hộ {2 phòng ngủ} chào giá {20} triệu, cao hơn trung vị 30 ngày qua ({18} triệu).»
- **mk.day.stamp** «{Thứ Bảy 28/11} · cập nhật 07:00 sáng nay»
- **mk.tile.supply** «Tin cho thuê mới» · **mk.tile.demand** «Khách tìm nhà» · **mk.tile.avg7** «Trung bình 7 ngày: {n}»
- **mk.sec.price** «Giá chào thuê căn hộ (trung vị)», cột «Hôm qua» / «30 ngày», đuôi «{n} tin», «ít tin» (< 30 tin)
- **mk.sec.district** «Tin mới theo quận»
- **mk.sec.fields** «Tin hôm qua có ghi» + **mk.fields.lead** «Khách hỏi thời hạn thuê nhiều nhất ({57}%), nhưng chỉ {8,5}% tin ghi.» Dòng: «Có giá», «Ngày trống», «Bếp», «Thời hạn thuê», «Wifi», «Giá đã gồm gì»
- **mk.day.foot** «Đếm tin đăng trong 19 nhóm Facebook cho thuê Đà Nẵng, đã bỏ tin trùng. Giá là giá chào trên tin, không phải giá chốt. Căn hộ gồm cả studio.»
- **mk.week.lead** «Tuần {22–28/11} có {411} khách đăng tìm nhà, {59}% viết tiếng nước ngoài. {Khách nhắc tới cọc nhiều hơn tuần trước, nhắc tới bếp ít hơn.}» — câu sau tự ghép từ các chủ đề đổi vượt ngưỡng nhiễu; không có thì bỏ.
- **mk.week.stamp** «Bản tuần · gửi sáng Thứ Hai {30/11}»
- **mk.tile.prevweek** «Tuần trước: {n}»
- **mk.sec.topics** «Khách nhắc gì nhiều nhất» + «Mỗi khách nêu trung bình {4,1} yêu cầu ngoài giá, số phòng và khu.»
- **mk.chip.delta** «▲/▼ {4,5} điểm so với tuần trước»
- **mk.week.foot1** «% trên số bài khách đăng tìm nhà trong tuần. Chỉ ghi «so với tuần trước» khi chênh đủ lớn để không phải do ngẫu nhiên.»
- **mk.sec.budget** «Khách chịu trả so với giá chào» + «Khách tìm căn {2 phòng ngủ} chịu trả trung vị {16} triệu; căn hộ {2 phòng ngủ} đang chào {20} triệu.» Cột «Khách» / «Giá chào», đuôi «{n} khách», «ít»
- **mk.sec.gap** «Khách hỏi, tin đăng có ghi không», chú giải «Khách nhắc» / «Tin đăng có ghi». Dòng «Thời hạn thuê», «Giá điện nước», «Wifi», «Cho nuôi thú cưng»
- **mk.sec.area** «Khu khách tìm và khu có tin» + «{41}% khách có nêu khu; nhiều khách nêu hơn một khu.», chú giải «Khách nêu khu này» / «Phần tin đăng»
- **mk.week.foot2** «Giá chào: căn hộ và studio trên tin cho thuê trong tuần. Khách: ngân sách ghi trong bài, mọi loại nhà.»
- **mk.mine.lead** «Tuần này {23} khách tìm đúng loại căn bạn đang có. {1} căn chào cao hơn thị trường, {5} căn chưa ghi {wifi}.» · **mk.mine.private** «Chỉ bạn thấy phần này»
- **mk.tile.match** «Khách hợp căn» / «Theo khu, số phòng, ngân sách» · **mk.tile.mine** «Căn đang đăng» / «{3} căn có khách hỏi tuần này»
- **mk.sec.myprice** «Căn của bạn so với giá chào»; nhãn «Cao hơn giá chào {10}%» / «Ngang giá chào» / «Thấp hơn giá chào {17}%»; đuôi «giá của bạn»
- **mk.sec.missing** «Khách hay hỏi, căn chưa ghi»; dòng «{17}% khách nhắc tới», đuôi «căn chưa ghi»
- **mk.sec.want** «Khách tuần này tìm loại căn bạn có»; dòng «Bạn có {2} căn loại này», đuôi «khách»
- **mk.mine.foot** «Chỉ đếm số khách đăng tìm nhà trong nhóm Facebook, không có tên hay số điện thoại. Chạm một dòng câu hỏi để mở danh sách căn cần bổ sung.»
- **mk.free.title** «Bản tin thị trường đầy đủ có trong gói Premium» · **mk.free.body** «Gói Miễn phí xem được câu tóm tắt mỗi ngày. Premium xem đủ giá, khu, khách hỏi gì và phần riêng cho căn của bạn.» · nút «Xem gói Premium»
- **mk.st.empty** «Số hôm qua chưa về» / «Bản tin ngày thường có lúc 07:00. Bạn xem bản tuần trong lúc chờ.» / nút «Xem bản tuần»
- **mk.st.net** «Không tải được bản tin» / «Kiểm tra kết nối mạng rồi thử lại.» / nút «Thử lại»
- **mk.st.401** «Phiên đã hết hạn» / «Đóng mini app rồi mở lại từ bot để tiếp tục.»
- Bản tiếng Anh: chưa viết (làm sau khi duyệt bản Việt, theo luồng dịch app môi giới).

## 4. Luật của mẫu (đề xuất, chờ duyệt)
1. **Ngày chỉ đăng số dày**: số tin (~2.000/ngày) và giá chào; số khách/ngày (~55) chỉ là ô đếm, không tách chủ đề theo ngày.
2. **Tuần mới nói khách hỏi gì**: ~400 bài/tuần. Mũi tên «so với tuần trước» chỉ hiện khi kiểm hai tỉ lệ được |z| ≥ 2.
   Tuần mẫu: 20 chủ đề, chỉ **bếp (−7,5 điểm)** và **cọc (+4,5 điểm)** vượt ngưỡng; điều hoà −4,4 điểm và yên tĩnh −3,9 điểm không vượt, nên không có mũi tên.
3. Giá theo số phòng: ô < 30 tin/khách ghi «ít», không gắn mũi tên. Giá ngày chỉ gắn mũi tên khi đổi ≥ 5%.
4. Phần «Của bạn» chỉ có số đếm, không tên, không số điện thoại khách (theo luật H7 07/12 và Radar A).
5. Gói Miễn phí: thấy câu kết luận ngày; còn lại khoá.

## 5. Phát hiện khi đo (ba nhãn)
- **[đã xác minh]** Phía cung có **2.075 tin mới ngày 28/11; 1.728–2.787 tin/ngày trong 15–28/11** (Radar `supply.db`, đã bỏ trùng). Bàn giao ghi «~900 tin FB/ngày»: số đo cao gấp ~2,3 lần. Chưa rõ con số 900 lấy từ đâu.
- **[đã xác minh]** Phía cầu: 55 bài ngày 28/11, 44–74 bài/ngày từ 16/11; tuần 22–28/11: 411 bài, tuần trước 397.
- **[đã xác minh]** Khoảng cách giá tuần 22–28/11: khách 2 phòng ngủ chịu trả trung vị 16 triệu (41 bài), căn hộ 2 phòng ngủ chào 20 triệu (1.314 tin). Hai phía không cùng loại nhà (khách: mọi loại; tin: chỉ căn hộ + studio).
- **[đã xác minh]** Chỉ 7,9% tin tuần ghi thời hạn thuê (trường `contract_term` của Radar), trong khi 57% khách nhắc.
- **[thiếu bằng chứng]** «Tin mới» có tính cả **một căn đăng lại nhiều ngày** hay không: Radar bỏ trùng theo nội dung, chưa ai đo bao nhiêu tin là đăng lại căn cũ. Nếu nhiều, «tin mới» là số bài đăng, không phải số căn.
- **[thiếu bằng chứng]** Supply không có Hội An (Radar chỉ theo nhóm Đà Nẵng), nên mẫu bỏ Hội An khỏi bảng khu.
- **[chưa kiểm]** Đường lấy số Radar hằng ngày: mẫu dùng bản chép tay 28/11. Cần đường đọc định kỳ (bảng tổng hợp do Radar xuất hoặc đọc chỉ-đọc trên VPS) trước khi code.
- **[chưa kiểm]** Cách tính «khách hợp căn của bạn» (khớp khu + số phòng + ngân sách giữa bài cầu Radar và căn của môi giới): chưa đo tỉ lệ khớp đúng.
- **[chưa kiểm]** 30–31/10 ít bài (15 và 28): có thể Radar thu thiếu.

## 6. Câu hỏi cần Khanh quyết
1. Bố cục 3 tab Hôm qua / Tuần / Của bạn trong một màn `/v3/market`, vào từ Dashboard và nút tin bot: duyệt hay sửa?
2. Bản ngày gộp vào tin sáng H7 (không thêm tin) và bản tuần thay khối ngày của sáng Thứ Hai: duyệt?
3. Gói Miễn phí thấy câu kết luận ngày: được không, hay khoá cả câu?
4. Duyệt nguyên văn câu mục 3 (hoặc sửa từng mã câu).
