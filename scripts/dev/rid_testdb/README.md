# Bộ công cụ DB thử nghiệm RID50

Bộ công cụ này tạo DB hoàn toàn tách biệt để thử tải CONCUR và thử trên thiết bị.
Nguồn `D:/RentInDanang/rental-leads/rental.db` luôn được mở bằng SQLite URI
`mode=ro`. DB đầu ra chỉ được phép nằm dưới `C:/tmp/rid_testdb/`; không dùng
`broker_bot.db` và không ghi gì vào `TrueNestAssistant`.

## Cách chạy

```powershell
$env:PYTHONUTF8='1'
python scripts/dev/rid_testdb/build.py --dry-run --limit 60 --seed 50 --out C:/tmp/rid_testdb/rid_dry60.db
python scripts/dev/rid_testdb/build.py --limit 300 --seed 50
python scripts/dev/rid_testdb/answer_key.py
python scripts/dev/rid_testdb/score.py C:/tmp/rid_testdb/rid50_key.jsonl C:/tmp/rid_testdb/rid_test.db
```

`build.py` always adds every post from `cases.jsonl` first, then fills to
`--limit` with non-duplicate random posts. `--limit` must be at least the case count.

`build.py` dùng lại cách lấy mẫu/lọc/ghi của `scripts/dev/seed_test_db.py`, tạo
schema bằng migration của bot và lưu tất cả listing cho broker thử duy nhất
`900000001`. `--dry-run` vẫn tạo DB nhưng ép `LISTING_AI=0`; lần thường ép
`LISTING_AI=1` và dùng parser khi AI lỗi. Giới hạn mặc định là 300, tối đa 400.
Tool dừng nếu tỷ lệ lỗi AI vượt 10% hoặc ước tính chi phí vượt 5 USD.

`answer_key.py` sao chép `cases.jsonl` vào thư mục scratch và tạo key độc lập từ
các cột có cấu trúc của RID. Ward không có nguồn có cấu trúc nên luôn là `null`
với source `none`; không dùng parser hay AI của bot để tạo đáp án.

`score.py` chỉ đọc DB cần chấm, ghép case bằng SHA-256 của nguyên văn bài đăng,
và không tính các trường có đáp án key là `null`. District và street
được so khớp sau khi bỏ dấu, chuẩn hoá chữ hoa/thường và bỏ tiền tố địa chỉ;
street được chấp nhận khi tên đã lưu là cụm từ nguyên vẹn trong key. Kết quả
cũng cảnh báo key street dài trên 6 từ và in tối đa 5 mẫu bài đăng có
`phone_present=True` nhưng parser không lưu số điện thoại.
