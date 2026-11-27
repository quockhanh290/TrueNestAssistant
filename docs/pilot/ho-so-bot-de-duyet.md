# Hồ sơ hai bot staging — bản để Khanh duyệt (27/11/2026)

Chữ "hiện tại" chép từ code bản `a585f4fe`, hoặc đọc bằng Bot API ngày 27/11 lúc 17:30 giờ VN. Chưa sửa gì, chưa chạy `--apply`.
Mỗi mục ghi **Giữ** hoặc **Sửa**. Mục Sửa có câu cũ và câu đề xuất đặt cạnh nhau.

Có hai loại sửa:
- Loại **(API)**: đặt bằng `deploy/vps/set_bot_profile_staging.py --apply`, không cần deploy.
- Loại **(code)**: phải sửa code rồi deploy.

Không kèm ảnh chụp. Đã có số đo Bot API cho mô tả trống, nên không mở Telegram Web.

---

## A. Bot môi giới @truenest_assistant_stagingbot (chỉ tiếng Việt)

### A1. Mô tả: hiện ở chat trống, trước khi bấm Bắt đầu (API) — **Sửa**
- Hiện tại: *(trống)*. Người mới chỉ thấy khung trống và nút Bắt đầu.
- Đề xuất (306/512 ký tự):
  > TrueNest Assistant - trợ lý cho môi giới cho thuê nhà ở Đà Nẵng (bản thử).
  >
  > • Chuyển tiếp bài đăng (ảnh + chữ) vào đây, bot tự tạo thẻ căn.
  > • Lưu khách và nhu cầu, bot tìm căn hợp với khách.
  > • Gửi căn cho khách bằng một link có ảnh và bản đồ.
  > • Nối Zalo/WhatsApp để gửi bài từ đó.
  >
  > Bấm Bắt đầu để dùng thử.

### A2. Mô tả ngắn: hiện ở trang hồ sơ bot và khi chia sẻ bot (API) — **Sửa**
- Hiện tại: *(trống)*.
- Đề xuất (84/120 ký tự): "Trợ lý môi giới cho thuê Đà Nẵng: chuyển tiếp bài là có thẻ căn, gửi khách một link."

### A3. Danh sách lệnh: nút "/" (code, `account/feat_menu.py:17`) — **Giữ, có một đề xuất thêm**

| Lệnh | Hiện tại | Đề xuất |
|---|---|---|
| /menu | Mở menu chính | giữ |
| /clients | Khách của tôi | giữ |
| /viewings | Lịch xem nhà | giữ |
| /premium | Gói và nâng cấp | giữ |
| /thongbao | Cài đặt thông báo | giữ |
| /help | Hướng dẫn | giữ |
| — | *(không có)* | **thêm** `/linkzalo` "Nối Zalo" và `/linkwhatsapp` "Nối WhatsApp" |

Lý do thêm: hai lệnh nối Zalo và WhatsApp có chạy, nhưng không nằm trong danh sách và cũng không có trong /help. Môi giới chỉ biết khi đọc tài liệu hướng dẫn.

### A4. Nút Menu cạnh ô chat (code, `feat_menu.py:111`) — **Giữ**
- Chữ "Menu", mở mini app `<địa chỉ>/v3/`, tức trang chính v3.

### A5. /start cho người mới, bước 1 (code, `bot.py:414`) — **Sửa**
- Hiện tại:
  > 👋 Chào bạn! Em là Linh, trợ lý quản lý tin cho thuê.
  >
  > Em giúp bạn:
  > 📝 Lưu tin nhanh (gửi text/ảnh là xong)
  > 👥 Quản lý khách + nhắc follow-up
  > 🤝 Kết nối với môi giới khác khi cần
  >
  > Bạn xưng hô với em là "anh" hay "chị" ạ?
  >
  > [Anh] [Chị]
- Chỗ nên sửa:
  - Tên bot là "TrueNest Assistant" mà bot lại tự xưng "Linh". Người mới dễ hỏi Linh là ai. Nếu Khanh chủ ý đặt tên Linh thì giữ.
  - "Kết nối với môi giới khác" là tính năng Premium. Khi tắt chế độ dùng thử chung, môi giới Free bấm vào sẽ bị chặn.
  - Không nhắc hai việc chính của đợt thử: gửi khách bằng link, nối Zalo/WhatsApp.
- Đề xuất:
  > 👋 Chào bạn! Em là Linh, trợ lý của TrueNest cho môi giới cho thuê.
  >
  > Em giúp bạn:
  > 📝 Chuyển tiếp bài đăng (ảnh + chữ) là có thẻ căn
  > 👥 Lưu khách, tìm căn hợp với khách
  > 🔗 Gửi khách một link có ảnh + bản đồ
  >
  > Bạn xưng hô với em là "anh" hay "chị" ạ?

### A6. /start cho người mới, bước 2 (code, `bot.py:432`) — **Giữ**
> Rõ ạ! Số điện thoại của anh là gì?
> (để khách liên hệ khi cần — anh có thể bỏ qua)
>
> [⏭️ Bỏ qua]

### A7. /start cho người mới, bước 3 (code, `bot.py:450`) — **Sửa**
- Hiện tại:
  > 💎 Anh biết không? Hồ sơ của anh có **điểm uy tín**.
  > Điểm càng cao → càng được ưu tiên giới thiệu **khách hàng thật** sau này.
  > Cách tăng điểm: ✅ Điền đầy đủ thông tin tin đăng ✅ Cập nhật tình trạng tin thường xuyên
  > Xong! Anh gửi tin đầu tiên cho em nhé — cứ gửi text + ảnh như đăng group là được 📸
  >
  > [📝 Gửi tin đầu tiên] [☰ Trang chính]
- Chỗ nên sửa:
  - Câu "ưu tiên giới thiệu khách hàng thật" là một lời hứa. Điểm uy tín có thật, hiện ở Hồ sơ (`webapp/static/v3/pages-settings.js:356`). Nhưng **chưa ai kiểm** điểm này có được dùng để ưu tiên khách hay không.
  - Lời dặn quan trọng nhất ("chuyển tiếp bài") nằm cuối, sau một đoạn dài.
- Đề xuất:
  > Xong! Giờ anh chuyển tiếp (forward) 1 bài căn đang có vào đây, ảnh + chữ như đăng nhóm. Em đọc và tạo thẻ căn, anh chỉ cần kiểm lại rồi bấm Lưu 📸
  >
  > Bài đăng càng đủ thông tin thì điểm uy tín của anh càng cao (xem ở Hồ sơ).
  >
  > [📝 Gửi tin đầu tiên] [☰ Trang chính]

### A8. /start cho người cũ (code, `bot.py:386`) — **Giữ**
> Chào anh!
>
> Hôm nay
> (tối đa 3 việc trong ngày)
>
> Gửi chữ + ảnh để nhập căn mới.
>
> [Dashboard] [Quản lý căn] [Quản lý khách] [Hồ sơ] [Cài đặt]

### A9. /help (code, `bot.py:326`) — **Sửa nhẹ**
- Hiện tại: 6 dòng, từ "1. Gửi chữ + ảnh để thêm căn mới" tới "6. Xem gói Premium". Không nhắc nối Zalo/WhatsApp.
- Đề xuất: thêm một dòng sau dòng 1:
  > 2. Nối Zalo / WhatsApp để gửi bài từ đó: /linkzalo, /linkwhatsapp

---

## B. Bot khách @truenest_sale_stagingbot (5 ngôn ngữ: en mặc định, vi, ru, zh, ko)

### B1. Mô tả (API) — **Sửa**
- Hiện tại: *(trống ở mọi ngôn ngữ)*.
- Script đã soạn **en + vi**:
  - en: "TrueNest helps you rent a home in Da Nang (test version). Tell us what you need (area, budget, bedrooms, move-in date). Local agents send you matching homes with photos, and you book a viewing here."
  - vi: "TrueNest giúp bạn thuê nhà ở Đà Nẵng (bản thử). Cho biết nhu cầu (khu vực, ngân sách, số phòng ngủ, ngày vào ở). Môi giới địa phương gửi căn hợp kèm ảnh, bạn đặt lịch xem ngay tại đây."
- ru, zh, ko: đề xuất chưa có, nên dùng bản en mặc định. Theo luật "tiếng Anh làm chuẩn", duyệt bản en trước rồi mới dịch ba thứ tiếng còn lại và soát dịch ngược.

### B2. Mô tả ngắn (API) — **Sửa**
- en: "Rent a home in Da Nang: tell us what you need, local agents send matching homes." (80 ký tự)
- vi: "Thuê nhà Đà Nẵng: nói nhu cầu, môi giới địa phương gửi căn hợp kèm ảnh." (71 ký tự)

### B3. Lệnh (code, `renter/renter_menu.py:16`) — **Giữ**

| | en (mặc định) | vi | ru | zh | ko |
|---|---|---|---|---|---|
| /start | Find a home | Tìm nhà thuê | Найти жильё | 找房 | 집 찾기 |
| /me | My page | Trang chính | Главная | 主页 | 홈 |

### B4. Nút Menu — **Giữ**
- Chữ "Menu", chung mọi ngôn ngữ vì Telegram chỉ cho đặt một chữ. Mở `<địa chỉ>/v2/me`, trang chính của khách, vẫn là v2.

### B5. /start cho khách mới (code, `renter/feat_renter.py:895-900`) — **Sửa**
- Hiện tại: Telegram của khách đặt một trong 5 ngôn ngữ trên thì bot trả lời bằng ngôn ngữ đó. Ngôn ngữ khác thì bot hỏi chọn ngôn ngữ trước.
  - en: "Hello! TrueNest's renter service is free. Contact details go only to the agent you choose." [Write my request] [Answer questions] + 5 nút ngôn ngữ
  - vi: "Xin chào! Dịch vụ tìm nhà thuê của TrueNest miễn phí. Thông tin liên hệ chỉ gửi cho môi giới bạn chọn." [Tự viết nhu cầu] [Trả lời câu hỏi] + 5 nút ngôn ngữ
- Chỗ nên sửa: lời chào không có câu hỏi, mà hai nút hiện ngay bên dưới. Khách không biết bấm nút nào để làm gì. Câu hỏi `mode_prompt` đã có sẵn trong `renter/renter_text.py` nhưng không được ghép vào lời chào.
- Đề xuất (code): ghép lời chào + dòng trống + `mode_prompt`.
  - en: "…the agent you choose.\n\nHow would you like to create your rental request?"
  - vi: "…môi giới bạn chọn.\n\nBạn muốn tạo nhu cầu thuê bằng cách nào?"
  - ru, zh, ko đã có câu `mode_prompt` dịch sẵn.

### B6. /start cho khách đang có nhu cầu mở — **Giữ**
- en: "You already have an open request: budget …, bedrooms …, area …" + "Request code: …" [Close request] [Edit request]
- vi: "Bạn đang có nhu cầu mở: ngân sách …, phòng ngủ …, khu vực …" + "Mã nhu cầu: …" [Đóng nhu cầu] …

---

## C. Hướng dẫn môi giới + tin mời (`docs/pilot/huong-dan-moi-gioi.md`)

| Chỗ | Hiện tại | Đề xuất |
|---|---|---|
| Mục 1, bước 2–3 | khớp code A5–A7 | nếu duyệt A5/A7 thì sửa theo câu mới |
| Mục 5 | còn 2 chỗ `{SỐ ZALO…}`, `{SỐ WA…}` | **Khanh điền** số Zalo nick phụ và số WhatsApp |
| Mục 6, "không mất phí" | chỉ đúng khi đã bật `/pilotmode on` | giữ, với điều kiện bật lại sau khi làm mới DB (xem D) |
| Mục 6, "sao lưu mỗi đêm" | **chưa đúng**: R2 chưa bật | giữ, với điều kiện chạy `set-r2-keys.ps1` trước ngày mời; nếu không thì bỏ câu này |
| Tin mời | "miễn phí hoàn toàn", "1–2 tuần" | giữ; Khanh chốt thời gian thử |

---

## D. Cờ /pilotmode lưu ở đâu
- Cờ nằm **trong DB**, bảng `pilot_mode` (`db/gate.py:27-36`, ghi ở `set_pilot_mode`, `db/gate.py:251`). Không nằm trong env.
- Bảng này **mất khi chạy `pilot_reset_staging.sh`**, vì DB mới tạo rỗng. Lượt dùng thử (`pilot_round_usage`) và phần miễn phí deal (`pilot_fee_waivers`) cũng mất.
- Vì vậy: **bật sau khi làm mới DB**. Admin (8214732977) gõ `/pilotmode on` trên bot staging. Nếu bật ngay bây giờ cho đợt thử WA thì sau khi làm mới phải bật lại lần nữa.
- Cuối script làm mới đã in sẵn câu nhắc này.
