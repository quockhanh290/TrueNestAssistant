# KHO — trang kho + số giá khu (đặc tả, 5/11/2026)

Quyết định chủ dự án 5/11 (không đổi): mẫu `UI/mock-kho-2026-11-05/`, câu chữ `kho-market-wording-draft.md` (en làm chuẩn,
Codex dịch ru/zh/ko, xưng hô qua renter_text `[[You]]`). Test chấp nhận: `tests/acceptance/kho/` (Codex không sửa).
Không dựng tiền/deal/hoa hồng. Bot và mini app dùng một hàm.

## 1. Trang kho (S-KHO)
- Đường trang: `/v2/kho/<rid>` (rid dạng `rr:...`). Chỉ chủ nhu cầu xem được.
- `GET /api/renter/stock/<rid>` (role renter, initData như các API renter). Trả:
  `{lang, texts:{title, hint, sort, incomplete_heading, empty_title...}, read_only: null|"closed"|"expired",
  request:{summary}, items:[{key, title, price_vnd, price_text, thumb, incomplete}]}`.
  - Thứ tự: căn đủ tin (>= 50 điểm) giá tăng dần, rồi căn `incomplete` (< 50) giá tăng dần.
  - KHÔNG có trường nào nói về môi giới (tên, id, số, username, broker_key). `key` là mã mờ theo rid, tạo bằng
    `renter.offer_code(rid, "stock", <id căn đại diện>)`.
  - 401 thiếu/sai initData; 404 không phải chủ hoặc rid lạ; nhu cầu hết hạn/đóng vẫn 200 với `read_only` đặt.
- `POST /api/renter/stock/<rid>/ask` body `{"keys": [...]}` (tối đa 50, như shortlist):
  200 `{ok:true, count:n}`; 400 body sai; 404 key không có trong kho hiện tại (căn đã thuê/ẩn cũng 404 hoặc 409)
  hoặc không phải chủ; 409 `{error:"read_only"}`. Idempotent: bấm hai lần không đổi gì.
- Hàm chung đề xuất: `renter_stock.py` với `stock_page(row, now)` và `ask(row, keys, now)`; `webapp/api_renter.py` chỉ mỏng
  `get_stock`/`post_stock_ask`; route thêm vào `webapp/server.py` cạnh dòng 306.

## 2. Ghép căn–môi giới: KHÔNG viết bộ lọc mới (đã tìm thấy)
Với mỗi môi giới có căn đang đăng: `db.match.request_matching_listings(match_request, responder_broker_id=b, limit=None)`
(db/match.py:38, gọi `db.matching.responder_candidates` db/matching.py:604), giữ mục có `score >= 40` (đúng ngưỡng của
`request_has_matching_listing`, db/match.py:53; luồng lead gọi cùng cách ở db/lead_priority.py:62-79 và :252-268).
Danh sách môi giới ứng viên: tập `tg_listings.broker_id` có `status='submitted'` (db/lead_priority.py:255-258 dùng SQL này),
bỏ môi giới bị `match._broker_refusal`. Nhu cầu -> match_request: `renter_requests.match_request_ids[0]`.
Test đối chiếu: tập giá ở kho = tập giá `score >= 40` từ chính hai hàm trên, và mỗi môi giới có
`request_has_matching_listing == True` đúng khi có căn của họ trong kho.

## 3. Gộp căn trùng giữa môi giới
Đã grep db/: chỉ có `find_potential_duplicates` (db/listings.py:1036) là trùng trong CÙNG một môi giới (bedrooms bằng, giá ±10%,
cùng toà hoặc quận), không có cơ chế trùng giữa các môi giới. Đề xuất mặc định (chờ chủ dự án, xem mục 7):
hai căn là một khi cùng `building_name` chuẩn hoá + cùng `unit_number` chuẩn hoá + cùng `bedrooms`, cả ba đều có giá trị.
Thiếu `unit_number` thì KHÔNG gộp (chắc chắn hơn gộp nhầm). Dòng gộp lấy giá thấp nhất; `ask` trên dòng gộp tạo đề xuất cho
MỌI môi giới có căn trong nhóm, mỗi người đúng căn của mình.

## 4. "Xin xem N căn" vào luồng CB3 có sẵn
Với mỗi (môi giới, căn) của các key: ghi vào `match_responses` của match_request (nếu môi giới chưa có dòng thì tạo bằng
`db.match.add_match_response`; nếu đã có thì GỘP thêm listing_ids, không ghi đè, `save_propose_response` db/match.py:935
đang ghi đè nên phải hợp rồi mới gọi), rồi ghi `renter_shortlist` (renter_offers.save_shortlist, renter_offers.py:561, là mẫu).
Sau đó `/api/renter/offers/<rid>` thấy các căn này và `post_times` (CB3) tạo ý định cho từng môi giới như thường.
Không đi qua cửa sổ 30 phút của `submit_propose` (luật L2/L4 chặn < 50 điểm); xem câu hỏi 2.

## 5. Màn kho (DOM cho test, 390px)
`[data-kho-page]` (có `data-view="list|grid"`, mặc định list), `[data-kho-state="loading|empty|error|expired"]`
(expired = 401; empty có `[data-kho-edit]`, error có `[data-kho-retry]`, expired có `[data-kho-reopen]`), `[data-kho-request]`,
`[data-kho-view-toggle]`, `[data-kho-item]` (`data-kho-key`, `data-kho-price`), `[data-kho-pick="<key>"]`,
`[data-kho-incomplete-heading]` (chỉ khi có căn thiếu thông tin, đặt trước căn thiếu đầu tiên). Nút đáy duy nhất (MAIN):
chưa tích = nhãn không có chữ số, tích N = nhãn có N, bấm POST ask. Danh sách/lưới lưu localStorage trong try/catch,
không gọi máy chủ. Cả bốn trạng thái có; trang theo `lang` của nhu cầu; không hiện tên/số môi giới.

## 6. Số giá khu (S2 / S6 / S3b), dùng `market_cells.market_for_request` (market_cells.py:364)
- Ô có dữ liệu = hàng có `enough` (n >= 10, MIN_N). Hàng cho thẻ: `median`, `p25`, `p75`, `n`, `as_of`.
- Hàm vị thế dùng chung: `market_cells.price_position(price_vnd, median_vnd) -> {"state": below|about|above|unknown, "pct": int|None}`.
  `pct = round(|giá - median| / median * 100)`. "about" khi |chênh| <= 5% TÍNH BẰNG SỐ NGUYÊN (12,6tr so 12tr là about,
  tránh sai số float). median None/0 hoặc giá None -> unknown.
- Hàm dòng chữ chung (đề xuất `market_cells.area_price_line(parsed_fields, lang)`): trả chuỗi dòng giá phổ biến hoặc None.
  Thẻ nhu cầu (S2: `feat_renter._saved_view` dòng 137 và `_step_view` bước tóm tắt dòng ~100) hiện dòng (median, p25–p75,
  n, ngày) khi có, nếu không hiện "Chưa đủ dữ liệu giá khu này". Tin 2 giờ: có thì thêm đúng dòng đó, không thì bỏ hẳn dòng.
- S6: mỗi nhà trong `/api/renter/offers` có `price_position:{state, pct, text}`; DOM `[data-price-position="..."]` trên thẻ căn.
  Chưa đủ dữ liệu: `state:"unknown"`, `pct:null`, `text` = câu "Chưa đủ dữ liệu giá khu này". Nhiều nguồn: xem câu 4.
- Tin 2 giờ (renter_notify.py:158, feat_renter_outbox.py:79): vẫn một tin; nút "Xem căn trong kho" mở `/kho/<rid>`;
  không thêm kind tin mới.

## 7. Khoá renter_text mới (5 ngôn ngữ vi/en/ru/zh/ko; en làm chuẩn, Codex dịch)
`kho_title`, `kho_hint`, `kho_sort` ({n}), `kho_from_price` ({price}), `kho_incomplete_heading`, `kho_loading`, `kho_empty_title`,
`kho_empty_body`, `kho_btn_edit`, `kho_btn_back`, `kho_error_title`, `kho_error_body`, `kho_btn_retry`, `kho_expired_title`,
`kho_expired_body`, `kho_btn_reopen`, `kho_btn_select`, `kho_btn_ask` ({n}, số ít/nhiều), `market_line` ({beds},{area},{median},
{p25},{p75},{n},{date}), `market_line_noffers` (bản có {beds},{area} cho tin 2 giờ), `market_none`, `price_below` ({x}),
`price_about`, `price_above` ({x}), `btn_kho`, `notice_no_offer_stock` (câu chính tin 2 giờ có kho).

## 8. Ca biên (đã có test)
Không căn khớp -> `items:[]`, trang rỗng (không lỗi). Mọi căn < 50 điểm -> chỉ có phần "chưa đầy đủ". Môi giới đã gửi đề xuất:
căn đó VẪN ở kho; ask thêm căn khác của họ thì họ giữ căn cũ và có thêm căn mới. Nhu cầu đóng/hết hạn: GET 200 `read_only`,
ask 409, không ghi gì. Bấm Xin xem hai lần: lần hai không đổi `match_responses`/`renter_shortlist`. Căn bị thuê giữa chừng: ask
trả 404/409, không ghi. Người lạ: 404; không initData: 401.

## CÂU HỎI CHO CHỦ DỰ ÁN (mặc định đề xuất, chưa tự chốt)
1. "Cùng một căn thật" nhận bằng gì? Mặc định: toà + số căn + số phòng ngủ (mục 3), thiếu số căn thì không gộp. Có muốn thêm
   dấu ảnh trùng (photo_phashes) làm tín hiệu thứ hai không? Hiện db/ chưa có hàm so ảnh giữa các môi giới.
2. Xin xem có bỏ qua cửa sổ 30 phút chỉ cho căn >= 50 điểm của luồng lead không? Mặc định: bỏ qua (khách chủ động xin). Và có tính
   vào trần số môi giới/vòng lead (`lead_priority.round_state cap`) không? Mặc định: không tính.
3. Căn trong nhóm gộp "thiếu thông tin" xét theo căn nào? Mặc định: dòng chỉ xuống cuối khi MỌI căn trong nhóm < 50 điểm.
4. Giá khu có hai nguồn (Facebook, Nhà Tốt), mẫu chỉ một dòng. Mặc định: dùng hàng có n lớn hơn trong hai hàng đủ dữ liệu;
   cả hai thiếu = "chưa đủ". Nhiều khu/nhiều số phòng ngủ trong một nhu cầu: mặc định lấy ô đầu tiên có đủ dữ liệu.
5. Tin 2 giờ khi KHÔNG có căn khớp trong kho: mặc định giữ tin cũ + nút "Sửa nhu cầu", không nút kho (vì câu chính nói kho đã có căn).
6. Sau khi bấm Xin xem xong: mặc định ở lại kho, hiện dòng "đã gửi N căn" và nút mở trang đề xuất. Đổi sang chuyển thẳng trang
   đề xuất/chọn giờ được không?
7. Bot có thẻ căn nào để gắn dòng vị thế giá không? Mặc định: chỉ web (/offers); bot dùng cùng hàm ở dòng giá khu (S2/tin 2 giờ).

## Chủ dự án đã trả lời (popup 05/11/2026) — thay mục câu hỏi ở trên
1. "Cùng một căn thật" = LUẬT F (.coord/photohash/same-unit-measure.md mục 5–6): hai tin của hai môi giới khác nhau trùng từ 2 ảnh (dHash, Hamming ≤ 5), HOẶC trùng 1 ảnh + cùng quận + diện tích lệch ≤ 10% + cùng số phòng ngủ; ảnh xuất hiện ở ≥ 3 môi giới khác nhau không tính vào bộ đếm (ảnh tiện ích toà). Một hàm dùng chung (đặt ở db/, tên đề xuất same_unit), có test riêng; mọi nơi cần "cùng một căn" sau này gọi hàm này. Thay mặc định toà + số căn.
2. Xin xem: không chặn cửa sổ 30 phút, không tính vào trần 5 môi giới mỗi vòng.
3. Dòng gộp là "thiếu thông tin" chỉ khi mọi căn trong nhóm dưới 50 điểm (mặc định).
4. Giá khu hai nguồn: lấy hàng có n lớn hơn; nhiều khu/số phòng → ô đầu đủ dữ liệu (mặc định).
5. Tin 2 giờ khi kho không có căn khớp: giữ tin cũ, không nút kho.
6. Sau Xin xem: sang /v2/offers/<rid>, các căn vừa xin đã tick sẵn, nút đáy "Đặt lịch xem N căn" như luồng có sẵn.
7. Dòng vị thế giá chỉ ở web.
Câu chữ .coord/clientbot/kho-market-wording-draft.md: DUYỆT 05/11.

## Cập nhật test 05/11 (theo trả lời chủ dự án)
Gộp căn = luật F, hàm `db.same_unit.same_unit(listing_id_a, listing_id_b) -> bool` (đọc DB: dHash ở `tg_listings.photo_hashes` {url: 16 hex}, Hamming <= 5; ảnh có ở >= 3 môi giới không tính; cùng môi giới = False). Test: `tests/acceptance/kho/test_same_unit.py`.
ask trả thêm `next` = đường `/offers/<rid>`; trang kho chuyển sang `[data-offers-page]`, căn xin có `in_shortlist` true. Xin xem căn < 50 điểm vào ngay, 6 môi giới không bị chặn. Tin 2 giờ không căn khớp: chỉ nút sửa yêu cầu.
