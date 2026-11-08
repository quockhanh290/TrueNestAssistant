# CXTHUMB — ảnh thu nhỏ thật trên màn "Cần xem" (Opus, vòng 0, 08/11/2026)

Gốc: main `91ef1b2`, cây `D:\TrueNest\TrueNestCXT` nhánh `canxemthumb`. Quyết định: Khanh 8/11 (mở rộng URL ký
`/api/tgphoto` của PHOTOINV, kiểm chủ ở máy chủ). Mẫu: `UI/mock-canxem-2026-11-07/` (list: ô ảnh 1:1 + huy hiệu
loại; detail-*: lưới ảnh). Test chấp nhận (R21, không sửa/skip): `tests/acceptance/cxthumb/test_cxthumb.py`

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/cxthumb -q -p no:cacheprovider

Trên main: 23 test, 20 đỏ (thiếu trường `thumb`/`thumbs`, trang chưa có `<img>`), 3 xanh (`test_guard_*`,
`test_control_*`, `test_page_stays_on_the_api_layer`).

## 1. Hiện trạng đo được (đọc code)
- `review_queue._item` (dòng 68) trả `photo_count` nhưng không ảnh; `get_item` (212) chép đúng dòng của danh sách.
- `pages-canxem.js:listRow` luôn vẽ ô icon `tn-th--none`. Ảnh đang giữ chỉ là `telegram_file_id` trong
  `paste_drafts.photo_file_ids` / `paste_photo_holds.photo_file_ids`; căn nháp có `photos` dạng entry (PHOTOINV).
- URL tạm hiện có: `photo_store.broker_photo_url(listing, entry, broker, token)` → `/api/tgphoto/<body>.<sig>`,
  HMAC theo bot token, hạn 1 giờ; `server._broker_tgphoto` kiểm chữ ký → `broker_photo_file` kiểm chủ căn → tải qua
  `photos._get_file_path` + `photos._download_file`, không lưu.

## 2. API (máy kiểm)
- Mỗi mục của `GET /api/canxem` và `GET /api/canxem/{kind}/{id}` có `thumb`: URL ảnh đầu tiên hoặc `null`.
  Chi tiết thêm `thumbs`: mọi ảnh theo đúng thứ tự giữ (danh sách rỗng `[]` khi 0 ảnh). `thumbs[0]` và `thumb`
  là cùng một ảnh; danh sách và chi tiết cho cùng một ảnh (chuỗi URL có thể khác vì hạn ký theo giây).
- Nguồn ảnh theo loại:
  | kind | Ảnh |
  |---|---|
  | `hold`, `photohold` | `paste_drafts.photo_file_ids` |
  | `stray` | `paste_photo_holds.photo_file_ids` |
  | `dup` (held_kind `paste_draft`) | ảnh của bài giữ (tin MỚI), không bao giờ ảnh của căn cũ |
  | `dup` (held_kind `listing`), `draft` | entry của căn nháp: có `web_url` thì dùng ảnh đã lưu (`photos.thumb_url`), không thì `broker_photo_url` y như `listing_summary_fields` |
- `old` trong chi tiết `dup` chỉ được có ảnh khi căn/bài cũ là của chính môi giới (`_old_record` đã lọc).
  Căn của môi giới khác: không URL nào trong phản hồi trỏ tới ảnh của họ, máy chủ không gọi Telegram cho ảnh đó.
- Mục 0 ảnh: `thumb = null`, trang giữ ô icon như hôm nay.
- `review_queue.list_items/get_item` nhận thêm `photo_token=None`; không có token (bot, dòng Hôm nay) thì `thumb`
  vẫn có khoá nhưng `null`. Route web trong `server.py` truyền `photo_token=BOT_TOKEN` như các route khác.
- Phản hồi không chứa bot token, không chứa `telegram_file_id` thô (kể cả trong phần body base64 của token).

## 3. Token và luật quyền (giữ một đường `/api/tgphoto/`)
- Thêm hàm ký cho ảnh đang giữ, ví dụ `photo_store.held_photo_url(kind, raw_id, index, broker_id, bot_token,
  now=None)`; payload `{"k": kind, "i": raw_id, "n": index, "u": broker, "x": hạn}`, cùng khoá HMAC, cùng hạn
  `BROKER_PHOTO_TTL` (1 giờ). Payload cũ `{l,e,u,x}` của căn giữ nguyên byte-for-byte (URL PHOTOINV không đổi).
- `_broker_tgphoto` theo thứ tự: (1) kiểm chữ ký + hạn trước mọi truy cập DB/Telegram — sai một ký tự ở chữ ký
  hoặc payload, chuỗi rác, quá hạn → 404/410; (2) đọc lại bản ghi theo `k`+`i` NGAY LÚC PHỤC VỤ: phải còn,
  `broker_id == u`, `expires_at > now`, chỉ số `n` còn trong danh sách ảnh; sai bất kỳ → 404 (403 cũng nhận),
  không gọi Telegram; (3) tải qua `photos._get_file_path`/`_download_file` (test giả lập đúng hai hàm này).
- Hệ quả test ghim: mục bị xoá, hết hạn, đã Huỷ trên màn, hoặc chuyển sang môi giới khác SAU khi đã lấy URL → URL
  bị từ chối. Môi giới khác: danh sách rỗng, chi tiết 404 và phản hồi không chứa URL ảnh của chủ.
- `<img>` không gửi initData: URL ký tự đủ quyền, không cần đăng nhập; vì thế bước (2) là chốt chặn duy nhất.

## 4. Lỗi tải ảnh → rơi về icon
- Telegram không trả file (file_id hỏng/xoá) → 404/410/502/503, không 500; bản ghi giữ nguyên `photo_file_ids`.
- Trang: `<img>` có `onerror` (hoặc `addEventListener('error')`) thay ảnh bằng ô icon loại (`tn-th--none` + `UI.ICON`),
  giống `ui2.js:744`. Chi tiết vẽ lưới ảnh từ `thumbs` (mẫu detail-*), ảnh lỗi thì bỏ ô đó.
- Huy hiệu loại nhỏ trên ảnh (mẫu `tbadge`) nên có để không mất thông tin "loại"; không bắt buộc bởi test.

## 5. Không lưu ảnh
- Xem ảnh thu nhỏ KHÔNG tải về đĩa, không đẩy R2, không gọi `photo_store.store_new_photos/schedule_new_photos`,
  không sửa bản ghi (test ghi lại các hàm lưu của `photos`/`photo_store` phải bằng 0 lần gọi). Lưu ảnh vẫn chỉ đi
  đường PHOTOINV (lúc nhận ảnh của căn). Header `Cache-Control: private` như hiện tại.

## 6. Tệp coder được sửa
`photo_store.py` (ký/kiểm payload ảnh giữ + hàm đọc file id theo kind), `webapp/server.py` (`_broker_tgphoto` rẽ
nhánh, truyền `photo_token` cho route canxem), `webapp/api_canxem.py` (nhận/truyền `photo_token`), `review_queue.py`
(`thumb`/`thumbs`), `webapp/static/v2/pages-canxem.js` (`<img>` + đường lùi). CSS: ưu tiên lớp có sẵn `tn-th`;
cần thêm thì hỏi điều phối trước khi sửa `app2.css` (tệp phiên redesign). Không đụng `api2.js` (đã có `canxem*`),
không `fetch(`, không hex, không `window.Telegram`/`location`.

## 7. Test cũ phải giữ xanh / có thể đổi hành vi
- Phải xanh nguyên: `tests/acceptance/photoinv/test_photoinv_web.py` (đặc biệt
  `test_other_broker_cannot_get_or_forge_the_temporary_url`, `test_temporary_url_expires`,
  `test_share_page_never_uses_the_temporary_url`), `tests/acceptance/canxem/` (50 test).
- Có thể đổi: test nào so khớp đúng tập khoá của mục Cần xem (không tìm thấy test như vậy khi đo 08/11); test đọc
  HTML dòng danh sách tìm `tn-th--none` cho MỌI dòng (không thấy trong canxem; Sonnet kiểm lại bằng grep trước khi
  nộp). Trang `/s/` công khai không bao giờ dùng URL tạm (giữ luật PHOTOINV).

## 8. Chưa ai kiểm
- Ảnh thật trên Telegram máy thật (tốc độ khi danh sách 10+ mục, mỗi ảnh một lượt getFile) — chưa đo; nếu chậm,
  cân nhắc `loading="lazy"` (không bắt buộc).
- File id Telegram của ảnh giữ có thể hết hạn tải sau thời gian dài — chưa có số; đường lùi icon phủ trường hợp này.
