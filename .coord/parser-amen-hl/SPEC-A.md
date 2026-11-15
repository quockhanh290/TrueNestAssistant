# Đặc tả PARSEA — việc A: tiện ích tự điền từ bài dán, tính điểm ngay (kế hoạch parser, mục 3)

Opus viết 15/11/2026. Nhánh `parsea`, worktree `D:\TrueNest\TrueNestPARSEA`. Người code KHÔNG sửa
`tests/test_parsea_acceptance.py` và `tests/fixtures/parsea_*.json` (bài kiểm chấm).
Chạy kiểm: `python -m pytest tests/test_parsea_acceptance.py -q` (CHỈ qua pytest; conftest đặt DB tạm).
Cũng phải còn xanh (đụng cùng đường): `tests/test_parsec_acceptance.py`, `tests/acceptance/intake2/test_intake2.py`,
`tests/acceptance/fwdfix/test_fwdfix_r3.py`, `tests/acceptance/rawdesc4/test_rawdesc4_lexicon.py`,
`tests/acceptance/descfix2/test_descfix2_route.py`, mọi test có chữ `amenit` hoặc `quality_score` trong tên tệp/nội dung
(người code tự `grep -l` rồi chạy, ghi danh sách vào báo cáo).

## 0. Luật gốc không đổi
- **Bot = mini app**: luật nằm trong hàm dùng chung ở `db/listing_rules.py` (có thể gọi tiếp vào
  `listings/listing_codes.py`). Bot (`intake/feat_intake.py`) và web (`webapp/api_clients_deals.py: parse_text_api`)
  đều đi qua `intake/parser.parse_listing` (web qua `ai/listing_ai.read_listing`, hàm này gọi `parse_listing`),
  nên **chốt duy nhất là `_parse_listing_uncached`**. Không viết luật tiện ích riêng ở bot hay web.
- Cách đếm điểm giữ nguyên: 0,5 điểm/mục, trần 5 điểm (10 mục) ở `core/schema.py: _field_score`. Không đổi trọng số.
- Không đụng điểm nổi bật (`parse_highlights`, việc B) và các trường khác của `parse_listing`.

## 1. Số đo gốc (15/11, chạy hàm hiện tại trên bộ giữ riêng, script scratchpad `parsea_*.py`)
- `parse_listing` điền `amenities` 0/300 tin (đã kiểm lại 0/275 sau khi bỏ tin cụt). `match_field("amenities")` và
  `rawdesc.machine_features` có bảng alias + bộ lọc phủ định/gần (`rawdesc._machine_hit_ok`) nhưng chỉ dùng cho mô tả.
- Bộ giữ riêng 275 tin (300 trừ 23 tin cụt + 2 tin không phải cho thuê). **Bài phình theo khuôn:** 208 khuôn cho
  300 tin; một khuôn tiếng Anh ("9️⃣ Other conditions … clean 1 a week") chiếm 36 tin. Số lượt và số khuôn của 8 mã:
  ban công 76/61, máy giặt 82/66, thang máy 67/24, wifi 64/20, bãi xe 61/18, dọn phòng 62/19, hồ bơi 51/38, bếp 44/42.
  → Thang máy, wifi, bãi xe, dọn phòng có ≥30 lượt nhưng chỉ 18–24 khuôn độc lập.
- Bộ lọc tham chiếu (`_machine_hit_ok` có sẵn) áp lên bảng alias, đo trên bài kiểm này: độ phủ đạt 6/8 mã; hụt
  dọn phòng 34% (theo khuôn 84%, vì "clean 1 a week" không khớp alias) và bãi xe theo khuôn 89% ("nhà xe", "sân để ô tô");
  9/211 tin tự điền sai (4,3%): gym trong danh sách xung quanh, "an ninh" của khu dân cư, "hair dryer", "rooftop
  infinity pool" thành sân thượng, "spa" là loại hình kinh doanh; 11 lỗi trên 75 tin gây nhầm (phủ định 5, gần 4,
  with or without 2). Nghĩa là ngưỡng đạt được nhưng phải sửa thật, không chỉ nối dây.
- Uy tín (`core/utils.broker_profile_score`): 60% độ đầy đủ trung bình + 40% độ mới − 10 điểm mỗi lần báo còn trống
  sai. Báo cáo "Tiện ích không đúng thực tế" (`db/share.py`, lý do `amenity_wrong`) chỉ lưu và báo môi giới,
  **không có dòng code nào trừ uy tín vì tiện ích** (đọc 15/11: chỉ `db/refresh.py:77` tăng bộ đếm phạt).
  Câu ở `feat_intake.guided_mode_guided` ("Khai khống tiện ích … sẽ bị trừ điểm uy tín nếu khách báo sai") là lời hứa
  chưa có code.

## 2. Việc THUỘC A
**A1. Hàm chung `listing_rules.auto_amenities(text) -> list[str]`.**
- Trả mã trong danh mục 18 mã (`listing_codes.codes("amenities")`), không trùng, theo thứ tự xuất hiện đầu tiên.
  `""`/`None` → `[]`. Thuần (không DB, không đồng hồ, không AI).
- Dựa trên bảng alias `data/listing_aliases.json` + bộ chặn ngữ cảnh. Được sửa/thêm alias. Bộ chặn nên gộp với
  `rawdesc._machine_hit_ok` thành MỘT chỗ (để danh sách tiện ích trong mô tả và trường `amenities` không lệch nhau);
  nếu gộp thì các test rawdesc/descfix2 phải còn xanh.
- Luật ngữ cảnh (quyết định 15/11):
  - **Không tính:** phủ định ("no gym", "không có máy giặt", "❌ …", "Parking: no", "but there is no parking space");
    gần/xung quanh ("near/gần/cạnh X", "X nearby", "surrounded by …", "cafes • gym • market nearby" — chữ nearby ở cuối
    danh sách áp cho cả danh sách); "with or without X" và "(without bathtub) | … (with bathtub)" (tuỳ căn, không khẳng
    định); "security deposit" (cọc); "parking fee", "BBQ tables"… (đã có `_NOT_AMENITY_AFTER`); "hair dryer" không phải
    máy sấy quần áo; "rooftop (infinity) pool" là hồ bơi, không phải sân thượng; "spa" khi là loại hình kinh doanh
    ("phù hợp ở kết hợp văn phòng, spa").
  - **Tính:** "pool view"/"view hồ bơi"/"balcony with swimming pool view" → `pool`; "clean 1 a week", "dọn dẹp 1 lần/tuần",
    "dịch vụ dọn dẹp hàng tuần", "room cleaning twice a month" → `cleaning`; "giặt riêng" → `washing_machine`;
    "nhà xe", "sân để ô tô riêng" → `parking`; "good security" vẫn là `security` dù cùng tin có "security deposit".
  - **Bẫy chữ "không" trong từ "không gian":** "không gian đỗ xe", "không gian sân vườn", "không gian bếp" → CÓ.
- Không dùng id tin, không chép nguyên câu trong fixture vào code (luật chống làm giả). Mẫu phải là luật chung.

**A2. `parse_listing` điền và đánh dấu nguồn.** Trong `_parse_listing_uncached`, khi `auto_amenities(text)` khác rỗng:
`fields["amenities"] = codes` và `fields["amenities_auto"] = codes` (cùng thứ tự). Rỗng thì không đặt hai khoá
(không đặt `[]`). Văn bản đưa vào là văn bản `parse_listing` đang dùng (đã bỏ ghi chú cho người dịch, đường AI thì
`read_listing` đã đưa `evidence_text`).

**A3. Hai khoá nội bộ mới trong `parsed`:**
- `amenities_auto`: mã đang có trong `amenities` mà nguồn là máy đọc bài, môi giới chưa đụng tới.
- `amenities_rejected`: mã máy đã đọc mà môi giới gỡ đi.
Thêm vào `core/schema.ALLOWED_PARSED_FIELDS` (không thì DB bỏ như trường lạ). KHÔNG thêm vào
`EDITABLE_LISTING_FIELDS`, không vào bảng điểm, không gửi cho khách (trang `/s/`, bài đăng, bot khách thuê).

**A4. Điểm tính ngay.** `amenities` gồm cả mục tự điền nên `quality_score` cộng 0,5/mục ngay khi lưu; không đổi
`_field_score`. Uy tín đi theo độ đầy đủ như mọi trường.

**A5. Môi giới gỡ/thêm (một chốt: `db/listings.update_listing_field(..., "amenities", list)`, bot và web cùng gọi).**
- Mục bị gỡ mà đang ở `amenities_auto` → rời `amenities_auto`, vào `amenities_rejected`. Mất đúng 0,5 điểm, **không
  tăng bộ đếm phạt nào** (`false_refresh_reports` giữ nguyên), không ghi gì khác ngoài nhật ký sửa trường như cũ.
- Mục môi giới tự thêm → vào `amenities`, không vào `amenities_auto`. Thêm lại một mục đã gỡ → rời `amenities_rejected`.
- Mục tự điền mà môi giới giữ nguyên → vẫn là `amenities_auto` (chưa có nút "xác nhận"; xem mục 4, câu hỏi Q1).

**A6. Đọc lại bài cho tin đã có: `listing_rules.merge_auto_amenities(old_parsed, new_auto) -> dict`** trả
`{"amenities", "amenities_auto", "amenities_rejected"}`: giữ mục môi giới tự thêm, không thêm lại mục trong
`amenities_rejected`, thêm mục tự điền mới. Mọi đường ghi kết quả đọc lại bài vào tin đã có (cập nhật căn cũ khi
forward lại — DUPUPDATE, sửa mô tả rồi đọc lại…) phải đi qua hàm này. Người code tìm đủ các đường đó và liệt kê trong
báo cáo (bài kiểm chỉ chấm hàm, chưa chấm từng đường).

**A7. Môi giới thấy mục tự điền: `listing_rules.auto_amenities_notice(fields) -> str`.**
- `""` khi không có `amenities_auto`. Có thì một câu tiếng Việt: nêu nhãn vi của từng mục (`listing_codes.label`),
  nói rõ là em tự đọc từ bài, sai thì gỡ ở Sửa › Tiện ích. Không nhắc phạt.
- Bot: gửi câu này trong tin tóm tắt sau khi lưu (dán tay và forward). Web: thêm vào `notice_vi` của `parse_text_api`.
- Mini app (chi tiết/sửa tin): cạnh dòng Tiện ích ghi nhỏ "tự đọc từ bài" cho mục trong `amenities_auto`; theo
  CLAUDE.md repo (màu qua token, không hex). Phần giao diện này không có trong bài kiểm tự động, phải chụp 390px.

## 3. KHÔNG làm trong A
- Không đổi trọng số/trần điểm, không thêm luật trừ uy tín, không đổi câu cảnh báo khai khống (chờ Q1).
- Không đụng `parse_highlights` (việc B), ô view (`match_field("view")`), thú cưng, nội thất (có trường riêng).
- Không thêm mã tiện ích mới vào danh mục 18 mã; không AI; ngôn ngữ chỉ en + vi.
- Không đổi trường nào khác của `parse_listing` (chặn bằng băm, mục 5 R1).

## 4. Cần Khanh quyết (không tự chọn)
- **Q1. Luật uy tín cho tiện ích.** Hiện không có code trừ uy tín vì tiện ích; câu cảnh báo hứa "trừ điểm uy tín nếu khách
  báo sai". Nếu làm luật trừ: (a) chỉ áp cho mục môi giới tự thêm/đã xác nhận, hay cả mục tự đọc mà bài có ghi rõ
  (bài là lời của môi giới)? (b) có cần nút "Đúng" để chuyển mục tự đọc thành đã xác nhận không? Đề xuất: tách lỗi máy
  đọc (chữ có nhưng nghĩa khác, ví dụ "near gym") khỏi khai sai (bài ghi có hồ bơi mà không có); chỉ khai sai mới có thể
  bị trừ, sau báo cáo của khách và môi giới không gỡ trong N ngày. Cổng: bộ đếm phạt chỉ tăng ở một hàm có bài kiểm.
- **Q2. Định nghĩa còn mở** (đang để "chấp nhận cả hai" trong nhãn, không tính vào cổng): "sân phơi" có phải sân thượng
  không (bảng alias hiện xếp vào `rooftop_terrace`); "terrace"/"balcony/terrace"; "dọn khu vực chung hàng tuần" có phải
  dọn phòng không; "kitchenware/đồ bếp" có nghĩa là có bếp không; "khu dân cư an ninh" (nhãn và bài kiểm đang coi là
  KHÔNG phải an ninh tòa nhà — quyết ngược lại thì 3 tin trong cổng dương tính giả đổi).
- **Q3. Cỡ mẫu theo khuôn.** Thang máy/wifi/bãi xe/dọn phòng đủ 30 lượt nhưng chỉ 18–24 khuôn. Bài kiểm đòi ≥90% cả theo
  lượt lẫn theo khuôn. Giữ vậy, hay coi bốn mã này "chưa đủ mẫu" như 10 mã nhỏ?
- **Q4. Bộ giữ riêng nằm trong repo** (`parsea_holdout.json`, cần đủ tin để đo dương tính giả trên mọi tin có tự điền),
  nên người code đọc được. Chọn: chấp nhận (luật cấm đọc + cấm chép câu/id vào code), hay chuyển ra ngoài repo và chỉ
  điều phối chạy cổng A3/A4?

## 5. Bài kiểm chấp nhận (`tests/test_parsea_acceptance.py`)
Fixture (SĐT đã che, 0 dãy ≥9 chữ số trong mọi văn bản tin — R2 kiểm):
- `parsea_holdout.json`: 275 tin + nhãn tay (1 người gán). Opus soát lại 15/11 **chỉ các ô lệch với bảng alias**: 3 nhãn
  thêm (bài liệt kê "- pool", "living room and kitchen", "2 rooftop areas"), 16 ô "chấp nhận cả hai" (mục 4 Q2). Ô
  không lệch chưa ai kiểm lần hai → nhãn còn thiên về chỗ bảng alias đã chạm. Có trường `template` (nhóm khuôn).
- `parsea_traps.json`: 75 tin gây nhầm, 76 bẫy (phủ định 41, security deposit 18, gần 10, "không gian" 5, with or
  without 2); 1 tin trùng bộ giữ riêng. Trường `other_codes_auto_positive_unverified` không dùng để chấm.
- `parsea_cases.json`: 13 tin kho rộng (ngoài hai bộ trên) cho các quyết định 15/11.
- `parsea_frozen.json`: băm `parse_listing` (bỏ amenities*, available_from, availability_note) của 275 tin ở main cca25eef.

Ngưỡng (đặt trước khi có code): độ phủ ≥90% mỗi mã trong 8 mã, đo cả theo lượt và theo khuôn (mỗi khuôn nặng 1);
tin tự điền có mã sai ≤1% số tin có tự điền (≈2/211; chỉ chứng minh tỉ lệ thật thấp, không chứng minh 0); 0 lỗi trên
76 bẫy (75 tin: ghi trung thực là chỉ chứng minh tỉ lệ < ~4% ở độ tin 95%). 10 mã còn lại: không có cổng độ phủ
("chưa đủ mẫu"), nhưng mã sai của chúng VẪN tính vào cổng dương tính giả.

- A1 hợp đồng hàm; A2 `parse_listing` điền + đánh dấu, hai khoá vào ALLOWED, không vào EDITABLE.
- A3 độ phủ; A4 dương tính giả; A5 bẫy; A6 ca quyết định + "giặt riêng" + "nhà xe" trong bộ giữ riêng.
- A7 điểm ngay đúng 0,5/mục; gỡ một mục tự điền → rời auto, vào rejected, bộ đếm phạt không đổi; thêm tay không mang
  dấu auto; `merge_auto_amenities` giữ lựa chọn của môi giới.
- A8 câu báo nêu mục + ý "tự đọc" + ý "gỡ/sửa"; rỗng khi không có mục tự điền; bot dán tay + forward lưu đúng và gửi
  câu; web trả cùng mục và cùng câu trong `notice_vi`.
- R1 các trường khác của `parse_listing` không đổi trên 275 tin; R2 không SĐT; R3 trần 5 điểm.

## 6. Trạng thái bài kiểm lúc giao (15/11, cây main cca25eef)
22 test (90 kết quả kể cả subtest: 84 đỏ, 6 xanh). Xanh sẵn (chặn hồi quy, phải còn xanh): R1, R2, R3. Đỏ đúng lý do: thiếu
`listing_rules.auto_amenities` / `merge_auto_amenities` / `auto_amenities_notice`, `parse_listing` không điền tiện ích,
hai khoá chưa có trong `ALLOWED_PARSED_FIELDS`. Không lỗi import. Thử với bộ lọc tham chiếu (mục 1): còn đỏ ở dọn phòng,
bãi xe theo khuôn, 9/211 tự điền sai, 11 lỗi bẫy, 4 ca quyết định, 2 tin "giặt riêng".

## 7. Tệp dự kiến phải sửa
`db/listing_rules.py` (3 hàm mới), `listings/listing_codes.py` và/hoặc `db/rawdesc.py` (bộ chặn chung),
`data/listing_aliases.json` (alias mới), `intake/parser.py` (`_parse_listing_uncached`), `core/schema.py`
(`ALLOWED_PARSED_FIELDS`), `db/listings.py` (`update_listing_field` nhánh `amenities`), `intake/feat_intake.py` (gửi câu
báo; các đường đọc lại bài gọi `merge_auto_amenities`), `webapp/api_clients_deals.py` (`notice_vi`), mini app chi tiết/sửa
tin trong `webapp/static/v2/` (nhãn "tự đọc từ bài"), nơi dựng nội dung cho khách nếu đang chép nguyên `parsed`.
