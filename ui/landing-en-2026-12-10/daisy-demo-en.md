Khanh duyệt nguyên văn 10/12/2026

# Bản nháp English cho demo Daisy trên landing (10/12/2026)

Nguồn: `TN_DEMOS` (home-3.js) + `TN_JOURNEY` (home-2.js). Chỉ dịch lời Daisy, nút, nhãn; tin gốc môi giới dán vào (`d:"me"`) giữ tiếng Việt. Cột 1 là tin Việt hiện tại, cột 2 bản English đề xuất, cột 3 trạng thái. Đại từ «anh/chị/em» bỏ như cách `core/bot_text_en.py` làm.

Cách kiểm trạng thái: chạy từng câu qua `core.bot_text_en.to_en()` (cùng bộ máy bot dùng cho môi giới đặt English). Kết quả: câu trọn vẹn khớp bảng duyệt = «đã duyệt»; không khớp = MỚI. Lý do nhiều câu MỚI: bảng duyệt hiện chỉ có 361 cặp (hướng dẫn, nhắc, phí, cổng nhóm...); luồng nhập tin (`intake/feat_intake.py`: «Em tóm tắt lại tin này nhé», «Đúng rồi, lưu tin»...), liên môi giới, danh sách căn/khách của bot CHƯA có bản English duyệt (các vòng dịch bot còn lại sẽ thêm).

**Tổng (độc nhất): 15 đã duyệt, 4 một phần đã duyệt + phần mới, 111 MỚI, 2 tin mẫu gửi khách đã là tiếng Anh (không cần dịch).**

## A. TN_DEMOS (bot Daisy, mọi demo broker: b1 b4 m1 m2 m3 m4 m5 v1 v2 f3 f4 m1a m1b m1c mq mk mkho inl dash)

| Demo | vi | en | Trạng thái |
|---|---|---|---|
| b1, b4, dash, f3, f4, inl, m1, m1a, m1b, m1c, m2, m3, m4, m5, mk, mkho, mq, v1, v2 | Daisy · Trợ lý ảo TrueNest | Daisy · TrueNest agent assistant | MỚI – chờ Khanh duyệt |
| b1, m1, m1a, m3 | Kênh Cho Thuê Đà Nẵng | Kênh Cho Thuê Đà Nẵng | MỚI – chờ Khanh duyệt |
| b1 | Em tóm tắt lại tin này nhé:<br><br>↗️ (chuyển tiếp từ Kênh Cho Thuê Đà Nẵng)<br><br>🏠 Loại: Căn hộ 2PN<br>📍 Địa chỉ: Sơn Trà<br>💰 Giá: 12tr/tháng<br>💵 Cọc: 1 tháng<br>📆 Thuê tối thiểu: 6 tháng<br>📐 Diện tích: 65m²<br>🛏️ Phòng ngủ: 2 \| 🛁 Phòng tắm: 2<br>🛋️ Nội thất: Full<br>🐾 Thú cưng: Cho phép<br>📱 SĐT: 0901234567<br>📅 Tình trạng: Còn trống<br>📸 Ảnh: 1 ảnh<br>✨ Điểm nổi bật:<br>• View biển<br><br>Đúng hết chưa anh? Chỗ nào chưa đúng anh gõ lại luôn (vd: 2PN, giá 13tr). | Here's a summary of this listing:<br><br>↗️ (forwarded from Kênh Cho Thuê Đà Nẵng)<br><br>🏠 Type: 2BR apartment<br>📍 Address: Son Tra<br>💰 Price: 12M/month<br>💵 Deposit: 1 month<br>📆 Minimum lease: 6 months<br>📐 Area: 65m²<br>🛏️ Bedrooms: 2 \| 🛁 Bathrooms: 2<br>🛋️ Furniture: Full<br>🐾 Pets: Allowed<br>📱 Phone: 0901234567<br>📅 Status: Available<br>📸 Photos: 1 photo<br>✨ Highlights:<br>• Sea view<br><br>Is everything right? If anything's off, just type the fix (e.g. 2BR, price 13M). | MỘT PHẦN đã duyệt (dòng khung: Today/Time/Client... từ data) + MỚI – chờ Khanh duyệt |
| b1, m1, m1a | ✅ Đúng rồi, lưu tin | ✅ Looks right, save it | MỚI – chờ Khanh duyệt |
| b1, m1, m1a | ✨ Thêm điểm nổi bật | ✨ Add highlights | MỚI – chờ Khanh duyệt |
| b1, m1, m1a | ✏️ Sửa | ✏️ Edit | MỚI – chờ Khanh duyệt |
| b1, m1, m1a, m2 | 📱 Sửa trong app | 📱 Edit in app | MỚI – chờ Khanh duyệt |
| b1, m4 | Đã lưu ✅ (🏠 2PN · Sơn Trà, 12tr/tháng 🟢 mới)<br><br>Nhập tiếp căn nữa không?<br><br>Gợi ý bổ sung sau (không ảnh hưởng việc đã lưu): giá điện, đơn vị điện, giá nước, đơn vị nước, phí quản lý. | Saved ✅ (🏠 2BR · Son Tra, 12M/month 🟢 new)<br><br>Add another listing?<br><br>You can add these later (the saved listing isn't affected): electricity rate, electricity unit, water rate, water unit, management fee. | MỚI – chờ Khanh duyệt |
| b1, m4 | ➕ Nhập tiếp | ➕ Add another | MỚI – chờ Khanh duyệt |
| b1, m4 | ✅ Xong | ✅ Done | MỚI – chờ Khanh duyệt |
| b1, m4 | Bỏ qua | Skip | đã duyệt (core/bot_text_en_data.json) |
| b1, f3, f4, m4 | Xong! Đã nhập 1 căn ✅ | Done! 1 listing added ✅ | MỚI – chờ Khanh duyệt |
| b1, f3, f4, m4 | 📱 Xem trong web app | 📱 View in the web app | MỚI – chờ Khanh duyệt |
| b1, b4, f3, f4, m1, m1b, m1c, m2, m4, m5, mq, v1, v2 | ☰ Trang chính | ☰ Home | đã duyệt (core/bot_text_en_data.json) |
| b4 | ☀️ Chào buổi sáng anh!<br><br>📌 Hôm nay:<br>• 2 yêu cầu chờ chốt — Khách đã gửi giờ xem, chờ anh xác nhận<br>• Trần Minh Khoa — 09:30 · 2PN · Green Leaf Apartment<br>• Tin cần làm mới — 2 căn quá 14 ngày: 1PN · An Thượng Loft, 2PN · Sea Breeze Tower | ☀️ Good morning!<br><br>📌 Today:<br>• 2 requests to confirm — Clients sent viewing times. Confirm them.<br>• Trần Minh Khoa — 09:30 · 2BR · Green Leaf Apartment<br>• Listings to refresh — 2 listings older than 14 days: 1BR · An Thượng Loft, 2BR · Sea Breeze Tower | MỘT PHẦN đã duyệt (dòng khung: Today/Time/Client... từ data) + MỚI – chờ Khanh duyệt |
| b4 | Mở căn | Open listing | MỚI – chờ Khanh duyệt |
| b4 | Vẫn còn | Still available | MỚI – chờ Khanh duyệt |
| b4 | Đã cho thuê | Rented | MỚI – chờ Khanh duyệt |
| b4 | Xử lý tin cũ | Review old listings | MỚI – chờ Khanh duyệt |
| b4 | Tắt bản tin sáng | Turn off the morning digest | MỚI – chờ Khanh duyệt |
| b4, dash, mk, mq | Dashboard | Dashboard | MỚI – chờ Khanh duyệt |
| b4 | 📋 Anh có <b>2</b> tin cũ cần cập nhật (đang hiện 1/2):<br><br>1. 🏠 1PN · An Thượng Loft, 9.5tr — 62 ngày chưa update<br><br>Chọn trạng thái hoặc bỏ qua tin này nhé 👇<br>✅ Còn trống · ❌ Đã cho thuê · ❓ Ko chắc | 📋 You have <b>2</b> old listings to update (showing 1/2):<br><br>1. 🏠 1BR · An Thuong Loft, 9.5M — not updated for 62 days<br><br>Pick a status or skip this one 👇<br>✅ Available · ❌ Rented · ❓ Not sure | MỚI – chờ Khanh duyệt |
| b4 | 1 ✅ | 1 ✅ | MỚI – chờ Khanh duyệt |
| b4 | 1 ❌ | 1 ❌ | MỚI – chờ Khanh duyệt |
| b4 | 1 ❓ | 1 ❓ | MỚI – chờ Khanh duyệt |
| b4 | ➡️ Bỏ qua | ➡️ Skip | MỚI – chờ Khanh duyệt |
| b4 | 📋 Anh có <b>2</b> tin cũ cần cập nhật (đang hiện 2/2):<br><br>2. 🏠 2PN · Sea Breeze Tower, 16.5tr — 21 ngày chưa update<br><br>Chọn trạng thái hoặc bỏ qua tin này nhé 👇<br>✅ Còn trống · ❌ Đã cho thuê · ❓ Ko chắc | 📋 You have <b>2</b> old listings to update (showing 2/2):<br><br>2. 🏠 2BR · Sea Breeze Tower, 16.5M — not updated for 21 days<br><br>Pick a status or skip this one 👇<br>✅ Available · ❌ Rented · ❓ Not sure | MỚI – chờ Khanh duyệt |
| b4 | 2 ✅ | 2 ✅ | MỚI – chờ Khanh duyệt |
| b4 | 2 ❌ | 2 ❌ | MỚI – chờ Khanh duyệt |
| b4 | 2 ❓ | 2 ❓ | MỚI – chờ Khanh duyệt |
| b4 | ✍️ Viết lại tin vừa rồi để đăng | ✍️ Write a post for the listing I just updated | MỚI – chờ Khanh duyệt |
| b4 | Xong! Đã cập nhật 2 tin, bỏ qua 0 tin. | Done! Updated 2 listings, skipped 0. | MỚI – chờ Khanh duyệt |
| m1, m1a | Em tóm tắt lại tin này nhé:<br><br>↗️ (chuyển tiếp từ Kênh Cho Thuê Đà Nẵng)<br><br>🏠 Loại: Căn hộ 2PN<br>📍 Địa chỉ: Coral Bay Suites, Đường Hoàng Sa, Sơn Trà (Mân Thái), tầng 12, căn 1204<br>💰 Giá: 11,5tr/tháng<br>💵 Cọc: 1 tháng<br>📆 Thuê tối thiểu: 6 tháng<br>📐 Diện tích: 68m²<br>🛏️ Phòng ngủ: 2 \| 🛁 Phòng tắm: 2<br>🛋️ Nội thất: Full<br>📱 SĐT: 0900000101<br>📸 Ảnh: 5 ảnh<br>✨ Điểm nổi bật:<br>• View biển<br>• Gần biển<br><br>Đúng hết chưa anh? Chỗ nào chưa đúng anh gõ lại luôn (vd: 2PN, giá 13tr). | Here's a summary of this listing:<br><br>↗️ (forwarded from Kênh Cho Thuê Đà Nẵng)<br><br>🏠 Type: 2BR apartment<br>📍 Address: Coral Bay Suites, Hoang Sa Street, Son Tra (Man Thai), floor 12, unit 1204<br>💰 Price: 11.5M/month<br>💵 Deposit: 1 month<br>📆 Minimum lease: 6 months<br>📐 Area: 68m²<br>🛏️ Bedrooms: 2 \| 🛁 Bathrooms: 2<br>🛋️ Furniture: Full<br>📱 Phone: 0900000101<br>📸 Photos: 5 photos<br>✨ Highlights:<br>• Sea view<br>• Near the beach<br><br>Is everything right? If anything's off, just type the fix (e.g. 2BR, price 13M). | MỘT PHẦN đã duyệt (dòng khung: Today/Time/Client... từ data) + MỚI – chờ Khanh duyệt |
| m1, m1a | Đã lưu ✅ (🏠 2PN · Coral Bay Suites, 11,5tr/tháng 🟢 mới) | Saved ✅ (🏠 2BR · Coral Bay Suites, 11.5M/month 🟢 new) | MỚI – chờ Khanh duyệt |
| m1, m1b | 🏠 Căn vừa đăng 2PN · Coral Bay Suites phù hợp với 2 khách của anh:<br>1. Liu Wei — nhu cầu phù hợp<br>   ✅ Khớp: nhận khách nước ngoài, hợp thời hạn thuê<br>2. Emma Wilson — nhu cầu phù hợp<br>   ✅ Khớp: hồ bơi, nhận khách nước ngoài, hợp thời hạn thuê | 🏠 Your new listing 2BR · Coral Bay Suites fits 2 of your clients:<br>1. Liu Wei — matching needs<br>   ✅ Match: accepts foreigners, lease term fits<br>2. Emma Wilson — matching needs<br>   ✅ Match: pool, accepts foreigners, lease term fits | MỚI – chờ Khanh duyệt |
| m1, m1b | 1. Gửi cho Liu Wei | 1. Send to Liu Wei | MỚI – chờ Khanh duyệt |
| m1, m1b | 2. Gửi cho Emma Wilson | 2. Send to Emma Wilson | MỚI – chờ Khanh duyệt |
| m1, m1b, v2 | Tắt thông báo này | Turn off this alert | đã duyệt (core/bot_text_en_data.json) |
| m1, m1b | Hi Emma Wilson! I found 1 property matching your needs:<br><br>1. 🏠 2BR apartment — Coral Bay Suites, Hoang Sa, Son Tra: VND 11.5M/month<br>   📐 68m², Fully furnished<br>   ✨ Sea view, Near the beach<br>🔗 View photos and details:<br>https://truenest.vn/s/AUyi4j64w1Mg<br><br>Would you like to view it? 😊<br><br><i>👆 Tin nhắn đã soạn xong (🇬🇧 English)</i> | Hi Emma Wilson! I found 1 property matching your needs:<br><br>1. 🏠 2BR apartment — Coral Bay Suites, Hoang Sa, Son Tra: VND 11.5M/month<br>   📐 68m², Fully furnished<br>   ✨ Sea view, Near the beach<br>🔗 View photos and details:<br>https://truenest.vn/s/AUyi4j64w1Mg<br><br>Would you like to view it? 😊<br><br><i>👆 Message ready (🇬🇧 English)</i> | nội dung đã là tiếng Anh; chỉ dòng cuối MỚI – chờ Khanh duyệt |
| m1, m1b, m2 | 📋 Copy tin nhắn | 📋 Copy message | MỚI – chờ Khanh duyệt |
| m1, m1b, m2 | 📝 Đổi mẫu | 📝 Change template | MỚI – chờ Khanh duyệt |
| m1, m1b, m2 | ✅ Đã gửi cho khách | ✅ Sent to client | MỚI – chờ Khanh duyệt |
| m1, m1b, m2 | 🌐 Đổi ngôn ngữ | 🌐 Change language | MỚI – chờ Khanh duyệt |
| m1, m1b, m2 | ⬅️ Chọn lại | ⬅️ Choose again | MỚI – chờ Khanh duyệt |
| m1 | Hi Emma Wilson! I found 1 property matching your needs:<br><br>1. 🏠 2BR apartment — Coral Bay Suites, Hoang Sa, Son Tra: VND 11.5M/month<br>   📐 68m², Fully furnished<br>   ✨ Sea view, Near the beach<br>🔗 View photos and details:<br>https://truenest.vn/s/AUyi4j64w1Mg<br><br>Would you like to view it? 😊 | Hi Emma Wilson! I found 1 property matching your needs:<br><br>1. 🏠 2BR apartment — Coral Bay Suites, Hoang Sa, Son Tra: VND 11.5M/month<br>   📐 68m², Fully furnished<br>   ✨ Sea view, Near the beach<br>🔗 View photos and details:<br>https://truenest.vn/s/AUyi4j64w1Mg<br><br>Would you like to view it? 😊 | đã là tiếng Anh (tin mẫu gửi khách, giữ nguyên) |
| m1, m1b, m1c | Em đã ghi gửi 1 căn cho <b>Emma Wilson</b> ✓. Chị ấy mở link đặt lịch xem là em báo anh ngay. Nếu chị ấy trả lời qua Zalo hay WhatsApp, anh bấm [Khách đã chọn căn] để ghi lại.<br>🌐 https://truenest.vn/s/AUyi4j64w1Mg | I've logged 1 listing sent to <b>Emma Wilson</b> ✓. As soon as she opens the link and books a viewing, I'll let you know. If she replies on Zalo or WhatsApp, tap [Client picked a listing] to record it.<br>🌐 https://truenest.vn/s/AUyi4j64w1Mg | MỚI – chờ Khanh duyệt |
| m1, m1b, m1c, m2 | Khách đã chọn căn | Client picked a listing | MỚI – chờ Khanh duyệt |
| m1, m1c, m2 | Trang khách nhận | Client's page | MỚI – chờ Khanh duyệt |
| m2 | Em đã lưu khách <b>Anna Novak</b> 🔴 ✓<br>💰 2PN Hải Châu <14tr căn hộ | I've saved the client <b>Anna Novak</b> 🔴 ✓<br>💰 2BR Hai Chau <14M apartment | MỚI – chờ Khanh duyệt |
| m2 | 🔍 Tìm tin phù hợp | 🔍 Find matching listings | MỚI – chờ Khanh duyệt |
| m2, m5 | 👀 Xem khách | 👀 View client | MỚI – chờ Khanh duyệt |
| m2 | ➕ Thêm khách khác | ➕ Add another client | MỚI – chờ Khanh duyệt |
| m2 | Em tìm được <b>2</b> tin phù hợp với <b>Anna Novak</b> (1-2):<br><br>1. 🏠 2PN · Green Leaf Apartment, 10,5tr/tháng 🟡 6 ngày<br>📐 65m² \| 🛋️ Full NT \| 🐾 No pet \| 👀 0 xem \| ✅ đang trống ⭐<br><br>2. 🏠 2PN · Sông Hàn Residence, 13,5tr/tháng 🟡 6 ngày<br>📐 72m² \| 🛋️ Full NT \| 🐾 No pet \| 👀 0 xem \| ✅ đang trống ⭐<br><br>Anh bấm số để gửi cho khách nhé 👇 | I found <b>2</b> listings that fit <b>Anna Novak</b> (1-2):<br><br>1. 🏠 2BR · Green Leaf Apartment, 10.5M/month 🟡 6 days<br>📐 65m² \| 🛋️ Fully furnished \| 🐾 No pets \| 👀 0 views \| ✅ available ⭐<br><br>2. 🏠 2BR · Song Han Residence, 13.5M/month 🟡 6 days<br>📐 72m² \| 🛋️ Fully furnished \| 🐾 No pets \| 👀 0 views \| ✅ available ⭐<br><br>Tap a number to send it to the client 👇 | MỚI – chờ Khanh duyệt |
| m2, m5 | Gửi 1 | Send 1 | MỚI – chờ Khanh duyệt |
| m2 | Gửi 2 | Send 2 | MỚI – chờ Khanh duyệt |
| m2, m5 | 📣 Đăng tìm liên môi giới | 📣 Post a request to other brokers | MỚI – chờ Khanh duyệt |
| m2 | Hi Anna Novak! I found 1 property matching your needs:<br><br>1. 🏠 2BR apartment — Green Leaf Apartment, Dien Bien Phu, Thanh Khe: VND 10.5M/month<br>   📐 65m², Fully furnished<br>   ✨ Central location, Lots of natural light<br>🔗 View photos and details:<br>https://truenest.vn/s/Ckk2mAxjvkoy<br><br>Would you like to view it? 😊<br><br><i>👆 Tin nhắn đã soạn xong (🇬🇧 English)</i> | Hi Anna Novak! I found 1 property matching your needs:<br><br>1. 🏠 2BR apartment — Green Leaf Apartment, Dien Bien Phu, Thanh Khe: VND 10.5M/month<br>   📐 65m², Fully furnished<br>   ✨ Central location, Lots of natural light<br>🔗 View photos and details:<br>https://truenest.vn/s/Ckk2mAxjvkoy<br><br>Would you like to view it? 😊<br><br><i>👆 Message ready (🇬🇧 English)</i> | nội dung đã là tiếng Anh; chỉ dòng cuối MỚI – chờ Khanh duyệt |
| m2 | Hi Anna Novak! I found 1 property matching your needs:<br><br>1. 🏠 2BR apartment — Green Leaf Apartment, Dien Bien Phu, Thanh Khe: VND 10.5M/month<br>   📐 65m², Fully furnished<br>   ✨ Central location, Lots of natural light<br>🔗 View photos and details:<br>https://truenest.vn/s/Ckk2mAxjvkoy<br><br>Would you like to view it? 😊 | Hi Anna Novak! I found 1 property matching your needs:<br><br>1. 🏠 2BR apartment — Green Leaf Apartment, Dien Bien Phu, Thanh Khe: VND 10.5M/month<br>   📐 65m², Fully furnished<br>   ✨ Central location, Lots of natural light<br>🔗 View photos and details:<br>https://truenest.vn/s/Ckk2mAxjvkoy<br><br>Would you like to view it? 😊 | đã là tiếng Anh (tin mẫu gửi khách, giữ nguyên) |
| m2 | Em đã ghi gửi 1 căn cho <b>Anna Novak</b> ✓. Khi anh/chị ấy trả lời, anh bấm [Khách đã chọn căn]. Em sẽ nhắc lại sau 2 ngày.<br>🌐 https://truenest.vn/s/Ckk2mAxjvkoy | I've logged 1 listing sent to <b>Anna Novak</b> ✓. When they reply, tap [Client picked a listing]. I'll remind you again in 2 days.<br>🌐 https://truenest.vn/s/Ckk2mAxjvkoy | MỚI – chờ Khanh duyệt |
| m3 | 💡 Tin này có vẻ giống tin <b>2PN · Coral Bay Suites, 11.5tr/tháng</b> anh đã gửi 6 ngày trước.<br><br>Nếu cập nhật:<br>• Giá thuê: 11,5tr → 10,8tr<br>• Điểm nổi bật: View biển, Gần biển → View biển<br>• 5 ảnh đã có, bỏ qua<br><br>Anh chọn giúp em nhé 👇 | 💡 This looks like the listing <b>2BR · Coral Bay Suites, 11.5M/month</b> you sent 6 days ago.<br><br>If you update it:<br>• Rent: 11.5M → 10.8M<br>• Highlights: Sea view, Near the beach → Sea view<br>• 5 photos already saved, skipped<br><br>Please choose 👇 | MỚI – chờ Khanh duyệt |
| m3 | 👀 Xem tin cũ | 👀 View old listing | MỚI – chờ Khanh duyệt |
| m3 | ↩ Xem trong chat | ↩ View in chat | MỚI – chờ Khanh duyệt |
| m3 | ✅ Vẫn tạo mới | ✅ Create new anyway | MỚI – chờ Khanh duyệt |
| m3 | 🔄 Cập nhật tất cả | 🔄 Update all | MỚI – chờ Khanh duyệt |
| m3 | 🧩 Chọn trường… | 🧩 Choose fields… | MỚI – chờ Khanh duyệt |
| m3 | Đã cập nhật căn cũ ✓ | Old listing updated ✓ | MỚI – chờ Khanh duyệt |
| m3 | Xem căn | View listing | MỚI – chờ Khanh duyệt |
| m5, mk | <b>Khách hàng (11):</b><br>1. 👤 Liu Wei 🔴<br>📱 0900000211<br>💰 2PN Sơn Trà 10tr-14tr căn hộ \| ⏳ Chờ chốt xem<br>2. 👤 Lê Thị Thu Trang 🔴<br>📱 0900000205<br>💰 Studio Hải Châu &lt;7,5tr \| 🆕 Mới<br>3. 👤 Emma Wilson 🔴<br>📱 0900000201<br>💰 2PN Sơn Trà 12tr-18tr căn hộ \| 📤 Đã gửi tin<br>4. 👤 Lukas Schneider 🟡<br>📱 0900000204<br>💰 4PN Ngũ Hành Sơn 35tr-60tr villa \| 👀 Đã xem<br><br>Còn 7 khách khác — xem toàn bộ trong app web. | <b>Clients (11):</b><br>1. 👤 Liu Wei 🔴<br>📱 0900000211<br>💰 2BR Son Tra 10M-14M apartment \| ⏳ Viewing to confirm<br>2. 👤 Le Thi Thu Trang 🔴<br>📱 0900000205<br>💰 Studio Hai Chau <7.5M \| 🆕 New<br>3. 👤 Emma Wilson 🔴<br>📱 0900000201<br>💰 2BR Son Tra 12M-18M apartment \| 📤 Message sent<br>4. 👤 Lukas Schneider 🟡<br>📱 0900000204<br>💰 4BR Ngu Hanh Son 35M-60M villa \| 👀 Viewed<br><br>7 more clients — see them all in the web app. | MỚI – chờ Khanh duyệt |
| m5, mk | 1. Liu Wei · 2PN Sơn Trà 10tr-14tr căn… | 1. Liu Wei · 2BR Son Tra 10M-14M apar… | MỚI – chờ Khanh duyệt |
| m5, mk | 2. Lê Thị Thu Trang · Studio Hải Châu… | 2. Le Thi Thu Trang · Studio Hai Chau… | MỚI – chờ Khanh duyệt |
| m5, mk | 3. Emma Wilson · 2PN Sơn Trà 12tr-18tr… | 3. Emma Wilson · 2BR Son Tra 12M-18M… | MỚI – chờ Khanh duyệt |
| m5, mk | 4. Lukas Schneider · 4PN Ngũ Hành Sơn… | 4. Lukas Schneider · 4BR Ngu Hanh Son… | MỚI – chờ Khanh duyệt |
| m5, mk | Xem tất cả trong app | See all in the app | MỚI – chờ Khanh duyệt |
| m5, mk | Thêm thao tác | More actions | MỚI – chờ Khanh duyệt |
| m5 | 👤 <b>Lukas Schneider</b> 🟡<br>📱 SĐT: 0900000204<br>🚻 Giới tính: Nam<br>💰 Nhu cầu: 4PN Ngũ Hành Sơn 35tr-60tr villa<br>🌐 Ngôn ngữ: English<br>   <i>“Ngũ Hành Sơn, 4 PN, villa, tối đa 60.000.000”</i><br>⏰ Mức gấp: 🟡 Bình thường<br>📌 Trạng thái: 👀 Đã xem<br>📝 Ghi chú:<br>Family of 5 with a dog, needs a private pool and garden. Kids start at the international school in January.<br>📅 Lịch sắp tới: Đã hẹn | 👤 <b>Lukas Schneider</b> 🟡<br>📱 Phone: 0900000204<br>🚻 Gender: Male<br>💰 Needs: 4BR Ngu Hanh Son 35M-60M villa<br>🌐 Language: English<br>   <i>“Ngu Hanh Son, 4 BR, villa, up to 60,000,000”</i><br>⏰ Urgency: 🟡 Normal<br>📌 Status: 👀 Viewed<br>📝 Notes:<br>Family of 5 with a dog, needs a private pool and garden. Kids start at the international school in January.<br>📅 Upcoming viewing: Booked | MỚI – chờ Khanh duyệt |
| m5 | 🏠 Gợi ý tin | 🏠 Suggest listings | MỚI – chờ Khanh duyệt |
| m5 | 📤 Gửi tin cho khách | 📤 Send message | đã duyệt (core/bot_text_en_data.json) |
| m5 | 📅 Đặt lịch xem | 📅 Book a viewing | MỚI – chờ Khanh duyệt |
| m5 | ✏️ Sửa trong app | ✏️ Edit in app | MỚI – chờ Khanh duyệt |
| m5 | ➕ Thêm thao tác | ➕ More actions | MỚI – chờ Khanh duyệt |
| m5 | ⬅️ Danh sách | ⬅️ List | MỚI – chờ Khanh duyệt |
| m5 | Em tìm được <b>1</b> tin phù hợp với <b>Lukas Schneider</b> (1-1):<br><br>1. 🏠 Villa 4PN · Trường Sa, Ngũ Hành Sơn, 55tr/tháng 🟢 2 ngày<br>📐 320m² \| 🛋️ Full NT \| 🐾 Pet OK \| 👀 0 xem \| ✅ đang trống ⭐<br>   ✅ Khớp: hồ bơi, sân vườn, nhận khách nước ngoài, hợp thời hạn thuê<br><br>Anh bấm số để gửi cho khách nhé 👇 | I found <b>1</b> listing that fits <b>Lukas Schneider</b> (1-1):<br><br>1. 🏠 4BR villa · Truong Sa, Ngu Hanh Son, 55M/month 🟢 2 days<br>📐 320m² \| 🛋️ Fully furnished \| 🐾 Pets OK \| 👀 0 views \| ✅ available ⭐<br>   ✅ Match: pool, garden, accepts foreigners, lease term fits<br><br>Tap a number to send it to the client 👇 | MỚI – chờ Khanh duyệt |
| m5 | 📣 Đăng tìm liên môi giới cho <b>Lukas Schneider</b>?<br>Em sẽ gửi nhu cầu này tới các môi giới có căn khớp:<br>💰 4PN · Ngũ Hành Sơn · 35tr-60tr · villa<br>Chỉ hiện nhu cầu, không lộ tên và SĐT khách. | 📣 Post a request to other brokers for <b>Lukas Schneider</b>?<br>I'll send this need to brokers who have a matching listing:<br>💰 4BR · Ngu Hanh Son · 35M-60M · villa<br>Only the need is shown, not the client's name or phone number. | MỚI – chờ Khanh duyệt |
| m5 | 📣 Đăng tìm | 📣 Post request | MỚI – chờ Khanh duyệt |
| m5 | ⬅️ Quay lại | ⬅️ Back | MỚI – chờ Khanh duyệt |
| m5 | Em đã đăng tìm liên môi giới rồi nhé ✓<br>Em báo ngay khi có anh em gửi căn phù hợp cho anh. (Đã báo cho 1 môi giới có căn khớp.) | I've posted your request to other brokers ✓<br>I'll tell you as soon as someone sends a matching listing. (1 broker with a matching listing has been notified.) | MỚI – chờ Khanh duyệt |
| m5 | ✓ Đã gửi 10:00 | ✓ Sent 10:00 | MỚI – chờ Khanh duyệt |
| m5 | 🎉 Có môi giới phản hồi cho khách <b>Lukas Schneider</b> (1). | 🎉 A broker has replied for the client <b>Lukas Schneider</b> (1). | MỚI – chờ Khanh duyệt |
| m5 | 👀 Xem đề xuất | 👀 View proposal | MỚI – chờ Khanh duyệt |
| v1 | 📅 <b>Khách vừa đặt lịch xem!</b><br><br>👤 Emma Wilson<br>📱 0900000201 · Khách chọn Telegram<br>🏠 2PN · Coral Bay Suites<br>📅 Muốn xem: Thứ 4, 2/12 · buổi sáng (từ 09:00)<br>📌 Trạng thái tin: đang đăng | 📅 <b>A client just booked a viewing!</b><br><br>👤 Emma Wilson<br>📱 0900000201 · Client chose Telegram<br>🏠 2BR · Coral Bay Suites<br>📅 Wants to view: Wed, 2 Dec · morning (from 09:00)<br>📌 Listing status: live | MỚI – chờ Khanh duyệt |
| v1 | ✅ 09:00 | ✅ 09:00 | MỚI – chờ Khanh duyệt |
| v1 | ✅ 10:00 | ✅ 10:00 | MỚI – chờ Khanh duyệt |
| v1 | ✅ 11:00 | ✅ 11:00 | MỚI – chờ Khanh duyệt |
| v1 | 🕙 Giờ khác | 🕙 Another time | MỚI – chờ Khanh duyệt |
| v1 | 🚫 Từ chối | 🚫 Decline | MỚI – chờ Khanh duyệt |
| v1 | 👀 Xem chi tiết | 👀 View details | MỚI – chờ Khanh duyệt |
| v1 | Nhắn Telegram | Message on Telegram | MỚI – chờ Khanh duyệt |
| v1 | Đã xác nhận lịch xem ✓<br>🕙 Thứ 4, 2/12 lúc 11:00<br>👤 Emma Wilson · 📱 0900000201 · Khách chọn Telegram | Viewing confirmed ✓<br>🕙 Wed, 2 Dec at 11:00<br>👤 Emma Wilson · 📱 0900000201 · Client chose Telegram | MỚI – chờ Khanh duyệt |
| v2 | ⏰ Anh ơi, còn 30 phút nữa là lịch xem nhà.<br><br>Khách: Emma Wilson<br>Điện thoại: 0900000201<br>Thời gian: 11:00, 02/12/2026<br>Căn xem:<br>• 2PN Coral Bay Suites 11,5tr | ⏰ Heads up: your viewing is in 30 minutes.<br><br>Client: Emma Wilson<br>Phone: 0900000201<br>Time: 11:00, 02/12/2026<br>Listings:<br>• 2BR Coral Bay Suites 11.5M | MỘT PHẦN đã duyệt (dòng khung: Today/Time/Client... từ data) + MỚI – chờ Khanh duyệt |
| v2 | Xem lịch trong app | View in app | đã duyệt (core/bot_text_en_data.json) |
| v2 | 💬 Sáng nay anh dẫn Emma Wilson đi xem:<br>• 2PN Coral Bay Suites 11,5tr<br><br>Khách phản ứng thế nào ạ? | 💬 This morning you took Emma Wilson to see:<br>• 2PN Coral Bay Suites 11,5tr<br><br>How did the client react? | đã duyệt (core/bot_text_en_data.json) |
| v2 | ✅ Đã xem | ✅ Viewed | đã duyệt (core/bot_text_en_data.json) |
| v2 | 👍 Khách thích | 👍 Client liked it | đã duyệt (core/bot_text_en_data.json) |
| v2 | 🚫 Không đến | 🚫 No-show | đã duyệt (core/bot_text_en_data.json) |
| v2 | ❌ Hủy lịch | ❌ Cancel viewing | đã duyệt (core/bot_text_en_data.json) |
| v2 | 📱 Mở buổi xem trong app | 📱 Open viewing in the app | MỚI – chờ Khanh duyệt |
| v2 | Đã ghi: Khách thích ✓ | Noted: Client liked it ✓ | MỚI – chờ Khanh duyệt |
| mk, mq | Hôm nay<br>• 2 yêu cầu chờ chốt — Khách đã gửi giờ xem, chờ anh xác nhận<br>• Trần Minh Khoa — 09:30 · 2PN · Green Leaf Apartment<br>• Emma Wilson — 11:00 · 2PN · Coral Bay Suites | Today<br>• 2 requests to confirm — Clients sent viewing times. Confirm them.<br>• Trần Minh Khoa — 09:30 · 2BR · Green Leaf Apartment<br>• Emma Wilson — 11:00 · 2BR · Coral Bay Suites | đã duyệt (core/bot_text_en_data.json; engine dịch trọn) |
| mk, mq | Quản lý căn | Listings | đã duyệt (core/bot_text_en_data.json) |
| mk, mq | Quản lý khách | Clients | đã duyệt (core/bot_text_en_data.json) |
| mk, mq | Hồ sơ | Profile | đã duyệt (core/bot_text_en_data.json) |
| mk, mq | Cài đặt | Settings | đã duyệt (core/bot_text_en_data.json) |
| mq | Nhập căn | Add listing | MỚI – chờ Khanh duyệt |
| mq | Danh sách căn | Listing list | MỚI – chờ Khanh duyệt |
| mq | Mở Quản lý căn | Open Listings | MỚI – chờ Khanh duyệt |
| mq | <b>📋 Tin của anh (26):</b><br>1. 🏠 2PN · Coral Bay Suites, 11,5tr/tháng 🟢 mới<br>📐 68m² \| 🛋️ Full NT \| 🐾 Pet OK \| 👀 0 xem \| ✅ đang trống<br>━━━━━━━━━━━━<br>2. 🏠 3PN · Sông Hàn Residence, 28tr/tháng 🟢 mới<br>📐 112m² \| 🛋️ Full NT \| 👀 0 xem \| ✅ đang trống<br>━━━━━━━━━━━━<br>3. 🏠 3PN · Mỹ Khê Horizon, 45tr/tháng 🟢 mới<br>📐 160m² \| 🛋️ Full NT \| 👀 0 xem \| ✅ đang trống<br>━━━━━━━━━━━━<br>4. 🏠 2PN · Sea Breeze Tower, 16,5tr/tháng 🟢 1 ngày<br>📐 78m² \| 🛋️ Full NT \| 🐾 Pet OK \| 👀 0 xem \| ✅ đang trống<br>━━━━━━━━━━━━<br>5. 🏠 Villa 5PN · Hoàng Sa, Sơn Trà, 75tr/tháng 🟢 1 ngày<br>📐 400m² \| 🛋️ Full NT \| 🐾 Pet OK \| 👀 0 xem \| ✅ đang trống | <b>📋 Your listings (26):</b><br>1. 🏠 2BR · Coral Bay Suites, 11.5M/month 🟢 new<br>📐 68m² \| 🛋️ Fully furnished \| 🐾 Pets OK \| 👀 0 views \| ✅ available<br>━━━━━━━━━━━━<br>2. 🏠 3BR · Song Han Residence, 28M/month 🟢 new<br>📐 112m² \| 🛋️ Fully furnished \| 👀 0 views \| ✅ available<br>━━━━━━━━━━━━<br>3. 🏠 3BR · My Khe Horizon, 45M/month 🟢 new<br>📐 160m² \| 🛋️ Fully furnished \| 👀 0 views \| ✅ available<br>━━━━━━━━━━━━<br>4. 🏠 2BR · Sea Breeze Tower, 16.5M/month 🟢 1 day<br>📐 78m² \| 🛋️ Fully furnished \| 🐾 Pets OK \| 👀 0 views \| ✅ available<br>━━━━━━━━━━━━<br>5. 🏠 5BR villa · Hoang Sa, Son Tra, 75M/month 🟢 1 day<br>📐 400m² \| 🛋️ Fully furnished \| 🐾 Pets OK \| 👀 0 views \| ✅ available | MỚI – chờ Khanh duyệt |
| mq | ● Tất cả | ● All | MỚI – chờ Khanh duyệt |
| mq | Đang trống | Available | MỚI – chờ Khanh duyệt |
| mq | Không còn trống | Not available | MỚI – chờ Khanh duyệt |
| mq | 🔎 Lọc theo PN · Giá · Khu vực | 🔎 Filter by beds · price · area | MỚI – chờ Khanh duyệt |
| mq | 1 | 1 | MỚI – chờ Khanh duyệt |
| mq | 2 | 2 | MỚI – chờ Khanh duyệt |
| mq | 3 | 3 | MỚI – chờ Khanh duyệt |
| mq | 4 | 4 | MỚI – chờ Khanh duyệt |
| mq | 5 | 5 | MỚI – chờ Khanh duyệt |
| mq | ➡️ Xem thêm | ➡️ See more | MỚI – chờ Khanh duyệt |
| mk | Thêm khách | Add client | MỚI – chờ Khanh duyệt |
| mk | Danh sách khách | Client list | MỚI – chờ Khanh duyệt |
| mk | Khách cần căn | Clients needing a listing | MỚI – chờ Khanh duyệt |
| mk | Mở Quản lý khách | Open Clients | MỚI – chờ Khanh duyệt |
| mkho | Trang Môi giới cá nhân | My personal agent page | MỚI – chờ Khanh duyệt |
| inl | Chat với khách | Chat with clients | MỚI – chờ Khanh duyệt |
## B. TN_JOURNEY (bản vẽ tay từ v5: chữ trong dữ liệu + lời Daisy)

Hàng giữ nguyên tin gốc: `Coral Bay is perfect. I'll take it!...` (khách, đã là tiếng Anh) và `12500000` (môi giới gõ) không đổi. Màn client /s/ trong journey (`data.s`) đã là tiếng Anh.

| Loại | vi | en | Trạng thái |
|---|---|---|---|
| cap | Môi giới Nguyễn Hải Yến tìm căn cho Emma Wilson | Agent Nguyễn Hải Yến finds homes for Emma Wilson | MỚI |
| cap | Emma nhận tin Hải Yến gửi trên Telegram | Emma gets Hải Yến's message on Telegram | MỚI |
| cap | Hải Yến · bot Daisy báo ngay | Hải Yến · Daisy lets you know right away | MỚI |
| cap | Thứ 5, 3/12 · 08:30 | Thu, 3 Dec · 08:30 | MỚI |
| cap | Sau buổi xem | After the viewing | MỚI |
| cap | Emma ký HĐ · trạng thái: Đã kí HĐ | Emma signs the lease · status: Lease signed | MỚI |
| cap | Trọn vòng: gửi → xem → ký → hoa hồng | Full loop: send → view → sign → commission | MỚI |
| nhãn | Môi giới · Hải Yến | Agent · Hải Yến | MỚI |
| nhãn | Khách · Emma | Client · Emma | MỚI |
| tên | Daisy (name) / bot (sub) | Daisy / bot | giữ nguyên |
| tin Daisy→khách | Căn cho Emma Wilson · 12,5tr | Home for Emma Wilson · 12.5M | MỚI |
| nút | Mở căn | Open listing | MỚI (trùng nút b4 «Mở căn») |
| tin Daisy→MG | 📅 <b>Khách vừa đặt lịch xem!</b> ... Muốn xem: Thứ 5, 3/12 · buổi sáng (từ 09:00) | 📅 <b>A client just booked a viewing!</b> ... Wants to view: Thu, 3 Dec · morning (from 09:00) | MỚI (cùng khuôn v1[0], đổi ngày) |
| nút | ✅ 09:00 / 🕙 Giờ khác / 🚫 Từ chối / 👀 Xem chi tiết / Nhắn Telegram | ✅ 09:00 / 🕙 Another time / 🚫 Decline / 👀 View details / Message on Telegram | MỚI |
| tin | Đã xác nhận lịch xem ✓ 🕙 Thứ 5, 3/12 lúc 09:00 | Viewing confirmed ✓ 🕙 Thu, 3 Dec at 09:00 | MỚI |
| tin | ⏰ Anh ơi, còn 30 phút nữa là lịch xem nhà. ... | ⏰ Heads up: your viewing is in 30 minutes. ... (engine to_en, một phần: dòng «Điện thoại:» chưa dịch -> «Phone:») | MỘT PHẦN đã duyệt + MỚI (dòng Phone) |
| nút | Xem lịch trong app / Tắt thông báo này | View in app / Turn off this alert | đã duyệt |
| tin | 💬 Sáng nay anh dẫn Emma Wilson đi xem: ... | 💬 This morning you took Emma Wilson to see: ... How did the client react? | đã duyệt |
| nút | ✅ Đã xem / 👍 Khách thích / 🚫 Không đến / ❌ Hủy lịch | ✅ Viewed / 👍 Client liked it / 🚫 No-show / ❌ Cancel viewing | đã duyệt |
| nút | 📱 Mở buổi xem trong app | 📱 Open viewing in the app | MỚI |
| tin | Đã ghi: Khách thích ✓ | Noted: Client liked it ✓ | MỚI |
| tin | 🎉 Chúc mừng anh! Khách <b>Emma Wilson</b> đã kí HĐ căn <b>2PN · Coral Bay Suites</b>! Hoa hồng giao dịch này bao nhiêu ạ? (Gõ số tiền, vd: 7500000) | 🎉 Congratulations! <b>Emma Wilson</b> has signed the lease for <b>2BR · Coral Bay Suites</b>!<br><br>What's the commission on this deal?<br>(Type the amount, e.g. 7500000) | MỚI |
| nút | ⏭️ Bỏ qua | ⏭️ Skip | MỘT PHẦN («Bỏ qua»→«Skip» đã duyệt; thêm emoji) |
| tin | Đã lưu giao dịch Emma Wilson: hoa hồng 12,5tr 🎉 Căn 2PN · Coral Bay Suites đã chuyển sang Đã cho thuê. | Deal saved for Emma Wilson: commission 12.5M 🎉 2BR · Coral Bay Suites is now marked Rented. | MỚI |
| nút | ☰ Trang chính / Nhắn Telegram | ☰ Home / Message on Telegram | ☰ Home đã duyệt; Nhắn… MỚI |
| match.title | Căn hợp với khách | Listings for this client | đã duyệt (i18n-en.js «Căn phù hợp với khách»; nếu giữ đúng chữ «Căn hợp với khách» thì MỚI) |
| match.tags | 12 – 18tr/tháng · Sơn Trà · Căn hộ | 12 – 18M/month · Son Tra · Apartment | Apartment đã duyệt; còn lại MỚI (dạng giá theo reqEn: «M») |
| match.sec | 4 căn hợp | 4 matched | đã duyệt («{n} căn hợp») |
| match.best | Chọn 3 căn hợp nhất | Pick the best 3 | đã duyệt |
| match.hint | Chạm ô tròn để chọn nhiều căn, gửi chung một tin. | Tap the circles to pick several listings and send them in one message. | đã duyệt |
| match.bottom | Gửi 3 căn cho Emma Wilson | Send 3 listings | đã duyệt («Gửi {n} căn đề xuất»); hoặc «Send 3 to Emma Wilson» MỚI |
| match.rows | Trống ngay / Từ 11/12 / An Hải / Sơn Trà | Available now / From 11 Dec / An Hai / Son Tra | «Trống ngay» đã duyệt; «Từ 11/12» MỚI; địa danh bỏ dấu như bot |
| review.h1 | Xem lại trước khi gửi | Review before sending | đã duyệt |
| review.sub | 3 căn cho 1 khách | 3 listings for 1 client | MỚI |
| review.summary | 2PN Sơn Trà 12tr-18tr căn hộ | 2BR Son Tra 12M-18M apartment | engine reqEn (định dạng riêng) |
| review.age | Hôm nay / 1 ngày / 5 ngày | Today / 1 day / 5 days | Today đã duyệt; còn lại MỚI |
| review.templates | Mẫu chào / Mẫu ngắn / Mẫu nhắc xem nhà | Greeting / Short / Viewing reminder | đã duyệt |
| review.langs[0] | Tiếng Việt | Vietnamese | MỚI (các ngôn ngữ khác là tên riêng, giữ nguyên) |
| picker.title | Chọn cuộc trò chuyện | Choose a chat | MỚI (cửa sổ Telegram; en đã có «Choose a chat to send to») |
| picker.search | Tìm kiếm | Search | MỚI (cửa sổ Telegram) |
| picker.toast | Chọn cuộc trò chuyện để gửi | Choose a chat to send to | đã duyệt |

## C. Tên Daisy bản en + câu thay cho dòng «English is coming soon»

**Tên Daisy:** hiện `Daisy · Trợ lý ảo TrueNest` (TN_DEMOS[x].name, build tại landing/tools). Đề xuất en: **`Daisy · TrueNest agent assistant`** (song song với Ember: `Ember · TrueNest renter assistant`; landing en gọi người dùng là «agents», nên dùng «agent assistant»). MỚI – chờ Khanh duyệt. Phương án khác: `Daisy · TrueNest virtual assistant` (dịch sát «Trợ lý ảo»).

**landing/src/strings.json `idx.003`** (hiện: «<b>English is coming soon.</b> The agent app is in Vietnamese for now, so the screens on this page show the Vietnamese app.»). Thay bằng (khi toàn bộ ảnh + demo trên trang đã là tiếng Anh):

> **The agent app now speaks English.** Switch it in Settings › Language. The screens and chats on this page are shown in English.

Nếu bot Daisy CHƯA có bản English ở lúc ra trang (hiện bảng duyệt mới 361 cặp, luồng nhập tin/liên môi giới chưa có): dùng bản thận trọng:

> **The agent app is available in English** (Settings › Language). Daisy's chat messages on this page are previews of the English wording.

**`hd.019`** cũng nói «The agent app is in Vietnamese for now; English is coming soon.» — cần sửa cùng đợt: «The agent app is available in English and Vietnamese. Daisy writes posts in 5 languages: ...» (phần còn lại giữ).

Tất cả câu trong mục C: MỚI – chờ Khanh duyệt.
