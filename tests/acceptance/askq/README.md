# ASKQ — test chấp nhận «Hỏi thêm về căn» (mini app Ember)

Viết trước code (07/12/2026, Opus). Đặc tả: `review-06-12/askq-dac-ta-07-12.md` (bản 2). Câu chữ mục 5 + mẫu ảnh
`C:/tmp/askq-mock-0707/shots/1-8` Khanh duyệt 07/12, kèm 5 quyết định đè lên đặc tả:
a) chốt lịch xong khối biến mất hẳn, không dùng C14/C14b; b) câu trả lời AI dịch có nhãn vi «Đã dịch tự động»,
en «Auto-translated» (ko/zh/ru chưa duyệt, test chỉ khoá vi/en); c) C05 chỉ hiện thoáng sau khi gửi; d) câu hỏi nhanh
là một hàng cuộn ngang (không khoá bằng test); e) nhắc MG 2 giờ, ops 6 giờ, hết hạn 48 giờ; trần 3 câu chờ + 10
câu/ngày VN mỗi yêu cầu thuê; trả lời ban đêm gửi khách ngay; MG chỉ thấy tóm tắt nhu cầu.

**Tệp chấp nhận:** người code không sửa, đổi tên, skip hay xfail gì trong thư mục này; chỉ sửa mã sản phẩm. Thấy test
sai thì dừng, báo tệp:dòng + lý do.

## Chạy

```
python -m pytest tests/acceptance/askq --timeout=120 -q -p no:cacheprovider
```

Mỗi test < 30 giây (thế giới tạm SQLite + máy chủ web thật trong luồng, đồng hồ giả, bot giả, AI giả). Không mạng.

## Hợp đồng test đọc (ngoài hành vi)

| Mục | Nguồn tên |
|---|---|
| `GET /api/renter/offers/<rid>/home/<key>` → `body["home"]["askq"]` = `{on, items, pending, quick}` | đặc tả 1.1 |
| `askq.quick` = 6 dict theo thứ tự Q1..Q6, mỗi dict có `preset` ("Q1".."Q6") và `answer` (chuỗi hoặc None) | **chọn ở đây** (đặc tả không đặt tên trường) |
| chữ trạng thái của một câu (C06, C12, C13, C16, C18, C21, nhãn «Auto-translated»/«Đã dịch tự động», M07) nằm **trong item** của câu đó | **chọn ở đây** (máy chủ quyết, trang chỉ vẽ) |
| chữ màn (C01–C04, C10, C11, C15, C17, C19, C20, Q1–Q6) có trong câu trả lời GET chi tiết (ở `texts` hay `askq` đều được) | chọn ở đây |
| `POST .../home/<key>/ask` thân `{preset, text}` → 200 `{ok, item}`; lỗi `{"error": mã}`: 400 `contact_blocked` (kèm C07), 409 `contact_open` / `read_only`, 409 `too_many_pending` (kèm C08), 429 `daily_cap` (kèm C09); người khác 403/404 | đặc tả 1.3 |
| `GET .../home/<key>/ask` (hỏi lại 30 giây) | đặc tả 1.6 |
| bảng `renter_questions`, các cột của mục 2 (`status`, `preset`, `answer_vi`, `answer_tr`, `delivered_at`, `renter_delivery`...) | đặc tả 2 |
| `db.contact_guard.find_contact(text)` → lý do (truthy) hoặc None | đặc tả 3 |
| AI giả thay `ai.translate._anthropic` (nhà cung cấp sau `ai.translate.translate`) | đặc tả 4: dùng lại hàm dịch, không viết hàm gọi AI mới |
| tin ops = những gì `tgkit.admin_notify` gửi thật (`_post`) + tin bot gửi vào chat admin | đường gửi ops có sẵn |
| móc trả lời ở `bot.on_text`; nút bấm đi qua CallbackQueryHandler mà `bot.main()` đăng ký cho dữ liệu nút | đặc tả 1.5 |
| nút M01 tìm theo nhãn đã duyệt «✍️ Trả lời», «📅 Mời khách chọn giờ xem»; M02 phải là ForceReply | đặc tả 5.4 |

Chữ gửi MG: «Anh/chị» có thể được thay bằng xưng hô của MG (`broker_pronoun`, mặc định «bạn» từ 05/12), nên test đọc
phần chữ quanh nó. «{ngôn ngữ}» trong M01 nhận bất kỳ chữ nào trong ngoặc.

## Ca ↔ mục đặc tả

| Ca đặc tả | Test |
|---|---|
| T1 khối hiện khi số còn che | `test_askq_block.py::test_t1_*` |
| T2 căn kho sau khi chọn | `test_t2_*` |
| T3 chốt giờ → khối mất (quyết định a) | `test_t3_*` (kèm đối chứng MG chưa chốt vẫn có khối) |
| T4 chỉ đọc (hết hạn / căn gone) | `test_t4_*` (2 ca) |
| T5 quyền (initData khách khác, initData bot MG) | `test_t5_*` (2 ca) |
| Khách của MG (trang /s/, không phải khách TrueNest) | `test_a_broker_s_own_client_on_the_share_page_gets_no_block` |
| T6 / T7 câu nhanh | `test_t6_*`, `test_t7_*`, `test_quick_question_text_is_in_the_renter_language` |
| T8 / T9 chặn liên hệ câu hỏi (bảng mục 3, có «o905», chữ số Hàn/Trung, «07/12/2026 09:30») | `test_askq_guard.py` (`find_contact` + qua route) |
| T10 chặn liên hệ câu trả lời MG | `test_t10_*` (8 câu) |
| T11 / T13 / T14 dịch câu hỏi, khách vi 0 lần AI, AI lỗi + M08 | `test_askq_broker.py` |
| T12 / T14 / T15 dịch trả lời, nhãn «Auto-translated», C16, bản dịch chèn số | `test_askq_answer.py` |
| T16 / T17 trần 3 chờ, 10/ngày VN | `test_askq_caps.py` |
| T18 câu trùng; độ dài 1–300 | `test_t18_*`, `test_text_length_is_1_to_300` |
| T19 khách chặn Ember | `test_t19_*` |
| T20 MG chặn Daisy + O02 một lần | `test_t20_*` |
| T21 nhắc 2 giờ / ops 6 giờ / hết hạn 48 giờ, mỗi mốc một lần; chốt giờ dừng nhắc + M09 | `test_askq_clock.py::test_t21_*` |
| T22 giờ yên lặng MG, đồng hồ tính từ lúc tin tới | `test_t22_*` |
| T23 vuốt-trả-lời thẻ M01, không tạo tin đăng | `test_t23_*` |
| T24 tin đăng thường không bị nuốt | `test_t24_*` |
| T25 Daisy khởi động lại vẫn khớp | `test_t25_*` |
| T26 nút mời xem → M07, câu `answered` | `test_t26_*` (khách vi; bản en của M07 chưa duyệt) |
| T27 không qua cầu | `test_t27_*` (quét bảng cầu, không dựng MG dùng cầu) |
| T28 MG không thấy tên/số/@ khách | `test_t28_*` |
| M06 trả lời lần hai | `test_a_second_answer_to_an_answered_question_gets_m06` |
| quyết định e: trả lời ban đêm gửi ngay | `test_an_answer_at_night_goes_to_the_renter_at_once` |
| bảng câu chữ 5.1/5.2 vi + en | `test_screen_copy_is_the_approved_text` |
| T29 trạng thái rỗng (dữ liệu); T30 cổng nguồn (api2.js, không fetch/Telegram/hex, không nút đáy thứ hai) | `test_t29_*`, `test_askq_ui_source.py` |

Không khoá bằng máy: ảnh 390px bốn trạng thái + bàn phím mở (so mẫu 1–8 bằng mắt), hàng cuộn ngang câu nhanh (d),
C05 thoáng (c), thử Telegram thật.
