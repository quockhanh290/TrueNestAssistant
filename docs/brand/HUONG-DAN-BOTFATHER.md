# Đặt ảnh và mô tả cho bot, ảnh nhóm (Khanh làm tay)

Phiên Claude không đổi ảnh hay mô tả bot qua BotFather hoặc API; các bước dưới đây Khanh tự làm trên điện thoại hoặc Telegram Desktop.
Mọi ảnh nằm trong thư mục `docs/brand/bots/` của repo (nhánh brand, sau khi gộp thì có trên main).

## Ảnh dùng cho từng bot

| Bot | Ảnh đại diện (`/setuserpic`) | Ảnh giới thiệu (`/setdescriptionpic`) |
|---|---|---|
| Daisy staging · @truenest_assistant_stagingbot | `daisy-avatar-640.png` | `daisy-gioi-thieu-640x360.png` |
| Daisy bản thật · @daisy_truenest_bot | `daisy-avatar-640.png` | `daisy-gioi-thieu-640x360.png` |
| Ember staging · @truenest_sale_stagingbot | `ember-avatar-640.png` | `ember-gioi-thieu-640x360.png` |
| Ember bản thật · @ember_truenest_bot | `ember-avatar-640.png` | `ember-gioi-thieu-640x360.png` |

- Daisy: robot hiện tại trên nền cam (đã chốt). Ảnh giới thiệu: chữ «Cho môi giới cho thuê Đà Nẵng · Lưu tin vào kho · Gửi căn cho khách · Chốt lịch xem» (duyệt vòng 1).
- Ember: cùng icon robot với Daisy, khác nền: nền kem, nét cam (Khanh chốt 06/12, thay ngọn lửa 121). Daisy giữ nền cam, nét trắng. Ảnh giới thiệu: chữ «TrueNest Rental Assistant · Tell me what you need. I'll bring the homes. · Budget & area · Photos of every home · Request a viewing time», giá «12.5M ₫/month» (duyệt vòng 10).

## Các bước, làm cho từng bot (staging trước, bản thật sau)

1. Mở chat với **@BotFather**.
2. Gõ `/setuserpic` → chọn bot trong danh sách → gửi ảnh đại diện ở bảng trên **dạng ảnh** (chọn ảnh từ thư viện, không gửi dạng tệp).
   BotFather trả lời «Success! Profile photo updated».
3. Gõ `/setdescriptionpic` → chọn bot → gửi ảnh giới thiệu 640×360 **dạng ảnh**. Ảnh này hiện trong khung trống khi người mới mở bot.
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
