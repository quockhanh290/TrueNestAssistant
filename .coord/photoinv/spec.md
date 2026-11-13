# PHOTOINV — đặc tả vòng 0 (5/11/2026)

Nguồn quyết định: memory `project-photoinv-decision-04-11.md` (Khanh chọn bằng popup 4/11) và
`.coord/photoinv/NOTE-for-clientflow.md` (A3 SALEFIX gộp vào đây). Mốc main: `0750939`.
Test chấp nhận: `tests/acceptance/photoinv/` (cây vòng 0: `D:/TrueNest/TrueNestPHI`, chưa commit).
Luật Codex: `D:\TrueNest\codex_rules.md` (R1–R26). Không sửa, đổi tên, bỏ qua hay xfail test trong
thư mục này (R21). Giao **sau khi TRIALFIX lên main** (cùng sửa `feat_intake.py`).

## 0. Gốc lỗi (đã xác minh trên main)
- Ảnh chỉ được tải về trong `_try_final_submit` (feat_intake.py ~1849–1866) và nhánh ảnh bổ sung
  khi tin đã `submitted` (~3430). Nháp (`status='draft'`, đang chờ bấm Lưu) không bao giờ có
  `web_url`, không có mã băm. Đo bằng test: album forward 3 ảnh → nháp, 0 lần gọi Telegram; bấm
  Lưu → 3 getFile + 3 tải, 3 `web_url` `/media/...`, 3 mã băm.
- Mini app: `listing_summary` (webapp/api.py ~100) trả `photos[].web_url = None` → form hiện
  "Ảnh Telegram chưa có URL web" (pages-forms.js:329). Khách: `renter_offers._photo_urls` chỉ đọc
  `web_url` → "Chưa có ảnh" (A3 SALEFIX).

## 1. Lưu ảnh ngay khi nhận (bắt buộc)
1. Một hàm dùng chung (đề xuất `photo_store.store_new_photos(listing_id)` hoặc đặt trong
   feat_intake), chạy nền, **không nhắn môi giới**: với mỗi entry có `telegram_file_id`, chưa có
   `web_url`, chưa từng thử và không đang chạy → `photos.upload_photo` (getFile → tải → dhash/phash
   → lưu kho riêng `/media/`) → `listing_photos.set_web_url` trên đúng entry id →
   `db.add_photo_hash(listing_id, url, dhash, phash)`. Dùng lại code có sẵn, chỉ dời thời điểm.
2. Gọi ngay sau MỌI chỗ ghi `telegram_file_id` vào một tin (mọi trạng thái, kể cả `draft`):
   - feat_intake: tạo nháp từ bộ gom (~1543, cả gõ tay lẫn forward), `_append_to_album_target`
     (~153), `kept_paste_callback` (~469), `_route_forward_loose` (~958), `stray_confirm_yes`
     (~1236), `_handle_confirm_photo` (~2815), nhánh ảnh bổ sung (~3436);
   - write_core.attach_photos (~146; feat_listings.py:819 cũng gọi);
   - feat_listings._commit_addphotos đã tải ngay (giữ nguyên, đi qua cùng hàm nếu gộp được).
   Codex liệt kê lại bằng `grep -n "telegram_file_id=" feat_intake.py write_core.py feat_listings.py`
   và ghi trong báo cáo chỗ nào gọi hàm mới.
3. **Mỗi ảnh tải + băm đúng một lần.** Lưu (`_try_final_submit` → `_upload_photos_and_check_dups`)
   không tải lại ảnh đã có `web_url`; nếu việc tải lúc nhận còn đang chạy thì chờ nó xong (không
   chạy song song lần hai). Chỉ ảnh đã thử mà lỗi (không có `web_url`) mới được thử lại một lần lúc
   Lưu. Mốc chạy song song nằm trong bộ nhớ tiến trình bot là đủ (một bot duy nhất).
4. Tải lỗi: giữ nguyên entry với `telegram_file_id`, `web_url` để trống, không giảm số ảnh, Lưu vẫn
   chạy. Không lưu khoá `telegram:<file_id>` vào `photo_urls`.
5. Tin nhắn "Đang lưu N ảnh..." / "Đã up xong" lúc Lưu: chỉ tính ảnh thật sự tải ở bước Lưu; nếu
   tất cả đã có sẵn thì không gửi (mặc định, xem câu hỏi Q3).

## 2. Báo trùng ảnh (đề xuất điều phối — CHỜ DUYỆT, Q1)
- Mã băm tính sớm (mục 1), nhưng câu "Ảnh trong tin mới giống với ảnh trong tin ..." vẫn chỉ gửi
  **sau khi Lưu** như hiện nay, đúng một lần, dùng mã băm đã lưu (không tải lại).
- Vì nháp giờ có mã băm: bước dò trùng của bot (vòng lặp trong `_upload_photos_and_check_dups`,
  chỗ đang lọc `broker_id`) bỏ qua tin `status='draft'` — nháp chưa lưu không bao giờ là "tin cũ".
  **Không** đặt luật này trong `db.find_photos_by_hash`: đã thử, làm đỏ
  `tests/test_listing_create_parity.py::test_failed_upload_stores_hash_and_later_scan_finds_it`
  (fixture tạo tin mặc định `draft`). `pending_info` vẫn tính. Tin `deleted` hiện vẫn được so —
  giữ nguyên, không thuộc lượt này.

## 3. Ảnh tạm qua máy chủ cho mini app (bắt buộc)
1. Khi một entry chưa có `web_url` mà có `telegram_file_id`, câu trả lời API **của chủ căn** đặt
   một URL tạm vào chính `photos[].web_url` và `photos[].thumbnail` (và vì thế vào `photo_urls`,
   `photo_thumb_urls`) → **không sửa** `webapp/static/v2/forms.js`, `pages-forms.js`, `app2.css`.
   Áp cho `GET /api/listing/{id}` và `GET /api/listings`. Các đường trả tin của người khác
   (ghép khách, đề xuất, chia sẻ) **không** có URL tạm — cần truyền người xem vào, đừng đặt URL tạm
   trong `listing_summary` cho mọi người gọi.
2. URL tạm là một đường GET của máy chủ webapp (ví dụ `/api/tgphoto/<mã ký>`), vì `<img src>` không
   gửi được header `X-Telegram-Init-Data`. Mã ký HMAC-SHA256 bằng khoá dẫn từ token bot ở máy chủ,
   gồm listing id, entry id, id người xem (đã xác thực initData lúc gọi API), hạn dùng
   (≤ 24 giờ, đề xuất 1 giờ). Không chứa token bot; không thể đoán (phần ký ≥ 16 ký tự).
3. Khi trình duyệt gọi: kiểm chữ ký và hạn **trước** mọi lời gọi Telegram (sai → 403/404, không gọi
   Telegram); đọc lại tin, kiểm người xem trong mã ký vẫn là chủ tin và entry vẫn tồn tại (sai → 404);
   rồi máy chủ tự getFile + tải bằng token của mình, trả bytes `image/*`,
   `Cache-Control: private`. Telegram lỗi → 404/502, không 500, không đụng dữ liệu tin.
4. URL tạm không bao giờ được lưu vào `web_url`/`photo_urls` trong DB (form chỉ gửi ảnh mới không
   có id, và `is_public_photo_url` vẫn từ chối đường này — giữ nguyên hai lớp chặn).
5. Trang công khai `/s/` (share.py ~258), tin gửi khách, bài đăng, bot khách thuê **không** dùng URL
   tạm. Đường lấy ảnh tạm theo quyền khách thuê (khách chỉ xem căn trong đề xuất của mình) — không
   làm ở lượt này, xem Q2.
6. Trường hợp đặc biệt khung C (chưa có nguồn): thời gian tồn tại của `file_id`, giới hạn tải 20 MB
   của Bot API — ảnh album thường < 1 MB; vượt thì trả 502.

## 4. A3 SALEFIX (gộp)
Sau mục 1, ảnh forward đã có `web_url` ngay → `/offers`, so sánh, `/debrief`, `/s/` thấy ảnh mà
không cần sửa mã luồng khách; form môi giới không còn chữ "Ảnh Telegram chưa có URL web" khi ảnh
đã tải (mục 1) hoặc đang chờ (mục 3). Test `test_forwarded_album_draft_gets_web_url_without_save`
kiểm cả `renter_offers._photo_urls`.

## 5. Ảnh mồ côi (để lượt sau — ghi rõ)
Nháp bị bỏ giờ để lại tệp trong `PHOTO_DIR` và mã băm trong DB. Lượt sau (PHOTOGC): script dọn tệp
`/media/` không còn entry nào trỏ tới và nháp quá N ngày (đề xuất 30), chạy khô trước, đếm tệp, kiểm
sao lưu trước khi xoá (luật 26/10). Lượt này chỉ cần không làm tăng ảnh mồ côi ngoài nháp bị bỏ.
Ảnh trong nháp dán (`paste_drafts`, ảnh lẻ chờ chọn) chưa thuộc một tin nên chưa tải ở lượt này
(Q4).

## 6. Test chấp nhận (`tests/acceptance/photoinv/`, 16 test)
Giả Telegram ở một chỗ duy nhất: `urllib.request.urlopen` (getFile GET/POST + tải tệp); mọi URL
khác bị chặn. Máy chủ webapp thật trên 127.0.0.1 cổng 0 (demo auth). Không gọi mạng.
- `test_photoinv_receipt.py`: album forward → nháp có `web_url` không cần Lưu; gõ tay + ảnh → như
  trên; ảnh gửi thêm khi đang chờ Lưu; Lưu sau đó không tải lại (1 lần/ảnh, 3 tệp); tải lỗi giữ
  file_id; CONTROL bấm Lưu ngay vẫn 1 lần/ảnh.
- `test_photoinv_web.py`: chủ căn thấy ảnh tạm (bytes thật, máy chủ tự gọi Telegram, không lưu
  URL tạm, `/api/listings` cũng có); người khác 404 + URL bị sửa/trỏ sang tin khác bị chặn trước khi
  gọi Telegram; hết hạn sau 25 giờ; Telegram mất ảnh → lỗi sạch; `/s/` không có URL tạm;
  CONTROL ảnh đã lưu giữ URL; CONTROL người khác 404.
- `test_photoinv_dupnotice.py` (theo mục 2, chờ duyệt): không báo trùng khi còn nháp, báo đúng một
  lần sau Lưu; CONTROL báo trùng lúc Lưu; nháp không là "tin cũ".
Chạy: `TEMP=C:/tmp/photoinv python -m pytest -q tests/acceptance/photoinv` (BOT_DB_PATH do
test_flows đặt trong TEMP; PHOTO_DIR tạm mỗi test).
Đo 5/11 trên `0750939`: 12 đỏ (đúng lý do: không có web_url trước Lưu / API trả web_url None /
bước dò trùng chọn nháp), 4 CONTROL xanh. Bản nháp thử (vứt đi, không giữ) sửa feat_intake +
webapp/api.py + webapp/server.py: 16/16 xanh; 212 test cũ liên quan (dò trùng, addphoto,
listing_summary) không thêm lỗi so với main (lỗi thu thập `intake2/test_intake_r7_extra.py` do
thiếu corpus.json chưa track trong cây phụ, có sẵn). Bản thử cũng cho thấy hai bẫy: (a) hai lần
gọi lưu-lúc-nhận chồng nhau tải trùng ảnh — cần mốc "đang chạy/đã thử" theo entry id; (b) test
`test_photo_added_to_waiting_draft_is_stored_at_once` đỏ nếu quên gọi ở `_handle_confirm_photo`.

## 7. Cổng kiểm khi nộp
- 16/16 xanh; bộ test cũ nhắc tệp đã sửa (R26) không thêm lỗi so với mốc main.
- Tìm `window.Telegram|fetch(` không đổi; `forms.js`, `pages-forms.js`, `app2.css` không có trong diff.
- Token bot không xuất hiện trong bất kỳ câu trả lời API nào (test đã kiểm).
- Thử máy thật: forward album thật qua tài khoản thử (scripts/dev/tgtrial) → mở nháp trong mini app
  thấy ảnh; đếm `photo_hashes` = số ảnh; log bot không có hai lần tải cùng file_id.

## 8. Câu hỏi cho chủ dự án
- Q1. Báo trùng ảnh vẫn chờ tới lúc Lưu (đề xuất), hay báo ngay khi nháp có mã băm?
- Q2. Khách thuê có cần ảnh tạm (khi tải lỗi) với quyền "chỉ căn trong đề xuất của mình", hay
  chấp nhận "Chưa có ảnh" cho ca tải lỗi hiếm?
- Q3. Lúc Lưu, nếu ảnh đã có sẵn thì bỏ hẳn tin "Đang lưu N ảnh / Đã up xong"?
- Q4. Ảnh trong nháp dán / ảnh lẻ chờ chọn (chưa thuộc tin nào) có cần tải sớm không?
- Q5. URL tạm là "ai có link thì xem được tới khi hết hạn" (như `/media/` hiện nay công khai theo
  tên khó đoán). Chấp nhận hạn 1 giờ, hay muốn chặn hẳn theo người xem (phải sửa forms.js để tải
  ảnh bằng header — đụng tệp lượt khác đang sửa)?

## Quyết định Khanh 5/11 (popup) — thay mục 8
- Q1 báo trùng ảnh vẫn lúc Lưu (test dupnotice giữ nguyên).
- Q2 khách thuê không dùng ảnh tạm; ảnh tải lỗi thì "Chưa có ảnh", bot tự thử tải lại.
- Q3 (điều phối): lúc Lưu nếu mọi ảnh đã có web_url thì không gửi tin "Đang lưu N ảnh / Đã up xong".
- Q4 ảnh trong bài dán + ảnh lẻ chờ chọn căn: lượt sau; ảnh lẻ tải ngay khi đã chọn căn.
- Q5 link ảnh tạm có chữ ký, hạn 1 giờ, chỉ sinh cho chủ căn đã đăng nhập; không sửa forms.js.

## Khanh 5/11 (lần 2) — THAY Q2 ở trên, thêm R2
- "Luôn hiện ảnh Telegram trước cho tới khi ảnh lên kho R2 xong": áp cho mini app môi giới VÀ trang đề xuất cho khách thuê (/offers, xem căn trong đề xuất). Ảnh tạm cho khách: link có chữ ký hạn 1 giờ, chỉ sinh cho căn nằm trong đề xuất của chính khách đó (kiểm ở máy chủ). Trang công khai /s/ và web công khai: KHÔNG dùng ảnh tạm.
- Bật R2 làm kho chính cùng lượt: hiện R2_PHOTOS_ENABLED không được start-all bật (photos.py:39) nên ảnh chỉ nằm ở photos/ trên máy, phát qua /media. Lượt này: start-all bật R2_PHOTOS_ENABLED=1; trước khi bật, thử đẩy 1 ảnh để kiểm token (~/.config/truenest/cloudflare_token) — điều phối làm, không in token; đẩy bù ảnh cũ bằng script có --dry-run, sao lưu DB trước, kiểm số ảnh rồi mới ghi web_url mới. Ảnh local giữ nguyên làm dự phòng (không xoá).
- Thứ tự hiển thị: web_url R2 → (nếu chưa có) web_url /media local → ảnh Telegram tạm.

## 9. Chia hai lượt Codex (điều phối 5/11, theo quyết định Khanh lần 2)
Mục 3.5 cũ ("khách thuê không dùng ảnh tạm") và Q2 lần 1 **hết hiệu lực**; thay bằng lượt 2 dưới đây.
Không test PHOTOINV-1 nào mâu thuẫn quyết định mới (test `/s/` không có ảnh tạm vẫn đúng), nên
không sửa test cũ.

### PHOTOINV-1 — lưu ảnh ngay khi nhận + ảnh tạm mini app môi giới (mục 1–3 ở trên)
- Test: `test_photoinv_receipt.py`, `test_photoinv_web.py`, `test_photoinv_dupnotice.py`
  (16 test: 12 đỏ trên main, 4 CONTROL xanh).
- Tệp được sửa: `feat_intake.py` (TRÙNG TRIALFIX — giao sau khi TRIALFIX lên main),
  `write_core.py`, `feat_listings.py` (nếu gộp đường addphoto), `photos.py` hoặc module mới
  `photo_store.py`, `webapp/api.py` (`listing_summary` / get_listing / get_listings + ký link),
  `webapp/server.py` (đường GET ảnh tạm).
- Không được sửa: `webapp/static/v2/*` (forms.js, pages-forms.js, app2.css), `renter_offers.py`,
  `api_renter.py`, `scripts/`, `start-all.ps1`.

### PHOTOINV-2 — ảnh tạm cho trang đề xuất khách thuê + R2 làm kho chính (sau PHOTOINV-1)
1. Khách thuê: câu trả lời `/api/renter/offers/<request>` (thumb của thẻ) và
   `/api/renter/offers/<request>/home/<key>` (`home.photos`) liệt kê **mọi** ảnh theo thứ tự của
   tin; mỗi ảnh: `web_url` R2 → nếu chưa có, `web_url` `/media` → nếu chưa có, link Telegram tạm.
   Link tạm: ký HMAC (khoá dẫn từ token bot ở máy chủ), hạn **1 giờ**, gồm request id, listing id,
   entry id, id Telegram của khách. Khi dùng link, máy chủ kiểm chữ ký + hạn **trước** mọi lời gọi
   Telegram, rồi kiểm lại: yêu cầu còn sống, thuộc đúng khách đó, và căn vẫn nằm trong đề xuất
   của yêu cầu đó (khách khác / căn ngoài đề xuất / yêu cầu hết hạn → 403/404/410, không gọi
   Telegram). Có thể dùng chung đường GET của PHOTOINV-1 với một loại mã ký thứ hai.
   `/s/` và web công khai: không có ảnh tạm (đã có test ở lượt 1).
2. R2 làm kho chính: khi `R2_PHOTOS_ENABLED=1`, ảnh mới vẫn ghi bản local trong `PHOTO_DIR`
   (dự phòng, không xoá) rồi đẩy R2; `web_url` = URL công khai R2. R2 lỗi → `web_url` `/media`
   như hiện nay. Mã băm lưu dưới URL cuối cùng; mỗi ảnh vẫn tải từ Telegram đúng một lần.
   `start-all.ps1` đặt `R2_PHOTOS_ENABLED=1` (điều phối thử 1 ảnh trước khi bật; không in token).
3. Script `scripts/push_photos_r2.py`, điểm vào `main(argv) -> int`, tham số `--db PATH`,
   `--apply`. Mặc định chạy khô: in số ảnh sẽ đẩy, không gọi R2, không ghi DB, không tạo bản
   sao lưu. `--apply`: chép DB thành `<db>.bak-<thời điểm>` trước khi ghi; với mỗi entry có
   `web_url` `/media/...`: đẩy tệp local lên R2, đổi `web_url` sang URL R2, chuyển mã băm
   (`photo_hashes`, `photo_phashes`) sang khoá URL mới, **giữ tệp local**. Entry đã R2 hoặc chỉ có
   Telegram: không đụng (Telegram-only là việc của `scripts/backfill_photos.py`). Đẩy lỗi: giữ
   nguyên URL cũ, mã thoát ≠ 0.
- Test: `test_photoinv2_renter.py` (6: 5 đỏ, 1 CONTROL xanh), `test_photoinv2_r2.py`
  (5: 4 đỏ, 1 CONTROL xanh). Giả Cloudflare R2 + Telegram ở `urllib.request.urlopen`
  (`pi_harness.FakeNet`); không đọc token thật (`R2_TOKEN_FILE` trỏ tệp tạm). Lưu ý: URL r2.dev
  thật trả 403 cho User-Agent Python — test không gọi mạng.
- Đo 5/11 trên `0750939`: 9 đỏ đúng lý do (khách chỉ thấy ảnh đã có web_url; web_url là `/media`
  dù R2 bật; chưa có script), 2 CONTROL xanh. Bản thử vứt đi (photos.py ưu tiên R2 + script nháp):
  5/5 test R2 xanh. Test khách thuê chưa chạy với bản thử (cùng khuôn với test web lượt 1 đã xanh).
- Tệp được sửa: `renter_offers.py`, `api_renter.py`, `webapp/server.py`, `webapp/api.py` (nếu dùng
  chung hàm ký), `photos.py`, `scripts/push_photos_r2.py` (mới), `start-all.ps1`.
  Không trùng TRIALFIX. Không được sửa `webapp/static/v2/*`, `share.py`, `feat_intake.py`.
- Chạy cả thư mục: `TEMP=C:/tmp/photoinv python -m pytest -q tests/acceptance/photoinv`
  (27 test; trên main 21 đỏ, 6 xanh).
