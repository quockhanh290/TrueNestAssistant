# Đặt ảnh và mô tả cho bot, ảnh nhóm (Khanh làm tay)

Phiên Claude không đổi ảnh hay mô tả bot qua BotFather hoặc API; các bước dưới đây Khanh tự làm trên điện thoại hoặc Telegram Desktop.
Mọi ảnh nằm trong thư mục `docs/brand/bots/` của repo (nhánh brand, sau khi gộp thì có trên main).

## Ảnh dùng cho từng bot

| Bot | Ảnh đại diện (`/setuserpic`, lùi: `*-avatar-robot-640.png`) | Ảnh giới thiệu (`/setdescriptionpic`, gửi dạng tệp) | Đường lùi (ảnh tĩnh) |
|---|---|---|---|
| Daisy staging · @truenest_assistant_stagingbot | `daisy-avatar-640.png` | `daisy-gioi-thieu-slide-960x540.mp4` (dự phòng: `.gif`) | `daisy-gioi-thieu-640x360.png` |
| Daisy bản thật · @daisy_truenest_bot | `daisy-avatar-640.png` | `daisy-gioi-thieu-slide-960x540.mp4` (dự phòng: `.gif`) | `daisy-gioi-thieu-640x360.png` |
| Ember staging · @truenest_sale_stagingbot | `ember-avatar-640.png` | `ember-gioi-thieu-slide-960x540.mp4` (dự phòng: `.gif`) | `ember-gioi-thieu-960x540.png` |
| Ember bản thật · @ember_truenest_bot | `ember-avatar-640.png` | `ember-gioi-thieu-slide-960x540.mp4` (dự phòng: `.gif`) | `ember-gioi-thieu-960x540.png` |

Lần dán đầu lên 2 bot staging (06/12/2026, 01:09 Calgary) dùng GIF 640×360: BotFather báo «Success! Description media updated», nhưng Khanh thấy ảnh mờ trên điện thoại vì Telegram phóng ảnh lên khoảng 1.100–1.200 điểm ảnh. Bản hiện tại vẽ lại ở 960×540 (tỉ lệ 1,5, không phóng to ảnh cũ). Lần dán thứ hai (06/12/2026) dùng MP4 960×540 gửi dạng tệp: BotFather báo «Success! Description media updated» lúc 01:17 (Daisy) và 01:18 (Ember) giờ Calgary. Bản GIF 960×540 chưa thử, giữ làm dự phòng. Chưa kiểm: trên điện thoại ảnh đã hết mờ chưa (Khanh xem). Bot bản thật chưa dán.

- Ảnh đại diện (Khanh chọn 06/12, hướng S «sao AI + nửa logo»): Daisy `daisy-avatar-640.png` = sao to + 2 nét tổ, nét trắng trên nền cam; Ember `ember-avatar-640.png` = sao lồng trong mái, nét cam trên nền kem. Lý do: robot cũ không có dấu TrueNest. Daisy bớt còn 2 nét tổ để khác ảnh nhóm (đo lệch xám so với ảnh nhóm ở 48 / 20 px: 22,1 / 22,8, bản 3 nét là 19,6 / 18,4). Robot cũ giữ ở `daisy-avatar-robot-640.png` / `ember-avatar-robot-640.png` để lùi. Dựng lại: `python ui/mock-brand-2026-12-05/avatar_brand2.py` rồi `avatar_brand3.py` (ảnh 196, 200).
- Daisy: ảnh giới thiệu là slide 3 khung, mỗi khung đứng 3 giây, lặp mãi (Khanh duyệt nguyên văn 06/12, bản 3):
  1. «Cho môi giới cho thuê Đà Nẵng», trang môi giới `/m/`.
  2. «Lưu tin vào kho · Chuyển tiếp tin, Daisy tạo thẻ căn.» Nhãn «Telegram, Zalo, WhatsApp · Tự tạo thẻ căn · Gợi ý khách hợp».
  3. «Chốt lịch xem · Khách tự đặt, Daisy chốt lịch.» Nhãn «Khách tự chọn giờ · Chốt giờ trong app · Nhắc trước buổi xem», câu «Daisy nhắc bạn, Ember nhắc khách.»
  Ảnh tĩnh cũ (duyệt vòng 1) giữ làm đường lùi.
- Ember: nền kem, nét cam; Daisy nền cam, nét trắng. Ảnh giới thiệu là slide 3 khung (bản 3):
  1. «Find a rental, effortlessly · No comment spam. No repeating yourself to every agent.» Nhãn «Homes from many agents · Your number stays private · Request a viewing time».
  2. «Only homes that fit». Nhãn «Tell us once · Areas you choose · Only matching homes».
  3. «Book a viewing in the app». Nhãn «Pick several times · Agent confirms one · Reminder 30 min before».
  Ảnh tĩnh `ember-gioi-thieu-960x540.png` chính là khung 1, dùng làm đường lùi.
- Mọi nhãn đã đối chiếu code ngày 06/12: môi giới bấm lưu thẻ căn; Daisy nhắc môi giới trước buổi xem 5–30 phút; Ember nhắc khách trước 30 phút và 20:00 tối hôm trước; số của khách ẩn tới khi môi giới chốt.
- Dựng lại: `ONLY=174,175,176,178,179,180 python ui/mock-brand-2026-12-05/build.py`, rồi `python ui/mock-brand-2026-12-05/daisy_gif.py daisy960` và `... ember960`. Mỗi lệnh ra một GIF và một MP4 (H.264, không tiếng, CRF 18). Bản 960 GIF nặng 1,5–2,1 MB; MP4 khoảng 0,4 MB.

## Các bước, làm cho từng bot (staging trước, bản thật sau)

1. Mở chat với **@BotFather**.
2. Gõ `/setuserpic` → chọn bot trong danh sách → gửi ảnh đại diện ở bảng trên **dạng ảnh** (chọn ảnh từ thư viện, không gửi dạng tệp).
   BotFather trả lời «Success! Profile photo updated».
3. Gõ `/setdescriptionpic` → chọn bot → gửi slide giới thiệu 960×540 **dạng tệp**: chép tệp trong Explorer rồi Ctrl+V vào ô chat của Telegram Desktop. Gửi `.mp4` (BotFather đã nhận MP4 960×540 cho cả hai bot staging ngày 06/12); `.gif` cùng tên chỉ để dự phòng. Thành công thì BotFather trả lời «Success! Description media updated». Slide hiện trong khung trống khi người mới mở bot.
   Đường lùi: gửi ảnh tĩnh `.png` ở cột cuối bảng **dạng ảnh** (chọn ảnh từ thư viện, không gửi dạng tệp).
4. Mô tả chữ (khung trống) và mô tả ngắn (trang hồ sơ bot):
   - Câu chữ nguyên văn nằm trong `deploy/vps/set_bot_profile_staging.py` (Daisy: khối `BROKER`, Ember: khối `RENTER`, mỗi ngôn ngữ một bản). Không gõ lại từ trí nhớ: chép đúng từ tệp.
   - Bot staging: chạy script đó trên VPS theo dòng lệnh ở đầu tệp (lần đầu chạy không có `--apply` để xem kế hoạch; ghi chú trong tệp nói script chưa chạy, chờ Khanh OK).
   - Bot bản thật: script chỉ dành cho staging. Hoặc Khanh gõ tay `/setdescription` và `/setabouttext` với đúng câu trong tệp (bản mặc định tiếng Việt cho Daisy, bản mặc định tiếng Anh cho Ember), hoặc báo điều phối làm bản script cho prod.
5. Kiểm: mở `https://t.me/<tên bot>` trên trình duyệt. Ảnh đại diện phải thay logo Telegram. Mở bot bằng một tài khoản chưa từng chat với bot: thấy ảnh giới thiệu và mô tả trước nút Bắt đầu.

## Ảnh nhóm «TrueNest – Môi giới thử nghiệm»

Tệp: `docs/brand/bots/nhom-moi-gioi-thu-nghiem-640.png` (logo TrueNest trên nền cam, chừa lề để không chạm đường cắt tròn).
Lý do chọn nền cam: giống favicon và icon ứng dụng, nên môi giới nhận ra cùng một thương hiệu; trong danh sách chat vẫn khác ảnh Daisy (robot) bằng hình.

1. Mở nhóm trong Telegram (cần quyền quản trị nhóm).
2. Chạm tên nhóm ở đầu màn → **Sửa** (biểu tượng bút chì; trên máy tính: ⋮ → Quản lý nhóm).
3. **Đặt ảnh mới** → chọn tệp ảnh trên → kéo khung để cả logo nằm trong vòng tròn → Xong → Lưu.
4. Kiểm: trong danh sách chat ở cỡ nhỏ, logo vẫn rõ ba nét tổ dưới mái.

## Tệp logo cho chỗ khác

`webapp/static/brand/`: `truenest-mark.svg` (từ 33 px trở lên), `truenest-mark-small.svg` (từ 32 px trở xuống), bản `-dark` cho nền tối,
`truenest-lockup.svg` / `truenest-lockup-dark.svg` (logo + chữ ngang), `favicon.ico` (16/32/48), `apple-touch-icon.png` (180),
`icon-192.png`, `icon-512.png`, `og-landing.jpg` (1200×630). Xuất lại bằng `python ui/mock-brand-2026-12-05/export_brand.py`, không sửa tay.
