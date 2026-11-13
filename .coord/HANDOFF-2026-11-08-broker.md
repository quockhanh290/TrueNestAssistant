# Bàn giao luồng môi giới — 08/11 ~06:30 Calgary (phiên 04ff8e6a / truenestassistant-d4)

Prod = main b0defb8 CANXEM (start-all 06:23, 3 tiến trình, /v2/ + /api/health 200). Webapp chạy từ D:\TrueNest\TrueNestProd (start-all tự chép).
Luật: CLAUDE.md, memory MEMORY.md (mục project-todo-khanh đọc trước), codex_rules.md. Khanh 8/11: việc còn lại giao Sonnet code; test chấp nhận Opus viết.

## Đang dở
1. **MISSFIX** — cây D:\TrueNest\TrueNestMISS, nhánh missfix, commit **91ef1b2** ngay trên b0defb8 (Sonnet báo: 316 passed 0 đỏ gồm missfix 15/15, canxem, redesign, uipolish5/6, test cũ đã đổi; xung đột rebase duy nhất ở cuối app2.css, giữ cả khối CANXEM + MISSFIX; 8 ảnh .coord/missfix/shots/ đã xem). CÒN: điều phối tự kiểm (chạy lại + đột biến + xem ảnh list/form), rồi deploy.
   - Sonnet lưu ý: sheet điểm nhóm "Nên thêm" hiện 12 hàng (mọi hàng chưa đủ điểm) — xem có quá dài không.
   - Kiểm: chạy lại tests/acceptance/missfix + đột biến trong tiến trình (gate_mut_plugin: PYTHONPATH="D:/TrueNest/TrueNestAssistant/scripts/dev;.", GATE_MUTATION, GATE_MUTATION_FILE) trên db/listing_rules.listing_recommended và api summary missing_required; xem ảnh list/form.
   - 12 đỏ có sẵn trên main (cũng đỏ ở TrueNestMUT): test_db_connections, test_anthropic_workspace x2, test_deal_edit_bot x4, test_miniapp_cleanup, test_small_bot x2, test_xbroker_parity, test_write_core.
   - Ngoài danh sách đã chấp nhận: tests/test_web_wiring_19_10.py (ghim mã missingChip đã xoá).
   - Rồi ff-merge, báo phiên khách truenestassistant-ed + GMAP truenestassistant-d6, `$env:TRUENEST_FORCE='1'; .\start-all.ps1`, kiểm 3 tiến trình + /v2/ + /api/health.
2. **Ảnh thu nhỏ Cần xem** (Khanh 8/11: icon trước, ảnh lượt sau): mở rộng token /api/tgphoto (photo_store.broker_photo_url + server._broker_tgphoto) thêm loại ảnh tin giữ (paste_drafts / paste_photo_holds / tin trùng), kiểm chủ ở máy chủ; mẫu UI/mock-canxem-2026-11-07. Cần test chấp nhận trước (Opus).
3. **RAWDESC sau deploy** (cờ DESC_AI đang TẮT): cổng holdout 60 tin ×3 (0 lộ liên hệ, ≥90% giữ đặc điểm, bộ chưa dùng chỉnh prompt) + đo chi phí thật → hỏi Khanh bật cờ → scripts/rawdesc_backfill.py --dry-run rồi chạy thật (sao lưu trước) → hỏi Khanh xoá 32 test cũ đang skip.

## Chờ Khanh
- Thử iPhone: KBBAR (nút Lưu hiện lại khi đóng bàn phím), TAGPAD, màn Cần xem trên Telegram thật.

## Còn mở
- Test thiếu: môi giới B gửi ảnh từ nhóm album của môi giới A; chữ rồi album cùng người >5 s; Telegram gửi lại cùng update_id.
- "luật dấu" guess_client_area: chưa rõ ca nào.
- Đột biến sống ở CANXEM: _exists_for_other (404 vs 409 với môi giới khác) — dữ liệu vẫn được kiểm, chỉ mã lỗi chưa ghim.

## Lưu ý
- Một số test cần .coord/fwdfix/sim/corpus.json (untracked) — chép tạm vào cây khi chạy.
- CLAUDE.md cây chính có thể đang sửa dở bởi phiên khác: không đụng.
- Mức token ĐỐT PHÍ (dự báo chạm hạn mức ~09/11 21:00 Calgary): dùng Sonnet cho kiểm, đọc theo đoạn, không chờ vòng.
