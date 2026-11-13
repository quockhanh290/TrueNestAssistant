# B4PICK — một thứ tự + nhãn phân biệt cho mọi màn chọn căn (chủ dự án quyết 29/10)

Đọc trước: D:\TrueNest\codex_rules.md (R1–R26). Cây: <TREE> (main <MAIN>).
<PARALLEL>

## Đo (Sonnet 29/10, main 1e491fd)
- Gửi căn: `db/send_rules.py:69 send_listing_options` = khớp (`client_matches(include_stale=True)`) rồi
  còn lại mới nhất. Web thêm `db/share.prioritize_sent_listings` (đã gửi lên đầu, `webapp/api.py:937`),
  bot (`feat_sendclient.py:182 _candidates`) không.
- Ghi deal: bot `feat_deals.py:434` = 3 căn active mới nhất, không theo khách; web `/api/listings?client_id=`
  (`webapp/api.py:253`, `:345`) = ngày tạo + đã gửi lên đầu, không theo độ khớp.
- Đặt lịch: bot `feat_viewings.py:227 _picker_candidates` và web `/api/client/{id}/viewing-listings`
  (`webapp/api.py:419`) dùng `db/viewings.py:403 viewing_listing_candidates` = khớp (không include_stale) rồi mới nhất.
- Nhãn: hai căn cùng toà cùng số phòng cùng giá ra nút giống hệt; "Cùng tòa" gắn cả hai nên không phân biệt.

## Luật (một chỗ, không viết cách thứ hai)
1. `db.send_rules.picker_listing_ids(broker_id, client_id) -> list[str]`: mọi căn (chưa xoá) của môi giới, xếp:
   a. căn khách này **đã xem** (có lịch xem với khách này, trừ lịch đã huỷ; hoặc `viewed_listings` của khách)
      hoặc **đã được gửi** (`sent_listings` / trang chia sẻ) — mới nhất trước (theo thời điểm xem/gửi gần nhất);
   b. căn khớp theo đúng thứ tự `db.matching.client_matches(..., include_stale=True, limit=None)`;
   c. còn lại theo ngày tạo mới nhất.
   Không có client_id → chỉ (c).
2. Mọi màn chọn căn lấy thứ tự từ hàm này rồi mới lọc theo luật riêng của màn (gửi: `is_sendable`;
   đặt lịch: active + `gate.usable_listing`; deal: như hiện tại) — lọc không được đổi thứ tự:
   bot gửi (`feat_sendclient._candidates`), web gửi (`/api/send/listings`), bot deal (`deal_pick_client`,
   vẫn tối đa 3 nút + "Xem thêm / tạo trong app"), web deal (`/api/listings?client_id=`), bot đặt lịch
   (`_picker_candidates`; căn đã chọn trước vẫn chèn đầu như cũ), web đặt lịch (`/api/client/{id}/viewing-listings`).
   `prioritize_sent_listings` và `viewing_listing_candidates` gộp vào / gọi hàm chung, không còn thứ tự riêng.
3. `db.listing_rules.picker_labels(listings) -> {id: label}` (listing là dòng có `parsed`, `created_at`):
   nhãn = `listing_display_name(parsed)`; nếu ≥ 2 dòng cùng tên → thêm giá (`fmt_price`); vẫn trùng → thêm
   diện tích "N m²"; vẫn trùng → thêm "đăng dd/mm" (giờ Việt Nam, `db.vntime`). Tên không trùng giữ nguyên
   phần nhãn hiện có của màn (ví dụ bot vẫn có giá/trạng thái như `listing_line` đang in). Không dùng số căn.
   Nút chọn căn của bot (gửi, deal, đặt lịch) và trường `title`/`label` các API chọn căn ở trên dùng nhãn này
   cho các dòng trùng tên. JS chỉ hiển thị chữ máy chủ trả, không tự ghép.

## Cổng
- tests/acceptance/b4pick/test_b4pick.py do điều phối viết; KHÔNG sửa (R21). Hiện 10 đỏ 1 xanh; phải xanh hết.
- R26: chạy mọi test nhắc send_rules, send_listing_options, prioritize_sent_listings, viewing_listing_candidates,
  _picker_candidates, deal_pick_client, deal:ml:, _candidates, /api/listings, viewing-listings, listing_rules;
  cùng tests/acceptance/groupc, listname, multi, simgap, b2ask (nếu có). Đo trước khả năng đỏ: test_gc_v1_booking_taps,
  test_w5_web (thứ tự sent-first, "Cùng tòa"), test_btn6_gate_round4, test_viewing_parity, test_send_parity.
  Bài cũ đỏ vì thứ tự/nhãn đổi có chủ đích → G2/G10 (kiểm ý, không so nguyên câu), liệt kê từng bài.
  Không nới bài kiểm quyền sở hữu, gói (Free/Pro), hay căn đã xoá.
- Quét: `#[0-9a-fA-F]{3,6}` không có trong tệp giao diện ngoài tokens.css; `fetch(` chỉ trong api2.js.
- pregate.py --base <MAIN> PASS. Không commit. Báo ≤ 20 dòng tiếng Việt: tệp, số test, bài G2.
