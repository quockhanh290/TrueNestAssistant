# Bàn giao — GMAP (bản đồ Google) — 08/11/2026 ~03:30 Calgary, phiên 68 dừng

Main = Prod = fefeb0e (ACTHEAD) trên 35adef8 (TILEFALLBACK) trên b2d2f4e (ADMINCFG phiên khách) trên 03ec925 (C1a phiên môi giới) trên 03fc088 (HUBMAP).
Bản đồ hiện: OSM, nguồn chính tile.openstreetmap.org (vào được khi Khanh bật VPN), dự phòng tile.openstreetmap.de. 78 tile mới 02:5x → đang vẽ lại.

## Việc kế (phiên mới, Opus điều phối)
1. Đọc .coord/gmap/spec.md (thiết kế + ràng buộc điều khoản Google + test cần viết).
2. Viết test chấp nhận TRƯỚC (tests/acceptance/gmap/), chạy trên main cho đỏ đúng chỗ.
3. Quyết từng test cũ phải sửa/bỏ: b12map, test_tile_fallback, phần map test_redesign_hubmap (ghi lý do vào commit).
4. Giao Codex (prompt nhắc D:\TrueNest\codex_rules.md) trên cây mới từ main; hết hạn mức → popup Khanh chờ Codex hay Sonnet.
5. Khanh phải: tạo KHOÁ MỚI (khoá thử ở D:\TrueNest\google_maps_key.txt đã lộ trong chat), URL signing secret, trần ngân sách; đặt GOOGLE_MAPS_KEY + GOOGLE_MAPS_SIGNING_SECRET vào .env cây chính và TrueNestProd.
6. Điều phối sửa CLAUDE.md luật 15 (ngoại lệ ảnh Google).
7. Phiên môi giới (d4) sắp sửa pages-hub.js/ui2.js cho "Cần xem" — GMAP đụng pages-listings.js, share.py, app2.css, map_*.py: báo d4 trước khi giao.

## Chờ Khanh
- Thử iPhone FIX4 + HUBMAP + ACTHEAD.
