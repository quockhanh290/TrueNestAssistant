# RUIFIX7 — gom việc nhỏ luồng khách thuê (đặc tả, Opus vòng 0, 10/11/2026)

Cây `D:\TrueNest\TrueNestRUIFIX7`, nhánh `ruifix7`, gốc main 29a0a54. Luật: `D:\TrueNest\codex_rules.md` R1–R26,
CLAUDE.md repo, bot = web (luật nằm trong hàm dùng chung). Test chấp nhận: `tests/acceptance/ruifix7/` (R21: không
sửa, không skip/xfail; test sai thì dừng và báo). Mục E1 sửa thẳng `tests/test_backend_hardening.py`.
Thứ tự làm: A, B, D → C → E.

## A. Bộ đọc yêu cầu khách thuê (`client_request.py`)
Đo trên 29a0a54: `read_budget` (client_request.py:313) là hàm chung của cả hai phía — `parser.parse_query(read_budget=True)`
gọi nó khi parser không tự đọc được giá; `parse_client_request` cũng gọi nó.
1. **Cọc / phí không phải ngân sách.** Số tiền ngay sau "cọc", "đặt cọc", "tiền cọc", "deposit", "phí ..." (phí dịch vụ,
   phí quản lý, phí môi giới) không vào `min_price`/`max_price`. "chi phí" (= tiền thuê) vẫn là ngân sách. Số tháng cọc
   ("cọc 1 tháng", "deposit 2 months") không thành `lease_months`.
   Sửa trong `_budgets`/`read_budget` (một chỗ), nên phía môi giới hưởng luôn — test kiểm hai phía bằng nhau.
   Đo trước sửa: "Cần 2PN Sơn Trà, đặt cọc 2tr" → max 2tr; "ngân sách 8tr, cọc 16 triệu" → max 16tr (sai).
   Câu "12tr, đặt cọc 2tr" đang đúng (12tr) vì lấy số lớn nhất — giữ.
2. **"under 15m" / "below 9m"** → `max_price`. Hiện chỉ parser.py:2475 (MATCHCODE) có luật này. Dời luật vào
   `read_budget` (chung) rồi để parser.py dùng lại, không chép luật thứ hai. "under 500m from the beach" không phải giá.
3. **Ngày ISO dọn vào** "dọn vào 2026-12-01", "move in 2026-12-01", "move-in date: 2026-12-01" → `move_in`
   = "2026-12-01". Dùng lại `client_rules._read_iso_move_in` (hoặc dời nó vào `client_request._move_in_iso` và để
   client_rules gọi lại) — một luật. Ngày không có thật (2026-02-30) bỏ qua. Ngày tới hàng khách ảo `move_in_date`.

## B. Số nhiều tiếng Nga
Đo: `renter_text.offer_block_meta` ĐÃ đúng (1 объект / 2 объекта / 5 объектов) — ghi chú 09/11 cũ; test giữ nó xanh.
Lỗi thật còn lại phía khách: tin bot `notice_proposals` (ru) "У вас {n} новых предложений жилья." cho mọi n.
Đúng: 1/21 "новое предложение", 2–4/22 "новых предложения", 5+/11–14 "новых предложений".
Cách làm: renter_text.py chỉ THÊM dòng (khoá mới dạng one/few/many hoặc một hàm mới); chọn dạng bằng hàm sẵn có
`post_template._ru_count_form` (đã dùng chung với webapp/share_text.py), không dán thêm luật `% 100` vào renter_text.py.
Ngoài phạm vi (ghi lại): `pick_title` ru (màn môi giới chọn giờ, JS tự thay {n}) cùng lỗi; `send_message._ru_variant`,
`_ru_object_clause` là hai bản sao luật nữa ở phía môi giới.

## C. Phía khách sau MATCHCODE (`.coord/matchcode/spec.md` mục 5)
1. `parse_client_request` (hoặc `renter.sync_virtual_client`) ghi 5 trường mềm vào hàng khách ảo: `want_amenities`,
   `want_views`, `want_lease_type`, `needs_foreigner_ok`, `needs_ev` — đọc bằng `client_rules.read_client_wants`
   (một luật với môi giới) — và `lease_months`. Sửa yêu cầu (`update_request_fields`) ghi lại các cột này.
   Đầu vào thật của bộ ghép là `db.match.request_criteria` (đọc hàng khách ảo) → test đọc đúng chỗ đó.
2. Trang `/s/` (webapp/share.py, chữ trong share_text.py, 5 ngôn ngữ): khi trang gắn khách có thú cưng và căn
   `pet_policy=small_only` → câu thú cưng nhỏ trong phần tử có `data-pet-note` (en "Small pets only",
   vi "Chủ nhà chỉ nhận thú cưng nhỏ", ru/zh/ko dịch thật). Dòng khớp lấy từ
   `matching.fit_note_text(matching.fit_matched(listing, client), lang)`: en "Matches: pool, sea view", vi "Khớp: hồ bơi, view biển".
   Không khách / không thú cưng / không khớp gì → không có dòng.
3. `renter_offers.fit_criteria` thêm các tiêu chí mềm bằng `matching.soft_fit` (khoá `amenity`, `view`,
   `foreigner_ok`, `ev`, `lease`, `move_in`; giá trị fit = đúng giá trị soft_fit), bỏ luật move_in riêng. Nhãn khoảng hở
   mới `offer_crit_amenity|view|foreigner_ok|ev|lease` đủ 5 ngôn ngữ (thêm dòng). Trọng số: mặc định 1 mỗi tiêu chí mềm.

## D. `UI.note` thoát HTML (webapp/static/v2/ui2.js:835)
`note(icon, text, retry)` thoát `text` bên trong. Đường HTML tin cậy (link "Xem các gói ›" của `blockError`,
pages-lists.js:650) đi qua tham số/hàm riêng rõ tên, không qua `text`. Bỏ `esc(...)` ở mọi nơi gọi đã tự thoát
(forms.js:499, pages-more.js:149/280, pages-tools.js:166, blockError) để "&" không hiện "&amp;".
Đo: pages-lists.js:545 đang đưa `UI.errorText(e)` (câu máy chủ) vào note không thoát — chỗ hở thật.

## E. Việc nhỏ RENTERUI6
1. `webapp/server.py` `UNOWNED_PARAMS` thêm "home"; test hardening có `SAMPLE["home"]` và test mới mọi tham số route đều được phân loại.
2. Màn deal 404: chữ riêng `deal_check_empty_title` / `deal_check_empty_body`, 5 ngôn ngữ dịch thật, có trong gói chữ
   debrief (`/api/renter/texts/debrief-<lang>`, màn deal dùng gói này khi GET lỗi).
3. Deal đã trả lời: vẫn hiện 3 lựa chọn, lựa chọn đang có `aria-pressed="true"` và nhìn khác; chạm lựa chọn khác = 1 POST
   ghi đè (API đã cho), về màn cảm ơn.
4. "Đã đặt cọc/ký" (T1) và "Đã đặt cọc / ký" (deal): một khoá mới dùng cho cả hai, bot và web; không sửa dòng cũ.
   Mặc định chữ: "Đã đặt cọc / ký" / "Deposit paid / signed" / "Залог внесён / договор подписан" (zh, ko vốn trùng).
5. Màn debrief và deal lúc đang tải: ≥ 3 khối `[data-skeleton]` — một khối thẻ ảnh (cao ≥ 100px) + ≥ 2 hàng; không chữ trần.

## Cần chủ dự án quyết (mặc định đề xuất, đang áp dụng)
- A3: ngày ISO không có chữ "dọn vào/move in" đi kèm — mặc định KHÔNG đọc (giống phía môi giới).
- C2: dòng "Khớp" cho ru/zh/ko — mặc định dịch trong share_text (R13), không dùng tiếng Anh dự phòng của fit_note_text.
- C3: trọng số tiêu chí mềm trong điểm x/5 của khách — mặc định 1.
- B: `pick_title` ru (màn môi giới) — mặc định để lượt sau.
