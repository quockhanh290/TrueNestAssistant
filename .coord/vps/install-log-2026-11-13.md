# Nhật ký cài bộ deploy lên VPS — 13/11/2026 22:38 giờ máy chủ

Khanh đồng ý bằng popup. Chạy `deploy/vps/install.sh` (bản chép ở /opt/truenest/scratch/kit-13-11).

Đã ghi: 11 unit/slice/timer vào /etc/systemd/system (truenest*), /opt/truenest/bin/{deploy.sh,opsctl,backup_r2.sh,restore_r2.sh,r2_tool.py,r2_lib.sh}, /etc/truenest/{registry.toml,env.example,r2.env.example}, /etc/sudoers.d/truenest-ops (visudo parsed OK), thư mục ops/logs, photos, backups cho prod/staging.
Không enable, không start. Chưa có prod.env/staging.env, chưa có token.

Kiểm sau cài: `systemd-analyze verify` không lỗi truenest (chỉ cảnh báo cũ của hệ thống về xfs_scrub); danh sách unit radar-* trước/sau giống hệt; load 0,68 → 0,71.

Hoàn tác: xoá các tệp trên rồi `systemctl daemon-reload`; `rm /etc/sudoers.d/truenest-ops`.
Còn lại: tạo env từ env.example (cần token), clone mã nguồn, deploy.sh main staging, Caddy (cần tên miền).
