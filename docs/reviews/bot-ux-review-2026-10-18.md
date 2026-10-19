# Rà soát trải nghiệm bot Linh so với mini app (18/10/2026)

Người viết: phiên review UX, chỉ đọc code. Không sửa tệp nào ngoài tệp này, không chạy bot, không mở cơ sở dữ liệu.

Nhãn dùng trong tài liệu:
- **[đã xác minh]**: đã đọc code (ghi tệp:dòng) hoặc đã chạy script đếm trên code thật.
- **[nghi ngờ có căn cứ]**: suy ra từ code và tài liệu, chưa chạy trên Telegram thật.
- **[chưa kiểm]**: chưa ai đo, kể cả tôi.
- **[nguồn]**: trang core.telegram.org/bots/api, đọc qua công cụ trích ngày 18/10/2026.

Chuẩn đối chiếu: `CLAUDE.md` của repo (mục Thiết kế giao diện, luật A3), `docs/design/navigation-2026-10-17.md`, và quyết định 18/10/2026 chưa có trong code: trang mở app gồm phần Hôm nay tối đa 3 dòng + 5 mục lớn **Dashboard / Quản lý căn / Quản lý khách / Hồ sơ / Cài đặt**; Lịch xem và Deal/hoa hồng nằm trong Quản lý khách; Trang đã chia sẻ và Bài đăng sẵn nằm trong Quản lý căn; Liên kết broker và Công cụ nằm trong Hồ sơ.

Lưu ý: repo có một bản sao cũ trong thư mục con `TrueNestAssistant/` (bot cũ, ít lệnh hơn). `start-all.ps1` chạy `bot.py` ở gốc repo (`start-all.ps1:36`) [đã xác minh]; mọi số trong tài liệu này lấy từ bản ở gốc repo.

---

## 0. Tóm tắt

**Câu chủ dự án nói ("bot chỉ trả về nhiều nút menu cùng lúc") là đúng, và đo được:**

1. Menu chính có **11 nút trên 6 hàng** [đã xác minh `utils.py:33-46`]. Bot gắn nguyên menu 11 nút này vào **khoảng 185 chỗ** trong code (đếm các dòng nhắc tới bàn phím menu, không tính dòng import) [đã xác minh, đếm bằng tìm chữ trên 15 tệp]. Phần lớn là sau một việc vừa xong hoặc khi báo lỗi: đặt lịch xong, huỷ lịch, "phiên đặt lịch hết hạn", "tin này không còn nữa", lịch trống... Người dùng làm xong một việc là lại thấy bức tường 11 nút, thay vì một bước tiếp theo hợp lý.
2. Trên **40 màn bot tiêu biểu** tôi kiểm kê: trung bình **6,2 nút/màn**, trung vị 4; **16/40 màn có hơn 6 nút**. Màn nhiều nút nhất: tin **nhắc căn cũ** (tự gửi lúc 10 giờ sáng) **33 nút / 13 hàng**; **danh sách khách 23–24 nút / 10 hàng**, trong đó **một hàng có 10 nút lọc trạng thái** nằm chen nhau.
3. Bot **không đăng ký menu lệnh** (không có lệnh đặt danh sách lệnh, không đặt nút menu cạnh ô chat) [đã xác minh: `bot.py:1453-1496` không có bước khởi tạo nào làm việc này]. Bot nhận **22 lệnh gõ tay** [đã xác minh `bot.py:1462-1485`], trong đó `/thongbao` (cài đặt thông báo), `/shares`, `/moi` **không xuất hiện trong Hướng dẫn** [đã xác minh `bot.py:118-166`].
4. Bot và mini app **không cùng một cây điều hướng**: menu bot là 11 nút ngang hàng, tên khác app ("Khách hàng" / "Khách", "Premium" / "Hồ sơ và gói dịch vụ", "Gợi ý tin" / "Căn hợp với khách", "Xóa khách" / "Huỷ khách"). Nút "🏠 Quản lý căn" thật ra **mở trang chính của mini app**, không mở danh sách căn [đã xác minh `utils.py:35-36`, `utils.py:22-30`].
5. **Đổi cài đặt thông báo không có đường bấm nào từ menu bot**; chỉ gõ `/thongbao`. Đặt lịch xem từ màn Lịch xem cũng không có nút thêm.

**5 vấn đề lớn nhất** (chi tiết ở mục 3–5):

| # | Vấn đề | Người dùng thấy gì | Nhãn |
|---|---|---|---|
| 1 | Menu 11 nút làm "câu trả lời mặc định" ở ~185 chỗ | Xong việc nào cũng hiện lại 11 nút, không có bước tiếp theo | đã xác minh |
| 2 | Màn danh sách và chi tiết nhồi nút (khách 23–24, căn 13–15, chi tiết khách 10, chi tiết căn 10–11, sửa căn 14, nhắc căn cũ 33) | Cuộn mới thấy hết nút; một hàng 10 nút lọc chữ bị ép rất hẹp | đã xác minh số nút; hiển thị trên máy: chưa kiểm |
| 3 | Cây điều hướng và tên gọi khác mini app | Cùng một việc, bot gọi một tên, app gọi tên khác; nút "Quản lý căn" mở trang chính | đã xác minh |
| 4 | Việc thường dùng ở bot tốn 3–7 chạm (app 1–2) và có việc không có đường bấm (cài đặt thông báo, xem chi tiết căn ngay trong chat) | Phải nhớ lệnh gõ tay hoặc đi vòng | đã xác minh đường đi theo code |
| 5 | "Hôm nay" của bot và của app đếm khác nhau | Bản tin sáng nói "3 khách cần follow-up" trong khi trang chính app có thể hiện 7 | đã xác minh luật đếm khác nhau; con số thật: chưa kiểm |

Ngoài ra có **hai lỗi kỹ thuật phát hiện dọc đường** (mục 5): dữ liệu nút sửa căn có thể dài 66–67 byte (Telegram chỉ cho 64), và một tin trả lời trong nhóm gắn nút mở mini app (Telegram chỉ cho trong chat riêng).

---

## 1. Cách đo

- Lần theo **handler đăng ký thật** trong `bot.py:1459-1493` (22 lệnh, 1 bộ xử lý mọi nút bấm `on_callback` ở `bot.py:963`, 1 bộ xử lý trả lời trong nhóm, 1 cho chữ, 1 cho ảnh), rồi đọc từng hàm dựng bàn phím.
- Script AST tự viết (chạy `python -I -X utf8`, chỉ đọc mã nguồn, không import code dự án) liệt kê mọi lời gọi tạo nút inline trong 37 tệp `.py` ở gốc repo: **448 chỗ tạo nút trong 145 hàm** [đã xác minh]. Script ở thư mục tạm của phiên, không nằm trong repo.
- **Không có bàn phím trả lời (reply keyboard) nào** trong code: không có nút bàn phím thường, không gỡ bàn phím [đã xác minh: tìm chữ trên toàn repo, chỉ có bàn phím inline].
- Nút mở mini app: **10 chỗ** (mục 2.3).
- Một "màn" = một tin bot gửi hoặc sửa, kèm bàn phím của nó. Với màn có số nút thay đổi theo dữ liệu, tôi ghi cả trường hợp tiêu biểu (giả định: 5 khách/trang, 3 deal, 3 lịch...) và trường hợp lớn nhất. Trường hợp tiêu biểu là **[giả định]**; DB thật chưa được mở.
- Đếm "chạm" theo cùng quy ước với `navigation-2026-10-17.md` mục 3.1: số lần bấm để màn của hành động hiện ra. Ở bot tính từ tin `/start` (người dùng cũ, đã xem hết lời gợi ý lần đầu, gói Pro).

---

## 2. Kiểm kê

### 2.1 Lệnh và nút menu cạnh ô chat

| Hạng mục | Hiện trạng | Nhãn |
|---|---|---|
| Danh sách lệnh hiện khi gõ `/` | Code **không đặt**. Có thể đã đặt tay trong BotFather | đã xác minh phần code; phần BotFather: chưa kiểm |
| Nút menu cạnh ô chat (mở mini app) | Code **không đặt** | đã xác minh phần code; BotFather: chưa kiểm |
| Lệnh đăng ký | 22: `start, menu, help, contacts, phone, edit, clients, viewings, templates, commission, premium, approve, testtier, matchstats, metrics, deallog, baocao, shares, skip, huy, thongbao, moi` (`bot.py:1462-1485`) | đã xác minh |
| Lệnh có trong Hướng dẫn | 10: viewings, templates, commission, premium, menu, edit, clients, help, contacts, phone (`bot.py:143-165`) | đã xác minh |
| Lệnh người dùng thường có mà không được giới thiệu | `/thongbao` (cài đặt thông báo), `/shares` (trang đã chia sẻ), `/moi` (mời bạn), `/huy`, `/skip`. Chỗ duy nhất nhắc `/thongbao` là câu sau khi tắt một thông báo: "Bật lại bằng /thongbao nhé" (`feat_notify.py:61`) | đã xác minh |

### 2.2 Các màn chính

Cột "Nút / hàng" là tiêu biểu; ngoặc là lớn nhất khi khác.

| # | Màn (người dùng thấy) | Tệp:dòng | Chữ của tin (rút gọn) | Nút / hàng | Nhãn nút | Mở mini app? |
|---|---|---|---|---|---|---|
| 1 | Menu chính (`/menu`, mọi nút "⬅️ Menu") | `utils.py:33-46`, `bot.py:321-346` | "Anh cần gì ạ?" | **11 / 6** | Nhập căn cho thuê mới · Quản lý căn · Khách hàng · Viết bài đăng từ căn đã có · Lịch xem · Liên kết broker · Hoa hồng · Mẫu tin nhắn · Premium · Hồ sơ · Hướng dẫn | 1 nút: "Quản lý căn" → `/v2/` (trang chính, không phải danh sách căn) |
| 2 | `/start` người dùng cũ | `bot.py:195-222` | Giới thiệu dài ~14 dòng, có "Gói Pro 99k/tháng", "sáng/trưa/tối em báo cáo"; có thể kèm tin thứ hai hỏi SĐT (1 nút "Bỏ qua") | 11 / 6 (+1) | như menu chính | như trên |
| 3 | Làm quen người mới, 3 bước | `bot.py:227-294` | Xưng hô → SĐT → "điểm uy tín" | 2 → 1 → 2 | Anh · Chị → Bỏ qua → Gửi tin đầu tiên · Menu | không |
| 4 | Lời gợi ý lần đầu mỗi mục (8 mục) | `bot.py:887-910`, `hints.py:65-74` | Giới thiệu tính năng | 2 / 2 | Bắt đầu → · Để sau | không. Thêm 1 chạm cho lần đầu vào mỗi mục |
| 5 | Hướng dẫn | `bot.py:332-358` | ~45 dòng chữ | 1 | Menu | không |
| 6 | Hồ sơ | `bot.py:361-372` | Điểm uy tín | 1 | Menu | không. Không có nút sửa liên hệ (chỉ có `/contacts`) |
| 7 | Danh sách khách | `feat_clients.py:189-252` | "Khách hàng (N)", 5 khách/trang | **23 / 10** (24 khi có cả trang trước và sau) | Hàng 1: **10 nút** lọc trạng thái (Tất cả, Mới, Đã gửi tin, Chờ chốt xem, Đã chốt xem, Đã xem, Đàm phán, Đã cọc, Đã kí HĐ, Đã thuê) · Hàng 2: 4 nút mức gấp · 5 nút "n. Chi tiết" · Thêm khách · Hoa hồng · ⬅️ ➡️ · Menu | không |
| 8 | Chi tiết khách (đang mở) | `feat_clients.py:1089-1119` | Tên, SĐT, nhu cầu, mức gấp, trạng thái, ghi chú, lịch sắp tới | **10 / 7** (khách đã huỷ: 2) | Gợi ý tin · Thêm ghi chú · Gửi tin cho khách 💎 · Đặt lịch xem · Mẫu tin nhắn · Yêu cầu đã đăng · Đổi trạng thái · Sửa · Xóa khách · Danh sách | không |
| 9 | Thêm khách: chọn cách | `feat_clients.py:423-441` | "Anh đã có thông tin khách viết sẵn chưa ạ?" | 3 / 3 | Có, em gửi luôn · Chưa, hỏi từng câu · Quay lại | không |
| 10 | Thêm khách: xác nhận / sửa | `feat_clients.py:400-418` | Tóm tắt khách | 3; sửa: 7 | Đúng rồi, tìm tin · Có chỗ chưa đúng · Hủy / Tên · SĐT · Phòng · Ngân sách · Khu vực · Độ gấp · Quay lại | không |
| 11 | Sau khi lưu khách | `feat_clients.py:697-703` | Đã lưu khách | 4 / 4 | Tìm tin phù hợp · Xem khách · Thêm khách khác · Menu | không |
| 12 | Danh sách căn trong chat | `feat_listings.py:156-242` | "Tin của anh (N)", 5 căn/trang | **13 / 9** (15 khi có lọc và hai chiều trang) | Tất cả · Đang trống · Không còn trống · PN · Giá · Khu vực · 5 "n. Chi tiết" · (Xóa hết lọc) · ⬅️ ➡️ · Menu | không. **Không có nút nào ở menu chính dẫn tới đây** (xem 3.3) |
| 13 | Chi tiết căn | `feat_listings.py:311-391` | Tiêu đề, ảnh, lượt xem, trạng thái, độ đầy đủ | **10 / 8** (11/9 khi căn quá 30 ngày) | (Làm mới tin) · Đã cho thuê · Đàm phán · Đã cọc · Sửa tin · Khách hợp với căn này · Đặt lịch xem · Xem ảnh · Thêm ảnh · Xoá tin · Danh sách | không |
| 14 | Sửa căn: chọn trường | `feat_listings.py:769-787` | "Anh muốn sửa gì?" | **14 / 14** | 12 trường (Giá thuê, SĐT, Mô tả, Số phòng ngủ, Diện tích, Địa chỉ/Khu vực, Nội thất, Thú cưng, Loại nhà, Số phòng tắm, Số tháng cọc, Ngày trống) · Hủy · **Sửa đầy đủ trong ứng dụng** | 1 nút → `/v2/listings/<id>/edit` |
| 15 | Nhập căn: chọn cách | `feat_intake.py:114-116` | | 2 / 2 | Nhập từ đầu (em hỏi từng bước) · Nhập từ tin có sẵn | không |
| 16 | Xác nhận tóm tắt căn | `utils.py:816-827` | Tóm tắt bóc từ tin, "Đúng hết chưa anh?" | 2 / 2 | Đúng rồi, lưu tin · Sửa | không |
| 17 | Sau khi lưu căn | `feat_intake.py:594-598` | "Đã lưu ✅ (…) Nhập tiếp căn nữa không?" | 2 / 2 (+ tin mẹo có **menu 11 nút** ở căn thứ 1 và thứ 5, `feat_intake.py:603-608`) | Nhập tiếp · Xong | không |
| 18 | Xong lô nhập | `feat_intake.py:659-682` | "Xong! Đã nhập N căn ✅" | 2 / 2 | **Xem trong web app** · Menu | 1 nút → `/v2/listings?ids=…` |
| 19 | Hoa hồng | `feat_deals.py:92-125` | Tổng tháng, phí sàn, từng deal | 7 / 6 với 3 deal (số deal + 4) | "Sửa / xoá deal" × số deal · Thêm deal mới · Tháng trước · Tháng này · Menu | không |
| 20 | Sửa một deal | `feat_deals.py:186-195` | | 5 / 5 | Số tiền · Ngày · Ghi chú · Xoá deal · Quay lại | không |
| 21 | Lịch xem | `feat_viewings.py:487-523` | Lịch sắp tới (tối đa 20), lịch chưa có feedback | 7 / 5 với 3 lịch (1 chờ xác nhận) + 1 chưa feedback; tối đa 20 lịch × 3 nút + feedback + 1 | Xác nhận · Đổi giờ · Từ chối (lịch khách đặt) · Hủy lịch · Nhập feedback · Menu. **Không có nút "Đặt lịch xem"**. Lịch trống: menu 11 nút | không |
| 22 | Gói dịch vụ (`/premium`, nút Premium) | `feat_premium.py:65-107` | Ba thẻ gói, thông tin chuyển khoản | 3 (Free) / 2 (Pro) / 1 (Max) | Đăng ký Pro · Đăng ký Max · Menu | không |
| 23 | Cổng nâng cấp khi chạm tính năng trả phí | `feat_premium.py:48-62` | | 2 / 2 | Xem các gói · Menu | không |
| 24 | Cài đặt thông báo (`/thongbao`) | `feat_notify.py:18-44` | 7 loại thông báo, Bật/Tắt | 8 / 8 | 7 công tắc · Menu | không |
| 25 | Bản tin sáng (8–10 giờ) | `feat_remind_digests.py:63-86` | "Chào buổi sáng", lịch hôm nay, số khách cần follow-up, số tin cũ, việc tồn hôm qua | 1 + số việc tồn (tối đa 11 việc tồn từ bản tin tối) | việc tồn · Tắt loại này | **không** |
| 26 | Bản tin trưa (12–13:30) | `feat_remind_digests.py:89-111` | | 1 | Tắt loại này | không |
| 27 | Bản tin tối (21–22:30) | `feat_remind_digests.py:114-144` | Đã làm / Chưa xong | 3 / 2 | Làm luôn · Để mai · Tắt loại này | không |
| 28 | Nhắc trước giờ xem | `feat_remind_viewings.py:56-58` | | 2 / 2 | Xem lịch · Tắt loại này | không |
| 29 | Hỏi kết quả buổi xem | `feat_remind_viewings.py:61-67` | "Khách phản ứng thế nào ạ?" | 4 / 3 | Đã xem · Khách không đến · Huỷ lịch · Tắt loại này | không |
| 30 | Nhắc việc khách tồn (9:30) | `feat_remind_backlog.py:57-87` | "Anh có vài việc khách hàng cần xử lý" | số dòng + 1 (chưa thấy giới hạn số dòng) | Gửi tin / Nhắc khách / Xem phản hồi / Mở khách · Tắt loại này | không |
| 31 | **Nhắc căn cũ (10:00)** | `feat_remind_backlog.py:90-105`, `feat_stale.py:68-104` | "Anh có N tin cũ cần cập nhật", 10 căn/trang | **33 / 13** khi ≥ 11 căn cũ | Mỗi căn 3 nút "n ✅", "n ❌", "n ❓" · Xem thêm 10 tin · Menu · Tắt loại này | không |
| 32 | Mẫu tin nhắn | `feat_templates.py:46-64` | | 4 mẫu sẵn + số mẫu riêng + 2 (8 với 2 mẫu riêng) | Chào khách mới · Báo giá · Hẹn xem nhà · Thương lượng · mẫu riêng · Thêm mẫu mới · Menu | không |
| 33 | Gửi tin cho khách: chọn căn | `feat_sendclient.py:227-232` | | số căn + 2 | căn (bật/tắt) · Xong, tạo tin nhắn · Quay lại | không |
| 34 | Gửi tin cho khách: tin đã soạn | `feat_sendclient.py:479-485` | Đoạn tin để copy | 4 / 4 | Copy tin nhắn · Đã gửi cho khách · Đổi ngôn ngữ · Chọn lại | không |
| 35 | Căn hợp với khách ("Gợi ý tin") | `feat_clients.py:1550-1557` | | số kết quả + 2 | "n. Gửi cho khách" · Xem khách · Menu | không |
| 36 | Viết bài: chọn ngôn ngữ / xem bài | `feat_write.py:677-683`, `feat_write.py:429-449` | | 7 / 6 với 2 ngôn ngữ | Việt · Anh · Hàn · Trung · Nga · Tất cả · Chọn căn khác / ngôn ngữ · Copy · Sửa · Viết thêm ngôn ngữ · Chọn căn khác | không |
| 37 | Thông báo khách đặt lịch qua trang chia sẻ | `feat_notify.py:205-216` | | 4 / 2 | Xác nhận · Đổi giờ · Từ chối · **Xem chi tiết** | 1 nút → `/v2/shares` |
| 38 | Nhắc tin chất lượng thấp / tin cũ | `feat_notify.py:99-104`, `feat_notify.py:248-250` | | 1 | **Bổ sung ngay** · **Cập nhật trong web app** | → `/v2/listings/<id>`; → `/v2/` (trang chính) |
| 39 | Yêu cầu liên broker tới broker khác | `feat_match.py:677-681` | | 2 | **Đề xuất ngay** · Tắt thông báo loại này | → `/v2/xbroker/<id>` |
| 40 | Tìm căn bằng câu hỏi (gói Pro) | `feat_listings.py:97-110` | Kết quả tìm | 2 mỗi căn + 1 | **Mở** · "n. Chi tiết" · Menu | "Mở" → `/v2/listings/<id>` |

### 2.3 Mười chỗ mở mini app

| Nút | Tệp:dòng | Tới trang | Trang tồn tại trong router? |
|---|---|---|---|
| 🏠 Quản lý căn (menu chính) | `utils.py:35` | `/v2/` (trang chính) | có |
| 📱 Mở (kết quả tìm) | `feat_listings.py:102` | `/v2/listings/<id>` | có (`pages-listings.js:335`) |
| Sửa đầy đủ trong ứng dụng | `feat_listings.py:783` | `/v2/listings/<id>/edit` | có (`pages-forms.js:240`) |
| 📱 Xem trong web app (xong lô nhập) | `feat_intake.py:676` | `/v2/listings?ids=…` | có route `/listings`; lọc theo `ids` [chưa kiểm] |
| 📱 Chọn tin đề xuất (tin riêng sau khi giữ chỗ) | `feat_match.py:565` | trang đề xuất | có |
| 📱 Đề xuất ngay | `feat_match.py:677` | `/v2/xbroker/<id>` | có (`pages-more.js:415`) |
| 🔗 Mở match liên broker | `feat_match.py:977` | `/v2/xbroker` | có, nhưng nút này gửi **trong nhóm** (mục 5.2) |
| ✏️ Bổ sung ngay | `feat_notify.py:99` | `/v2/listings/<id>` | có |
| 👀 Xem chi tiết (khách đặt lịch) | `feat_notify.py:215` | `/v2/shares` | có (`pages-lists.js:450`) |
| 🔄 Cập nhật trong web app (tin cũ) | `feat_notify.py:248` | `/v2/` | có, nhưng tới trang chính chứ không tới căn cần cập nhật |

Đếm lời gọi có `web_app` trong code: 10 (`utils.py:36`, `feat_listings.py:104`, `:785`, `feat_intake.py:678`, `feat_match.py:566`, `:679`, `:979`, `feat_notify.py:101`, `:215`, `:250`) [đã xác minh]. Không chỗ nào dùng mã `startapp`; tất cả dùng URL `/v2/...` trực tiếp [đã xác minh].

---

## 3. Số đo

### 3.1 Số nút

| Chỉ số | Giá trị | Nhãn |
|---|---|---|
| Chỗ tạo nút trong code | 448 lời gọi trong 145 hàm | đã xác minh (script) |
| Màn kiểm kê | 40 | đã xác minh danh sách; số nút tiêu biểu dùng giả định ở mục 1 |
| Tổng nút trên 40 màn (tiêu biểu) | 247 | đã xác minh phép cộng (script) |
| Trung bình / trung vị | **6,2 / 4** nút mỗi màn | như trên |
| Màn > 6 nút | **16 / 40** | như trên |
| Màn ≤ 3 nút | 18 / 40 | như trên |
| Màn lớn nhất | Nhắc căn cũ **33 nút / 13 hàng**; danh sách khách 23–24 / 10; sửa căn 14 / 14; danh sách căn 13–15; menu chính 11 | đã xác minh |
| Hàng dài nhất | **10 nút** (lọc trạng thái khách, `feat_clients.py:201-207`) | đã xác minh |
| Chỗ trả lời bằng menu 11 nút | khoảng **185** dòng (không tính import) | đã xác minh bằng tìm chữ; vài dòng có thể là chú thích [chưa lọc tay từng dòng] |

### 3.2 Nút trùng chức năng hoặc trùng tên mà khác nghĩa

| Hiện tượng | Đếm | Nhãn |
|---|---|---|
| Nút tự vẽ "⬅️ Menu" | 25 chỗ | đã xác minh |
| Nút "Quay lại" / "Danh sách" | 40 chỗ | đã xác minh |
| Nút "Hủy/Huỷ" (hai cách viết lẫn lộn) | 31 chỗ | đã xác minh |
| "💰 Hoa hồng" xuất hiện ở menu chính **và** danh sách khách (`feat_clients.py:234`) **và** 4 màn sau khi sửa/xoá deal | 6 chỗ | đã xác minh |
| "📅 Đặt lịch xem" ở chi tiết khách và chi tiết căn, nhưng **không có** ở màn Lịch xem | 2 chỗ | đã xác minh |
| Chữ "**Gửi tin**" mang **5 nghĩa khác nhau**: "Gửi tin đầu tiên" = nhập căn (`bot.py:285`); "Gửi tin cho khách" = soạn tin gửi khách (`feat_clients.py:1103`); "Gửi tin" trong nhắc việc = mở gợi ý căn (`feat_remind_backlog.py:31`); "Gửi tin khác" trong viết bài = viết bài cho căn khác (`feat_write.py:727`); "Gửi tin khác" sau khi khách không ưng = chọn lại căn (`feat_sendclient.py:606`) | 5 nghĩa | đã xác minh |
| Bot gọi căn là "**tin**" | 36 nhãn nút có chữ "tin" (gồm cả "tin nhắn") so với 12 nhãn có chữ "căn". Mini app dùng "căn" | đã xác minh (script) |

### 3.3 Số chạm tới việc thường dùng

Bot: tính từ tin `/start` có menu. App: tính từ lúc app mở (trang chính hiện tại trong `pages-hub.js:100-157`); từ chat phải cộng 1 chạm để mở app.

| Việc | Bot: đường đi | Bot: chạm | App: đường đi | App: chạm | Nhãn |
|---|---|---|---|---|---|
| Thêm căn | Gửi thẳng chữ + ảnh vào chat; hoặc Nhập căn cho thuê mới → chọn cách | **0** (gõ) / 2 | Lối tắt "Thêm căn" | 1 | đã xác minh |
| Thêm khách | Khách hàng → Thêm khách → chọn cách | **3** (lần đầu 4 vì lời gợi ý) | Lối tắt "Thêm khách" | 1 | đã xác minh |
| Xem một căn | Trong chat: **không có đường từ menu** tới danh sách căn của bot (chỉ tới được qua tìm bằng câu hỏi gói Pro, `/edit`, hoặc nút "Mở tin của anh" ở màn gợi ý căn). Nút "Quản lý căn" mở app → Căn hộ → thẻ | ∞ trong chat / **3** qua app | Căn hộ → thẻ | 2 | đã xác minh |
| Gửi căn cho khách | Khách hàng → Chi tiết → Gợi ý tin → "1. Gửi cho khách" (ra đoạn chữ để copy); hoặc Gửi tin cho khách 💎 → chọn căn → Xong → ngôn ngữ (6) | **4** / 6 | Căn hộ → nút Chia sẻ trên thẻ (tạo trang `/s/<token>`) | 2 | đã xác minh |
| Đặt lịch xem | Khách hàng → Chi tiết → Đặt lịch xem (màn Lịch xem không có nút thêm) | **3** | Lối tắt "Đặt lịch xem" | 1 | đã xác minh |
| Xem hoa hồng | Hoa hồng | **1** (lần đầu 2) | Số nằm sẵn trên dòng Hoa hồng; mở trang | 0 / 1 | đã xác minh |
| Đổi cài đặt thông báo | **Không có nút**. Gõ `/thongbao` (không có trong Hướng dẫn) rồi bấm công tắc; hoặc Quản lý căn (mở app) → Hồ sơ → Cài đặt thông báo | ∞ bằng nút trong chat / 3 qua app | Hồ sơ và gói dịch vụ → Cài đặt thông báo | 2 | đã xác minh |

Kết luận đo: **4/7 việc ở bot vượt ngưỡng 2 chạm**, 2 việc không có đường bấm trong chat. Ở app hiện tại cả 7 việc ≤ 2 chạm.

---

## 4. So với mini app

### 4.1 Cấu trúc điều hướng

| | Bot hiện tại | Mini app hiện tại (code) | Mini app theo quyết định 18/10 (chưa có code) |
|---|---|---|---|
| Trang đầu | 11 nút ngang hàng, không có "Hôm nay" | Hôm nay (3 ô số) + 3 lối tắt + 10 dòng trong 3 cụm (`pages-hub.js:100-157`) | Hôm nay tối đa 3 dòng + 5 mục lớn |
| Độ sâu | Phẳng ở menu, rồi rất sâu trong khách (chi tiết khách → gợi ý → gửi → copy) | Trang chính → trang con → chi tiết | như trên |
| Quay lại | Nút tự vẽ "Menu", "Quay lại", "Danh sách" (65 chỗ) | Nút Quay lại của Telegram | như trên |
| Hành động chính | Không phân biệt; nút nào cũng như nhau | Đúng một nút chính do Telegram vẽ ở trang chi tiết/form | như trên |
| Sau khi xong việc | Thường là menu 11 nút | Nút chính đổi thành bước kế ("Xem khách", "Xem lịch xem") (`navigation-2026-10-17.md` mục 5) | như trên |

### 4.2 Tên gọi lệch nhau

| Việc | Bot gọi | App gọi (code) | Theo quyết định 18/10 | Nhãn |
|---|---|---|---|---|
| Kho căn | "Quản lý căn" (mở trang chính), "Tin của anh" | "Căn hộ" | Quản lý căn | đã xác minh |
| Khách | "Khách hàng" | "Khách" | Quản lý khách | đã xác minh |
| Căn hợp với khách | "Gợi ý tin", "Tìm tin phù hợp" | "Căn hợp với khách" | — | đã xác minh |
| Gửi căn cho khách | "Gửi tin cho khách 💎", "Gửi cho khách" | "Gửi cho khách", "Chia sẻ" | — | đã xác minh |
| Huỷ khách | "Xóa khách" → "Xóa luôn" (nhưng thực ra chuyển sang Đã huỷ, `feat_clients.py:1984-1991`) | "Huỷ khách" | — | đã xác minh; **chữ bot nói "xoá" mà hành vi là "huỷ"** |
| Gói | "Premium" | "Hồ sơ và gói dịch vụ", "Nâng cấp gói" | nằm trong Hồ sơ | đã xác minh |
| Hồ sơ | "Hồ sơ" (chỉ điểm uy tín) | "Hồ sơ và gói dịch vụ" (sửa hồ sơ, thông báo, gói, mời bạn) | Hồ sơ | đã xác minh |
| Bài đăng | "Viết bài đăng từ căn đã có" | "Bài đăng sẵn", "Bài đăng" | Bài đăng sẵn trong Quản lý căn | đã xác minh |
| Liên kết broker | "Liên kết broker" (nhưng mở danh sách yêu cầu theo khách) | "Liên kết broker" (yêu cầu từ broker khác) | nằm trong Hồ sơ | đã xác minh cùng tên; nội dung khác (bot: yêu cầu mình đã đăng; app: yêu cầu của người khác) [nghi ngờ có căn cứ, chưa đọc hết `match_requests_list`] |

### 4.3 Thứ tự nhóm

Bot: Nhập căn, Quản lý căn, Khách hàng, Viết bài, Lịch xem, Liên kết broker, Hoa hồng, Mẫu tin nhắn, Premium, Hồ sơ, Hướng dẫn. App (code): Căn hộ, Khách, Lịch xem, Hoa hồng | Trang đã chia sẻ, Liên kết broker, Bài đăng sẵn, Công cụ | Hồ sơ, Hướng dẫn. Quyết định 18/10: Dashboard, Quản lý căn, Quản lý khách, Hồ sơ, Cài đặt. **Không bên nào khớp bên nào** [đã xác minh].

### 4.4 Có ở bên này, không có ở bên kia

| Chỉ bot có (bằng nút) | Chỉ app có (bằng nút) |
|---|---|
| Nhập căn bằng cách dán tin/ảnh, hỏi từng bước | Phần "Hôm nay" khi mở |
| Soạn tin gửi khách theo 5 ngôn ngữ, copy | Trang đã chia sẻ (bot chỉ có `/shares` gõ tay) |
| Viết bài đăng nhiều ngôn ngữ | Cài đặt thông báo (bot chỉ có `/thongbao`) |
| Đăng yêu cầu khách lên nhóm môi giới | Giới thiệu bạn (bot chỉ có `/moi`) |
| Xử lý hàng loạt căn cũ (✅ ❌ ❓) | Sửa hồ sơ trong một form (bot: `/contacts`, `/phone`) |
| Việc tồn buổi tối "Làm luôn / Để mai" | Biểu đồ tổng quan, bộ đếm |

### 4.5 Hành vi khác nhau

| # | Chỗ khác | Chi tiết | Nhãn |
|---|---|---|---|
| H1 | **"Hôm nay" đếm khác nhau** | Bản tin sáng đếm khách cần follow-up bằng một truy vấn riêng: chỉ khách im lặng > 3 ngày, **tối đa 3**, không tính khách "gấp" mới liên lạc (`db/remind_digests.py:25-27`, gọi ở `feat_remind_digests.py:65`). Trang chính app dùng luật dùng chung: khách gấp **hoặc** im lặng > 3 ngày, tối đa 10, loại thêm trạng thái "closed" (`db/today.py:16-34`, `webapp/api.py:967`). Căn cần làm mới: bot chỉ đếm trạng thái "đang trống", tối đa 3 (`db/remind_digests.py:30-32`); app đếm cả "ko chắc", không giới hạn (`db/today.py:41`, `webapp/api.py:979`). Hệ quả: khi có hơn 3 khách cần theo dõi, bản tin sáng **luôn** nói "3 khách", app nói số thật | đã xác minh luật; vi phạm luật "bot = mini app, luật nằm trong hàm dùng chung" |
| H2 | Gửi căn cho khách | Bot: soạn đoạn chữ để môi giới copy và ghi "đã gửi" (`feat_clients.py:1928-1971`). App: tạo trang công khai `/s/<token>` và chia sẻ link (`pages-listings.js:30-33`, 340-343). Luật chặn dùng chung `send_rules` ở cả hai [đã xác minh phía bot `feat_clients.py:1942-1946`; phía app chưa đọc đường máy chủ] | đã xác minh phần bot |
| H3 | Hai cửa nhắc cùng một khách | 8–10 giờ bản tin sáng báo "N khách cần follow-up"; 9:30 tin nhắc việc khách tồn lại liệt kê khách "hơn 3 ngày chưa được liên lạc" bằng một truy vấn thứ ba (`feat_remind_backlog.py:69`); 10:00 nhắc căn cũ 33 nút. Ba tin trong hai giờ | đã xác minh lịch; trùng nội dung thật: chưa kiểm trên dữ liệu |
| H4 | Lời gợi ý lần đầu | Bot chen một màn "Bắt đầu → / Để sau" lần đầu vào 8 mục (`hints.py:65-74`). App không có | đã xác minh |
| H5 | Chữ cứng về giá và lịch tin | `/start` ghi "Gói Pro 99k/tháng" cứng trong chữ (`bot.py:207`) trong khi màn gói lấy từ bảng giá (`db/brokers.py:155`); hôm nay khớp (99.000) nhưng sẽ lệch khi đổi giá. Hướng dẫn ghi "Sáng 8h / Trưa 12h / Tối 21h" (`bot.py:154-155`) khớp cửa sổ gửi (`feat_remind_digests.py:175-180`) | đã xác minh |

---

## 5. Lỗi kỹ thuật phát hiện dọc đường

### 5.1 Dữ liệu nút sửa căn có thể vượt 64 byte

Telegram: dữ liệu gửi kèm nút inline **1–64 byte** [nguồn]. Mã căn dài 15 ký tự (`db/listings.py:67`). Khi môi giới đang lọc danh sách căn theo cả phòng ngủ, giá và khu vực, chuỗi lọc dài tối đa 23 ký tự (`br:4,di:nhs,pr:1220,s:t`) và được nối vào mọi nút ở chi tiết căn và màn sửa. Script đo trên đúng mẫu chuỗi của code:

| Nút | Byte (trang 0) | Byte (trang ≥ 10) |
|---|---|---|
| Đổi trạng thái "Đàm phán" | 63 | 64 |
| Chọn giá trị thú cưng / nội thất (`feat_listings.py:859-874`) | **66** | **67** |
| Chọn trường "Số tháng cọc", "Ngày trống" (`feat_listings.py:779`) | **66** | **67** |

[đã xác minh độ dài; Telegram từ chối cả tin khi có một nút quá dài: nghi ngờ có căn cứ, chưa thử]. Người dùng thấy: bấm "Sửa tin" trong trường hợp đó thì không có gì hiện ra. Tần suất thấp vì danh sách căn trong chat hầu như không tới được từ menu (mục 3.3).

### 5.2 Nút mở mini app gửi trong nhóm

Khi broker trả lời một yêu cầu trong nhóm môi giới mà yêu cầu đã hết chỗ, bot trả lời **ngay trong nhóm** (`feat_match.py:946-948`, handler chỉ nhận nhóm `bot.py:1489-1490`) kèm nút "🔗 Mở match liên broker" kiểu mở mini app (`feat_match.py:976-981`). Telegram: nút mở mini app "chỉ dùng được trong chat riêng giữa người dùng và bot" [nguồn]. Lỗi gửi bị nuốt và chỉ ghi log (`feat_match.py:949-950`). [nghi ngờ có căn cứ: tin "Đã hết slot…" có thể không bao giờ tới nhóm; chưa thử].

### 5.3 Hàng 10 nút lọc khách

Tài liệu Bot API **không nêu** giới hạn số nút mỗi hàng hay tổng số nút [nguồn: đoạn trích mô tả bàn phím không có con số]. Con số "8 nút/hàng, 100 nút/bàn phím" hay được nhắc **không có nguồn** tôi đọc được. Hàng 10 nút ở `feat_clients.py:201-207` vì vậy không chắc bị từ chối, nhưng chữ như "Chờ chốt xem", "Đã chốt xem" chắc chắn bị cắt khi 10 nút chia một hàng trên màn 390px [nghi ngờ có căn cứ; chưa chụp trên máy]. Hàng này được nới từ 4 lên 10 nút ở commit `aea4345` khi lấy trạng thái từ luật dùng chung (đúng về luật, nhưng không ai đếm lại bàn phím).

---

## 6. Giới hạn của Telegram liên quan

| Giới hạn | Giá trị | Nguồn |
|---|---|---|
| Dữ liệu nút inline | 1–64 byte | [nguồn] Bot API, InlineKeyboardButton |
| Nút mở mini app (inline) | chỉ chat riêng với bot | [nguồn] |
| Nút mở mini app trên bàn phím thường | có, chỉ chat riêng | [nguồn] KeyboardButton |
| Bàn phím thường giữ cố định | có trường `is_persistent` | [nguồn] ReplyKeyboardMarkup |
| Nút menu cạnh ô chat mở mini app | `setChatMenuButton` với kiểu mở mini app; nhận URL hoặc link `t.me` | [nguồn] MenuButtonWebApp |
| Lệnh bot | tên 1–32 ký tự (chữ thường, số, gạch dưới), mô tả 1–256 ký tự | [nguồn] BotCommand |
| Số lệnh tối đa trong danh sách | không đọc được trong đoạn trích | không có nguồn |
| Số nút mỗi hàng / mỗi bàn phím | tài liệu không nêu | không có nguồn |
| Độ dài tin | 1–4096 ký tự sau khi xử lý định dạng | [nguồn] sendMessage |
| Màu nút inline (`style`: primary / success / danger) | có trong Bot API mới | [nguồn]; **thư viện đang dùng (python-telegram-bot 21.6, Bot API 7.10) chưa có tham số này** [đã xác minh chữ ký hàm], muốn dùng phải nâng thư viện hoặc truyền tham số thô |
| `startapp` dài tối đa bao nhiêu | không có | không có nguồn (đã ghi ở CLAUDE.md mục C) |

---

## 7. Đề xuất cấu trúc bot nhất quán với mini app

Nguyên tắc: **chat làm việc nhanh, app làm việc sâu**. Bot giữ những gì chat làm tốt hơn (dán tin/ảnh để nhập căn, dán thông tin khách, trả lời nhắc việc bằng một chạm), còn duyệt danh sách, xem chi tiết, sửa nhiều trường thì đưa sang đúng trang mini app.

### Đ1. Một tin "trang đầu" thay cho menu 11 nút

```
Chào anh Khanh 👋
Hôm nay
• 10:00 dẫn Lan xem 2 căn
• 4 khách cần theo dõi (1 gấp)
• 3 căn quá 14 ngày chưa xác nhận

[ 📊 Dashboard ]        → /v2/ (trang chính app)
[ 🏠 Quản lý căn ] [ 👥 Quản lý khách ]
[ 👤 Hồ sơ ]       [ ⚙️ Cài đặt ]
Gửi chữ + ảnh để nhập căn mới.
```

- Phần Hôm nay lấy **từ đúng hàm dùng chung** mà `/api/today` dùng (`db/today.py`), tối đa 3 dòng, cùng chữ với app.
- 5 nút trùng tên và thứ tự 5 mục của app; mỗi nút mở đúng trang app (Quản lý căn → trang Quản lý căn, không phải trang chính).
- "Nhập căn" không cần nút: một dòng chữ hướng dẫn. Nếu chủ dự án muốn giữ nút (câu hỏi Q3), nó là nút thứ 6.

**Cổng kiểm:** test dựng tin trang đầu: đúng 5 nút (6 nếu Q3 chọn giữ), nhãn bằng đúng nhãn 5 mục trong code app (đọc từ một danh sách dùng chung, không gõ lại hai nơi); 3 dòng Hôm nay bằng đúng số của `get_today` trên cùng dữ liệu thử (test đối chiếu bot = web).

### Đ2. Thôi trả menu sau mỗi việc

Mỗi tin kết quả có **một hành động chính + tối đa 2 nút phụ**, nút chính là bước tiếp theo tự nhiên (đặt lịch xong → "Xem lịch xem"; lưu khách xong → "Tìm căn hợp"), giống nút chính của app ở mục 5 tài liệu điều hướng. Lỗi/hết phiên: 1 nút "Về trang đầu".

**Cổng kiểm:** script quét code: số chỗ trả về bàn phím 11 nút = 0 (trừ lệnh `/menu`); test quét mọi hàm dựng bàn phím với dữ liệu mẫu lớn nhất: **không tin nào > 6 nút**, không hàng nào > 3 nút (ngoại lệ ghi tên: bộ chọn ngày/giờ, bàn phím chọn số phòng khi nhập từng bước).

### Đ3. Danh sách và chi tiết dài chuyển sang app

| Màn bot | Thay bằng |
|---|---|
| Danh sách khách 23 nút | Tin ngắn: 3 khách cần theo dõi + nút "Mở Quản lý khách" (app) |
| Chi tiết khách 10 nút | Tin tóm tắt + nút chính "Căn hợp với khách" + nút phụ "Đặt lịch xem" + "Mở trong app" |
| Danh sách căn 13–15 nút, chi tiết căn 10–11, sửa căn 14 | Nút "Mở" tới `/v2/listings/<id>`; trong chat chỉ giữ đổi trạng thái nhanh (đã thuê / còn trống) |
| Nhắc căn cũ 33 nút | 3 căn đầu, mỗi căn 1 hàng "Còn trống / Đã thuê" + "Xem tất cả trong app" |
| Lịch xem | Giữ nút trên từng lịch chờ xác nhận (việc nhanh), thêm "Đặt lịch xem" làm nút chính |

**Cổng kiểm:** như Đ2; thêm: mọi việc thường dùng ở mục 3.3 **≤ 2 chạm** từ tin trang đầu (tính cả chạm mở app); bảng đếm chạm được cập nhật trong `docs/design/`.

### Đ4. Tên nút theo tên app

Đổi "tin" → "căn" khi nói về căn; "Xóa khách" → "Huỷ khách"; "Gợi ý tin" → "Căn hợp với khách"; thống nhất "Huỷ"; tách 5 nghĩa của "Gửi tin" thành 5 tên riêng.

**Cổng kiểm:** một bảng tên dùng chung (một tệp) cho cả bot và app; test: mọi nhãn nút bot thuộc bảng hoặc nằm trong danh sách ngoại lệ có lý do; tìm chữ `Xóa khách`, `Gợi ý tin` trong code bot = 0.

### Đ5. Lệnh và nút menu cạnh ô chat

- Đặt nút menu cạnh ô chat mở mini app (trang chính) bằng `setChatMenuButton` lúc khởi động, để luôn có 1 chạm tới app dù tin menu đã trôi.
- Đặt danh sách lệnh ngắn bằng `setMyCommands`: `/start`, `/thongbao` (hoặc `/caidat`), `/help`. Các lệnh quản trị không đưa vào danh sách.

**Cổng kiểm:** test khởi động gọi hai hàm này với đúng tham số (giả lập bot); mở trên máy thật thấy nút menu và danh sách lệnh; tên lệnh ≤ 32 ký tự chữ thường [nguồn].

### Đ6. Một luật Hôm nay cho cả hai

Bản tin sáng và tin nhắc việc khách tồn gọi `db/today.py` thay cho truy vấn riêng; con số nói ra phải bằng số app hiện.

**Cổng kiểm:** test đối chiếu: với 7 khách cần theo dõi, bản tin sáng nói 7 và `get_today` trả 7; đột biến (cho bản tin dùng lại truy vấn cũ) làm test đỏ.

### Đ7. Sửa hai lỗi kỹ thuật

- Dữ liệu nút: không nhét chuỗi lọc vào nút; lưu bộ lọc trong phiên chat hoặc dùng mã ngắn. **Cổng kiểm:** test quét mọi bàn phím với id dài nhất và bộ lọc dài nhất: mọi nút ≤ 64 byte.
- Nút mở mini app trong nhóm: đổi sang nút link `t.me/<bot>?startapp=x` hoặc bỏ nút. **Cổng kiểm:** test: không tin nào gửi vào chat nhóm có nút kiểu mở mini app.

### Thứ tự đề xuất

Đ7 (lỗi, nhỏ) → Đ6 (luật dùng chung) → Đ1 + Đ5 (trang đầu) → Đ2 → Đ3 → Đ4. Đ1–Đ3 phụ thuộc trang app theo cấu trúc 5 mục đã có route; hôm nay app chưa có trang "Quản lý căn", "Quản lý khách", "Cài đặt", "Dashboard" riêng [đã xác minh danh sách route `App.route` trong `webapp/static/v2/`].

---

## 8. Câu hỏi cần chủ dự án quyết

Tách khỏi phần đo; mỗi câu kèm khuyến nghị của tôi.

**Q1. Menu chính của bot nên giống trang đầu app đến đâu?**
- A. Đúng 5 nút như app + Hôm nay 3 dòng (khuyến nghị: cùng một bản đồ, ít phải học hai lần).
- B. 5 nút như app + 1 nút "Nhập căn" (việc chat làm tốt nhất).
- C. Giữ 11 nút, chỉ đổi tên cho khớp.
- Khuyến nghị: **A**, kèm dòng chữ "Gửi chữ + ảnh để nhập căn".

**Q2. Mỗi nút trong 5 mục mở gì?**
- A. Mở thẳng trang tương ứng trong mini app (1 chạm tới app).
- B. Mở một tin con trong chat (ví dụ Quản lý khách → 3 khách cần theo dõi + "Mở app"), app chỉ cho việc sâu.
- C. Trộn: Quản lý căn/khách mở tin con; Dashboard, Hồ sơ, Cài đặt mở app.
- Khuyến nghị: **C** — giữ việc nhanh trong chat cho hai mục dùng hằng ngày, phần còn lại ít dùng nên mở app.

**Q3. Nhập căn và nhập khách trong chat có giữ nút riêng không?**
- A. Không nút; chỉ gõ/dán (bot tự nhận).
- B. Giữ một nút "Nhập căn" trên trang đầu.
- C. Giữ cả "Nhập căn" và "Thêm khách".
- Khuyến nghị: **B**. Lưu ý: bot hiện đoán "căn hay khách" từ chữ dán vào dựa trên luồng đang mở [chưa kiểm độ chính xác], nên nhập khách vẫn cần một lối vào rõ.

**Q4. Ngưỡng nút mỗi tin là bao nhiêu?**
- A. ≤ 4 (1 chính + 3 phụ).
- B. ≤ 6.
- C. Không ngưỡng cứng, chỉ luật "1 hành động chính".
- Khuyến nghị: **B** làm cổng kiểm cứng, kèm danh sách ngoại lệ có tên (bộ chọn ngày giờ, chọn số phòng).

**Q5. Bản tin sáng, nhắc việc 9:30 và nhắc căn cũ 10:00 có gộp không?**
- A. Gộp thành một tin buổi sáng (Hôm nay 3 dòng + nút mở app).
- B. Giữ ba tin, chỉ thống nhất số liệu.
- C. Giữ bản tin sáng, chuyển hai tin kia vào app (không đẩy tin).
- Khuyến nghị: **A**; con số chung từ `db/today.py`.

**Q6. Có đặt nút menu cạnh ô chat mở mini app không?**
- A. Có, mở trang chính app.
- B. Có, nhưng giữ nút "Menu" kiểu cũ (chữ).
- C. Không.
- Khuyến nghị: **A** (luôn 1 chạm tới app, không phụ thuộc tin menu còn trên màn).

**Q7. Thông báo đặt trong mục nào và đặt tên lệnh gì?**
- A. Mục "Cài đặt" của 5 mục (khớp quyết định 18/10), lệnh `/caidat`, giữ `/thongbao` làm bí danh.
- B. Giữ trong Hồ sơ như app hiện tại.
- Khuyến nghị: **A** — quyết định 18/10 đã có mục Cài đặt riêng; app cũng phải chuyển Cài đặt thông báo ra khỏi Hồ sơ cho khớp.

**Q8. Gửi căn cho khách: một cách hay hai cách?**
- A. Bot cũng gửi trang chia sẻ `/s/<token>` như app (một cơ chế).
- B. Giữ hai cách: bot soạn chữ để copy, app tạo trang chia sẻ; đặt hai tên khác nhau.
- Khuyến nghị: **A**, giữ "soạn chữ" làm nút phụ cho khách không mở link [ý kiến; chưa có số liệu khách mở link hay không].

---

## 9. Chưa kiểm

- Danh sách lệnh và nút menu đã đặt tay trong BotFather hay chưa.
- Bàn phím 10 nút/hàng, 33 nút/tin hiển thị thế nào trên iOS / Android / Desktop; Telegram có từ chối không.
- Telegram có từ chối nút 66 byte và nút mở mini app trong nhóm như tài liệu suy ra không (cần thử bằng bot thử, không dùng bot thật).
- Số khách/căn thật của môi giới (để biết trường hợp tiêu biểu); DB thật không mở trong phiên này.
- Màn "Liên kết broker" của bot (`match_requests_list`) và đường máy chủ của "Gửi cho khách" trên app: mới đọc lướt.
- Tần suất dùng từng việc (danh sách "việc thường dùng" ở mục 3.3 là của đề bài, không phải đo).
- Có thể còn màn tôi chưa xếp vào bảng 40 màn (145 hàm có nút); các màn còn lại là bước con của luồng nhập (chọn ngày, chọn toà nhà, chọn phường...) và luồng quản trị.
