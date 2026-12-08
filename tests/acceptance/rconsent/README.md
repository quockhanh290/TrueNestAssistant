# RENTERCONSENT — test chấp nhận (07/12/2026)

Đặc tả: `review-06-12/renter-consent-dac-ta-07-12.md` (worktree beautiful-mclean-ba41dd). Mục cuối «Khanh quyết 07/12»
thắng mọi chỗ khác. Viết trên origin/main 180d7e0a (đã có RENTERCOPY 747e1702).

**TỆP CHẤP NHẬN:** người code không sửa, đổi tên, skip hay xfail gì trong thư mục này; chỉ sửa code sản phẩm.

Chạy: `python -m pytest tests/acceptance/rconsent -q --timeout=120 -p no:cacheprovider` (~70 giây cả thư mục).

## Bảng ca ↔ mục đặc tả (mục 4 «Cổng kiểm» là danh sách gốc)

| Mục 4 | Tệp :: test |
|---|---|
| 1 công tắc tắt | bot :: `test_flag_off_start_is_the_old_greeting`, `test_registered_in_admin_settings_default_off`; app_outbox :: `test_flag_off_mini_app_unchanged`, `test_new_homes_notice_reaches_the_renter_when_flag_off`, `test_no_rc8_when_flag_off_or_after_consent` |
| 1.1 bước 1 thứ tự lớp | bot :: `test_gate_installed_after_rentergate_before_handlers` |
| 2 /start chưa đồng ý | bot :: `test_start_shows_rc1_with_two_buttons_and_writes_nothing[5 tiếng]`, `test_start_with_broker_link_writes_nothing_but_the_rentergate_pass` |
| 3 chữ trước đồng ý | bot :: `test_text_before_consent_no_ai_no_draft_rc4_once`, `test_photo_before_consent_is_held` |
| 4 chia số qua nút | bot :: `test_shared_contact_before_consent_is_not_stored` |
| 1.1 nút cũ, /me | bot :: `test_old_rb_button_answers_rc5_and_stops`, `test_me_command_passes_the_gate` |
| 5 bấm rc:ok | bot :: `test_agree_writes_two_rows_edits_to_rc6`, `test_agree_replays_the_broker_link`, `test_after_consent_text_reaches_the_bot` |
| 6 bấm hai lần, chỉ thêm | bot :: `test_agree_twice_still_two_rows_and_rows_never_change` |
| 7 ngôn ngữ | bot :: `test_unknown_telegram_language_english_rc1_and_language_row` |
| 1.1 bước 3 miễn trừ | bot :: `test_admin_is_not_asked`, `test_unlimited_test_account_is_asked` |
| 8 đủ 5 tiếng, nguyên văn | text :: cả tệp |
| 9 xoá hồ sơ | bot :: `test_delete_profile_removes_consent_and_asks_again` |
| 10 đổi phiên bản | bot :: `test_new_policy_version_asks_again` |
| 11 /s/ | share :: `test_booking_without_a_true_consent_is_refused_and_writes_nothing[6]`, `test_booking_with_consent_keeps_the_proof_on_the_row[vi,en]`, `test_form_has_an_empty_consent_box_with_the_approved_words[5]`, `test_page_script_checks_the_box_before_sending` |
| 12 mini app | app_outbox :: `test_old_renter_without_consent_cannot_write_from_the_mini_app`, `test_reads_language_and_delete_stay_open`, `test_after_consent_in_the_bot_the_mini_app_writes_again`, `test_mini_app_shows_rc9_through_the_api_layer` |
| 13 người cũ, RC8 (Q4) | bot :: `test_old_renter_is_asked_at_the_next_message`; app_outbox :: `test_rc8_once_per_old_renter_and_new_homes_paused` |
| 14 cổng giao diện | share :: `test_no_new_colour_codes_or_fetch_in_share_page`. Ảnh 390px sáng/tối/bàn phím: KHÔNG tự động ở đây, phiên giao diện chụp tay |
| 15 thử tay staging | không tự động |
| Q1/Q2 tài liệu + /legal | legal :: cả tệp |
| Câu RC1 «thông tin liên lạc ... khi xác nhận giờ xem» với tên Telegram | app_outbox :: `test_telegram_name_reaches_the_agent_only_when_he_confirms` |

## Hợp đồng cho người code (chỗ đặc tả để ngỏ, test chọn cách hiểu này)

- **C1 Công tắc:** dòng `RENTER_CONSENT_ENABLED` trong bảng `settings` (giá trị JSON `true`), đăng ký trong
  `db.settings.REGISTRY` kiểu bool, mặc định `False`, nhóm `"renter"`. Đọc sống mỗi lần (test xoá `settings._cache`).
- **C2 Cổng bot:** module `core/renter_consent_gate.py`, coroutine `bot_gate(update, context)`, hằng `GATE_GROUP = -3`;
  cài trong `feat_renter.build_application` đúng một lần ở nhóm −3; `core.renter_gate.GATE_GROUP` đổi thành −4.
  Chặn = `raise ApplicationHandlerStop`; cho qua = trả về (không raise).
- **C3 Đường bấm:** cổng cho qua mọi callback `rc:*`; một `CallbackQueryHandler` nhóm ≥ 0 của ứng dụng thật (mẫu khớp
  `rc:`) xử lý chúng (harness tìm handler theo `pattern` của app thật, nên handler riêng hay mở rộng mẫu của
  `on_callback` đều được). `rc:ok` = đồng ý; `rc:l:<vi|en|ru|zh|ko>` = đổi ngôn ngữ tin RC1, không ghi DB.
- **C4 Giữ tham số /start:** trong `context.user_data` (harness giữ `user_data` qua các update như PTB). Sau `rc:ok`
  chạy lại `on_start` với tham số cũ; nháp phải BẰNG nháp của luồng không cổng (`parsed_fields` + `step`).
- **C5 Tin RC1:** gửi bằng `reply_text`/`send_message`; nội dung đúng bằng câu bảng (không thêm chữ) khi ngôn ngữ
  Telegram thuộc 5 tiếng. Ngôn ngữ lạ: tin BẮT ĐẦU bằng RC1 tiếng Anh (được nối thêm câu `choose_lang` = RC7), có đủ 5
  nút `rc:l:*`. Bàn phím có nút callback `rc:ok` nhãn RC2 và đúng một nút url nhãn RC3, url chứa `/legal/`
  (trang công khai, không phải `/v3/terms`).
- **C6 RC4:** trả lời tin chữ/ảnh/số đúng bằng RC4, kèm lại nút `rc:ok`; tin thứ hai trong 60 giây không nhắn thêm.
  Test chỉ kiểm trong 60 giây (đồng hồ test: `rw.clock` + `db.vntime.now`).
- **C7 RC5:** nút cũ `rb:*` → `query.answer(RC5)` đúng một lần, handler không chạy.
- **C8 RC6:** `rc:ok` SỬA chính tin RC1 (cùng `message_id`) thành RC6.
- **C9 Bảng `renter_consent`:** cột như đặc tả 1.4; một lần bấm = 2 dòng `privacy` + `tos`, `version` lấy
  `db.consent.PRIVACY_VERSION` / `TOS_VERSION` ĐỌC LÚC CHẠY (test monkeypatch hằng của module), `channel='renter_bot'`,
  `text_ref='RC1@v1'`, `lang` = ngôn ngữ tin đang hiện; bấm lại không thêm dòng; `UPDATE` bị trigger chặn
  (`sqlite3.DatabaseError`); `renter_profile.delete` xoá dòng của người đó.
- **C10 Câu bot:** `renter/renter_consent_text.py`, hàm `get(code, lang)` trả câu đã thay xưng hô (hiện «bạn»), mã
  `"RC1".."RC6","RC8","RC9"`. Không chép câu vào `renter_text.py`.
- **C11 RC1 ru/zh/ko:** Khanh duyệt sửa «tương ứng» nhưng chưa có câu chữ nguyên văn → test chỉ ghim: không còn chữ
  «số điện thoại» của tiếng đó (`номер телефона` / `电话号码` / `전화번호`), vẫn có Ember, TrueNest, Claude, Anthropic,
  tên màn «Riêng tư & hồ sơ» và tên nút RC2 của tiếng đó. RC1 **en** ghim nguyên văn theo phép thay cơ học
  «phone number» → «contact details» (xem hằng `RC1["en"]` trong harness) — cần Khanh liếc lại câu en.
- **C12 Câu /s/:** `webapp/share_text.TEXT[lang]` khoá `consent_label` (RC10), `consent_required` (RC11), `consent_link`
  (RC12), cả 5 tiếng nguyên văn bảng.
- **C13 /s/ máy chủ:** chỉ JSON `true` là đồng ý; thiếu / `false` / `null` / `"true"` / `1` / `"1"` → 400
  `{"error":"consent_required","field":"consent"}`, 0 dòng `share_bookings`. Đồng ý → dòng có `consent_version`
  (= `db.consent.PRIVACY_VERSION`), `consent_at` (giờ máy chủ), `consent_lang` (= `lang` của body).
- **C14 /s/ form:** `input type=checkbox name=consent` không `checked`, nhãn RC10, link `<a href="…/legal/privacy…">`
  chữ RC12, ô lỗi `data-error="consent"`, câu RC11 có trong trang (để script hiện), `submitBooking` đọc ô tích trước
  `postBook(body)` và đưa `consent` vào body. Không thêm mã màu hex, số `fetch(` trong share.py không tăng (đo main: 5).
- **C15 Mini app — LỆCH ĐẶC TẢ CÓ CHỦ Ý:** đặc tả 1.2 ghi mã `consent_required`, nhưng `webapp/static/v2/api2.js:22`
  hôm nay đã chuyển mọi 403 `consent_required` sang màn Điều khoản của MÔI GIỚI (`onTermsRequired`, `/v3/terms`) — khách
  sẽ bị đưa vào màn MG. Test chọn mã riêng `renter_consent_required`: khi bật và người thuê chưa đồng ý, mọi route
  `role="renter"` ghi (POST/PUT) trả 403 `{"error":"renter_consent_required","error_vi":RC9 vi,"error_en":RC9 en}`
  (theo mẫu `renter_closed`); miễn mọi GET, `POST /api/renter/language`, `POST /api/renter/profile/delete`.
  `api2.js` có nhánh riêng cho `renter_consent_required`.
- **C16 RC8 (Q4 «làm đơn giản» + «RC8 vẫn code»):** cách hiểu: khi bật, `renter_tick` gửi RC8 (kèm nút `rc:ok`) đúng
  MỘT lần cho mỗi người thuê có yêu cầu mở mà chưa đồng ý, và **không gửi tin căn mới** (`notice:proposals`) cho người
  đó — vì câu RC8 đã duyệt hứa «tạm dừng gửi căn mới». Không có ân hạn 7 ngày.
- **C17 Tài liệu:** Điều khoản vi có «Ember đang mở cho người thuê được môi giới mời», bỏ «chưa mở cho người thuê»;
  en có «Ember is open to renters invited by an agent», bỏ «not yet open to renters». Chính sách mục 6 vi có «hoặc tích
  ô đồng ý trên trang đặt lịch xem»; en có «tick(ing) the consent box on the viewing booking page». `TOS_VERSION` và
  `PRIVACY_VERSION` khác `2026-12-06`, khớp `VERSIONS.json` (cổng MG có sẵn tự hỏi MG đồng ý lại).
- **C18 Trang /legal:** `GET /legal/privacy` và `/legal/tos`, `?lang=vi|en`, không cần đăng nhập, trả HTML; lang khác
  (ru/zh/ko) → bản tiếng Anh.

## Đo trên main (180d7e0a)
Xem báo cáo commit. Ca xanh trên main có chủ đích:
- `test_telegram_name_reaches_the_agent_only_when_he_confirms` — câu RC1 đúng với code hôm nay; ghim để giữ đúng.
- `test_reads_language_and_delete_stay_open` — cửa miễn trừ đã mở sẵn; ghim để cổng mới không đóng nhầm.
- `test_bot_sentences_live_in_their_own_file` — ghim ranh giới tệp (đặc tả mục 5).
