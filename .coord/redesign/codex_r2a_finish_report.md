Báo cáo R2a finish

- File tôi thay đổi: không có. Không commit; không chạm `db/__init__.py` hay DB live ngoài một lần đọc backup.
- `tests/acceptance/redesign/test_redesign_r1.py` đã dirty từ trước; tôi không sửa acceptance test.
- Mục 1: rà §0–§3, không thấy lệch thực sự. API gọi module spy-able; count dùng chung `header_matches`; followups giữ hành vi main; market dùng shared insight/badge.
- R24: domain nằm trong `db/matching.py`, `db/today.py`, `market.py`; `webapp/api.py` chỉ gọi/shaping; JS chỉ render.
- R25: không phát hiện dòng main bị bỏ không cần thiết. Không có công thức count thứ hai.
- R4: không có dòng product do tôi sửa, nên không có fix/test tương ứng.

R26, 81 file ngoài redesign:

- 1.099 passed; 2 failed; 66 errors; 9 xfailed; 149 subtests passed; 9 file không có test; 1 timeout.
- Lệnh chung từng file: `python -m pytest <file> -q --no-header -p no:cacheprovider`, mỗi process có `BOT_DB_PATH` tạm riêng, timeout 300 giây.

| Test đỏ | Nhánh | c117020 | Kết luận |
|---|---:|---:|---|
| `hoian_gate_r2` | 1F | 1F | Có sẵn; Node `EPERM` |
| `multi_gate_r7` | 6E | 6E | Có sẵn; Node `EPERM` |
| `multicity1` | timeout | timeout | Có sẵn |
| `test_err1_clean_sites` | 60E | 60E | Có sẵn; Node `EPERM` |
| `test_money_premium` | 1F/27P | 28P | Test key-set cũ; §1 bắt buộc thêm `match_count`, không sửa test |
| Corpus collection | 12E | 12E | Có sẵn; cả 11 lỗi được hỏi đều tái hiện, cộng `intake_r7_extra` |

Latency, broker `-900000001`, 2 open clients:

| Endpoint | Trước p50/p95 | Sau p50/p95 | Listing |
|---|---:|---:|---:|
| `get_today` | 69,2/70,5 ms | 84,2/90,4 ms | 0 |
| `get_listing` | N/A | N/A | 0 mẫu |

- P50 today tăng 15,0 ms; p95 sau 90,4 ms: đạt ngưỡng. Không cần `client_match_counts`.
- Broker nhiều open client nhất không có listing; script draft in today rồi lỗi `StatisticsError` khi median danh sách rỗng.
- Pregate: timeout sau 1.201,2 giây, không xuất output trước timeout.
- Acceptance redesign cuối: 45 passed, 1 timing failure; chạy lại riêng test đỏ: `1 passed in 4.65s`.
- Test đỏ là loading skeleton chạy trước khi `/api/profile` hoàn tất; không liên quan diff R2a và tái chạy xanh.