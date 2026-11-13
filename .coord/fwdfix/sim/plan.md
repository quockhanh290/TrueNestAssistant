# Bộ kịch bản sim theo kiểu môi giới, ưu tiên đường nhập căn (30/10/2026, HEAD 8802f90)

Chỉ đọc mã và đo bằng `checks.py`; chưa sửa gì ngoài thư mục này. Nhãn: **đã đo** (chạy rồi) / **chưa đo** (chỉ đọc mã) / **chưa có quyết định** (cần chủ dự án quyết trước khi viết phép kiểm).
Bài mẫu lấy từ `corpus.json` (30 bài thật đã che SĐT/tên; số `#n` là trường `n`). Sim chạy `LISTING_AI=0`, tức chỉ đo bộ đọc luật, không đo AI.

## A. 40 kịch bản

Cột "Đúng" ghi kết quả đúng và nguồn. "Phép kiểm" là số/trạng thái đọc từ DB hoặc outbox của bot giả.
Mã `FWn` = đã có code trong `checks.py`.

### Người mới, gói Free (N)
| Mã | Thao tác | Đúng (nguồn) | Phép kiểm |
|---|---|---|---|
| N1 | `/start`, khai tên/SĐT, dán bài #13 kèm 1 ảnh, bấm Đúng rồi, lưu | Một căn `submitted`, SĐT của người lập hồ sơ tự điền (feat_intake `_process_buffer` auto-fill) | `len(listings)==1`, `parsed.primary_phone==SĐT hồ sơ` |
| N2 | Người mới forward ngay 1 album 4 ảnh từ channel làm lần nhập đầu, chưa khai SĐT | Phải xong onboarding trước, không mất album (bot.py/on_photo chặn khi `onboarding`: "trả lời tin nhắn trên trước") | Sau onboarding gửi lại album được; chưa đo mất ảnh hay không: số căn=0 và có câu chặn |
| N3 | Dán bài #22 không ảnh, chờ 5 giây, không bấm gì | Không tạo căn (chủ dự án 19/10: không ảnh thì không lưu); bài được giữ thành nháp chờ ảnh 3 ngày (docs/design/paste-no-photo-2026-10-21.md mục 4) | `listings==0`, `paste_drafts==1`, có câu "Em đã giữ bài" |
| N4 (FW4) | Forward dồn 10 căn, rồi album 3 ảnh thứ 11 trong cùng giờ | Free 10 tin/giờ (config.RATE_LIMITS_PER_HOUR); cả album chỉ tính một cảnh báo "1/3", chưa lưu (db/listing_rules.py `album_key`) | **đã đo ĐẠT**: 10 căn, strikes=1, có câu "đủ 10 tin" |
| N5 | Gửi 1 ảnh trước, 8 giây sau mới gửi chữ | Ảnh giữ chờ chữ, chữ tới thì ghép (paste-no-photo K6); câu hỏi 12 của đặc tả đó chưa có quyết định | **chưa có quyết định**. Đo hiện trạng: số căn và bot có im lặng không |

### Người bận gửi dồn (B)
| Mã | Thao tác | Đúng | Phép kiểm |
|---|---|---|---|
| B1 | Forward liên tiếp 3 căn (mỗi căn: 1 ảnh có chú thích) từ cùng channel, không bấm lưu giữa chừng | Mỗi forward = một căn riêng, không trộn (feat_intake `handle_forward_text` docstring; hàng đợi `confirming` khi căn trước chưa duyệt) | 3 căn hoặc 1 đang xác nhận + 2 trong hàng đợi; không có căn nào có ảnh/giá của căn khác |
| B2 (FW5) | Hai album xen kẽ A1,B1,A2,B2 | Hai căn, mỗi căn đúng 2 ảnh của nó (khoá `media_group_id`) | **đã đo ĐẠT**: `[[A1,A2],[B1,B2]]` |
| B3 | Premium forward 31 căn trong giờ | Premium 30/giờ (config), căn 31 bị từ chối | `len==30`, strikes=1 |
| B4 | Forward cùng bài #25 hai lần cách 1 phút | Lần hai bị nhận ra trùng, không tạo căn thứ hai (utils.content_hash_for_listing, db/spam.count_recent_identical_texts) | **chưa đo**; số căn sau hai lần, câu cảnh báo |
| B5 | Forward 5 căn, đóng bot (/start giữa chừng) rồi quay lại | Căn đã lưu còn; bộ đệm RAM mất (utils._buffers) phải báo, không im lặng | số căn lưu, có/không câu báo mất |
| B6 | Forward 3 căn rồi bấm "Xong" ở màn hàng loạt (`batch:done`) | Tóm tắt đúng 3 id, mở web lọc theo đợt (feat_intake batch_done_cb) | số id trong tóm tắt = 3 |

### Gõ tắt, sai chính tả (T) — bộ đọc luật, không AI
| Mã | Thao tác | Đúng | Phép kiểm |
|---|---|---|---|
| T1 | Dán #1 "6mlm/month" kèm ảnh | Giá 6.000.000 (bài viết "Price 6mlm") hoặc hỏi lại; không được ra giá sai im lặng | `price_vnd in (6_000_000, None)`; nếu None phải có câu hỏi giá |
| T2 | Dán #22 "5tr9/tháng" | 5.900.000 | `price_vnd==5_900_000` |
| T3 | Dán #26 "6TR7 - 20/8 nhận khách" | 6.700.000; "20/8" là ngày trống chứ không phải giá | `price_vnd==6_700_000`, `available_from` 20/8 hoặc hỏi lại |
| T4 | Dán #13 "2 phòng ngũ - 2 wc, giá 22 triệu" | 2PN, 22.000.000 dù sai "ngũ" | `bedrooms==2`, `price_vnd==22_000_000` |
| T5 | Dán #24 "4TR8" kèm "Giảm sâu" và "P301" | 4.800.000; P301 là số phòng, không thành giá/quận | `price_vnd==4_800_000` |

### Dán bài dài (L)
| Mã | Thao tác | Đúng | Phép kiểm |
|---|---|---|---|
| L1 | Dán #30 (1967 ký tự song ngữ) + 3 ảnh | Một căn; giá "từ 6.500.000" là giá khởi điểm, không phải hai căn | 1 căn; `price_vnd==6_500_000` |
| L2 | Dán #12 (1385 ký tự, nhiều đoạn tiện ích) + 2 ảnh | Một căn SAM Towers, 2PN, 92 m², 37 triệu (header ₫37,000-55 là nhiễu) | `bedrooms==2`, `area_m2==92` |
| L3 | Dán #29 (một nhà chi tiết + danh sách 8 nhà) + 1 ảnh | **chưa có quyết định**: một bài nhiều căn nên tách hay bắt chọn | đo hiện trạng: số căn tạo ra |
| L4 | Dán #21 (studio + 2PN, 40–44–70 m²) + ảnh | **chưa có quyết định** cho bài nhiều loại phòng; ít nhất không được lưu giá/diện tích sai im lặng | đo hiện trạng |

### Forward từ channel (F)
| Mã | Thao tác | Đúng | Phép kiểm |
|---|---|---|---|
| F1 | Forward 1 ảnh có chú thích #13 | Tạo ngay (không chờ 5 giây), nêu nguồn forward (feat_intake `_handle_single_photo`) | 1 căn, tóm tắt có "forward từ" |
| F2 (FW1) | Forward album 4 ảnh + chú thích #3 | Một căn đủ 4 ảnh, giá 7tr, một lượt hạn mức | **đã đo ĐẠT** |
| F3 (FW2) | Forward chữ #22 rồi forward 1 ảnh (hai tin) | Ảnh ghép với nháp chờ ảnh thành một căn có giá 5.900.000, nháp được dùng hết (paste-no-photo mục 4.5) | **đã đo ĐỎ**: căn ra không có giá (`None`), nháp chờ ảnh vẫn còn 1. Nguyên nhân đọc từ mã: nhánh forward ở `on_photo` (F0) đi thẳng `_handle_single_photo`, không qua `db.route_photo` |
| F4 | Forward ảnh trước, 10 giây sau forward chữ | Giống F3 chiều ngược; **chưa có quyết định** (câu hỏi 12) | đo hiện trạng |
| F5 | Forward album không chú thích rồi forward chữ | Giống F4 | đo hiện trạng: số căn/nháp, có câu hỏi không |
| F6 | Forward 3 album liên tiếp mỗi album 3 ảnh + chú thích | 3 căn, 9 ảnh, mỗi căn đúng 3 | tập ảnh theo căn |
| F7 (FW3) | Forward bài bán xe #9 | Không tạo căn; nói không phải bài cho thuê (đường dán tay có kiểm "liên quan thuê", đường forward không). **Chưa có quyết định riêng cho forward** | **đã đo ĐỎ**: tạo căn "Nhà, 24,5tr" từ bài xe máy, không cảnh báo |
| F8 | Forward từ người ẩn danh (`hidden_user`) | Nhãn nguồn là tên chuỗi, không lỗi (utils.get_forward_source) | không ngoại lệ, tóm tắt có tên |
| F9 | Forward chữ có chân trang channel | `strip_forward_noise` cắt chân trang, không đưa vào mô tả | `raw_text` không chứa dòng chân trang |
| F10 | Forward chữ rỗng sau khi cắt nhiễu | "Tin forward này trống", không tạo gì | số căn=0, số nháp=0, có câu trống |

### Đổi ý giữa chừng (C)
| Mã | Thao tác | Đúng | Phép kiểm |
|---|---|---|---|
| C1 | Forward album, trong 2 giây gom bấm `/huy` | Không căn nào được tạo, không rơi lỗi ở tác vụ gom | số căn=0, không ngoại lệ trong tác vụ nền (cần vòng sống, xem mục B) |
| C2 | Forward 1 căn, bấm Sửa, đổi giá, nhập "abc" rồi "13tr" | Từ chối "abc", nhận 13.000.000 (e3 z8 price-retry) | `price_vnd==13_000_000` |
| C3 | Forward chữ (giữ nháp), 4 ngày sau gửi ảnh | Nháp quá hạn 3 ngày: ảnh không ghép nhầm, báo rõ (PASTE_DRAFT_TTL) | số nháp=0, ảnh xử lý như ảnh mồ côi, có câu báo hết hạn hay không |
| C4 | Lưu căn rồi bấm xoá | Hỏi xác nhận; xoá thì `status=deleted` và hạn mức giờ vẫn tính (đếm mọi dòng) | status, `count_recent_listings` không giảm |

### Dùng cả bot và app (W)
| Mã | Thao tác | Đúng | Phép kiểm |
|---|---|---|---|
| W1 | Tạo bằng forward trên bot, đọc lại qua API web (`/api/listings`) | Cùng giá/ảnh/nguồn (feedback bot=web) | so trường giữa DB và JSON web |
| W2 | Mở căn thiếu ảnh từ web (`/start photos_<id>`), gửi album thường | Ảnh vào đúng căn đó (`web_photo_target`) | số ảnh của căn tăng đúng bằng số ảnh gửi |
| W3 | W2 còn hiệu lực, rồi forward một bài khác | Forward luôn là bài mới, không dính vào căn đang nhận ảnh (feat_intake F0) | căn W2 không đổi, có căn mới |

### Hết dùng thử / đổi gói (E)
| Mã | Thao tác | Đúng | Phép kiểm |
|---|---|---|---|
| E1 | Premium trong dùng thử đã có 12 căn; `trial_ends_at` qua; forward căn mới | Về Free, giữ dữ liệu; đường nhập vẫn mở, hạn 10/giờ (project-tier-decisions-30-10) | 12 căn còn, `effective_tier=='free'`, căn mới lưu được khi đủ chỗ trong giờ |
| E2 | `tier_expires_at` qua giữa lúc đang gom album | Quyết định theo gói tại thời điểm xử lý; không mất album | số căn, không ngoại lệ |
| E3 | Admin tắt đợt thử chung khi môi giới có 9 căn trong giờ | Một tin kèm nút Dùng thử 14 ngày, không tin báo trước (popup 30/10); hạn về 10/giờ | một tin duy nhất; căn thứ 11 bị từ chối |

Đã phủ phép kiểm chạy được: N4, B2, F2, F3, F7. Còn lại 35 kịch bản là đặc tả chưa có code.

## B. Sửa `fake_telegram.py` để forward thật và album chạy (cho Codex dựng)

Đo hôm nay: `FakeMessage` (tests/acceptance/multi/mt_harness.py:90) đã có `forward_from_chat/forward_from/forward_sender_name/forward_origin` = None. `BotLayer.text()` không có tham số forward; `BotLayer.photo()` chỉ gắn `forward_from` (người dùng), không gắn channel; `BotLayer.run()` gọi `asyncio.run` mỗi lệnh nên mọi `asyncio.create_task` (gom album 2 giây `_flush_media_group`, `_flush_after` 5 giây, `_dup_check_timeout`) bị huỷ khi lệnh trả về. Bản cài thật PTB 21.6 chỉ có `forward_origin` (đo: `forward_from*` vắng hẳn trên `Message`), nên phép kiểm dùng `telegram.MessageOriginChannel/User/HiddenUser/Chat` và để các trường cũ None. Nhánh 4 của `utils.get_forward_source` mới là nhánh chạy thật.

Tệp phải sửa (chỉ `scripts/e2e/`):
1. `fake_telegram.py`
   - `text(uid, value, forward_origin=None)` và `photo(..., forward_origin=None)`: gắn `msg.forward_origin`; thêm hàm tạo nguồn `origin_channel/user/hidden/chat`. Giữ `forward_from` cũ để test cũ không vỡ.
   - Thêm chế độ vòng sống: `with bot.session():` mở một `asyncio.Runner`; trong đó `run()` dùng `runner.run`, nên tác vụ nền sống giữa các lệnh. Thêm `bot.advance(giây)` (chạy `asyncio.sleep`) và `bot.drain()` (đợi `utils._media_groups` rỗng và các tác vụ nền kết thúc). Thoát phiên thì huỷ mọi tác vụ còn lại.
   - Trong phiên: `tap/tap_label` phải dùng cùng runner (bản hiện tại dùng `asyncio.run` lồng thì ném RuntimeError; `checks.py` tạm có `Rig.tap_label` bản async).
   - Fixture: ép `feat_intake.MEDIA_GROUP_WINDOW` về ~0.05 và `random.uniform` về 0 (`_process_buffer` ngủ 1–1.5 giây giả gõ phím; đo: album không ra căn nếu chờ ngắn hơn) rồi trả lại khi đóng.
2. `scenario_support.py`: `reset_product_state` thêm dọn tác vụ nền và `feat_intake` còn giữ trạng thái; hàm `send_forward_album(sim, uid, files, caption, origin)`.
3. `seed_data.py`: `load_seed` hiện cố định môi giới 880001 gói `pro`. Thêm tham số hồ sơ (tier `free`, `tier_expires_at`, `trial_ends_at`, số căn có sẵn) cho N/E.
4. `runner.py`: đăng ký họ mới (`build_catalogue`, `lanes`, chuỗi `"OLCSERVXZTP"`); thêm đọc `corpus.json`.
5. `lint_checks.py`: luật thân hàm trùng (AST) phải bao họ mới, nếu không Codex lách bằng wrapper (feedback-e2e-checks-by-sonnet-25-10).

## C. Những gì sim mới vẫn KHÔNG đo được so với Telegram thật

- Thứ tự, khoảng cách và độ trễ giao các tin của một album forward thật (tối đa 10 ảnh, ảnh tới cách nhau vài trăm mili giây đến hơn 2 giây). Sim gửi liên tiếp không trễ, cửa sổ gom 2 giây bị thu còn 0,05 giây, nên lỗi "album tách đôi vì tới trễ" không bao giờ hiện.
- Telegram tách bài dài hơn 4096 ký tự thành hai tin; kho mẫu dài nhất 1967 ký tự nên chưa có mẫu thật. Chú thích ảnh bị cắt ở 1024 ký tự: cũng chưa có mẫu.
- Đối tượng `Update` thật: bộ lọc `filters.PHOTO`, `filters.TEXT & ~filters.COMMAND`, thứ tự nhóm handler, `concurrent_updates`, `entities`, link xem trước. Sim gọi thẳng `bot.on_text`, `feat_intake.on_photo`.
- Tải ảnh thật qua Bot API (`get_file`), kiểm trùng ảnh nền, thumbnail; `file_id` trong sim là chuỗi tự đặt.
- Giới hạn tốc độ gửi, lỗi 429, bot bị chặn, tin bị xoá bên Telegram.
- Hai môi giới cùng lúc trên một tiến trình, hai bản bot chạy trùng, khởi động lại bot (RAM `_buffers` mất; sim mở DB mới mỗi kịch bản nên không mô phỏng restart giữa chừng).
- Đồng hồ: `asyncio.sleep` và `time.time()` chạy thật, `FakeClock` chỉ tác động nơi code đọc nó; kịch bản C3 (4 ngày) và E1/E2 phải tự chỉnh thời gian trong DB.
- AI đọc bài (`LISTING_AI=0`): chính xác của bộ đọc AI, độ trễ, lỗi hết hạn mức Anthropic không được đo. Phép kiểm T1–T5, L1–L4 chỉ nói về bộ đọc luật.
- Giao diện mini app thật (iOS/Android, bàn phím, safe-area, `startapp`), `initData` và đăng nhập; W1–W3 chỉ kiểm dữ liệu qua API.
- Nội dung forward thật có thể khác bài mẫu: kho mẫu là bài đã che SĐT/tên và từ hai nguồn (nhóm Facebook RID, Nhà Tốt), không phải bài từ channel Telegram của môi giới Việt. Chưa có mẫu channel Telegram thật nào trên máy.
- Phân bố: 30 bài là mẫu trải theo độ dài, không phải mẫu ngẫu nhiên; không dùng được để nói "bao nhiêu phần trăm bài thật đọc đúng".
