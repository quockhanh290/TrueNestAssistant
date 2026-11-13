# PARSEFIX vòng 2: truy nguyên nhân vòng 1 và ca kiểm đề xuất

Đo ngày 2/11/2026. Chỉ đọc code. Cây PF = d117cb5 + diff của Codex (parser.py, db/listing_rules.py). Cây gốc = TrueNestBF2. Số đếm lấy từ run1/base_a và run1/work (9.960 tin, đồng hồ ghim 1/11/2026), chạy lại bản PF hiện tại trên 53 tin lệch để chắc run1/work vẫn khớp (53/53 khớp).
Nhãn: ĐÃ XÁC MINH = đã đọc văn bản + chạy code; THIẾU BẰNG CHỨNG = suy luận chưa đo hết; CHƯA AI KIỂM = chưa ai đo.
Lưu ý khi truy bộ giữ riêng: văn bản trong holdout/to_label.jsonl bị cắt/che (tin 153 dài 1100 trong tệp, 1534 trong DB), phải đọc văn bản từ DB mới ra đúng kết quả.

## (a) Bảng nguyên nhân

### Mục 1. available_from: 7 tin từ 2026-11-01 thành rỗng (cho phép 0)

| Nguyên nhân | Số | Hàm gây ra | Bản mới | Nhãn |
|---|---|---|---|---|
| N1. Nhánh `listing=True` của `parse_availability` bỏ nhánh cũ `available\s+from\s+([a-z0-9\s,/\-]{3,20})`; nhánh mới chỉ nhận một ngày có số hoặc tên tháng sau mỏ neo, nên "Available from now / today / Now" không còn được nhận. Gốc trả "from now" -> `normalize_available_from` ra hôm nay. | 7 trên 7 | parser.py `parse_availability`, khối `if listing:` (anchors / `any_date`) | Sai 6 tin rõ ("from now" x4, "from today" x2). 1 tin (719855) là "Viewing available from today" nói về lịch xem nhà, nên giá trị gốc cũng đáng ngờ: THIẾU BẰNG CHỨNG về đúng/sai, nhưng vẫn là một lần đổi tính vào ngưỡng 0 | ĐÃ XÁC MINH (đọc 7 văn bản) |

Không đụng tới 440 tin None -> hôm nay và 193 tin 2027 -> hôm nay: các hướng đó cho phép.

### Mục 2. bedrooms: 19 lần đổi ngoài hướng (cho phép <= 10)

| Nguyên nhân | Số | Hàm gây ra | Bản mới | Nhãn |
|---|---|---|---|---|
| N2. Dòng đầu kiểu Facebook "N phòng ngủ N phòng tắm Căn hộ/Chung cư cao cấp" nay là kết quả khớp ĐẦU TIÊN trong văn bản. `_listing_bedroom_count` lấy `values[0]` theo thứ tự xuất hiện; gốc đọc nhóm tiếng Anh (`bedroom/br/bed/bd`) trước rồi mới tới `pn/phòng ngủ`, nên thân bài tiếng Anh thắng dòng đầu. Kiểu: 2->1 x8, 1->2 x2 (095848, 540201), 1->5 x1 (138684) | 11 | parser.py `parse_bedrooms` (khối `if listing:` sau nhánh studio) + `_listing_bedroom_count` / `_listing_bedroom_matches` | SAI 11/11: thân bài nói 2-bedroom, 2PN, "1 bedroom apartment with 2 beds", "1PN" trong khi dòng đầu nói số khác | ĐÃ XÁC MINH |
| N3. Chữ mới được đọc: tính từ (`spacious, ensuite, private...`) và số chữ (`one..five`) trong `_LISTING_BEDROOM_RE`. Bài nhiều tầng/nhiều phòng nay lấy số đầu tiên đầy đủ: 2->3 x2, 1->3 x3, 2->4 x1, 2->1 x1 (900004: "1-Bedroom ... with 2 Beds (1PN 2 giường)") | 7 | `_LISTING_BEDROOM_RE`, `_BEDROOM_NUMBER_WORDS` | ĐÚNG 7/7 theo nghĩa người đọc (số phòng ngủ ghi rõ ở dòng đầu mục tính năng); vẫn tính vào ngưỡng vì là value->value | ĐÃ XÁC MINH cho 7 văn bản; tổng số phòng của nhà nhiều tầng (ví dụ 3 + 1 ở tầng trệt) là THIẾU BẰNG CHỨNG |
| N5. Tin 986573: tiêu đề "ONE BEDROOM" nhưng thân bài "Spacious studio"; gốc ra 0, mới ra 1 vì "one bedroom" nay được đếm và không phải bài hỗn hợp | 1 | `parse_bedrooms` nhánh `listing and studio` -> `_listing_bedroom_count` | MƠ HỒ (người đọc khó chọn 0 hay 1) | THIẾU BẰNG CHỨNG |

Tổng 11 + 7 + 1 = 19 (khớp). Sau khi N2 về 0 lần đổi: còn 8 <= 10, chỉ còn dư 2 (ĐÃ XÁC MINH bằng phép trừ, chưa chạy). Cẩn thận: đừng sửa N2 kiểu "thân bài luôn thắng": trong 880 tin có dòng đầu này, PF cho kết quả đúng bằng dòng đầu cả 880; gốc bằng dòng đầu 868 và khác 12. Chạy `parse_bedrooms` trên thân bài (bỏ dòng đầu) thì khác dòng đầu ở 164 tin, trong đó 153 tin gốc đang lấy dòng đầu. Nếu cho thân bài thắng hết thì 153 tin dời value->value, vượt hẳn 10 (ĐÃ XÁC MINH số đếm; đúng/sai của 153 tin này CHƯA AI KIỂM). Sửa tối thiểu để về đúng 12 tin của gốc: giữ thứ tự gốc, tiếng Anh trước, dòng đầu sau.

### Mục 3. property_type: 27 lần đổi ngoài hướng (cho phép <= 10)

| Nguyên nhân | Số | Hàm gây ra | Bản mới | Nhãn |
|---|---|---|---|---|
| P1. villa -> house: gốc đọc villa do chuỗi con "villa" trong "Euro/Riverside Village" (8 tin), hashtag #PoolVilla/#HoiAnVilla/#VillaDanang (7 tin), "Sevilla" (1 tin). Bản mới bỏ hashtag/link, chỉ nhận từ nguyên `villa(s)`, và các tin này đều có "house for rent", "N-storey house" | 16 | `parse_property_type` nhánh `listing`: bước bỏ link/hashtag, regex `\bvillas?\b`, `strong_house` | ĐÚNG 16/16 theo nghĩa. Nhưng `expected_move` trong diff_rid.py KHÔNG có cặp (villa, house), dù spec mục 1 (nhóm a) tự kể 247 tin đọc villa là sai. Đây là chỗ hở của bảng, không phải lỗi bản sửa | ĐÃ XÁC MINH (đọc 16 văn bản, đếm từng cơ chế) |
| P2. house -> room: chữ "phòng" trần trụi thành `room` ở cuối nhánh | 10 | `parse_property_type` dòng cuối nhánh listing `re.search(r"\bphong\s+tro\b\|\bphong\b", vietnamese)` | Hợp lý 4 (tin cho thuê phòng/CHDV: 153243, 206147, 895050, 018851), mơ hồ 1 (149349 duplex), SAI 5 (mặt bằng "văn phòng" x3: 672686, 570457, 033198; khách sạn 15 phòng 724699; homestay "WC từng phòng" 788025). Cả 10 tin gốc cũng không đọc đúng (gốc nói house từ "nhận/tòa nhà") | ĐÃ XÁC MINH |
| P2'. villa -> room: "CHO THUÊ #VILLA 4 TẦNG ..." bị bỏ mất chữ villa vì hashtag bị xoá cả khi nó nằm trong câu, rồi "từng phòng" thành room | 1 | bước bỏ `#tag` trong `parse_property_type` + dòng cuối ở trên | SAI | ĐÃ XÁC MINH |

Tổng 16 + 10 + 1 = 27 (khớp). Dù sửa P2 và P2' về đúng 0 (room -> rỗng thuộc hướng cho phép), P1 một mình vẫn là 16 > 10. Con số 16 không giảm được bằng sửa code mà không làm sai lại (trả về villa ở "Euro Village"). Quyết định thuộc điều phối (xem (c) mục D1). Ngưỡng tôi không đổi.

### Mục 4. Bộ giữ riêng 1

Kiểu: 9 tin loại hình đúng -> sai, 3 tin phòng ngủ đúng -> sai. Tin gốc xanh nhưng bản mới đỏ:

| Chỉ số | Nguyên nhân | Số | Hàm | Nhãn |
|---|---|---|---|---|
| type | P6. Chữ "apartment" nằm duy nhất trong link nhóm (t.me/...Apartment); bước bỏ link làm gốc đúng thành None. Nhãn của bộ giữ riêng là apartment cả 5 | 5 (tin 0, 29, 89, 96, 133) | bước bỏ `https?://\|t.me/` đầu `parse_property_type` | ĐÃ XÁC MINH cơ chế; "đáng bỏ hay đáng giữ" là quyết định |
| type | P3. "xem nhà ngay" / "nhận nhà ngay" -> `nha` trần trụi -> house trước khi xét `can ho/apartment` (thứ tự mới: nha trước căn hộ; gốc: căn hộ trước nhà) | 2 (153, 176) | khối `if re.search(r"\bnha\b", vietnamese)` đứng trước regex căn hộ | ĐÃ XÁC MINH |
| type | P4. "1-bedroom apartment or entire house for rent": cụm "entire house" thắng "apartment" | 1 (48) | `strong_house` (alternation `whole\|entire\|...house`) | ĐÃ XÁC MINH |
| type | P5. "close to the riverside villa area" -> villa, thân bài là "3 BEDROOM HOUSE FOR RENT" | 1 (73) | regex `\bvillas?\b\|\bbiet\s+thu\b` chạy trước `strong_house` | ĐÃ XÁC MINH |
| bedrooms | N2 (dòng đầu thắng thân bài) | 3 (48, 152, 167) | như mục 2 | ĐÃ XÁC MINH |

Phép tính mục tiêu: type gốc 156, bản mới 169 = 156 + 22 thắng - 9 thua. Mục tiêu 178 = 156 + 22 - 0. Muốn <= 2 thua mà vẫn >= 178 thì phải thắng thêm tối thiểu 24 hoặc sửa trọn 9 tin thua; thực tế là phải sửa cả 9 (ĐÃ XÁC MINH số học). bedrooms: 189 + 6 - 3 = 192; sửa N2 thì 195 >= 193. Rủi ro: đổi thứ tự `nha`/căn hộ hay `villa`/`house` có thể làm mất vài trong 22 tin đang thắng: CHƯA AI KIỂM, phải chạy lại điểm bộ giữ riêng 2 (bộ 1 đã cháy).

Điều đo thêm (mục 3, hướng được phép nhưng nhiều khả năng sai, không tính vào ngưỡng "ngoài hướng" nhưng sẽ vào mẫu mù):
- apartment -> house 178 tin: 84 do `nha` trần trụi dù thân bài có chữ căn hộ/apartment (xem nhà 25, nhận nhà 13, "cho thuê nhà" trong câu căn hộ 6, tên đường "Vũ Ngọc Nhã" và "chủ nhà/nhà thuốc/nhà trẻ/nhà để xe" nhiều tin), 77 do `strong_house` (cụm "house for rent", "N bedroom house"...) trong tin còn nói căn hộ, 15 `strong_house` không có chữ căn hộ trong thân bài, 2 `nha` không có chữ căn hộ. Tôi mô phỏng quy tắc đầu tiên bắn ra bằng regex sao chép từ diff nên số có thể lệch vài tin; đúng/sai từng tin CHƯA AI KIỂM.
- apartment -> villa 79 tin: nhiều tin có chân bài kiểu "apartments | villas | penthouses" (mẫu quan sát, chưa đếm).

### Mục 5. Test cũ đỏ trên PF

| Nguyên nhân | Số | Hàm | Bản mới | Nhãn |
|---|---|---|---|---|
| N4. `_listing_has_multiple_room_types` gốc đếm `beds?`; bản sửa đổi sang `_listing_bedroom_matches(t)` mà `_LISTING_BEDROOM_RE` không có `beds?`. "Studio có 1 bed, căn 2PN bên cạnh": gốc `{1,2}` -> bài hỗn hợp -> rỗng; mới `{2}` -> 2.0 | 1 test | parser.py `_LISTING_BEDROOM_RE` + `_listing_has_multiple_room_types` | SAI (test đỏ: `assert 2.0 is None`) | ĐÃ XÁC MINH (chạy test trên PF) |

### Mục 6. Mô phỏng L2 (CHƯA ĐẠT, lỗi 1)

Chạy riêng `python -m scripts.e2e.runner --scenario L2`: PF CHƯA ĐẠT (4 tin), BF2 ĐẠT (7 tin), lặp lại 2 lần mỗi cây. Nguyên nhân: tin mẫu của L2 ("Cho thuê căn SIM-TOWER-E2E, Sơn Trà, 2 phòng ngủ, 2 WC, ...") không có chữ loại hình. Gốc đọc `room` từ chuỗi con "phòng" trong "phòng ngủ" (sai); PF đọc rỗng (đúng, phù hợp spec 3.2 "phòng ngủ không phải room") nên bot hỏi thêm "Loại hình căn này là gì ạ?" và kịch bản chờ đúng một câu hỏi về cọc, thấy hai. Không phải lỗi của bản sửa: kịch bản dựa vào lỗi cũ. Muốn xanh thì sửa tin mẫu (thêm "căn hộ"), do người giữ bộ mô phỏng làm; tôi không sửa. Ghi chú: chạy BF2 in thêm một traceback 401 nhưng vẫn ĐẠT (nhiễu, cả hai cây đều gọi API giả). Nhãn: ĐÃ XÁC MINH.

## (b) Ca kiểm đề xuất cho vòng 2

Toàn bộ văn bản tự viết (tên đường, số, câu chữ khác với RID và bộ giữ riêng; số điện thoại 0905000xxx là giả). Đồng hồ ghim 1/11/2026; "rỗng" nghĩa là trường không có giá trị. Mỗi ca ghi: trường, kết quả mong đợi, kết quả hiện tại của PF và của gốc (chạy thật qua `listing_ai.read_listing`, AI tắt), mục nó ghim. Tổng 57 ca: 19 PF đỏ (phải sửa), 34 PF xanh (phải giữ, chống sửa quá tay), 4 cần quyết định.
Mapping mục: N1 -> mục 1; N2, N3 -> mục 2 và 4 (bedrooms); N4 -> mục 5; P1, P2 -> mục 3 và 6; P3, P4, P5, P6 -> mục 4 (type).

### N1 - available_from: 'from now / from today' bị bỏ (mục 1)

- **N1-a** | trường `available_from` mong đợi **2026-11-01** | PF đọc rỗng, gốc đọc 2026-11-01 | PF đỏ - phải sửa; gốc xanh
  ```
  Cho thuê căn hộ 1PN, đường Lê Đình Thám, Sơn Trà
  💰 9,500,000 VND/tháng
  📅 Available from now
  📞 0905000111
  ```
- **N1-b** | trường `available_from` mong đợi **2026-11-01** | PF đọc rỗng, gốc đọc 2026-11-01 | PF đỏ - phải sửa; gốc xanh
  ```
  Studio apartments on Hoàng Kế Viêm, 7tr/month, available from today.
  Full furniture, balcony. Zalo 0905000112
  ```
- **N1-c** | trường `available_from` mong đợi **2026-11-01** | PF đọc rỗng, gốc đọc 2026-11-01 | PF đỏ - phải sửa; gốc xanh
  ```
  **Available from Today**
  2-bedroom flat, Lý Thường Kiệt, Hải Châu, 13 triệu/tháng. Liên hệ 0905000113
  ```
- **N1-d** | trường `available_from` mong đợi **2026-12-15** | PF đọc 2026-12-15, gốc đọc rỗng | PF xanh - phải giữ; gốc đỏ
  ```
  1-bedroom apartment, Tôn Đản, Cẩm Lệ, 8tr. Available from 15 December. Call 0905000114
  ```
- **N1-e** | trường `available_from` mong đợi **rỗng** | PF đọc rỗng, gốc đọc rỗng | PF xanh - phải giữ; gốc xanh
  ```
  Cho thuê căn hộ 1PN Hà Huy Tập, 8tr/tháng. Gym available from 6am. Zalo 0905000115
  ```
- **N1-f** | trường `available_from` mong đợi **rỗng** | PF đọc rỗng, gốc đọc rỗng | PF xanh - phải giữ; gốc xanh
  ```
  Cho thuê căn hộ 2PN Nguyễn Hữu Thọ. Available from 12 million/month. Zalo 0905000116
  ```

### N2 - bedrooms: dòng đầu kiểu Facebook thắng thân bài (mục 2, mục 4)

- **N2-a** | trường `bedrooms` mong đợi **2.0** | PF đọc 1.0, gốc đọc 2.0 | PF đỏ - phải sửa; gốc xanh
  ```
  1 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp
  ₫16,000,000
  
  🛏️ Bright 2-bedroom flat on Lê Duẩn, Hải Châu
  📍 Near Dragon Bridge
  📞 0905000121
  ```
- **N2-b** | trường `bedrooms` mong đợi **1.0** | PF đọc 2.0, gốc đọc 1.0 | PF đỏ - phải sửa; gốc xanh
  ```
  2 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp
  ₫10,000,000
  
  1 bedroom apartment with 2 beds, Pool, gym
  📍 An Thượng 3
  📞 0905000122
  ```
- **N2-c** | trường `bedrooms` mong đợi **1.0** | PF đọc 5.0, gốc đọc 5.0 | QUYẾT ĐỊNH (xem (c)); gốc đỏ
  ```
  5 phòng ngủ 5 phòng tắm Căn hộ/Chung cư cao cấp
  ₫9,000,000
  
  ❤️CHO THUÊ CĂN HỘ 1PN gần cầu Cổ Cò, Hội An
  📞 0905000123
  ```
- **N2-d** | trường `bedrooms` mong đợi **2.0** | PF đọc 1.0, gốc đọc 1.0 | QUYẾT ĐỊNH (xem (c)); gốc đỏ
  ```
  1 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp
  ₫18,000,000
  
  🏡 CHO THUÊ CĂN HỘ 2PN – Nguyễn Văn Thoại
  ✨ 2 phòng ngủ – đang trống
  📞 0905000124
  ```
- **N2-e** | trường `bedrooms` mong đợi **3.0** | PF đọc 3.0, gốc đọc 3.0 | PF xanh - phải giữ; gốc xanh
  ```
  3 phòng ngủ 2 phòng tắm Căn hộ/Chung cư cao cấp
  ₫20,000,000
  
  Cho thuê căn đẹp, nội thất đầy đủ, view biển, Võ Nguyên Giáp
  📞 0905000125
  ```
- **N2-f** | trường `bedrooms` mong đợi **2.0** | PF đọc 2.0, gốc đọc 2.0 | PF xanh - phải giữ; gốc xanh
  ```
  2 phòng ngủ 2 phòng tắm Căn hộ/Chung cư cao cấp
  ₫14,000,000
  
  2-bedroom apartment, Phạm Văn Đồng, 70m2
  📞 0905000126
  ```

### N3 - bedrooms: chữ/hậu tố mới đọc đúng, phải giữ (mục 2)

- **N3-a** | trường `bedrooms` mong đợi **4.0** | PF đọc 4.0, gốc đọc 2.0 | PF xanh - phải giữ; gốc đỏ
  ```
  Luxury villa for rent, Ngũ Hành Sơn
  ✔ 4 spacious bedrooms
  ✔ 2nd floor: 2 bedrooms
  ✔ 3rd floor: 2 bedrooms
  💰 70M/month 📞 0905000131
  ```
- **N3-b** | trường `bedrooms` mong đợi **3.0** | PF đọc 3.0, gốc đọc 1.0 | PF xanh - phải giữ; gốc đỏ
  ```
  Whole house for rent, Hòa Xuân. ✔ 3 ensuite bedrooms ✔ 1 bedroom on the ground floor ✔ garden. 30tr/tháng. 0905000132
  ```
- **N3-c** | trường `bedrooms` mong đợi **1.0** | PF đọc 1.0, gốc đọc rỗng | PF xanh - phải giữ; gốc đỏ
  ```
  ONE BEDROOM apartment for rent, Trần Phú, Hải Châu. Fully furnished. 11tr. 0905000133
  ```
- **N3-d** | trường `bedrooms` mong đợi **2.0** | PF đọc 2.0, gốc đọc rỗng | PF xanh - phải giữ; gốc đỏ
  ```
  Spacious two-bedroom flat in Mân Thái, 12 triệu. 0905000134
  ```
- **N3-e** | trường `bedrooms` mong đợi **1.0** | PF đọc 1.0, gốc đọc rỗng | PF xanh - phải giữ; gốc đỏ
  ```
  Căn hộ 1bdr đường Nguyễn Chí Thanh, 9 triệu, full nội thất. 0905000135
  ```
- **N3-f** | trường `bedrooms` mong đợi **1.0** | PF đọc 1.0, gốc đọc 1.0 | PF xanh - phải giữ; gốc xanh
  ```
  Layout: 1-Bedroom apartment with 2 beds (1PN 2 giường), Đống Đa, 8tr. 0905000136
  ```

### N4 - bedrooms: studio + 'N bed' là bài hỗn hợp (mục 5)

- **N4-a** | trường `bedrooms` mong đợi **rỗng** | PF đọc 3.0, gốc đọc rỗng | PF đỏ - phải sửa; gốc xanh
  ```
  Studio có 2 bed, căn 3PN bên cạnh, Hải Châu 8tr 0905000141
  ```
- **N4-b** | trường `bedrooms` mong đợi **rỗng** | PF đọc rỗng, gốc đọc rỗng | PF xanh - phải giữ; gốc xanh
  ```
  Studio with 1 bed here, and a 2 bedroom unit next door, Sơn Trà 9tr 0905000142
  ```
- **N4-c** | trường `bedrooms` mong đợi **rỗng** | PF đọc rỗng, gốc đọc 0.0 | PF xanh - phải giữ; gốc đỏ
  ```
  Studio and one bedroom apartments available in the same building, 6tr to 9tr, 0905000143
  ```
- **N4-d** | trường `bedrooms` mong đợi **0.0** | PF đọc 0.0, gốc đọc 0.0 | PF xanh - phải giữ; gốc xanh
  ```
  Studio 30m2 có 1 bed lớn, ban công, Thanh Khê 6tr 0905000144
  ```
- **N4-e** | trường `bedrooms` mong đợi **0.0** | PF đọc 0.0, gốc đọc 0.0 | PF xanh - phải giữ; gốc xanh
  ```
  Cho thuê studio 28m2 đường Hoàng Diệu, full nội thất, 5tr5. 0905000145
  ```

### P1 - property_type: 'village', hashtag, 'Sevilla' không phải villa (mục 3)

- **P1-a** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc villa | PF xanh - phải giữ; gốc đỏ
  ```
  3-bedroom house for rent near Riverside Village 3, Cẩm Lệ.
  Garden, 2 car park. 18M/month 0905000151
  ```
- **P1-b** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc villa | PF xanh - phải giữ; gốc đỏ
  ```
  Brand new 2-storey house for rent, Sơn Trà, 4 bedrooms, 25tr/tháng.
  #PoolVilla #VillaSonTra #DaNangRental 0905000152
  ```
- **P1-c** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc villa | PF xanh - phải giữ; gốc đỏ
  ```
  House for rent in Thanh Khê, 3 bedrooms. Kitchen has a Sevilla induction cooker. 15tr. 0905000153
  ```
- **P1-d** | trường `property_type` mong đợi **villa** | PF đọc villa, gốc đọc villa | PF xanh - phải giữ; gốc xanh
  ```
  Luxury villa for rent with private pool, 5 bedrooms, Ngũ Hành Sơn. 80M/month 0905000154
  ```
- **P1-e** | trường `property_type` mong đợi **villa** | PF đọc villa, gốc đọc villa | PF xanh - phải giữ; gốc xanh
  ```
  Cho thuê biệt thự 6PN khu Nam Việt Á, có hồ bơi, 60tr/tháng. 0905000155
  ```
- **P1-f** | trường `property_type` mong đợi **rỗng** | PF đọc rỗng, gốc đọc villa | PF xanh - phải giữ; gốc đỏ
  ```
  Quiet village atmosphere, 2 bedrooms, 9tr/month, Hòa Vang. 0905000156
  ```

### P2 - property_type: chữ 'phòng' trần trụi thành room (mục 3, mục 6)

- **P2-a** | trường `property_type` mong đợi **rỗng** | PF đọc room, gốc đọc room | PF đỏ - phải sửa; gốc đỏ
  ```
  MẶT BẰNG KINH DOANH 120m2, mặt tiền 6m, hợp mở văn phòng, showroom, 35 triệu/tháng. 0905000161
  ```
- **P2-b** | trường `property_type` mong đợi **rỗng** | PF đọc room, gốc đọc room | PF đỏ - phải sửa; gốc đỏ
  ```
  CHO THUÊ KHÁCH SẠN 6 TẦNG – 20 PHÒNG – Võ Nguyên Giáp, 120 triệu/tháng. 0905000162
  ```
- **P2-c** | trường `property_type` mong đợi **rỗng** | PF đọc room, gốc đọc room | PF đỏ - phải sửa; gốc đỏ
  ```
  Homestay Trần Hưng Đạo, 4 phòng ngủ, WC khép kín từng phòng, rộng rãi, 50 triệu/tháng. 0905000163
  ```
- **P2-d** | trường `property_type` mong đợi **room** | PF đọc room, gốc đọc room | PF xanh - phải giữ; gốc xanh
  ```
  Cho thuê phòng trọ 20m2 gần ĐH Duy Tân, có gác, 2tr8/tháng. 0905000164
  ```
- **P2-e** | trường `property_type` mong đợi **room** | PF đọc room, gốc đọc room | PF xanh - phải giữ; gốc xanh
  ```
  PHÒNG 402 – 28m² nội thất cơ bản, có thang máy, giá 4tr5. Liên hệ xem phòng: 0905000165
  ```
- **P2-f** | trường `property_type` mong đợi **villa** | PF đọc room, gốc đọc villa | PF đỏ - phải sửa; gốc xanh
  ```
  CHO THUÊ #VILLA 5 TẦNG VIEW SÔNG, wc riêng từng phòng, 90tr/tháng. 0905000166
  ```
- **P2-g** | trường `property_type` mong đợi **rỗng** | PF đọc rỗng, gốc đọc room | PF xanh - phải giữ; gốc đỏ
  ```
  Cho thuê căn 2 phòng ngủ, 2 WC, 60m2, full nội thất, 12 triệu/tháng, Sơn Trà. 0905000167
  ```

### P3 - property_type: chữ 'nhà' trần trụi thắng căn hộ (mục 3, mục 4)

- **P3-a** | trường `property_type` mong đợi **apartment** | PF đọc house, gốc đọc apartment | PF đỏ - phải sửa; gốc xanh
  ```
  Cho thuê căn hộ 2PN tại Monarchy. Liên hệ xem nhà ngay: Zalo 0905000171
  ```
- **P3-b** | trường `property_type` mong đợi **apartment** | PF đọc house, gốc đọc apartment | PF đỏ - phải sửa; gốc xanh
  ```
  Căn hộ 1PN trống sẵn, có thể nhận nhà ngay, full nội thất, 9tr. 0905000172
  ```
- **P3-c** | trường `property_type` mong đợi **apartment** | PF đọc house, gốc đọc apartment | PF đỏ - phải sửa; gốc xanh
  ```
  Apartment 2 bedrooms near pharmacy (nhà thuốc), kindergarten (nhà trẻ), friendly landlord (chủ nhà). 12tr 0905000173
  ```
- **P3-d** | trường `property_type` mong đợi **apartment** | PF đọc house, gốc đọc apartment | PF đỏ - phải sửa; gốc xanh
  ```
  Căn hộ 1PN đường Trần Nhã, Sơn Trà, 8tr/tháng, full nội thất. 0905000174
  ```
- **P3-e** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc house | PF xanh - phải giữ; gốc xanh
  ```
  Cho thuê nhà nguyên căn 3 tầng, 4PN, gần chợ Hàn, 25tr/tháng. 0905000175
  ```
- **P3-f** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc house | PF xanh - phải giữ; gốc xanh
  ```
  Nhà phố 2 mê đường Hùng Vương, 3PN, hẻm ô tô, 20tr. 0905000176
  ```
- **P3-g** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc house | PF xanh - phải giữ; gốc xanh
  ```
  Cho thuê nhà 3PN hẻm xe hơi, Hải Châu, 14 triệu. 0905000177
  ```

### P4 - property_type: 'entire house' trong câu 'A hoặc B' / chân bài (mục 4)

- **P4-a** | trường `property_type` mong đợi **apartment** | PF đọc house, gốc đọc apartment | PF đỏ - phải sửa; gốc xanh
  ```
  CHO THUÊ CĂN HỘ MỚI 1PN hoặc NGUYÊN CĂN, Nam Hội An
  New 1-bedroom apartment or entire house for rent in South Hoi An. 10tr 0905000181
  ```
- **P4-b** | trường `property_type` mong đợi **apartment** | PF đọc house, gốc đọc apartment | PF đỏ - phải sửa; gốc xanh
  ```
  2-bedroom apartment for rent, Phan Châu Trinh, 14tr.
  See also: brand new house for rent in our channel. 0905000182
  ```
- **P4-c** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc apartment | PF xanh - phải giữ; gốc đỏ
  ```
  Brand new house for rent, 3 bedrooms, near the Sun Ponte apartment complex, Hải Châu, 22tr. 0905000183
  ```
- **P4-d** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc apartment | PF xanh - phải giữ; gốc đỏ
  ```
  Cho thuê nhà nguyên căn 3PN gần chung cư Monarchy, 16tr/tháng. 0905000184
  ```

### P5 - property_type: 'villa area' / danh sách loại làm thành villa (mục 3, mục 4)

- **P5-a** | trường `property_type` mong đợi **house** | PF đọc villa, gốc đọc villa | PF đỏ - phải sửa; gốc đỏ
  ```
  3 BEDROOM HOUSE FOR RENT – Hòa Xuân, close to the riverside villa area. 3-storey house. 38M/month 0905000191
  ```
- **P5-b** | trường `property_type` mong đợi **house** | PF đọc villa, gốc đọc house | PF đỏ - phải sửa; gốc xanh
  ```
  Nhà 3 tầng 3PN, sát khu biệt thự ven sông Cẩm Lệ, 32tr/tháng. 0905000192
  ```
- **P5-c** | trường `property_type` mong đợi **apartment** | PF đọc villa, gốc đọc apartment | PF đỏ - phải sửa; gốc xanh
  ```
  1-bedroom apartment for rent, Lê Lợi, 9tr.
  Our listings: apartments | villas | penthouses | houses. 0905000193
  ```
- **P5-d** | trường `property_type` mong đợi **villa** | PF đọc villa, gốc đọc villa | PF xanh - phải giữ; gốc xanh
  ```
  Villa 4 bedrooms for rent near the beach, private pool. 65M/month 0905000194
  ```

### P6 - property_type: chữ chỉ có trong link nhóm (mục 4, cần quyết định)

- **P6-a** | trường `property_type` mong đợi **apartment** | PF đọc rỗng, gốc đọc apartment | QUYẾT ĐỊNH (xem (c)); gốc xanh
  ```
  Spacious 2-bedroom unit, 5th floor, full furniture, 15M VND/month
  Agent: 0905000201
  Group: https://t.me/ExampleApartmentDN
  ```
- **P6-b** | trường `property_type` mong đợi **apartment** | PF đọc rỗng, gốc đọc apartment | QUYẾT ĐỊNH (xem (c)); gốc xanh
  ```
  Bright 1-bedroom unit, 3rd floor near beach, 12M/month. Vacant now.
  WhatsApp 0905000202 https://t.me/DemoApartmentGroup
  ```
- **P6-c** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc apartment | PF xanh - phải giữ; gốc đỏ
  ```
  3-bedroom house for rent, Cẩm Lệ, 16M/month. 0905000203
  https://t.me/DemoApartmentsForRent
  ```
- **P6-d** | trường `property_type` mong đợi **house** | PF đọc house, gốc đọc apartment | PF xanh - phải giữ; gốc đỏ
  ```
  Cho thuê nhà nguyên căn 3PN, Hải Châu, 20tr. Nhóm: https://t.me/DemoApartmentGroup 0905000204
  ```
- **P6-e** | trường `property_type` mong đợi **rỗng** | PF đọc rỗng, gốc đọc rỗng | PF xanh - phải giữ; gốc xanh
  ```
  Lovely place, 2 bedrooms, quiet, 12M/month. 0905000205
  https://t.me/DanangRentalsDemo
  ```

### P5 - property_type: 'villa area' / danh sách loại làm thành villa (mục 3, mục 4)

- **P5-e** | trường `property_type` mong đợi **villa** | PF đọc villa, gốc đọc villa | PF xanh - phải giữ; gốc xanh
  ```
  Cho thuê biệt thự 4PN sát biển Mỹ Khê, nội thất cao cấp, 70tr/tháng. 0905000195
  ```

## (c) Quyết định cần điều phối (không phải việc của Codex)

- D1. Ngưỡng type "ngoài hướng" <= 10: P1 một mình là 16 tin ĐÚNG, không có cặp (villa, house) trong `expected_move`, dù spec nhóm a coi 247 tin villa là sai. Sửa code không đưa được xuống 10 mà không làm sai lại. ĐÃ XÁC MINH số đếm. Cần quyết: coi bảng thiếu một cặp (ghi lý do, có cổng), hoặc chấp nhận trượt có chủ ý. Tôi không đổi ngưỡng.
- D2. Dòng đầu so với thân bài ở bedrooms (N2): để thân bài thắng thì ~153 tin dời value->value vượt ngưỡng 10; để về đúng gốc thì chỉ sửa 12 tin. Hai ca N2-c, N2-d (thân bài tiếng Việt, gốc cũng đọc dòng đầu) bị đánh dấu QUYẾT ĐỊNH vì đúng theo nghĩa nhưng đẩy ca này vào đúng 153 tin kia. Đúng/sai của dòng đầu so với thân bài ở 153 tin CHƯA AI KIỂM.
- D3. Chữ trong link nhóm (P6): spec 3.1 bỏ link; nhưng 5 trên 7 tin bộ giữ riêng 1 chỉ có chữ loại trong link đều được gán nhãn apartment, 2 còn lại gán house (và đó là tin gốc sai; mới ra rỗng, cũng không đúng). Phương án dự phòng "link chỉ dùng khi thân bài không có chữ loại nào" lấy lại 5 tin, không mất tin nào trong bộ 1 (ĐÃ XÁC MINH trên bộ 1), nhưng huỷ phần lớn nhóm b của spec (99 tin apartment -> rỗng). Đề xuất bộ giữ riêng 2 là nơi đo, vì bộ 1 đã cháy; đây là THIẾU BẰNG CHỨNG cho lợi ích thật. Ca P6-a, P6-b chỉ ghim nếu chọn phương án dự phòng; P6-c, P6-d, P6-e đúng theo cả hai phương án.
- D4. Margin bedrooms: sau khi sửa N2, còn đúng 8 lần đổi ngoài hướng (đều đúng theo nghĩa). Mọi sửa thêm động tới thứ tự đọc `bed` có nguy cơ vượt 10.
- D5. Tin mẫu L2 của mô phỏng cần chữ loại hình (do chủ bộ mô phỏng), vì PF đọc đúng hơn gốc.
