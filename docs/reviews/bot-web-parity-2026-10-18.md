# Bot và mini app: cùng một việc, có làm giống nhau không? (18/10/2026)

Rà soát chỉ đọc. Không sửa mã, không chạy git ghi. Yêu cầu của chủ dự án (18/10/2026): bot
Telegram và mini app v2 phải hành xử như nhau. Tài liệu này liệt kê mọi tính năng có ở cả hai
phía, so hành vi thật của từng bên, để điều phối xếp lịch sửa.

**Mốc đo.** Bắt đầu đọc trên HEAD `eab8d82`. Lúc viết, HEAD là `24d75f3` (thêm sửa/huỷ deal ở
tầng dữ liệu, chưa có nơi gọi). `write_core.py` đang có thay đổi chưa commit (các hàm sửa/huỷ
deal), và `webapp/server.py`, `api2.js`, `pages-listings.js`, `platform.js`, `router.js` đang
được phiên khác sửa. Số dòng ghi ở đây là số dòng đọc được lúc đó và có thể đã lệch vài dòng.
Giờ: máy Calgary 23:00 MDT 17/10 = 12:00 giờ Việt Nam 18/10.

**Cách đo.** Mỗi phép chạy dùng một cơ sở dữ liệu tạm trong thư mục nháp của phiên (đặt cả
`config.DB_PATH` và `BOT_DB_PATH` vào tệp tạm trong cùng lệnh). Không chạm `broker_bot.db` thật,
không gọi Telegram thật: bot được giả lập như `tests/test_flows.py`, phía web gọi đúng hàm mà
`webapp/server.py` gọi, với cùng tham số. Các script nháp nằm trong
`C:\Users\quock\AppData\Local\Temp\claude\d--TrueNest-TrueNestAssistant\1b5767dc-7e70-451f-a1d5-106e1c723d1a\scratchpad\`
(thư mục `listings`, `clients`, `share`, `deals`, `xb`). Có chạy thêm
`tests/test_propose_access.py`: 3 bài đạt.

**Nhãn ở mỗi dòng.**
- **đã xác minh**: đã chạy cả hai đường trên cơ sở dữ liệu tạm và thấy con số ghi ở dòng đó.
- **đã đọc code**: đã lần theo đường code thật sự chạy, nhưng chưa chạy.
- **chưa kiểm**: chưa ai kiểm.

**Kết luận.** Bảng có 161 dòng. Cả hai bên làm giống nhau ở 41 dòng. 90 dòng khác nhau. 30 dòng
chỉ một bên có (18 chỉ bot, 12 chỉ web). Những dòng ghi "giống X, khác Y" được xếp vào "khác",
trừ khi môi giới thấy cùng một kết quả. Trong 41 dòng "giống" có 14 dòng giống nhau vì **cả hai
cùng thiếu** hoặc **cùng sai**. Có 107 dòng đã chạy thử, 54 dòng chỉ đọc code. Hai bên khác nhau
nhiều nhất ở bốn chỗ:
- ghép khách với căn;
- cổng gói và lượt dùng thử;
- căn đã xoá hoặc căn của người khác lọt vào đường ghi;
- cách tính tổng hoa hồng tháng.

---

## 0. Một điểm cần biết trước khi đọc bảng

Nhiều tính năng mà máy chủ web **có route nhưng mini app v2 không gọi**. Tôi đã tìm trong
`webapp/static/v2/*.js`. Các tệp giao diện chỉ gọi những hàm trong `api2.js`, và `api2.js`
không có hàm nào cho các route sau:
- đổi trạng thái căn và làm mới căn;
- sửa bài đăng;
- mẫu tin nhắn;
- sửa hồ sơ;
- gửi yêu cầu nâng cấp;
- dùng lượt thử thủ công;
- hai route đọc tin dán vào (căn và khách).

Đổi trạng thái lịch xem (huỷ, xong, khách không đến) thì **không có route nào**. Với người
môi giới, tất cả những việc này chỉ làm được trong bot. Nhưng các route ấy vẫn đang mở. Ở vài
dòng dưới, route có luật khác bot. Ai nối giao diện vào thì sẽ mang theo luật khác đó.

---

## 1. Tin căn

| # | Tính năng / khía cạnh | Kết luận | Chi tiết (bot ↔ web) | Nhãn |
|---|---|---|---|---|
| L1 | Thêm căn: trường bắt buộc | **Khác** | Bot bắt buộc giá, số điện thoại và ảnh (`config.py:29`). Bot hỏi tối đa 2 thứ còn thiếu (`feat_intake.py:646-661`) và không bao giờ bắt buộc khu vực. Web bắt buộc giá và khu vực, thiếu thì báo lỗi 400 (`webapp/api.py:363-364`). Chạy thử: web không có khu vực thì bị từ chối, bot vẫn lưu nháp. | đã xác minh |
| L2 | Thêm căn: giá trị sai | **Khác (có chủ ý)** | Bot lưu nháp, bỏ trường sai và hỏi lại (`feat_intake.py:362-366`). Web từ chối cả form (`api.py:366-375`). Với "Quận 1 HCM": bot bỏ khu vực và giữ nháp, web báo khu vực không có trong danh mục. Chủ ý theo listing-quality §2.1. Nhưng bot vẫn có thể đăng căn không có khu vực. | đã xác minh |
| L3 | Thêm căn: lời báo cho cùng một lỗi | **Khác** | Hai bên dùng cùng mã lỗi nhưng chữ khác nhau. Bot nói "… chưa hợp lệ" cho mọi lỗi (`feat_intake.py:54-64`). Web có câu riêng cho từng lỗi, kèm số gợi ý (`forms.js:50-55`). | đã đọc code |
| L4 | Thêm căn: thiếu ảnh | **Khác** | Căn tạo trên web luôn ở trạng thái chờ bổ sung cho đến khi có ảnh (`write_core.py:48-67`; quyết định 8.2). Bot chỉ hỏi 2 thứ thiếu, rồi gửi bản cuối với lệnh "không kiểm thiếu" (`feat_intake.py:561-563, 652-653`). Vì vậy một căn bot thiếu cả giá, số điện thoại và ảnh sẽ được hỏi giá và số, rồi **đăng với 0 ảnh**. Tiền đề "web chờ ảnh giống bot" chỉ đúng một phần. | đã đọc code |
| L5 | Tự điền số điện thoại môi giới | **Khác** | Lúc tạo căn, hai bên giống nhau: cả hai lấy số từ hồ sơ (`feat_intake.py:347-353`, `api.py:388-389`). Khác ở lúc bổ sung ảnh: căn web gửi ảnh qua đường dẫn từ bot thì bot không hỏi số điện thoại còn thiếu (`feat_intake.py:1340-1348`). Bot vẫn trả lời "Xong! Em đã lưu tin rồi nhé ✓", trong khi căn vẫn chờ bổ sung, thiếu số điện thoại. | đã xác minh |
| L6 | Trùng nội dung khi tạo | **Khác (có chủ ý)** | Bot so khớp nội dung và hỏi môi giới chọn (`feat_intake.py:543-557`). Web không bao giờ tới bước so khớp, vì căn chờ bổ sung thoát ra trước đó (`write_core.py:54-67`). Hai lần tạo giống hệt trên web cho 2 căn. Chủ ý theo quyết định 18/10 #2: cứ lưu, quét trùng bằng ảnh sau. | đã xác minh |
| L7 | Trùng khi gửi ảnh qua đường dẫn | **Khác** | Đường gửi ảnh qua đường dẫn ép lệnh "tạo mới" (`feat_intake.py:1351-1352`) nên bỏ qua kiểm trùng. Một bản trùng tạo trên web đi thẳng lên trạng thái đã đăng. Số căn được duyệt bị đếm 2 lần, làm sai điều kiện thưởng giới thiệu. | đã xác minh |
| L8 | Quét trùng bằng ảnh, lưới duy nhất cho căn web | **Giống (cả hai hỏng trên máy này)** | Mã ảnh chỉ được so khi ảnh tải lên kho thành công (`feat_intake.py:932-946`). Việc tải lên cần một script trên máy (`photos.py:25-26`), và script đó **không tồn tại** (đã `ls`). Vì vậy không có lần nhắc trùng nào: quyết định 18/10 #2 hiện không có tác dụng. | đã xác minh (tệp vắng), đường đi: đã đọc code |
| L9 | Giới hạn số tin mỗi giờ | **Khác** | Có ba mức khác nhau. Web: theo gói, gói miễn phí 10 tin/giờ, quá thì báo 429, không ghi lỗi vi phạm (`api.py:384-387`). Bot khi gõ chữ: cùng mức đó, cộng ghi một lỗi vi phạm (`bot.py:823-837`). Bot ở nút "Gửi tin mới" và "Tin mới": mức cũ 5 tin/giờ (`feat_intake.py:103`, `feat_write.py:682`). Bot khi chuyển tiếp tin hoặc gửi ảnh trước: không giới hạn. | đã xác minh (cấu hình) + đã đọc code |
| L10 | Chặn spam, tin lạc đề, tài khoản bị khoá | **Chỉ bot** | Bot kiểm tài khoản bị khoá, tin có đúng chủ đề cho thuê không, và tin lặp lại (`bot.py:604, 786-812`). Web không kiểm gì. Chạy thử: môi giới đang bị khoá vẫn tạo căn được trên web. | đã xác minh |
| L11 | Cổng gói doanh nghiệp | **Giống** | Cùng một hàm kiểm (`feat_intake.py:99, 537`; `api.py:382`). | đã đọc code |
| L12 | Dấu vân nội dung | **Khác (đã ghi nhận ở W1)** | Bot tính từ chữ + ảnh, web tính từ các trường. Cùng một căn gửi từ hai phía không bao giờ khớp nhau. | đã đọc code |
| L13 | Nhật ký trạng thái: ai đổi | **Khác** | Sự kiện đầu tiên luôn ghi người đổi là "broker", kể cả căn tạo từ web (`db/listings.py:96-99`). Các sự kiện sau: web ghi "webapp", bot ghi "bot" hoặc "broker". | đã xác minh |
| L14 | Việc làm sau khi thêm | **Khác** | Bot gọi kiểm thưởng giới thiệu trực tiếp (`feat_intake.py:566-570, 1354-1358`), gửi mẹo và lời nhắc. Web chỉ xếp hàng kiểm giới thiệu khi căn ở trạng thái đã đăng (`api.py:398-399`), mà căn web không bao giờ đã đăng ngay. Cả hai bên đều không báo cho khách hợp hay môi giới khác. | đã đọc code |
| L15 | Bài đăng tiếng Việt tự sinh | **Giống cơ chế, khác lúc sinh** | Hai bên cùng sinh bài lúc đăng (`write_core.py:92-99`). Căn web chưa có bài cho đến khi bổ sung ảnh. | đã xác minh |
| L16 | Điểm chất lượng hiển thị | **Khác** | Bot dùng công thức cũ (`feat_listings.py:324`, `utils.py:159`), web dùng bảng đã duyệt (`api.py:401`). Cùng một căn: bot 60%, web 25. Căn đầy đủ: bot 90, web 45. Bot còn đọc mô tả ở chỗ cũ. listing-quality §2.6 đã duyệt một bảng chung; bot chưa chuyển sang. | đã xác minh |
| L17 | Thêm ảnh vào căn có sẵn | **Khác (giữa hai lối của bot)** | Lối "Thêm ảnh" trong chi tiết căn chỉ nối ảnh vào (`feat_listings.py:649-673`). Căn web chờ bổ sung thêm ảnh bằng lối này sẽ chờ mãi. Lối đường dẫn ảnh nhận cả căn đã thuê và đăng lại: chạy thử thấy căn đã thuê chuyển về đã đăng. | đã xác minh |
| L18 | Sửa căn: trường sửa được | **Khác** | Bot sửa được 8 trường (`feat_listings.py:802-811`). API web nhận 28 trường, form có 14, trong đó có loại nhà, phòng tắm, số tháng cọc, ngày trống mà bot không sửa được. Chỉ bot sửa được ảnh. | đã đọc code |
| L19 | Sửa căn: xoá giá trị | **Khác** | Web gửi ô rỗng thì trường bị xoá, và trường đó không được đưa lại vào danh sách còn thiếu (`db/validate.py:236-237`, `db/listings.py:288-310`). Bot từ chối ô rỗng. Chạy thử: số điện thoại bị xoá thành rỗng, danh sách còn thiếu vẫn trống. | đã xác minh |
| L20 | Sửa căn: quyền sở hữu | **Khác** | Web kiểm chủ căn ở máy chủ (`server.py:159-181`, `api.py:299-301`). Các nút sửa, đổi trạng thái, làm mới, xoá, thêm ảnh, viết bài của bot không kiểm chủ căn (`feat_listings.py:386-500, 600, 742-1000`; `feat_write.py`). Chỉ khai thác được bằng dữ liệu nút giả mạo. Telegram có chặn việc này không: chưa kiểm. | đã đọc code |
| L21 | Sửa căn đã xoá | **Khác** | Lệnh `/edit` của bot liệt kê cả căn đã xoá và sửa được giá. Web trả 404 (`db/ownership.py:23-27`). Quyết định 18/10 #3 mới chỉ được làm ở phía web. | đã xác minh |
| L22 | Sau khi sửa: ghép lại, cập nhật bài đăng | **Giống (cả hai thiếu)** | Không bên nào ghép lại hay báo ai. Bài đăng đã lưu không đổi theo nội dung mới. Việc tự nâng trạng thái trong lúc sửa bỏ qua đếm số căn duyệt, sinh bài và kiểm giới thiệu (`db/listings.py:332-341`). | đã đọc code |
| L23 | Nhập vị trí | **Khác** | Bot nhận một câu chữ tự do rồi tách ra (`feat_listings.py:883-897`). Web có ô chọn với 7 quận cũ, không có ô phường, dù API nhận phường (`pages-forms.js:16`). | đã đọc code |
| L24 | Đổi trạng thái căn (đã thuê, đang thương lượng, còn trống, xoá) | **Chỉ bot (giao diện)** | v2 không gọi route đổi trạng thái. Chủ ý theo quyết định 18/10 #1 (hôm nay chỉ làm đọc + 5 form). | đã đọc code |
| L25 | Route đổi trạng thái của web (đang mở) | **Khác** | Route web nhận mọi trạng thái, kể cả nháp, hết hạn, xoá. Nó cho chuyển từ chờ bổ sung sang đã đăng khi căn có 0 ảnh, và cộng số căn duyệt (`api.py:409-419`). Bot chỉ có 6 nút. Chạy thử: 200, số căn duyệt từ 2 lên 3. | đã xác minh |
| L26 | Nút trên tin nhắn cũ đưa căn đã xoá sống lại | **Chỉ bot** | Bấm "Đánh dấu còn trống" trên một tin chi tiết cũ thì căn đã xoá chuyển về đã đăng (`feat_listings.py:404-406`). | đã xác minh |
| L27 | Làm mới căn | **Khác** | Bot (4 lối) đẩy cả ngày tạo lên, nên căn nhảy lên đầu danh sách. Bot không ghi nhật ký làm mới và không kiểm tốc độ làm mới (`db/listings.py:421-433`). Web chỉ đẩy ngày xác nhận, có ghi nhật ký, kiểm tốc độ và gửi cảnh báo (`api.py:422-465`). Luật chống làm mới ảo hôm 16/10 chỉ áp cho web, mà web lại chưa có nút làm mới. | đã xác minh |
| L28 | Làm mới: quyền sở hữu | **Khác** | Hai lối của bot có kiểm chủ căn (`feat_refresh.py:45`, `feat_stale.py:148`), lối trong chi tiết căn thì không (`feat_listings.py:416-422`). Web có kiểm. | đã đọc code |
| L29 | Tạo bài đăng tiếng khác | **Chỉ bot (có chủ ý)** | Bot tạo được tiếng Anh, Hàn, Trung, Nga; ba tiếng sau cần gói Pro (`feat_write.py:636-674`). Màn bài đăng của web chỉ để xem (`pages-more.js:170-215`). | đã đọc code |
| L30 | Sửa bài đăng | **Khác** | Bot: từ chối bài rỗng, kiểm chủ căn, sửa bài tiếng Việt thì dịch lại các tiếng khác (`feat_write.py:512-594`). Route web (chưa nối giao diện): nhận bài rỗng (tức là xoá luôn ngôn ngữ đó), không dịch lại, không chặn gói cho tiếng Hàn/Trung/Nga (`api.py:478-487`). | đã xác minh |
| L31 | Đọc bài theo ngôn ngữ | **Khác (nhỏ)** | Web nhận mã ngôn ngữ bất kỳ khi đọc ("xx" vẫn trả 200, bài rỗng); khi ghi thì chỉ nhận 5 ngôn ngữ. | đã xác minh |
| L32 | Căn nào có lối vào bài đăng | **Khác** | Bot chỉ liệt kê căn nháp, chờ bổ sung, đã đăng, chưa chắc (`feat_write.py:376-378`). Web có lối vào cho mọi căn, kể cả đã thuê. | đã đọc code |
| L33 | Lọc danh sách theo trạng thái | **Khác** | "Đang trống" của bot gồm nháp + chờ bổ sung + đã đăng; nhãn nói có cả "chưa chắc" nhưng thực tế không (`utils.py:130` ↔ `db/listings.py:706-716`). "Còn trống" của web chỉ là đã đăng (`pages-listings.js:45-47`). Có 4 căn web đang chờ: web lọc ra 0, bot ra 4. | đã xác minh |
| L34 | Căn đã xoá trong danh sách | **Giống (mặc định)** | Cả hai mặc định ẩn. Web cho truyền trạng thái "đã xoá" qua đường dẫn mà không kiểm (`api.py:164-165`), nhưng giao diện không bao giờ gửi. | đã đọc code |
| L35 | Chi tiết căn đã xoá hoặc của người khác | **Khác** | Web trả 404. Bot hiện mọi mã căn được gửi tới (`feat_listings.py:386-395`). | đã đọc code |
| L36 | Thứ tự danh sách | **Giống** | Cả hai xếp mới nhất trước. Bot 5 căn mỗi trang, web 50. | đã đọc code |

## 2. Khách, ghi chú, ghép khách với căn

| # | Tính năng / khía cạnh | Kết luận | Chi tiết | Nhãn |
|---|---|---|---|---|
| C1 | Ghép khách với căn của mình: cách chấm | **Khác** | Bot tìm bằng truy vấn, xếp lại theo từ khoá và mức đầy đủ, không có % (`feat_clients.py:1443-1446, 1735-1745`). Web lọc cứng, chấm điểm, rồi nhân hệ số độ mới (`api.py:229-260, 658-672`). Chạy thử 1 khách, 13 căn: bot trả 5 căn, web trả 4 căn, chỉ 2 căn trùng nhau, thứ tự khác. Chủ dự án đã quyết dùng chung một điểm cho bot và web (api-coverage §7 Q4), mới làm ở web. | đã xác minh |
| C2 | Ghép: lọc trạng thái căn | **Khác** | Bot nhận cả căn nháp và chờ bổ sung (`feat_clients.py:1276`). Web chỉ nhận căn đã đăng (`feat_match.py:170`). | đã xác minh |
| C3 | Ghép: căn quá 60 ngày chưa xác nhận | **Khác** | Bot không lọc. Web ẩn mặc định, có nút "hiện cả căn cũ". Căn 90 ngày có trong danh sách bot, bị ẩn trên web. | đã xác minh |
| C4 | Ghép: ngân sách tối thiểu | **Khác** | Bot loại căn rẻ hơn mức tối thiểu (`feat_clients.py:1281`). Web chỉ xét mức tối đa (`feat_match.py:153-160`). Căn 9tr cho khách tối thiểu 10tr: bot bỏ, web cho 84 điểm. | đã xác minh |
| C5 | Ghép: số lượng và thứ tự | **Khác** | Bot lấy 5 căn mới nhất **trước khi** xếp hạng, nên đánh rơi căn tốt nhất (web chấm 100). Web chấm hết rồi mới cắt (mặc định 30, giao diện xin 100). | đã xác minh |
| C6 | Ghép: căn đã thuê, đã xoá, của người khác | **Giống** | Cả hai đều loại. | đã xác minh |
| C7 | Ghép: cổng gói | **Khác** | Bot cần gói Pro để ghép tự động; gói miễn phí phải chọn tay (`feat_clients.py:1489`). Web không chặn. Chưa có quyết định của chủ dự án. | đã đọc code |
| C8 | Điểm khớp chạm trần 100 | **Giống (lỗi chung)** | Hệ số thưởng ×1,2 rồi cắt ở 100 (`feat_match.py:120-125`). Căn ở quận bên cạnh và căn vượt ngân sách đều được 100, ngang căn khớp đúng. | đã xác minh |
| C9 | Từ căn tìm khách hợp | **Chỉ web** | Không có hàng lọc cứng. Căn đã xoá vẫn trả 200 kèm 2 khách (`api.py:263-274`). Quyết định Q4 muốn bot cũng có. | đã xác minh |
| C10 | Ghép liên môi giới dùng điểm khác | **Khác** | Lời báo "có lead mới" và lúc giữ chỗ trong bot dùng điểm không nhân độ mới (`feat_match.py:744-750, 977, 1067`). Web nhân độ mới. Căn 40 ngày: bot 100, web 50. | đã xác minh |
| C11 | Đọc tin khách dán vào | **Giống** | Web gọi đúng hàm của bot (`api_clients_deals.py:31-34`). 13 cột khớp nhau. Nhưng form v2 không có chế độ dán tin. | đã xác minh |
| C12 | Tên khách: bắt buộc và độ dài | **Khác** | Chế độ dán tin của bot lưu được khách không có tên; tên 150 ký tự vẫn được lưu. Web bắt buộc tên, tối đa 100 ký tự (`api_clients_deals.py:208-213`). W3 muốn hai bên giống nhau. | đã xác minh |
| C13 | Ngân sách, số phòng, khu vực, số điện thoại | **Giống luật, khác lời báo** | Cùng một hàm kiểm (`db/clients.py:47-97`). Nhưng bot báo "1 triệu đến 200 triệu/tháng" cho **mọi** lỗi vượt giới hạn, kể cả khi lỗi là số phòng (`feat_clients.py:63-72`). | đã xác minh |
| C14 | Ngày dọn vào, thú cưng, thời hạn thuê | **Chỉ web** | Bot không nhập được ba trường này, trái với quyết định "bot + web nhập được". | đã đọc code |
| C15 | Khách trùng | **Giống (có chủ ý)** | Cả hai không phát hiện khách trùng. Dán cùng một tin 2 lần: mỗi bên ra 2 khách. Theo api-writes: không chặn trùng theo nội dung. | đã xác minh |
| C16 | Bản ghi khi tạo khách | **Giống** | Một dòng khách, kèm giờ liên lạc. Không ghi sự kiện, không gửi thông báo. | đã xác minh |
| C17 | Bước sau khi tạo khách | **Chỉ bot** | Bot hỏi yêu cầu đặc biệt, ghép ngay, đưa mẹo cho khách đầu tiên, và có nút đăng lên nhóm khi không có căn hợp. | đã đọc code |
| C18 | Khu vực của khách | **Khác** | Web nhận phường và 4 khu mở rộng. Bộ đọc của bot chỉ ra quận, và bỏ im lặng chữ "Hoà" viết theo dấu cũ. Khách lưu theo phường thì không bao giờ khớp lọc cứng theo quận, ở cả hai bên. | đã xác minh |
| C19 | Sửa khách: trường | **Khác (có chủ ý, W4)** | Bot sửa phần yêu cầu bằng cách đọc lại cả câu, và ghi đè hết các trường. Gõ "1PN" làm mất ngân sách và khu vực. Web sửa từng trường. | đã xác minh |
| C20 | Đổi trạng thái khách | **Khác** | Bot ghi giờ liên lạc kể cả khi trạng thái không đổi. Bot hỏi ghi hoa hồng khi khách chuyển sang "đã thuê" (`feat_clients.py:1130-1149`). Web không làm cả hai việc này. | đã xác minh |
| C21 | Bộ trạng thái và nhãn | **Khác** | Bot có trạng thái cũ "đang xem", web không có. Trạng thái "đã thuê" mang ba nhãn: "Hoàn thành" ở bot và API, "Đã thuê" ở form web. | đã xác minh |
| C22 | Khách: quyền sở hữu | **Giống** | Bot kiểm ở mọi bước. Web kiểm ở máy chủ: khách của người khác trả 404. | đã xác minh (web), đã đọc code (bot) |
| C23 | Xoá khách | **Chỉ bot** | Bot xoá hẳn (`db/clients.py:497`). Lịch xem và deal của khách bị xoá ra sao: chưa kiểm. | đã xác minh |
| C24 | Xoá thời hạn thuê | **Khác** | Form web không bao giờ gửi giá trị rỗng, nên không xoá được thời hạn thuê (`pages-forms.js:228`). | đã đọc code |
| C25 | Ghi chú chỉ nối thêm | **Giống** | Cả hai cùng một hàm, nội dung giống hệt, cả hai đều cập nhật giờ liên lạc. | đã xác minh |
| C26 | Độ dài ghi chú | **Khác** | Bot bị giới hạn bởi độ dài tin Telegram (4096 ký tự). Web lưu được 100.000 ký tự. | đã xác minh |
| C27 | Ghi chú sai kiểu | **Khác** | Web gặp ghi chú không phải chữ thì lỗi 500 (`api_clients_deals.py:317`). Bot không lưu được ghi chú có nội dung đúng là "hủy", vì hiểu đó là lệnh huỷ. | đã xác minh |
| C28 | Ghi chú: sự kiện, thông báo | **Giống** | Không bên nào ghi. | đã xác minh |
| C29 | "Khách cần theo dõi" | **Khác** | Bản tin bot: im lặng quá 3 ngày, tính theo giờ liên lạc (`db/clients.py:184`). Trang chính web: im lặng quá 5 ngày tính theo giờ sửa, **hoặc** khách gấp (`db/clients.py:555`). Chạy thử 4 khách: bot ra 3, web ra 2, chỉ 1 khách trùng. | đã xác minh |
| C30 | Thế nào là "đã liên lạc" | **Khác** | Gửi căn từ bot có ghi giờ liên lạc; chia sẻ từ web thì không. | đã xác minh |

## 3. Gửi căn cho khách, trang chia sẻ, lượt dùng thử, mẫu tin nhắn

| # | Tính năng / khía cạnh | Kết luận | Chi tiết | Nhãn |
|---|---|---|---|---|
| S1 | "Gửi cho khách" làm ra cái gì | **Khác** | Bot soạn một đoạn chữ bằng 5 ngôn ngữ để môi giới sao chép; không ảnh, không đường dẫn (`feat_sendclient.py:342-387, 478-494`). Web tạo trang công khai `/s/<mã>` rồi mở hộp chia sẻ của Telegram (`api.py:556-585`). Bot không bao giờ tạo trang chia sẻ. Quy tắc B14 (chia sẻ bằng tin soạn sẵn) chưa bên nào làm. | đã xác minh + đã đọc code |
| S2 | Gửi tối đa bao nhiêu căn | **Khác** | Bot tối đa 4 căn (`feat_sendclient.py:35`). Web không giới hạn: chạy thử 6 căn trả 200. | đã xác minh |
| S3 | Căn nào được gửi | **Khác** | Bot có đưa căn nháp vào danh sách chọn. Lối "gửi 1 căn" trong hồ sơ khách không kiểm chủ căn hay trạng thái (`feat_clients.py:1748-1787`): đã gửi được căn của người khác và căn đã xoá, và căn đó vào luôn danh sách đã xem của khách. Web chặn căn đã xoá và căn của người khác, nhưng cho căn đã thuê và căn nháp vào trang; trang công khai sau đó chỉ hiện căn đã đăng (`share.py:291-293`). | đã xác minh |
| S4 | Quyền với khách | **Giống** | Cả hai chặn khách của người khác. | đã xác minh |
| S5 | Cổng gói và lượt thử | **Khác** | Bot: bắt buộc gói Pro, không có lượt thử (`bot.py:1174-1181`). Cổng này chặn luôn các bước theo dõi sau đó. Lối "gửi 1 căn" thì không bị chặn. Web: 3 lượt thử, mỗi trang chia sẻ trừ 1 lượt (`db/trial.py:62-95`). Chạy thử gói miễn phí: web cho 3 lần, lần thứ 4 báo 402. Bên bot thì bị chặn ngay. Chưa có quyết định của chủ dự án về chuyện bot không có lượt thử. | đã xác minh |
| S6 | Lời báo hết lượt | **Khác** | Bot gửi lời mời nâng cấp, nhưng tên tính năng bị rơi thành "Tính năng này" (`feat_premium.py:47-67`). Web ở màn ghép khách nói "Đã hết lượt thử gửi cho khách…". Web ở thẻ căn hiện **mã lỗi tiếng Anh** "trial_exhausted" (`pages-listings.js:32`). | đã đọc code |
| S7 | Cảnh báo "còn 1 lượt" | **Chỉ web** | Hàng đợi có 1 dòng cảnh báo sau lần chia sẻ thứ 2. Câu báo ghi cứng "1/3". | đã xác minh |
| S8 | Ghi gì vào hồ sơ khách | **Khác** | Bot ghi căn đã gửi, căn đã xem, trạng thái khách "đã gửi", giờ liên lạc (`feat_sendclient.py:497-514`). Web chỉ ghi dòng trang chia sẻ. Chạy thử 3 lần chia sẻ có gắn khách: hồ sơ khách không đổi gì. Đặc tả M8 đã yêu cầu web ghi giống bot, chưa làm. | đã xác minh |
| S9 | Hạn đường dẫn | **Chỉ web** | 30 ngày. | đã xác minh |
| S10 | Tiêu đề mặc định | **Chỉ web** | Máy chủ để tiêu đề trống. Trang công khai khi đó hiện "Gợi ý nhà cho thuê". Máy chủ không kiểm độ dài tiêu đề. | đã xác minh |
| S11 | Môi giới thấy gì sau khi gửi | **Khác** | Bot báo "Đã lưu: gửi N tin…" và mở bước theo dõi: khách chọn căn nào, hẹn xem. Web chỉ báo đã sao chép. | đã đọc code |
| S12 | Bấm hai lần | **Chỉ web (thiếu)** | Route chia sẻ không có chống gửi lặp (`server.py:308-311`). Bấm hai lần ra 2 trang và mất 2 lượt thử. | đã đọc code |
| S13 | Danh sách đường dẫn đã tạo | **Khác** | Bot có nút huỷ, nhưng không hiện lượt xem hay lượt đặt (`feat_shares.py:11-24`). Web hiện lượt xem và lượt đặt, nhưng không huỷ được, và không đánh dấu link đã huỷ hay hết hạn. Môi giới có thể chép một link đã chết. | đã xác minh |
| S14 | Danh sách khách đặt lịch từ trang | **Chỉ web** | Bot chỉ có tin báo cho từng lần đặt. | đã xác minh |
| S15 | Báo cho môi giới khi khách đặt | **Giống** | Cùng hàng đợi, cùng câu báo, theo công tắc thông báo. | đã xác minh |
| S16 | Đặt lịch có gắn vào hồ sơ khách không | **Giống (cả hai thiếu)** | Lần đặt không cập nhật khách, không tạo lịch xem. | đã xác minh |
| S17 | Khách báo sai tiện ích | **Chỉ web** | Dùng chung đường báo của "khách đặt lịch", và bỏ qua công tắc thông báo. | đã đọc code |
| T1 | Mẫu tin nhắn có màn trên web không | **Chỉ bot** | v2 không gọi route mẫu tin. Màn này đã lên kế hoạch (templates-marketing §2). | đã đọc code |
| T2 | Chỉ có khách thì mẫu điền căn nào | **Khác** (đã biết, xác nhận) | Bot lấy căn khách xem gần nhất (`feat_templates.py:129-132`). Web để nguyên chỗ trống "[số phòng] ở [khu vực], giá [giá]". Quyết định Q3: hai bên lấy căn xem gần nhất qua một hàm chung, bỏ qua căn đã xoá. Chưa làm. | đã xác minh |
| T3 | Mẫu dùng căn đã xoá | **Giống (cả hai sai)** (đã biết ở web; bot cũng sai) | Web có mã căn đã xoá thì vẫn điền căn đó. Bot điền căn đã xoá khi đó là căn xem gần nhất. | đã xác minh |
| T4 | Mẫu dùng căn của người khác | **Khác** | Web bỏ qua căn của người khác (`api_clients_deals.py:67-69`). Bot điền căn của người khác nếu căn đó lọt vào danh sách đã xem (qua lối S3). | đã xác minh |
| T5 | Mẫu với khách của người khác | **Giống** | Cả hai thay tên khách bằng "anh/chị". | đã xác minh |
| T6 | Chỗ trống lạ, thông tin môi giới | **Giống** | Cùng một hàm điền. Chỉ có tên môi giới. Ngày và giờ luôn để trống. | đã xác minh |
| T7 | Cổng gói cho mẫu | **Giống (không chặn)** | Bảng gói ghi mẫu cần Pro, nhưng không bên nào kiểm. | đã xác minh |
| T8 | Mã của mẫu có sẵn | **Khác** | Web trả mã rỗng cho mẫu có sẵn, nên không chỉ định được mẫu có sẵn từ web. | đã đọc code |

## 4. Lịch xem nhà, deal, phí nền tảng

| # | Tính năng / khía cạnh | Kết luận | Chi tiết | Nhãn |
|---|---|---|---|---|
| V1 | Múi giờ | **Giống** | Cả hai đổi giờ Việt Nam bằng cùng một hàm. Bot chỉ có 8 khung giờ cố định trong 7 ngày; web nhận phút bất kỳ. | đã đọc code |
| V2 | Giờ đã qua | **Khác** | Web chặn giờ đã qua quá 5 phút và giờ xa hơn 1 năm (`api_clients_deals.py:356-359`). Bot không chặn. Lúc 12:05 bot vẫn cho chọn khung 08:00 hôm nay. Chạy thử: bot lưu một lịch đã qua 28 giờ. Quyết định Q4 áp cho cả hai bên. | đã xác minh |
| V3 | Tối đa số căn mỗi lịch | **Khác** | Bot tối đa 3 căn (`feat_viewings.py:287-291`). Web không giới hạn: chạy thử lưu 6 căn. | đã xác minh |
| V4 | Bắt buộc có căn | **Khác** | Bot bắt buộc. Web không bắt buộc (Q4 nói căn không bắt buộc, nên bot chặt hơn quyết định). Lịch web không có căn thì **không hiện** trong hồ sơ khách trên web (`db/viewings.py:178-182`), và bot từ chối bước phản hồi cho lịch đó. | đã xác minh |
| V5 | Căn của người khác hoặc đã xoá trong lịch | **Giống (cả hai sai)** | Không bên nào kiểm (`write_core.py:109-122`). Bot liệt kê lịch thì hiện cả tên căn của người khác (`feat_viewings.py:418-422`). Trái quyết định 18/10 #3. | đã xác minh |
| V6 | Khách: quyền sở hữu | **Giống** | Cả hai chặn khách của người khác. | đã xác minh |
| V7 | Bắt buộc có khách | **Khác** | API web nhận tên khách gõ tự do, không cần mã khách (giao diện thì bắt buộc chọn khách). Bot luôn có mã khách. | đã xác minh |
| V8 | Khách đã đóng | **Giống** | Không bên nào kiểm. | đã đọc code |
| V9 | Tự điền tên khách | **Giống** | | đã xác minh |
| V10 | Cảnh báo trùng giờ | **Chỉ web** | Cảnh báo khi có lịch khác trong vòng ±1 giờ. | đã xác minh |
| V11 | Bản ghi | **Giống** | Một dòng lịch, cập nhật giờ liên lạc. Không sự kiện, không thông báo, không đổi trạng thái khách. | đã xác minh |
| V12 | Nhắc lịch | **Giống (chưa có)** | Script nhắc lịch chỉ in ra màn hình, bot không có tác vụ nhắc. | đã đọc code |
| V13 | Báo cho môi giới chủ căn | **Giống (không có)** | | đã đọc code |
| V14 | Danh sách lịch sắp tới | **Giống tập lịch** | Bot hiện 20 lịch, có thêm mục "chưa phản hồi". Web hiện tất cả, có thêm mục lịch đã qua. Chạy thử: cả hai ra 3. | đã xác minh |
| V15 | Huỷ lịch | **Chỉ bot** | Bot **xoá hẳn** lịch, không ghi trạng thái huỷ (`feat_viewings.py:437-445`), trái với đặc tả nhắc việc §10.1. Web không có route nào cho việc này. | đã xác minh + đã đọc code |
| V16 | Hoàn thành lịch qua phản hồi | **Chỉ bot** | | đã đọc code |
| V17 | Cổng Pro cho danh sách lịch | **Khác** | Bot chặn, web không chặn: gói miễn phí vẫn nhận 200. Quyết định Q10: giống bot. | đã xác minh |
| D1 | Đọc số tiền hoa hồng | **Giống bộ đọc, khác ở số dưới 1.000** | Web gõ "15" thì hỏi "ý anh là 15 triệu?". Bot gõ "15" thì báo "Em chưa hiểu số tiền". Nhánh hỏi lại của bot không bao giờ chạy tới (`feat_deals.py:317-338`). Theo Q3, bot đang lệch đặc tả. | đã xác minh |
| D2 | Ngày chốt trong tương lai | **Khác** (đã biết, xác nhận) | Chỉ route web chặn ngày tương lai (`api_clients_deals.py:534-537`). Hàm ghi dùng chung nhận ngày chốt 3 ngày tới là thành công. Bot không cho nhập ngày, luôn lấy "bây giờ". | đã xác minh |
| D3 | Bắt buộc có khách | **Khác** | Route web nhận tên gõ tự do. Chạy thử: deal không có khách thật vẫn trả 201. | đã xác minh |
| D4 | Khách của người khác | **Khác** | Web báo **409 "deal trùng"**, đáng ra phải là 404 (`write_core.py:135-137`). Bot chặn từ trước, ở bước kiểm khách. | đã xác minh |
| D5 | Căn không bắt buộc | **Khác** | Bot luôn gắn một căn. Web cho bỏ trống (đặc tả W6 cho phép). | đã đọc code |
| D6 | Căn của người khác hoặc đã xoá trong deal | **Khác** | Web nhận cả hai (201). Bot chặn căn của người khác nhưng nhận căn đã xoá. `/commission` của bot in tên căn của người khác (`feat_deals.py:59-74`). Trái quyết định 18/10 #3. | đã xác minh |
| D7 | Khách chuyển sang "đã thuê" | **Giống** | Theo Q6. | đã xác minh |
| D8 | Căn tự chuyển sang "đã thuê" | **Giống (không có)** | | đã xác minh |
| D9 | Phí nền tảng | **Giống công thức, khác cách gửi** | Phí 20%: 15,5tr cho ra 3,1tr. Bot trả lời thẳng. Web xếp một tin vào hàng đợi, rồi bot gửi tin đó với cùng nội dung. | đã xác minh |
| D10 | Deal trùng | **Giống luật** | Trùng khi cùng khách, cùng căn, trong 30 ngày. Luật chỉ áp khi có cả khách lẫn căn. | đã xác minh |
| D11 | Bản ghi | **Khác** | Web có thêm 1 dòng hàng đợi cho mỗi deal: chạy thử 4 deal web có 4 dòng, deal bot có 0 dòng. | đã xác minh |
| D12 | Tổng hoa hồng tháng | **Khác** | Bot cộng **mọi** deal trong tháng (`feat_deals.py:100-104`). Web chỉ cộng deal **đã trả phí** (`api_clients_deals.py:494-497`). Cùng một dữ liệu, bot ra 72tr; web ghi tổng tháng 10tr, biểu đồ ghi nợ 62tr. 10 + 62 = 72. | đã xác minh |
| D13 | Mốc cuối tháng hiện tại | **Khác** | Web tính tới "bây giờ + 1 ngày", bot tính tới cuối tháng. | đã xác minh |
| D14 | Xem tháng trước | **Khác** | Bot có nút xem tháng trước. Trang web không gửi tháng lên máy chủ, thay vào đó có biểu đồ 6 tháng. | đã đọc code |
| D15 | Cổng Pro cho deal | **Khác** | Lệnh và menu của bot có chặn, nhưng nút chuyển tháng của bot thì không. Web không chặn. Theo Q10. | đã xác minh |
| D16 | Sửa hoặc huỷ deal | **Giống (chưa có giao diện)** | Tầng dữ liệu vừa vào ở commit `24d75f3`, `write_core.py` đang được sửa. Chưa có nút bot hay route web. | đã đọc code |
| D17 | Khoá deal khi bill đã gửi | **Giống (chưa nối)** | Hàm đặt khoá không được ai gọi. Ảnh bill luôn gắn vào deal chưa trả phí cũ nhất. | đã đọc code |
| D18 | Trả phí (gửi ảnh bill, admin duyệt) | **Chỉ bot (có chủ ý)** | Theo Q1 và W6. | đã đọc code |

## 5. Yêu cầu liên môi giới, đề xuất căn, giữ và nhả chỗ

| # | Tính năng / khía cạnh | Kết luận | Chi tiết | Nhãn |
|---|---|---|---|---|
| X1 | Web cho người giữ chỗ vào màn đề xuất | **Giống (đã sửa trong cây đang làm)** (đã biết, xác nhận) | Mã yêu cầu được miễn bước kiểm chủ chung (`server.py:142`), và hàm xử lý tự quyết. Kết quả: người giữ chỗ đọc 200, gửi 200; người không giữ chỗ gửi 403; mã không tồn tại 404. Bài kiểm có mutation đỏ khi gỡ bản sửa. | đã xác minh (3 bài đạt) |
| X2 | Giữ chỗ | **Chỉ bot (có chủ ý)** | Giữ chỗ bằng cách trả lời bài trong nhóm. Theo Q12 = B, web chỉ xem và đề xuất. | đã đọc code |
| X3 | Đếm chỗ và nhả chỗ | **Khác** | Bot cộng số dòng trong dữ liệu với một danh sách trong bộ nhớ, và danh sách này không bao giờ được xoá (`feat_match.py:1040`). Vì vậy chỉ dùng được **2 trên 3 chỗ**. Nhả chỗ trên web không giải phóng gì cho tới khi bot khởi động lại. Bot vẫn đăng "Slot vừa mở lại!" cho một chỗ mà chính nó từ chối. | đã xác minh |
| X4 | Căn nào được đề xuất | **Khác** | Lúc giữ chỗ, bot lọc lỏng: giá ±20%, phòng ±1, không xét quận, chấp nhận cả nháp (`feat_match.py:225`). Web lọc cứng và loại căn cũ. Bot có thể cho giữ chỗ một người không có căn nào hợp lệ trên web. | đã đọc code |
| X5 | Căn quá 60 ngày lọt qua khi gửi | **Khác** | Lúc xem, web ẩn căn cũ; lúc gửi thì nhận (`api.py` submit_propose). Chạy thử 1 căn mới và 1 căn 90 ngày: cả hai được lưu. | đã xác minh |
| X6 | Báo cho người đăng yêu cầu | **Chỉ bot (nhưng là đường chết)** | Câu báo "Có môi giới phản hồi" chỉ được gọi từ bộ chọn cũ trong bot, mà bộ chọn này không còn chạy. Gửi từ web không xếp tin báo nào (M13 chưa làm). Hiện **không đường nào** báo cho người đăng yêu cầu. | đã xác minh |
| X7 | Yêu cầu đã đóng | **Khác** | Bot đóng yêu cầu bằng trạng thái, nhưng để trống lý do đóng (`db/match.py:229`). Danh sách web chỉ xét lý do đóng (`db/match.py:607-608`). Vì vậy yêu cầu đã đóng vẫn hiện trên web, vẫn được đếm trên trang chính, và vẫn nhận đề xuất (200). Bot thì bỏ qua yêu cầu đã đóng. | đã xác minh |
| X8 | Thấy chính yêu cầu của mình | **Khác** | Danh sách web không loại yêu cầu của chính mình. Mục "Liên kết broker" trong bot là yêu cầu mình gửi đi; `/xbroker` trên web là yêu cầu gửi tới. Cùng nhãn, khác nội dung. | đã xác minh (web) |
| X9 | Yêu cầu đã đủ 3 người | **Khác** | Web vẫn liệt kê yêu cầu đủ 3 người; bot từ chối người thứ 4. | đã xác minh |
| X10 | Đồng hồ 60 phút | **Khác** | Hạn ghi trên cả yêu cầu, không ghi riêng từng chỗ; mỗi lần có người giữ chỗ mới là hạn bị đẩy lùi. Hết hạn: web báo 410 "slot đã chuyển cho người tiếp theo", nhưng không có mã nào chuyển chỗ, và cũng không nhả được. Bot bỏ qua hạn. | đã xác minh |
| X11 | Nợ phí và lệnh cấm | **Khác** | Bot kiểm nợ phí lúc giữ chỗ, nhưng không kiểm lệnh cấm 7 ngày. Web kiểm lệnh cấm, nhưng không kiểm nợ phí: chạy thử người đang nợ vẫn gửi được (200). | đã xác minh (nợ phí) |
| X12 | Tối đa 5 căn, gửi lại thì thay danh sách | **Chỉ web** | Bộ chọn trong bot đã chết. Câu hướng dẫn của bot cũng nói 5 căn, nên hai bên khớp nhau về con số. | đã xác minh |
| X13 | Bộ chọn cũ trong bot | **Chỉ bot (mã chết)** | Vẫn còn đăng ký trong bot (`bot.py:1236-1240`) với luật cũ: 3 căn, điểm ≥ 50. | đã đọc code |
| X14 | Tin "có lead mới phù hợp" | **Khác** | Bot không lọc căn cũ. Nút "Đề xuất ngay" mở web cho người chưa giữ chỗ, và web báo họ bị chặn. | đã đọc code |
| X15 | Lượt thử liên môi giới | **Giống (không trừ)** | Web đọc và cảnh báo về lượt thử, nhưng không bên nào trừ: chạy thử còn 3 trước và sau khi gửi. | đã xác minh |

## 6. Hồ sơ, thông báo, nâng cấp gói, giới thiệu, trang chính

| # | Tính năng / khía cạnh | Kết luận | Chi tiết | Nhãn |
|---|---|---|---|---|
| P1 | Sửa hồ sơ | **Chỉ bot (giao diện)** | Route web có nhưng v2 không gọi. | đã đọc code |
| P2 | Kiểm dữ liệu hồ sơ | **Khác** | Bot chuẩn hoá số điện thoại, cắt tên ở 50 ký tự, xưng hô chỉ nhận anh/chị (`bot.py:557-578`). Route web nhận mọi thứ: tên 300 ký tự, số "abc", xưng hô "xyz" đều được lưu (`api_clients_deals.py:606`). | đã xác minh |
| P3 | Tên hiển thị | **Khác** | Bot đổi tên vào cột `name`. Web và lời chào trên trang chính đọc cột `display_name`. Chạy thử: đổi tên trong bot, web vẫn hiện tên cũ. | đã xác minh |
| P4 | Zalo, Facebook | **Chỉ bot** | | đã đọc code |
| P5 | Số căn trên hồ sơ | **Khác** | Bot đếm 4 trạng thái (`utils.py:262`). Web đếm mọi căn chưa xoá, và đếm "đang hoạt động" chỉ gồm căn đã đăng. | đã đọc code |
| N1 | Khoá và mặc định của thông báo | **Giống** | 4 khoá chung, mặc định bật. | đã đọc code |
| N2 | Nhãn công tắc thông báo | **Giống trên màn, khác trong API** | API trả nhãn riêng, nhưng trang web bỏ qua nhãn đó và dùng nhãn của bot. | đã đọc code |
| N3 | Nút "Tắt" ngay trong tin báo | **Chỉ bot** | | đã đọc code |
| N4 | Công tắc nhắc việc mới | **Giống (chưa có)** | Theo kế hoạch nhắc việc Q6. | đã đọc code |
| N5 | Nút "Menu" ở `/thongbao` và `/moi` | **Chỉ bot (nút chết)** | Nút gửi lệnh `menu:main`, nhưng bot không có nhánh xử lý lệnh này. | đã đọc code |
| G1 | Gửi yêu cầu nâng cấp | **Chỉ bot (giao diện)** | Web bảo môi giới dùng `/premium` trong bot. | đã đọc code |
| G2 | Yêu cầu nâng cấp đang chờ, hiện trên web | **Khác (lỗi web)** | Web đọc khoá "tier", nhưng cột trong dữ liệu là "tier_requested" (`api_clients_deals.py:56` ↔ `db/core.py:205`). Vì vậy tên gói bị rỗng. | đã xác minh |
| G3 | Bảng gói và cách chuyển khoản | **Khác** | Hai bên cùng giá. Bot có 3 thẻ gói kèm quyền lợi và thông tin chuyển khoản. Web có 2 gói, quyền lợi rỗng, không có thông tin chuyển khoản. | đã đọc code |
| G4 | Ai được xin gói nào | **Khác** | Web nhận mọi yêu cầu: chạy thử người đang dùng gói Max xin gói Pro, nhận 200. Nút "Tôi đã chuyển khoản" của bot không gắn gói, và mặc định là Pro. Cả hai chặn yêu cầu chờ trùng. | đã xác minh (web) |
| G5 | Báo admin | **Giống về nội dung** | Bot nhắn thẳng cho admin; web đi qua hàng đợi. Cùng lệnh duyệt. | đã đọc code |
| R1 | Số giới thiệu | **Giống** | Cùng hàm, cùng đường dẫn. | đã đọc code |
| R2 | Lối vào trang giới thiệu | **Khác** | Bot chỉ có lệnh `/moi`. Web có một thẻ trong hồ sơ. Trang riêng ghi trong bản đồ điều hướng chưa có. | đã đọc code |
| H1 | Bản tin buổi sáng | **Chỉ web (trang chính)** | Script bản tin của bot chỉ in ra màn hình, không được lên lịch. | đã đọc code |
| H2 | Định nghĩa của "Hôm nay" | **Khác** | Căn cần làm mới: web đếm 4 trạng thái trong 7 ngày, ra 3 căn; bot đếm căn đã đăng quá 14 ngày, ra 1 căn. Khách cần theo dõi: xem C29. Lịch trong ngày: hai bên giống nhau. | đã xác minh |
| H3 | Số đếm trên menu | **Chỉ web** | Số yêu cầu liên môi giới trên trang chính đếm sai, vì gồm cả yêu cầu đã đóng và yêu cầu của chính mình (X7, X8). | đã xác minh |

---

## 7. Xếp hạng chênh lệch

### 7.1 Mười chỗ cần sửa trước (kèm nơi đặt hàm chung)

Thứ tự xếp theo: môi giới thấy ngay, hoặc dữ liệu bị sai lệch giữa hai bên.

1. **Ghép khách với căn ra hai kết quả khác nhau** (C1-C5, C10, X4, X14). Cùng một khách,
   bot và web gợi ý căn khác nhau, thứ tự khác nhau. Bot còn đánh rơi căn tốt nhất. Đây trái
   với quyết định Q4 (api-coverage §7).
   *Nơi sửa:* một hàm ghép chung đặt cạnh `feat_match.filter_hard_criteria` + `score_match`
   + `freshness_info` (chưa có hàm nào gói ba bước này; gợi ý tên `client_matches(broker_id,
   client, include_stale, limit)`). Hàm `_match_hits_content` của bot,
   `api.get_client_matches`, bước giữ chỗ `_responder_candidates` và
   `notify_matching_brokers` cùng gọi hàm đó.
2. **Liên môi giới mất chỗ và mất tin báo** (X3, X6, X7, X8, X11). Chỉ dùng được 2/3 chỗ.
   Nhả chỗ trên web không có tác dụng. Người đăng yêu cầu không bao giờ biết có đề xuất.
   Yêu cầu đã đóng vẫn nhận đề xuất.
   *Nơi sửa:* `db/match.py`. Cụ thể: đếm chỗ chỉ theo dữ liệu (bỏ danh sách trong bộ nhớ ở
   `feat_match.on_group_reply`); `list_open_xbroker_requests` lọc theo trạng thái và loại yêu
   cầu của chính mình; `submit_propose` xếp tin báo `propose_submitted` và từ chối yêu cầu đã
   đóng; một hàm chung `can_propose` kiểm cả nợ phí lẫn lệnh cấm.
3. **Tổng hoa hồng tháng: bot 72tr, web 10tr trên cùng dữ liệu** (D12, D13).
   *Nơi sửa:* một hàm tóm tắt tháng trong `db/deals.py`, dùng chung cho
   `feat_deals._send_commission` và `list_deals_api`, với cùng nhãn và cùng mốc cuối tháng.
4. **Căn đã xoá hoặc căn của người khác lọt vào đường ghi** (V5, D6, S3, T3, T4, L21, L26,
   L35). Trái quyết định 18/10 #3, ở cả hai bên.
   *Nơi sửa:* một luật "căn dùng được" mở rộng từ `db/ownership.owner_of`, gọi trong
   `write_core.schedule_viewing`, `write_core.record_deal`, lối "gửi 1 căn" của bot
   (`feat_clients` client:send), `resolve_context` của mẫu tin, `db.update_listing_field`
   và nút đổi trạng thái của bot.
5. **"Gửi cho khách" là hai việc khác nhau** (S1, S2, S5, S8, C30). Bot ghi hồ sơ khách và
   bắt buộc gói Pro, tối đa 4 căn. Web không ghi gì vào hồ sơ khách, cho 3 lượt thử và không
   giới hạn số căn.
   *Nơi sửa:* `record_sent_to_client` tách ra từ `s2c_sent`, được `api.create_share` gọi
   khi có khách (đặc tả M8). Thêm một cổng chung (gói + lượt thử + tối đa 4 + câu báo tiếng
   Việt) cho `bot.py:1174` và `api.create_share`. Chủ dự án cần chọn chính sách lượt thử.
6. **Làm mới tin: chống làm mới ảo chỉ có ở web** (L27, L28). Bot đẩy ngày tạo lên, bỏ qua
   nhật ký làm mới và kiểm tốc độ.
   *Nơi sửa:* dùng `db.refresh_listing` cho cả 4 lối của bot (`feat_listings`, `feat_refresh`,
   `feat_stale`) thay cho `db.touch_listing`.
7. **Thêm ảnh và kiểm trùng** (L4, L5, L7, L8, L17). Bot báo "đã lưu" khi căn vẫn chờ. Căn đã
   thuê được đăng lại. Kiểm trùng bị bỏ qua. Quét trùng bằng ảnh không chạy trên máy này.
   *Nơi sửa:* `write_core.submit_listing` (một luật thiếu ảnh và một kiểm trùng cho cả hai
   bên, trả kết quả cho bot hiển thị); một hàm gắn ảnh trong `write_core`, chỉ nhận căn nháp
   hoặc chờ bổ sung; `photos.upload_listing_photos` trả mã ảnh kể cả khi tải lên hỏng.
8. **Lịch xem: giờ đã qua, số căn** (V2, V3, V4). Bot lưu lịch đã qua 28 giờ, web không giới
   hạn số căn.
   *Nơi sửa:* chuyển phần kiểm giờ trong `create_viewing_api` vào
   `write_core.schedule_viewing`, thêm giới hạn số căn ở đó. Sửa `db.client_viewings` để
   hiện lịch không có căn.
9. **Deal: ngày tương lai, mã lỗi sai, số dưới 1.000** (D1, D2, D4).
   *Nơi sửa:* kiểm ngày tương lai trong `db.create_deal`; `write_core.record_deal` trả "không
   tìm thấy" khi khách không phải của mình; `feat_deals._handle_add_deal` chuyển số dưới
   1.000 cho hàm ghi để hỏi "ý anh là X triệu?".
10. **Cổng gói, tài khoản bị khoá, giới hạn tần suất** (V17, D15, C7, L9, L10, T7). Web không
    chặn gói Pro cho danh sách lịch và deal (Q10). Môi giới bị khoá vẫn thêm căn trên web. Có
    ba mức giới hạn số tin mỗi giờ.
    *Nơi sửa:* một lớp chặn ở route máy chủ cho gói, dùng cùng bảng `FEATURE_TIER`; một hàm
    kiểm khoá + tần suất trong `write_core`, được mọi lối thêm căn gọi.

Ngay sau mười mục trên: tên hiển thị đọc hai cột khác nhau và route hồ sơ không kiểm dữ liệu
(P2, P3, nơi sửa: một hàm cập nhật liên hệ môi giới dùng chung); "khách cần theo dõi" và
"căn cần làm mới" có hai định nghĩa (C29, H2, nơi sửa: một hàm `today_summary` trong `db/`);
tên gói đang chờ bị rỗng (G2, sửa một dòng trong `premium_status_api`); mẫu tin điền căn xem
gần nhất (T2, Q3, nơi sửa: `resolve_context` dùng chung).

### 7.2 Môi giới sẽ thấy ngay

C1-C5 (gợi ý căn khác nhau), D12 (tổng tiền khác nhau), X3/X6 (hết chỗ, không ai báo), L5 (bot
báo đã lưu mà tin chưa đăng), L16 (điểm chất lượng 60 ở bot, 25 ở web), L33 (lọc "còn trống" ra
0 trên web), P3 (đổi tên không thấy trên web), S6 (mã lỗi tiếng Anh), C13 (câu báo lỗi sai
trường), V4 (lịch tạo trên web biến mất trong hồ sơ khách), S13 (chép link đã huỷ), G2 (tên gói
rỗng).

### 7.3 Làm dữ liệu lệch nhau giữa hai bên

S8/C30 (hồ sơ khách chỉ được cập nhật khi gửi từ bot), L27 (nhật ký làm mới chỉ có từ web),
L7/L25 (số căn được duyệt bị đếm thừa, ảnh hưởng thưởng giới thiệu), V5/D6 (căn đã xoá hoặc
của người khác trong lịch và deal), D2 (deal có ngày tương lai qua hàm chung), D4 (deal sai mã
lỗi), L13 (ai đổi trạng thái ghi sai), L19 (xoá số điện thoại mà không đánh dấu còn thiếu),
V15 (huỷ lịch xoá mất dấu vết), C12 (khách không tên), X10 (hạn chung cho cả yêu cầu).

### 7.4 Khác có chủ ý, nên giữ (dẫn quyết định)

- L2: bot hỏi lại, web báo đỏ từng ô (listing-quality §2.1).
- L4 phía web: căn web chờ ảnh (quyết định 8.2). Phía bot đăng 0 ảnh thì không có quyết định nào.
- L6: web cứ lưu, quét trùng bằng ảnh sau (18/10 #2). **Nhưng lưới quét ảnh không chạy (L8),
  nên quyết định này hiện không có tác dụng.**
- L12: dấu vân nội dung khác nhau, đã ghi nhận ở W1.
- L24, P1, G1, L29: web chỉ đọc hoặc chưa nối, theo phạm vi 18/10 #1.
- X2: giữ chỗ chỉ trong bot (Q12 = B).
- D18: trả phí qua bot (Q1, W6).
- C15: không chặn khách trùng theo nội dung (api-writes W3).
- C19: web sửa từng trường (W4).
- V4 phía web: lịch không bắt buộc có căn (Q4). Ở đây bot đang chặt hơn quyết định.

## 8. Bốn điều đã biết: kết quả xác nhận

| Điều đã biết | Kết quả |
|---|---|
| Mẫu tin điền căn xem gần nhất chỉ ở bot | **Đúng** (T2, đã xác minh). |
| Mẫu tin trên web dùng được căn đã xoá | **Đúng, và bot cũng vậy** (T3, đã xác minh). Thêm một điều mới: bot điền được cả căn của người khác (T4). |
| Ngày chốt tương lai chỉ bị chặn ở route web | **Đúng** (D2, đã xác minh). Hàm ghi dùng chung nhận ngày chốt 3 ngày tới. |
| Người giữ chỗ bị 404 trên web | **Đã sửa trong cây đang làm** (X1, 3 bài đạt). Nhưng có thêm X3: chỉ dùng được 2/3 chỗ, và nhả chỗ không giải phóng gì. |

## 9. Chưa kiểm

- Chạy trên Telegram thật hoặc trình duyệt thật.
- Telegram có chặn dữ liệu nút giả mạo không (ảnh hưởng L20, V5 phía bot).
- Lịch xem và deal ra sao khi khách bị xoá (C23).
- Đi qua đủ lớp HTTP với khoá chống gửi lặp (các phép chạy gọi thẳng hàm API).
- So nội dung trang trợ giúp của web với lời trợ giúp của bot.
- Thư mục lồng `TrueNestAssistant\TrueNestAssistant\` có bản bot cũ. Chưa kiểm có ai nạp nó không.
- Bảng này không phải một lượt quét cạn: mỗi nhóm do một lượt đọc riêng làm. Có thể còn chỗ
  khác chưa ai nghĩ tới.
