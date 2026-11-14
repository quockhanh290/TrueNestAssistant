# TRANSCHECK — đặc tả (vòng 0, Opus, 12/11/2026)

Test chấp nhận: `tests/acceptance/transcheck/` (R21: Sonnet/Codex không sửa). Nguồn lỗi:
`.coord/slang/translation-style-check-2026-11-12.md` (83 câu trả lời thật của Claude, 5 căn RID, ko/zh/ru/en).
Dữ liệu thật trong test: `tests/acceptance/transcheck/real_answers.json` (chép nguyên văn; SĐT đã bị gỡ trước khi
gửi AI nên không có số nào trong tệp).

## 0. Đường code thật đang quyết lưu/từ chối
- Mọi bản dịch AI (bài đăng, mô tả căn, highlights) đi qua `translate._anthropic` (translate.py ~:370–485).
  Sau khi nhận câu trả lời, chuỗi kiểm hiện có: `shape_ok` (số dòng không rỗng) → mã `__PRICE_n__` →
  `_output_adds_nothing` (link/SĐT/@/tiền thêm: trả None ngay, không hỏi lại) → `_output_keeps_numbers` →
  `_untranslated_lines` (chỉ ở chế độ căn). Bị từ chối (trừ "adds") thì ghi log
  `Anthropic translation rejected: ...` rồi hỏi lại đúng 1 lần; lần 2 cũng hỏng thì trả None.
- `translate_listing` (translate.py ~:550) chỉ lưu khi `_anthropic` trả kết quả; None → không lưu, khoá cặp 1 giờ.
- Đo trên main (probe 83 câu, cả đường bài đăng và đường căn): 22 câu có lỗi dưới đây đều được CHẤP NHẬN ở
  đường bài đăng, 19 ở đường căn (3 câu đường căn đã bị luật "dòng chưa dịch" cũ chặn). 59 câu sạch được chấp nhận
  ở cả hai đường; 2 câu ru (đánh số cả dòng trống) đã bị `shape_ok` chặn.

## 1. Chỗ thêm và cách từ chối
Thêm một bước kiểm mới vào chuỗi trên, SAU các bước hiện có, áp cho MỌI bản dịch qua `_anthropic`
(cả bài đăng lẫn căn, không phụ thuộc `_listing_mode`). Bị từ chối thì đi đúng đường hiện có của
"untranslated": `log.warning("Anthropic translation rejected: <lý do>")`, hỏi lại 1 lần, không lưu.
Không thêm lời gọi AI, không đổi prompt (chưa có bằng chứng cần đổi: lỗi lệch giữa các lần chạy, lần hỏi lại
thường ra bản đúng — báo cáo mục "Kết luận"). Luật SĐT/giá/số/`{broker}`/mã giá hiện có giữ nguyên.
Lý do trong log (gợi ý, test chỉ kiểm tiền tố `Anthropic translation rejected`): `added line numbers`,
`prompt text in the answer`, `untranslated Vietnamese word`.

## 2. Luật
"Dòng" = dòng không rỗng; vì `shape_ok` đã qua nên dòng thứ i của bản dịch ứng với dòng thứ i của nguồn.
"Ngoài ngoặc" = sau khi bỏ các đoạn `( ... )` và `（ ... ）` (chú thích trong ngoặc được phép theo POSTLANG,
ví dụ "(Mat tien)"). "Từ Latin đứng riêng" = không có chữ cái Latin dính trước/sau, và không nằm trong hashtag
(không đứng sau `#`).

### R1. Số thứ tự dòng do AI tự thêm
- Hành vi: đếm các dòng mà bản dịch bắt đầu bằng `số 1–3 chữ số` + `.` hoặc `)` + (khoảng trắng hoặc hết dòng)
  trong khi dòng nguồn tương ứng KHÔNG bắt đầu như vậy. Từ 2 dòng trở lên → từ chối.
- Sai (đỏ): zh thật f479 "1. 出租3层住宅 … 11. ☎️ LH/（Trong Nguyen）"; ko viết cho test 3 dòng "1. … 2. … 3. …".
- Đúng/biên (không được từ chối): nguồn đã đánh số "1. Phòng khách…" và bản dịch giữ số; dòng bắt đầu bằng số
  thập phân "3.5m 폭의 골목" (sau dấu chấm là chữ số, không phải khoảng trắng).

### R2. Chữ Việt không dấu chưa dịch (chỉ khi đích ≠ vi)
- R2a `LH`: nguồn có từ `LH` đứng riêng (không phân biệt hoa thường) VÀ bản dịch, ngoài ngoặc, có `LH` đứng riêng
  theo sau là `/`, `:`, `.`, `(`, `（` hoặc hết dòng (dạng nhãn liên hệ) → từ chối. Áp cho en/ko/zh/ru.
  Sai: ru/zh/ko thật "☎️ LH/ (Trong Nguyen)", "☎️ 연락 LH/ (Trong Nguyen)", en thật "☎️ LH/ (Trong Nguyen)".
  Biên: "LH Tower" (tên toà), "#LHDaNang" → không từ chối.
- R2b `Khu`: bản dịch, ngoài ngoặc, có từ `khu` đứng riêng (hoa thường bất kỳ) theo sau là khoảng trắng + chữ
  Latin (tức "Khu" + địa danh còn nguyên) → từ chối. Chỉ áp cho ko/zh/ru: với en, AI giả của TRANSFIX viết từ
  lạ thành chữ Latin "tx" ("KHU tx tx"), bản nháp áp cả en làm đỏ 2 guard transfix2 en; hai bản en thật có "Khu"
  (id 16, 26) đã bị luật cũ + R2a chặn. Có test giữ: en "Khu Son Thuy" không bị luật này từ chối.
  Sai: zh thật "🏡 出租泳池与健身房别墅 – Khu Son Thuy, NGU HANH SON", "📍 Khu Son Thuy, Ngu Hanh Son – …".
  Biên: "(Khu Son Thuy)" trong ngoặc, "#KhuSonThuy", "Hoa Khue", "Khuc Hao", và "Khu" đứng trước chữ không phải
  Latin → không từ chối. Lý do chỉ bắt "Khu + chữ Latin": đó đúng là dạng lỗi đo được; bản AI thật không bao giờ
  để "Khu" trơ trước chữ ko/zh/ru (0/83), và cách này không làm đỏ các bộ cũ dùng AI giả của TRANSFIX.
- R2c `Master` (chỉ ko/zh/ru): nguồn có "phòng master" (hoa thường bất kỳ) VÀ bản dịch, ngoài ngoặc, có từ Latin
  `master` đứng riêng → từ chối. Sai: ru thật "🛏️ 5 спален – есть Master" (3 bản lưu). Biên: en "Master room"
  (đúng tiếng Anh); toà "The Master Tower" khi nguồn không có "phòng master"; "Masteri" (dính chữ) → không từ chối.
  Khả thi vì điều kiện "nguồn có phòng master" loại hẳn tên riêng.
- R2d `kiệt` — CHỜ KHANH QUYẾT, test đang skip. Đề xuất: nguồn có "kiệt" không đứng sau anh/chị/em/a./c./bạn/cô/
  chú/mr/ms và không trong ngoặc, VÀ bản dịch ngoài ngoặc có `kiet` Latin đứng riêng hoặc Cyrillic `кьет/кйет/киет`
  → từ chối; nguồn có người tên Kiệt thì tắt luật. Mâu thuẫn: test đã duyệt
  `tests/acceptance/transfix/test_transfix.py::test_c_guard_name_only_line_left_as_latin_is_kept` coi
  "Kiet Le Do, Son Tra" (ko) là dòng tên riêng hợp lệ. Bật R2d = bỏ test đó (cần Khanh duyệt).
- Không làm: "Mat tien" (chú thích trong ngoặc, chấp nhận theo báo cáo); tên đường/phường bỏ dấu (Le Do,
  Phan Huy Chu, Son Thuy, Ngu Hanh Son) — đúng thiết kế POSTLANG, có 59 câu thật làm cổng giữ.

### R3. Lời người dịch / lời nhắc lọt vào bản dịch
- Hành vi: bản dịch chứa (không phân biệt hoa thường) một cụm trong danh sách mà nguồn không chứa → từ chối:
  ko "우리 말로", "한국어로 번역", "번역하면", "번역문", "번역본"; zh "翻译如下", "以下是翻译", "译文", "翻译成",
  "用我们的话"; ru "вот перевод", "на нашем языке"; en "here is the translation", "translated text",
  "translation:"; mọi ngôn ngữ "<source", "</source".
  Bỏ qua luật khi nguồn nói về dịch thuật ("phiên dịch", "biên dịch", "bản dịch", "dịch thuật", "translat").
- Sai: ko thật "🏡 우리 말로 바꾸면 3층 주택 임대 – 레도 골목"; zh/en/ru viết cho test "以下是翻译：…",
  "Here is the translation: …", "Вот перевод: …".
- Biên: zh "房东会说英语，签合同时可提供翻译" (nguồn có "phiên dịch"); ko "집주인이 서류 번역을 도와줍니다"
  ("번역" trơ là từ thường, không nằm trong danh sách) → không từ chối.
- Không dùng chữ trơ "번역"/"перевод"/"翻译": "перевод" còn nghĩa chuyển khoản, "번역" trơ là tiền tố của AI giả
  trong bộ TRANSFIX (sẽ làm đỏ test cũ).

## 3. Phạm vi và cổng
- Sửa: `translate.py` (chỉ thêm hàm kiểm + một nhánh `elif` trong `_anthropic`). Không đụng vùng phiên bảo mật,
  không đổi prompt, không đổi `db/post_lang.py`.
- Cổng: `tests/acceptance/transcheck` xanh (xfail strict thành pass, skip R2d giữ skip); các bộ cũ
  transfix, transfix2, postlang, postlang2, slang, sec1, sec3, sec4, test_aitrans1*, test_translate_logging,
  test_anthropic_workspace vẫn xanh. Bản nháp tham chiếu của Opus (không commit) đã chạy qua đủ các bộ này
  (765 test; sau khi thu hẹp R2b về ko/zh/ru: transcheck+transfix+transfix2 chỉ còn 44 XPASS mong đợi, 0 lỗi khác).
- Trên main 6263d06c: transcheck 44 xfailed (đỏ) · 77 passed (cổng giữ, gồm 59 câu thật sạch) · 10 skipped (R2d).
- Chưa kiểm: người bản ngữ; tỷ lệ lỗi thật trên mẫu lớn (mẫu 5 căn); chi phí thêm do hỏi lại (ước ~1 lời gọi
  trên 4 bản ko/zh/ru theo tần suất đo, ~0,0004 USD/lời gọi — THIẾU BẰNG CHỨNG, đo lại sau khi làm).
