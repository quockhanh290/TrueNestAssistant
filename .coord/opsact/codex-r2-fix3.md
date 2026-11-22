# Đề bài Codex — OPSACT lượt 2, vòng sửa 3 (một việc)

Chỉ sửa `account/ops_signals_money.py`. Hai câu đọc bảng `brokers` (`premium_due`, `fee_overdue`) thiếu
`user_id > 0` nên quét cả chủ ảo của bot khách (`db/renter.py:REAL_BROKER_SQL`). Thêm điều kiện đó ngay trong chuỗi SQL.
Không sửa tệp khác, không sửa test, không commit.

Kiểm: `python -m pytest tests/test_renter_db.py -q -k broker_read`. Báo cáo tiếng Việt ≤ 10 dòng.
