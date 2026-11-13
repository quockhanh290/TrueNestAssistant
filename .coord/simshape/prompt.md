Đọc D:\TrueNest\codex_rules.md trước và tuân thủ. Cây làm việc: D:\TrueNest\TrueNestSIM (tách từ main 2b8a6c3). Không commit.

Lượt SIMSHAPE — chỉ sửa bộ giả lập, KHÔNG sửa code sản phẩm (bot.py, feat_*.py, utils.py...).
Test chấp nhận (không được sửa): tests/acceptance/simshape/test_simshape.py — hiện 6 đỏ, 10 xanh; phải 16/16 xanh.

Việc:
1. scripts/e2e/fake_telegram.py: BotLayer.photo (~dòng 134-143) cho phép nhiều kích cỡ ảnh (mặc định ≥ 4 như Telegram thật). Bỏ việc ép MEDIA_GROUP_WINDOW = 0.05 (dòng 187-188) và phần khôi phục tương ứng: sim dùng utils.MEDIA_GROUP_WINDOW thật (2 giây), đồng hồ sim đã tua được (SIMCLOCK).
2. scripts/e2e/scenario_support.py send_forward_album: caption chỉ ở ảnh đầu, ảnh cách nhau 0,3 giây bằng sim.bot.advance(0.3), mỗi ảnh ≥ 4 kích cỡ.
3. scripts/e2e/scenarios/q.py: _user_album gap mặc định 0.01 → 0.3, sửa docstring nói sim ép 0,05 giây. Thêm ít nhất một kịch bản dùng send_forward_album với origin user và một với origin chat (album 8 ảnh có caption ảnh đầu → 1 căn 8 ảnh).
4. Q36, Q37, Q38 và toàn bộ kịch bản sim phải còn xanh với cửa sổ 2 giây. Nếu kịch bản nào đỏ vì trước đây dựa vào cửa sổ 0,05 giây, sửa kịch bản (tua đồng hồ đủ), không sửa sản phẩm; ghi lại từng kịch bản đã sửa và lý do.

Trước khi nộp (R26): chạy
- python -m pytest tests/acceptance/simshape -q
- python -m pytest tests/acceptance/fwdfix tests/acceptance/intake2 tests/acceptance/intake2gap -q
- bộ sim đầy đủ (xem scripts/e2e/runner.py; trước đây 153/153)
và ghi số đạt/đỏ của từng lệnh vào cuối báo cáo. Báo cáo ngắn tiếng Việt: tệp đã sửa, kịch bản đã chỉnh, số đo.
