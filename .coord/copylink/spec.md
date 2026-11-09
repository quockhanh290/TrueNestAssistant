# COPYLINK — nút "Sao chép link" ở chi tiết căn (mini app)

Chủ dự án quyết 08/11: chi tiết căn có nút "Sao chép link" trong nhóm dòng Sửa thông tin / Bài
đăng (dưới khối liên hệ, theo POLISH 4/11), không phải nút đáy. Nút đáy giữ nguyên
"Gửi cho khách" + "Hẹn xem". Bấm → chép link trang công khai `/s/<token>` của căn vào bộ nhớ tạm
để môi giới dán Zalo/WhatsApp, báo "Đã chép link" + rung thành công.

Mốc: e7a5240. Test chấp nhận: `tests/test_copylink.py` (Opus viết, Codex/Sonnet không sửa).

## 0. Hiện trạng đã đọc (đo trên e7a5240)

- `POST /api/share` (`webapp/server.py`, `api.create_share`) → `send_rules.prepare_send`: **mỗi lần
  gọi tạo một dòng `share_pages` mới**, trừ khi gửi kèm `session_token` của đúng trang đó.
- Hạn mức Free (`db/gate.py: send_quota_refusal`) = đếm số dòng `share_pages` của môi giới tạo
  trong tháng (giờ VN), trần `FREE_SENDS_PER_MONTH` = 10. Luật chủ dự án 30/10: "một lượt = một
  trang chia sẻ mới, trang huỷ vẫn tính".
- Đường "Gửi cho khách → không chọn khách" (`pages-more.js`, `data-client-none`) đã gọi
  `createShare({listing_ids, lang:'vi'})`: trang không khách, tiếng Việt.
- `send_refusal` báo căn nháp/đã thuê bằng câu sai "Khách hoặc tin không còn nữa." (kind
  `not_found`) — lượt này không sửa hàm đó (đường gửi khách), chỉ không dùng câu đó cho nút mới.
- Lớp nền tảng đã có `PF.copyText(text) → Promise<boolean>` (clipboard API, lùi về
  `execCommand('copy')`), `PF.haptic.tap/success/error`, `UI.toast`, `UI.sheet`. Icon `I.link` có sẵn.
- Trang công khai hết hạn sau `SHARE_TTL_DAYS` = 30 ngày.

## 1. Quyết định (đề xuất; ★ = cần chủ dự án duyệt)

**(a) Dùng lại link, không tạo mới mỗi lần.** ★
Bấm chép → máy chủ tìm trang chia sẻ **gần nhất** (created_at lớn nhất) của chính môi giới thoả
tất cả: `client_id` rỗng, `listing_ids` đúng `[căn này]` (một căn), `lang = 'vi'`, chưa huỷ, còn
hạn **≥ 7 ngày**. Có → trả lại token đó (`reused: true`), không ghi gì. Không có → tạo trang mới
(không khách, 1 căn, vi, 30 ngày) và trả `reused: false`.
Lý do: hạn mức Free đếm theo số trang; tạo mới mỗi lần thì môi giới bấm 3 lần mất 3/10 lượt và
link dán ở Zalo hôm qua vẫn khác link hôm nay. Trang tạo từ "Gửi cho khách → không chọn khách"
cùng hình dạng nên cũng được dùng lại. Ngưỡng 7 ngày: link dán vào nhóm Zalo phải sống đủ lâu;
còn < 7 ngày thì tạo trang mới. Phương án khác: luôn tạo mới (đơn giản, nhưng đốt hạn mức).

**(b) Có tính vào lượt gửi Free — chỉ khi tạo trang mới.** ★
Trang mới = 1 lượt (đúng luật 30/10, không đổi `send_quota_refusal`). Dùng lại = 0 lượt.
Free đã hết 10 lượt: nếu có trang dùng lại được thì vẫn trả link (giống `prepare_send` đang miễn
khi dùng lại trang); không có thì 402 `send_quota_exhausted` kèm câu hạn mức sẵn có.
Phương án khác: chép link không bao giờ tính → phải gắn cờ trang "chép link" và loại khỏi phép
đếm; mở lỗ hổng gửi không giới hạn qua Zalo nên không đề xuất.

**(c) Ngôn ngữ trang `/s/`: luôn `vi`.** ★
Không có khách nên không có ngôn ngữ khách; trang `/s/` đã có nút đổi ngôn ngữ. Không thêm ô chọn
ngôn ngữ trên nút (giữ 1 chạm). Phương án khác: dùng ngôn ngữ bài đăng gần nhất của căn.

**(d) Căn chưa gửi được: dòng vẫn hiện, bấm thì báo lý do.** ★
Luật nằm ở máy chủ, giao diện không tự tính. Thứ tự kiểm (dừng ở lỗi đầu tiên), không tạo trang:
1. Không phải căn của mình / không có / đã xoá → 404 `not_found`.
2. Trạng thái ngoài `SENDABLE_STATUSES` (`submitted`, `uncertain`, `active`) → 400 `not_sendable`,
   câu theo trạng thái: nháp/thiếu tin (`draft`, `pending_info`) — có chữ "nháp" và hướng dẫn điền
   đủ thông tin; đã thuê/đặt cọc (`rented`, `deposited`, `negotiating`) — có chữ "thuê"/"cọc"; hết
   hạn (`expired`) — có chữ "hết hạn". Kể cả khi căn đã có trang cũ còn hạn: không trả link căn
   đã thuê.
3. Chưa có giá → 400 `no_price` (câu sẵn có "chưa có giá"). Chưa có ảnh → 400 `no_photo` (câu sẵn
   có `photo_rules.REASON_MESSAGES["no_photo"]`).
4. Hết hạn mức (mục b) → 402.
5. Máy chủ chưa có `WEBAPP_URL` https → 503 `no_public_url`, câu "Chưa có địa chỉ trang công khai".
Lý do hiện dòng: bố cục ổn định, môi giới biết vì sao chưa chép được và biết phải sửa gì.
Phương án khác: ẩn dòng khi căn không gửi được (gọn hơn, nhưng im lặng). `uncertain` vẫn chép
được (đúng luật gửi hiện tại).

**(e) Đường lùi khi không chép tự động được.** (điều phối tự áp)
`PF.copyText` trả `false` → mở `UI.sheet('Link của căn')` có ô `<input readonly>` chứa link,
tự chọn hết chữ, dòng gợi ý "Nhấn giữ để sao chép", rung `error`. Không đụng `navigator.clipboard`
ngoài `platform.js`.

## 2. Máy chủ

- Luật nằm trong **một hàm dùng chung** `db/copylink.py: listing_link(broker_id, listing_id, *,
  path=None)` (tệp mới) để bot dùng lại sau này (luật bot = web). Trả
  `{"ok": True, "token", "url", "reused", "lang": "vi"}` hoặc `{"ok": False, "refusal": {kind,
  text_vi}}`. Dùng `gate.usable_listing`, `matching.is_sendable`, `gate.send_quota_refusal`,
  `share.create_share_page`, `send_rules.public_base_url/share_links`; không sửa các hàm đó.
- `webapp/api.py: listing_link(broker_id, listing_id)` bọc mỏng: map kind → mã HTTP (404/400/402/
  503), body lỗi `{"error": kind, "error_vi": text_vi}`; thành công 200
  `{"token", "url", "reused", "lang"}`. `url` = `<WEBAPP_URL>/s/<token>`.
- `webapp/server.py`: `Route("POST", "/api/listing/{listing}/link", ..., idempotent=True)`.
- Không đổi `create_share`, `prepare_send`, `send_refusal`, `webapp/share.py`, route `/s/`,
  `renter_*`. Không ghi `sent_listings` của khách nào, không đổi trạng thái khách.

## 3. Giao diện (`webapp/static/v2/`)

- `api2.js`: `listingLink: function (id, key) { return request('POST', '/api/listing/' +
  encodeURIComponent(id) + '/link', null, {}, { 'Idempotency-Key': key || newKey() }); }`.
- `pages-listings.js`, `renderDetail`, nhóm `tn-detail-work`: thêm dòng **sau dòng "Bài đăng"**:
  `<button type="button" class="tn-r" data-copy-link>` + `I.link(22)` + `<b>Sao chép link</b>` +
  `<small>Dán vào Zalo, WhatsApp</small>`; không có `›` (hành động, không điều hướng).
- Bấm (trong bộ nghe click sẵn có của `body`): chặn bấm đôi bằng cờ bận; `PF.haptic.tap()` →
  `API.listingLink(id)` → `PF.copyText(r.url)`; `true` → `PF.haptic.success()` +
  `UI.toast('Đã chép link')`; `false` → sheet đường lùi (mục e). Lỗi API → `PF.haptic.error()` +
  `UI.toast(UI.errorText(e))` (401 do lớp chung báo hết phiên).
- `buttons()` không đổi: `main` = "Gửi cho khách", `secondary` = "Hẹn xem".
- Không mã hex, không `fetch(`, không `window.Telegram`, không `navigator.clipboard`, không
  `location` trong `pages-listings.js`. Màu chỉ qua token sẵn có.
- Bốn trạng thái: màn chi tiết đã có tải/rỗng/lỗi/401; nút mới chỉ thêm trạng thái bận + lỗi.
- Đếm chạm: Quản lý căn → dòng căn → chi tiết có dòng Sao chép link = 2 chạm (đạt P1).
  Cập nhật bản đồ trang trong `docs/design/` (thêm một hành động ở chi tiết căn).

## 4. Cổng kiểm

1. `python -m pytest tests/test_copylink.py -q` xanh hết.
2. `python -m pytest tests/test_send_parity.py tests/acceptance/planrules -q` không đỏ mới.
3. Quét `#[0-9a-fA-F]{3,6}`, `fetch(`, `window.Telegram`, `navigator.clipboard` trong tệp giao diện đã sửa.
4. Ảnh 390px chi tiết căn (sáng + tối) thấy dòng Sao chép link trong nhóm Sửa/Bài đăng; ảnh sheet
   đường lùi. Thử máy thật: bấm → dán vào Zalo/WhatsApp ra đúng link `/s/`.

## 5. Ngoài phạm vi

Nút chép link trên bot; chọn ngôn ngữ link; link nhiều căn; thống kê lượt mở link chép.
