# Đo: khi nào hai tin của hai môi giới khác nhau là "cùng một căn thật" (dựa ảnh)

Ngày 2/11/2026. Chỉ đọc. Kho: D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db (mở mode=ro).
Script: .coord/photohash/same_unit_pairs.py (ghép ảnh), analyze.py (đếm), sample.py (lấy mẫu + dựng ảnh ghép).
Ảnh tải về: .coord/photohash/img/ ; ảnh ghép đã xem: montage_00..19.jpg ; mẫu: sample_meta.json.

## 1. Cụm của kho có dùng làm đáp án được không: KHÔNG (vòng tròn) — đã xác minh bằng đọc code
rental-leads/nhatot_normalize_dedup.py: cạnh "confirmed_same_listing" chỉ khi photo_gate = (>= 2 ảnh gần giống, Hamming <= 6 trên dHash) VÀ phủ >= 50% thư viện ảnh nhỏ hơn, cộng đủ trường bắt buộc và không xung đột cứng; cụm = union-find trên các cạnh đó (dòng 157-190, 300-315). Vậy cụm được dựng từ chính dHash. Tôi không dùng cụm làm đáp án. (Chỉ đối chiếu phụ: trong cặp khác tài khoản khớp >= 3 ảnh, 86% cùng cụm; khớp 1 ảnh chỉ 19% — con số này không phải bằng chứng đúng/sai.)

## 2. dHash của kho có cùng thuật toán với photos.py:63 không: CÙNG — đã xác minh bằng đọc code
Kho lưu 16 ký tự hex (64 bit). Cache dHash do reconcile_nhatot_d1.py:169-171 và backfill_phashes.py tính: xám, resize (9,8) LANCZOS, so điểm kề nhau, đúng như photos.py. Ngoại lệ: kho CHỈ có dHash, không có pHash, nên vế "HOẶC pHash" của find_photos_by_hash không đo được ở đây (chưa ai kiểm). Ảnh trong kho là ảnh CDN Chotot (preset:view), KHÔNG phải ảnh qua nén Telegram: kết luận chỉ đúng trong phạm vi kho.

## 3. Số cặp toàn kho (cặp tin khác tài khoản môi giới; tài khoản 31143821 "Cộng Đồng Nhà Đất" tách riêng)
Kho: 8.076 tin, 1.331 tài khoản, 54.191 ảnh (1 ảnh null). Lưu ý: payload ghi tài khoản "Cộng Đồng Nhà Đất" có 1.619 tin, không phải 567 như đề bài (chưa giải thích được chênh lệch; có thể 567 là con số khác/lọc khác).
Số ảnh khớp của một cặp = min(số ảnh phía A có khớp, số ảnh phía B có khớp).

Không kể Cộng Đồng (nonCD), số cặp theo ngưỡng Hamming:
| T | 1 ảnh | 2 ảnh | 3+ ảnh | tổng >= 1 | >= 2 | >= 3 | 3+ & đủ điều kiện phụ |
|---|---|---|---|---|---|---|---|
| 0 | 1390 | 1175 | 3615 | 6180 | 4790 | 3615 | 2191 |
| 3 | 1088 | 922 | 4920 | 6930 | 5842 | 4920 | 2956 |
| 5 | 1117 | 895 | 5052 | 7064 | 5947 | 5052 | 3035 |
| 8 | 1870 | 920 | 5165 | 7955 | 6085 | 5165 | 3097 |
| 10 | 6966 | 958 | 5201 | 13125 | 6159 | 5201 | 3126 |
Với Cộng Đồng (T=5): 1 ảnh 109, 2 ảnh 118, 3+ ảnh 376 (tổng 603; chỉ 93 cặp có điều kiện phụ vì Cộng Đồng thiếu diện tích).
Điều kiện phụ = cùng quận + diện tích lệch <= 10% + cùng số phòng ngủ.
Đọc: từ 0 đến 5 số cặp gần như phẳng (+14%); ở T=10 cặp 1 ảnh vọt gấp 6 lần (1117 -> 6966) = nhiễu do trùng ngẫu nhiên; cặp >= 2 ảnh vẫn ổn (+3,6% từ T=5 tới 10). Ngưỡng 5 nằm trên đoạn phẳng; vài ảnh ở d=4,5 xem bằng mắt vẫn là cùng một ảnh (nén lại). Ngưỡng 8-10 chưa xem ảnh: thiếu bằng chứng, nhưng số đếm báo động ở 1 ảnh.

## 4. Đáp án độc lập: chấm bằng mắt, 60 cặp (hạt 20261102, T=5)
Tiêu chí ghi trước khi xem ảnh: "cùng căn" = ảnh khớp là cảnh trong nhà/ban công đặc thù của một căn, và hai tin không mâu thuẫn rõ về quận; "khác căn" = ảnh khớp chỉ là tiện ích dùng chung của toà (hồ bơi, phòng gym, mặt tiền, sảnh, logo, ảnh mẫu) hoặc mâu thuẫn quận khi chỉ có 1 ảnh khớp; "không rõ" = ảnh 404 (tin đã gỡ, không xem được cả hai phía) hoặc dữ liệu mâu thuẫn mà ảnh không phân xử được. Mỗi nhóm 9 cặp nonCD + 6 cặp Cộng Đồng = 60.
Giới hạn thật: ảnh khớp gần như giống hệt (d 0-1), nên mắt chỉ phân biệt được "ảnh đặc thù căn" với "ảnh tiện ích chung"; mắt KHÔNG phân biệt được "cùng căn" với "môi giới B dùng lại ảnh của A cho căn khác trong cùng toà". Vì vậy "cùng" ở đây = ảnh cùng một căn vật lý, chưa phải bằng chứng hợp đồng. 17/60 cặp không xem được (ảnh 404), con số này làm mẫu nhỏ hơn.

| Nhóm (T=5) | cùng | khác | không rõ | cùng/đã chấm | số cặp toàn kho |
|---|---|---|---|---|---|
| 1 ảnh, không điều kiện phụ | 2 | 4 | 3 | 2/6 | 545 |
| 1 ảnh, có điều kiện phụ | 7 | 0 | 2 | 7/7 | 572 |
| 2 ảnh, không điều kiện phụ | 5 | 0 | 4 | 5/5 | 396 |
| 2 ảnh, có điều kiện phụ | 7 | 0 | 2 | 7/7 | 499 |
| 3+ ảnh, không điều kiện phụ | 4 | 1 | 4 | 4/5 | 2017 |
| 3+ ảnh, có điều kiện phụ | 7 | 0 | 2 | 7/7 | 3035 |
| Cộng Đồng x môi giới (hỗn hợp) | 6 | 0 | 0 | 6/6 | 603 |
Tổng 38 cùng, 5 khác, 17 không rõ.

Kiểu nhầm thấy được: (a) ảnh tiện ích chung: hồ bơi sân thượng (#0), phòng gym + hồ bơi giữa hai căn 1PN/2PN khác giá cùng toà (#42); (b) cùng một ảnh nhưng hai tin ở hai quận khác nhau (#1, #4, #6, cả ba chỉ khớp 1 ảnh): ảnh bị dùng lại; (c) ảnh có logo watermark của một môi giới (An Phúc, Haviland...) xuất hiện ở tin tài khoản khác: vẫn cùng căn ở các cặp đã xem. Không gặp logo/ảnh mẫu/ảnh chèn chữ làm trùng sai trong mẫu, nhưng mẫu nhỏ.
Cặp 2+ ảnh nhưng thông số lệch (phòng ngủ 3 vs 6, 4 vs 3, diện tích 56/45...) phần lớn vẫn là cùng căn: môi giới ghi số phòng ngủ/diện tích khác nhau. Luật phụ về diện tích/phòng ngủ vì thế làm mất nhiều cặp thật.

> [THAY 22/11/2026, quyết định 71–72 của chủ dự án] Phần bỏ qua số phòng ở cặp ≥2 ảnh hết hiệu lực: hai tin đều ghi số phòng mà khác nhau là hai căn; một bên trống thì vẫn theo ảnh. Số đo ở trên giữ nguyên làm hồ sơ.

## 5. Bảng luật ứng viên (toàn kho, nonCD, T=5; độ chính xác ước theo trọng số từng nhóm, chỉ tính cặp đã chấm; n nhỏ, cỡ +-10-20 điểm)
| Luật | số cặp bị coi là trùng | đúng trên mẫu (cùng/đã chấm) | ước đúng toàn kho | ước bỏ sót (so với tổng cặp thật ước 6.300) | ước cặp nhầm |
|---|---|---|---|---|---|
| A: >= 1 ảnh | 7.064 | 32/37 | ~89% | 0% | ~770 |
| B: >= 2 ảnh | 5.947 | 23/24 | ~93% | ~12% | ~400 |
| C: >= 3 ảnh | 5.052 | 11/12 | ~92% | ~26% | ~400 |
| D: >= 1 ảnh + điều kiện phụ | 4.106 | 21/21 | 100% trên mẫu (không có nhầm trong 21; trần trên ~13% theo quy tắc ba) | ~35% | 0 thấy |
| E: >= 2 ảnh + điều kiện phụ | 3.534 | 14/14 | 100% trên mẫu (trần ~19%) | ~44% | 0 thấy |
| F: >= 2 ảnh HOẶC (1 ảnh + điều kiện phụ) | 6.519 | 30/31 | ~94% | ~3% | ~400 |
Các số "bỏ sót / nhầm" là ước từ mẫu, nhãn: thiếu bằng chứng (n nhỏ, 28% cặp không xem được).
Cặp nhầm còn lại của B và F đều dồn vào kiểu "ảnh tiện ích chung của toà" (n=1 trong mẫu: gym + hồ bơi).

## 6. Đề xuất (tối đa 2 luật cho chủ dự án chọn)
Luật 1 (đề xuất làm trước): "khớp >= 2 ảnh (Hamming <= 5, dHash) giữa hai tin khác môi giới" => coi là cùng một căn, tự gợi ý gộp/hỏi môi giới. Giá: bỏ sót ~12% cặp thật (chủ yếu cặp chỉ chung 1 ảnh), nhầm ~7% (cặp chung 2+ ảnh nhưng thật là hai căn cùng toà dùng chung ảnh tiện ích; thấy 1/24 trong mẫu). Nhãn: đã xác minh "T=5 là ngưỡng ổn" và "2+ ảnh giảm nhiễu mạnh so với 1 ảnh" (đếm toàn kho + mắt); thiếu bằng chứng cho tỉ lệ chính xác (n=24, 28% không xem được).
Luật 2 (thận trọng hơn): "chỉ 1 ảnh khớp thì chỉ coi là trùng khi cùng quận + diện tích lệch <= 10% + cùng số phòng ngủ; từ 2 ảnh trở lên thì không cần điều kiện phụ" (= luật F). Thêm 572 cặp 1 ảnh đúng (7/7 trên mẫu), bỏ sót ~3%, nhầm tương tự luật 1. Một ảnh khớp mà không có điều kiện phụ (545 cặp) chỉ đúng 2/6 nên KHÔNG nên tự gộp: chỉ hỏi môi giới hoặc bỏ qua. Cũng không nên dùng điều kiện phụ như điều kiện bắt buộc cho mọi cặp (mất ~35-44% cặp thật vì môi giới ghi diện tích/phòng ngủ lệch).

> [THAY 22/11/2026, quyết định 71–72 của chủ dự án] Phần bỏ qua số phòng ở cặp ≥2 ảnh hết hiệu lực: hai tin đều ghi số phòng mà khác nhau là hai căn; một bên trống thì vẫn theo ảnh. Số đo ở trên giữ nguyên làm hồ sơ.
Hai luật nên kèm: loại ảnh xuất hiện ở >= 3 tài khoản khác nhau khỏi bộ đếm (kho có 2.364 dHash như vậy trên 38.700 dHash khác nhau; chưa đo xem chúng là ảnh toà hay căn thật được nhiều môi giới đăng: chưa ai kiểm) — đây là cách hợp lý nhất để chặn kiểu nhầm hồ bơi/gym/mặt tiền; chưa thử.

## 7. Phần KHÔNG chuyển sang ảnh qua Telegram được (chưa đo trong kho này)
- Kho là ảnh CDN Chotot; mọi số trên là cho ảnh kiểu đó. Ảnh qua Telegram bị nén/đổi cỡ lại: dHash 64 bit có thể lệch hơn; trong kho, ảnh nén lại của Chotot vẫn lệch d <= 5 (thấy cặp d=4, 5 cùng ảnh), nhưng đó không phải nén Telegram. Chưa ai kiểm.
- Vế pHash của find_photos_by_hash không có trong kho nên chưa đo; "dHash HOẶC pHash" có thể nhiều nhầm hơn dùng một hash (thiếu bằng chứng).
- Ngưỡng 8-10 chưa xem ảnh; số đếm cho thấy cặp 1 ảnh vọt lên ở T=10 nên không nên nới.
- Giữ nguyên: luật dựa ảnh chỉ trả lời "ảnh trùng", không phân biệt được "môi giới B dùng lại ảnh của A cho căn khác trong cùng toà".
