# SFIX — phép đột biến (chạy ở vòng chốt, sau khi Codex sửa xong và các dấu xfail đã gỡ)

Luật: phá bằng monkeypatch trong tiến trình pytest hoặc `page.route` của Playwright (thay tệp CSS khi
trình duyệt tải), **không sửa tệp trên đĩa**. Mỗi đột biến phải làm đỏ đúng bài ghi bên cạnh; bài đối
chứng ghi ở cột cuối phải vẫn xanh.

| # | Mục | Đột biến (khôi phục hành vi main 9eeda8c) | Bài phải đỏ | Đối chứng vẫn xanh |
|---|---|---|---|---|
| M1 | Q1 | monkeypatch `share._detail` qua bản bọc: thay khối giá bằng `<span class="num">12.5M ₫</span>` (một nút chữ, '₫' trong số to) | `test_q1_detail_price_big_number_small_dong[en]` | `test_q1_vi_price_block_unchanged` |
| M1b | Q1 | `page.route('**/renter.css')`: nối thêm luật đặt nút chứa '₫' cùng cỡ chữ với số (vd `.price .u,.price__per{font:var(--t-price-xl)}`) | `test_q1_detail_price_big_number_small_dong[ko]` | — |
| M2 | Q2 | monkeypatch `share_text.TEXT["ru"]["market_based_on"]` về `"На основе {n} объявлений поблизости · Анализ TrueNest"` và bỏ bước chọn dạng số (hàm Codex thêm trả luôn `объявлений`) | `test_q2_ru_market_line_count_form[21]`, `[1]`, `[101]` | `[22]`, `[25]`, `[11]` |
| M2b | Q2 | hàm chọn dạng trả dạng chủ cách (`_ru_count_form(n, ("объявление","объявления","объявлений"))`) | `test_q2_ru_market_line_count_form[22]` (ra `объявления`) và `[21]` | — |
| M3 | Q3 | monkeypatch `share_text.TEXT["ko"]` cho đơn vị phí tháng về `"개월"` (khoá Codex dùng cho hậu tố `/…` của phí quản lý) | `test_q3_ko_per_month_is_wol` | `test_q3_ko_durations_and_rent_unchanged` |
| M3b | Q3 | đổi ngược: `month_word` ko thành `"월"` (thời hạn cọc thành "2 월") | `test_q3_ko_durations_and_rent_unchanged` | — |
| M4 | Q4 | `page.route('**/renter.css')` nối `.langsw .lang{font:var(--t-mono-sm)}` | `test_q4_language_switch_uses_text_font` | `test_q1_price_number_keeps_number_font[*]` |
| M5 | Q5 | `page.route('**/renter.css')` nối lại luật main `.pstrip{border-radius:14px;background:var(--acc-blue-soft)}` | `test_q5_price_not_boxed_inside_card[light]`, `[dark]` | — |
| M6 | Q6 | monkeypatch `share._info_blocks` (bọc) để dòng Nội thất dùng lại `("a:sofa", …)` khi sprite không có `i-a-sofa`; hoặc xoá symbol Codex thêm khỏi chuỗi sprite | `test_q6_every_detail_row_icon_resolves[vi]`, `[en]` | `test_q6_furnishing_row_still_shown` |
| M7 | Q7 | `page.route('**/renter.css')` nối lại luật main `.lrow__l1{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}` và `.lrow__side{flex:none}` / chip `white-space:nowrap` | `test_q7_list_title_readable_next_to_chip[ru]`, `[vi]` | — |

Ghi chú cho người chạy: đột biến CSS dùng `page.route` trong một bản sao của `sfix_harness.measure`
(tạo trong tệp kiểm đột biến riêng, không sửa harness). Kết quả ghi vào báo cáo cổng: đột biến → bài đỏ
→ khôi phục → bài xanh.
