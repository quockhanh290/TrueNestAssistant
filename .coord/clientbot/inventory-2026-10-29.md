# Bot khách thuê — kiểm kê hiện trạng (29/10/2026, main 52859c8)

Chỉ đọc code + grep. Không mở broker_bot.db, không chạy bot. Một lần chạy pytest hẹp: `tests/test_renter_db.py` + `tests/test_matching_ranges.py` = 34 passed, 1 xfailed (7 giây).
Nhãn: [XM] đã xác minh (đọc mã/chạy) · [TB] thiếu bằng chứng · [CK] chưa kiểm.

## 0. Phát hiện lớn
1. Bot khách CHƯA tồn tại ở dạng chạy được. Không có `renter_bot.py`, `feat_renter.py`; `start-all.ps1` chỉ khởi `bot.py` + webapp (biến `$botScript`, đếm "1 bot + 1 webapp", dòng ~80–156). Chỉ có lớp dữ liệu `db/renter.py` (commit 4632900, 20/10) và bộ đọc. [XM]
2. Ngoài `db/match.py:1232-1235` và `webapp/api.py:1383-1385` (hai chỗ miễn trừ lượt thử), `db/migrate.py:69` (gọi migrate), `db/brokers.py:491` và `db/remindlog.py:93` (lọc `user_id > 0`), không dòng production nào gọi `db.renter`. `git grep` toàn repo (trừ tests/.coord). [XM]
3. Memory 23/10 ghi "slice-1 round 0 trong D:\TrueNest\TrueNestCodex62, 52 test". Thư mục này KHÔNG còn: chỉ có `.coord/old-worktrees/TrueNestCodex62-base.txt`. `find` toàn D:\TrueNest không thấy `test_renter*` nào khác ngoài bản cũ 16 test của `test_renter_db.py`. Đặc tả + 52 test slice-1 coi như mất. [XM không tìm thấy; có thể nằm trong tgz cũ: TB]
4. Hai chỗ tài liệu mâu thuẫn (xem câu hỏi C1, C3).

## 1. Bảng tính năng (27 dòng): đã có 4 · một phần 9 · chưa có 14

| # | Tính năng theo quyết định | Trạng thái | Bằng chứng |
|---|---|---|---|
| 1 | Bot riêng cho khách (token 2, tiến trình, start-all) | Chưa có | `start-all.ps1` chỉ `bot.py`; không tệp renter_bot/feat_renter; token chưa có (todo mục "CHỜ KHANH" 1) [XM] |
| 2 | Bộ đọc yêu cầu khách (ngân sách, phòng, khu, ngày dọn, thời hạn, thú cưng, tiếng Anh) | Một phần | `client_request.py:963 parse_client_request`, `:546 read_move_in`, `:312 read_budget`; 86+5 test (`tests/test_client_request_reader.py`, `..._movein.py`). Production chỉ import `read_client_area` (`db/client_rules.py:307`), `read_move_in` (`:376`), `read_move_in_answer` (`feat_clients.py:487`), `read_budget` (`parser.py:1808`). `parse_client_request` đầy đủ chưa nối vào đâu [XM] |
| 3 | Cổng "có phải khách thuê" (MLGATE v9 / AI RID) | Chưa có | Grep `ml_gate/renter_gate/seeker_signal/pulse_ai` = 0 dòng trong repo. Chỉ có luật `client_request.py:930 is_renter_request`, không ai gọi. Chấm mù 26/10 nằm ngoài repo (`D:\TrueNest\TrueNestRID150`) [XM] |
| 4 | Bảng dữ liệu riêng: yêu cầu, trang gợi ý, chạy ngầm, sự kiện, hàng đợi tin; hạn 7 ngày; 1 mở/tài khoản; 3/7 ngày | Đã có | `db/renter.py:24-75` (5 bảng), `:111-133 create_request` (ValueError renter_already_has_open_request / renter_request_limit_7_days), hạn 7 ngày `:112-114`, `db/migrate.py:69`; `tests/test_renter_db.py` 16 test, pass [XM] |
| 5 | Chủ ảo ẩn khỏi mọi nơi của môi giới | Một phần | `PLATFORM_BROKER_ID=-900000001` (`db/renter.py:15`); lọc ở `db/brokers.py:491`, `db/remindlog.py:93`. Quyết 20/10 nói "lộ thật 3 hàm". Chưa kiểm xếp hạng, công nợ, thống kê, `bump_match_stats`, `list_open_xbroker_requests` (`db/match.py:897`) đối với chủ ảo [CK] |
| 6 | Ghép theo khoảng phòng + nhiều khu (R2, Q7/Q8) | Đã có | `db/matching.py:150 _bedroom_choices`, `:242 _area_matches_any`, `:258 _excluded_area_matches`; `tests/test_matching_ranges.py` 15 test pass (1 xfail ở file kia chưa soi) [XM] |
| 7 | Yêu cầu khách không trừ lượt thử Match liên môi giới | Đã có | `db/match.py:1226-1235 consume_first_proposal_trial` (nhánh PLATFORM_BROKER_ID), `webapp/api.py:1383-1385`; `tests/test_xbroker_trial.py` 10 test [XM] |
| 8 | Liên môi giới v1 (XB0–XB5: một nguồn tiêu chí, sửa nhu cầu ≤3 lần, đóng + báo, Kết nối, trừ lượt) | Đã có | Tests `test_xbroker_close/connect/one_source/requirement_change/trial.py` = 12/7/12/14/10, 0 xfail (so với 22/10 còn xfail strict). `db/match.py:157 decline_connect, :238 may_connect, :1127 hold_slot`, `feat_match.py:1304-1395 match_connect_*` [XM tồn tại; chưa chạy toàn bộ: CK] |
| 9 | Đăng nhóm cho yêu cầu chủ ảo (R5: Linh đăng từ hàng đợi, giữ suất/đề xuất cho chủ ảo) | Chưa có | `renter.py:251-268` chỉ có `queue_message/fetch_unsent/mark_sent`; không consumer. `feat_match.py:393 match_broadcast_send` gắn với môi giới thật [XM] |
| 10 | Bài nhóm che SĐT/Zalo/@username | Một phần | `feat_match.py:232 _broadcast_text` không in tên/SĐT, chỉ `req_summary`. Không có hàm che số cho văn bản tự do của khách; ý `mask_phones` của RID chưa mang sang. Lỗi đã biết: bộ che số ăn mất ngân sách (backlog 26/10 mục 5) [XM] |
| 11 | Bot hỏi lại khi thiếu trường (mục 3.2 của đặc tả B1) cho khách | Chưa có | Luồng hỏi thiếu chỉ cho môi giới: `feat_clients.py` (b2ask 29/10) [XM] |
| 12 | SĐT xin lúc khách chọn môi giới, không giữ số người chưa chọn (Q3) | Một phần | DB: `renter.choose_broker :194` (phone=NULL), `set_phone :184` chỉ khi status=chosen. Không UI/bot [XM] |
| 13 | Mở liên hệ chỉ cho môi giới khách chọn | Chưa có | `feat_match.py:1424 _reveal_contacts` gửi cho `r["broker_id"]` = chủ ảo (id âm) → Telegram lỗi, chỉ log. Cần đường riêng cho yêu cầu renter [XM] |
| 14 | Trang gợi ý (mở rộng /s/): 3 khối môi giới, nút Chọn, không form đặt lịch trước khi chọn, đếm sự kiện | Một phần | Chỉ bảng `renter_suggestion_pages`, `renter_page_events` + `create_suggestion_page :221`, `record_page_event :240`. Route: `webapp/server.py:291` chỉ `/s/{token}` của căn; không route renter [XM] |
| 15 | Chạy ngầm "tự tìm trong kho" (bậc 1 đo, không gửi) | Một phần | Chỉ bảng + `record_shadow_run :230`. Hàm xếp toàn kho: chưa có (`db/matching.py:588 responder_candidates` xếp theo từng môi giới) [XM] |
| 16 | Báo môi giới chủ căn khi có khách mở khớp (R7) | Một phần | Cho khách của môi giới: `feat_match.py:639 notify_matching_brokers`, `db/matching.py:605 receiver_may_get_lead`, `db/listing_match_notice.py`. Cho yêu cầu renter: chưa nối [XM] |
| 17 | Báo thẳng khách khi có căn khớp (saved search, bậc 2) | Chưa có | grep for-you/saved search = 0 [XM] |
| 18 | Giá thị trường (nguồn A RID, nguồn B kho, n≥20 ghi nguồn) | Một phần | `market.py:28 get_market_insight` + `webapp/share.py:280, :430` (huy hiệu trên /s/, từ kho TrueNest). Bảng tổng hợp RID + script nhập: chưa có [XM] |
| 19 | Dashboard admin: số lead + giá thị trường | Chưa có | Route admin hiện chỉ `/api/admin/reports, test-tier, pilot-mode` (`webapp/server.py:379,446,448`) [XM] |
| 20 | Web listing công khai + gộp trùng xuyên môi giới | Chưa có | Grep = 0. Quyết 19/10 có (căn qua dedup tự lên web) nhưng 21/10 xếp sau [XM] |
| 21 | Chống spam phía khách (1 mở, 3/7 ngày, admin chặn) | Một phần | Có hai giới hạn đầu (`renter.py:117-123`). Lệnh admin chặn tài khoản khách: chưa; `db/spam.py` chỉ cho môi giới [XM] |
| 22 | Trả lời theo ngôn ngữ khách (Việt/Anh); chào theo language_code | Chưa có | Cột `renter_requests.language` (`renter.py:30`) có; không logic. Khách của môi giới có (tests/acceptance/groupd) [XM] |
| 23 | Nhắc khách (2h sau đề xuất cuối; hôm sau 8h/12h/19h), báo khi có môi giới nhận, báo thật khi >2h chưa có đề xuất | Chưa có | Todo mục 23 (đặc tả vòng lõi); 0 mã [XM] |
| 24 | Kho môi giới trống → "lượt tìm căn" 1 giờ ngoài 3 suất; chỉ đề xuất căn xác nhận còn trống 7 ngày + nút Xác nhận tại chỗ | Chưa có | Todo mục 23; chưa tìm thấy tệp/hàm tương ứng [TB: chưa grep `hold_slot` nhánh kho trống] |
| 25 | Chặn lách luật (khách tạo sau khi giữ suất mà trùng khu/phòng/ngân sách lệch <20%) | Chưa có | Todo mục 23; 0 mã [XM] |
| 26 | Cổng bậc 2 (khách tự xem kho): chấm tay ≥12/15, không căn >5% gợi ý, bỏ trùng ảnh | Chưa có | Đặc tả B1 mục 8; 0 mã [XM] |
| 27 | Bộ lọc lead RID bằng AI (mọi ngôn ngữ, câu lệnh theo định nghĩa TrueNest, loại "tìm bạn cùng thuê", ở ghép, thuê <1 tháng) | Chưa có | Backlog 26/10; AI RID ngoài repo; số đo: AI một mình 98,5%, TN-sau-RID 94,3% [XM theo báo cáo, không chạy lại] |

## 2. Chỗ dùng chung với luồng môi giới và rủi ro đụng nhau
- Chủ ảo dùng chung bảng `match_requests`, `clients`, `brokers` với luồng môi giới (`db/renter.py:80-108` chèn vào `brokers` và `clients`). Mọi hàm đọc bảng này mà không lọc `user_id > 0` có thể lộ chủ ảo hoặc gửi tin tới id âm. Mới lọc 2 chỗ (mục 5). Rủi ro cao nhất [XM].
- `feat_match.py` (1486 dòng) và `db/match.py` (1353 dòng) là tệp nóng của lane liên môi giới + B-series (b2ask, x6close, b4pick đều vừa chạm). Lane R5 phải sửa đúng hai tệp này → chạy sau khi lane môi giới nghỉ, không song song [XM thấy lịch sử commit].
- Tệp ghép `db/matching.py:70 client_criteria … :588 responder_candidates` dùng chung bot=web; thêm hàm "xếp toàn kho" (R8) phải qua đúng `_passes_hard/_rank`, không viết luật thứ hai.
- `receiver_may_get_lead` (`db/matching.py:605`) có docstring "đăng yêu cầu cần Max, chỉ phía nhận có luật", nhưng quyết Q2 beta lại cho mọi môi giới không nợ phí có căn ≥ 40 điểm nhận lead, không trừ lượt. Hai luật phải được nối bằng một hàm (parity bot=web, luật CLAUDE.md B).
- `start-all.ps1` đang kiểm "đúng 1 bot + 1 webapp" bằng `CommandLine.Contains($botScript)`; thêm tiến trình bot khách phải sửa cả đoạn tắt bản cũ lẫn đếm (nếu không, lần chạy lại sẽ để lại bot khách trùng — bài học 17/10: 16 bot).
- Bộ đọc: `client_request` đã dùng chung cho môi giới (parser.py:1808 ...). Mọi sửa bộ đọc cho khách thuê (ru/zh/ko, che số) ảnh hưởng nhập khách của môi giới → cần test đối chiếu bot=web hiện có (`tests/test_client_request_reader.py`, `tests/acceptance/reader_en*`).
- Hạn yêu cầu 7 ngày (khách) khác hạn match_request của môi giới (`PROPOSE_TIMEOUT_SECONDS`, `db/match.py:761`) → chưa kiểm hai đồng hồ có đóng cùng nhau (`expire_requests` `renter.py:152` có đóng khách ảo, nhưng có đóng `match_requests` không: [CK]).
- Gói/lượt thử: nhánh miễn trừ chủ ảo ở 2 nơi (`db/match.py:1233`, `webapp/api.py:1384`) là bản sao; XB đã gom một nguồn nhưng nhánh `legacy` còn ở api.py. Dễ lệch [XM].

## 3. Câu hỏi chưa ai quyết (đề xuất đứng đầu)
- C1. Kênh đăng yêu cầu: (a) nhóm BROKER_GROUP_ID đang có, mọi môi giới thấy [quyết 19/10]; (b) "channel riêng" [todo mục 23]; (c) cả hai: nhóm cũ cho Pro+, channel cho đợt thử. Đề xuất (a): đã có mã đăng/giữ suất/ReplyDeepLink, một kênh thì một luồng test. Mâu thuẫn tài liệu cần Khanh gỡ.
- C2. Chạy bot khách thế nào: (a) tiến trình riêng `renter_bot.py` + sửa start-all [đặc tả R4]; (b) cùng tiến trình `bot.py` với Application thứ hai. Đề xuất (a): tách lỗi, nhưng thêm kiểm tra đếm bot trong start-all.
- C3. Chờ trước khi gửi những gì đã có: 3 giờ [Q4 đề xuất, đã nhận 23/10] hay 2 giờ "báo thật khi chưa có đề xuất" [todo mục 23]. Có thể là hai việc khác nhau (3h = gom đề xuất, 2h = báo trễ). Đề xuất: giữ cả hai nếu Khanh xác nhận, ghi rõ trong đặc tả.
- C4. Lead RID có vào luồng bot khách không? Quyết 19/10: lead chỉ nội bộ + dashboard admin, không đẩy cho khách/môi giới. Nếu đúng thì cổng AI/ML (mục 3, 27) chỉ phục vụ số liệu dashboard, không phải điều kiện của bot. Lựa chọn: (a) hoãn cổng tới sau bot; (b) làm cổng AI trước để có số lead cho dashboard; (c) làm cả hai cùng lúc. Đề xuất (a).
- C5. Mất đặc tả slice-1 (Codex62): (a) viết lại vòng 0 từ B1 + quyết định 20/10, 23/10; (b) tìm lại trong tgz `.coord/old-worktrees` (chưa thấy bản Codex62). Đề xuất (a), với bài học G9 chỉ viết 2–3 lượt đầu.
- C6. Khách cần gói gì để đăng / mọi môi giới nhận lead beta: nối với `receiver_may_get_lead` (xem mục 2). Lựa chọn: (a) Q2 beta: ai đủ điều kiện nhận, không trừ lượt; (b) chỉ Pro; (c) Pro + free còn lượt. Đề xuất (a) cho đợt thử; hàm duy nhất, có cờ chế độ thử đã có (`db/trial.py`, pilot-mode).
- C7. Tên bot + token + lệnh gõ: cần Khanh (đang chờ). Chặn S1.
- C8. SĐT: "bấm Liên hệ để xin số khách lúc bấm" [todo 23] hay "nút chia sẻ số Telegram lúc chọn môi giới" [Q3]. Có thể giống nhau; xác nhận một câu.
- C9. Ẩn căn môi giới khác sau khi khách chọn (Q11) và giá thị trường hiện cho khách (Q5): đã có đề xuất mặc định, hỏi lại khi tới lượt.
- C10. Bài tiếng Nga/Trung/Hàn: bộ đọc TN nhận 154/303 bài Nga là khách (rác) → không dùng làm cổng; bot khách (khách gõ trực tiếp) không bị ảnh hưởng, nhưng ngôn ngữ trả lời chỉ Việt/Anh (Q1). Khách gõ tiếng Nga thì trả lời gì? Đề xuất: tiếng Anh + ghi nhận ngôn ngữ.

## 4. Đề xuất chia lượt (chưa code)
Luật: mỗi lượt một cột tệp; lượt đụng `feat_match.py`/`db/match.py` không chạy cùng lượt môi giới khác đụng tệp đó.

| Lượt | Việc | Tệp sẽ sửa/tạo | Phụ thuộc |
|---|---|---|---|
| CB0 (Opus, không code) | Gộp quyết định C1–C8 thành đặc tả vòng lõi một trang + test chấp nhận cho CB1–CB2 (2–3 lượt kế, theo luật vòng 0 gọn) | `docs/design/client-bot-core-*.md`, `tests/acceptance/clientbot/*` | Khanh trả lời C1, C2, C3, C8 |
| CB1 (Codex) | Bot khách tối thiểu: /start, chào theo language_code, nhận văn bản, đọc bằng `parse_client_request`, hỏi thiếu, tóm tắt + xác nhận, lưu `create_request`, đóng/huỷ, tin hàng đợi riêng. Tắt khi thiếu token; chưa đăng nhóm | `renter_bot.py`, `feat_renter.py`, `start-all.ps1`, `tests/acceptance/clientbot/` | CB0; token (C7); db/renter có sẵn |
| CB2 (Codex, sau lane môi giới nghỉ tệp) | Hàng đợi → đăng nhóm (che số), giữ suất/đề xuất cho chủ ảo, báo khách khi có môi giới nhận, chặn id âm ở `_reveal_contacts`, đóng yêu cầu khi hết hạn đồng bộ `match_requests` | `feat_match.py`, `db/match.py`, `db/notify.py`, `db/renter.py` | CB1; rà "mọi hàm đọc có thể lộ chủ ảo" (kiểm trước, Sonnet) |
| CB3 | Khách chọn môi giới → SĐT → mở liên hệ + nhắc khách + báo trễ | `feat_renter.py`, `feat_match.py`, `db/renter.py` | CB2 |
| CB4 | Trang gợi ý + đo sự kiện (+ route) | `webapp/renter_page.py`, `webapp/server.py` (1 route), `webapp/static/v2/…` | CB3; thiết kế duyệt (CLAUDE.md giao diện) |
| CB5 | Chạy ngầm toàn kho + báo môi giới chủ căn (R7/R8) | `db/matching.py`, `renter_shadow.py` | CB2; R2 đã có |
| CB6 | Dashboard admin lead + giá thị trường + nhập bảng giá | `webapp/api_admin.py`, `scripts/import_market_prices.py` | CB4 |
| CB7 | Cổng bộ lọc lead RID (AI mọi lead, câu lệnh TN, ru/zh/ko, sửa bộ che số) | cổng ngoài repo → `client_request.py` chỉ phần che số | C4; để dành (backlog 26/10) |
| CB8 (sau) | Bậc 2: web công khai, saved search, báo thẳng khách | nhiều tệp | Đạt cổng mục 26 |

Rà trước khi giao CB1 (Sonnet, chỉ đọc, ≤60 lượt): liệt kê mọi hàm đọc `brokers/clients/match_requests` và đánh dấu cái nào chưa lọc `user_id > 0`.
Lượt đầu đề xuất: CB0 (không cần token), cùng lúc chạy rà "lộ chủ ảo" bằng Sonnet; CB1 chờ token.
