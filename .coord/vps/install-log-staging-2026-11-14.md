# Nhật ký dựng bản thử (staging) trên VPS — 14/11/2026 (giờ VN)

## Đã làm
- `/etc/truenest/staging.env` (root:truenest 640) ghép từ `env.example`, ENVNAME=staging. Token 2 bot thử, khoá Anthropic + workspace, khoá + secret Google Maps, ADMIN_TELEGRAM_ID, UNLIMITED_TELEGRAM_IDS chép thẳng từ tệp trên Windows bằng scp, so SHA256 hai bên (8/8 khớp), không in ra. `WEBAPP_DEV=0`, `R2_PHOTOS_ENABLED=0`, `REPLY_AI=1`. Cổng: web 18081, khoá bot 47841, khoá renter 47842. DB `/var/lib/truenest/staging/broker_bot.db`, log `/var/lib/truenest/staging/logs/`.
- `/opt/truenest/bin/cloudflared` 2026.11.0 (SHA256 khớp release, root:truenest 755).
- Tunnel TẠM: unit `truenest-tunnel-staging` (systemd-run, user truenest, `Restart=no`), URL `https://wet-gone-opportunities-vocational.trycloudflare.com` → 127.0.0.1:18081, đặt vào `WEBAPP_URL`.
- Mã nguồn: `/opt/truenest/app` lấy từ bundle nhánh `claude/youthful-villani-88a3ef` (bố cục PHẲNG, chưa gộp main, chưa có bản package).
- `deploy.sh 9ea96745d48f staging` lúc 23:09: migrate DB mới (286 trigger), symlink `current/staging`, health OK. Enable 3 unit `truenest-{web,bot,renter}@staging`.

## Kiểm sau 20 giây
- 4 unit active (web, bot, renter, tunnel). `/api/health` 200 cả local lẫn qua tunnel.
- bot.log, renter_bot.log: "Application started", 0 dòng error/traceback. webapp.log 0 lỗi.
- RAM: web 38 MB, bot 54 MB, renter 44 MB. Máy còn ~3,1 GB available.

## 23:32 — deploy lại bằng main mới nhất
- Khanh thử lần 1: bot môi giới ổn, bot khách chậm/giật/UI xấu. Đo: máy chủ 2–17 ms/yêu cầu; tunnel quick qua Cloudflare HKG thêm 0,17–0,97 s/yêu cầu; mỗi màn tải lại trang + 2–3 lời gọi API nối tiếp; lần đầu ~40 tệp, 900 KB không nén, không header cache; phông về trễ 1,5–3,5 s (đổi phông giữa chừng → giật). Bot khách không ghi log xử lý tin nên chưa đo được độ trễ trả lời; VPS → api.telegram.org ~0,65–0,7 s/lần gọi.
- Phát hiện bản thử lần 1 THIẾU 28 commit của main (SEC8, B3, TTL5, K22FIX, TRANSCHECK...). Khanh quyết (popup): gom main → gộp package → mới sửa; dọn rác theo cách soát rồi duyệt.
- Gộp main vào nhánh VPS (349d0849, không xung đột), main fast-forward lên 349d0849. Phần code khác main cũ chỉ `graceful_stop.py` (BOT_STOP_FILE, không đổi hành vi Windows khi không đặt biến) + requirements (Pillow, tzdata); test_graceful_stop_path 4/4. Bot Windows không cần khởi động lại.
- Deploy 349d0849 lên staging: migrate 296 trigger (sao lưu trước migrate trong backups/), health OK, 0 lỗi log.

## 15/11 00:50 — gộp SEC9B, deploy lại
- Khanh quyết (popup): gộp sec9b + cập nhật mốc; geoseg gộp nhưng đối chiếu 383 thay đổi mốc trước (Sonnet đang làm).
- sec9b gộp main, mốc readfix3 bỏ 5 tin "Duplex … cho thuê" (691, 977, 1746, 3413, 7256 — đều là tin cho thuê thật, 4–5,5tr/tháng); readfix3 82/82. main ff → 4f31cdef, push.
- Deploy 4f31cdef lên staging: 4 unit active, health 200, 0 lỗi log.

## 15/11 — gộp GEOSEG, deploy 228dfdc6
- Sonnet đối chiếu 369 thay đổi mốc (seed 20261112): phần lớn đúng theo OSM + số đếm Nhà Tốt; 2 lỗi thật (toà nhà rõ bị cầu/đường nhiều quận ghi đè; khoá hẻm một quận không được tra).
- Khanh quyết: sửa 2 lỗi trước; ngưỡng tự gán = ≥90% tin, hoặc 85–90% khi quận đó cũng nhiều điểm OSM nhất (chỉ Trần Hưng Đạo đổi → Sơn Trà); chấp nhận ~99 ca OSM mỏng và hẻm K18 Lý Thường Kiệt, B1 Hồng Phước; cập nhật mốc 13 ca test cũ.
- Commit 00856bcb, b9deba7c, 228dfdc6. Bảng thay đổi cuối 383 ca (.coord/geoseg/golden-diff-final-2026-11-15.md); số học 383 + 26 − 6 = 403, rồi −20 (Trần Hưng Đạo về như main) = 383. 11 tệp test liên quan xanh.
- main ff → 228dfdc6, push; deploy staging: health 200, 0 lỗi log.
- Dọn: xoá worktree SEC9B, GEOSEG2, agent-a3f518 và 4 nhánh tạm (_secm7 đã có bản sao trong backups/git-cleanup-2026-11-14).
- Còn mở (chưa quyết): phía khách không lấy quận từ tên đường trơn (có sẵn từ trước, vd Ông Ích Khiêm: bot ra Hải Châu, khách None); "gần cầu Trần Thị Lý" không kèm toà nhà: bot Ngũ Hành Sơn, khách None.

## 15/11 — gộp bản package, deploy b4a40c8a
- Bộ đầy đủ 950 tệp trên VPS (3 song song): package 910 xanh / 25 đỏ / 15 không ra tổng kết. Chạy lại 40 tệp không xanh trên main 228dfdc6: 22 đỏ cùng số ca, 11 không ra kết quả cả hai (cây chép không có .git, dữ liệu ổ D:), 6 tệp UI chỉ đỏ ở package.
- Chạy riêng từng tệp: 5/6 tệp UI xanh (chập chờn do tải); multi_ui đỏ đúng ca test_dead_page_notice_visible cả main lẫn package; multi_parity đỏ 1–3 ngôn ngữ ngẫu nhiên cả hai bên (nút "Sao chép nội dung" bị vẽ lại khi Playwright bấm); renterui2_guards đỏ cùng 3 ca cả hai. Đỏ do sắp xếp = 0.
- main ff 228dfdc6 → 3551fe14 (package), rồi b4a40c8a: deploy.sh kiểm import theo tên package (core.config, media.photos, ai.ai_budget, renter.feat_renter). Lần deploy đầu dừng ở bước kiểm import, staging không bị đụng. /opt/truenest/bin/deploy.sh cài lại từ repo (root:truenest 755, SHA256 khớp).
- Deploy b4a40c8a staging: 4 unit active, health 200, 0 lỗi log. Bot Windows: pull main + start-all, 3 tiến trình, health 200, migrate 312 trigger.
- Dọn: xoá worktree a5cfac, a7f879, ae0921 (reorg-sys-fix, nội dung đã có trong main), ae62 (reorg-pkg-main) và nhánh; 6 script analyze*.py chưa track sao lưu ở backups/git-cleanup-2026-11-15/reorg-analyze; xoá scratch VPS 473 MB, nhánh pkg-vps; kết quả test giữ ở /root/res_*.txt, /root/rerun*.txt.
- Đỏ có từ trước (chưa sửa, không do package): bf2 trần 300, chatfix 2 tin, descsrc, intake2, multicity1/2, offerdedup, photofix2, pronoun (db/descsrc.py), renterui1/3/4, sec1, swipefix2, backend_hardening, listing_edit_all_form_fields, redfix2, write_core; multi_ui ca hết hạn trang; multi_parity chập chờn.

## 15/11 14:00 — soát và dọn VPS
- Tệp cài khớp repo (sha256): 11 unit/slice/timer trong /etc/systemd/system, 6 script /opt/truenest/bin, /etc/truenest/registry.toml. staging.env 640 root:truenest, WEBAPP_DEV=0, R2_PHOTOS_ENABLED=0. 4 unit active, health 200.
- Khanh duyệt xoá ~7,7 GB rác test 13–15/11: /var/lib/truenest/scratch (3,5 GB), /opt/truenest/scratch trừ README.txt (1,2 GB, gồm 3 bundle cũ), 3.306 thư mục tạm của user truenest trong /tmp (3,0 GB), kết quả test ở /root (đã chép về Windows backups/vps-test-results-2026-11-15/). Đĩa 17 GB → 13 GB đã dùng.
- Giữ: 5 release gần nhất (deploy.sh tự giữ), /root/backup-staging, gap-scanner, workspace (của Radar, không đụng).
- LƯU Ý lần chạy bộ test sau trên VPS: nhiều test tạo thư mục trong /tmp dù đặt TMPDIR → script chạy test phải tự xoá `find /tmp -maxdepth 1 -user truenest -newer <mốc bắt đầu>` khi xong.

- 15/11 13:58: cài chống rác phình: `/usr/local/sbin/truenest-disk-guard` (root:root 755) + `truenest-disk-guard.timer` (enable, 04:15 giờ VN). Thử: tạo /tmp 2 ngày + scratch 5 ngày → xoá đúng 2 mục, giữ thư mục mới. Báo cáo: tổng TrueNest 1.043 MB, đĩa trống 65 GB, trong ngưỡng.

## 15/11 14:36 — chép sẵn khoá bản thật từ Windows (Khanh duyệt), CHƯA bật
- Tạo `/etc/truenest/prod.env` (root:truenest 640) từ env.example, khoá lấy từ bản Windows: token bot môi giới (`.env`),
  token bot khách (`renter_token.txt`), Anthropic key + workspace, Google Maps key + chữ ký, R2_ACCOUNT_ID (`r2_account.txt`);
  `/etc/truenest/cloudflare_token` (640) từ `~/.config/truenest/cloudflare_token` (R2 ảnh). ADMIN/UNLIMITED như staging.
  Chép qua tệp tạm (scp, shred cả hai bên), đối chiếu sha256 từng khoá: 8/8 khớp.
- Bẫy đã gặp: `IFS='=' read k v` cắt dấu `=` cuối giá trị (chữ ký Maps base64) → lệch hash; sửa bằng `cut -d= -f2-`.
- Unit prod vẫn disabled/inactive. KHÔNG bật khi bot Windows còn chạy: cùng token = hai máy giành tin (Telegram chỉ giao một nơi).
- Còn thiếu cho prod: tên miền + Caddy (`WEBAPP_URL` đang trống), khoá S3 riêng cho sao lưu (`r2.env`, khác token ảnh) + `backup.key`, giờ chuyển.

## 15/11 15:42 — sửa M10 (review bảo mật), Khanh duyệt
- `/usr/local/sbin/truenest-disk-guard` cài lại (root:root 755, sha256 3d93ec65f333 khớp repo): báo cáo ghi `/var/log/truenest-disk-report.txt` (root:root 644) thay vì `/var/lib/truenest/ops` (thư mục truenest sở hữu, nguy cơ symlink). Xoá tệp báo cáo cũ. Chạy thử: 1.043 MB, đĩa trống 65 GB, trong ngưỡng.

## 15/11 17:40 — SECFIX15 lên staging (95bd77bb, 0619bfb6), cài lại 3 unit (Khanh duyệt)
- `truenest-{web,bot,renter}@.service` cài lại từ repo (root:root 644, sha256 11d9375afacc / c2acddac3a4a / 6d7169099245 khớp): thêm `TRUENEST_ENV=%i`; daemon-reload, restart staging; cả 3 tiến trình có `TRUENEST_ENV=staging`, health 200.
- Máy chủ coi là VPS khi đường thật bắt đầu `/opt/truenest/` (trừ scratch) → WEBAPP_DEV=1 bị bỏ qua; `deploy.sh` từ chối env bật WEBAPP_DEV. Lỗi bắt được lúc kiểm: bản đầu chỉ nhận `/opt/truenest/app/` trong khi realpath là `/opt/truenest/releases/<hash>`.
- Trước bản thật: so dải IP Cloudflare trong Caddyfile với cloudflare.com/ips, chạy `caddy validate`; lệnh cấm vĩnh viễn cũ trong DB phải gỡ tay (chưa có lệnh admin).

## Lưu ý
- Tunnel quick không tự sống lại; URL đổi mỗi lần chạy lại → phải sửa `WEBAPP_URL` rồi restart bot. Thay bằng Caddy + tên miền khi Khanh có tên miền.
- Chưa thử trên Telegram máy thật.
- Bot Windows vẫn chạy song song (token khác, không đụng nhau).
