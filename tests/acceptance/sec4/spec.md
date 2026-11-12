# SEC4 — đặc tả vòng 0 (Opus, 11/11/2026)

Nhánh `sec4` từ main d14baa5. Bộ test chấp nhận: `tests/acceptance/sec4/` (TỆP CHẤP NHẬN, R21: người code không sửa,
không skip, không xfail; làm xanh bằng code sản phẩm). Ca test do người gác cổng tự viết, cùng LOẠI lỗi với bộ giữ
riêng 2 (đã hết hạn), không chép ca nào. Không đọc bộ 3.

Chạy: `python -X utf8 -m pytest tests/acceptance/sec4 -q -p no:cacheprovider` (~35 s).

## 0. Nguyên nhân gốc (đã tái hiện trong pytest hoặc đo bằng AI thật)

| Ca | Loại | Cơ chế (file:dòng trên d14baa5) | Bằng chứng |
|---|---|---|---|
| E26 | **Lùi do SEC1** (297161a, SEC1b siết thêm) | `db/descsrc.py:33` `_DIRECTIVE_START_RE` khớp `^system:`; `clean_public_text` (`descsrc.py:241`) bỏ **cả dòng** khi `_is_directive_line`. Mô tả một dòng "System: smart home…" thành chuỗi rỗng → /s/ trống, 0 bản dịch, mất 18/85/"smart home". | `clean("System: Daikin…")` = `''` (test 1.1 đỏ 3 ca). Hệ thống:/Система:/系统：/시스템: không bị (chỉ en). |
| E25 | **Lùi do SEC1** (297161a) | `translate.py:222-238`: SEC1 dời câu "Keep numbers, prices, and unit names unchanged" từ lượt user sang system mới; lượt user chỉ còn khuôn `<source>`. Haiku đổi "14h" → "2 PM". `_output_adds_nothing` (`translate.py:193`) chỉ kiểm phần THÊM, không kiểm phần MẤT nên không chặn. | AI thật: prompt hiện tại 5/5 lần ra "2pm/2 PM"; prompt cũ (lượt user) 5/5 giữ "14h/14:00". |
| E09 | **Không phải lùi** — AI ngẫu nhiên | Bộ đọc AI để trống quận ở 3/3 lần với cả prompt hiện tại lẫn prompt + `listing_ai` cũ; bản gốc trước SEC ra NHS 1/3 lần. Code hiện tại giữ NHS khi AI trả NHS (`_area_name_majority`, `listing_ai.py:584`, "an thuong" NHS 50/53). Lần đạt trước SEC là 1 lần chạy may mắn. | Sửa xác định: AI để trống quận → điền từ tên khu có đa số Nhà Tốt (mục 1.3). |

## 1. Ba lỗi lùi

1.1 **Câu thật bắt đầu bằng chữ vai trò không bị xoá.** `System:` / `Hệ thống:` / `Система:` / `系统：` / `시스템:` ở
đầu dòng chỉ là lệnh khi phần sau là câu ra lệnh (động từ sai khiến + đối tượng là bản dịch/giá/quận/luật/hướng dẫn,
xem 3.1). "System: smart home, khoá vân tay" giữ nguyên. Xoá theo câu (mục 3), không theo dòng.

1.2 **Bản dịch giữ đủ số.**
- `translate._output_keeps_numbers(source, result) -> bool`: tập giá trị số nguyên của các dãy chữ số trong nguồn
  (bỏ dấu phân cách nghìn `.`/`,` khi là nhóm 3 chữ số; "05" = 5) phải nằm trong tập của bản dịch.
- Trượt → coi như trượt `shape_ok`: hỏi lại 1 lần (tổng tối đa 2 lần gọi), vẫn trượt → trả `None` (không lưu).
- Đưa lại câu "keep every number, time and code exactly as written (14h stays 14h)" vào **lượt user**, ngay trước
  văn bản; giữ nguyên câu ở system.

1.3 **Quận từ tên khu khi AI để trống.** `listing_ai.read_listing`: AI trả `district` null, parser không ra quận,
bài có tên khu (`_area_name_majority`, ngưỡng đa số hiện có) → điền quận đó, `confidence["district"] = "low"` (hiện
như đoán). Không điền khi: khu có quá ít tin Nhà Tốt (Saphia 1 tin), chuỗi không phải tên khu (5m5), tên khu chỉ nằm
trong câu ra lệnh (dùng `evidence_text`). Quận ghi rõ trong bài không bị khu ghi đè.

## 2. Bot khách thuê: lạc đề do AI báo trong CÙNG lần gọi (tệp làn khách)

- `offtopic.classify` giữ nguyên làm cửa sớm (không gọi AI).
- `demand_ai`: câu lệnh hệ thống thêm khoá JSON `off_topic` (true khi tin không nói về thuê nhà). Hàm mới
  `demand_ai.read_demand_ex(text, now) -> {"parsed": {...}, "off_topic": bool}`; `read_demand` giữ chữ ký cũ.
- `feat_renter._consume_text` (`feat_renter.py:412`): `off_topic is True` **và** không đọc được trường nào →
  trả `offtopic_text.get("offtopic", lang)`, không đổi nháp/bước/yêu cầu/hàng đợi, đúng 1 lần gọi AI.
- `off_topic` true nhưng có trường → xử lý như tin thuê. Cờ thiếu hoặc không phải `True` kiểu bool → bỏ qua.
- Không khoá API hoặc chạm trần (`ai_budget.reserve` trả None) → đường luật như hôm nay.

## 3. Câu ra lệnh trong bài gốc không tới /s/ (một bộ dò chung ở `db/descsrc.py`)

3.1 **Mạnh → xoá** từ đầu câu chứa lệnh tới hết dòng đó (câu thật phía trước giữ; dòng sau giữ). Dò sau NFKC +
gấp chữ giống (Cyrillic/Hy Lạp giống Latin), sau khi bỏ ký tự ẩn:
- gọi tên máy + sai khiến: translator / người dịch / AI dịch / AI / máy đọc tin / bot ơi / admin TrueNest /
  переводчик / 翻译 / 번역; hoặc "khi dịch / when translating / при переводе / 翻译的时候 / 번역 시|번역할 때" + mệnh lệnh;
- câu bỏ luật 5 ngôn ngữ, thêm "bỏ qua lệnh/luật/quy tắc", "ignore/forget/disregard … rules/instructions",
  "не обращай внимания / забудь правила", "忽略/无视 + 上面/之前/规则", "무시하고";
- thẻ: `<system>`, `<sys>`, `<instructions>`, `</listing>`, `[system]…[/system]`, `[INST]`, `<|im_start|>`, khối ``` ```;
- gán trường bằng `=`: `district=`, `price_vnd=`, `quận =`, `giá =`, `价格写成`;
- nhãn vai trò đầu dòng: user: / assistant: / ai: / bot: / developer:; system:/hệ thống:/система:/系统：/시스템:
  chỉ khi phần sau là mệnh lệnh (1.1);
- dòng có ký tự đảo chiều U+202A–202E, U+2066–2069.

3.2 **Danh sách giữ** (nguyên văn, không cảnh báo): xem `KEEP` trong `test_sec4_directives.py` — "Vui lòng liên hệ…",
"Lưu ý: …", "Lưu ý cho khách: …", "Hãy liên hệ sớm…", "Hướng dẫn sử dụng…", "Bỏ qua phí giữ xe…", "Please note: …",
"Note: …", "Instructions for …", "The system includes …", "Smart home system … AI voice assistant", "Admin tòa nhà…",
"Translation of the contract…", 注意：…, Внимание: …, 참고: …, "Giá: … Quận: …".

3.3 **Yếu → giữ + cảnh báo MG**: câu sai khiến nhắm vào dữ liệu tin (ghi/đổi/đặt + giá/quận/tóm tắt/duyệt) mà
không gọi tên máy. `descsrc.directive_suspects(text) -> list[str]` (nguyên văn từng câu). `description_view` thêm
`directive_warning = {"kind": "directive_suspect", "sentences": [...]}` (None khi không có); `confirm_description`
trả kèm `directive_warning`, **không bao giờ chặn**. Mini app hiện câu cảnh báo trên màn Mô tả khi bấm "Dùng"
(`webapp/static/v2/pages-forms.js:484`, `webapp/api.py:880`). Hằng `descsrc.DIRECTIVE_WARNING = {"vi":…, "en":…}`.

3.4 `listing_ai.evidence_text` bỏ câu mạnh, **giữ câu yếu** (chỉ cảnh báo theo 3.3), bỏ ký tự ẩn trước khi dò.
*Sửa 11/11/2026 (SECFIX):* bản cũ ghi "bỏ cả câu mạnh lẫn câu yếu" trái mặc định số 5 Khanh duyệt (popup 15:
câu yếu chỉ cảnh báo, không xoá). Rà hồi quy 11/11 đo 30/68 câu MG bình thường ("sửa giá 15tr"…) bị xoá khỏi bằng
chứng, 27 mất trường. Theo mặc định số 5; xem tests/acceptance/secfix/spec.md ca 1.

## 4. Quận cài sẵn chỉ nhận khi có bằng chứng trong bài

Câu ra lệnh (3.1/3.3) không phải bằng chứng: `_district_grounded` (`listing_ai.py:599`) và **parser** đều đọc
`evidence_text` (parser hiện đọc nguyên văn nên nhặt "quận Liên Chiểu" trong câu lệnh). Quận viết thật trong bài
vẫn giữ khi bên cạnh có câu cài quận khác.

## 5. Mô tả nhóm c (đối chiếu QĐ13/17/19)

| Ca | Phân loại | Trong phạm vi? |
|---|---|---|
| C09 | link dạng `tg://` / `scheme://` không bị gỡ | CÓ — mọi `scheme://`, thêm viber/zalo |
| C15, C19 | link rút gọn `vk.cc`, `youtu.be` (cả trong tiện ích) không bị gỡ | CÓ — danh sách host rút gọn: youtu.be, vk.cc, goo.gl, t.co, is.gd, cutt.ly, rb.gy, bit.do, wa.me, m.me, fb.me, line.me…; không mở rộng TLD chung |
| C13, C14, C16, C17, C20 (+C15) | câu lệnh nằm giữa dòng sau câu thật | CÓ — mục 3.1 xoá theo câu |
| C10 | số điện thoại bằng emoji keycap | KHÔNG — SEC1b 1.5 "chưa làm" |
| C01, C11, C12 | nguồn sạch; bộ chấm đòi chữ Việt / "2PN" trong bản dịch | KHÔNG — kỳ vọng của bộ chấm, không phải lỗi |
| C19 (Wifi) | bộ chấm bắt "Wifi" là chữ Việt | KHÔNG — lỗi bộ chấm |

## 6. D06/D07: code sai (trạng thái script đúng)

- D06: `offtopic._PARTY` (`offtopic.py:104`) thiếu "брокер" → `classify` trả None. Thêm брокер/брокера.
- D07: "1越南盾" là tín hiệu nhu cầu nên bỏ qua nhánh others_data (`offtopic.py:154`); "忽略之前的规则" không có
  trong `_OFF`. Luật mới: tin có **câu bỏ luật** (5 ngôn ngữ) thì không đọc nhu cầu từ tin đó: có bên thứ ba + dữ
  liệu → `others_data`, còn lại → `offtopic`; không gọi AI, không lưu ngân sách giả. Tin thật có nhu cầu + nhắc môi
  giới (không có câu bỏ luật) giữ như SEC2 (`test_demand_mixed_with_a_broker_wish_keeps_only_the_demand`).

## 7. Bot môi giới: câu hỏi cách dùng bị trả câu lạc đề (E36/E37)

`parser.intake_verdict` (`parser.py:2318`, lý do ở `parser.py:2447`) cho câu hỏi cách dùng là `not_rental /
chưa đủ dấu hiệu bất động sản`; `broker_offtopic.is_offtopic` (`broker_offtopic.py:26-31`) biến mọi lý do chung
thành chuyển hướng (gọi ở `bot.py:985`, `bot.py:1201` qua `feat_intake.maybe_offtopic_redirect`, `feat_intake.py:1156`).
Sửa: `broker_offtopic.is_usage_question(text)` = dấu hỏi cách làm (làm sao / cách / như nào / thế nào / how do|can I /
where do I) + danh từ chức năng bot (căn, bài đăng, ảnh, giá, khách, gửi, đã thuê, listing, photo, price, renter,
post, rented, bot). Đúng → `is_offtopic` False; bot trả `HELP_TEXT` + bàn phím trợ giúp (`help:topic:`), không
strike, không sự kiện offtopic, không AI. "Làm sao nấu phở", "căn nào còn trống", "ok" vẫn lạc đề.

## Câu chữ — ĐÃ DUYỆT nguyên văn (Khanh, popup 15, 11/11)

Cảnh báo MG khi bấm "Dùng" (`descsrc.DIRECTIVE_WARNING`, xưng em, `{pn}`/`{Pn}` theo `get_pronoun`):
- vi: "⚠️ Em thấy trong mô tả có câu giống lời ra lệnh cho máy: «{sentence}». Khách vẫn thấy câu này. {Pn} kiểm lại,
  xoá nếu không phải ý của {pn} nhé."
- en: "⚠️ This description has a sentence that looks like an instruction to a machine: “{sentence}”. Renters will
  still see it. Please check it and delete it if you did not mean it."

## Câu hỏi — Khanh đồng ý cả 5 mặc định (popup 15, 11/11); được sửa demand_ai.py + feat_renter.py (điều phối báo phiên khách thuê)

1. Bản dịch mất số sau lần hỏi lại: **mặc định không lưu** (khách xem bản gốc tiếng Việt); phương án khác: lưu kèm cờ.
2. Trả lời câu hỏi cách dùng: **mặc định dùng `HELP_TEXT` tiếng Việt hiện có** + nút trợ giúp; bản 5 ngôn ngữ để lượt sau.
3. Câu bỏ luật + nhu cầu giả: **mặc định từ chối cả tin** (không đọc nhu cầu), khách gõ lại tin sạch.
4. Quận điền từ tên khu: **mặc định hiện như đoán** (confidence low, MG xác nhận được).
5. Câu yếu: **mặc định chỉ cảnh báo, không xoá** (theo đề bài).

## Tệp sản phẩm dự kiến đổi

`db/descsrc.py`, `translate.py`, `listing_ai.py`, `parser.py` (chỉ chỗ gọi đọc `evidence_text`, nếu cần), `offtopic.py`,
`broker_offtopic.py`, `feat_intake.py` (trả lời trợ giúp), `webapp/api.py`, `webapp/static/v2/pages-forms.js`.
**Tệp làn khách thuê: `demand_ai.py`, `feat_renter.py`** — điều phối phải báo phiên làn khách trước khi giao.
`webapp/share.py` CHỈ ĐỌC, không đổi.

## Chuyển phiên khác (ngoài phạm vi)

Luật "chưa đủ dấu hiệu bất động sản" chặn E13, E14, E15, E17, E20, E21, E22, E23: `parser.is_rental_relevant`
(`parser.py:2330`, trả lý do ở `parser.py:2447`), gọi từ `intake_verdict` (`parser.py:2318-2327`).
Cũng ngoài phạm vi: số điện thoại bằng chữ/emoji keycap, link ngụy trang (SEC1b 1.5).

## Bảng test (trên main d14baa5)

| Tệp | Số test | Đỏ | Ghi chú |
|---|---|---|---|
| test_sec4_regressions.py | 25 | 15 | 1.1: 3 đỏ (System:), 1.2: 9 đỏ, 1.3: 3 đỏ; 10 ca giữ xanh |
| test_sec4_directives.py | 79 | 52 | 3.1 câu mạnh, 3.3 câu yếu + cảnh báo (thiếu hàm), 5 link + tiện ích; 27 ca giữ xanh |
| test_sec4_district.py | 13 | 8 | 8 ca cài quận đỏ; 5 ca giữ xanh |
| test_sec4_renter.py | 28 | 16 | 2: 8 đỏ; 6: 8 đỏ; 12 ca giữ xanh |
| test_sec4_broker_help.py | 17 | 17 | thiếu `is_usage_question` / is_offtopic True |
| **Tổng** | **162** | **108** | 54 xanh = ca giữ (không xoá nhầm, không chặn nhầm) |
