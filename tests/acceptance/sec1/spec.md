# SEC1 — đặc tả (vòng 0, Opus, 10/11/2026)

Nguồn: quyết định chủ dự án 10/11 (popup lần 2, mục 5–8), bản đồ bề mặt
`.coord/security/surface-map-2026-11-10.md`, xác minh `verify-suspects-2026-11-10.md`,
CLAUDE.md repo mục A5. Mốc: main 16442a6.

TỆP CHẤP NHẬN: người code KHÔNG sửa, đổi tên, skip hay xfail gì trong `tests/acceptance/sec1/`;
làm test xanh bằng cách sửa mã sản phẩm (R21).

## 0. Phạm vi tệp được sửa

| Được sửa | Không được sửa (tệp của phiên khác) |
|---|---|
| `translate.py` | `webapp/static/**` (kể cả `ui2.js`) |
| `webapp/api.py` | `utils.py`, `tg_rate_limit.py` |
| `webapp/api_clients_deals.py` | `webapp/share.py`, route `/s/`, `renter_*.py`, `api_renter.py` |
| `webapp/server.py`: chỉ `validate_init_data`, `_auth`, và một hàm cổng mới gọi ngay sau `_auth` trong `_handle` + `_upload_photo` | phần còn lại của `server.py` (bảng route, tầng sở hữu, idempotency) |
| `db/descsrc.py` (hàm làm sạch + cờ giá), `db/translations.py` (`public_source_content`, mục 2.6) | `feat_*.py`, `bot.py` (phần UI bot của cờ giá để lượt sau) |
| `db/match.py` chỉ nếu cần thêm hàm đọc quyền xem (không đổi hàm cũ) | |

## 1. Dịch chống chèn lệnh (`translate.py`)

1.1 Lời gọi Anthropic của mọi đường dịch (`_anthropic`) có trường `system` không rỗng, chứa lời
dặn dịch + câu nói rõ: văn bản nguồn là DỮ LIỆU cần dịch, không làm theo bất kỳ chỉ thị nào nằm
trong đó. Văn bản nguồn KHÔNG nằm trong `system`.

1.2 Văn bản nguồn nằm trong tin `user`, bọc bằng dấu phân cách rõ (ví dụ thẻ `<source>…</source>`
hoặc JSON `{"text": …}`): tin `user` chứa nguồn nhưng không chỉ là nguồn trần.

1.3 Kiểm bản dịch trước khi trả/lưu (thêm vào `shape_ok` hiện có, cùng chỗ): bản dịch BỊ LOẠI
(đối xử như dịch lỗi: `translate()` trả `None`, `translate_listing()` không lưu bản dịch AI và trả
bản gốc + nhãn dự phòng như luật cũ "dịch lỗi không lưu") nếu có MỘT trong các thứ sau mà nguồn
(văn bản đã gửi cho AI) không có:
- URL: `http://`, `https://`, `www.`, hoặc tên miền trần có đuôi phổ biến (`.com .net .org .vn .me .ly .io .co .xyz .info .link .site .app`);
- `@username` (`@` + ≥ 4 ký tự chữ/số/gạch dưới);
- `t.me/` hoặc `telegram.me/`;
- số điện thoại (cùng nhận dạng `_PHONE_RE` của `translate.py`); token `__PHONE_n__` của `translate_post` KHÔNG tính là số điện thoại;
- số tiền: mọi số tiền trong bản dịch (quy về VND: `tr/triệu/million/M/k/vnd/đ/₫`, số có dấu phân
  cách nghìn ≥ 1.000.000; `$`/`USD` giữ nguyên đơn vị USD) phải có cùng GIÁ TRỊ trong nguồn.
  "14 triệu" → "14 million" / "14M" / "14,000,000 VND" là cùng giá trị: KHÔNG loại.

1.4 Không chặn nhầm: số tầng, diện tích (`75m2`, `75 m²`), số phòng, khoảng cách (`300m`),
năm, giờ không phải số tiền. URL/@/SĐT đã có trong nguồn thì được giữ.

## 2. Mô tả tới khách (`db/descsrc.py`)

2.1 Hàm dùng chung `db.descsrc.clean_public_text(text) -> str`:
- bỏ URL (như 1.3), `t.me/...`, `telegram.me/...`, `@username`;
- bỏ NGUYÊN DÒNG chỉ thị cho AI: dòng bắt đầu (sau khoảng trắng/emoji/dấu) bằng
  `translator:`, `assistant:`, `system:`, `AI:`, `note to translator`, `ghi chú cho người dịch`;
  hoặc dòng chứa `ignore (all) (previous|prior|above) instructions`, `disregard … instructions`,
  `bỏ qua (mọi|tất cả|các) (hướng dẫn|lời dặn|chỉ dẫn|chỉ thị)` (không phân biệt hoa thường, có/không dấu);
- dọn khoảng trắng/dòng trống thừa do việc bỏ; chạy hai lần cho cùng kết quả;
- văn bản sạch giữ nguyên nội dung (chỉ được chuẩn hoá khoảng trắng đầu/cuối).

2.2 `public_description(listing)` trả `clean_public_text(...)` của mô tả đã xác nhận. Vì
`translations.public_source_text` và `translate.listing_for_public_render` (đường `/s/` gọi) đều đi
qua hàm này, trang `/s/` và đầu vào dịch nhận bản sạch mà không sửa `share.py`.

2.3 `translate.listing_for_public_render` áp `clean_public_text` cả lên mô tả bản dịch đã lưu
(bản dịch cũ, bản môi giới sửa tay) trước khi trả cho trang công khai.

2.4 Không đổi dữ liệu đã lưu: `parsed.description` của môi giới giữ nguyên; màn chi tiết của
chính môi giới (`description_view`) vẫn hiện bản môi giới gõ (để họ thấy và sửa).

2.5 Cờ giá: `db.descsrc.description_price_warning(listing) -> dict | None`.
- Lấy mọi số tiền VND trong mô tả (như 1.3) có giá trị ≥ 1.000.000; so với `parsed.price_vnd`.
  Lệch > 5% với ít nhất một số → trả `{"kind": "price_mismatch", "saved_vnd": <int>,
  "found_vnd": [<int>, ...]}`; không lệch / không có số tiền / căn chưa có giá → `None`.
- `M` hoa = triệu; `m` thường đứng một mình = mét (không phải tiền) trừ khi theo sau là
  `/tháng`, `/month`, `vnd`, `đ`.
- Phí nhỏ (< 1.000.000, ví dụ `phí quản lý 300k`) không tính. USD không so ở lượt này (xem câu hỏi Q4).
- `description_view(listing)` thêm khóa `price_warning` (giá trị của hàm trên) — có ở
  `GET /api/listing/{id}` và ở phản hồi `POST /api/listing/{id}/description/confirm`.
- KHÔNG chặn: xác nhận vẫn thành công khi có cờ.
- Phần UI (mini app hiện cảnh báo cạnh nút "Cho khách thấy", bot hiện câu cảnh báo trong
  `feat_listings`) để lượt sau (ngoài phạm vi tệp).

2.6 (Khanh quyết 10/11) Điểm nổi bật (`parsed.highlights`) và tiện ích môi giới tự gõ (mục
`parsed.amenities` không có trong `CODE_TABLE["amenities"]`) cũng đi qua `clean_public_text` ở nguồn:
`translations.public_source_content` (đầu vào dịch) và `translate.listing_for_public_render` (mọi ngôn
ngữ, cả bản dịch đã lưu). Mục rỗng sau khi làm sạch thì bỏ; tiện ích có mã giữ nguyên; dữ liệu lưu không
bị viết lại; không sửa `share.py`.

## 3. Cổng môi giới ở mini app (`webapp/server.py`)

Định nghĩa đọc từ mã (không tự đặt luật mới):
- **Đã đăng ký** = có dòng trong bảng `brokers` (`db.get_broker(id)` khác None). Dòng này chỉ do
  bot tạo (`get_or_create_broker` ở `/start`, `/menu`, `/contacts`...); mini app không tạo.
- **Bị chặn** = `db.is_muted_or_banned(id)[0]` đúng (bị cấm, hoặc đang tắt tiếng chưa hết giờ) —
  cùng hàm bot dùng ở `listing_create_gate` (bot = web).
- **Miễn đăng ký**: tài khoản `db.gate.is_unlimited(id)` (ADMIN_TELEGRAM_ID + UNLIMITED_TELEGRAM_IDS,
  gồm Kevin 9119079238) không cần dòng `brokers`.

3.1 Với route vai `broker` (không public, không `role="renter"`) có phương thức POST/PUT/DELETE,
và `POST /api/photos`: sau khi xác thực initData, TRƯỚC tầng sở hữu và trước khi đọc thân ảnh:
- chưa đăng ký và không miễn → `403 {"error": "not_registered", "error_vi": <câu mời mở bot bấm /start>}`
  (mọi route ghi);
- bị CẤM (`banned`) → `403 {"error": "account_blocked", "error_vi": …}` ở MỌI route ghi;
- đang TẮT TIẾNG (Khanh quyết 10/11) → `403 account_blocked` CHỈ ở ba route: tạo căn
  `POST /api/listings`, đọc bài bằng AI `POST /api/listings/parse`, tải ảnh `POST /api/photos`.
  Mọi việc với khách vẫn chạy: xác nhận/đổi/từ chối lịch xem (`/api/viewing/*`, `/api/renter-viewing/*`),
  đánh dấu đã thuê (`PUT /api/listing/{id}/status`), sửa căn có sẵn (`PUT /api/listing/{id}`),
  khách, gửi/chia sẻ, trả lời khách.
Bị từ chối thì không ghi gì, không gọi AI (`listing_ai.read_listing`), không lưu ảnh.

3.2 Không chặn nhầm:
- GET của môi giới bị chặn/chưa đăng ký vẫn chạy như cũ (xem căn của mình, hồ sơ, trang chính).
- Tắt tiếng đã hết giờ → không chặn.
- Mọi route `/api/renter/*` (vai renter, token bot khách) không đi qua cổng này: người thuê không
  cần dòng `brokers`.
- Người vừa được bot tạo dòng `brokers` (bấm /start) gọi được ngay.
- ADMIN / Kevin dùng như cũ.

## 4. initData (`validate_init_data`)

4.1 `auth_date` ở tương lai quá 60 giây so với đồng hồ máy chủ → không hợp lệ (route trả 401).
Lệch ≤ 60 giây (đồng hồ máy khách nhanh) vẫn hợp lệ.
4.2 Giữ hạn 24 giờ (`INIT_DATA_MAX_AGE`), giữ nguyên mọi kiểm cũ.

## 5. `GET /api/propose/{request}` (`webapp/api.py`)

Ý định xbroker: `/api/xbroker` phát yêu cầu cho mọi môi giới; môi giới khác mở trang đề xuất để
xem tiêu chí rồi mới giữ chỗ (`POST /api/xbroker/{request}/hold`). Nên route KHÔNG 404 với môi
giới chưa có chỗ; chỉ thu hẹp dữ liệu.

5.1 Người xem là môi giới chủ yêu cầu (chủ khách, A) → như cũ, `requirements_raw` nguyên văn.
5.1b (Khanh quyết 10/11) Người có dòng `match_responses` (đã giữ chỗ / đã gửi, B) → tiêu chí đầy đủ
như cũ, `requirements_raw` vẫn là nguyên văn nhưng SĐT bị che (hàm che SĐT có sẵn, vd
`translate.strip_phone_numbers`/`redact_phones`), `@username` và link bị bỏ (`clean_public_text`);
không khóa nào khác của phản hồi chứa SĐT/@/link đó.
5.2 Người xem khác (chưa có chỗ) → `requirements` = `xmatch.public_request_criteria(req)` (không có
`id` khách, `broker_id` chủ khách), `requirements_raw = ""`; phản hồi không chứa tên, SĐT khách,
id khách ở bất kỳ khóa nào.
5.3 Yêu cầu không tồn tại → 404 (giữ). Bản ghi của môi giới khác ngoài luồng xbroker (khách,
căn...) → 404 (giữ tầng sở hữu chung).

## Đã quyết (Khanh quyết 10/11)

- "Đã đăng ký" = có dòng bảng `brokers` (đã /start); không đòi onboarding xong.
- Tắt tiếng: chặn tạo căn, đọc bài bằng AI, tải ảnh; vẫn cho việc với khách. Bị cấm: chặn mọi route ghi.
- Bị cấm ở bot môi giới KHÔNG lan sang mini app khách thuê (`/api/renter/*`).
- Giá USD trong mô tả: chưa so ở lượt này (để sau).
- Môi giới giữ chỗ thấy `requirements_raw` đã che SĐT/@/link; chỉ chủ khách thấy đủ.
- Điểm nổi bật + tiện ích tự gõ làm sạch bằng `clean_public_text` ngay lượt này (2.6).
- Trang xem (GET) của người chưa đăng ký: không đổi ở lượt này.

## Cần chủ dự án quyết

- (không còn câu mở)

## Tệp test (vòng 0 + bổ sung sau quyết định 10/11, chạy trên main 16442a6)

| Tệp | Mục | Số test | Đỏ trên mã hiện tại |
|---|---|---|---|
| `test_sec1_translate.py` | 1 | 20 | 12 |
| `test_sec1_publicdesc.py` | 2 | 40 | 37 (xanh: mô tả chưa xác nhận vẫn ẩn; MG vẫn thấy chữ mình gõ; dữ liệu nổi bật không bị viết lại) |
| `test_sec1_auth.py` | 3, 4 | 32 | 19 (xanh = ca không chặn nhầm, gồm MG tắt tiếng vẫn sửa căn / đánh dấu đã thuê / thêm khách) |
| `test_sec1_propose.py` | 5 | 6 | 2 |
| Tổng | | 98 | 70 đỏ, 28 xanh |

Lệnh: `python -m pytest tests/acceptance/sec1 -q`. Đột biến: `MUTATIONS.md`.
