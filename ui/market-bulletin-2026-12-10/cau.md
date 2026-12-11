# Bản tin thị trường (gói Premium): mẫu + câu NHÁP — 10/12/2026 (bản 2: theo việc nên làm)

**Đây là bản nháp, chưa có câu nào được Khanh duyệt.** Câu tới môi giới phải được duyệt nguyên văn trước khi code.
Chưa code tính năng. Ảnh 390×844 đánh số 01–15 nằm cùng thư mục.

**Bản 2 (Khanh 10/12: «báo cáo phải là actionable insights, không chỉ số liệu»):** mỗi mục là một việc
môi giới làm được ngay trong app (sửa giá, bổ sung trường căn, gửi căn cho khách, bài đăng sẵn), kèm lý do bằng
số và nhãn độ chắc. Số liệu thô dời xuống tab «Số liệu». Không có việc nào thì không gửi khối thị trường.

## A. Bố cục bản 2

| # | Màn | Nội dung |
|---|---|---|
| 01 | Tin bot sáng | khối «📊 Thị trường hôm qua: N việc cho căn của bạn» gắn cuối bản tin H7; 0 việc thì không có khối |
| 02 / 03 / 04 | Tab «Nên làm» khung đầu / cuộn / tối | 5 thẻ: tiêu đề = việc, «vì sao» = số, chân thẻ = độ chắc + nút mở đúng màn |
| 05 | Tin bot Thứ Hai | 5 việc của tuần + 1 dòng thị trường |
| 06 / 07 / 15 | Tab «Thị trường» khung đầu / cuộn / tối | 5 phát hiện chung; phát hiện đã sinh thẻ việc có dòng «→ Việc số N» |
| 08 / 09 / 16 / 17 / 18 | Tab «Số liệu» (Khanh 10/12 chọn làm cả hai): Tra giá ở trên, «Số liệu tuần» ở dưới; 4 khung cuộn liên tiếp + khung đầu tối | Tra giá: chọn quận + số phòng → giá chào 30 ngày, khách chịu trả, % khách đủ ngân sách theo mức giá, so các quận. Số liệu tuần: khách, tin, giá chào, khách nhắc gì, ngân sách vs giá chào, khu |
| 10 | Gói Miễn phí | thấy việc số 1, còn lại khoá |
| 11–14 | Bốn trạng thái | |

Nút trong thẻ (bản đồ trang hiện có, ≤ 2 chạm): «Sửa giá» → form sửa căn; «Bổ sung» → danh sách căn thiếu trường đó;
«Chọn khách» → Căn hợp với khách (chế độ chọn để gửi); «Bài đăng sẵn» → `/tools/marketing`.

## B. Câu nháp bản 2 (chờ duyệt nguyên văn)

### Tin bot ngày
- **mk2.day.title** «📊 Thị trường hôm qua: {2} việc cho căn của bạn»
- **mk2.day.price** «• {3} khách mới tìm {2 phòng ngủ Sơn Trà}. Căn {2PN Võ Nguyên Giáp} {22} tr cao hơn ngân sách của {71}% khách loại này: xem lại giá»
- **mk2.day.repost** «• {3} khách mới tìm {studio Ngũ Hành Sơn}: đăng lại bài {Studio Nguyễn Văn Thoại} hôm nay»
- **mk2.btn.todo** nút «Xem việc nên làm»

### Tin bot tuần
- **mk2.week.title** «📈 Tuần {22–28/11}: {5} việc nên làm»
- mỗi dòng = tiêu đề ngắn của thẻ + số chính (ảnh 05)
- **mk2.week.market** «Thị trường: {57}% khách hỏi thời hạn thuê, chỉ {8}% tin ghi.»
- **mk2.btn.week** nút «Bản tin thị trường tuần»

### Thẻ «Nên làm» (mẫu 5 loại thẻ; số thị trường thật, tên căn minh hoạ)
1. **mk2.act.price** «Xem lại giá căn {tên} ({22} tr)» / «Chỉ {29}% khách tìm {2 phòng ngủ} ở {Sơn Trà} có ngân sách từ {22} tr. {62}% trong {284} tin cùng loại tuần này chào bằng hoặc thấp hơn. Tính mọi khu: ở {22} tr có {27}% khách {2 phòng ngủ} đủ ngân sách, hạ {20} tr là {39}%.» / nút «Sửa giá»
2. **mk2.act.threshold** «{Studio Nguyễn Văn Thoại}: {8} tr thay vì {8,5} tr mở thêm khách» / «{8} tr là mốc khách {studio} hay đặt: {49}% khách có ngân sách từ {8} tr, chỉ {41}% từ {8,5} tr. Giá chào trung vị của {594} tin {studio Ngũ Hành Sơn} tuần này là {8} tr.» / «Sửa giá»
3. **mk2.act.fields** «Ghi {wifi và độ yên tĩnh} cho {5} căn» / «Tuần này {242} khách viết tiếng nước ngoài: {26}% hỏi wifi, {22}% hỏi yên tĩnh. Chỉ {5,8}% tin trên thị trường ghi wifi, nên căn ghi rõ sẽ trả lời trước câu khách hay hỏi.» / «Bổ sung»
4. **mk2.act.send** «Gửi {Sông Hàn Residence 1PN} ({10} tr) cho khách của bạn» / «Căn rẻ hơn {62}% tin {1 phòng ngủ Hải Châu} tuần này (trung vị {11,2} tr). Khách tự tìm {1 phòng ngủ ở Hải Châu} ít ({4} bài tuần này), nên gửi cho khách bạn đang có thay vì chờ.» / «Chọn khách»
5. **mk2.act.post** «Ghi số tháng cọc ngay trong bài đăng» / «Khách nhắc tới cọc tăng từ {6,0}% lên {10,5}% tuần này, mức tăng vượt ngưỡng ngẫu nhiên.» / «Bài đăng sẵn»
- Chân thẻ độ chắc: «{52} khách có ngân sách, từ 11/10» · «{242} bài khách, tuần 22–28/11» · «chỉ {4} bài khách tuần này: ít số»
- **mk2.todo.lead** «{5} việc nên làm tuần này cho {12} căn của bạn.» · **mk2.todo.stamp** «Cập nhật 07:00 sáng nay · chỉ bạn thấy»

### Tab «Thị trường» (chỉ phát hiện chung; Khanh 10/12 chọn tách: việc làm chỉ ở tab «Nên làm»)
- **mk2.mk.lead** «Tuần {22–28/11}: {5} điều đáng biết về thị trường cho thuê Đà Nẵng.»
- **mk2.ins.lease** «Khách hỏi thời hạn thuê nhiều nhất, tin đăng hầu như không ghi» / «{57}% khách nhắc thời hạn thuê, chỉ {7,9}% tin ghi. Khách viết tiếng nước ngoài: {63}%.»
- **mk2.ins.gap** «Căn {2 phòng ngủ}: khách trả thấp hơn giá chào khoảng {4} tr» / «Khách tìm {2 phòng ngủ} chịu trả trung vị {16} tr; căn hộ {2 phòng ngủ} chào {20} tr. Chỉ {39}% khách {2 phòng ngủ} có ngân sách từ {20} tr.»
- **mk2.ins.area** «{Sơn Trà}: nhiều khách, ít tin» / «{63}% khách có nêu khu nhắc tới {Sơn Trà}, nhưng {Sơn Trà} chỉ chiếm {29}% tin đăng.»
- **mk2.ins.foreign** «Khách nước ngoài hỏi những thứ tin đăng ít ghi» / «{59}% bài khách viết tiếng nước ngoài. Trong đó {26}% hỏi wifi, {22}% hỏi yên tĩnh, {14}% hỏi chỗ làm việc; chỉ {5,8}% tin ghi wifi.»
- **mk2.ins.trend** «Khách hỏi về {cọc} nhiều hơn» / «Khách nhắc tới {cọc} tăng từ {6,0}% lên {10,5}% so với tuần trước, mức tăng vượt ngưỡng ngẫu nhiên.»
- **mk2.ins.link** «→ Việc số {N} cho căn của bạn» — chỉ hiện khi phát hiện đó đã sinh thẻ việc ở tab «Nên làm»; không lặp lời khuyên.
- **mk2.mk.foot** «Nguồn: bài khách tìm nhà và tin cho thuê trong 19 nhóm Facebook Đà Nẵng mà TrueNest theo dõi. Tỉ lệ khách tính trên bài khách đăng trong tuần.»
- **mk2.todo.foot** (chân tab «Nên làm», ảnh 03) «Gợi ý suy ra từ số khách hỏi và giá chào trên thị trường; chưa đo được căn làm theo có cho thuê nhanh hơn hay không.»
- **mk2.free** «{4} việc còn lại có trong gói Premium» / «Premium xem đủ việc nên làm cho từng căn, bản tin thị trường tuần và số liệu.»
- **mk2.st.empty** «Số hôm qua chưa về» / «Việc nên làm cập nhật lúc 07:00. Bạn xem bản tuần trong lúc chờ.»

### Cơ sở tin tìm thuê (Khanh 10/12: gộp Radar cũ, CHỈ tin tìm thuê)
- **[đã xác minh]** Ngân sách khách và «khách cùng loại» trên thẻ tính trên **1.759 tin tìm thuê**: 1.472 của hệ quét hiện tại (30/10–28/11)
  + 287 của hệ pulse cũ (11/10–18/10, bản chép `pulse_copy_20261018.db`). Pulse cũ: 693 bài loại «demand» đăng từ lần quét đầu 11/10 10:11
  (bỏ bài cuộn ngược) → 440 qua bộ lọc tìm thuê của TrueNest → 287 sau bỏ trùng chữ. Tin cho thuê của hệ cũ không dùng.
- **[thiếu bằng chứng]** 18/10–30/10 thiếu (không có trên máy này): cơ sở có lỗ 12 ngày.
- **[chưa kiểm]** Hai hệ dùng bộ phân loại «tìm thuê» khác nhau ở bước đầu; bước lọc sau (TrueNest) giống nhau. Chưa đo lệch.
- Số đổi so với bản trước (chỉ từ 30/10): 2PN từ 22 tr 28,9 → 27,2%; từ 20 tr 38,4 → 39,4%; studio từ 8 tr 50,8 → 49,1%, từ 8,5 tr 42,1 → 41,4%; 2PN Sơn Trà từ 22 tr 28,0 → 28,8% (50 → 52 khách). Kết luận các thẻ không đổi.
- Số tuần (22–28/11) và số ngày không đổi.

### Luật sinh thẻ (đề xuất)
1. Mỗi thẻ phải có: một việc làm được trong app + số lý do + nút + nhãn độ chắc. Thẻ không có việc thì không hiện.
2. Thẻ giá chỉ sinh khi ≥ 30 khách có ngân sách cùng loại (cơ sở: mọi tin tìm thuê từ khi Radar chạy); thẻ «mốc giá» chỉ khi lùi ≤ 0,5 tr mà khách đủ ngân sách tăng ≥ 5 điểm.
3. Thẻ «xu hướng» (cọc…) chỉ khi chênh so với tuần trước có |z| ≥ 2.
4. Dưới 10 bài khách: thẻ ghi «ít số»; không dựa vào đó để đề nghị sửa giá.
5. Không có việc nào: không gửi khối thị trường trong tin sáng.

### Tab «Số liệu» (Khanh 10/12: bản tin thị trường phải có số liệu; số theo ngày bị bỏ vì phần lớn là nhiễu)
- **[đã xác minh]** Lý do bỏ số ngày: «tin mới ít hơn trung bình 7 ngày 7%» ngày 28/11 (Thứ Bảy) chỉ là nhịp cuối tuần: Thứ Bảy 21/11 có 2.068 tin, 28/11 có 2.075. Câu đó đã bỏ khỏi mọi màn.
- **Phương án A «Tra giá»** (đề xuất): mk2.lk.dist «Quận», mk2.lk.bed «Số phòng ngủ», mk2.lk.supply «Giá chào căn hộ, 30 ngày» + «trung vị · {1.358} tin» + «Phần lớn tin: {15–25} tr», chú giải «Giá chào trung vị» / «Khách chịu trả trung vị»; mk2.lk.demand «Khách tìm loại căn này» + «khách chịu trả trung vị · {52} khách» + «Đặt giá này thì bao nhiêu % khách đủ ngân sách:»; mk2.lk.cmp «{2 phòng ngủ}: so các quận», cột «Giá chào» / «Phần lớn» / «Khách trả», ô «ít khách» (< 30 khách ghi ngân sách); mk2.lk.foot «Giá chào: căn hộ và studio trên tin cho thuê 30 ngày tới {28/11}, đã bỏ tin trùng. Khách trả: ngân sách ghi trong bài khách tìm nhà từ 11/10 (thiếu 18–30/10), chỉ hiện khi có từ 30 khách ghi ngân sách. «Phần lớn» = nửa giữa số tin.» Thẻ «Sửa giá» ở tab Nên làm có thể mở thẳng màn này đúng quận + số phòng của căn.
  Số mẫu (Sơn Trà, 2 phòng ngủ): giá chào trung vị 20 tr (1.358 tin, nửa giữa 15–25 tr); khách 16 tr (52 khách ghi ngân sách / 73 khách); đặt 14/16/18/20/22/25 tr thì 62/54/46/35/29/23% khách đủ ngân sách.
- **Khanh 10/12: làm cả A và B trong một tab** — A ở trên, tiêu đề mk2.wk.title «Số liệu tuần» + «Tuần {22–28/11} so với {15–21/11}» rồi tới B.
- **Biểu đồ giá: Khanh chọn kiểu A «thước giá» (10/12 tối, sau khi chê bản hai phía và thấy 3 kiểu A/B/C):** một trục giá 6–34 tr, dải nhạt = nửa giữa số tin (mk2.lk.chart.band «Phần lớn tin chào {15–25} tr»), chấm xanh nhãn «Giá chào {20} tr», chấm cam nhãn «Khách {16} tr»; hai số lớn ở đầu khung giữ nguyên. Bản hai phía dưới đây đã bỏ.
- ~~Biểu đồ giá (bản hai phía, đã bỏ):~~ biểu đồ hai phía cùng một trục giá (cột 4 tr): trên trục % tin theo giá chào (xanh), dưới trục % khách theo ngân sách (cam), vạch đứt trung vị mỗi phía ghi thẳng số; chạm cột hiện «{20–24} tr · {20}% tin · {12}% khách». Câu: mk2.lk.chart.title «Giá chào và khách chịu trả», mk2.lk.chart.k1 «Giá chào trung vị», mk2.lk.chart.k2 «Khách chịu trả trung vị», mk2.lk.chart.foot «Trục giữa: mức giá (triệu, mỗi cột 4 tr). Trên trục: % tin theo giá chào. Dưới trục: % khách theo ngân sách. Chạm một cột để xem số.», mk2.lk.levels «Đặt giá này thì bao nhiêu % khách đủ ngân sách».
  **[đã xác minh, sửa 11/12]** Màu tối của nét biểu đồ: trước đây xanh/cam tối trượt dải độ sáng (0,73 và 0,78, trần 0,70). Không hạ thẳng token chung vì chữ màu trên ô nhạt sẽ tụt dưới 4,5 (đo: xanh 4,28, cam 4,16). Cách sửa: thêm `--acc-blue-mark` / `--acc-orange-mark` trong tokens.css, pha token gốc với nền (không mã hex mới): sáng = token gốc; tối = xanh 88%, cam 82% → độ sáng 0,678 và 0,692. validate_palette tối: đạt cả 5 (dải sáng, độ đậm ≥ 0,1, mù màu ΔE 22,4, mắt thường ΔE 25,2, tương phản với nền thẻ ≥ 3); sáng: đạt cả 5. contrast.py chạy lại: 4 bộ × sáng/tối × 58 cặp, 0 cặp trượt (sáng thấp nhất 4,86, tối `cl` 4,50, ba bộ còn lại 4,58), không đổi so với trước vì chữ vẫn dùng token gốc. Chỉ nét biểu đồ (chấm, vạch, cột, ô chú giải) dùng `-mark`; chữ dùng token gốc.
  **[chưa kiểm]** Thanh tím «% khách đủ ngân sách» (một chuỗi, `--acc-purple` tối độ sáng 0,75) cũng ngoài dải nhưng là biểu đồ một màu, không cần phân biệt; để nguyên.
- **Phương án B «Số liệu tuần»**: số tuần không câu kết luận, so tuần trước cùng thứ nên không lệch nhịp cuối tuần. Câu dùng lại từ bản 1 (mk.sec.price, mk.sec.topics, mk.sec.budget, mk.sec.gap, mk.sec.area).
- **Giá 2 phòng ngủ 20 tr tuần này so 19 tr tuần trước (đo 11/12, bảng đủ ở ghi chú điều phối `market-2pn-check-11-12.md`):**
  - **[đã xác minh]** Đo lại đúng định nghĩa data.py: 1.314 tin trung vị 20,0 tr; tuần trước 1.301 tin trung vị 19,0 tr. Tỉ lệ quận đổi mạnh (Ngũ Hành Sơn 29,7% → 40,0%) nhưng không gây ra chênh: cân tuần trước theo tỉ lệ quận tuần này vẫn 19,0. Sơn Trà, Hải Châu, Liên Chiểu giữ nguyên trung vị; Ngũ Hành Sơn +2, Cẩm Lệ +3,5. Trung vị nhảy theo bậc vì giá chào làm tròn (15, 20, 25 tr).
  - **[thiếu bằng chứng]** «giá 2PN tăng»: bootstrap 1.000 lần, chênh trung vị nằm trong [0; +2] tr, chênh trung bình +0,25 tr trong [−0,51; +1,01] tr (chứa 0). Không phân biệt được với nhiễu.
  - **[chưa kiểm]** Ngũ Hành Sơn tăng có do vài môi giới/toà lớn đăng nhiều hay không; xu hướng hay dao động (mới 2 tuần).
  - **Luật cho màn thật:** bảng giá tuần chỉ đặt hai số cạnh nhau (như mẫu, không mũi tên). Chỉ gắn mũi tên/câu «tăng/giảm» khi khoảng tin cậy 95% của chênh trung bình không chứa 0.

## C. Bản 1 (tab «Số liệu» cũ theo ngày, đã bỏ) — câu cũ bên dưới chỉ còn dùng cho phương án B

## 1. Số trên ảnh lấy từ đâu

- **Phần thị trường (ảnh 01–07, 10, 15): số thật**, tính bằng `data.py` từ bản chép Radar 28/11
  (`D:\TrueNest\radar-backup-2026-11-28`, mở chỉ đọc), chỉ dữ liệu của hệ quét hiện tại
  (RentalLeadRadar, dựng 30/10/2026, lượt chạy đầu 16:49 giờ VN). **Radar có chạy trước đó** bằng hệ «demand pulse» cũ
  (xem mục «Dữ liệu Radar trước 30/10» dưới đây); mẫu chưa dùng phần đó. Ngày mẫu = 28/11 (ngày đủ cuối cùng của bản chép), tuần mẫu = 22–28/11 so với 15–21/11.
  `build.py` dựng HTML từ `data.json` và assert các số chính, nên ảnh không lệch số đo.
- **Bản 2: số thị trường quanh 3 căn minh hoạ là thật** (khách cùng loại + quận, ngân sách 30 ngày, tin cạnh tranh tuần), tính trong `data.py` mục «actions». Chỉ tên căn, giá căn (22 / 8,5 / 10 tr), «12 căn», «5 căn chưa ghi wifi» là minh hoạ.
- Tin bot ngày (ảnh 01) gắn vào bản tin sáng H7 đã có (khối 📌 và 👀 là câu H7 đã duyệt, số H7 minh hoạ).

Chạy lại: `PYTHONIOENCODING=utf-8 python ui/market-bulletin-2026-12-10/data.py --radar D:/TrueNest/radar-backup-2026-11-28`
rồi `PYTHONIOENCODING=utf-8 python ui/market-bulletin-2026-12-10/build.py` (từ gốc repo, ~1 phút).

## 2. Ảnh bản 1 (đã thay bằng mục A; tệp ảnh bản 1 đã xoá, xem commit 79001ede)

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

- **[đã xác minh]** Ngưỡng ngân sách khách (30 ngày tới 28/11): studio từ 8 tr 50,8% / từ 8,5 tr 42,1% (197 khách); 2 phòng ngủ từ 20 tr 38,4% / từ 22 tr 28,9% (159 khách); 1 phòng ngủ từ 10 tr 70,2% / từ 11 tr 53,2% (282 khách). Khách 2 phòng ngủ Sơn Trà: 28% từ 22 tr (50 khách).
- **[thiếu bằng chứng]** Các việc «nên làm» chưa được kiểm có làm căn cho thuê nhanh hơn: cần nối với deal/lượt hỏi của TrueNest sau khi chạy.

### Dữ liệu Radar trước 30/10 (đo 10/12 tối, sau khi Khanh nhắc «Radar chạy lâu trước đó»)
- **[đã xác minh]** Cả 5 DB của bản chép 28/11 (sweep, supply, insights, analysis, notify) đều bắt đầu 30/10: đó là ngày dựng hệ quét
  hiện tại (`radar-src/sweep/README.md`: «Dựng 2026-10-30 … port đủ 3 món của demand pulse cũ»). Bộ xoá dữ liệu (`prune.py`) đang ở chế độ giữ hết, nên không phải bị xoá.
- **[đã xác minh]** Hệ cũ «demand pulse» có bản chép `D:\RentInDanang\_scratch\pulse_fix\pulse_copy_20261018.db`: thu từ 11/10 10:11 tới 18/10 13:20,
  85.925 bài trong 21 nhóm (82.140 tin cho thuê, 773 bài khách tìm nhà), 320 lead (319 đăng tháng 10). Bài cũ hơn 11/10 trong đó là cuộn ngược.
- **[đã xác minh]** Thêm: `D:\RentInDanang
ental-leads
ental.db` 9.960 tin cho thuê (đăng 13/09–10/10), kho bài thô 12/07–13/10 (~106 bài khách).
- **[thiếu bằng chứng]** Dữ liệu 18/10–30/10 của hệ cũ: không có trên máy này (có thể còn trên VPS).
- **[chưa kiểm]** Hệ cũ phân loại «khách tìm nhà» bằng bộ phân loại khác; gộp hai chuỗi cần đo độ lệch trước.
- Ảnh hưởng tới mẫu: không đổi số nào (ngày 28/11, tuần 22–28/11, cửa sổ 30 ngày đều nằm trong hệ hiện tại). Ảnh hưởng tới xu hướng dài và bản tháng.

## 6. Câu hỏi cần Khanh quyết
1. Bố cục bản 2: 3 tab Nên làm / Thị trường / Số liệu trong `/v3/market`, vào từ Dashboard và nút tin bot: duyệt hay sửa?
2. Bản ngày gộp vào tin sáng H7 (không thêm tin) và bản tuần thay khối ngày của sáng Thứ Hai: duyệt?
3. Gói Miễn phí thấy việc số 1, khoá phần còn lại: được không?
4. Duyệt nguyên văn câu mục 3 (hoặc sửa từng mã câu).
