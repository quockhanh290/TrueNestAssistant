# Bàn giao luồng môi giới — 07/11 ~22:40 Calgary (phiên 04ff8e6a)

Prod = main 413c71d (phiên redesign start-all 21:55). Luật: CLAUDE.md, memory MEMORY.md, codex_rules.md.

## CẬP NHẬT 8/11 00:20 Calgary
C1a XONG: main + Prod = 03ec925 (rebase trên HUBMAP 03fc088; 90/90 sau rebase; đột biến 1/3/18 đỏ; pregate chỉ đỏ có sẵn ở base). Bảng intake_events có trên DB thật, log 'purged intake events=0'. Codex hết hạn mức tới ~02:21 8/11. Mục 1 dưới đây đã xong; còn mục 2 (RAWDESC) và 3 (Cần xem).

## Đang dở (bản 22:40)
1. **C1a nhật ký tin nhận** — cây D:\TrueNest\TrueNestC1A (nhánh c1a), chưa commit.
   - Codex xong: 28/28 test chấp nhận, M7/M9/M10 đỏ đúng; fwdfix 150, fwdsplit 14, dupupdate 20, persistence 5, albumrestart 10, web handoff 22 xanh.
   - Điều phối sửa harness tests/acceptance/paste_no_photo/pnp_harness.py:61 (bỏ qua intake_events/intake_batches như tg_events; nhật ký giữ chữ 7 ngày theo Khanh 5/11) → paste_no_photo 47/47.
   - Codex C1a-FIX đang chạy (job task-mw7f37je-1sde1c, log ~/.claude/plugins/data/codex-openai-codex/state/TrueNestC1A-*/jobs/): sửa pregate C8 (_photo_intake_door đọc time.time() ở lớp xử lý, feat_intake.py ~4345/4443), chạy lại suite + pregate.
   - Sau đó: kiểm git status chỉ gồm bot.py, config.py, db/__init__.py, db/core.py, db/intake_events.py, feat_intake.py, tests/acceptance/c1/, pnp_harness.py; rebase lên main (STALEQ thêm 2 dòng bot.py ~1864); chạy lại c1 + paste_no_photo; commit tệp tường minh; ff-merge; deploy (báo phiên redesign truenestassistant-68 + phiên khách trước start-all).
2. **RAWDESC** — Khanh chốt AI viết Mô tả tiếng Việt cho mọi căn: .coord/rawdesc/spec.md (đo 50 tin + filt.py cùng thư mục). Chưa có test chấp nhận/đặc tả code. Sau C1a (cùng feat_intake.py). Hai câu còn hỏi: điền bù căn cũ; tên nút.
3. **Cần xem** — mẫu duyệt UI/mock-canxem-2026-11-07 (7e04332). Viết đặc tả code + giao Codex sau C1a (đọc nhật ký C1a). Quyết định: memory project-canxem-decisions-07-11.

## Số đo phiên này
- FASTLOAD qua tunnel từ máy Calgary: trang 0,27 s (lần đầu 0,85 s), 27 tệp song song 1,4 s, ~193 KB nén. Chưa đo trên điện thoại VN.
- DESCBTN ẩn đúng đặc tả (căn tg:a580176e8174 bài đăng chỉ dòng bot; tg:b87c80d65484 chưa có bài) → dẫn tới RAWDESC.

## Chờ Khanh
- Thử iPhone: nút Lưu hiện lại khi đóng bàn phím (KBBAR).

## Tránh tệp
HUBMAP (phiên redesign, TrueNestHM): pages-hub.js, pages-listings.js, ui2.js, app2.css, map_*.py, webapp/share.py. Phiên khách: ADMINCFG config.py, router.js, pages-more.js, db/__init__.py.
