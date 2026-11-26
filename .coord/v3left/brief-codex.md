# V3LEFT — đề bài Codex (26/11/2026)

Worktree: `D:\TrueNest\TrueNestAssistant\.claude\worktrees\v3-leftovers-51d7c0`, nhánh `claude/v3-leftovers-51d7c0`.
Đọc trước: `D:\TrueNest\codex_rules.md` (R1–R19, bắt buộc), mục "Thiết kế v3" trong `CLAUDE.md` của repo.
Báo cáo tiếng Việt, ≤ 40 dòng. KHÔNG commit, KHÔNG sửa tệp test chấp nhận (R21):
`tests/acceptance/v3left/test_v3left.py`, `tests/acceptance/v3rest/test_v3rest_fix.py` (trừ đúng chỗ ghi ở mục L1 dưới).
Không chạy code app ngoài pytest. Không mở tệp key/token/secret.

Test chấp nhận: `python -m pytest tests/acceptance/v3left/test_v3left.py -q -p no:cacheprovider` (đang 6 đỏ / 1 xanh, đúng lý do).

Làm theo thứ tự, mỗi mục để thay đổi tách rời (điều phối sẽ commit từng mục riêng, nên đừng trộn dòng của 2 mục trong cùng một hunk nếu tránh được):

## L2 — bỏ tiêu đề lặp ở 2 màn (webapp/static/v3/pages-matches.js)
`/clients/:id/matches` (dòng ~99) và `/listings/:id/clients` (dòng ~231) đang dùng `U3.page(title, ...)` → h1 to + thanh đầu
cùng chữ. Làm như V3REST đã làm cho `/clients` (pages-clients.js:29-30): khung `<div class="tn-page v3-page ..."><h1 class="sr-only">…</h1>…</div>`
(giữ h1 ẩn cho trình đọc màn hình). Không đổi `U3.page` (dùng chung nhiều màn). Nếu khoảng trên đầu trang thành quá lớn/nhỏ thì
chỉnh lề giống `.v3-clients` trong v3.css (chỉ token, không mã hex). Test: `test_l2_*`.

## L3 — /api/send/clients chỉ tính các căn đang gửi
Hiện `send_client_options(include_listings=True)` (db/send_rules.py ~312) gọi `send_listing_options` cho CẢ KHO (khớp, nhãn, độ mới...)
chỉ để lấy tên đường cho đầu màn "Căn sẽ gửi". Sửa:
- Route `GET /api/send/clients` (webapp/server.py ~613) đọc `r.q.get("ids")` (chuỗi id cách nhau dấu phẩy) → `api.send_clients(broker, ids)`.
- `api.send_clients(broker_id, listing_ids=None)` (webapp/api.py ~1229) chuyển xuống `send_client_options(..., listing_ids=...)`.
- `send_client_options`: thay `include_listings` bằng tham số `listing_ids=None` (R1: tìm mọi nơi gọi, kể cả bot/ và db/__init__.py; mặc định giữ
  hành vi cũ cho caller cũ — trước V3REST hàm không trả `listings`). Khi `listing_ids` có: bỏ id rỗng/lặp (giữ thứ tự lần đầu), chỉ lấy căn
  của chính môi giới, chưa xoá (`status != "deleted"`) và gửi được (`matching.is_sendable`), đọc từng căn theo id (không quét cả kho, không
  `send_listing_options`, không `matching.header_matches`). Mỗi căn trả đúng 5 khoá `id, title, street, bedrooms, property_type`;
  `title` dùng helper nhãn sẵn có (`listing_rules.picker_labels` trên đúng các căn đó, R15). id sai kiểu / không tồn tại / của môi giới khác:
  bỏ qua im lặng (không 500, R14). Không có `ids` → không có khoá `listings`.
- Frontend: `api2.js:198` `sendClients: function (ids)` thêm `?ids=` khi có (encodeURIComponent từng id, nối dấu phẩy); v2 gọi không tham số
  vẫn y như cũ. `pages-matches.js` ~264 truyền `ids` đang có của route vào `API.sendClients(ids)`.
Test: `test_l3_*` + V3REST F5 (`test_f5_*`) phải xanh.

## L1 — Căn hợp với khách: tên đường xuống hàng 2 (ĐỔI BỐ CỤC, Khanh sẽ duyệt ảnh)
`matchRow` (pages-matches.js ~61-88). Khi có `property_type` (nhánh `if (type)`):
- Hàng 1 (`.v3-ml__l1`) chỉ còn "loại + số PN" (vd "Căn hộ 2PN"), không còn " · đường".
- Hàng 2 (`.v3-ml__l2`) bỏ ô số PN (đang lặp hàng 1); thay bằng ô tên đường `<span class="v3-sp v3-ml__st" data-street>` + icon `I.pin(13)`
  (có trong ui2.js) đứng đầu, rồi ô diện tích như cũ. Ô đường co lại có dấu ba chấm (`min-width:0; overflow:hidden; text-overflow:ellipsis;
  white-space:nowrap; flex:0 1 auto`), ô diện tích `flex:none` không bị đẩy ra ngoài. Không có đường thì hàng 2 chỉ còn diện tích.
- `aria-label` của nút chọn vẫn đọc đủ "loại PN · đường".
- Nhánh dữ liệu cũ (không `property_type`) giữ nguyên như hiện tại.
- Bỏ CSS không còn dùng (`.v3-ml__prefix`, `.v3-ml__street`, `.v3-ml__l1:has(...)`) nếu không nơi nào khác dùng.
- Test chấp nhận cũ `tests/acceptance/v3rest/test_v3rest_fix.py::test_f3_match_row_title_is_type_and_bedrooms_then_street` ghim đường ở hàng 1:
  điều phối sẽ tự sửa test này, Codex KHÔNG sửa; báo nó đỏ là đúng dự kiến.
Test: `test_l1_*`.

## Chạy trước khi nộp (R3: dán lệnh + dòng kết quả)
- `python -m pytest tests/acceptance/v3left/test_v3left.py tests/acceptance/v3rest/test_v3rest_fix.py -q -p no:cacheprovider`
  (dự kiến: tất cả xanh trừ test_f3_match_row_title_is_type_and_bedrooms_then_street).
- `python -m pytest tests/test_v3_n3.py tests/test_v3_n2.py -q -p no:cacheprovider` và mọi test gọi `send_client_options`/`send_clients`/`/api/send/clients`
  (grep trong tests/).
- Tầng nhanh: `python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ })` (PowerShell)
  — nếu đỏ, so với main (`git stash` KHÔNG dùng; chạy cùng test trên commit 4771f7f1 trong worktree tạm, hoặc báo là chưa so).
- Cổng: `grep -nE "#[0-9a-fA-F]{3,6}" webapp/static/v3/pages-matches.js` rỗng; không thêm `fetch(` / `window.Telegram` / `location` vào pages-matches.js.
