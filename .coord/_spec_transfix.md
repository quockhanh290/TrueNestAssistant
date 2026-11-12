# TRANSFIX — AI dịch mô tả căn trên trang /s/ (vòng 0, Opus, 12/11/2026)

Gốc: main 495656c, nhánh transfix. Số đo thật: TrueNestAssistant/.coord/slang/d21c-measure-2026-11-12.md
(AI thật haiku, 24 lượt). Đặc tả gốc: _spec_slang.md dòng 51-56 (D2: gửi ngay, dịch nền, "AI giả chậm 2 giây
thì gửi vẫn trả về dưới 1 giây"), _spec_slang2.md (giá kiểu bản địa, địa danh bỏ dấu).
Quyết định áp dụng: DESCSRC 08/11 (chỉ mô tả môi giới đã xác nhận, đã lọc SĐT mới tới AI), SLANG2 09/11 (giá
kiểu bản địa ở ô giá, địa danh bỏ dấu), **TRANSFIX 12/11 (popup Khanh): giá trong MÔ TẢ do AI dịch cũng đổi sang
kiểu bản địa giống ô giá chính (25M ₫, 2,500만 ₫, 2500万 ₫, 25 млн ₫); nhánh "giữ nguyên 25 triệu/tháng" bỏ;
máy kiểm số sau dịch phải hiểu các dạng bản địa để không từ chối oan.**

Test chấp nhận: tests/acceptance/transfix/ (17 đỏ strict xfail, 12 canh xanh, 1 skip ghi lại nhánh đã bỏ).
Không gọi AI thật: test giữ hàm translate._anthropic THẬT, chỉ thay lời gọi HTTP bên dưới (urllib.request.urlopen)
bằng AI giả trả lời đúng kiểu đã đo. AI giả đọc văn bản nguồn theo khung câu lệnh hiện có (translate.py:266-271:
nguồn bắt đầu sau dòng trống đầu tiên, kết thúc ở dòng </source>; ngôn ngữ đích ở "into <lang>." của câu lệnh hệ
thống). **Sonnet giữ nguyên khung đó** (nó cũng là luật chống chèn lệnh SEC4).

---

## A. Gửi link 5 căn trả về 0,93–1,37 s (mốc < 1 s)

**Nguyên nhân — đã xác minh một phần.**
- Trên luồng gọi, `db/send_rules.py:355-358` gọi `translate.schedule_listing_translation` cho TỪNG căn. Mỗi lần
  (translate.py:491-514) đọc DB đồng bộ: `db.get_listing`, `translations.get_content_translation` → `get_translation`
  → `_ensure` (CREATE TABLE IF NOT EXISTS + PRAGMA table_info) + `get_listing` + SELECT, rồi `_with_content_state` →
  `get_listing` lần nữa. Không có lời gọi AI nào trên luồng gọi (AI đã nằm ở luồng nền) — nghi "AI chạy đồng bộ" là SAI.
- Con số (DB test, AI giả, đếm bằng test): luồng gọi mở **6 kết nối DB khi tắt dịch, 10 khi bật (1 căn); 22 và 42
  (5 căn)** → dịch thêm 4 kết nối mỗi căn. cProfile cùng DB: 5 căn tắt dịch 0,36 s; bật dịch 0,64–0,78 s, trong đó
  `schedule_listing_translation` chiếm 0,32–0,45 s (≈ 55%).
- Phần còn lại tỉ lệ theo số căn: `gate.usable_listing` gọi hai lần mỗi căn (send_refusal dòng 425-426 và
  build_client_message dòng 361), mỗi lần `owner_of` + `get_listing`.
- **Thiếu bằng chứng:** tỉ lệ trên DB thật (bản đo dùng bản sao DB lớn); tranh khoá SQLite với luồng nền
  (`ai_budget.reserve` mở BEGIN IMMEDIATE, ai_budget.py:234) — chưa ai kiểm.

**Hành vi đúng.** `prepare_send` khi lang ≠ vi chỉ khởi động việc dịch nền MỘT lần cho cả danh sách căn; mọi
kiểm tra từng căn (căn còn không, có nội dung để dịch không, đã có bản dịch AI còn mới không, sửa tay, lỗi trong
1 giờ, đang dịch dở) chạy ở luồng nền. Luồng gọi chênh giữa bật và tắt dịch **≤ 2 kết nối DB bất kể số căn**.
**Mặc định:** một luồng điều phối tên "listing-translation" làm các kiểm tra rồi mở luồng từng căn (vẫn song
song như hiện tại — đo 5–10 s cho 5 căn; chạy tuần tự sẽ thành 10–25 s); luồng điều phối **join các luồng con
trước khi kết thúc**, để test SLANG (join các luồng tên "listing-translation") vẫn chờ đủ. Giữ nguyên chữ ký và
hành vi của `schedule_listing_translation` (trang /s/ gọi nó khi mở, translate.py:547+), giữ khoá chống trùng
(path, căn, ngôn ngữ). Không đổi luật gửi, không đổi `usable_listing` (lượt khác; ghi chú: gọi trùng hai lần
mỗi căn là việc giảm thời gian kế tiếp nếu cổng đo trên DB thật vẫn > 1 s).
**Cổng đo (không phải test):** đo lại "gửi trả về" 5 căn trên bản sao DB thật như báo cáo d21c.

Test: test_a_translation_adds_no_per_listing_db_work_to_the_send[1,5] (đỏ); canh: background vẫn dịch đủ
5 căn, 1 căn AI chậm 2 s vẫn trả về < 1 s.

## B. Bản dịch bị từ chối cả hai lần (6/72 căn-lượt)

**Nguyên nhân — đã xác minh trong code; khớp các ca đo nhưng chưa đối chiếu từng ca** (out.json và log lúc đo đã
xoá cùng thư mục tạm).
1. **Từ chối oan dạng 만/万.** `_output_keeps_numbers` (translate.py:237) đòi mọi số nguồn có trong bản dịch;
   `_same_number_in` (translate.py:228-234) chỉ biết nhân 1.000 / 1.000.000 / 1.000.000.000 và cắt số 0 cuối
   (10500000 → 105). "1,050만 ₫" cho ra 1050, không khớp → từ chối. Test: ko và zh, mỗi ngôn ngữ 2 lời gọi AI,
   không lưu gì.
2. **Từ chối oan dạng ru nhóm bằng dấu cách** ("10 500 000 ₫", kể cả dấu cách không ngắt): `_NUMBER_TOKEN`
   (translate.py:214) tách thành 10 / 500 / 0, và `descsrc._RE_GROUPED` (descsrc.py:510) đọc "000 ₫" là giá
   mới = 0 → `_output_adds_nothing` từ chối và **trả về ngay, không thử lần hai** (translate.py:342-344).
   Test: 1 lời gọi, không lưu.
3. **Lỗ ngược (an ninh):** giá AI tự thêm ở dạng bản địa ("월 1,500만 ₫") lọt qua `_output_adds_nothing` vì
   `extract_money` chỉ đọc dạng Việt/Latin → bản dịch có giá lạ vẫn được lưu. Test đỏ.
4. Dạng "10.5M ₫" (en) và "10,5 млн ₫" (ru) đang qua (105 = 10500000 bỏ số 0) — giữ nguyên (test canh).
- "Thêm số 10" ở bản ko/zh ĐÃ LƯU trong báo cáo: dạng 1050만 bị từ chối nên bản đã lưu nhiều khả năng là dạng
  "10.5…", tức là dương tính giả của script chấm — **thiếu bằng chứng** (bản dịch mẫu đã xoá).
- Các lần từ chối do lệch số dòng (`shape_ok`, db/post_lang.py:68): **chưa ai kiểm** từng ca (ca en 5 căn 1/15).

**Hành vi đúng.** Máy kiểm số và máy kiểm "không thêm giá" hiểu các dạng bản địa: 만/万 (×10.000), 억/亿
(×100.000.000), млн / тыс, M, nhóm bằng dấu cách và dấu cách không ngắt, dấu phẩy thập phân kiểu ru. Đúng giá thì
lưu; đổi số hoặc thêm giá (mọi dạng) thì vẫn từ chối. `extract_money` đang được `description_price_warning` dùng:
không đổi hành vi cũ của nó (R1/R25) — thêm hàm mới hoặc tham số mặc định giữ hành vi cũ.

Test: test_b_local_money_form_from_the_ai_is_kept[ko,zh], test_b_ru_space_grouped_amount_is_kept,
test_b_added_price_in_local_form_is_refused (đỏ); canh: dạng 10.5M / 10,5 млн vẫn qua một lời gọi, đổi
"2 phòng" thành 3 vẫn bị từ chối (2 lời gọi).

## C. Bản dịch đã lưu còn chữ Việt (14 bản)

**Nguyên nhân — đã xác minh.**
- Đường dịch mô tả căn chỉ kiểm hình dạng + số (translate.py:341-347) rồi lưu (translate.py:449-481). Không có
  bước nào kiểm "còn chữ Việt" hay bỏ dấu. Đường dịch BÀI ĐĂNG có cả hai (`db/post_lang.finish_translation`,
  post_lang.py:94-111: bản giống nguồn → hỏng; còn > 2 từ Việt → hỏng; còn lại thì `fold_marked_words` bỏ dấu)
  nhưng đường mô tả không gọi nó. Test với AI giả để sót "Tấn Thiện" và "(Mặt tiền)": cả 4 ngôn ngữ lưu nguyên dấu.
  AI giả trả dòng tiêu đề chưa dịch: được nhận ngay ở lần 1 (1 lời gọi); trả chưa dịch cả hai lần: vẫn lưu.
- "25 triệu/tháng" ở lại: câu lệnh hệ thống bảo AI "Keep numbers, prices, and unit names unchanged"
  (translate.py:257) — AI làm đúng lời. Với quyết định 12/11 việc này chuyển sang mục P.

**Hành vi đúng (mặc định đề xuất, lý do đo được).** Mỗi lần AI trả lời, sau khi qua kiểm hình dạng và số:
1. Dòng chưa dịch: một dòng bản dịch, sau khi bỏ dấu, giống dòng nguồn tương ứng và dòng nguồn có **≥ 2 từ viết
   thường mang dấu tiếng Việt** → lần trả lời đó hỏng, hỏi lại một lần như lỗi hình dạng; hỏng cả hai lần → như
   lỗi hiện nay (bản Việt + ghi chú, khoá 1 giờ). Dòng chỉ gồm tên riêng viết hoa ("Kiệt Lê Độ, Sơn Trà" →
   "Kiet Le Do, Son Tra") không tính là chưa dịch (test canh).
2. Từ còn dấu tiếng Việt → bỏ dấu bằng `db.post_lang.fold_marked_words` (tên người "Tấn Thiện" → "Tan Thien",
   giống địa danh SLANG2). Phần chú thích "(Mặt tiền)" thành "(Mat tien)" — chấp nhận ở vòng này.
- Không dùng luật "> 2 từ Việt cả bài thì hỏng" của bài đăng: ca đo tg:ba1330ebbef2 + tg:b0669a3581f1 có 4 từ sót
  ở 2 dòng, luật đó sẽ vứt cả bản dịch tốt và khách thấy toàn tiếng Việt.

Test: test_c_leftover_name_and_gloss_lose_their_marks[en,ko,zh,ru], test_c_untranslated_title_line_is_asked_again
[ko,ru], test_c_title_untranslated_twice_stores_nothing (đỏ); canh: dòng toàn tên riêng Latin vẫn lưu một lời gọi.

## P. Giá trong mô tả AI dịch theo kiểu bản địa (Khanh quyết 12/11)

**Hành vi đúng.** Mọi số tiền trong mô tả ≥ 1.000.000 ₫ hiện trên bản dịch đúng kiểu ô giá chính:
`webapp/share_text.money(giá, lang, kind="rent")` (share_text.py:434) — en 25M ₫, ko 2,500만 ₫, zh 2500万 ₫,
ru 25 млн ₫; "/tháng" đi kèm thành chữ tháng của ngôn ngữ đó; bản dịch không còn "triệu"/"tháng" (kể cả bỏ dấu).
Số tiền < 1.000.000 ₫ theo kiểu phí của cùng hàm (kind mặc định). Áp dụng cả khi AI giữ nguyên "25 triệu/tháng"
và khi AI tự đổi sang dạng bản địa.
**Mặc định cách làm (Sonnet được chọn cách khác nếu test xanh):** thay mỗi số tiền nguồn bằng một mã giữ chỗ không
chữ Việt trước khi gửi AI (như cách giữ SĐT của bài đăng, translate.py:139 `_protect_post_phones`), câu lệnh bảo giữ
mã nguyên văn, rồi điền chuỗi bản địa sau khi AI trả lời và trước các bước kiểm. Mã bị mất/đổi → lần trả lời hỏng.
Nhánh "giữ nguyên như môi giới viết" đã bỏ: test_p_alt_description_price_kept_as_written để skip, chỉ ghi lại.

Test: test_p_description_price_written_as_main_price_field[en,ko,zh,ru] (đỏ).

## Ca canh (xanh trên gốc, phải giữ xanh)
- Không lọt SĐT: số trong mô tả không tới AI và không vào bản lưu (2 kiểu AI).
- Không đổi số: 3 tầng, cọc 2 tháng, 5m còn đủ trong bản lưu (4 ngôn ngữ).
- 1 căn với AI chậm 2 s vẫn trả về < 1 s; gửi 5 căn vẫn dịch đủ 5 căn trước lần mở đầu.

## Không được xảy ra
- Bản dịch có số tiền khác nguồn, hoặc giá/SĐT/link không có trong nguồn, được lưu.
- Luồng gọi chờ AI hoặc làm việc DB từng căn cho việc dịch.
- Thay đổi hành vi `extract_money`, `description_price_warning`, `schedule_listing_translation`,
  `finish_translation` với các nơi gọi cũ (R1, R25).
- Gọi AI thật trong test; test chạy ngoài pytest.

## Tệp Sonnet được sửa (tầng theo R24)
- `translate.py` (miền): lịch dịch theo lô, kiểm số/giá bản địa, dòng chưa dịch, bỏ dấu, giá bản địa.
- `db/send_rules.py` (miền): CHỈ dòng 355-358 (gọi lịch dịch một lần cho cả danh sách).
- `db/post_lang.py`, `db/descsrc.py` (miền): chỉ THÊM hàm; hàm có sẵn giữ nguyên hành vi.
- Chỉ đọc: `webapp/share_text.py` (gọi `money`, không sửa), `db/translations.py` (không cần sửa; nếu cần thì chỉ
  thêm hàm đọc).
- Không đụng: db/core.py, db/match.py, renter_offers.py, renter_stock.py, scripts/e2e/**, tests/acceptance/**.
- Test phải chạy thêm (R26): tests/acceptance/transfix, tests/acceptance/slang, tests/acceptance/slang2, và mọi
  tệp trong tests/ nhắc `translate`, `send_rules`, `post_lang`, `descsrc`.

## Câu cần Khanh quyết (không chặn vòng 1, đã có mặc định)
1. Chú thích tiếng Việt AI để trong ngoặc như "(Mặt tiền)": mặc định bỏ dấu thành "(Mat tien)". Muốn xoá hẳn
   phần trong ngoặc thì cần luật riêng (khó phân biệt với tên riêng).
2. Ngưỡng "dòng chưa dịch" = giống nguồn sau bỏ dấu và có ≥ 2 từ thường mang dấu (mặc định ở mục C).
