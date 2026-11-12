# OFFERNEW2 — tin bot "Bạn có {n} đề xuất căn mới" đếm căn MỚI thật, cùng hàm với web (Opus vòng 0, 12/11/2026)

Cây D:\TrueNest\TrueNestON2, nhánh offernew2, gốc main 46b98ed (đã có OFFERNEW: mốc từng căn
match_responses.listing_added_at, offer_stats đếm "mới" theo mốc từng căn).
Test chấp nhận: tests/acceptance/offernew2/test_offernew2.py + một test CB3 đã lật (mục 4).
R21: không sửa, không đổi tên, không skip/xfail test chấp nhận; sai thì dừng và báo.

## 1. Quyết định của Khanh (popup 12/11/2026)
- Q2: n trong tin bot = số căn MỚI thật, cùng định nghĩa "mới" với web, không phải tổng số căn đang hiện.
  Lật test CB3 có chủ đích (mục 4).
- Q3: bot đếm bằng ĐÚNG hàm của web: trừ căn khách đã Bỏ qua, căn của môi giới bị khoá. Một hàm dùng chung,
  không viết luật thứ hai.

## 2. Đường code hôm nay (đã đọc)
- Lập lịch tin: renter_notify.plan, khối "if offers:" renter_notify.py:194-212.
  - count = _visible_count(conn, match_ids) (renter_notify.py:69-95): mọi căn trong listing_ids, trừ căn bị gạch
    (struck), căn không còn sống, căn không có giá, gộp trùng (môi giới, căn). KHÔNG trừ căn Bỏ qua
    (renter_offer_skips), KHÔNG trừ môi giới bị khoá (spam_strikes.banned). Đây là luật thứ hai, khác web.
  - Tin đầu: >= 15 phút từ đề xuất đầu. Tin sau: >= 3 giờ từ tin trước VÀ count > count của tin trước
    (renter_notify.py:209-210). Payload {"count": count}.
- Lúc gửi: renter_notify._still_due (renter_notify.py:302-307) đếm lại bằng _visible_count, 0 thì bỏ, khác thì ghi
  đè payload.count. Chữ: feat_renter_outbox.py:110 -> renter_text.notice_proposals_text(n, lang)
  (renter_text.py:2007, luật số nhiều tiếng Nga 1/2-4/5+; 4 ngôn ngữ còn lại một mẫu).
- Web: renter_offers.offer_stats(row, now) (renter_offers.py:492-505): căn sống, môi giới không bị khoá, chưa Bỏ
  qua; "new" = căn có joined_at (mốc từng căn, renter_offers.py:424) >= lần mở Đề xuất gần nhất
  (renter_page_seen page='offers', ghi ở webapp/api_renter.py:67 -> renter_hub.mark_seen renter_hub.py:99);
  chưa mở lần nào thì mọi căn đang hiện đều mới. Gọi ở renter_hub.py:177.
- Mốc "đã báo": không có bảng riêng. Tin đã gửi = renter_message_queue kind='notice:proposals' có sent_at
  (renter_notify.mark_sent); renter_notice_log giữ thứ tự ref.

Hai lỗi đo được trên gốc:
1. n = tổng số căn đang hiện, nên lần 2 nói "2" khi chỉ thêm 1 (test CB3 cũ còn khẳng định số 2).
2. Điều kiện "count > count trước" bỏ sót căn mới khi tổng không tăng (một căn bị thuê, một căn mới tới: tổng vẫn 5,
   không có tin) — và báo lặp khi tổng tăng dù khách đã xem hết trên web.

## 3. Luật lượt này
B1. Một hàm duy nhất: renter_offers.offer_stats. Thêm tham số tuỳ chọn (ví dụ since=None) mà mặc định giữ nguyên
    kết quả hôm nay cho hub (R1). Bot gọi đúng hàm này; xoá _visible_count hoặc không còn dùng nó cho tin
    proposals. Không viết lại phép lọc căn (sống/giá/gạch/Bỏ qua/khoá) ở renter_notify.
B2. n của tin bot = offer_stats(...)["new"] với mốc cắt = muộn hơn trong hai mốc:
    (a) lần mở Đề xuất gần nhất (mốc của web, giữ nguyên);
    (b) lúc tin "notice:proposals" gần nhất của yêu cầu này ĐÃ GỬI (sent_at của hàng hàng đợi), nếu có.
    Căn tính mới với bot khi joined_at > mốc (b) và >= mốc (a) như web.
B3. Lý do chọn mốc (b) thêm vào mốc web (mặc định, câu hỏi Q4 mục 6): chỉ dùng mốc web thì khách chưa mở web sẽ
    nghe lại cùng căn ở mọi tin ("1" rồi "2" rồi "3" cho cùng căn đầu) — trái yêu cầu "không báo lặp". Chỉ dùng mốc
    (b) thì khách đã xem trên web vẫn bị báo căn đã xem — trái "cùng định nghĩa với web". Lấy mốc muộn hơn: không
    lặp, không sót (căn vào sau tin trước và sau lần xem đều được đếm), và khi khách đã mở web sau tin trước thì
    số bot = số web.
B4. Lập lịch: tin đầu như cũ (>= 15 phút từ đề xuất đầu), tin sau như cũ (>= 3 giờ từ tin trước); bỏ điều kiện
    "count > count trước", thay bằng n > 0. n = 0 thì không xếp hàng, không gửi.
B5. Lúc gửi (_still_due): đếm lại bằng cùng hàm, cùng mốc B2 (tin đang gửi chưa có sent_at nên mốc (b) là tin đã
    gửi trước nó). 0 thì không gửi (khách mở web giữa lúc xếp hàng và lúc gửi). Ghi n vào payload.count như cũ.
B6. Không đổi chữ, không đổi luật số nhiều: vẫn renter_text.notice_proposals_text(n, lang), 5 ngôn ngữ.
B7. Bot không ghi mốc xem của web: gửi tin không làm "new" trên /v2/me về 0 (test
    test_without_a_look_the_next_message_counts_only_homes_after_the_last_message: web vẫn 2).
B8. Giữ nguyên: status 'chosen' chưa có tin thì không báo (renter_notify.py:201-203), giờ yên lặng, notice:nudge
    (đếm từ tin proposals đầu), ref số thứ tự, mọi test CB3 khác.

Ghi chú cài đặt (Sonnet tự chọn, miễn test xanh): offer_stats nhận dòng yêu cầu dạng hub (match_request_ids là
list, parsed_fields là dict — xem renter_hub.chosen_request), còn plan đọc dòng thô renter_requests; dùng hàm đọc
yêu cầu sẵn có, không tự parse lại. offer_stats/_broker_rows mở connect() mặc định, plan có tham số path — giữ
nguyên cách hiện tại (production và test dùng BOT_DB_PATH). Lớp: renter_offers và renter_notify là tầng nghiệp
vụ (R24), không đụng handler.

## 4. Test CB3 lật có chủ đích (quyết định 12/11, G2)
- tests/acceptance/cb3/test_cb3_timing.py, test_the_next_message_at_three_hours_counts_every_home_on_show:
  cũ "2 in ints(tin 2)" (tổng đang hiện), mới "ints(tin 2) == [1]" (chỉ căn Tuan thêm). Giữ tên test, giữ kiểm số
  tin và ref ["1","2"]. Có docstring ghi lý do.
- Đặc tả CB3 (cây main .coord/clientbot/spec-cb3.md dòng 52, tệp không track, không sửa ở cây này): câu
  "N = số căn đang hiện theo offers_page" thay bằng "N = số căn mới theo mục 3 OFFERNEW2". Điều phối cập nhật khi
  gộp.
- Đã đọc các test CB3 khác có notice:proposals: test_cb3_gate_r4.py:878 (đếm lúc 7:00 = 4, chưa có tin trước nên
  mới = đang hiện), test_cb3_after.py:388 (căn N1 đến sau tin 1 -> tin 2 có), test_cb3_timing.py:22-110 phần còn
  lại, ruifix7/test_rf7_b_ru_plural.py (gọi thẳng payload) — vẫn đúng theo luật mới, không sửa.

## 5. Test (tests/acceptance/offernew2/test_offernew2.py) — gốc 46b98ed
| Test | Gốc | Bắt gì |
|---|---|---|
| test_a_skipped_home_is_not_in_the_bot_count | đỏ (5, chờ 4) | Q3: căn Bỏ qua; web = 4 |
| test_a_banned_brokers_home_is_not_in_the_bot_count | đỏ (5, chờ 4) | Q3: môi giới bị khoá; web = 4 |
| test_bot_equals_web_after_a_look_with_an_added_home_and_a_new_broker | đỏ (7, chờ 2) | bot = web cùng dữ liệu |
| test_after_a_look_the_next_message_counts_the_one_new_home_even_when_the_total_did_not_grow | đỏ (không tin) | không sót khi tổng không tăng; n = web = 1 |
| test_without_a_look_the_next_message_counts_only_homes_after_the_last_message | đỏ (2, chờ 1) | B2(b) không báo lặp; web vẫn 2 (B7) |
| test_a_look_after_the_message_and_nothing_newer_sends_nothing | đỏ (gửi "2") | n = 0 không gửi |
| test_a_look_between_planning_and_sending_cancels_the_message | đỏ (gửi "5") | B5 đếm lại lúc gửi |
| test_guard_a_resend_of_the_same_home_does_not_message_again | xanh | gửi lại cùng căn không báo lại |
| test_guard_the_next_message_of_one_request_does_not_count_a_home_of_the_other | đỏ (B "2", chờ 1) | căn của yêu cầu khác không lẫn; A không có tin |
| test_the_second_message_uses_the_plural_rule_for_the_new_count[en,vi,ru,zh,ko] | đỏ ×5 (chữ số 2) | luật chữ số nhiều với n mới |
Căn Bỏ qua ghi thẳng vào renter_offer_skips như renter_offers.skip_home (đường HTTP cần khoá căn từ GET offers, mà
GET đó đánh dấu đã xem — sẽ làm hỏng phép đo). Môi giới khoá ghi spam_strikes.banned như sec1_harness.

Lệnh: TEMP/TMP/BOT_DB_PATH vào thư mục tạm mới;
`python -m pytest tests/acceptance/offernew2 tests/acceptance/cb3 -q -p no:cacheprovider`.
R26: chạy thêm tests/acceptance/offernew, c2, memulti, ruifix7, ruifix16, kho, clientbot trước khi nộp.

Tệp Sonnet được sửa: renter_notify.py, renter_offers.py (chỉ thêm tham số mặc định giữ hành vi cũ), test riêng
của Sonnet dưới tests/ ngoài tests/acceptance/. Không sửa: tests/acceptance/**, renter_text.py, feat_renter_outbox.py,
renter_hub.py, webapp/**, scripts/e2e/**, translate.py, db/send_rules.py, db/post_lang.py, db/descsrc.py.

## 6. Câu hỏi cho Khanh
- Q4 (mặc định B2-B3, có test): khách được báo "1 căn mới" lúc 9:00, chưa mở web; 12:00 môi giới gửi thêm 1 căn.
  Mặc định: tin 12:00 nói "1" (căn mới sau tin trước), trong khi trang chính web vẫn ghi 2 mới (cả hai căn khách
  chưa mở). Cách khác: tin nói "2" = đúng số web, nhưng khách nghe lại căn đã báo lúc 9:00. Chọn cách khác thì
  đảo hai test: test_without_a_look_... và test CB3 đã lật (về lại 2).
- Q5 (không test): khách đã mở web trước 15 phút đầu nên mới = 0, sau đó có căn mới: tin đầu gửi ngay khi có căn
  mới (vì đã quá mốc 15 phút từ đề xuất đầu), không chờ thêm 15 phút. Mặc định để như vậy.
