# RUIFIX16 — nhãn trạng thái căn trên bot = web, câu chữ chấm sao môi giới ru/zh/ko, Back về /me (Opus vòng 0, 11/11/2026)

Mốc đo: main 597c8a8 (nhánh ruifix16, cây D:\TrueNest\TrueNestRF16). Test chấp nhận: `tests/acceptance/ruifix16/`.
Mọi lựa chọn ghi "Mặc định (Opus)" là chưa có Khanh duyệt.

## Kết quả đo 8 mục của đề bài

Sáu mục đầu của đề bài (B1, B2, B4, M1, M2, M5) đã được lượt **RUIFIX12** làm (round 0 9808180, code b0b4720, đã vào
main). Đo lại trên 597c8a8 (bộ `tests/acceptance/ruifix12` + `memulti` chạy xanh, số ở cuối tệp):

| Mục | Hiện trạng trên main | Kết luận |
|---|---|---|
| 1. B1 hạn câu hỏi "Lưu ghi chú / Tạo yêu cầu mới" | feat_renter.py:602-603 lưu `expires = giờ hỏi + 600`; :680-682 bấm sau hạn → `stale` ("Nút này không còn hiệu lực." renter_text.py:146, đủ 5 ngôn ngữ), không lưu, xoá văn bản giữ. Bot khởi động lại: renter bot không có persistence (feat_renter.py:1012 `Application.builder()...build()` không gắn persistence) → user_data rỗng → :678 trả `stale`, không lỗi. | **Đã đúng, bỏ.** Khác đề bài: hạn là **10 phút** (Mặc định Opus của RUIFIX12, _spec_ruifix12.md mục 1), đề bài đề xuất 24 giờ. Không lật (luật G2) — xem "Câu hỏi cho Khanh". |
| 2. B2 tin mới huỷ câu hỏi đang treo | feat_renter.py:595 mọi tin chữ `pop("debrief_note_or_request")` trước khi xử lý; nút cũ → :678 `stale`. Lệnh /start /my /cancel và nút khác: `_end_note_wait` (:634-647). | **Đã đúng, bỏ.** Ảnh/liên hệ không huỷ (RUIFIX12 mục 2 để ngoài phạm vi). |
| 3. B4 ask_id None | feat_renter.py:828 chỉ gán `ask_id` khi gửi được; renter_debrief.note_is_meant (renter_debrief.py:360) `reply_to_id is None or == ask_id`: tin trả lời tin khác luôn có reply_to_id ≠ None → đường thường; không nhánh nào ném lỗi. | **Đã đúng, bỏ** (test canh `test_rf12_4_note_wait_without_ask_id.py`). |
| 4. M1 ghi chú ở Lịch sử | me.css:23 `.history-row small[data-history-note]{white-space:pre-line; overflow-wrap:anywhere; text-wrap:wrap; -webkit-line-clamp:2}` thắng me.css:22 `nowrap`. | **Đã đúng, bỏ.** Khác đề bài: cắt **2 dòng** (Mặc định Opus RUIFIX12 mục 5, theo dòng xem trước tin nhắn của danh sách chat), đề bài nói 3 dòng. Không lật — xem câu hỏi. |
| 5. M2 màn hỏi sau xem nạp ghi chú | Máy chủ: renter_debrief.page trả `note` (renter_debrief.py:221); lưu `note=COALESCE(excluded.note, renter_debrief.note)` (:412) nên gửi rỗng không xoá. Web: pages-debrief.js:99 `draft.note = active.home.note || ''`, ô ghi chú vẽ sẵn (:118-119). | **Đã đúng cả hai đầu, bỏ.** |
| 6. M5 Back về /me | Có test RUIFIX12 (test_rf12_m3_m5_me_phone.py:67) nhưng cảnh bắt đầu với căn chưa xem nên chấm "mới" BẬT cả trước lẫn sau Back: một trang vẽ lại số mà giữ chấm cũ vẫn xanh. | **Viết test mạnh hơn** (mục 6 dưới). |
| 7. Nhãn trạng thái bot = web | Web: page() → `home["status"]` = `renter_debrief.home_status(...)` (renter_debrief.py:35, :69), pages-debrief.js:60 vẽ nhãn. Bot: feat_renter.debrief_ask_content (feat_renter.py:224-225) chỉ in "🏠 tên · giá", **không có trạng thái**. | **Lỗi thật — làm.** |
| 8. Câu chữ ru/zh/ko chấm sao | renter_text.py:2146-2166 (xem mục 8). | **Lỗi thật — làm.** |

## 6. M5 — Back về /me làm chấm "mới" đổi theo máy chủ, cả hai chiều
Tệp test: `test_rf16_m5_back_repaints_dot.py` (harness ME-MULTI, máy chủ thật, Chromium 390 px).
- (a) Chấm BẬT → khách mở Offers (GET offers đánh dấu đã xem, webapp/api_renter.py:67) → Back → chấm TẮT, số giữ đúng API.
- (b) Đã xem hết (chấm TẮT) → đang ở Privacy thì máy chủ quên lượt xem (xoá dòng renter_page_seen, như c2
  test_c2_hub_api.py:79) → Back → chấm BẬT, số theo API.
- Đo 12/11 (chưa ai truy tiếp, ngoài phạm vi): môi giới gửi lại cùng yêu cầu thêm một căn thì API KHÔNG tính căn đó là
  "mới", vì offer_stats so `created_at` của **đề xuất**, không của căn (renter_offers.py:417, :499). Ghi vào danh sách việc.
- Chấm = thẻ `<i>` trong `.me-count` của dòng Offers (pages-me.js:22-24). Chờ tối đa 3 giây, không sleep.
- Nếu cả hai xanh trên main: là test canh khoá hành vi (đề bài chỉ đòi test mạnh hơn). Nếu đỏ: trang phải vẽ lại từ
  `/api/renter/me` khi quay về.
- Tệp được sửa (nếu đỏ): `webapp/static/v2/pages-me.js`. Tầng: giao diện, không thêm luật.

## 7. Bot hỏi sau buổi xem dùng CÙNG nhãn trạng thái với web
- Hành vi đúng: tin hỏi của bot (`debrief_ask_content`, feat_renter.py:204-231; cùng hàm cho tin hẹn giờ
  feat_renter_outbox.py:61 và màn "căn tiếp" feat_renter.py:843/877) ghi nhãn trạng thái của căn đang hỏi bằng khoá
  `debrief_status_available` / `debrief_status_rented` (renter_text.py:2175-2188) theo ngôn ngữ yêu cầu. Trạng thái
  None (căn hết hạn, xoá...) → không nhãn, như web không vẽ viên trạng thái.
- Một hàm duy nhất: bot lấy `home["status"]` mà `renter_debrief.page()` đã trả (page gọi `renter_debrief.home_status`
  qua tên trong module). Không viết luật thứ hai trong feat_renter.py (R24). Test thay `renter_debrief.home_status`
  bằng hàm trả "rented": web và bot phải cùng đổi.
- Vị trí nhãn: Mặc định (Opus) cuối dòng "🏠 tên · giá · nhãn". Test chỉ kiểm có/không có nhãn, không kiểm vị trí.
- Giữ: dòng 🏠 vẫn có tên và giá; câu `debrief_ask` không đổi.
- Tệp được sửa: `feat_renter.py` (chỉ `debrief_ask_content`). Không đụng `renter_debrief.py`, `renter_text.py` (khoá đã có).

## 8. Câu chữ ru/zh/ko của chấm sao môi giới (khoá B8)
Nguồn: bản en là gốc (renter_text.py:2124, 2132-2138). Đo trên main:
- ru: nhãn dùng động từ quá khứ chỉ giống đực — on_time "Пришёл вовремя", late "Опоздал или спешил", và cả helpful
  "Помог", pushy_deposit "Торопил", extra_fees "Просил" — trong khi review_ask đã dùng "провёл(а)". Đúng: mọi nhãn
  review_tag_* tiếng Nga không còn dạng chỉ giống đực: dùng danh từ/trạng từ trung tính ("Вовремя", "Опоздание…") hoặc
  biến thể "(а)"/"(ла)". on_time vẫn có "вовремя", late vẫn có gốc "опозд".
- ru pushy_deposit: phải có ý ép + **trả** + tiền cọc (gốc давил/настаивал/торопил… + оплат/внес/заплат + задат/залог/депозит).
- ko pushy_deposit: phải có tiền cọc (계약금/보증금…) + **trả** (지불/입금/송금/결제/납부/내라/내도록) + ép (재촉/강요/압박/독촉/요구).
- zh helpful có "帮", không có "热情"; ko helpful có "도움", không có "친절" (en "Helpful", không phải "nhiệt tình").
- ko review_ask: bỏ "집 보기"; dùng "방문" như các câu ko khác của luồng khách (renter_text.py dùng "방문" hơn 40 lần).
- zh review_ask: bỏ "表现"; vẫn có "看房".
- Giữ: review_ask ru/zh/ko còn {broker}, {at}, "TrueNest"; 8 nhãn mỗi ngôn ngữ khác nhau, ≤ 40 ký tự (nhãn nút).
- **Ngoại lệ có chủ đích** cho luật "renter_text.py chỉ thêm dòng": lượt này được SỬA đúng các dòng ru/zh/ko trong
  `_B8_TRANSLATIONS` (renter_text.py:2146-2166). Mọi dòng khác (en, vi của B8 và mọi khoá khác) giữ nguyên — test
  `test_8_guard_only_b8_ru_zh_ko_lines_change` so `git diff 597c8a8`.
- Tệp được sửa: `renter_text.py` (chỉ các dòng trên).

## Tệp Sonnet được sửa
`feat_renter.py` (mục 7), `renter_text.py` (mục 8, chỉ dòng B8 ru/zh/ko), `webapp/static/v2/pages-me.js` (mục 6, chỉ khi đỏ).
Không đụng: `scripts/e2e/**`, `renter_debrief.py`, đường AI "giữ chỗ" (chờ SEC6), B3 xoá ghi chú (Khanh quyết không làm),
mọi test ngoài `tests/acceptance/ruifix16/` (R2, R21).

## Danh sách đột biến (G1)
| Đột biến | Test phải đỏ |
|---|---|
| Bot bỏ nhãn trạng thái (xoá phần thêm vào debrief_ask_content) | test_7_bot_shows_the_same_status_label_as_the_web (6 ca) |
| Bot tự tính nhãn từ `listing.status == 'rented'` (bỏ qua deposited / không qua home_status) | ca deposited + test_7_bot_follows_the_shared_function |
| Bot luôn ghi "available" khi status None | test_7_no_status_no_label_on_either_side |
| Hub vẽ lại số nhưng giữ chấm cũ sau Back (vẽ từ dữ liệu cũ) | test_m5a / test_m5b (test canh, xanh trên main) |
| Trả nhãn ru on_time về "Пришёл вовремя" | test_8_ru_tags_have_no_masculine_only_verb[on_time] |
| Trả zh helpful về "热情，回答清楚" | test_8_helpful_means_helpful[zh] |
| Sửa thêm một dòng en/vi trong renter_text.py | test_8_guard_only_b8_ru_zh_ko_lines_change |

## Không được xảy ra
- Bot và web cho cùng một căn hai nhãn khác nhau.
- Nhãn tiếng Việt lọt vào tin bot en/ru/zh/ko.
- Dòng 🏠 mất tên hoặc giá.
- Bất kỳ dòng renter_text.py ngoài B8 ru/zh/ko bị đổi.

## Câu hỏi cho Khanh (không chặn lượt — đề bài chọn khác RUIFIX12, theo G2 không tự lật)
1. Hạn câu hỏi "Lưu ghi chú / Tạo yêu cầu mới": giữ **10 phút** (đang chạy, RUIFIX12) hay đổi **24 giờ** (đề xuất mới)?
2. Ghi chú ở màn Lịch sử: giữ cắt **2 dòng** (đang chạy) hay **3 dòng**?

## Đỏ / xanh trên 597c8a8 (vòng 0)
Lệnh: TEMP/TMP/BOT_DB_PATH trong C:	mpf16r0inal, `python -m pytest tests/acceptance/ruifix16 -q -p no:cacheprovider`
→ **18 đỏ / 25 xanh** (65 s). Mọi đỏ là AssertionError đúng lý do:
- Mục 7: 7 đỏ — tin bot không có "Còn trống"/"Đã thuê"/"Available"/"Rented" (6 ca) và không theo home_status bị thay (1).
  Xanh: ca không nhãn (status expired), dòng 🏠 còn tên + giá.
- Mục 8: 11 đỏ — ru 5 nhãn giống đực (Пришёл, Помог, Опоздал/спешил, Торопил, Просил), ru/ko pushy_deposit thiếu ý "trả",
  zh 热情 / ko 친절, ko "집 보기", zh "表现". Xanh: 9 phép thử bộ dò giống đực, gốc nghĩa ru, chỗ trống {broker}/{at}, nhãn khác nhau ≤ 40 ký tự, chỉ đổi dòng B8 ru/zh/ko.
- Mục 6: 2 xanh (test canh: Back hiện chấm đúng cả hai chiều trên main).
Đối chứng mục 1-5: `tests/acceptance/ruifix12` + `tests/acceptance/memulti` trên 597c8a8: **165 passed**.
