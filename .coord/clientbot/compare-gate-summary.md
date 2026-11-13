# Tóm tắt phần máy, vòng chốt COMPARE (không phán đạt/trượt)

Cây: D:\TrueNest\TrueNestCB1, HEAD 30cbdaa8ee159ddf53fa39f686590189d6ae054b (detached, chưa commit). Danh sách tệp đổi (git status) ở compare-gate-out\tree.txt.
Đã sửa (M): db/match.py, db/renter.py, docs/design/navigation-2026-10-17.md, feat_renter.py, renter_text.py, webapp/api_renter.py, webapp/server.py, webapp/static/v2/{api2.js,index.html,router.js}, tests/acceptance/reqedit/{test_reqedit_bot_web,test_reqedit_extra,test_reqedit_gate}.py, tests/test_backend_hardening.py.
Mới (??): renter_offers.py, webapp/static/v2/{offers.css,pages-offers.js}, tests/acceptance/compare/ (và các tệp _task_*.md, _norm/).

Công cụ (đều trong .coord\clientbot\): run_mutations_compare.py, shots_compare.py, run_compare_gate.py. Tệp ra: compare-gate-out\ (lần 1: a, b, e), compare-gate-out2\ (sim lần 2), compare-gate-out3\ (đột biến lần 3), mut_rerun_*.txt.
Không dùng gate_prep.py: nó cần mốc lane đã commit, cây này chưa commit; dùng pytest xdist 12 worker.

## Từng bước
| Bước | Kết quả | Thời gian |
|---|---|---|
| a. reqedit/test_reqedit_gate.py | 40 đạt, 0 đỏ | 23 s |
| b. bộ đầy đủ (xdist 12) | 6569 đạt, 4 đỏ, 48 lỗi, 40 xfail | 649 s |
| c. sim scripts/e2e --all | 149 ca: 148 ĐẠT, 1 CHƯA ĐẠT (Q30). Đếm bằng JSON báo cáo, không grep | 525 s (lần 1 hỏng 3 s do thiếu tests/ trong bản sao, đã chạy lại) |
| d. đột biến | 42 hàng: 41 bắt, 1 sống, 0 không áp được | 665 s (lần 3) + chạy lại 3 hàng |
| e. ảnh | 18 ảnh (9 trạng thái x sáng/tối), 18 test đạt | 76 s |

## Bước b: từng mục đỏ (chạy riêng, so với main 30cbdaa)
- 48 lỗi = 4 tệp tests/acceptance/fwdfix (12 lần mỗi tệp, xdist lặp): FileNotFoundError .coord\fwdfix\sim\corpus.json, vì cây CB1 không có thư mục .coord (không bị track). Chạy lại trên bản sao CB1 có chép corpus: 150 đạt; main: 150 đạt. Nguyên nhân là môi trường, không phải code.
- test_gd_r9_share_page.py::test_english_compare_page_is_english_too và ::test_english_link_opens_an_english_page: chạy riêng trên CB1 đỏ (assert ['Trống'] == []); trên main đỏ y hệt cùng dòng 82. Có sẵn ở main, không do lượt này.
- tests/test_anthropic_workspace.py (2 test: sends / omits workspace header): chạy riêng trên CB1 đạt, trên main đạt. Chỉ đỏ trong lượt xdist đầy đủ. Nguyên nhân chưa tra (nghi phụ thuộc thứ tự/biến môi trường giữa worker, thiếu bằng chứng). Chưa chạy lại cả bộ trên main nên không biết main có đỏ hai test này khi chạy đầy đủ.

## Hai điều bất thường ngoài danh sách đỏ
- Chạy cả thư mục tests/acceptance/compare (254 test) một mạch trong cây CB1: 253 đạt, 1 đỏ: test_compare_ui.py::test_expired_request_is_view_only_on_screen ("[data-read-only] không hiện trong 4 s"). Chạy riêng đạt, chạy cả tệp UI đạt (31/31), trong bộ đầy đủ xdist cũng đạt. Đỏ lặp lại 3 lần khi chạy 12 tệp compare cùng một lượt (thứ tự/trạng thái rò giữa tệp). Nguyên nhân chưa xác định. Bài này khớp một phần mô tả của hàng 26 (hết hạn theo giờ thật).
- Hệ quả cho đột biến: nền chung 12 tệp đỏ, nên runner chạy nền riêng cho từng bộ tệp của hàng (10 bộ, tất cả xanh) rồi mới đột biến.

## Đột biến (40 hàng MUTATIONS.md + 2 hàng giao diện thêm)
Bắt 41, sống 1, không áp được 0. Mọi hàng bị bắt đều có test đúng như ghi ở hàng (expected-hit=True).
- Sống: #13 (coi listing_ids='[]' là đề xuất, bỏ `AND listing_ids != '[]'` ở offers_for_requests): 27 test api vẫn xanh. Nhận định chưa chứng minh: renter_offers._broker_rows bỏ môbroker không có căn (`if not homes: continue`), nên ở mức trang đột biến này có vẻ tương đương. Không tự sửa để đỏ.
- Làm lại do công cụ: #40 lần đầu sống vì so sánh strftime trả chuỗi (đột biến vô hiệu); sửa CAST rồi bị bắt bởi test_the_seven_day_penalty_does_not_hide_the_broker. U2 lần đầu sống vì chọn sai chỗ (offers.css); đổi sang app2.css `.view--has-actionbar` thì bị bắt bởi the_bottom_button_never_covers_the_last_content (2 ca). U1 (bỏ sticky) bị bắt.
- Lệch so với hàng ghi: #16 sửa ở renter_offers._opaque_code (không phải db/renter.py); #6, #8, #21-24, #29, #33, #38, #40 là cách tôi viết cụ thể cho mô tả, chỉ rõ trong run_mutations_compare.py. Hàng #28 và #27 chỉ sửa một trong ba tuyến (get_offers).
- Kết quả đầy đủ: compare-gate-out3\d_mutations_results.txt, mut_rerun_40_U2.txt, mut_rerun_40.txt.

## Ảnh (390 px, khung đầu tiên, data-scheme xác nhận light/dark đúng ở cả 18)
D:\TrueNest\TrueNestAssistant\.coord\clientbot\compare-shots\ : brokers, compare, confirm (tờ xác nhận), detail, loading, empty, network, session, closed; mỗi trạng thái có -light.png và -dark.png. schemes.txt ghi data-scheme thực đo. Chưa xem bằng mắt (không chấm), chưa chạy Telegram thật.

## Sim
148 ĐẠT / 149; ca đỏ Q30: "THIẾU SẢN PHẨM: nguồn forward chỉ nằm ở bản nháp chờ ảnh...". Q30 chạy riêng trên main 30cbdaa (git archive + corpus): CHƯA ĐẠT y hệt. Có sẵn ở main.

## Không đo được / không làm
- gate_prep.py không dùng (xem trên). Không chạy trên Telegram thật.
- Nguyên nhân hai lỗi thứ tự (test_expired... và test_anthropic_workspace) chưa tìm.
