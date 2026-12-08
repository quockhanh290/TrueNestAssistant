# OFFERBAL — test chấp nhận «cân đề xuất cho khách thuê» (mini app Ember + bot Ember)

Viết trước code (07/12/2026, Opus). Đặc tả: `review-06-12/offer-balance-dac-ta-07-12.md` (mục 2, 4, 5, 7 và mục 9
— quyết định của Khanh 07/12, **thay** các phương án khuyên ở mục 2.3/Q1–Q4). Mẫu Khanh duyệt 07/12 nguyên như vẽ:
`C:/tmp/offerbal-mock-0707/shots/01..13` (giữ OB4 là nút đáy phụ cạnh «Chọn căn này», ảnh 05; OB5 vừa là khung đầu
danh sách, ảnh 07, vừa là tin bot, ảnh 08).

**Tệp chấp nhận:** người code không sửa, đổi tên, skip hay xfail gì trong thư mục này; chỉ sửa mã sản phẩm. Thấy test
sai thì dừng, báo tệp:dòng + lý do cho điều phối.

## Chạy

```
python -m pytest tests/acceptance/offerbal --timeout=120 -q -p no:cacheprovider
```

Mỗi test < 15 giây (đo 07/12: nặng nhất 14,1 s). Thế giới tạm SQLite, đồng hồ giả (không ngủ thật), bot giả, máy chủ
web thật trong luồng; ảnh thật RentInDanang (`E2E_RID_PHOTOS`, mặc định `D:\TrueNest\TrueNestAssistant\photos`) để luật
cùng căn F gom thật; trang mini app v3 thật chạy trong Chromium không đầu (Playwright), API do test trả lời, chữ lấy
từ bảng `renter_text` thật.

Ba thế giới, đều là harness có sẵn: `offerdedup` (HTTP trang Đề xuất), `near_match` (vòng LEADPRIO + MG gần hợp),
trang v3 trong Chromium (`offerbal_harness.MiniApp`). Lớp giao diện chỉ đọc chữ hiển thị, thanh nút đáy và các móc đã
có `data-offer-card`, `data-offers-state`, `data-price` — không ghim class/markup mà nhánh ASKQ đang sửa.

## Ca ↔ mục đặc tả

| Mục đặc tả | Test |
|---|---|
| 2.1 / T1 máy chủ: `page_size` 10, một danh sách phẳng trộn MG theo `_home_order` | `test_offerbal_offers.py::test_t1_*` |
| 2.1 / T1 trang: 12 căn hiện 10 + OB1 «Xem thêm 2 căn», chạm → 12; 25 căn: 10 → 20 → 25; ≤ 10 căn không có OB1 | `test_offerbal_ui.py::test_t1_*` (3 ca) |
| 2.1.3 «So sánh N» = số đang hiện (10 → 12) | `test_t1_twelve_homes_*` |
| 2.2.1–2 / T2 gộp: 1 dòng giá thấp nhất, `copies` các MG khác xếp giá tăng, đếm 1 | `test_t2_one_home_three_brokers_*` |
| 2.2.1 bỏ ghi đè «bản chính thẻ kho» (đột biến T2) | `test_t2_the_lowest_price_wins_*`, `test_t5_*` |
| Mục 9 / Q3 giá nghi sai không làm giá chính, vẫn liệt kê | `test_q3_*` |
| B2 giá bằng nhau | `test_b2_equal_prices_show_one_row_*` (máy chủ), `test_b2_equal_prices_mark_no_lowest_price` (trang) |
| B5 hai tin cùng MG không bao giờ là «MG khác» | `test_b5_*` |
| 2.2.4 chi tiết căn có danh sách MG (máy chủ) | `test_t2_detail_lists_every_broker_of_the_home` |
| 2.2.3 OB2 trên dòng căn | `test_t2_a_home_with_other_brokers_shows_ob2_*` |
| 2.2.4 OB3 + «Giá thấp nhất» một lần | `test_t3_the_home_page_lists_every_broker_*` |
| 2.2.4–5 OB4 nút đáy phụ cạnh «Chọn căn này», giá đầu trang đổi, lưu khoá bản MG đã chạm | `test_t3_tapping_another_broker_*` |
| 2.2.5 / T3 chọn MG = tick bản ẩn; tick B gỡ A cùng căn; một lần lưu nêu 2 bản không giữ cả hai; trần 5 căn/MG | `test_t3_*` (4 ca, máy chủ) |
| B3 / T5 bản hiện bị thuê → bản rẻ kế tiếp; cả nhóm thuê → đếm 0 | `test_t5_*` |
| Mục 9 / T6 tự mở sau 2 giờ khi < 5 căn: vòng mới + OB5 đúng một lần, không lặp | `test_offerbal_auto.py::test_t6_two_hours_*` |
| Mục 9 bước 1 nhắc MG đã báo chưa trả lời, một lần; MG đã bấm «Không có căn hợp» không bị nhắc | `test_t6_the_remaining_broker_*` |
| Mục 9 bước 2 mời MG gần hợp, một lần | `test_t6_close_brokers_*` |
| T6 phủ định: đủ 5 căn; yêu cầu đóng; 119 phút | `test_t6_five_homes_is_enough`, `test_t6_a_closed_request_*`, đầu `test_t6_two_hours_*` |
| Mục 9 / B10 không còn ai để mời: nói thật với khách đúng một lần, không mở vòng | `test_b10_*` |
| B9 / T7 hai tiến trình cùng quét → một vòng, một OB5 | `test_t7_two_planners_*` |
| Mục 9 «Yêu cầu thêm» trước 2 giờ chạy ngay 3 bước + đặt lại đồng hồ | `test_t7_more_before_two_hours_*` |
| B6 / T8 đếm sau gộp (5 MG cùng 1 căn = 1) + bot = mini app (OB5 trong bot, cờ trên trang, cùng số) | `test_offerbal_count.py` |
| OB5 trên trang (ảnh 07) | `test_ob5_shows_at_the_top_*`, `test_t6_the_page_shows_ob5_*` |
| Bốn trạng thái (B.13) | `test_the_list_keeps_its_four_states` (4 ca) |
| Câu OB1–OB5 + «Giá thấp nhất» nguyên văn vi + en | `test_the_approved_sentences_reach_the_page_word_for_word` (2 ca) |
| Không mã hex ngoài `tokens.css`; không `fetch(` / `window.Telegram` / `location.search` trong `pages-r3-*.js` | 2 test cuối `test_offerbal_ui.py` |

Không kiểm ở đây (ghi để khỏi tưởng đã kiểm): B7 «đã có lịch `booked` thì không tự mở» (mục 9 không nói lại, đặc tả
gọi là đề xuất) — **chưa ai kiểm**; trần `AUTO_MORE_MAX_ROUNDS` = 3 (cần lấp đầy 3 vòng, để vòng sau); giờ yên lặng B8;
ảnh 390px + mở trong Telegram thật (cổng giao diện, làm bằng mắt khi nộp); ru/zh/ko (chưa duyệt).

## Hợp đồng test đọc — cách hiểu đã chọn

| Điểm | Chọn ở đây | Nguồn |
|---|---|---|
| `offers_page()["page_size"] == 10`; máy chủ vẫn trả MỌI căn, trang tự cắt 10 | đặc tả 2.1.1–2 |
| mỗi căn có `copies` = `[{key, broker_key, broker_name, price_vnd, price_text}]` các bản KHÁC còn hiệu lực, giá tăng dần; căn không trùng có `copies == []`; chi tiết căn (`GET .../home/<key>`) có cùng `home["copies"]` | đặc tả 2.2.2, 2.2.4 (tên trường của đặc tả) |
| bản bị thuê/gỡ không nằm trong `copies` | B3 «OB3 vẫn hiện các MG còn căn» |
| OB1 `{n}` = min(10, số căn chưa hiện) | **chọn ở đây** (mẫu chọn cùng cách) |
| «So sánh N» ở nút đáy = số căn đang hiện | **chọn ở đây**, theo 2.1.3 |
| chip «Tất cả N» = mọi căn đang hoạt động (không phải số đang hiện); tiêu đề «n/total» không khoá | **chọn ở đây** (giữ chữ hiện có, ít đổi nhất) |
| «Giá thấp nhất» chỉ gắn khi giá bản hiện < MỌI giá trong `copies`; bằng nhau thì không gắn ai | đặc tả B2 (phương án đặc tả nêu) |
| OB4 là nút đáy phụ, hiện cạnh «Chọn căn này» sau khi chạm MG khác bản hiện; giá đầu trang (`[data-price]`) đổi theo MG đã chạm | mẫu 05 Khanh duyệt |
| Chọn MG được lưu bằng `POST .../shortlist` có khoá bản của MG đó, không có khoá bản hiện — gửi ngay hoặc qua «Đặt lịch xem 1 căn» của danh sách như «Chọn căn này» hiện nay | **chọn ở đây** |
| Một lần lưu nêu 2 bản của cùng căn: hoặc 4xx không đổi gì, hoặc 200 giữ đúng một bản | **chọn ở đây** («một căn chỉ một MG») |
| OB5 trên trang: `offers_page()["request"]["auto_more"]` truthy sau khi luật tự mở đã chạy cho yêu cầu đó, falsy trước; chữ OB5 nằm trong bảng chữ của trang | **chọn ở đây** (mẫu 07) |
| mốc 2 giờ = `lead_rounds.first_sent_at` của vòng hiện tại, NULL thì `opened_at` | đặc tả 2.3 |
| «căn đang có» = `offer_stats(row, now)["count"]` (tính cả căn gần đúng) | mục 9 |
| luật chạy trong `renter_notify.plan` (job 30 giây); tin khách đi qua `renter_tick`, tin MG qua dispatch/send tick | đặc tả 2.3 |
| test KHÔNG ghim tên `renter_notice_log.kind`, tên cài đặt, tên hàm mới (`open_next_round`...) | chỉ đo hành vi |
| bước 1 «nhắc lại»: MG đã nhận tin vòng 1, chưa gửi, chưa bấm «Không có căn hợp» nhận thêm đúng 1 tin từ bot MG; ai đã bấm «Không có căn hợp» không nhận | mục 9 |
| bước 2 «mời MG gần hợp»: MG chỉ có căn gần hợp có dòng `renter_lead` (đường `near_match` sẵn có), đúng một | mục 9 |
| «Yêu cầu thêm» (`renter_rules.request_more`) trước 2 giờ: mở vòng + nhắc + mời gần hợp ngay; mốc 2 giờ tính lại từ lúc bấm | mục 9 |

## Đo trên main `5bf6a0ac` (07/12)

Kết quả: xem báo cáo commit. Ca xanh trên main là ca giữ (đã đúng từ trước, phải giữ đúng): thứ tự phẳng trộn MG (T1
phần thứ tự), chip «Tất cả N», ≤ 10 căn không có OB1, bốn trạng thái, hai cổng mã nguồn. Ca đỏ đều đỏ vì tính năng
chưa có (`page_size`/`copies` vắng, trang hiện mọi căn, chưa có OB1–OB5, chưa có luật tự mở), không vì harness — đã
kiểm từng dòng lỗi.

Phát hiện khi đo (chưa ai kiểm nguyên nhân):
- **Đột biến «bản chính thẻ kho»** trong thế giới này (thị trường 12tr) KHÔNG làm lệch bản hiện ở ca 9tr/12tr: dòng
  đầu `test_t2_the_lowest_price_wins_*` xanh trên main, ca này đỏ chỉ vì thiếu `copies`. Lệch thật đo được ở ca bị thuê:
  `test_t5_*` — T (10tr) bị thuê, main hiện L 12tr thay vì M 11tr (bản chính thẻ kho đè `copy_order`). Ca giá nghi
  (`test_q3_*`): main hiện 3,5tr làm giá chính.
- **B5 lệch đặc tả:** đặc tả viết «hai tin cùng MG cùng ảnh → hiện hai căn». Đo trên main: chỉ hiện MỘT dòng (thẻ kho
  gộp hai tin cùng MG). Test B5 không ép đổi hành vi đó, chỉ khoá «bản của chính MG không bao giờ là MG khác».

## Câu chờ duyệt (CHƯA CÓ — test không ghim nguyên văn; NHÁP để Khanh duyệt)

| Chỗ | vi (nháp) | en (nháp) |
|---|---|---|
| Ảnh 09 — tự mở nhưng không còn MG nào để mời (bot + khung đầu danh sách) | Hiện chưa có thêm môi giới nào có căn hợp yêu cầu của bạn. TrueNest sẽ báo ngay khi có căn mới. | There are no more agents with homes matching your request right now. TrueNest will tell you as soon as a new home comes in. |
| Phản hồi khi khách bấm «Yêu cầu thêm» trước 2 giờ | Đã mời thêm môi giới cho bạn. TrueNest sẽ báo khi có căn mới. | We've invited more agents for you. TrueNest will let you know when new homes arrive. |
| Bấm «Yêu cầu thêm» nhưng không còn ai để mời | Hiện chưa còn môi giới nào khác để mời. TrueNest vẫn theo dõi và sẽ báo khi có căn mới. | There are no other agents to invite right now. TrueNest keeps watching and will tell you when a new home comes in. |
