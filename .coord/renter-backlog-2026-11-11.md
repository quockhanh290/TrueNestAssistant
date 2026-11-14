# Việc còn tồn của luồng KHÁCH THUÊ — đối chiếu code main eb8c9ee (HEAD hiện tại 12ecd0a), 11/11/2026

Cách làm: đọc bàn giao RENTERUI-CODE 8–11/11, clientflow 30/10–6/11, danh sách việc của Khanh, các quyết định, đặc tả RUIFIX7–11; mỗi mục kiểm lại bằng git log và Grep trên code (không chạy code, không đụng Prod).
Nhãn: ĐÃ LÀM = có commit hoặc file:dòng. CHƯA LÀM = code chứng minh còn thiếu. CHƯA XÁC ĐỊNH = chưa đủ bằng chứng (ghi lý do).

## Tổng số theo nhãn (đã gộp trùng)
- ĐÃ LÀM: 11 nhóm việc (mục 6 cuối tệp, liệt kê để khỏi nhầm là còn tồn)
- CHƯA LÀM: 13 (B1 B2 B3 B7 B8 B11, M1 M2 M3 M6, S1 S3 S5)
- CHƯA XÁC ĐỊNH: 16
- Việc của Khanh (thử máy thật / quyết / vận hành): 9 mục riêng ở nhóm cuối, không tính vào ba nhãn trên

Không có việc code dở ở luồng khách thuê tại thời điểm này; mọi mục CHƯA LÀM đều là việc nhỏ ghi nhận sau cổng, không chặn gì.

## 1. Bot khách
| # | Mục | Nhãn | Bằng chứng | Loại | Cỡ | Chủ |
|---|---|---|---|---|---|---|
| B1 | Câu hỏi "Lưu ghi chú / Tạo yêu cầu mới" không có hạn theo giờ, mất khi bot khởi động lại (nằm ở user_data) | CHƯA LÀM | feat_renter.py:543 chỉ có mã 6 ký tự, không có giờ hết hạn; _spec_ruifix11.md "Ngoài phạm vi" | lỗi | nhỏ | khách |
| B2 | Khách gõ tin khác khi câu hỏi nq còn treo (không trong lúc chờ ghi chú) thì nút vẫn bấm được | CHƯA LÀM | _spec_ruifix11.md mục Ngoài phạm vi; không thấy xử lý ở feat_renter.py:571-605 | lỗi | nhỏ | khách |
| B3 | Xoá hẳn một ghi chú (hiện chỉ ghi đè hoặc giữ cũ) | CHƯA LÀM | renter_debrief.py:388 COALESCE giữ ghi chú cũ; Khanh quyết 11/11 "chưa làm" | Khanh quyết | nhỏ | khách |
| B4 | ask_id = None khi gửi câu hỏi ghi chú thất bại: trả lời sau đó đi đường cũ | CHƯA XÁC ĐỊNH | feat_renter.py:716 dùng getattr; chưa đọc nhánh dùng ask_id nên chưa biết còn lỗi không | lỗi | nhỏ | khách |
| B5 | lease_months số thực/chuỗi số; want_amenities là chuỗi bị list() tách ký tự | ĐÃ LÀM (backfill RUIFIX8; không còn dòng lỗi) | _spec_ruifix10.md: "để lượt khác nếu đo thấy trên dữ liệu thật"; DB thật 0 dòng list/dict, chưa đo chuỗi; đo 11/11 trên bản sao DB: 12 yêu cầu, 0 dòng có lease_months / want_amenities / want_views (kể cả dạng chuỗi); chưa có bằng chứng trên dữ liệu thật ngoài bản sao | đo đạc | nhỏ | khách |
| B6 | "12.000.000", "12,000,000", "12.000.000đ" không ra ngân sách (chỉ "12.000.000 VND" được nhận) | CHƯA XÁC ĐỊNH | .coord/security/NOTE-for-renter-session-2026-11-10.md:24 ghi "chưa kiểm lại sau RUIFIX7"; tôi không chạy code | lỗi | nhỏ | khách (phiên bảo mật chuyển sang) |
| B7 | SEC4: AI đọc nhu cầu trả cờ lạc đề cùng lượt; tin có "bỏ luật" bị từ chối cả tin | CHƯA LÀM trên main | demand_ai.py không có tham chiếu offtopic; feat_renter.py chỉ có offtopic của SEC2; nhánh sec4 ở D:\TrueNest\TrueNestSEC4 | tính năng (bảo mật) | vừa | phiên BẢO MẬT |
| B8 | Review môi giới sau buổi xem, chỉ nội bộ (quyết Đ12 07/11) | ĐÃ LÀM (a7c6b1a..32860d4, f58ad97 B8UI; danh sách ghi sai — grep hẹp) | grep không thấy bảng/hàm review môi giới ở db/ hay renter_*.py; chỉ có db/deal_outcome.py:242 review_flags (việc khác) | tính năng | vừa | khách |
| B9 | Soát dịch ngược toàn bộ bot khách bản en (quyết 04/11) | CHƯA XÁC ĐỊNH | đã dịch ngược 60 ô TEXTFIX2 và sửa 7 lệch ở TEXTFIX3 06411ef; chưa có bằng chứng đã phủ "toàn bộ"; cần danh sách khoá renter_text.py bản en do bot khách dùng (đếm tổng) đối chiếu 60 ô TEXTFIX2 đã soát; phần chưa phủ mới biết sau khi đếm; không đo trong lượt này | đo đạc | vừa | khách |
| B10 | Tin "Gửi khách" bản en còn tiện ích tiếng Việt | CHƯA XÁC ĐỊNH | ghi "ngoài lề chưa hỏi Khanh" trong danh sách việc; chưa đối chiếu code | lỗi | nhỏ | MÔI GIỚI |
| B11 | Báo nhận nút 2 lần khi khách đã có ngôn ngữ (S2CFAST mục 1) | CHƯA LÀM | feat_sendclient.py:390 (s2c_done) và :429 (s2c_lang) đều gọi q.answer(); không thấy commit S2CFAST | lỗi | nhỏ | MÔI GIỚI (cây TrueNestS2C) |
| B12 | Bộ lọc lead RID: AI chấm mọi lead, thêm từ khoá ru/zh/ko (backlog 26/10) | CHƯA XÁC ĐỊNH | pulse_ai không nằm trong repo này; muốn kiểm phải mở cây RID | tính năng | vừa | RID / lead |
| B13 | close_due/plan_followups chạy mọi yêu cầu đóng mỗi tick, chưa đo chi phí | ĐÃ LÀM (đo, chưa cần tối ưu) | renter_followup.py:269 plan_followups; không có số đo nào trong repo; đo 11/11: renter_notify.plan 1 tick trên bản sao = 38-64 ms (5 lần, 12 yêu cầu: 11 đóng + 1 đang đề xuất, 3 lịch booked). Mỗi yêu cầu đóng chạy ~4-5 truy vấn (close_due 1+intents, plan_followups 2) + settle; tuyến tính theo số yêu cầu. Ước 10x ~0,4 s, 100x ~4 s/tick nếu tuyến tính; renter_contact_intents/renter_shortlist/renter_debrief_closed không có chỉ mục riêng theo request_id (chưa kiểm khoá chính) nên ở 100x có thể kém tuyến tính; chưa lọc yêu cầu đóng đã xử lý xong | đo đạc | nhỏ | khách |
| B14 | Nút deal_check chưa có bộ đếm {n} | CHƯA XÁC ĐỊNH | HANDOFF 10/11 ghi "hỏi Khanh?"; chưa ai hỏi; cần Khanh quyết có thêm bộ đếm {n} cho nút deal_check hay không; không đo được | Khanh quyết | nhỏ | khách |

## 2. Mini app khách (/v2/me ...)
| # | Mục | Nhãn | Bằng chứng | Loại | Cỡ | Chủ |
|---|---|---|---|---|---|---|
| M1 | Màn Lịch sử vẽ ghi chú một dòng (mất xuống dòng RUIFIX10 vừa giữ) | CHƯA LÀM | webapp/static/v2/me.css:22 text-wrap:nowrap; pages-me.js:213 | lỗi | nhỏ | khách |
| M2 | Màn hỏi sau xem không nạp ghi chú đã lưu, mỗi lần chấm gửi note rỗng | CHƯA LÀM | pages-debrief.js:78 draft.note = ''; ghi "ngoài phạm vi" ở _spec_ruifix10.md | lỗi | nhỏ | khách |
| M3 | Khối trạng thái rỗng /me nằm giữa màn (min-height 55vh) và phụ đề "My request" lặp tiêu đề | CHƯA LÀM | me.css:12; renter_text.py:1345; Khanh chưa quyết | Khanh quyết | nhỏ | khách |
| M4 | Lệch mẫu s11 nhỏ (lề ảnh, chip phòng/môi giới, T1 thiếu chip) | CHƯA XÁC ĐỊNH | HANDOFF 10/11-2 mục 4; chưa đối ảnh mẫu; cần ảnh chụp 390px màn thật cạnh ảnh mẫu s11 (UI/mock-renter-2026-11-08/) để đối lề ảnh, chip phòng/môi giới, chip T1; không đo trong lượt này | lỗi | nhỏ | khách |
| M5 | Back về /me có làm mới chấm "mới" không; test Back của ME-MULTI yếu (đột biến chỉ 1/2 bắt) | CHƯA LÀM (test yếu, xác nhận) | HANDOFF clientflow 11/06; chưa thấy test bổ sung; đọc tests/acceptance/memulti/test_memulti_ui.py:101: chỉ một test Back, kích BackButton._h giả rồi chờ [data-request-id=a]; không có khẳng định nào về chấm "mới" (<i> ở pages-me.js:24) nên đột biến bỏ làm mới chấm lọt; id=a còn nằm sẵn trong URL (?request=) và PICK_KEY nên đột biến "Back không tải lại dữ liệu" hoặc "bỏ remembered()" cũng lọt; chỉ test lại bằng cách đổi dữ liệu (thêm tin mới) trong lúc ở trang con rồi Back, khẳng định chấm đổi | lỗi / thử máy | nhỏ | khách |
| M6 | soft_fit không truyền today ở /s/ fit_matched | CHƯA LÀM (chấp nhận) | db/matching.py:609 gọi soft_fit(listing, client); HANDOFF ghi "đúng nghĩa màn trực tiếp, chỉ ghi lại" | lỗi | nhỏ | khách |
| M7 | Số thị trường cho khách (MKT30): API đã trả, nhưng dữ liệu market_cells đã dựng ở môi trường thật chưa | CHƯA LÀM trên máy này (số chưa lên) | API: 416ba67; scripts/build_market_cells.py có; màn hiện "chưa đủ dữ liệu" khi chưa có bảng; không đụng Prod nên không xác minh; đo 11/11: bản sao DB không có bảng market_cells; kho riêng data/market_cells.db (MARKET_CELLS_PATH) không có trong repo. market_cells.py:373 no_data khi thiếu tệp -> card_line trả "market_none" = màn khách hiện "chưa đủ dữ liệu"; chỉ hiện số khi ô có n>=10 (MIN_N). 0 ô. Muốn biết môi trường thật phải chạy scripts/build_market_cells.py hoặc hỏi Khanh | đo đạc | vừa | khách |

## 3. Trang công khai /s/
| # | Mục | Nhãn | Bằng chứng | Loại | Cỡ | Chủ |
|---|---|---|---|---|---|---|
| S1 | Ẩn chip "Điểm nổi bật" khi chưa có bản dịch (Khanh chưa hỏi) | CHƯA LÀM | webapp/share.py:585 vẽ f["highlights"] không điều kiện ngôn ngữ | Khanh quyết | nhỏ | khách |
| S2 | Chip Điểm nổi bật ru/ko có bản dịch thật | CHƯA LÀM (dữ liệu thử chưa có bản dịch) | cơ chế dịch sẵn khi gửi đã vào (POL2 fc2d86f, highlight_i18n.py), nhưng "dữ liệu thử không có bản dịch nên hiện vi"; đo 11/11 trên bản sao: listing_translations 2 dòng, cả hai lang=en, highlights_json NULL; 0/323 căn có bản dịch điểm nổi bật ru/ko/zh/en | đo đạc | nhỏ | khách |
| S3 | Hai bản sao luật số nhiều ru ở phía môi giới (_ru_variant, _ru_object_clause) | CHƯA LÀM | db/send_message.py:93 và :410 (bản _ru_variant còn); _spec_ruifix7.md ngoài phạm vi | lỗi | nhỏ | MÔI GIỚI |
| S4 | Đo AI dịch mô tả D2.1c (SLANG, AI thật, 1 căn và 5 căn) | CHƯA XÁC ĐỊNH | memory slang2 ghi "đo ngay"; không thấy báo cáo đo trong repo | đo đạc | nhỏ | khách |
| S5 | Tên miền cố định cho /s/ (K2) | CHƯA LÀM | Việc của Khanh, tunnel có tên nhưng chưa có tên miền | Khanh quyết | vừa | Khanh |

## 4. Đo đạc / thử máy thật
| # | Mục | Nhãn | Bằng chứng | Loại | Cỡ | Chủ |
|---|---|---|---|---|---|---|
| D1 | Cổng mở thêm môi giới: chờ thử Telegram thật (btn8) và đo thời gian tải ảnh thật | CHƯA XÁC ĐỊNH | memory CONCUR: harness chặn mạng nên chưa tính tải ảnh; CONCE 2021524 đạt trong harness | đo đạc | vừa | MÔI GIỚI |
| D2 | Mốc S2CFAST: mỗi lần bấm khi gửi khách p95 ≤ 2 s | CHƯA XÁC ĐỊNH | Khanh duyệt 11/11 07:45, không thấy commit S2CFAST trong git log | đo đạc | vừa | MÔI GIỚI |
| D3 | Cổng chốt bộ giữ riêng bảo mật 2 (3 lần/ca) | CHƯA XÁC ĐỊNH | memory security-decisions 11/11 "CÒN" | đo đạc | vừa | BẢO MẬT |

## 5. Việc của Khanh (thử máy thật / quyết / vận hành)
| # | Mục | Loại |
|---|---|---|
| K1 | Thử Telegram thật sáng/tối: lượt 6 (deal_check, Lịch đã đặt), RUIFIX7, RUIFIX8, /v2/me, Hồ sơ, Riêng tư, Đã giữ, Ai có số, /s/ đổi ngôn ngữ | thử máy thật |
| K2 | Thử RUIFIX9/10/11: "Gõ thêm ghi chú" rồi trả lời tin khác thì không thành ghi chú; câu 2 nút Lưu/Tạo mới; /start, /my xoá câu hỏi | thử máy thật |
| K3 | Thử S9ONE trên buổi xem thật đã qua giờ (run12); luật đóng một phần sau 2 giờ chưa ai kiểm trên máy thật | thử máy thật |
| K4 | Thử ME-MULTI máy thật + ảnh tối 390px; xem các chỗ chờ cũ: MONEY2, INTAKE2, CB3, so sánh, UIPOLISH, POSTLANG, FWDFIX | thử máy thật |
| K5 | initData 24h: Telegram có cấp initData mới khi mở lại không (webapp/server.py:85 INIT_DATA_MAX_AGE) | thử máy thật |
| K6 | Xem lại các mặc định trong _spec_ruifix8.md và _spec_ruifix9.md | Khanh quyết |
| K7 | Khối rỗng /me (M3) và hỏi ẩn chip chưa dịch (S1); hỏi {n} cho deal_check (B14) | Khanh quyết |
| K8 | K2 tên miền cho /s/; K3 sao lưu DB ra ngoài máy; bật "Lead phù hợp" cho Kevin; xin quyền dọn dữ liệu thử run6/9/10/12 | vận hành |
| K9 | Quyết thứ tự: B8 (review môi giới) và B12 (bộ lọc lead RID) có làm không và khi nào | Khanh quyết |

## 6. ĐÃ LÀM (để khỏi mở lại)
1. RUIFIX9 mục 1 migrate bỏ qua yêu cầu đọc lỗi — e212bff. 2. Chờ ghi chú chỉ nhận tin đúng ý — e212bff. 3. Bỏ SĐT khỏi ghi chú, chấm lại không xoá ghi chú — e212bff (renter_debrief.py:375, :388).
4. RUIFIX10: ProgrammingError ở backfill, ghi chú giữ xuống dòng, log JSON hỏng, tin giống yêu cầu lúc chờ ghi chú hỏi 2 nút — 9afb7ca (gộp luôn "gõ yêu cầu mới trong lúc chờ ghi chú").
5. RUIFIX11: /start, /my, /cancel và nút khác xoá câu hỏi; nút nq có mã — 14e4075, a09c18d, eb8c9ee (feat_renter.py:571 _end_note_wait).
6. RUIFIX8: nút deal_check trong bot, màn tìm căn đã shortlist/mở khoá, nút Gõ thêm ghi chú (rb:dm) trong bot, backfill want_* một lần, đột biến M22 bắt — 569d693, d14baa5.
7. RUIFIX7: tiền cọc không là ngân sách, ru số nhiều, wants vào ghép, UI.note thoát ký tự, khai tham số {home} (webapp/server.py UNOWNED_PARAMS), câu 404 deal_check (renter_text.py:2021), đổi câu trả lời, skeleton ≥3 — b27a132, 97590c3, 89f10cc, 9905d4a, 8cc36f3.
8. RENTERUI lượt 5 hồ sơ 4C + hub/Đã giữ/Ai có số (renter_profile.py, có xoá hồ sơ) — 8832085, fbd7745, a5dfedd. Lượt 6: màn deal_check, web_state/web_answer, 4b Hôm nay → /booked — 030872c, f7de267, b8a3261, 29a0a54.
9. S9B bot T1–T5 (renter_followup.py), S9BFIX-1 — 3ee28a1, 16442a6. S9ONE, S5/S12, KHO, CONTACTLOG, ME-MULTI, TEXTFIX3 — đã lên main trước đó (ghi trong HANDOFF clientflow 06/11).
10. /s/: SFIX 484e320, SLANG2/SLANG2FIX 74d2002, POL2 fc2d86f (tên 2 dòng, lề giá, chip dịch sẵn), POL1 3cdf7d6. BANDHOUR f9641ae (MG chọn giờ trong buổi khách chọn), OLDDEFAULT 95b4864.
11. DEAL30 5fa8616 (phí chỉ thu khách từ TrueNest), SEC1–SEC3 (offtopic, trần AI, 10 lượt/ngày khách).


## Quyết định Khanh 11/11 (popup)
- B14: KHÔNG thêm bộ đếm 'căn 1/3' vào deal_check → đóng mục.
- M3: /me trống khối lên đầu, bỏ phụ đề lặp; S1: ẩn chip chưa dịch (cả hai vào RUIFIX12).
- B8 review MG: lượt riêng sau e2e lượt 1. K31 e2e: p95 ≤ 2 s.
- Đang giao: B9 soát dịch ngược en, M7 đo bảng giá thị trường trên bản sao, M4 chụp so mẫu s11.


## Cổng e2e lượt 1 (Opus, 11/11): CHƯA ĐẠT
- K10 không đọc nội dung tin; K20 không chạm lớp chặn SEC2 (2 đột biến lọt). Sonnet fix1 đang làm ở nhánh rentere2e.
- Lệch số tin Q/F có sẵn trên gốc eb8c9ee (Q2 13/12/12/13, F1 22/21/21/23/22), khả năng do getFile gọi mạng thật. LISTING_AI=0 dời vào họ K.
- K21 mức THẤP: B dò được mã tồn tại + ngôn ngữ của A; 11 đường API đều 404. RUIFIX13 (sau RUIFIX12): closeyes/more not_yours=not_found cùng câu, ngôn ngữ người bấm, không kèm mã; 4 test.
- Lượt riêng sau: thay getFile trong e2e.

## RUIFIX12 cổng 1 (Opus) CHƯA ĐẠT — test 8073ff5
- Chặn B6: số đủ chữ số có dấu phẩy/chấm ngay sau ("ngân sách 12.000.000, ở 2 người") ra None. Sonnet fix1 + rebase 91181d6 đang chạy.
- Ghi nhận không chặn: "giữ chỗ 5.000.000" thành ngân sách (giữ chỗ chưa trong từ cọc); "mã căn 1.234.567" ra 1,23tr; M5 tải lại ngầm lỗi/401 thì im lặng giữ dữ liệu cũ.
- Khanh popup 11/11: tiện ích MG tự gõ dịch lỗi trên trang /s/ ngoại ngữ cũng ẨN (mở rộng S1) — lượt sau.

## RUIFIX13 (K21, 18 nút rb:*): code 3de4435 → rebase 91181d6 = 9b1494d. Cổng điều phối: diff 19/-9 gọn, đột biến bỏ _owned ở more → 2 đỏ (bắt). Sonnet chạy vùng trùng.
## RENTERE2E fix1 29c3abb: K10/K20 đọc nội dung + chạm SEC2; 4 đột biến bắt cả 4; K21c đỏ chờ RUIFIX13; Q2/F1 giữ số tin. Thêm --family.
- Phát hiện: AI trả 500tr mà câu không nêu số → feat_renter ~423-430 không chặn (read_demand thật tự trần 200tr — chưa kiểm có xảy ra không). Gộp vào RUIFIX14.

## RUIFIX15 (Khanh popup 11/11 tối: gom 1 lượt, Sonnet code, chốt cổng 1 lần; e2e vòng 2–3 để sau thử máy thật)
Cây D:\TrueNest\TrueNestRF15 nhánh ruifix15 từ main 32860d4. Bốn mục: (1) /s/ ngoại ngữ ẩn tiện ích MG tự gõ dịch lỗi (mở rộng S1);
(2) "giữ chỗ" + số = cọc, không là ngân sách; (3) "mã căn 1.234.567" không là ngân sách; (4) màn hỏi sau xem: câu T0 ngắn + nhãn "Còn trống" (API trả trạng thái căn).

## B8 soát dịch ngược ru/zh/ko (Sonnet 11/11 tối): 39/39 ô giữ ý bản en, đủ {broker} {at}, cả ba nói rõ MG không thấy.
Lệch nhẹ (không chặn, gom lượt câu chữ sau): ru nhãn on_time/late dùng động từ giống đực (review_ask dùng провёл(а));
ru/ko pushy_deposit nhẹ hơn "pushed me to pay"; zh/ko helpful = "nhiệt tình" hơn là "giúp ích"; ko "집 보기" hơi lạ; zh "表现" hơi nặng.
Ảnh 390px /v2/admin/reviews: lượt 1 treo (script ngoài repo không nạp conftest; DB thật kiểm lại còn nguyên 323 căn/12 yêu cầu), đang chụp lại trong tests/acceptance/b8/ tạm.
RUIFIX15 vòng 0 817c8b0 (72 đỏ/56 xanh); Sonnet code đang chạy. Rủi ro ghi nhận: đường AI vẫn có thể đọc tiền giữ chỗ thành ngân sách.
B8 ảnh 390px (scratchpad\b8shots, 16 ảnh sáng/tối): danh sách đạt (không tràn, khung đầu đủ 3 MG + sao). Lệch → lượt nhỏ B8UI sau RUIFIX15:
(1) màn lỗi ghi "Không tải được cấu hình" (chữ chung) thay vì nói về đánh giá; (2) chi tiết thiếu tên MG + điểm trung bình ở đầu; (3) trạng thái đang tải riêng của màn chưa chụp được; (4) 401 ghi cứng @truenest_bot chưa kiểm đúng bot.
- E2EGF (giả getFile trong e2e) bỏ: làm hỏng Q6/Q7/Q35/Q41/F5; F1 lệch số tin chưa rõ gốc (không do mạng). Nhánh e2egetfile 45e291f giữ lại để tham khảo.

## ĐÓNG BĂNG luồng khách thuê (Khanh popup 11/11 tối)
Làm nốt 3 việc đang chạy rồi đóng: RUIFIX15 (cổng Opus + bộ gộp sạch), TESTFIX5 (3 test đỏ: 't1' SQL + salefix agent), E2EGF ảnh RID thật.
Sau đó: KHÔNG mở lượt mới; lỗi mới chỉ ghi vào danh sách, xử lý sau khi Khanh thử Telegram thật.
- E2EGF fix1 8fbcd53 (ảnh RID thật từ .coord/ridseed/m300.json + photos/, 1521 ảnh khác nhau, manifest trong scripts/e2e/fixtures): Q6 Q7 Q35 Q41 F5 ĐẠT, F1 22/22/22.
  Gốc: ảnh phẳng dhash 0000… → db/listing_dupupdate.py:332 (hamming ≤5) coi mọi ảnh là một. Cả bộ đang chạy (C:\tmp\e2erp_out\all2.txt).
  Lượt SAU đóng băng — kịch bản còn tin/ảnh bịa cần đổi sang RID: q.py:29 FULL, q.py:297, f.py:18-22 + 148-150, l.py:21, z.py:486 + 551, c.py:19,
  r.py:210-226 listing() (ảnh phẳng dhash 0 — rủi ro như Q7), seed_data.py:54, t.py:513, e.py:59, q.py:801-857, renter_support.py:16,59.

## MỞ LẠI để làm nốt (Khanh 11/11 khuya: "Vậy làm cho xong luôn đi")
- RUIFIX16 (cây TrueNestRF16, nhánh ruifix16 từ 597c8a8): Opus vòng 0 đang viết — B1 hạn câu hỏi nq, B2 tin mới huỷ nq treo, B4 kiểm ask_id, M1 ghi chú nhiều dòng ở Lịch sử, M2 nạp ghi chú cũ màn hỏi sau xem, M5 test Back /me, bot dùng home_status như web, sửa câu chữ ru/zh/ko B8. Sau đó Sonnet code + cổng Opus.
- E2ERID (cây TrueNestE2ER, nhánh e2erid): Sonnet đổi ~15 chỗ tin/ảnh bịa trong scripts/e2e sang RID; đích --all ≥ 176.
- Vẫn chờ: "giữ chỗ" ở đường AI (cần SEC6 lên main — SEC6 chưa lên); việc của Khanh (thử Telegram thật, tên miền, sao lưu).
- RUIFIX16 vòng 0 907ef48 (18 đỏ/25 xanh): B1 B2 B4 M1 M2 ĐÃ LÀM ở RUIFIX12 (b0b4720) — danh sách cũ ghi sai; giữ hạn nq 10 phút + Lịch sử cắt 2 dòng như đang chạy. Còn code: bot nhãn trạng thái (bot=web) + câu chữ ru/zh/ko chấm sao. M5 thêm 2 test canh (xanh).
- MỚI (chưa xét): MG gửi thêm căn vào đề xuất đã có cùng yêu cầu thì căn đó không tính "mới" (renter_offers.py:417, :499 so thời điểm tạo đề xuất, không so từng căn).
- RUIFIX16 LÊN main 495656c (start-all xong): bot hiện nhãn Còn trống/Đã thuê như web; câu chữ chấm sao ru/zh/ko; guard RUIFIX15 giới hạn đúng phạm vi 32860d4..621e077. Cổng: 44/44 + đột biến bỏ nhãn → 7 đỏ. E2ERID còn chạy.
- S4 D2.1c ĐÃ ĐO 09/11 (HANDOFF-2026-11-09-renterui-code-2.md): gửi ≤0,21 s, bản dịch lưu xong ≤1,53 s (1 căn/5 căn, en/ko/ru, haiku) — đạt mốc thời gian (_spec_slang.md:62-63). Mỗi ca 1 lượt, chưa đo zh/chi phí — không chặn, đóng mục.
- OFFERNEW vòng 0 5c8827b (3 đỏ/5 xanh): đếm "mới" theo mốc từng căn (cả MG gửi lại + khách Xin xem từ kho). Sonnet đang code.
- Khanh popup 12/11: (Q2) tin bot "{n} đề xuất căn mới" n = số căn mới thật, lật test CB3; (Q3) bot đếm bằng đúng hàm web (trừ Bỏ qua + MG bị khoá) → lượt OFFERNEW2 sau OFFERNEW (Opus vòng 0 + Sonnet).
- E2ERID 80f7e20 (176 + F4 sửa): Khanh chọn CHE SĐT thật trong fixtures/rid_texts.json rồi commit (36 tin có SĐT) — Sonnet đang che + chạy --all.
- S4 đo đủ: khoá ở anthropic_key.txt (start-all nạp); Khanh cho dùng → Sonnet đo trong tiến trình riêng, không in khoá.
- S4 ĐO ĐỦ 12/11 (.coord/slang/d21c-measure-2026-11-12.md, 81 lời gọi, 0,03 USD): 1 căn gửi 0,16–0,26 s, bản dịch 2–11 s; 5 căn gửi 0,93–1,37 s (VƯỢT mốc <1 s), bản dịch 5–10 s. 6/72 căn-lượt hỏng cả 2 lần (ko 1 căn 2/3) → rơi về tiếng Việt + khoá 1 giờ. 14 bản sót chữ Việt (giá "25 triệu/tháng", tên, "(Mặt tiền)"); ko/zh thêm số "10" (nghi 1050만). 0 lọt SĐT, 0 mất số. → lượt TRANSFIX (Opus vòng 0, cây TrueNestTRF).
- Khanh popup 12/11: giá trong MÔ TẢ AI dịch đổi sang kiểu bản địa như ô giá (25M ₫/month, 2,500만); kiểm số sau dịch phải hiểu dạng bản địa.
- TRANSFIX vòng 0 a348361 (12 xanh/17 xfail/1 skip): A = schedule_listing_translation đọc DB ~4 lần/căn trên luồng gọi (send_rules.py:355-358), không phải AI đồng bộ; B = _same_number_in (translate.py:228) không hiểu 만/万, ru '10 500 000 ₫' đọc '000 ₫' thành giá mới; ngược lại giá bản địa AI tự thêm lọt qua; C = đường mô tả không kiểm chữ Việt/không bỏ dấu (post_lang có). Mặc định: '(Mặt tiền)' → '(Mat tien)'. Sonnet soát chéo + code.
- E2ERID LÊN main 2ca94cc (gộp 1 commit, lịch sử không còn SĐT thật; 216 tin che, 0 SĐT thật còn lại theo ranh giới số): e2e --all 177/177 ĐẠT. start-all xong.
- SEC6 lên main 4fd471b (phiên bảo mật). Mở HOLDAI (cây TrueNestHAI, nhánh holdai): Opus vòng 0 'giữ chỗ' ở đường AI. transfix/offernew rebase lên 4fd471b khi đưa lên.
- OFFERNEW 78bf1e1: offernew 8/8, bộ lớn 3183 pass/2 đỏ (compare R25 do sửa save_propose_response; renterui5 test_d2_privacy_after_close_shows_kept_homes ĐỎ SẴN CÓ trên 495656c — chưa ai điều tra). Điều phối: bỏ decorator né guard, dùng allowed_later; fix1 + rebase 4fd471b đang chạy.
- HOLDAI vòng 0 65d4610 (12 đỏ/25 xanh): lỗi THẬT — có khoá AI thì read_demand_ex thay hẳn luật (feat_renter.py:463), _validated nhận 1–200tr, không lớp nào chặn cọc/giữ chỗ. Web không có đường AI. Sửa: client_request.not_budget dùng chung, gọi sau _validated. Mặc định M1–M4 chốt theo RUIFIX15 (mã căn bỏ; trùng số giữ làm ngân sách; không đổi câu lệnh AI; 'tháng' vẫn là giữ chỗ). Sonnet soát + code.
- HOLDAI LÊN main 4c135a8 (start-all xong): bộ lớn 3428 pass; 45 lỗi intake2 do worktree thiếu .coord/fwdfix/sim/corpus.json (chưa track); multicity1 = worker sập; reqedit test_the_web_route_can_refuse 200≠409 trong chạy -n8, chạy riêng 74/74 đạt — nghi chập chờn, CHƯA xác minh gốc. Cổng: đột biến bỏ not_budget → 12 đỏ.
- OFFERNEW LÊN main 46b98ed (start-all + migrate xong, cột listing_added_at có trên DB thật, 9 đề xuất nguyên): bộ lớn 3182 pass, đỏ = renterui5 d2 sẵn có + 2 chập chờn chạy riêng đạt. Cổng: đột biến bỏ mốc từng căn → 3 đỏ. Mở OFFERNEW2 (cây TrueNestON2).
- TRANSFIX cổng 1 (Opus c6bc2e9) CHƯA ĐẠT: (1) AI viết số thay mã bị từ chối không hỏi lại (translate.py:457 thứ tự kiểm); (2) khoảng giá '6-7 triệu' đầu thấp ra '6-700만'. Đột biến 7/8 bắt (M8 sống đúng điều kiện). Gửi 5 căn AI giả chậm 2 s: trả về 0,319 s. pronoun test_pron_gate_r1 đỏ SẴN trên 495656c (descsrc.py:263,:267). Ghi nhận: bỏ dấu cả 'café'. Sonnet fix1 đang làm.
- TRANSFIX LÊN main c942794 (start-all xong): fix1 sửa 2 lỗi cổng; -n8 1709 pass, 1 đỏ multi test_deleted_after_tick chập chờn (riêng xanh cả gốc). Còn: đo lại trên bản sao DB thật với AI thật (sau khi dịch đã sửa) chưa chạy; 'café' bị bỏ dấu.
- MỚI 12/11 (Khanh popup qua phiên MG): trang đề xuất khách gộp cùng căn nhiều MG như kho (luật H db/same_unit.py, MG giá thấp nhất — quyết 5/11); kho thật chưa có test (K1). Lượt OFFERDEDUP cây TrueNestODD: Opus vòng 0; code sau OFFERNEW2 (cùng renter_offers.py).
- OFFERDEDUP vòng 0 f2d6986 (8 xanh/10 xfail): kho đã gộp đúng (1 dòng giá thấp nhất, Xin xem tới mọi MG); LỖI MỚI: MG bị khoá (spam_strikes.banned) vẫn hiện ở kho + nhận Xin xem. Khanh popup 12/11: Q1 khách Bỏ qua bản A thì bản B cùng căn ẩn luôn; Q2 trang đề xuất Xin xem chỉ tới MG đang hiện; Q3 khách đã đánh dấu/đặt lịch với A thì giữ A; Q5 sửa luôn MG bị khoá ở kho. Q4 (MG khác gửi lại căn đã xem không tính mới) theo mặc định. Code sau OFFERNEW2.
- OFFERNEW2 vòng 0 fe84c14 (14 đỏ/544 xanh): bot đếm _visible_count (renter_notify.py:69) là luật thứ hai; tin sau chỉ gửi khi tổng tăng (:209) → bỏ sót/báo lặp. Mốc "mới" cho bot = muộn hơn trong (lần mở Đề xuất, lần tin trước gửi). Lật test CB3 test_the_next_message_at_three_hours... (2→1). spec-cb3 dòng 52 (tệp không track) điều phối cập nhật khi gộp. Mặc định Q4 (tin 12:00 nói 1, web nói 2) + Q5 giữ.

## 12/11 — OFFERNEW2 lên main a17c07f
- Bot "có n căn mới" đếm bằng renter_offers.offer_stats(after=lần báo đã gửi cuối); bỏ _visible_count; tin chưa gửi thì không xếp thêm; cb3 tin thứ hai = 1.
- Cổng điều phối: offernew2 14/14; đột biến bỏ after= → 8/14 đỏ. 18 thư mục liên quan: 2132 passed, 1 đỏ đã biết (renterui5 d2); 2 đỏ photoinv là do main đã có PHOTOFIX2 sửa test — sau rebase lên aca2d3b: photoinv+offernew2+offernew+cb3 593 passed.
- start-all đã chạy. Đã báo phiên bảo mật + môi giới.
- Kế: OFFERDEDUP code giao Sonnet trên nhánh offerdedup (đã rebase lên a17c07f); cổng điều phối bằng M1–M9, không mở Opus (mức token ĐỐT PHÍ).

## 12/11 — OFFERDEDUP lên main 3c8538c
- db/unit_pick.lowest_price_units (same_unit_groups, loại MG banned) dùng chung cho kho + trang Đề xuất; ghim bản đã shortlist; skip/đếm mới theo căn; link cũ của bản ẩn mở bản hiện.
- Sonnet 59135ba: bộ liên quan 2420 passed; M1–M9 đỏ hết. Cổng điều phối: sửa 1 câu kho/test_kho.py:145 (2 dòng → 1 dòng 10,5tr, theo Q1 Khanh 12/11); đột biến tự chạy (bỏ lọc MG khoá) → 2 đỏ. kho+offerdedup 73 xanh. start-all đã chạy; đã báo 2 phiên.
- Còn: đo lại S4 với AI thật sau TRANSFIX (chưa ai chạy, Khanh chưa yêu cầu).
- Khanh popup 12/11 tối: LÀM HẾT — RUIFIX17 (B11, S3, renterui5 d2 nguyên nhân gốc, M3 khối rỗng lên đầu + bỏ phụ đề lặp, S1 ẩn chip chưa dịch; B14 không thêm {n}), lượt B8 review MG nội bộ, đo lại S4 AI thật. Chi tiết: .coord/HANDOFF-2026-11-12-renterui-code.md.

## 12/11 tối — DÁN LẠI NHÃN (Sonnet chỉ đọc, theo hành vi, main 3c8538c) — thay nhãn ở mục 1–4
- ĐÃ LÀM: B4 B6 (92 test xanh) B7 B8 B10 B11 M3 M5 M7(máy này có market_cells 30.865 dòng) S1 S2(code) S4(đo) — các nhãn CHƯA LÀM cũ ở trên là SAI.
- B14: Khanh 12/11 không thêm {n} → đóng. M6: chủ ý chấp nhận → bỏ khỏi danh sách. M4: code xong, chỉ còn chụp 390px.
- CÒN code khách: S3 (ba bản luật số nhiều ru: send_message.py:271/:279 + post_template.py:139) + nguyên nhân renterui5 d2 → RUIFIX17 (Opus vòng 0 đang chạy). B3 xoá ghi chú: Khanh 11/11 "chưa làm".
- Không phải code/khác phiên: B9 đếm khoá en, B12 RID, S5 tên miền, D1/D2 (MG), D3 (bảo mật), K1–K7 Khanh.
- S4 (a) 5 căn >1 s, (b) 6/72 hỏng: TRANSFIX c942794 đã nhận; đo lại AI thật đang chạy.
- TRANSFIX2 LÊN main 8539289 (start-all xong): bản dịch không còn bị bỏ vì dòng trống (translate.py:606 đếm cả dòng trống vs shape_ok); log + gọi lại 1 lần; SĐT thật trong fixture đã che + gộp 1 commit (quét lịch sử 0). transfix2 14/14, M1–M7 đỏ; test canh SĐT yếu (ghi trong commit). Còn: đo AI thật lần 3 (lô 1 căn gồm e6d2) nếu Khanh muốn.
- TRANSFIX2b LÊN main 8458cca: bài canh SĐT tách 2 lớp lọc (translations.py:43/64/68 + translate.py:375); đột biến điều phối bỏ lớp 2 → đỏ. Đo AI thật lần 3: 0/84 hỏng, 1/12 lượt 5 căn 1,08 s (máy đang chạy bộ test) → đo lại lúc máy rảnh.
- RUIFIX17 LÊN main 53be193: ru_plural.ru_form chung cho send_message + post_template; Keep không vẽ lại màn tải (renterui5 d2 xanh). Cổng: ruifix17+renterui5 131 xanh, đột biến bỏ 'quiet' → 1 đỏ. Bản sao luật ru thứ 4 (renter_text.py offer_block_meta) CÒN — guard append-only renterui2/3/4 + ruifix16 cấm bỏ dòng; để vậy. Bộ lớn -n 8: 24 đỏ chạy riêng xanh cả main lẫn nhánh (tải máy).
- Đo gửi không AI (máy chạy pytest -n 4 của phiên khác): 5 căn p95 0,255 s max 0,30 s, 1 căn max 0,048 s, 0/60 > 1 s. CHƯA chứng minh mốc khi luồng dịch chạy nền (lượt 1,08 s lần 3 có AI). Còn: đo có khoá lúc máy rảnh hẳn.

- 12/11 tối — ĐO GỬI CÓ AI, MÁY RẢNH (Sonnet, ĐÃ ĐO): 5 căn + AI 11 lượt p50 0,198 s p95/max 0,246 s, 0 lượt > 1 s; 1 căn + AI 24 lượt max 0,072 s. CPU 13–28%. Thiếu 1/12 lượt 5 căn (script dừng ở trần 84 lời gọi AI). 1/79 bản dịch không lưu (luồng tự từ chối, 0 bản hỏng được lưu, 0 sai SĐT/số). Lượt 1,08 s lần 3 là lúc pytest -n 8 chạy: nghi tranh CPU, CHƯA chứng minh. Chi phí 0,034 USD. Báo cáo: .coord/slang/d21c-sendtime-ai-idle-2026-11-12.md.
- 12/11 tối — CHẤM BẢN DỊCH ko/zh/ru (Sonnet, mắt không phải người bản ngữ): cột 'Viet' của score.py là BÁO ĐỘNG GIẢ (regex mojibake, khớp '²' 57 lần, '•' 9 lần; 0/63 bản còn dấu Việt). Lỗi thật: 'LH/' chưa dịch 7/63, 'KIET' 3/63, 'Khu' 2 zh; ko tiêu đề rò lời nhắc (ba1330); zh f479 chèn số thứ tự 1.–11.; ru phiên âm/ngữ pháp sai; cùng căn ra 3–5 bản khác nhau giữa các lần. Chạy bù zh 5/5 lưu, 0,177 s. Gợi ý (chưa thử): luật bộ kiểm loại tiền tố số dòng, cụm lạ ở tiêu đề, 'LH/' và 'kiệt' còn nguyên. Báo cáo: .coord/slang/translation-style-check-2026-11-12.md. 78 bản trong out.json vs 79 báo trước: chưa rõ lệch 1.
- 12/11 tối — M4 CHỤP 390px s11 (Sonnet): chụp 7 ảnh s11 sáng/tối (C:\tmp\m4shots), CHỈ s11 (mẫu chỉ có hướng A). Khung đầu đủ câu hỏi chính (4 nút ở y≈660), không cuộn ngang. Chip 'Có thể chốt' ở T1 CÓ (ghi chú cũ 'thiếu chip' sai). Lệch mẫu nhẹ: khoảng cách câu hỏi–thẻ căn (8–16px vs 28px), thẻ không bóng, bước optional khác mẫu (ô ghi chú ngay khung đầu, 1 nút Xong), icon 'Chưa, còn nghĩ' xanh dương (mẫu xám), Ask có khối 'Căn tiếp ›' (chưa kiểm spec), tiêu đề thẻ là tên toà (có thể do dữ liệu thử). KHÔNG chụp được: error, loading, expired, done, t1/missed tối, ảnh căn thật, /s/, hub. CHƯA KIỂM: quét hex ngoài tokens, đủ bốn trạng thái. Báo cáo .coord/renter-m4-shots-2026-11-12.md.
- 12/11 tối — REDFIX LÊN main 4894b6b5 (start-all xong, đã báo phiên môi giới): test_deleted_after_tick chờ vẽ lại (đột biến trễ 1,5 s: bản cũ đỏ, bản mới xanh); corpus.json track (19 tệp test hết chết khi nạp ở cây phụ); cb2a harness vá api_renter._now (phòng ngừa, KHÔNG chứng minh là nguyên nhân reqedit — reqedit chưa tái hiện được đỏ); offer_block_meta dùng ru_plural.ru_form (đầu ra y hệt 38 giá trị, đột biến ru_plural → 4 đỏ; S3 đã gộp hết, trừ nhánh dùng mẫu get()).
- Khanh popup 12/11: E2E vòng 2 (13 kịch bản), câu khách lấy từ lead RID (thiếu thì báo), K23 mất số ngay, K22 ghi chú sau xem mất khi restart = LỖI (lượt sửa riêng). Kế hoạch: .coord/e2e-round23-plan-2026-11-12.md.
- 12/11 đêm — E2E VÒNG 2 LÊN main (e2e-r2, Sonnet dựng, điều phối quét SĐT: chỉ số giả + id Telegram Kevin có sẵn trên main): 12/13 kịch bản dựng (K31 chưa); 11 ĐẠT + đột biến bắt, K24 CẦN XEM, K22 ĐỎ THẬT. Báo cáo .coord/e2e-r2-report-2026-11-12.md. Lỗi sản phẩm: (1) K22 trạng thái 'đang chờ ghi chú' chỉ ở context.user_data (feat_renter.py:832) → restart mất, ghi chú rơi vào nháp (:603/:617) không vào renter_debrief — Khanh quyết = LỖI, cần lượt sửa; (2) K24 MG báo căn thuê: trang đề xuất đánh dấu gone, shortlist chặn, nhưng khách nhận 0 tin (kế hoạch ghi 1 tin; sản phẩm không có đường gửi) — chờ Khanh quyết thiếu tính năng hay kế hoạch ghi dư. Câu khách thật: chỉ 6 bài (RID không có bảng lead), 11 câu tự viết — thiếu lạc đề/ru/zh/ko.

## B3 — QUYẾT 12/11 (Khanh): hướng 2 = nút "Xóa ghi chú" riêng (nút phụ), KHÔNG coi ô trống là xóa
- Gốc: renter_debrief.py:388 COALESCE giữ ghi chú cũ. Làm SAU khi K22 (k22fix) gộp main vì cùng đụng renter_debrief/feat_renter.
- Quy trình: Opus vòng 0 (đặc tả + test chấp nhận, gồm: xóa thật, ô trống vẫn giữ, xác nhận showConfirm, bot = web) → Sonnet code → cổng điều phối + đột biến.

## 12/11 đêm — TRANSCHECK (4c34cceb) + K22FIX (acb26e46) đã lên main; xem HANDOFF-2026-11-12-renterui-code-2.md
- Lỗ hổng K22 còn: debrief_note_or_request chỉ trong bộ nhớ (chưa quyết làm).
- 12/11 đêm QUYẾT Khanh: lỗ hổng K22 còn (debrief_note_or_request chỉ trong bộ nhớ) = KHÔNG sửa; sửa nếu thử Telegram thật gặp.
- B3 vòng 0 xong (b3 @41985c09, 29 test: 28 đỏ + 1 xanh). Khanh duyệt: web nút ở tóm tắt+chi tiết, bot hiện ghi chú đang lưu, nhật ký chỉ updated_at. Sonnet đang code.
- 13/11 B3 LÊN MAIN 39fddf5b (nút Xóa ghi chú: bot rb:dd/dy/dk + web clear-note, renter_debrief.clear_note). Cổng: b3+transcheck+transfix2+k22fix+s9_data+s9b = 272 đạt/0 đỏ trên main ab5f7a42; đột biến M1 no-op, M2 bỏ kiểm chủ, M3 ô trống ghi NULL: đều bị bắt. CHƯA: thử Telegram thật, ảnh 390px sáng/tối màn tóm tắt có ghi chú, test phủ nút ở bước chi tiết, họ ruifix10–16/renterui1–5 chưa chạy lại. Có thể xoá cây TrueNestB3/K22/TRX/E2E2/REDFIX (sao lưu tệp .coord chưa track trước).
