# OLDDEFAULT — căn cũ ẩn mặc định ở mọi nơi chọn/gợi ý căn (đặc tả, Opus vòng 0, 10/11/2026)

Quyết định chủ dự án 10/11/2026: căn cũ (định nghĩa có sẵn `db/matching.py` `freshness()["stale"]`:
quá `STALE_AFTER_DAYS` = 60 ngày từ lần xác nhận còn trống) ẨN MẶC ĐỊNH ở mọi nơi chọn/gợi ý căn;
công tắc "Hiện cả căn cũ (N)" bật mới hiện. Thay OLDTOGGLE 9301b2a ("default unchanged (old listings
shown)") và `docs/design/navigation-2026-10-17.md:154` ("mặc định bật như trước"). Nguồn mâu thuẫn:
`.coord/e2egap/spec.md` mục 9.1 (repo chính).

Test chấp nhận: `tests/acceptance/olddefault/test_olddefault.py` (R21). Đo trên main 35c8855:
16 ca, 12 xfail strict ("OLDDEFAULT pre-code"), 4 xanh (đối chứng).

## Hiện trạng (đã đọc code) — chỗ nào đang HIỆN mặc định
| Nơi | Dòng | Hiện trạng |
|---|---|---|
| API gửi `GET /api/send/listings` | `webapp/server.py:429` (`!= "0"`), `webapp/api.py:1010` (mặc định True), `db/send_rules.py:201` (True) | hiện |
| Bot gửi khách (feat_sendclient) | `feat_sendclient.py:181,187,206` (mặc định True), `:246` phiên bắt đầu `include_stale: True`, `:283,329,362` `.get(..., True)` | hiện, nút đầu là "Ẩn căn cũ (N)" |
| Căn hợp với khách (mini app) | `webapp/static/v2/pages-more.js:192` `includeStale = true` | hiện |
| Chọn để gửi ở Quản lý căn | `webapp/static/v2/pages-listings.js:113` `includeStale = true` (spec e2egap bỏ sót chỗ này) | hiện |
| Gợi ý tin bot | `feat_clients.py:1757,1826,1875,2192` | ĐÃ ẩn; nút "🕰 Hiện cả căn cũ" chưa có (N) |
| `GET /api/client/{id}/matches` | `webapp/server.py:481` (`== "1"`) | ĐÃ ẩn |
| Đề xuất liên môi giới (propose) | `webapp/api.py:1342-1349`, `db/matching.py:797-798` | luôn ẩn, không công tắc — giữ nguyên |
| Chú thích `api2.js:130` | "omitted -> server default (all)" | sửa thành "(chỉ căn mới)" |

Lỗi phụ đã đo: `pages-listings.js:304,318` chỉ vẽ công tắc khi `staleIds` (căn cũ ĐÃ THẤY trong lần tải
trước) khác rỗng. Khi mặc định ẩn, máy chủ không trả căn cũ → công tắc không bao giờ hiện. Phải dựa vào
`stale_count` của máy chủ (giống `pages-more.js:244`).

## Kỳ vọng
1. **API** `/api/send/listings`: không tham số hoặc `include_stale` khác `"1"` → ẩn căn cũ
   (`server.py:429` đổi thành `== "1"`; mặc định `api.send_listings` và `send_rules.send_listing_options`
   đổi thành False để mọi lối gọi khác cũng ẩn). Trả `include_stale: false`, `stale_count` = số căn cũ
   GỬI ĐƯỢC (không tính căn đã thuê/nháp) — giữ công thức `send_rules.py:221-222`.
2. **Mọi căn hợp đều cũ** (sau lọc không còn dòng nhưng `stale_count > 0`, công tắc tắt):
   `empty_state = "all_stale"`, `empty_title` là câu nhắc bật công tắc (vd "Các căn hợp đều quá 60 ngày
   chưa xác nhận — bật Hiện cả căn cũ để xem"), KHÔNG dùng "Chưa có căn nào còn trống để gửi".
   `no_sendable` giữ cho trường hợp thật sự không có căn.
3. **Bot gửi khách**: phiên bắt đầu `include_stale: False`; nút công tắc "🕰 Hiện cả căn cũ (N)" khi tắt,
   "Ẩn căn cũ (N)" khi bật (callback `send2client:page:<cid>:s1|s0` giữ nguyên); tập nút ở mỗi trạng thái
   == API cùng trạng thái; dấu tích giữ qua công tắc (căn cũ đã tích bị bỏ khi ẩn, như hiện nay).
   Mọi căn đều cũ: KHÔNG trả "chưa có tin nào đang trống để gửi" mà hiện câu nhắc + nút
   "Hiện cả căn cũ (N)" (+ Quay lại). `_options` khi tắt trả rỗng nhưng `stale_n > 0` → nhánh mới ở
   `s2c_start` (`feat_sendclient.py:231-243`).
4. **Gợi ý tin bot**: giữ ẩn mặc định; nhãn nút thêm số: "🕰 Hiện cả căn cũ (N)" (N =
   `hidden_stale_count`, `feat_clients.py:1750-1751`). Tập căn bot == `/matches` ở cả hai trạng thái
   (đã đúng, ca đối chứng).
5. **Mini app — Căn hợp với khách** (`pages-more.js`): `includeStale = false` lúc mở; công tắc tắt
   (`aria-checked="false"`, "N căn quá 60 ngày" từ `stale_count`); chạm → tải lại `include_stale=1`.
   Rỗng vì mọi căn cũ: hiện `empty_title` của máy chủ (không phải câu "Chưa có căn nào còn trống") + công tắc.
6. **Mini app — Chọn để gửi** (`pages-listings.js`): `includeStale = false`; công tắc hiện theo
   `stale_count` (không theo `staleIds`); bật → `include_stale=1`, căn cũ hiện kèm nhãn "Cũ · N ngày".
7. Không đổi định nghĩa căn cũ, không đổi luật căn đã thuê/nháp, không đổi trang công khai /s/.
8. Cập nhật `docs/design/navigation-2026-10-17.md:154` (ghi quyết định 10/11) — lượt code làm.

## Ca test (test_olddefault.py)
| Ca | Trên main |
|---|---|
| API gửi mặc định ẩn cũ (có khách / Chọn để gửi không khách), `stale_count == 2`, `include_stale false` | xfail ×2 |
| API =1 / =0 đúng tập, N không tính căn cũ đã thuê | xanh |
| `/matches` mặc định ẩn, =1 hiện | xanh |
| API mọi căn cũ → `all_stale`, không câu "Chưa có căn nào còn trống" (2 lối) | xfail ×2 |
| Bot gửi: mặc định ẩn cũ, nút "Hiện cả căn cũ (2)" | xfail |
| Bot gửi: bật/tắt == API =1/=0, giữ tích | xfail |
| Bot mặc định == API mặc định | xanh (luật bot = web e2egap F3) |
| Bot gửi, mọi căn cũ: không ngõ cụt, nút (2), bấm ra 2 căn cũ | xfail |
| Gợi ý tin bot == `/matches` hai trạng thái | xanh |
| Gợi ý tin: nhãn nút có (2) | xfail |
| Mini app Căn hợp với khách: mở tắt, chạm bật ra căn cũ | xfail |
| Mini app Căn hợp với khách mọi căn cũ: công tắc + không câu "còn trống" | xfail |
| Mini app Chọn để gửi: mở tắt, công tắc theo `stale_count`, bật ra căn cũ | xfail |
| Mini app Chọn để gửi mọi căn cũ: công tắc hiện (2) | xfail |

## Test cũ phải đổi (đo bằng đột biến tạm: lật 4 chỗ mặc định rồi chạy, đã hoàn nguyên)
Đột biến tạm = chỉ lật mặc định ở `server.py:429`, `feat_sendclient.py` (5 chỗ), `pages-more.js:192`,
`pages-listings.js:113`; chạy olddefault + oldtoggle + botstale + b4pick + multi + redesign_r2a + replyai +
trialfix + test_api_reads + test_err1_clean_sites + test_match_parity (-n 4): 438 xanh, 10 đỏ, 12 lỗi
thu thập FileNotFoundError ở intake2/test_intake_matrix*, trialfix/test_trialfix_r6 (thiếu tệp dữ liệu
trong worktree, không liên quan mặc định — chưa kiểm trên cây sạch).
Test cũ ĐỎ khi lật mặc định — lượt code đổi kèm lý do "OLDDEFAULT 10/11 thay OLDTOGGLE":
- `tests/acceptance/oldtoggle/test_oldtoggle.py::test_api_default_keeps_the_old_behaviour_all_listings`
- `tests/acceptance/oldtoggle/test_oldtoggle.py::test_client_picker_switch_requests_include_stale_0_then_1`
- `tests/acceptance/oldtoggle/test_oldtoggle.py::test_listings_select_mode_switch_requests_include_stale_and_hides_old`
- `tests/test_botstale.py::test_default_shows_all_like_the_api_and_offers_hide`
Có thể cần xem lại (xanh khi đột biến nhưng dựa trên chuỗi chạm bắt đầu từ "đang bật"):
`test_oldtoggle.py::test_client_picker_keeps_ticked_listings_across_the_switch`,
`test_listings_select_mode_keeps_ticked_rows_across_the_switch`, `test_botstale.py::test_hide_matches_api_and_show_restores_and_keeps_ticks`.
Riêng lật mặc định làm 6/12 ca xfail mới thành xanh; 6 ca còn lại cần: nhãn (N) ở Gợi ý tin và bot gửi,
`empty_state all_stale` + câu nhắc, nhánh mọi-căn-cũ ở `s2c_start`, công tắc Chọn để gửi theo `stale_count`.
Ngoài ra `scripts/e2e/scenarios` F3 bước 3 (`qs` mặc định) nâng thành `hard`: mặc định = chỉ căn mới.

## Tệp đụng
`webapp/server.py`, `webapp/api.py`, `db/send_rules.py`, `feat_sendclient.py`, `feat_clients.py` (nhãn N),
`webapp/static/v2/pages-more.js`, `webapp/static/v2/pages-listings.js`, `webapp/static/v2/api2.js` (chú
thích), `docs/design/navigation-2026-10-17.md`. **Không đụng tệp phiên khách thuê** (`webapp/share.py`,
renter_*, pages-me|offers|schedule|debrief|contacts|kept.js).

## Quyết định chủ dự án 10/11/2026 (đã áp, thay mục "Điểm để điều phối quyết")
- Căn cũ ẨN MẶC ĐỊNH ở mọi nơi chọn/gợi ý căn; công tắc "Hiện cả căn cũ (N)" bật mới hiện. Công tắc Chọn để gửi
  dựa `stale_count` (và `stale_ids`) của máy chủ.
- Số "N căn hợp" (đầu màn khách, Hôm nay, `header_matches`, `client_match_count`, bot "Khách cần căn") ĐẾM THEO
  DANH SÁCH MẶC ĐỊNH (không tính căn cũ): `matching.header_matches(..., include_stale=False)`; công tắc bật thì
  `send_listing_options` xếp hạng có cả căn cũ.
- Mọi căn đều cũ: `empty_state = "all_stale"` + `ALL_STALE_TITLE` nhắc bật công tắc; bot hiện câu nhắc + nút
  "Hiện cả căn cũ (N)", không ngõ cụt.
- Test cũ đổi theo quyết định mới: oldtoggle x3, test_botstale default (xem commit).
