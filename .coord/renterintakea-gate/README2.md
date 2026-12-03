# Bộ giữ riêng số 2 RENTERINTAKEA (04/12/2026)
Dựng mù (không mở demand_ai.py, kết quả, nhãn bộ 1), vì bộ 1 đã dùng để chỉnh prompt.
- Nguồn: sweep.db, stories, is_demand=1; loại mọi post_id trong holdout.jsonl; bỏ lặp 140 ký tự đầu; is_renter_request; 40-450 ký tự; điểm mẫu chữ >=2; xáo seed=20261204; đọc tay chọn.
- 20 vi + 10 en là tin thật (SĐT/link/tên thay X); 20 tin dịch tự nhiên (7 ru, 7 zh, 6 ko) từ tin vi/en khác (cột src = post_id gốc, không trùng nhau).
- Luật nhãn như README.md, khác: không gán districts; studio = bedrooms [0] (property_type của câu studio để ambiguous); "căn hộ/apartment" = apartment; "一居室" chỉ số phòng; "furnished" trơn = ambiguous (chỉ fully/đầy đủ = full); "tài chính X" đơn lẻ, "khoảng/tầm/around", USD, tháng đã qua không năm, khoảng thời hạn = ambiguous.
## Phân bố nhãn
| trường | vi | en | ru | zh | ko | tổng |
|---|---|---|---|---|---|---|
| max_price_vnd | 5 | 5 | 5 | 4 | 4 | 23 |
| min_price_vnd | 4 | 3 | 3 | 1 | 3 | 14 |
| bedrooms | 11 | 5 | 6 | 3 | 4 | 29 |
| move_in | 4 | 2 | 2 | 5 | 0 | 13 |
| lease_months | 6 | 4 | 4 | 4 | 3 | 21 |
| furnishing | 7 | 2 | 4 | 0 | 1 | 14 |
| pets | 5 | 4 | 0 | 0 | 4 | 13 |
| property_type | 13 | 4 | 6 | 6 | 5 | 34 |
| softreq_keys | 8 | 8 | 4 | 3 | 1 | 24 |

pets: true 7, false 6.
