# Bộ câu giữ riêng RENTERINTAKEA (03/12/2026)

Mục đích: chấm AI đọc yêu cầu thuê nhà của khách, độc lập với chỗ chỉnh prompt. Người dựng không mở
ai/demand_ai.py, prompt, hay tests/acceptance/renterintakea.

## Nguồn
- Tin khách thật: bản chép `D:\TrueNest\radar-backup-2026-11-28\sweep.db`, bảng `stories`, `is_demand=1`
  (2.866 dòng), bỏ tin lặp (140 ký tự đầu sau bỏ dấu), lọc bằng `is_renter_request`, dài 40-700 ký tự.
  `.coord/reqfields-2026-11-29/fields.md` chỉ là bản tóm tắt; dữ liệu gốc nằm ở sweep.db.
- Chọn ngẫu nhiên seed=20261203 trong tin có điểm ≥2 (đếm bằng mẫu chữ: thời hạn, ngày vào, nội thất,
  thú cưng, tiện ích/ý mềm), dài ≤450 ký tự; rồi đọc tay và giữ tin thật sự nhắc ≥2 ý.
- 20 vi + 10 en: tin gốc, SĐT/link/@ thay bằng X. (Bộ "vi" của mẫu lẫn tin tiếng Anh có dấu địa danh;
  đã xếp lại theo ngôn ngữ thật của tin.)
- 20 tin dịch (7 ru, 7 zh, 6 ko): do Claude dịch tự nhiên từ 20 tin vi/en khác, không trùng 30 tin trên.
  Trường `src` = post_id gốc (kiểm không trùng giữa các dòng).

## Định dạng
`{"id","lang","text","expect":{...},"ambiguous":[...],"src"}`. `expect` chỉ ghi trường câu nói rõ.
`ambiguous` = trường/ý câu có nhắc nhưng nhập nhằng, KHÔNG ghi vào expect: người chấm không phạt AI
dù AI trả giá trị nào (hoặc để trống) cho trường đó.
Khoá expect: max_price_vnd, min_price_vnd, bedrooms (studio=0), districts, move_in (YYYY-MM-DD / YYYY-MM),
lease_months, furnishing (full|basic|empty), pets (true/false), property_type, softreq_keys.
Luật nhãn: năm 2026 nếu không nói; tháng đã qua → 2027 (tháng 1 → 2027-01); năm ghi rõ giữ nguyên;
"1 năm"=12; khoảng giá "a-b" → min=a, max=b; "tối đa/dưới/up to" → chỉ max.
Quyết định thêm: tin không ghi `softreq_keys` nghĩa là không có ý mềm nằm trong 9 khoá.

## Phân bố nhãn (dòng có nhãn, vi / en / ru / zh / ko)
| trường | vi | en | ru | zh | ko | tổng |
|---|---|---|---|---|---|---|
| max_price_vnd | 14 | 7 | 4 | 2 | 2 | 29 |
| min_price_vnd | 6 | 1 | 1 | 1 | 0 | 9 |
| bedrooms | 11 | 5 | 3 | 3 | 2 | 24 |
| districts | 4 | 0 | 0 | 0 | 0 | 4 |
| move_in | 8 | 2 | 3 | 2 | 3 | 18 |
| lease_months | 11 | 6 | 2 | 3 | 2 | 24 |
| furnishing | 5 | 4 | 0 | 1 | 1 | 11 |
| pets (true 6 / false 2) | 4 | 4 | 0 | 0 | 0 | 8 |
| property_type | 12 | 3 | 3 | 2 | 4 | 24 |
| softreq_keys | 14 | 6 | 4 | 4 | 3 | 31 |

Trường `districts` chỉ 4 dòng (khách ít nêu tên quận; hay nêu phường/khu như Mỹ An, Hòa Xuân, không suy ra quận).
Trường `pets` chỉ 8 dòng, tất cả vi/en: tin thật hiếm nhắc thú cưng; không dịch thêm vì dịch phải giữ nội dung gốc.

## Câu nhập nhằng (39/50 dòng có ≥1 ý nhập nhằng, 66 mục) — lý do chính
- Ngày vào là tháng 11 mà không ghi năm (tin đăng cuối 11/2026, "tháng đã qua → 2027" sẽ sai nghĩa): không gắn nhãn move_in (en3, en23, ru01, ko05, ko06...).
- Ngày tương đối ("hôm nay", "thứ 3 tuần sau", "trong vài tuần"): không nhãn.
- Thời hạn dạng khoảng hay không nguyên ("6 tháng 1 năm đều được", "3-6 tháng", "2,5 tháng", "lâu dài", ngày-đến-ngày): không nhãn.
- Giá "tầm/khoảng/around/approximately", giá USD, khoảng "10-11M" sau "up to": không nhãn giá (hoặc ghi vào ambiguous).
- Loại nhà "căn hộ hoặc nhà nguyên căn", "studio hoặc căn hộ 1 phòng", "nhà/biệt thự": không nhãn property_type.
- Phòng ngủ "2 ngủ 1 khách", "two-room" (kiểu Nga = 1 phòng ngủ?): không nhãn.
- "Có bếp" / "bếp ngăn với phòng" / "Kitchen for cooking": nghi là private_kitchen nhưng chưa chắc là bếp riêng: chỉ gắn private_kitchen khi nói "bếp riêng" hoặc "kitchen riêng/không phải studio" (vi30, vi34, ko4).
- Địa danh cấp phường/khu (Mỹ An, An Thượng, Hòa Xuân, Nam Việt Á, An Hải-Bắc Mỹ Phú): không suy quận. "NHS" (vi28) gắn Ngũ Hành Sơn; có ghi chú.
- "near_beach" chỉ gắn khi nói gần biển/bãi biển rõ; "bên phía biển Mỹ Khê" (vi29), "park or the beach" (en8) để ambiguous.
- Hai tin gốc y hệt nhau (vi34/vi39 ở mẫu) chỉ dùng một.
