# Bàn giao: gộp bản package — 15/11/2026

## Trạng thái
- main = 228dfdc6 trên GitHub (đã có nhánh VPS, SEC9B, GEOSEG). Staging VPS chạy 228dfdc6, health OK.
- Thứ tự Khanh chốt: gom main (XONG) → gộp package → sửa bot khách.
- Cách làm Khanh chốt: sửa ở Windows trên nhánh/worktree riêng → push GitHub → VPS lấy bản đó (hiện bằng git bundle qua scp vào /opt/truenest/app, nhánh main-vps; chưa có deploy key) → `sudo -u truenest /opt/truenest/bin/deploy.sh <hash8> staging` → Khanh thử → xoá nhánh/worktree ngay.
- Nhật ký: `.coord/vps/install-log-staging-2026-11-14.md`.

## ĐÃ XONG bước package (15/11 12:53): main = b4a40c8a, staging + bot Windows chạy bản này. Chi tiết: install-log mục "gộp bản package".

## (cũ) Việc kế tiếp (bước package)
1. Worktree `.claude/worktrees/agent-ae62cfae8c2d29fac` (nhánh `reorg-pkg-main`, eca2483f, locked): gộp main 228dfdc6 vào, chạy `.coord/reorg/apply_packages.py` (idempotent) cho tệp mới (geoseg, sec9, ...), sửa import.
2. Hai test write_core đỏ trên bản package (xem `.coord/vps/reorg-test-followups-2026-11-14.md`).
3. Chạy cả bộ (~934 tệp) trên VPS bằng `run_pkgmain.sh` (bản ở `/opt/truenest/scratch/pkgmain-14-11/`; cần chép lại cây pkg + main mới vào `$S/pkg`, `$S/main`; kết quả `/var/lib/truenest/scratch/pkgmain-14-11/res_{pkg,main}.txt`; đếm đỏ theo dòng tổng kết). Chạy nền, giao script, không ngồi chờ.
4. Đỏ do sắp xếp = 0 → gộp package vào main, push, deploy staging, Khanh thử; xoá worktree reorg cũ (a5cfac, a7f879, ae0921/reorg-sys-fix, ae62) sau khi soát.

## Sau package: sửa bot khách (chậm/giật/UI xấu)
Nén + header cache tệp tĩnh; nạp sẵn phông; gọi API song song; log thời gian trả lời của bot khách; UI theo ảnh Khanh gửi so mẫu B 8/11.

## Còn mở
- Khanh: deploy key chỉ đọc GitHub cho VPS; ảnh 2–3 màn xấu của bot khách.
- Geoseg: phía khách không lấy quận từ tên đường trơn (có sẵn từ trước); hỏi Khanh khi tới lượt.
- 4 thư mục worktree rỗng bị khoá (bold, jang, zen, eloquent) — xoá khi phiên cũ tắt.
- Nhánh remote feat-whatsapp-bridge, feat-zalo-bridge, ui-broker-flow, ui-client-flow chưa soát.
