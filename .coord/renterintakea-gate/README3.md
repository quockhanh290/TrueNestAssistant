# Bộ giữ riêng số 3 RENTERINTAKEA (05/12/2026)
Dựng mù (không mở demand_ai.py, softreq.py, renter/*, kết quả chấm, nhãn bộ 1 và 2; chỉ lấy cột src của hai bộ trước để loại trùng). Bộ 1 và 2 đã dùng chỉnh prompt nên bộ này là bộ chưa ai thấy.
- Nguồn: `D:\TrueNest\radar-backup-2026-11-28\sweep.db` (mở chỉ đọc), bảng `stories`, is_demand=1; loại mọi post_id đã là `src` trong holdout.jsonl và holdout2.jsonl; bỏ lặp 140 ký tự đầu (bỏ dấu); dài 40-450 ký tự; lọc bằng mẫu chữ có nhắc ý mềm (yên tĩnh, gần biển, ẩm mốc, ô tô, bếp riêng, tắm riêng, bàn làm việc, chợ/siêu thị/cà phê, công trình) cùng từ khoá thuê/tìm. Không dùng is_renter_request. Xáo seed=20261205, đọc tay chọn theo thứ tự xáo.
- 20 vi + 10 en: tin thật (SĐT/link thay X). 20 tin dịch tự nhiên (7 ru, 7 zh, 6 ko) từ tin vi/en KHÁC, `src` = post_id gốc, 50 src đôi một khác nhau, 0 trùng bộ 1/2. Không tự viết câu mới; tên riêng trong bản dịch thay X.
- Thứ tự dòng xáo seed=20261205; id h3-NN-<lang>.
- Luật nhãn như README.md/README2.md: không gán districts; studio = bedrooms [0] (property_type của câu studio để ambiguous); "căn hộ/apartment" = apartment; "nhà nguyên căn" = house; "furnished" trơn = ambiguous (chỉ đầy đủ/fully/full = full); "tài chính/budget X" đơn lẻ, "khoảng/tầm/approx", tháng đã qua không năm, khoảng thời hạn ("3-6 tháng", "at least 6"), ngày tương đối = ambiguous; "X đổ lại / up to / dưới / within" = chỉ max; tháng 1 không năm = 2027-01.
- softreq_keys (9 khoá do điều phối cấp 05/12): near_beach, quiet, no_construction, no_mold, near_amenities, private_kitchen, workspace, car, private_bath. Chỉ gán khi khách nói rõ muốn đúng điều đó; "bếp nhỏ", "bếp ... hoặc dùng chung", "bên biển/khu biển" (chỉ vị trí), "gần biển hoặc ...", "quiet" tả chính khách, chuyện kể về công trình ở căn khác = ambiguous.
## Phân bố nhãn
| trường | vi | en | ru | zh | ko | tổng |
|---|---|---|---|---|---|---|
| max_price_vnd | 11 | 7 | 4 | 2 | 4 | 28 |
| min_price_vnd | 7 | 4 | 0 | 1 | 1 | 13 |
| bedrooms | 12 | 5 | 0 | 6 | 3 | 26 |
| districts | 0 | 0 | 0 | 0 | 0 | 0 |
| move_in | 0 | 3 | 2 | 2 | 0 | 7 |
| lease_months | 2 | 2 | 2 | 2 | 2 | 10 |
| furnishing | 5 | 1 | 1 | 0 | 1 | 8 |
| pets | 7 | 1 | 1 | 4 | 1 | 14 |
| property_type | 14 | 5 | 3 | 3 | 4 | 29 |
| softreq_keys (dòng) | 10 | 10 | 4 | 5 | 4 | 33 |

pets: true 7, false 7. property_type: apartment 25, house 4 (giá trị `house` cho "nhà nguyên căn" là quy ước của người dựng, README không liệt kê tập giá trị).
softreq_keys: 47 nhãn trên 33 dòng, trong đó ru/zh/ko 17 nhãn. Theo khoá: near_beach 13, quiet 13, no_construction 7, workspace 5, private_kitchen 3, car 2, no_mold 2, near_amenities 1, private_bath 1.
Câu có ≥1 ý nhập nhằng: 39/50 dòng, 78 mục. Bộ này ít move_in/lease_months có nhãn (vi: move_in 0) vì tin thật hay ghi tháng 11 không năm hoặc thời hạn khoảng.
