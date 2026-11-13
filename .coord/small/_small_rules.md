# Việc nhỏ 26/10 — luật chung cho mọi lượt SMALL-*

Đọc trước: D:\TrueNest\codex_rules.md (R1–R26) và CLAUDE.md của repo (luật giao diện A/B).
Cây của anh = main c9143cc + bộ mô phỏng `scripts/e2e/`, `docs/e2e-checks/` (CHƯA track — không sửa,
không commit, không thêm vào git). Mỗi lượt có DANH SÁCH TỆP ĐƯỢC SỬA; cần tệp ngoài danh sách thì DỪNG
và ghi vào báo cáo, không tự sửa (các lượt khác đang sửa song song).

## Phép kiểm chấp nhận
- Mỗi việc có mã sim (O4, X3…) thì ca đó phải ĐẠT:
  `set E2E_RUN_DIR=<gốc cây>\_e2e_run` rồi `python -m scripts.e2e.runner --scenario <mã>`.
  Đặt `PYTHONUTF8=1` và `PYTHONIOENCODING=utf-8` khi chạy pytest/sim (thiếu là lỗi charmap giả).
- Quyết định của chủ dự án (trong đề bài) ĐÈ lên phép kiểm sim. Nếu phép kiểm sim đòi khác quyết định
  (vd đòi nguyên câu khác), làm theo quyết định và ghi rõ trong báo cáo: mã, phép kiểm đòi gì, quyết định
  nói gì. KHÔNG sửa scripts/e2e.
- Việc không có mã sim: tự viết bài kiểm trong `tests/test_small_<lượt>.py` kiểm Ý (G10: không so
  nguyên câu, không ngày cứng, không ghim số tin trừ khi đó là luật). Mỗi bài phải chứng minh đỏ được:
  ghi một đột biến tạm vào code sản phẩm → bài đỏ → hoàn nguyên.
- Bot = mini app (luật parity): hành vi có ở cả hai thì luật nằm trong hàm dùng chung.
- Câu chữ gửi môi giới đi qua hàm xưng hô chung (`get_pronoun`); chưa chọn = "bạn".

## Trước khi nộp (R26)
- Chạy mọi tệp test có nhắc tới tệp/hàm đã sửa (grep tên module trong tests/). Tất cả phải xanh,
  hoặc đỏ vì hành vi mới có chủ đích → sửa theo G2 và liệt kê trong báo cáo (tệp:dòng, cũ đòi gì, mới đòi gì).
- `python scripts/dev/pregate.py --base c9143cc` không FAIL.
- `git diff --stat` chỉ chứa tệp trong danh sách + tệp test mới; không tệp nào chỉ đổi kiểu xuống dòng.
- Không chạy bộ đầy đủ, không commit, không đụng broker_bot.db, cổng 8765, cloudflared, mạng.

## Báo cáo `_small_<lượt>.md` ở gốc cây (≤ 40 dòng tiếng Việt)
Từng việc: đã làm gì (file:line), mã sim trước/sau, bài test mới + đột biến, G2 nếu có, chỗ chưa làm được.
Hết hạn mức Codex thì DỪNG và ghi rõ.
