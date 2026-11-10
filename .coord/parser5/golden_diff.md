# PARSER5 golden multicity1 diff (cũ = 6815f46, mới = nhánh parser5). Chưa vá golden.

Ô: guess_area.district | guess_area.ward | guess_client_area.district | guess_client_area.ward | find_street | find_ward

Tổng 85 = 46 chuỗi danh mục (t) + 39 tin RID (r). Phân loại: MẤT KHU: 79, ĐƯỢC KHU (trước trống): 6

Nguyên nhân: golden đọc địa danh qua locations, mà locations gộp tên toà trong building_catalog.json; bỏ mục Con Dau 18 và 2 bí danh (ocean view, an trung) làm các chuỗi này mất khu suy từ tên toà. Ca ĐƯỢC KHU là tin RID mà trước đây toà lạc sai che khu thật.


## MẤT KHU (79)

| id | văn bản | cũ | mới |
|---|---|---|---|
| t4423 | Con Dau 18 | Cẩm Lệ|-|Cẩm Lệ|-|Đường Cồn Dầu 18|- | -|-|-|-|Đường Cồn Dầu 18|- |
| t4424 | phường Con Dau 18 | Cẩm Lệ|-|Cẩm Lệ|-|Đường Cồn Dầu 18|- | -|-|-|-|Đường Cồn Dầu 18|- |
| t6331 | đường K39 An Trung Đông 7 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 7|- | -|-|-|-|Đường An Trung Đông 7|- |
| t6500 | đường Ocean View Street | Sơn Trà|-|Sơn Trà|-|Ocean View Street|- | -|-|-|-|Ocean View Street|- |
| t6914 | đường Đường An Trung 1 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 1|- | -|-|-|-|Đường An Trung 1|- |
| t6915 | đường Đường An Trung 10 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 10|- | -|-|-|-|Đường An Trung 10|- |
| t6916 | đường Đường An Trung 11 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 11|- | -|-|-|-|Đường An Trung 11|- |
| t6917 | đường Đường An Trung 12 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 12|- | -|-|-|-|Đường An Trung 12|- |
| t6918 | đường Đường An Trung 14 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 14|- | -|-|-|-|Đường An Trung 14|- |
| t6919 | đường Đường An Trung 3 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 3|- | -|-|-|-|Đường An Trung 3|- |
| t6920 | đường Đường An Trung 4 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 4|- | -|-|-|-|Đường An Trung 4|- |
| t6921 | đường Đường An Trung 5 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 5|- | -|-|-|-|Đường An Trung 5|- |
| t6922 | đường Đường An Trung 6 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 6|- | -|-|-|-|Đường An Trung 6|- |
| t6923 | đường Đường An Trung 7 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 7|- | -|-|-|-|Đường An Trung 7|- |
| t6924 | đường Đường An Trung 8 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 8|- | -|-|-|-|Đường An Trung 8|- |
| t6925 | đường Đường An Trung 9 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 9|- | -|-|-|-|Đường An Trung 9|- |
| t6926 | đường Đường An Trung Đông 1 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 1|- | -|-|-|-|Đường An Trung Đông 1|- |
| t6927 | đường Đường An Trung Đông 2 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 2|- | -|-|-|-|Đường An Trung Đông 2|- |
| t6928 | đường Đường An Trung Đông 3 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 3|- | -|-|-|-|Đường An Trung Đông 3|- |
| t6929 | đường Đường An Trung Đông 4 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 4|- | -|-|-|-|Đường An Trung Đông 4|- |
| t6930 | đường Đường An Trung Đông 5 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 5|- | -|-|-|-|Đường An Trung Đông 5|- |
| t6931 | đường Đường An Trung Đông 6 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 6|- | -|-|-|-|Đường An Trung Đông 6|- |
| t6932 | đường Đường An Trung Đông 7 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 7|- | -|-|-|-|Đường An Trung Đông 7|- |
| t7282 | đường Đường Cồn Dầu 18 | Cẩm Lệ|-|Cẩm Lệ|-|Đường Cồn Dầu 18|- | -|-|-|-|Đường Cồn Dầu 18|- |
| t10013 | K39 An Trung Đông 7 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 7|- | -|-|-|-|Đường An Trung Đông 7|- |
| t10182 | Ocean View Street | Sơn Trà|-|Sơn Trà|-|Ocean View Street|- | -|-|-|-|Ocean View Street|- |
| t10596 | Đường An Trung 1 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 1|- | -|-|-|-|Đường An Trung 1|- |
| t10597 | Đường An Trung 10 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 10|- | -|-|-|-|Đường An Trung 10|- |
| t10598 | Đường An Trung 11 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 11|- | -|-|-|-|Đường An Trung 11|- |
| t10599 | Đường An Trung 12 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 12|- | -|-|-|-|Đường An Trung 12|- |
| t10600 | Đường An Trung 14 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 14|- | -|-|-|-|Đường An Trung 14|- |
| t10601 | Đường An Trung 3 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 3|- | -|-|-|-|Đường An Trung 3|- |
| t10602 | Đường An Trung 4 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 4|- | -|-|-|-|Đường An Trung 4|- |
| t10603 | Đường An Trung 5 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 5|- | -|-|-|-|Đường An Trung 5|- |
| t10604 | Đường An Trung 6 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 6|- | -|-|-|-|Đường An Trung 6|- |
| t10605 | Đường An Trung 7 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 7|- | -|-|-|-|Đường An Trung 7|- |
| t10606 | Đường An Trung 8 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 8|- | -|-|-|-|Đường An Trung 8|- |
| t10607 | Đường An Trung 9 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 9|- | -|-|-|-|Đường An Trung 9|- |
| t10608 | Đường An Trung Đông 1 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 1|- | -|-|-|-|Đường An Trung Đông 1|- |
| t10609 | Đường An Trung Đông 2 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 2|- | -|-|-|-|Đường An Trung Đông 2|- |
| t10610 | Đường An Trung Đông 3 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 3|- | -|-|-|-|Đường An Trung Đông 3|- |
| t10611 | Đường An Trung Đông 4 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 4|- | -|-|-|-|Đường An Trung Đông 4|- |
| t10612 | Đường An Trung Đông 5 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 5|- | -|-|-|-|Đường An Trung Đông 5|- |
| t10613 | Đường An Trung Đông 6 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 6|- | -|-|-|-|Đường An Trung Đông 6|- |
| t10614 | Đường An Trung Đông 7 | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 7|- | -|-|-|-|Đường An Trung Đông 7|- |
| t10964 | Đường Cồn Dầu 18 | Cẩm Lệ|-|Cẩm Lệ|-|Đường Cồn Dầu 18|- | -|-|-|-|Đường Cồn Dầu 18|- |
| rgrp:28531530143167189 | 🌊 LUXURY 5BR PENTHOUSE / PRIVATE POOL / 100M TO MY KHE BEACH | Sơn Trà|-|Sơn Trà|-|Đường Đà Nẵng|- | -|-|-|-|Đường Đà Nẵng|- |
| rgrp:28545407515112785 | 🔥 STUDIO APARTMENT AVAILABLE NOW – AN TRUNG DONG 7 🔥  📍 An T | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 7|- | -|-|-|-|Đường An Trung Đông 7|- |
| rgrp:28549762531343950 | 🏡 1BR APARTMENT NEAR LINH UNG PAGODA & THE BEACH  📍 Great lo | Sơn Trà|-|Sơn Trà|-|-|- | -|-|-|-|-|- |
| rgrp:28560323763621160 | ✨ SIGNATURE 2-BEDROOM APARTMENT – VÕ NGUYÊN GIÁP ✨ 🌊 Direct  | Sơn Trà|-|Sơn Trà|-|Võ Nguyên Giáp|- | -|-|-|-|Võ Nguyên Giáp|- |
| rgrp:28577549508565252 | 🏡✨ BRAND-NEW 1BR / BALCONY / BRIGHT & MODERN 🌿 📍 Con Dau 18, | Cẩm Lệ|-|Cẩm Lệ|-|Đường Cồn Dầu 18|- | -|-|-|-|Đường Cồn Dầu 18|- |
| rgrp:28580231804963689 | 🏡 Modern 1-Bedroom Apartment for Rent – 10 MILLION /Month 📍L | Cẩm Lệ|-|Cẩm Lệ|-|Đường Cồn Dầu 18|- | -|-|-|-|Đường Cồn Dầu 18|- |
| rgrp:28584520511201485 | 🏡✨ PRIME LOCATION - HIGH FLOOR 1BR / ROOFTOP POOL / OCEAN VI | Sơn Trà|-|Sơn Trà|-|Hồ Nghinh|- | -|-|-|-|Hồ Nghinh|- |
| rgrp:28589528670700669 | 🌊 1-BEDROOM OCEAN VIEW APARTMENT – MY KHE BEACH / PHAM VAN D | Sơn Trà|-|Sơn Trà|-|Phạm Văn Đồng|- | -|-|-|-|Phạm Văn Đồng|- |
| rgrp:28592146703772199 | 🏡 CON DAU 18 APARTMENTS – DA NANG ✨ Newly built apartment bu | Cẩm Lệ|-|Cẩm Lệ|-|Đường Cồn Dầu 18|- | -|-|-|-|Đường Cồn Dầu 18|- |
| rgrp:28610176131969256 | 🌟BRAND NEW APARTMENT FOR RENT IN QUIET AREA🌟 ₫14,000 - 50707 | Cẩm Lệ|-|Cẩm Lệ|-|Đường Cồn Dầu 18|- | -|-|-|-|Đường Cồn Dầu 18|- |
| rgrp:28628964483423754 | 🏠 OCEAN VIEW APARTMENT FOR RENT – 16th FLOOR  ✨ 2 bedrooms – | Sơn Trà|-|Sơn Trà|-|-|- | -|-|-|-|-|- |
| rgrp:28632938229693046 | 🌊 $400/MONTH – 1BR DIRECT OCEAN VIEW / MY KHE BEACH / PHAM V | Sơn Trà|-|Sơn Trà|-|Phạm Văn Đồng|- | -|-|-|-|Phạm Văn Đồng|- |
| rgrp:28645011871819015 | 🌊 **2-Bedroom Seaview Apartment for Rent – Truong Dinh Stree | Sơn Trà|-|Sơn Trà|-|Trương Định|- | Sơn Trà|-|-|-|Trương Định|- |
| rgrp:28654433210876881 | 🏡✨ LUXURY 3-BEDROOM HOUSE FOR RENT – AN TRUNG 6 📍 An Trung 6 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 6|- | -|-|-|-|Đường An Trung 6|- |
| rgrp:28657721980548004 | 🌇 2-BEDROOM OCEAN VIEW APARTMENT FOR RENT – VO NGUYEN GIAP 📍 | Sơn Trà|-|Sơn Trà|-|Võ Nguyên Giáp|- | -|-|-|-|Võ Nguyên Giáp|- |
| rgrp:28661850456801823 | ✌️ OCEAN VIEW APARTMENT FOR RENT – 16th FLOOR  ✨ 2 bedrooms  | Sơn Trà|-|Sơn Trà|-|-|- | -|-|-|-|-|- |
| rgrp:28663848296602039 | 2 phòng ngủ 2 phòng tắm Căn hộ/Chung cư cao cấp ₫20  🌊 **SEA | Sơn Trà|-|Sơn Trà|-|-|- | -|-|-|-|-|- |
| rgrp:28665081206478748 | 2 phòng ngủ 2 phòng tắm Căn hộ/Chung cư cao cấp ₫40,000,000  | Sơn Trà|-|Sơn Trà|-|Võ Nguyên Giáp|- | -|-|-|-|Võ Nguyên Giáp|- |
| rgrp:28665374186449450 | 1 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp ₫1  🔥 LUXURY | Sơn Trà|-|Sơn Trà|-|-|- | -|-|-|-|-|- |
| rgrp:28670572999262902 | 🔥 3BR HOUSE FOR RENT – AN TRUNG 6 / 35M VND ₫35 - 50507  🔥 3 | Sơn Trà|-|Sơn Trà|-|Đường An Trung 6|- | -|-|-|-|Đường An Trung 6|- |
| rgrp:28671655985821270 | ✨🌊 1-BEDROOM APARTMENT / LE DUC THO – HIGH FLOOR 🌊✨ 📍 Le Duc | Sơn Trà|-|Sơn Trà|-|Đường Lê Đức Thọ|- | -|-|-|-|Đường Lê Đức Thọ|- |
| rgrp:28680462234940645 | **🌊  APARTMENT FOR RENT – TIMES SQUARE, FUTA RESIDENCE 🌊**   | Sơn Trà|-|Sơn Trà|-|Đường Đà Nẵng|- | -|-|-|-|Đường Đà Nẵng|- |
| rgrp:28688131927507009 | 1 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp ₫9,000,000   | Sơn Trà|-|Sơn Trà|-|Nguyễn Tất Thành|- | -|-|-|-|Nguyễn Tất Thành|- |
| rgrp:28692330520420483 | LVCC_✨ MODERN 4-STOREY APARTMENT BUILDING FOR RENT / AN TRUN | Sơn Trà|-|Sơn Trà|-|Trần Thị Lý|- | -|-|-|-|Trần Thị Lý|- |
| rgrp:28697318493255019 | 🏡 STUDIO APARTMENT – AN TRUNG DONG 7 ✨ ₫8,500,000 - 55  🏡 ST | Sơn Trà|-|Sơn Trà|-|Đường An Trung Đông 7|- | -|-|-|-|Đường An Trung Đông 7|- |
| rgrp:28701760036144198 | MODERN & STYLISH STUDIO APARTMENT ON AN TRUNG DONG 7 – AVAIL | Sơn Trà|-|Sơn Trà|-|-|- | -|-|-|-|-|- |
| rgrp:28702304722756396 | ☀️✨ BRIGHT & PRIVATE STUDIO / AN TRUNG 1 / MOVE-IN 07/10 🏡   | Sơn Trà|-|Sơn Trà|-|Đường An Trung 1|- | -|-|-|-|Đường An Trung 1|- |
| rgrp:28714146058238929 | WHOLE HOUSE FOR RENT – AN TRUNG 6 / FULLY EQUIPPED 🌿 Feature | Sơn Trà|-|Sơn Trà|-|-|- | -|-|-|-|-|- |
| rgrp:28715150431471825 | ✨ CĂN HỘ VIEW BIỂN DÀNH CHO NHỮNG AI MUỐN TẬN HƯỞNG CUỘC SỐN | Sơn Trà|-|Sơn Trà|-|Võ Nguyên Giáp|- | -|-|-|-|Võ Nguyên Giáp|- |
| rgrp:28736449372675264 | ✨🔥 1-BEDROOM APARTMENT FOR RENT / CỒN DẦU 18 🔥✨ 💰 10,000,000 | Cẩm Lệ|-|Cẩm Lệ|-|Đường Cồn Dầu 18|- | -|-|-|-|Đường Cồn Dầu 18|- |
| rgrp:28740657395587795 | **Sea View Studio Apartment - The Ocean Suites Danang** **Pr | Sơn Trà|-|Sơn Trà|-|-|- | -|-|-|-|-|- |
| rgrp:28740667412253460 | Sea View Studio Apartment - The Ocean Suites Danang Price: 2 | Sơn Trà|-|Sơn Trà|-|-|- | -|-|-|-|-|- |
| rgrp:28746677998319068 | Apartment ₫10 - 55 ⚡ HIGH-FLOOR 1BR W/ OCEAN VIEW (UNIT 601) | Sơn Trà|-|Sơn Trà|-|Đường Đà Nẵng|- | -|-|-|-|Đường Đà Nẵng|- |

## ĐƯỢC KHU (trước trống) (6)

| id | văn bản | cũ | mới |
|---|---|---|---|
| rgrp:28630090673311135 | 🌊🏙️ SPACIOUS 2BR APARTMENT / BLOOMING TOWER • OCEAN VIEW ✨ 📍 | -|-|-|-|-|- | Hải Châu|-|Hải Châu|-|-|- |
| rgrp:28657451600575042 | 🏡 Cho thuê căn hộ tầng 32 căn góc view biền chung cư Mường T | -|-|-|-|-|- | Ngũ Hành Sơn|-|Ngũ Hành Sơn|-|-|- |
| rgrp:28683516887968513 | 🌊 $630/MONTH – CORNER 2BR / HIGH FLOOR / DIRECT MY KHE BEACH | -|-|-|-|-|- | Ngũ Hành Sơn|-|Ngũ Hành Sơn|-|-|- |
| rgrp:28683570761296459 | 🌊 $630/MONTH – CORNER 2BR / HIGH FLOOR / DIRECT MY KHE BEACH | -|-|-|-|-|- | Ngũ Hành Sơn|-|Ngũ Hành Sơn|-|-|- |
| rgrp:28704856969167838 | 2 Beds 2 Baths House ₫19  🌊 BRAND-NEW 3-BEDROOM APARTMENT /  | -|-|-|-|Đường Đà Nẵng|- | Ngũ Hành Sơn|-|Ngũ Hành Sơn|-|Đường Đà Nẵng|- |
| rgrp:28768521372801397 | 2 phòng ngủ 2 phòng tắm Căn hộ/Chung cư cao cấp ₫1 🔥 STUNNIN | -|-|-|-|Võ Nguyên Giáp|- | Ngũ Hành Sơn|-|Ngũ Hành Sơn|-|Võ Nguyên Giáp|- |
