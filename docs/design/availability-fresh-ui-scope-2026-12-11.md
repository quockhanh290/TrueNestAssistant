# «Căn còn trống» — phạm vi phần UI độ tươi (11/12/2026, đo trên nhánh claude/avail-fix-11-12 `45c73691`)
Test chấp nhận: `tests/acceptance/khoreview/test_avail_fresh_ui.py` (17 ca: 12 đỏ vì thiếu tính năng, 5 xanh là lưới giữ hiện trạng).

## 1. Mốc nào thắng (đặc tả có 5 khối độ tươi mâu thuẫn; khối «CHỐT MẪU» ghi rõ thay mọi khối bên dưới)
- **P = 7 ngày ưu tiên** («muộn nhất» 14→7, CHỐT MẪU giữ 7). **Z = 21 ngày ẩn** («cuối» + CHỐT MẪU) thắng 30 («muộn») và 40 (gốc). **W = 2.**
- Ba màu **xanh/vàng/đỏ** (không còn xám): xanh 0 ≤ n ≤ P−W−1 · vàng P−W ≤ n ≤ P · đỏ P+1 ≤ n ≤ Z. «Sắp hết ưu tiên» = vàng (bỏ định nghĩa «drop_in_days ≤ 2» của F.3).
- Bỏ «· còn {n} ngày», «hết ưu tiên hôm nay», «Cần nhắc» (khối «muộn nhất» có, CHỐT MẪU bỏ). Chấm: V1 chấm + chữ cùng màu (CHỐT MẪU) thắng «bỏ chấm» của khối «muộn nhất».
- Ràng buộc Quản trị: W < P ≤ Y < Z (Y = «chưa chắc» 15).

## 2. ĐÃ có trong code (đã đọc)
- Ngưỡng nhóm «Căn còn trống»: `db/settings.py:415-425` (Y=15 `:420`, Z=21 `:421`, MENU_OF avail `:425`). Kiểm cặp chỉ có Z > Y: `db/availability.py:778-784`; gọi ở `db/settings.py:770`.
- Tuổi riêng phía khách: `availability.own_state` `db/availability.py:750-760` (>Y «chưa chắc», >Z ẩn khỏi /s/); mốc tươi `db/listings.py:118` (`fresh_ts`, chia sẻ có trần), tín hiệu yếu L4 (`soft_signal_at`).
- Nhãn tuổi cho KHÁCH trên /s/ và /m/: đã làm theo `docs/design/fresh-label-2026-12-11.md` — không lặp lại.
- Dòng căn mini app: `webapp/api.py:83-97` `listing_chip_flags` (cờ `attn` = tuổi ≥ 14 theo `matching.FRESHNESS_TIERS[1][0]`), `listing_summary` trả `age_days`, `confirmed_at` `:155`, `needs_refresh/refresh_days` `:156-157`; UI vẽ chip «{n} ngày» đỏ khi `attn`: `webapp/static/v3/pages-listings.js:238`.
- Trang chính: loại việc `stale` «Tin cần làm mới» (quá 14 ngày) `db/today.py:352-357`, `REFRESH_AFTER_DAYS = 14` `:16`; HUBSLIM `db/today_all.py:13` (KIND_ORDER), `webapp/static/v3/pages-hub.js:121-126`.
- Landing đọc số: `db/landing_public.py:35-48` (`_INT_FIELDS`), `webapp/server.py:543` — CHƯA có khoá AVAIL nào.
- Hỏi đáp hd.065/066: đã revert (`80ed4bb3`); `landing/src/strings.json` hiện không có hd.066.
- Token màu trạng thái có sẵn: `--b-open`, `--b-soon`, `--b-urgent` (`webapp/static/v3/tokens.css`); không có mã hex ngoài tokens.css trong v3 (đo: 0).

## 3. CÒN THIẾU (đều sau công tắc `AVAIL_FRESH_UI_ENABLED`, mặc định TẮT; cần cả `AVAIL_ENABLED`)
1. Khoá mới `AVAIL_PRIORITY_DAYS` (P, 7, 2–60), `AVAIL_WARN_DAYS` (W, 2, 1–14), `AVAIL_FRESH_UI_ENABLED` (bool, False), nhóm avail; kiểm W < P ≤ Y < Z ở `admin_check`.
2. Mô-đun câu `db/fresh_text.py` (vi + en, như `availability_text.py`).
3. Dòng 4 «● xác nhận {n} ngày trước» trên mọi dòng căn (Quản lý căn; chọn gửi, Căn hợp với khách theo F.3.4), màu qua token.
4. Trang chính: loại việc `fresh_soon` «{n} căn sắp hết ưu tiên» = số căn vàng của chính MG, THAY `stale` khi bật (F-Q4 đã duyệt).
5. Màn `/listings/fresh` (startapp `fresh`): khối giải thích + chú giải + «Xem thêm trong Hỏi đáp ›» + danh sách căn vàng (nút nhỏ «Đã thuê») + nút đáy «Còn trống cả {n}»; bốn trạng thái.
6. `POST /api/listings/confirm-available` qua `listing_rules.refresh_listing(..., source="bulk")` + `availability.on_confirmed`.
7. Landing: thêm `avail_priority_days`, `avail_warn_days`, `avail_hide_days` vào `public_numbers`; hd.066 viết lại theo mốc + màu mới, đọc số; revert `80ed4bb3` cùng lượt cuối.
8. Chưa thuộc lượt này: tin nhắc bot gộp bản tin sáng (câu chưa có); máy xếp hạng (xem mục 5).

## 4. Câu MỚI chưa duyệt (dùng bản đề xuất đêm nay; xưng hô: không câu nào cần đại từ, Hỏi đáp dùng «bạn»)
Lưu ý: đặc tả dòng 719 ghi «DUYỆT NGUYÊN VĂN 10/12» nhưng đầu `ui/freshness-2026-12-10/cau.md` ghi «Tất cả CHƯA DUYỆT» — coi là chưa duyệt.
- fresh.ago: «xác nhận {n} ngày trước» / «confirmed {n}d ago» · fresh.agotoday: «xác nhận hôm nay» / «confirmed today»
- fresh.fall: «{n} căn sắp hết ưu tiên» / «{n} listings losing priority soon» · fresh.btitle: «Căn sắp hết ưu tiên» / «Listings losing priority»
- fresh.explain: «Căn xác nhận còn trống trong {p} ngày được ưu tiên khi gợi ý cho khách. Quá {p} ngày, căn bị xếp sau căn mới xác nhận. Quá {z} ngày, căn không còn hiện cho khách. Bấm «Còn trống» để làm mới.» / «Listings confirmed as available within {p} days get priority when suggested to clients. After {p} days, a listing ranks behind newly confirmed ones. After {z} days, it's no longer shown to clients. Tap “Available” to refresh.»
- fresh.lgtxt: «xanh: ưu tiên · vàng: sắp hết ưu tiên · đỏ: xếp sau · ẩn sau {z} ngày» / «green: priority · yellow: priority ending soon · red: ranked lower · hidden after {z} days»
- fresh.faq: «Xem thêm trong Hỏi đáp ›» / «More in FAQ ›» · fresh.allavail: «Còn trống cả {n}» / «All {n} still available»
- admin.fresh.p: «Số ngày ưu tiên sau khi xác nhận còn trống» / «Priority days after confirming availability» · admin.fresh.w: «Báo sắp hết ưu tiên trước» / «Warn before priority ends»
- hd.066 (đề xuất viết lại, MỚI): «Hệ thống ưu tiên căn vừa được xác nhận còn trống. Căn xác nhận trong {p} ngày được gợi ý trước; độ hợp ngang nhau thì căn quá {p} ngày xếp sau. Quá {z} ngày, căn không còn hiện cho khách. Dòng «xác nhận … ngày trước» dưới mỗi căn có màu xanh khi căn đang được ưu tiên, vàng khi sắp hết ưu tiên, đỏ khi đã bị xếp sau. Muốn căn được ưu tiên lại, bạn bấm «Còn trống» trên căn hoặc xác nhận khi chia sẻ căn. Trang chính có dòng «Căn sắp hết ưu tiên» để xác nhận nhiều căn cùng lúc.» / «The system prioritises listings just confirmed as available. Listings confirmed within {p} days are suggested first; at equal fit, listings older than {p} days rank behind. After {z} days, a listing is no longer shown to clients. The “confirmed … ago” line under each listing is green while it has priority, yellow when priority is ending soon, and red once it ranks lower. To get priority back, tap “Available” on the listing or confirm it when you share it. The main page has a “Listings losing priority” line to confirm many listings at once.»

## 5. Cần Khanh quyết (chưa ai kiểm / mâu thuẫn chạm quyết định)
- **Máy xếp hạng không theo P:** `db/matching.py:44-50` cho hệ số 1,0 khi tuổi < 7 (n = 7 đã 0,9) và không đọc P; câu «ưu tiên trong {p} ngày» chỉ đúng với P = 7 và lệch một ngày ở n = 7. Lượt UI không sửa máy; đổi P trong Quản trị sẽ làm câu sai sự thật tới khi máy đọc P.
- Ảnh 55 (H1) là bố cục trước HUBSLIM (dòng dưới ô); hợp đồng dùng một ô loại `fresh_soon` thay `stale`.
- Màn xác nhận chỉ liệt kê căn vàng (ảnh 52); căn đỏ (8–21) không có đường làm mới hàng loạt. Hợp đồng: API nhận cả vàng + đỏ.
- n > Z (đã ẩn khỏi khách) không có trong mẫu: đề xuất vẫn đỏ, kèm `hidden: true`.
- Ngưỡng tương phản 5,85–8,38 ghi trong đặc tả chưa gắn tên token; người code chọn token nào phải đo lại bằng `contrast.py`.

## 6. Hợp đồng API giả định (test dựa vào đây)
- `GET /api/listings` → mỗi dòng căn trạng thái `submitted`/`uncertain`, khi BẬT: `"fresh": {"level": "green"|"yellow"|"red", "days": n, "text": vi, "text_en": en, "hidden": bool}`; trạng thái khác: `"fresh": null`. n = `int((now − listings.fresh_ts(row)) / 86400)`. TẮT: không có khoá `fresh`.
- `GET /api/today` khi BẬT và có căn vàng: `today_kinds` có `{"kind": "fresh_soon", "label_tpl": "{n} căn sắp hết ưu tiên", "args": {"n": N}, "ids": [...], "target": "/listings/fresh"}` và không có `stale`. TẮT: như hiện tại.
- `GET /api/listings/fresh` → `{"enabled": true, "p", "w", "z", "n", "items": [listing_summary căn vàng của MG], "explain": {"vi","en"}, "legend": {"vi","en"}, "button": {"vi","en"}}`. TẮT: 404 hoặc `{"enabled": false, "items": []}`.
- `POST /api/listings/confirm-available` `{"ids": [...]}` (≤ 50, quá thì 400) → `{"ok": [ids vàng/đỏ của MG], "failed": [{"id","kind"}], "skipped": [{"id","reason": "not_due"|"not_owner"|"status"}]}`; mỗi căn ghi một dòng `listing_refresh_log`. TẮT: 403/404.
- `db.settings`: `AVAIL_FRESH_UI_ENABLED`, `AVAIL_PRIORITY_DAYS`, `AVAIL_WARN_DAYS` trong REGISTRY, MENU_OF = avail, nhãn = admin.fresh.p/w. `db.landing_public.public_numbers()` có `avail_priority_days`, `avail_warn_days`, `avail_hide_days`.
- DOM v3: dòng căn có `[data-testid="fresh-<id>"][data-level=green|yellow|red]`; màn xác nhận nút đáy `[data-testid="fresh-allavail"]`.
