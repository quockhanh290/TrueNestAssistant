# Đề bài Codex — OPSACT lượt 2, vòng sửa 2

Báo cáo tiếng Việt, ≤ 25 dòng. Mọi ràng buộc của `.coord/opsact/codex-r2.md` còn nguyên. Code đang chưa commit trong
cây này: sửa tiếp trên đó, chỉ đúng 4 mục dưới. Đọc đặc tả 2.2-6, 2.5 và `tests/acceptance/opsact/test_opsact_r2_display.py`.

1. Mất nhãn môi trường khi bấm: lệnh `act` của `tgkit/ops_report.py` in `text` đã qua `admin_notify._label`.
   `ops_act.act` vẫn trả chữ trần.
2. Dòng `acting` được `scan` gỡ: đặt luôn `notified_at` và `tried_at` về NULL để còn đúng thì gửi lại kèm nút;
   hết đúng thì `stale`, không gửi. Nhánh gỡ trong `act` giữ nguyên.
3. `on_act_callback`: `ok=false` → `q.answer(<câu theo kind ở đặc tả 2.5>, show_alert=True)`; `ok=true` → `q.answer()`.
   Chỉ nuốt BadRequest "message is not modified" khi sửa tin; lỗi Telegram khác không nuốt.
4. README mục truenest-ops-act: dòng bản thử cũng phải ghi chạy `install.sh` (chép unit + daemon-reload) và
   `systemctl restart truenest-ops` sau deploy.

Trước khi báo xong: `python -m pytest tests/acceptance/opsact/test_opsact_r2_display.py -q` và
`git diff --check`. Sandbox chặn `C:\tmp` thì nói rõ, không báo là đạt; người giao việc chạy cổng đầy đủ.
