# DOANFIX — tên đường chỉ khác dấu (Q5 của MAPFIX2)

Opus, 08/11/2026, trên e7a5240 (nhánh doanfix). Test chấp nhận: `tests/test_doanfix.py` (luật R21: lượt
code không sửa tệp test). Lượt song song LOCCREATE (cây TrueNestLCR) đổi `location_fields`
(`street_match` dưới `canonical_street`), `db/listings.py`, `listing_ai.py`, `parser.py` → lượt này
**làm sau LOCCREATE**, trên main đã có LOCCREATE.

## 0. Vấn đề
Danh mục giữ **một** tên cho mỗi khoá bỏ dấu (`locations._load` → `street_by_norm`, "tên đến trước
thắng"). Hai đường khác nhau như "Đường Doãn Khuê" và "Đường Đoàn Khuê" cùng khoá `doan khue`, nên gõ,
dán hay **bấm chọn** "Đoàn Khuê" đều thành Doãn Khuê (đường khác, cách 1,98 km).

## 1. Đo trên e7a5240 (đã xác minh, chạy qua pytest)
### 1.1 Danh mục
13 nhóm khoá trùng mà tên có dấu khác nhau + 1 nhóm chỉ khác vị trí dấu (Tuý/Túy) = 14 cặp, 28 mục.
Ngoài ra 264 nhóm khoá trùng chỉ do tiền tố ("Trường Chinh"/"Đường Trường Chinh") — không thuộc lượt này.

| Khoá | Tên A (đang thắng) | Tên B (bị nuốt) | Cách nhau | Phường gần nhất A / B |
|---|---|---|---|---|
| doan khue | Đường Doãn Khuê | Đường Đoàn Khuê | 1,98 km | Hòa Cường 1,4 / Ngũ Hành Sơn 2,0 |
| hoa son 1..5 | Hỏa Sơn N | Đường Hóa Sơn N | 2,7–5,3 km | Ngũ Hành Sơn / Hòa Cường |
| huyen tran cong chua | Huyen Tran Cong Chua (OSM thiếu dấu) | Đường Huyền Trân Công Chúa | 3,0 km | cả hai Hội An Tây |
| le dinh tham | Lê Đình Thám | Đường Lê Đình Thâm | 14 km | Hội An Đông 10,3 / Hội An Tây 1,2 |
| nguyen ba phat | Nguyên Bá Phát | Đường Nguyễn Bá Phát | 6,9 km | Cẩm Lệ / Liên Chiểu |
| nguyen nghiem | Nguyễn Nghiễm | Đường Nguyễn Nghiêm | 10,9 km | Ngũ Hành Sơn / Thanh Khê |
| nguyen nho tuy | Nguyễn Nho Tuý | Đường Nguyễn Nho Túy | 8,8 km | Điện Bàn 0,6 / Điện Bàn Đông 3,6 |
| nguyen thanh han | Nguyễn Thành Hãn | Đường Nguyễn Thành Hân | 61 km | Tam Kỳ / Hòa Cường |
| phan thanh tai | Phan Thành Tái | Đường Phan Thành Tài | 45 km | Bàn Thạch / Hải Châu |
| thanh vinh 5 | Thành Vinh 5 | Đường Thanh Vinh 5 | 14 km | Sơn Trà / Liên Chiểu |

### 1.2 Các hàm hiện nay trả gì (chữ gõ là tên B có dấu)
| Hàm | Gõ tên A | Gõ tên B có dấu | Gõ không dấu |
|---|---|---|---|
| `locations.find_street_in_text` | A | **A** (sai) | A |
| `parser.parse_street` / `parse_listing` | A | **A** (sai) | A, kể cả khi phường trong tin gần B |
| `location_fields.canonical_street` (sửa căn; sau LOCCREATE: mọi lần tạo căn) | A | **A** (sai, kể cả tên B bấm từ nút) | A |
| `locations.search_streets` (ô chọn đường của bot, `suggest` của web) | chỉ A | **chỉ A** | chỉ A — B không bao giờ được gợi ý |
| `map_geo._street_match` (MAPFIX2) | A | B (đúng) | không vòng (ambiguous) |

Đúng cho cả 11 nhóm có tên B mang dấu. Ngoại lệ: "Thanh Vinh 5" viết không dấu thanh nên chữ gõ không
phân biệt được với gõ không dấu. "Huyen Tran Cong Chua": map_geo coi là mơ hồ → không vòng (luật R3 sửa).

### 1.3 Golden multicity1
2 đỏ sẵn trên e7a5240 của `test_text_readers_unchanged_on_frozen_inputs`: "Trạm hải văn Sơn Trà" và
"phường Trạm hải văn Sơn Trà" (`find_street` hiện ra None). **Không** chứa khoá nào của 14 cặp → không do
lượt này; cơ chế đỏ chưa ai kiểm. Golden có mọi tên đường ("X" và "đường X") nên sửa R1/R2 **sẽ** đổi băm
`text_outputs` của đúng các chữ chứa 14 khoá trên (xem Q-C).

### 1.4 Phát hiện phụ (không sửa ở lượt này)
"Cho thuê nhà 12 Hóa Sơn 1" → phường Hòa Khánh, quận Liên Chiểu: "hoa son" khớp xã cũ Hòa Sơn. Không
liên quan khoá đường (`street_districts` không chứa khoá nào trong 14 cặp — đã đo).

## 2. Luật (đề xuất — CẦN CHỦ DỰ ÁN DUYỆT, xem mục 4)
Khoá có dấu: chữ thường NFC, bỏ tiền tố số nhà và `đường/duong/street/st`, dấu thanh dồn ra sau chữ
(Tuý == Túy; Doãn ≠ Đoàn). Giống `map_geo._accent_key` — **dùng chung một hàm** (đưa về `locations`,
map_geo gọi lại), không viết bản thứ hai.

- **R1. Chữ có dấu khớp đúng tên có dấu → tên đó.** Áp cho `find_street_in_text`, `parse_street`
  (mọi nhánh dùng `street_by_norm`), `location_fields.street_match`/`canonical_street`,
  `search_streets` (tên khớp dấu đứng đầu). Chữ có dấu nhưng không khớp tên có dấu nào (gõ sai dấu) →
  lùi về khoá bỏ dấu như hiện nay; nếu khoá đó trùng nhiều tên → R2.
- **R2. Khoá bỏ dấu trùng nhiều tên, chữ không khớp dấu tên nào** (gõ không dấu, hoặc "Thanh Vinh 5"):
  - `search_streets`: gợi ý **mọi** tên của khoá (bỏ trùng theo khoá có dấu, không theo khoá bỏ dấu).
    Bot hỏi-từng-bước (`feat_intake` nhánh `awaiting == "street"`) và `suggest` của web hưởng luôn.
  - `parse_listing`: phường (hoặc các phường của quận) đọc được trong cùng tin → chọn tên có điểm gần
    nhất, trong 6 km (cùng ngưỡng `CLUSTER_PICK_MAX_M` của map_geo, dùng lại `_area_refs`); không có
    vùng hoặc không tên nào trong 6 km → **không tự chọn**: `street` = chữ như đã viết (gộp khoảng
    trắng, ví dụ "Doan Khue"), độ tin `low`. (Phương án khác: `None` → xem Q-A.)
  - `find_street_in_text` (không có ngữ cảnh vùng): trả `None` cho khoá trùng.
  - `street_match` → `None` (mơ hồ, như luật y/i của LOCCREATE); `canonical_street` → chữ như gõ.
  - map_geo: giữ như MAPFIX2 (Q4 A: không vòng đường).
- **R3. Cùng một đường viết hai kiểu → gộp làm một tên**, tên hiển thị là bản **có dấu đúng**:
  Tuý/Túy (tự gộp bằng khoá có dấu) và "Huyen Tran Cong Chua" → "Đường Huyền Trân Công Chúa". Bản OSM
  thiếu dấu **không** suy ra được bằng luật chung ("Đường Thanh Vinh 5" cũng toàn chữ không dấu nhưng là
  đường khác, 14 km) → danh sách gộp tường minh (một tệp dữ liệu nhỏ hoặc hằng trong `locations`),
  hiện có đúng 1 mục. map_geo coi hai mục của nhóm R3 là một đường (hết "ambiguous").
- **Giữ nguyên**: mọi tên không thuộc 14 khoá trên (3 682 tên trừ 28 mục) — `canonical_street`,
  `find_street_in_text`, `parse_listing`, `search_streets` ra y như e7a5240; tên chỉ khác tiền tố
  "Đường" vẫn là **một** gợi ý.

## 3. Test chấp nhận (`tests/test_doanfix.py`, 153 test: **94 đỏ / 59 xanh** trên e7a5240)
Mọi đỏ là `AssertionError` (đã kiểm). Lệnh: `python -m pytest tests/test_doanfix.py -q` (cwd = gốc repo).

| Nhóm | Số | Trên e7a5240 |
|---|---|---|
| Chốt dữ liệu: danh mục đúng 13 nhóm + nhóm Tuý | 1 | xanh |
| R1 find / parse_listing / canonical_street / search (23 tên có dấu × 4) | 92 | 44 đỏ (tên B), 48 xanh (tên A + Thành Vinh 5) |
| R2 search không dấu đủ mọi tên (12) | 12 | đỏ |
| R2 find / parse_listing / canonical_street không tự chọn (12 × 3) | 36 | đỏ |
| R2 phường trong tin chọn tên gần (4 ca) | 4 | 2 đỏ (Hân, Tài), 2 xanh do may (Hãn/Tam Kỳ, Doãn/Hòa Cường) |
| R3 hai kiểu viết một kết quả (2 nhóm × 2) | 4 | xanh (giữ khi sửa) |
| Chốt: mọi tên khác `canonical_street` không đổi; tiền tố một gợi ý; Lê Duẩn/Le Duan | 4 | xanh |

R3 chỉ kiểm "hai kiểu viết ra cùng một tên trong nhóm", **chưa** ép tên hiển thị có dấu (chờ Q-B).
Test không gọi `street_match` (chưa có trên e7a5240); kiểm qua `canonical_street` mà LOCCREATE giữ.

## 4. Câu hỏi mở cho chủ dự án
- **Q-A** Tin dán không dấu, không phường ("45 Doan Khue"): (đề xuất) giữ chữ như viết, độ tin thấp,
  không vòng bản đồ, bot/web để môi giới chọn lại; hoặc để trống đường để bot hỏi ngay.
- **Q-B** Nhóm R3: (đề xuất) hiển thị "Đường Huyền Trân Công Chúa" thay bản OSM thiếu dấu. Căn cũ đã lưu
  "Huyen Tran Cong Chua" — đổi khi sửa căn hay để nguyên?
- **Q-C** Golden multicity1: (đề xuất) lượt code không đụng golden; sau lượt, Opus chạy so sánh: chỉ chữ
  chứa 14 khoá được phép đổi, rồi dựng lại đúng các mục đó (ghi commit riêng). 2 đỏ "Trạm hải văn" xử lý
  riêng.
- **Q-D** Tuý/Túy cách 8,8 km, hai phường khác (Điện Bàn / Điện Bàn Đông): cùng tên nhưng có thể là hai
  đoạn đường khác nhau. Gộp TÊN là đúng; chọn điểm bản đồ để luật tản rộng MAPFIX2 lo — đồng ý?
- **Q-E** Căn đã lưu sai (gõ Đoàn Khuê mà lưu Doãn Khuê): không phân biệt được với căn đúng Doãn Khuê
  từ dữ liệu → (đề xuất) không sửa ngược; nếu cần thì đếm căn có tin gốc chứa "Đoàn Khuê" trước.

## Chủ dự án duyệt 08/11 (popup)
- R1, R2, R3 duyệt nguyên.
- Câu A: tin không dấu, không phường, khoá trùng → giữ chữ như viết, độ tin thấp, không vẽ vòng bản đồ.
- Câu B/E: căn cũ đã lưu (Doãn nhầm, Huyen Tran thiếu dấu) để nguyên, không sửa ngược.
- Câu C (điều phối áp): lượt code không đụng golden multicity1; sau đó so và dựng lại đúng các mục chứa 14 khoá trong commit riêng.
- Câu D (điều phối áp): gộp tên Tuý/Túy, điểm bản đồ để luật đường trải rộng MAPFIX2.
- Lượt code chỉ bắt đầu sau khi LOCCREATE vào main (cùng parser.py + location_fields.py).
