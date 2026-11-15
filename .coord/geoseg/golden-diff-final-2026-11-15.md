# GEOSEG - golden-diff cuoi (15/11/2026)

Cach sinh: `.coord/geoseg/golden_dump.py` (duong dan golden chinh ve worktree nay) chay tren main 4f31cdef va tren nhanh geoseg-rebased sau luat nguong 85%; so bang `golden_diff.py`. Mot "ca" = mot van ban x mot reader (listing / client). KHONG sua `golden_multicity1.json` tay.

**Tong: 383 ca doi so voi main** (RID 51, golden 332; bang duoi). Lich su: 383 (nhanh truoc GEOFIX) -> 403 (sau GEOFIX hem/cau, 14/11) -> 383 (sau luat nguong 85%, 15/11).

## Doi chieu so hoc 383 -> 403 -> 383
Lan 14/11 (GEOFIX): co 34 ca (van ban x reader) ma gia tri doi giua ban truoc va sau sua. Phan loai theo "khac main hay khong":
- 26 ca vốn BANG main, nay KHAC main (+26): cac van ban golden hem/duong co khoa moi (Pham Nhu Xuong 1/108/3, 1/108/3/24, 1/108/44; K18 Ly Thuong Kiet; B1 - Hong Phuoc; moi khoa 2 van ban x 2 reader, tru cac ca nam o 2 nhom duoi).
- 6 ca vốn KHAC main, nay VE LAI bang main (-6): 4 ca listing HVT hem 138/97/40 va 202/75/14 (main Lien Chieu, truoc sua trong, nay Lien Chieu) + 2 ca RID "An Trung ... Tran Thi Ly" (main Son Tra, truoc sua trong, nay Son Tra).
- 2 ca khac main ca truoc lan sau, chi doi gia tri (0 vao tong): K391 Nguyen Van Linh listing (main Hai Chau, truoc sua trong, nay Thanh Khe) x 2 van ban.
383 + 26 - 6 = 403. Cach dem sai o bao cao 14/11 ("32 trong->co + 2 ve main"): 32 la so ca nhan 'trong -> co quan' so voi ban TRUOC SUA, khong phai so voi main, nen khong cong thang vao 383.
Lan 15/11 (nguong 85%): doi 20 ca (13 tin RID + 6 golden listing + 1 tin RID khong ro khoa; tat ca Tran Hung Dao, trong -> Son Tra). Ca 20 ca deu la ca main da la Son Tra, nen ve lai bang main: 403 - 20 = 383. (Bang 383 luc dau la ngau nhien ve so; hai tap 383 khong cung ca.)

## Bang theo nhom (so voi main)

Nguồn: `golden_dump.py` chạy trên main (cũ) và nhánh geoseg (mới); mọi ca đổi ở listing reader (`guess_area`) hoặc client reader (`guess_client_area`). KHÔNG sửa `golden_multicity1.json` trước khi Khanh duyệt.

- RID / client / trống -> có quận: **1**
- RID / listing / có quận -> trống: **8**
- RID / listing / quận A -> quận B: **3**
- RID / listing / trống -> có quận: **39**
- golden / client / có quận -> trống: **16**
- golden / client / cùng quận, đổi phường: **6**
- golden / client / quận A -> quận B: **30**
- golden / client / trống -> có quận: **136**
- golden / listing / có quận -> trống: **48**
- golden / listing / quận A -> quận B: **16**
- golden / listing / trống -> có quận: **80**


## RID / client / trống -> có quận (1)

- khoá `an my 7`: 1 ca

- `an my 7` | An Mỹ 7 ₫1,55[phone] | (trống)/- -> Sơn Trà/-

## RID / listing / có quận -> trống (8)

- khoá `nguyen van linh`: 3 ca
- khoá `hung vuong`: 2 ca
- khoá `kiet hung vuong`: 1 ca
- khoá `nguyen hoang`: 1 ca
- khoá `le dinh ly`: 1 ca

- `hung vuong` | 🏠 STUDIO HÙNG VƯƠNG – 8TR/THÁNG ₫8,000,000 - 55 🏠 STUDIO HÙNG VƯƠNG – 8TR/THÁNG 📍 Hùng Vương – ngay trung tâm  | Hải Châu/- -> (trống)/-
- `kiet hung vuong` | 🌸🏡 CHO THUÊ NHÀ 3 TẦNG – KIỆT HÙNG VƯƠNG, ĐÀ NẴNG 📍 Vị trí: Kiệt Hùng Vương, cách đường chính chỉ 5 căn nhà 📐  | Hải Châu/- -> (trống)/-
- `hung vuong` | 🔥 STUDIO HÙNG VƯƠNG – TÒA MỚI | GIÁ 7TR 🔥 📍 Hùng Vương – Đà Nẵng 🏠 Studio – tòa mới, nội thất mới keng ✨ 💰 Giá | Hải Châu/- -> (trống)/-
- `nguyen van linh` | 1 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp ₫13,000,000 📍 Nguyễn Văn Linh, Da Nang 🛏️ 1 Bedroom 💰 13,000,0 | Hải Châu/- -> (trống)/-
- `nguyen van linh` | STUDIO NEAR AIRPORT ₫5,500,000 - 55 🏡✨ COZY STUDIO FOR RENT – NGUYEN VAN LINH, DA NANG | 5-MIN WALK TO THE AIR | Hải Châu/- -> (trống)/-
- `nguyen hoang` | 🏠 CHO THUÊ NHÀ NGUYÊN CĂN 2 TẦNG – NGUYỄN HOÀNG, 3PN, NHÀ MỚI ĐẸP 💰 Giá thuê chỉ 13 triệu/tháng 📍 Kiệt 3m đườn | Hải Châu/- -> (trống)/-
- `le dinh ly` | Cho thuê nhà nguyên căn mặt tiền kinh doanh Lê Đình Lý, 25 triệu ₫1 Cho thuê nhà nguyên căn mặt tiền kinh doan | Hải Châu/- -> (trống)/-
- `nguyen van linh` | 📣 1-BEDROOM APARTMENT FOR RENT – IMMEDIATELY AVAILABLE 🏡 Located on Phan Thanh Street (accessible by car; para | Hải Châu/- -> (trống)/-

## RID / listing / quận A -> quận B (3)

- khoá `an cu 3`: 2 ca
- khoá `tran tan moi`: 1 ca

- `an cu 3` | 2 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp ₫20,000,000 🏡 AN CƯ 3 – NHÀ NGUYÊN CĂN 2PN – FULL NỘI THẤT 📍 Đ | Ngũ Hành Sơn/- -> Sơn Trà/-
- `an cu 3` | 🏡 **HOUSE FOR RENT – AN CƯ 3 STREET | NEAR MY KHE BEACH** 📍 **An Cu 3** | 🌊 Near My Khe Beach 🛏️ **2BR | 1 bat | Ngũ Hành Sơn/- -> Sơn Trà/-
- `tran tan moi` | ✨ SPACIOUS 2-BEDROOM APARTMENT – SPECIAL PRICE ₫9,000,000 - 50214 📍 Address: Trần Tấn Mới, Đà Nẵng 💰 Special r | Thanh Khê/- -> Hải Châu/-

## RID / listing / trống -> có quận (39)

- khoá `doan khue`: 11 ca
- khoá `tran thi ly`: 10 ca
- khoá `tran bach dang`: 6 ca
- khoá `cau tran thi ly`: 3 ca
- khoá `kinh duong vuong`: 2 ca
- khoá `phan huy ich`: 2 ca
- khoá `me thu`: 1 ca
- khoá `hai phong`: 1 ca
- khoá `tran minh tong`: 1 ca
- khoá `an my 7`: 1 ca
- khoá `thanh huy 1`: 1 ca

- `doan khue` | 🔥 1-BEDROOM APARTMENT FOR RENT | ĐOÀN KHUÊ | 11.5M 🔥 ₫11,500 - 55 🔥 1-BEDROOM APARTMENT FOR RENT | ĐOÀN KHUÊ 🔥 | (trống)/- -> Ngũ Hành Sơn/-
- `tran bach dang` | ✨ **HIGH-FLOOR 1-BEDROOM APARTMENT – DRAGON BRIDGE VIEW** ✨ Looking for a comfortable place to **live and work | (trống)/- -> Ngũ Hành Sơn/-
- `me thu` | 📍 Location: Me Thu Street – quiet area, close to gym, parks & mall • Brand new apartment • Fully furnished • A | (trống)/- -> Cẩm Lệ/-
- `doan khue` | Cho thuê nguyên căn 3 tầng Đoàn Khuê, KĐT Nam Việt Á -5PN - 27 triệu/ tháng - Diện tích: 100m2 x 3 tầng - Công | (trống)/- -> Ngũ Hành Sơn/-
- `hai phong` | 4 Beds 4 Baths House ₫22 🏡 MODERN 4BR HOUSE FOR RENT – HAI PHONG STREET, DA NANG ✨ 📍 Hai Phong Street, Da Nang | (trống)/- -> Thanh Khê/-
- `kinh duong vuong` | 🏠 PHÒNG TRỐNG SẴN – KINH DƯƠNG VƯƠNG 📍 Kinh Dương Vương 🛏️ Phòng 301 💰 Giá: 6.500.000đ/tháng ✨ Trống sẵn – vào | (trống)/- -> Liên Chiểu/-
- `cau tran thi ly` | Cho thuê nhà đẹp ₫55,000 - 55 ⭐️CHO THUÊ NHÀ KHU EURO VILLAGE – GẦN CẦU TRẦN THỊ LÝ 📍 Vị trí đẹp, khu dân cư c | (trống)/- -> Ngũ Hành Sơn/-
- `tran thi ly` | 🍃FOR RENT | LUXURY 4-BEDROOM HOUSE IN EURO VILLAGE – NEAR TRAN THI LY BRIDGE __________ “A premium fully furni | (trống)/- -> Ngũ Hành Sơn/-
- `cau tran thi ly` | 💥💥CHO THUÊ NHÀ KHU EURO VILLAGE 1 – GẦN CẦU TRẦN THỊ LÝ 📍 Vị trí đẹp, khu dân cư cao cấp Euro Village, thuận t | (trống)/- -> Ngũ Hành Sơn/-
- `tran thi ly` | 4 Beds 3 Baths House ₫55 🏡 4BR HOUSE FOR RENT – EURO VILLAGE, NEAR TRAN THI LY BRIDGE ✨ 📍 Euro Village, Da Nan | (trống)/- -> Ngũ Hành Sơn/-
- `tran thi ly` | 🏡 4-BEDROOM HOUSE FOR RENT – EURO VILLAGE 📍 Location: Euro Village, near Tran Thi Ly Bridge 🛏️ B ₫55 - 55 🏡 4- | (trống)/- -> Ngũ Hành Sơn/-
- `tran thi ly` | 🏡 𝟒-𝑩𝑬𝑫𝑹𝑶𝑶𝑴 𝑯𝑰𝑮𝑯-𝑬𝑵𝑫 𝑯𝑶𝑼𝑺𝑬 𝑭𝑶𝑹 𝑹𝑬𝑵𝑻 – 𝑬𝑼𝑹𝑶 𝑽𝑰𝑳𝑳𝑨𝑮𝑬, 𝑫𝑨 𝑵𝑨𝑵𝑮 📍 Euro Village – Near Tran Thi Ly Bridge 🛏️ 4 Bedr | (trống)/- -> Ngũ Hành Sơn/-
- `cau tran thi ly` | 𝗛𝗢𝗨𝗦𝗘 𝗙𝗢𝗥 𝗥𝗘𝗡𝗧 | 𝗘𝗨𝗥𝗢 𝗩𝗜𝗟𝗟𝗔𝗚𝗘 – DA NANG ₫55,000 - 55 🏡 𝗛𝗢𝗨𝗦𝗘 𝗙𝗢𝗥 𝗥𝗘𝗡𝗧 | 𝗘𝗨𝗥𝗢 𝗩𝗜𝗟𝗟𝗔𝗚𝗘 – 𝗡𝗘𝗔𝗥 𝗧𝗥𝗔𝗡 𝗧𝗛𝗜 𝗟𝗬 𝗕𝗥𝗜𝗗𝗚𝗘 | (trống)/- -> Ngũ Hành Sơn/-
- `tran thi ly` | 🌷HOUSE FOR RENT IN EURO VILLAGE – NEAR TRAN THI LY BRIDGE ☎️Contact : +84 799 856568 ( Zalo/Whatsapp/Wechat/Te | (trống)/- -> Ngũ Hành Sơn/-
- `doan khue` | 2 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp ₫13,500,000 🔥 2BR APARTMENT FOR RENT | ĐOÀN KHUÊ 📍 399 Đoàn Kh | (trống)/- -> Ngũ Hành Sơn/-
- `tran bach dang` | 🏡 STUDIO 4TR5 | FULL NỘI THẤT | CÓ BẾP | TRẦN BẠCH ĐẰNG | TRỐNG sẵn🔥 📌Địa chỉ: 2xx Trần Bạch Đằng - P2C, P2D,  | (trống)/- -> Ngũ Hành Sơn/-
- `kinh duong vuong` | 2 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp ₫7,000,000 🏡🔥 AFFORDABLE 2-BEDROOM FULLY FURNISHED APARTMENT W | (trống)/- -> Liên Chiểu/-
- `doan khue` | 2 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp ₫21,000,000 🌟 PREMIUM 2BR APARTMENT FOR RENT | CAMELLIA APARTM | (trống)/- -> Ngũ Hành Sơn/-
- `doan khue` | 🌟 PREMIUM 2BR APARTMENT FOR RENT | CAMELLIA APARTMENT 📍 Đoàn Khuê, Da Nang 🏠 2 Bedrooms 💰 21,000,000 VND/month | (trống)/- -> Ngũ Hành Sơn/-
- `doan khue` | 2 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp ₫21,000,000 🏡 **CĂN HỘ 2PN ĐOÀN KHUÊ – NAM VIỆT Á | 21TR/THÁNG | (trống)/- -> Ngũ Hành Sơn/-
- `phan huy ich` | 🏡 SANDY HOUSE 3 APARTMENT (OWNER) – 45 PHAN HUY ICH STREET - Available on October 16 (Or a few days earlier if | (trống)/- -> Ngũ Hành Sơn/-
- `tran minh tong` | 1 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp ₫5,500,000 🏡 CĂN HỘ HIỆN ĐẠI, ĐẦY ĐỦ NỘI THẤT – TRẦN MINH TÔNG | (trống)/- -> Liên Chiểu/-
- `doan khue` | 🔥🏡 CĂN HỘ 2PN CÓ BAN CÔNG – ĐOÀN KHUÊ 🏡🔥 📍 Địa chỉ: Đoàn Khuê 🛏 Loại căn hộ: 2 phòng ngủ 🌿 Có ban công thoáng  | (trống)/- -> Ngũ Hành Sơn/-
- `an my 7` | An Mỹ 7 ₫1,55[phone] | (trống)/- -> Sơn Trà/-
- `tran thi ly` | 1-Bedroom Apartment – Suncosmo, Under Tran Thi Ly Bridge 📍 Location: Suncosmo Building, Tran Thi Ly Bridge are | (trống)/- -> Ngũ Hành Sơn/-

## golden / client / có quận -> trống (16)

- khoá `hoa son 1`: 4 ca
- khoá `hoa son 2`: 4 ca
- khoá `hoa son 3`: 4 ca
- khoá `hoa son 4`: 4 ca

- `hoa son 1` | đường Hỏa Sơn 1 | Hải Châu/- -> (trống)/-
- `hoa son 2` | đường Hỏa Sơn 2 | Hải Châu/- -> (trống)/-
- `hoa son 3` | đường Hỏa Sơn 3 | Hải Châu/- -> (trống)/-
- `hoa son 4` | đường Hỏa Sơn 4 | Hải Châu/- -> (trống)/-
- `hoa son 1` | đường Đường Hóa Sơn 1 | Hải Châu/- -> (trống)/-
- `hoa son 2` | đường Đường Hóa Sơn 2 | Hải Châu/- -> (trống)/-
- `hoa son 3` | đường Đường Hóa Sơn 3 | Hải Châu/- -> (trống)/-
- `hoa son 4` | đường Đường Hóa Sơn 4 | Hải Châu/- -> (trống)/-
- `hoa son 1` | Hỏa Sơn 1 | Hải Châu/- -> (trống)/-
- `hoa son 2` | Hỏa Sơn 2 | Hải Châu/- -> (trống)/-
- `hoa son 3` | Hỏa Sơn 3 | Hải Châu/- -> (trống)/-
- `hoa son 4` | Hỏa Sơn 4 | Hải Châu/- -> (trống)/-
- `hoa son 1` | Đường Hóa Sơn 1 | Hải Châu/- -> (trống)/-
- `hoa son 2` | Đường Hóa Sơn 2 | Hải Châu/- -> (trống)/-
- `hoa son 3` | Đường Hóa Sơn 3 | Hải Châu/- -> (trống)/-
- `hoa son 4` | Đường Hóa Sơn 4 | Hải Châu/- -> (trống)/-

## golden / client / cùng quận, đổi phường (6)

- khoá `an my 3`: 1 ca
- khoá `an my 4`: 1 ca
- khoá `an my 5`: 1 ca
- khoá `an my 6`: 1 ca
- khoá `an my 7`: 1 ca
- khoá `an my 8`: 1 ca

- `an my 3` | Đường An Mỹ 3 | Sơn Trà/An Hải -> Sơn Trà/-
- `an my 4` | Đường An Mỹ 4 | Sơn Trà/An Hải -> Sơn Trà/-
- `an my 5` | Đường An Mỹ 5 | Sơn Trà/An Hải -> Sơn Trà/-
- `an my 6` | Đường An Mỹ 6 | Sơn Trà/An Hải -> Sơn Trà/-
- `an my 7` | Đường An Mỹ 7 | Sơn Trà/An Hải -> Sơn Trà/-
- `an my 8` | Đường An Mỹ 8 | Sơn Trà/An Hải -> Sơn Trà/-

## golden / client / quận A -> quận B (30)

- khoá `hoa phu 11`: 1 ca
- khoá `hoa phu 10`: 1 ca
- khoá `hoa phu 12`: 1 ca
- khoá `hoa phu 14`: 1 ca
- khoá `hoa phu 15`: 1 ca
- khoá `hoa phu 16`: 1 ca
- khoá `hoa phu 17`: 1 ca
- khoá `hoa phu 18`: 1 ca
- khoá `hoa phu 19`: 1 ca
- khoá `hoa phu 20`: 1 ca
- khoá `hoa phu 21`: 1 ca
- khoá `hoa phu 22`: 1 ca
- khoá `hoa phu 23`: 1 ca
- khoá `hoa phu 24`: 1 ca
- khoá `hoa phu 25`: 1 ca
- khoá `hoa phu 26`: 1 ca
- khoá `hoa phu 27`: 1 ca
- khoá `hoa phu 28`: 1 ca
- khoá `hoa phu 29`: 1 ca
- khoá `hoa phu 31`: 1 ca
- khoá `hoa phu 32`: 1 ca
- khoá `hoa phu 6`: 1 ca
- khoá `hoa phu 7`: 1 ca
- khoá `hoa phu 8`: 1 ca
- khoá `hoa phu 9`: 1 ca
- khoá `hoa phu 1`: 1 ca
- khoá `hoa phu 2`: 1 ca
- khoá `hoa phu 3`: 1 ca
- khoá `hoa phu 4`: 1 ca
- khoá `hoa phu 5`: 1 ca

- `hoa phu 11` | đường Hoà Phú 11 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 10` | Đường Hoà Phú 10 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 12` | Đường Hoà Phú 12 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 14` | Đường Hoà Phú 14 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 15` | Đường Hoà Phú 15 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 16` | Đường Hoà Phú 16 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 17` | Đường Hoà Phú 17 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 18` | Đường Hoà Phú 18 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 19` | Đường Hoà Phú 19 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 20` | Đường Hoà Phú 20 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 21` | Đường Hoà Phú 21 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 22` | Đường Hoà Phú 22 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 23` | Đường Hoà Phú 23 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 24` | Đường Hoà Phú 24 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 25` | Đường Hoà Phú 25 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 26` | Đường Hoà Phú 26 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 27` | Đường Hoà Phú 27 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 28` | Đường Hoà Phú 28 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 29` | Đường Hoà Phú 29 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 31` | Đường Hoà Phú 31 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 32` | Đường Hoà Phú 32 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 6` | Đường Hoà Phú 6 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 7` | Đường Hoà Phú 7 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 8` | Đường Hoà Phú 8 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 9` | Đường Hoà Phú 9 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 1` | Đường Hòa Phú 1 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 2` | Đường Hòa Phú 2 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 3` | Đường Hòa Phú 3 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 4` | Đường Hòa Phú 4 | Hòa Vang/Hòa Vang -> Liên Chiểu/-
- `hoa phu 5` | Đường Hòa Phú 5 | Hòa Vang/Hòa Vang -> Liên Chiểu/-

## golden / client / trống -> có quận (136)

- khoá `1/108/3 pham nhu xuong`: 2 ca
- khoá `1/108/3/24 duong pham nhu xuong`: 2 ca
- khoá `1/108/44 pham nhu xuong`: 2 ca
- khoá `138/97/40 duong hoang van thai`: 2 ca
- khoá `202/75/14 duong hoang van thai`: 2 ca
- khoá `k18 ly thuong kiet`: 2 ca
- khoá `k391 nguyen van linh`: 2 ca
- khoá `tien son 20`: 2 ca
- khoá `an my 2`: 2 ca
- khoá `b1 - hong phuoc`: 2 ca
- khoá `cam nam 1`: 2 ca
- khoá `cam nam 2`: 2 ca
- khoá `cam nam 3`: 2 ca
- khoá `cam nam 4`: 2 ca
- khoá `cam nam 5`: 2 ca
- khoá `cam nam 7`: 2 ca
- khoá `cam nam 8`: 2 ca
- khoá `cam nam 9`: 2 ca
- khoá `tan an 1`: 2 ca
- khoá `tan an 2`: 2 ca
- khoá `tan an 3`: 2 ca
- khoá `tan an 4`: 2 ca
- khoá `dang tran con`: 2 ca
- khoá `dang van ngu`: 2 ca
- khoá `ba na - suoi mo`: 1 ca
- khoá `duong thuong`: 1 ca
- khoá `dang que`: 1 ca
- khoá `an my 3`: 1 ca
- khoá `an my 4`: 1 ca
- khoá `an my 5`: 1 ca
- khoá `an my 6`: 1 ca
- khoá `an my 7`: 1 ca
- khoá `an my 8`: 1 ca
- khoá `an xuan 1`: 1 ca
- khoá `an xuan 2`: 1 ca
- khoá `dang dung`: 1 ca
- khoá `dang phuc thong`: 1 ca
- khoá `an hai bac 4`: 1 ca
- khoá `ba bang nhan`: 1 ca
- khoá `ba giang 1`: 1 ca
- khoá `ba giang 10`: 1 ca
- khoá `ba giang 11`: 1 ca
- khoá `ba giang 12`: 1 ca
- khoá `ba giang 14`: 1 ca
- khoá `ba giang 2`: 1 ca
- khoá `ba giang 3`: 1 ca
- khoá `ba giang 4`: 1 ca
- khoá `ba giang 5`: 1 ca
- khoá `ba giang 6`: 1 ca
- khoá `ba giang 7`: 1 ca
- khoá `ba giang 8`: 1 ca
- khoá `ba giang 9`: 1 ca
- khoá `binh an 1`: 1 ca
- khoá `binh an 2`: 1 ca
- khoá `binh an 3`: 1 ca
- khoá `binh an 4`: 1 ca
- khoá `binh an 5`: 1 ca
- khoá `binh an 6`: 1 ca
- khoá `binh minh 10`: 1 ca
- khoá `binh minh 2`: 1 ca
- khoá `binh minh 3`: 1 ca
- khoá `binh minh 4`: 1 ca
- khoá `binh minh 5`: 1 ca
- khoá `binh minh 6`: 1 ca
- khoá `binh minh 7`: 1 ca
- khoá `binh minh 8`: 1 ca
- khoá `binh minh 9`: 1 ca
- khoá `phuoc hoa 1`: 1 ca
- khoá `phuoc hoa 2`: 1 ca
- khoá `phuoc hoa 3`: 1 ca
- khoá `phuoc hoa 5`: 1 ca
- khoá `thanh khe 6`: 1 ca
- khoá `tien son 1`: 1 ca
- khoá `tien son 10`: 1 ca
- khoá `tien son 11`: 1 ca
- khoá `tien son 12`: 1 ca
- khoá `tien son 14`: 1 ca
- khoá `tien son 15`: 1 ca
- khoá `tien son 16`: 1 ca
- khoá `tien son 17`: 1 ca
- khoá `tien son 18`: 1 ca
- khoá `tien son 19`: 1 ca
- khoá `tien son 2`: 1 ca
- khoá `tien son 3`: 1 ca
- khoá `tien son 4`: 1 ca
- khoá `tien son 5`: 1 ca
- khoá `tien son 6`: 1 ca
- khoá `tien son 8`: 1 ca
- khoá `tien son 9`: 1 ca
- khoá `truong xuan nam`: 1 ca
- khoá `tu giay`: 1 ca
- khoá `dong giang`: 1 ca
- khoá `dai an 1`: 1 ca
- khoá `dai an 2`: 1 ca
- khoá `dai an 3`: 1 ca
- khoá `dai an 4`: 1 ca
- khoá `dang chiem`: 1 ca
- khoá `dang chat`: 1 ca
- khoá `dang huy tru`: 1 ca
- khoá `dang huy ta`: 1 ca
- khoá `dang hoi xuan`: 1 ca
- khoá `dang nguyen can`: 1 ca
- khoá `dang nhon`: 1 ca
- khoá `dang nhu lam`: 1 ca
- khoá `dang thai mai`: 1 ca
- khoá `dang thuy tram`: 1 ca
- khoá `dang tat`: 1 ca
- khoá `dang tu kinh`: 1 ca
- khoá `dang van chung`: 1 ca
- khoá `dang van kieu`: 1 ca
- khoá `dang vu hy`: 1 ca
- khoá `dang xuan bang`: 1 ca

- `1/108/3 pham nhu xuong` | đường 1/108/3 Phạm Như Xương | (trống)/- -> Liên Chiểu/-
- `1/108/3/24 duong pham nhu xuong` | đường 1/108/3/24 Đường Phạm Như Xương | (trống)/- -> Liên Chiểu/-
- `1/108/44 pham nhu xuong` | đường 1/108/44 Phạm Như Xương | (trống)/- -> Liên Chiểu/-
- `138/97/40 duong hoang van thai` | đường 138/97/40 Đường Hoàng Văn Thái | (trống)/- -> Liên Chiểu/-
- `202/75/14 duong hoang van thai` | đường 202/75/14 Đường Hoàng Văn Thái | (trống)/- -> Liên Chiểu/-
- `ba na - suoi mo` | đường Bà Nà - Suối Mơ | (trống)/- -> Hòa Vang/Bà Nà
- `k18 ly thuong kiet` | đường K18 Lý Thường Kiệt | (trống)/- -> Hải Châu/-
- `k391 nguyen van linh` | đường K391 Nguyễn Văn Linh | (trống)/- -> Thanh Khê/-
- `duong thuong` | đường Thượng Đức | (trống)/- -> Ngũ Hành Sơn/-
- `tien son 20` | đường Tiên Sơn 20 | (trống)/- -> Hải Châu/-
- `dang que` | đường Đăng Quế | (trống)/- -> Ngũ Hành Sơn/-
- `an my 2` | đường Đường An Mỹ 2 | (trống)/- -> Sơn Trà/-
- `an my 3` | đường Đường An Mỹ 3 | (trống)/- -> Sơn Trà/-
- `an my 4` | đường Đường An Mỹ 4 | (trống)/- -> Sơn Trà/-
- `an my 5` | đường Đường An Mỹ 5 | (trống)/- -> Sơn Trà/-
- `an my 6` | đường Đường An Mỹ 6 | (trống)/- -> Sơn Trà/-
- `an my 7` | đường Đường An Mỹ 7 | (trống)/- -> Sơn Trà/-
- `an my 8` | đường Đường An Mỹ 8 | (trống)/- -> Sơn Trà/-
- `an xuan 1` | đường Đường An Xuân 1 | (trống)/- -> Thanh Khê/-
- `an xuan 2` | đường Đường An Xuân 2 | (trống)/- -> Thanh Khê/-
- `b1 - hong phuoc` | đường Đường B1 - Hồng Phước | (trống)/- -> Liên Chiểu/-
- `cam nam 1` | đường Đường Cẩm Nam 1 | (trống)/- -> Cẩm Lệ/-
- `cam nam 2` | đường Đường Cẩm Nam 2 | (trống)/- -> Cẩm Lệ/-
- `cam nam 3` | đường Đường Cẩm Nam 3 | (trống)/- -> Cẩm Lệ/-
- `cam nam 4` | đường Đường Cẩm Nam 4 | (trống)/- -> Cẩm Lệ/-
- `cam nam 5` | đường Đường Cẩm Nam 5 | (trống)/- -> Cẩm Lệ/-
- `cam nam 7` | đường Đường Cẩm Nam 7 | (trống)/- -> Cẩm Lệ/-
- `cam nam 8` | đường Đường Cẩm Nam 8 | (trống)/- -> Cẩm Lệ/-
- `cam nam 9` | đường Đường Cẩm Nam 9 | (trống)/- -> Cẩm Lệ/-
- `tan an 1` | đường Đường Tân An 1 | (trống)/- -> Hải Châu/-
- `tan an 2` | đường Đường Tân An 2 | (trống)/- -> Hải Châu/-
- `tan an 3` | đường Đường Tân An 3 | (trống)/- -> Hải Châu/-
- `tan an 4` | đường Đường Tân An 4 | (trống)/- -> Hải Châu/-
- `dang dung` | đường Đặng Dung | (trống)/- -> Liên Chiểu/-
- `dang phuc thong` | đường Đặng Phúc Thông | (trống)/- -> Thanh Khê/-
- `dang tran con` | đường Đặng Trần Côn | (trống)/- -> Sơn Trà/-
- `dang van ngu` | đường Đặng Văn Ngữ | (trống)/- -> Cẩm Lệ/-
- `1/108/3 pham nhu xuong` | 1/108/3 Phạm Như Xương | (trống)/- -> Liên Chiểu/-
- `1/108/3/24 duong pham nhu xuong` | 1/108/3/24 Đường Phạm Như Xương | (trống)/- -> Liên Chiểu/-
- `1/108/44 pham nhu xuong` | 1/108/44 Phạm Như Xương | (trống)/- -> Liên Chiểu/-
- `138/97/40 duong hoang van thai` | 138/97/40 Đường Hoàng Văn Thái | (trống)/- -> Liên Chiểu/-
- `202/75/14 duong hoang van thai` | 202/75/14 Đường Hoàng Văn Thái | (trống)/- -> Liên Chiểu/-
- `k18 ly thuong kiet` | K18 Lý Thường Kiệt | (trống)/- -> Hải Châu/-
- `k391 nguyen van linh` | K391 Nguyễn Văn Linh | (trống)/- -> Thanh Khê/-
- `an hai bac 4` | Đường An Hải Bắc 4 | (trống)/- -> Sơn Trà/An Hải
- `an my 2` | Đường An Mỹ 2 | (trống)/- -> Sơn Trà/-
- `b1 - hong phuoc` | Đường B1 - Hồng Phước | (trống)/- -> Liên Chiểu/-
- `ba bang nhan` | Đường Bà Bang Nhãn | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 1` | Đường Bá Giáng 1 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 10` | Đường Bá Giáng 10 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 11` | Đường Bá Giáng 11 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 12` | Đường Bá Giáng 12 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 14` | Đường Bá Giáng 14 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 2` | Đường Bá Giáng 2 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 3` | Đường Bá Giáng 3 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 4` | Đường Bá Giáng 4 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 5` | Đường Bá Giáng 5 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 6` | Đường Bá Giáng 6 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 7` | Đường Bá Giáng 7 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 8` | Đường Bá Giáng 8 | (trống)/- -> Ngũ Hành Sơn/-
- `ba giang 9` | Đường Bá Giáng 9 | (trống)/- -> Ngũ Hành Sơn/-
- `binh an 1` | Đường Bình An 1 | (trống)/- -> Hải Châu/-
- `binh an 2` | Đường Bình An 2 | (trống)/- -> Hải Châu/-
- `binh an 3` | Đường Bình An 3 | (trống)/- -> Hải Châu/-
- `binh an 4` | Đường Bình An 4 | (trống)/- -> Hải Châu/-
- `binh an 5` | Đường Bình An 5 | (trống)/- -> Hải Châu/-
- `binh an 6` | Đường Bình An 6 | (trống)/- -> Hải Châu/-
- `binh minh 10` | Đường Bình Minh 10 | (trống)/- -> Hải Châu/-
- `binh minh 2` | Đường Bình Minh 2 | (trống)/- -> Hải Châu/-
- `binh minh 3` | Đường Bình Minh 3 | (trống)/- -> Hải Châu/-
- `binh minh 4` | Đường Bình Minh 4 | (trống)/- -> Hải Châu/-
- `binh minh 5` | Đường Bình Minh 5 | (trống)/- -> Hải Châu/-
- `binh minh 6` | Đường Bình Minh 6 | (trống)/- -> Hải Châu/-
- `binh minh 7` | Đường Bình Minh 7 | (trống)/- -> Hải Châu/-
- `binh minh 8` | Đường Bình Minh 8 | (trống)/- -> Hải Châu/-
- `binh minh 9` | Đường Bình Minh 9 | (trống)/- -> Hải Châu/-
- `cam nam 1` | Đường Cẩm Nam 1 | (trống)/- -> Cẩm Lệ/-
- `cam nam 2` | Đường Cẩm Nam 2 | (trống)/- -> Cẩm Lệ/-
- `cam nam 3` | Đường Cẩm Nam 3 | (trống)/- -> Cẩm Lệ/-
- `cam nam 4` | Đường Cẩm Nam 4 | (trống)/- -> Cẩm Lệ/-
- `cam nam 5` | Đường Cẩm Nam 5 | (trống)/- -> Cẩm Lệ/-
- `cam nam 7` | Đường Cẩm Nam 7 | (trống)/- -> Cẩm Lệ/-
- `cam nam 8` | Đường Cẩm Nam 8 | (trống)/- -> Cẩm Lệ/-
- `cam nam 9` | Đường Cẩm Nam 9 | (trống)/- -> Cẩm Lệ/-
- `phuoc hoa 1` | Đường Phước Hòa 1 | (trống)/- -> Cẩm Lệ/-
- `phuoc hoa 2` | Đường Phước Hòa 2 | (trống)/- -> Cẩm Lệ/-
- `phuoc hoa 3` | Đường Phước Hòa 3 | (trống)/- -> Cẩm Lệ/-
- `phuoc hoa 5` | Đường Phước Hòa 5 | (trống)/- -> Cẩm Lệ/-
- `thanh khe 6` | Đường Thanh Khê 6 | (trống)/- -> Thanh Khê/-
- `tien son 1` | Đường Tiên Sơn 1 | (trống)/- -> Hải Châu/-
- `tien son 10` | Đường Tiên Sơn 10 | (trống)/- -> Hải Châu/-
- `tien son 11` | Đường Tiên Sơn 11 | (trống)/- -> Hải Châu/-
