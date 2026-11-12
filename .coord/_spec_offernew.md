# OFFERNEW — căn môi giới thêm vào đề xuất đã có phải tính "mới" ở /v2/me (Opus vòng 0, 12/11/2026)

Cây D:\TrueNest\TrueNestONEW, nhánh offernew, gốc main 495656c. Test chấp nhận: tests/acceptance/offernew/test_offernew.py
(R21: không sửa, không đổi tên, không skip/xfail; sai thì dừng và báo).

## 1. Lỗi đo được
- Hub khách (GET /api/renter/me) lấy "new" của dòng Đề xuất và dòng Hôm nay "new_offers" từ
  renter_offers.offer_stats (renter_offers.py:486-500), gọi ở renter_hub.py:177, :204-207, :215-216.
- Mỗi căn mang mốc "proposal_created_at" = created_at của cả đề xuất (renter_offers.py:417); căn tính mới khi mốc này
  >= lần mở Đề xuất gần nhất (renter_offers.py:499; lần mở ghi ở webapp/api_renter.py:67 -> renter_hub.mark_seen,
  bảng renter_page_seen).
- Hai đường thêm căn vào đề xuất ĐÃ CÓ chỉ đổi listing_ids + updated_at, không đổi created_at:
  - môi giới gửi lại ở màn Propose: webapp/api.py:1452 submit_propose -> db/match.py:936 save_propose_response
    (UPDATE listing_ids = danh sách mới);
  - khách "Xin xem" từ kho: renter_stock.py:174 _merge_response (nối thêm id).
  Vì vậy căn thêm sau lần khách xem cuối không bật chấm "mới", số mới = 0. Đo trên gốc: 3 test đỏ AssertionError
  (new 0, chờ 1 / 2 / 1).

## 2. Có ai thiết kế hành vi hiện tại không
- Quyết định của chủ dự án (popup 2C 06/11, memory project-2c-renter-hub-decisions-06-11.md:32): "Đề xuất mới đếm từ
  lần mở trang Đề xuất gần nhất, mở bằng đường nào cũng tính." Không nói gì về căn thêm vào đề xuất cũ.
- Đặc tả 2C (main tree .coord/clientbot/2c/spec.md:47) viết cách đo "có proposal created_at > lần mở Đề xuất gần
  nhất" — đây là cách cài đặt của điều phối, không ghi lý do loại căn thêm sau; cả save_propose_response và
  _merge_response đều đã có trước khi viết đặc tả nhưng đặc tả không nhắc tới. Test c2 (test_c2_hub_api.py:55) chỉ
  thử môi giới mới gửi đề xuất mới.
- Kết luận: tàn dư cách viết code, không phải hành vi cố ý. Theo đúng chữ của chủ dự án, căn xuất hiện sau lần mở
  cuối là "mới".

## 3. Luật lượt này (mặc định, cần Khanh xác nhận)
1. Mỗi căn trong một đề xuất có mốc "lúc vào đề xuất" riêng = lần đầu căn đó có mặt trong listing_ids của dòng
   match_responses ấy. Gửi lại cùng căn không đổi mốc.
2. "new" = số căn đang hiện (còn sống, chưa bỏ qua, môi giới không bị khoá — như hiện nay) có mốc lúc vào đề xuất
   >= lần mở Đề xuất gần nhất; chưa từng mở thì mọi căn đang hiện đều mới (như hiện nay).
3. Mốc gắn với (dòng đề xuất, căn), nên căn thêm ở yêu cầu B không làm yêu cầu A có căn mới.
4. Dữ liệu cũ không có mốc từng căn: lấy created_at của đề xuất (giữ nguyên kết quả hôm nay cho dữ liệu cũ).
5. Hôm nay "new_offers" và chấm/số ở dòng Đề xuất dùng cùng số này (đã đúng sẵn khi offer_stats đúng). Màn
   pages-me.js không cần sửa (chấm = count(value, fresh) ở pages-me.js:22-24 đọc row.new).

## 4. Bot = web
- Bot không hiện số "mới" nào tính theo lần mở Đề xuất. Tin "notice:proposals" (renter_notify.py:194-211, chữ
  renter_text.py:893 "Bạn có {n} đề xuất căn mới") có N = tổng số căn đang hiện, đếm bằng _visible_count
  (renter_notify.py:69). Đây là thiết kế CB3: spec-cb3 dòng 52 "N = số căn đang hiện theo offers_page", test
  tests/acceptance/cb3/test_cb3_timing.py:86 test_the_next_message_at_three_hours_counts_every_home_on_show.
- Lượt này KHÔNG đổi bot (đổi sẽ lật test CB3, G2). Hai câu hỏi cho Khanh ở mục 6.

## 5. Gợi ý cài đặt (Sonnet tự chọn, miễn test xanh)
- Lưu mốc từng căn, ví dụ cột JSON match_responses.listing_added_at {listing_id: ts} (migrate ở db/core.py như các
  cột thêm sau) hoặc bảng nhỏ riêng; ghi ở CẢ HAI đường: db/match.py save_propose_response (INSERT: mọi căn = now;
  UPDATE: căn chưa có mốc = now, căn đã có giữ mốc) và renter_stock._merge_response (căn mới nối = now).
- renter_offers._broker_rows: thêm mốc từng căn vào item home (giữ "proposal_created_at" cho thứ tự sắp xếp);
  offer_stats so mốc từng căn thay vì proposal_created_at.
- Không thêm hàm đếm thứ hai; offer_stats vẫn là hàm duy nhất cho hub.

Tệp Sonnet được sửa: renter_offers.py, db/match.py, renter_stock.py, db/core.py (chỉ migrate cột/bảng), test riêng
của Sonnet dưới tests/ ngoài tests/acceptance/. Không sửa: tests/acceptance/**, renter_notify.py, renter_text.py,
webapp/static/**, scripts/e2e/**.

## 6. Câu hỏi cho Khanh (không có test, chưa quyết)
- Q1. Căn khách tự "Xin xem" từ kho được nối vào đề xuất của môi giới: có tính "mới" không? Hôm nay: nếu tạo dòng đề
  xuất mới thì đã tính mới; nếu nối vào đề xuất cũ thì không. Mặc định lượt này: luật 3.1 áp như mọi căn (tính mới),
  để hai trường hợp như nhau.
- Q2. Tin bot "Bạn có {n} đề xuất căn mới" nhưng n là TỔNG số căn đang hiện (lần 2 nói 6 khi chỉ thêm 1). Đổi chữ
  thành "đang có n căn" hay đổi n thành số mới? Đổi n phải lật test CB3.
- Q3 (đo phụ). _visible_count của bot không trừ căn khách đã Bỏ qua và môi giới bị khoá, còn số trên web có trừ
  (renter_offers.py:493-497) — N trên bot có thể lớn hơn số trên web.

## 7. Test (tests/acceptance/offernew/test_offernew.py) — gốc 495656c: 3 đỏ / 5 xanh
| Test | Gốc | Bắt gì |
|---|---|---|
| test_a_home_added_to_an_existing_proposal_is_new | đỏ (new 0, chờ 1) | lỗi chính + dòng Hôm nay "1" |
| test_two_added_homes_count_two_and_the_old_ones_stay_seen | đỏ (0, chờ 2) | thêm 2 căn = 2; 2 căn cũ không bị tính lại (cách sửa theo updated_at ra 4) |
| test_the_added_home_of_another_request_does_not_leak | đỏ (B 0, chờ 1) | căn thêm ở yêu cầu B không lẫn sang A |
| test_guard_a_resend_without_a_new_home_counts_nothing | xanh | gửi lại cùng danh sách không làm căn cũ mới lại |
| test_guard_after_looking_again_the_added_home_is_seen | xanh | mở lại Đề xuất thì về 0 |
| test_guard_never_opened_counts_every_live_home | xanh | chưa mở lần nào: 6/6 |
| test_guard_a_brand_new_proposal_after_the_look_still_counts | xanh | đề xuất mới nguyên vẫn đúng |
| test_guard_the_hub_and_the_offers_page_agree_on_the_count | xanh | count hub = số căn đang hiện ở trang Đề xuất |

Lệnh: TEMP/TMP/BOT_DB_PATH vào thư mục tạm mới; `python -m pytest tests/acceptance/offernew -q -p no:cacheprovider`.
R26: chạy thêm tests/acceptance/c2, memulti, ruifix16, kho, cb3/test_cb3_timing.py trước khi nộp.
