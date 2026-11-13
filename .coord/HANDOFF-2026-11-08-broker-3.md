# Bàn giao điều phối luồng môi giới — 08/11 tối (Calgary)

Main = Prod = a7eb968 (đã start-all, health 200, 3 tiến trình pythonw TrueNest).

## Xong trong phiên (theo thứ tự lên Prod)
- 16dfdec UIROW · d7e897c MAPFIX1 · c763c1a MAPFIX2 · 8f4c32c SWIPEFIX · 08435b5 SWIPEFIX2 (preview vuốt lấy left/width của trang, trước rộng 430 > 420)
- c4feac4 LOCFORM (phường theo quận, gợi ý đường/toà nhà, mã hẻm; location_fields.py dùng chung bot=web)
- 7bc3d9c DESCSRC (mô tả tới khách chỉ khi môi giới xác nhận; descsrc 75 xanh, đột biến all_confirmed 29 đỏ, no_hash_check 4 đỏ)
- 7ba9cca CANXEM skeleton khớp dòng thật (đo 84px/dòng, lệch 2px)
- fc9254e CLIENTINFO (mẫu A2: 1 thẻ khách + lưới 8 ô, ghi chú riêng, số liệu 1 khối 3 cột) + LISTINGHEAD (mẫu A: 1 dòng địa chỉ khử trùng, bỏ dòng HĐ/Phí QL dưới giá; thanh đầu = TrueNest ở chi tiết căn/khách/xbroker). Đã sửa test cũ tests/test_miniapp_nav_header_swipe.py theo luật mới.
- a7eb968 TPLFIX (8 mẫu tin nhắn câu chữ Khanh duyệt, bot chia trang dưới BTN6, chi tiết mẫu gọn). 33 test mẫu xanh.
- Mẫu duyệt: UI/mock-clientinfo-2026-11-08/a2.html, UI/mock-listinghead-2026-11-08/a.html.

## Chờ Khanh thử iPhone
Vuốt quay lại (co ngang, tiêu đề trễ, nhảy cuộn, cử chỉ gốc iOS), form vị trí LOCFORM, bản đồ An Dương Vương/Lê Duẩn, Cần xem Lưu→Xong, forward ảnh trùng, mô tả DESCSRC (chi tiết trống hiện bài đăng, dòng "khách chưa thấy", nút "Cho khách thấy"), chi tiết khách mới, đầu chi tiết căn mới, mẫu tin nhắn mới.

## Việc kế (chưa giao)
1. Chuẩn hoá vị trí lúc tạo căn (bot hỏi từng bước + parser) — lớn nhất.
2. Q5 tách Doãn/Đoàn ở parser + chọn đường bot (cập nhật golden multicity1).
3. 3 test thiếu: MG B gửi album của MG A; chữ rồi album cùng người > 5 s; câu hỏi trùng > 3 ngày bị từ chối.
4. Chấm mù đường mô tả tiếng Anh trên 60 bài mới.
5. Chưa quyết: nút "Sao chép link" ở chi tiết căn; bản dịch mẫu tin nhắn; màn /tools/templates/:key đã TrueNest, còn route nào tiêu đề động khác thì rà.
6. Chạy thử: notify_match cho Kevin, mời ≤5 môi giới, dọn dữ liệu thử.
7. 19 đỏ có sẵn ở main (danh sách trong tóm tắt phiên: uifix 6, guessask 6, multicity1 2, pron_web_inventory, mutation_observer, db_connections, write_core outbox, redesign_hubmap).
8. Dọn worktree: MISS, CXT, RD2, RD3, CXD, UIR, SWP, LOC, MAP, RD4, CLI, TPL (kiểm không ai chạy Codex trong cây trước khi xoá; sao lưu tệp chưa track).

## Bài học vận hành
- Codex: lệnh companion phải cd vào worktree trước (không thì bị chặn ghi ngoài project).
- Đổi tài khoản Codex: tắt broker cũ của worktree (state/<repo>-*/broker.json → pid, taskkill /T /F, xoá broker.json) rồi mới giao; không dùng --resume-last (dính tài khoản cũ).
- Chờ job Codex: grep đúng "| completed|failed|cancelled |" trong status (grep "cancel" khớp dòng Cancel: → báo xong giả).
- Mutation trong tiến trình: PYTHONPATH="D:/TrueNest/TrueNestAssistant/scripts/dev;." GATE_MUTATION=<tên> GATE_MUTATION_FILE=<tệp> python -m pytest -p gate_mut_plugin.
