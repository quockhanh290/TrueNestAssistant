# RAWDESC — đặc tả code (Opus 08/11/2026, nền b2d2f4e, nhánh `rawdesc`, cây D:\TrueNest\TrueNestRawdesc)

Quyết định gốc: `.coord/rawdesc/spec.md` (mục SỬA + CHỐT, bản ở cây chính) và popup Khanh 08/11:
AI đọc tin gốc + các trường đã đọc, viết 1–3 câu TIẾNG VIỆT chỉ nói đặc điểm riêng mà các dòng bot dựng
chưa nói; không lặp giá/địa chỉ/PN; không tên người, SĐT, Zalo/WhatsApp/Telegram/@tên, link, câu mời liên
hệ. Sau AI có luật cứng; câu nào lọt thì bỏ câu đó. Chạy khi tạo căn và description rỗng; sửa tay không bao
giờ bị ghi đè. Điền bù căn cũ một lần. Một nút "Viết lại từ tin gốc". Bỏ "Lấy từ bài đăng" + "Dùng làm mô tả
căn". Bot "Mô tả hiện tại" chỉ đọc description. Một hàm chung bot = web. AI lỗi/hết trần: không lưu, không
chặn. Cờ mặc định TẮT tới khi qua cổng holdout.

Test chấp nhận: `tests/acceptance/rawdesc/` (78 test, đỏ trên b2d2f4e). Coder KHÔNG sửa thư mục đó (R21).
Luật Codex/Sonnet: `D:\TrueNest\codex_rules.md` R1–R26, nhất là R1, R2, R14, R15, R24, R25.

## 0. Hiện trạng đã đọc (file:line ở b2d2f4e)
- Không có client AI dùng chung: ba bản sao gọi urllib riêng — `translate._anthropic` (translate.py:160),
  `listing_ai._call_model` (listing_ai.py:64), `reply_ai.call_model` (reply_ai.py:52). Cùng model
  `claude-haiku-5-5`, giá ghi trong code $0.10/$0.50 mỗi triệu token, khoá `ANTHROPIC_API_KEY`, header
  `anthropic-workspace-id` tuỳ chọn. Trần chi phí duy nhất hiện có: `db/reply_ai_budget.py` (bảng
  `reply_ai_calls`, đếm lượt theo ngày VN) + `REPLY_AI_DAILY_CAP`/`REPLY_AI_GLOBAL_DAILY_CAP` trong
  `db/settings.py:157-160`.
- Cờ mới làm theo ADMINCFG: thêm khoá vào `db/settings.REGISTRY` (DB > env > mặc định), không sửa config.py.
  Trang admin tự hiện khoá mới (pages-admin.js:57 lùi về icon `settings` nếu chưa có icon riêng).
- Mọi cửa nhận tin (forward, dán, album, ảnh-trước, web) đều chốt căn qua `write_core.submit_listing`
  (feat_intake.py:2498, 2616; db/listing_rules.py:801, 885; webapp/api.py:660, 754). Bài vi tự dựng ngay
  trong hàm này (write_core.py:119-130), trước khi có mô tả.
- Sửa mô tả bot + web đi chung `listing_rules.edit_listing_field(..., "description", ...)` (listing_rules.py:838),
  hàm này còn dịch lại bài ngoại ngữ (listing_rules.py:890-895).
- Nút cũ: bot `feat_listings.py:1088-1091` ("Lấy từ bài đăng", `postdesc:`), `feat_write.py:523-552`
  (postdesc/postdescok), `feat_write.py:639-644` ("Dùng làm mô tả căn"); app `pages-forms.js:418-445, 526-548`
  (gọi `previewPostDescription` MỖI LẦN mở form), `pages-more.js:346,359` (đọc `can_use_as_description`).
  Định tuyến bot `bot.py:1290, 1388-1390`; route `server.py:390, 408`; `api2.js:266-267`.

## 1. Tệp được sửa / tạo
| Tệp | Việc | Tầng |
|---|---|---|
| `desc_ai.py` (MỚI, gốc repo, cạnh reply_ai.py) | gọi model, đọc JSON | AI |
| `data/desc_ai_prompt.txt` (MỚI) | prompt nháp mục 6 | AI |
| `db/rawdesc.py` (MỚI) | luật cứng, điều kiện, ghi có so-khớp, trần, điền bù | domain (R24) |
| `db/core.py` | migration: cột `tg_listings.description_source TEXT` + bảng `desc_ai_calls` | DB |
| `db/settings.py` | 2 khoá `DESC_AI`, `DESC_AI_DAILY_CAP` | DB |
| `db/listing_rules.py` | `edit_listing_field`: đánh dấu `broker` khi mô tả đổi; `read_post` (dòng 1008) `can_use_as_description` luôn False | domain |
| `write_core.py` | cuối `submit_listing` (nhánh pending_info + submitted) gọi `rawdesc.schedule_autofill` | domain |
| `feat_listings.py` | `_edit_current_text` (1016-1020) chỉ đọc description; nút mới thay 1088-1091 | bot UI |
| `feat_write.py` | `on_post_use_as_description(_confirm)` chuyển sang luồng mới; bỏ nút 639-644 | bot UI |
| `webapp/api.py` | `get_listing` thêm `can_rewrite_description`; `preview_post_description` → rawdesc; `use_post_as_description` → 400 `removed` | web handler |
| `webapp/static/v2/pages-forms.js` | nút "Viết lại từ tin gốc", lấy cờ từ payload căn, không gọi preview lúc mở form | web UI |
| `scripts/rawdesc_backfill.py` (MỚI) | điền bù một lần | script |
| `webapp/static/v2/pages-admin.js` (tuỳ chọn, 1 dòng ROW_ICON) | icon riêng cho 2 khoá mới | web UI |

KHÔNG đụng: pages-hub.js, pages-listings.js, ui2.js, app2.css, share.py, server.py, api2.js, pages-more.js,
config.py, bot.py, feat_intake.py, translate.py, listing_ai.py, reply_ai.py, db/reply_ai_budget.py.
(pages-more.js giữ nguyên vì nút "Dùng làm mô tả căn" chỉ hiện khi `can_use_as_description === true`, nay
luôn False; dọn mã chết để lượt dọn sau. feat_intake.py không cần sửa vì móc ở write_core.)

## 2. Lưu trữ
- Cột `tg_listings.description_source TEXT` (NULL = căn cũ chưa rõ). Giá trị: `'ai'` (chỉ do điền tự động /
  điền bù ghi), `'broker'` (mọi lần môi giới lưu mô tả KHÁC giá trị đang có, kể cả lưu rỗng, kể cả lưu chữ do
  nút Viết lại sinh ra). Không thêm vào `parsed` (DB chặn trường lạ, ALLOWED_PARSED_FIELDS).
- Bảng `desc_ai_calls(id INTEGER PK, listing_id TEXT, called_at TEXT, ok INTEGER, cost_usd REAL,
  source_hash TEXT, door TEXT)`; `door` ∈ `autofill|rewrite|backfill`. Ngày đếm theo giờ VN: dùng lại
  `db.reply_ai_budget._stamp/_day_bounds` (R15), không tạo đồng hồ mới. Không lưu nội dung tin/câu AI.
- Bảng `reply_ai_calls` KHÔNG đổi (trần REPLY_AI đếm mọi dòng của nó, R25).

## 3. Hàm (chữ ký là hợp đồng với test)
### 3.1 `db/settings.py`
- `"DESC_AI": _s("bool", False, "system", "AI viết mô tả căn", "Bật thì AI viết 1–3 câu mô tả từ tin gốc khi căn chưa có mô tả.")`
- `"DESC_AI_DAILY_CAP": _s("int", 300, "system", "Lượt AI viết mô tả mỗi ngày", "Trần số lần gọi AI viết mô tả cho cả hệ thống.", "lượt/ngày", 0, 10_000)`
  Env `DESC_AI=1` bật được (test dùng env), admin `settings.set` bật được.

### 3.2 `db/rawdesc.py` — luật cứng
- Hằng: `MIN_SOURCE_LETTERS = 40`, `MAX_SENTENCES = 3`, `MAX_CHARS = 400`.
- `source_text(raw_text) -> str`: bỏ SĐT (`translate.strip_phone_numbers`), @tên, link, email; giữ phần còn lại.
  Đây là chữ DUY NHẤT gửi cho AI.
- `has_source(listing) -> bool`: số chữ cái (isalpha) của `source_text` sau khi bỏ dòng chỉ có liên hệ ≥ MIN_SOURCE_LETTERS.
- `contact_names(raw_text) -> set[str]`: (a) từ ngay sau danh xưng Mr/Mrs/Ms/Miss/Mister/Madam/Sir (có/không
  dấu chấm) và anh/chị/cô/chú/em + chữ hoa; (b) chữ trong ngoặc trên dòng có SĐT/Zalo/WhatsApp/Telegram
  ("(PT)"); (c) tên sau "message/text/call/contact/liên hệ/nhắn/gọi" viết hoa ("message PT"); (d) @tên bỏ @.
- `scrub_contacts(text, raw_text="") -> str`: tách câu (không tách sau Mr./Ms./Mrs./Dr./St.; không tách giữa
  số "796.795.542" hay "www.x.vn"), BỎ cả câu khi có: chuỗi số dạng SĐT (≥8 chữ số với phân cách); từ khoá
  CONTACT của `.coord/rawdesc/filt.py:8` (zalo, whatsapp, telegram, viber, wechat, kakao, line id, email,
  hotline, contact, liên hệ/lien he, inbox, call, gọi, http/www/t.me/.com/.vn, @tên, facebook, fanpage,
  follow, dm, nhắn tin, tel, sdt, phone, mobile, booking, đặt phòng, hẹn xem, schedule/arrange viewing);
  câu mời: `\b(message|text|ping|reach out|get in touch)\b`, `(arrange|book|schedule|hẹn)\b.{0,25}(viewing|visit|tour|lịch|xem)`,
  `\bnhắn\b`, `\bib\b`; danh xưng + Tên (mục a); bất kỳ tên nào trong `contact_names(raw_text)` đứng thành từ
  riêng (≤3 chữ thì so phân biệt hoa thường). Trả các câu còn lại nối bằng dấu cách; hết câu → "".
- `clean_ai_sentences(sentences, raw_text) -> str`: lấy tối đa MAX_SENTENCES câu đầu; bỏ câu không có ký tự
  tiếng Việt có dấu (ăâêôơưđ + dấu thanh) → chặn câu tiếng Anh; qua `scrub_contacts`; cắt ≤ MAX_CHARS theo
  ranh giới câu.

### 3.3 `db/rawdesc.py` — hàm dùng chung
- `draft_from_source(listing, *, door, path=None) -> {"ok": bool, "kind": str, "text": str}` — HÀM CHUNG DUY
  NHẤT sinh chữ (bot, web, điền tự động, điền bù đều gọi nó qua tên module, để patch được). `kind`:
  `ok | off | no_key | no_source | cap | ai_failed | empty`. Thứ tự: cờ `DESC_AI` → khoá → `has_source` →
  trần `DESC_AI_DAILY_CAP` (đếm `desc_ai_calls` hôm nay, mọi door) → `desc_ai.call_model` → ghi một dòng
  `desc_ai_calls` (cả khi lỗi) → `clean_ai_sentences`. Không bao giờ ném lỗi.
- `autofill_if_empty(listing_id, *, door="autofill", path=None) -> {"written": bool, "kind": str}`:
  bỏ qua khi status ∈ {draft, deleted}, description khác rỗng, `description_source == 'broker'`, hoặc đã
  có dòng `desc_ai_calls` ok=1 cùng listing_id + source_hash (sha256 của source_text) → không gọi AI lần hai.
  Ghi bằng MỘT câu UPDATE so-khớp: chỉ ghi khi ngay lúc ghi description vẫn rỗng và source khác 'broker'
  (môi giới lưu giữa chừng thì thắng — test `test_broker_edit_during_ai_call_wins`). Ghi `parsed.description`
  + `description_source='ai'`, bỏ "description" khỏi missing_fields nếu có, ghi một dòng tg_events
  (changed_by `ai_desc`). Không đổi `updated_at` theo kiểu "môi giới vừa sửa" (giống `set_listing_map`,
  db/listings.py:180). Sau khi ghi ở door autofill: dựng lại bài vi đã lưu nếu bài chưa sửa tay, bằng đường
  có sẵn (`listing_rules.regenerate_posts(broker_id, listing_id, confirm=False)`; kind `hand_edited` thì để
  nguyên). Door backfill KHÔNG dựng lại bài (câu hỏi Q3).
- `_spawn(fn, *args, **kwargs)`: nơi DUY NHẤT tạo thread (daemon). Test patch nó để chạy ngay.
- `schedule_autofill(listing_id)`: `_spawn(autofill_if_empty, listing_id)`; bọc try, lỗi chỉ log một dòng
  không có nội dung tin.
- `can_rewrite(broker_id, listing_id) -> bool`: căn thuộc môi giới (usable_listing), cờ bật, `has_source`.
- `preview_rewrite(broker_id, listing_id) -> {"ok", "kind", "text", "error_vi"}`: door `rewrite`, KHÔNG ghi.
  `error_vi` tiếng Việt cho mỗi kind (not_found, off, no_source, cap, ai_failed, empty).
- `rewrite_from_source(broker_id, listing_id, *, source, confirm) -> dict`: chưa confirm mà description
  khác rỗng → `{"ok": False, "kind": "needs_confirm"}` (KHÔNG gọi AI); ngược lại `preview_rewrite` rồi ghi
  qua `listing_rules.edit_listing_field(..., "description", text, source=source)` (để dịch lại bài ngoại
  ngữ như mọi lần sửa) → source thành 'broker'. Ghi THAY, không nối (bấm hai lần không nhân đôi chữ).
- `backfill(*, path=None, dry_run=False) -> {"eligible": n, "written": n, "failed": n, "skipped": n}`:
  duyệt căn không draft/deleted, description rỗng, source khác 'broker', `has_source`; gọi
  `autofill_if_empty(door="backfill")` tuần tự (không thread). dry_run: chỉ đếm, KHÔNG gọi AI.

### 3.4 `desc_ai.py`
- Hằng giống reply_ai.py:15-19 (MODEL `claude-haiku-5-5`, URL, VERSION), `MAX_TOKENS = 300`, `TIMEOUT = 12`.
- `call_model(source, known, *, timeout=TIMEOUT) -> list[str] | None`: system = `data/desc_ai_prompt.txt`;
  user = JSON `{"source": source, "known": known}` (`known` = các trường parsed bot đã dựng dòng: giá, loại,
  PN, WC, m², đường/phường/quận/toà, nội thất, ngày trống, cọc, hạn thuê, thú cưng, khách nước ngoài, điện
  nước, highlights, amenities). Gọi `urllib.request.urlopen` (đúng như reply_ai.py:81-83, để test giả được).
  Model trả `{"sentences": [...]}`; sai dạng / lỗi HTTP / hết giờ → None. Log một dòng: thời gian, token,
  cost_usd (giá như reply_ai.py:98) — KHÔNG log khoá, KHÔNG log nội dung tin hay câu trả lời.
- `last_cost_usd()` như reply_ai.py:32.
- Ghi chú: đây là bản sao thứ tư của đoạn urllib. Không gộp client chung trong lượt này (R25: không viết lại
  code 3 lượt khác); nếu Khanh muốn gộp thì làm lượt riêng (Q1).

### 3.5 `write_core.submit_listing`
Thêm `rawdesc.schedule_autofill(listing_id)` ngay trước `return` ở nhánh `pending_info` (dòng 87) và
`submitted` (dòng 138). Không thêm ở `possible_duplicate`/`linked_duplicate`/`already_submitted`. Lỗi trong
schedule không được làm hỏng kết quả trả về.

## 4. Giao diện
### 4.1 `feat_listings._edit_current_text` (description)
Chỉ đọc `parsed.description`; rỗng → "Hiện chưa có mô tả." (giữ câu có sẵn dòng 1020).
### 4.2 Nút bot
Trong `_prompt_edit_field` khi field == description và `rawdesc.can_rewrite(...)`: một nút
`"Viết lại từ tin gốc"`, `callback_data=f"postdesc:{listing_id}"` (giữ tiền tố cũ → bot.py không đổi; tin cũ
bấm vẫn vào luồng mới).
### 4.3 `feat_write`
- `on_post_use_as_description` (postdesc:): description rỗng → làm luôn như confirm; có chữ → hỏi
  "Mô tả hiện tại sẽ được thay bằng bản AI viết lại từ tin gốc." + nút `✅ Viết lại` (`postdescok:<id>`) +
  `❌ Hủy` (quay về màn sửa căn). Không gọi AI ở bước hỏi.
- `on_post_use_as_description_confirm` (postdescok:): `rewrite_from_source(..., source="bot", confirm=True)`
  qua `asyncio.to_thread`; thành công → hiện "Đã viết lại mô tả:\n\n<chữ>" + nút về màn sửa; lỗi → `error_vi`.
  Môi giới khác → "Tin này không còn nữa." (không gọi AI).
- `on_write_edit_prompt`: bỏ hẳn nút "Dùng làm mô tả căn" (dòng 639-644), chỉ còn "❌ Hủy".
### 4.4 `webapp/api.get_listing`
Thêm `result["can_rewrite_description"] = rawdesc.can_rewrite(broker_id, listing_id)` (không gọi AI).
### 4.5 Route cũ dùng lại (server.py, api2.js không đổi)
- `api.preview_post_description` → `rawdesc.preview_rewrite`; 200 `{"description": text}`; not_found 404;
  mọi lỗi khác 400 `{"error": kind, "error_vi": ...}` (không 500, không 502 — app tự tải lại khi 502).
- `api.use_post_as_description` → luôn 400 `{"error": "removed", "error_vi": "Nút này đã bỏ. Dùng nút Viết lại từ tin gốc ở ô Mô tả."}`.
- `listing_rules.read_post` dòng 1008: `"can_use_as_description": False`.
### 4.6 `pages-forms.js`
- `bindPostDescriptionButton`: nhãn "Viết lại từ tin gốc"; `available` lấy từ `d.can_rewrite_description === true`
  của `API.listing(id)`; BỎ lời gọi `API.previewPostDescription` trong `load` (dòng 539-548).
- Bấm: ô có chữ → `PF.confirm('Thay mô tả hiện tại bằng bản viết lại từ tin gốc?')`; rồi gọi
  `API.previewPostDescription(id)`, điền ô, `formApi.set`, không tự lưu (môi giới bấm "Lưu thay đổi").
  Nút disabled trong lúc chờ; lỗi → toast `error_vi`, 401 → màn hết phiên.

## 5. Điền bù `scripts/rawdesc_backfill.py`
`main(argv) -> int`. Tham số `--db PATH` (mặc định config.DB_PATH), `--dry-run`. Cờ `DESC_AI` tắt → in lý do,
trả 2, không sao lưu, không gọi AI. Chạy thật: sao lưu trước bằng `sqlite3.Connection.backup` ra
`<db>.bak-rawdesc-<YYYYmmdd-HHMMSS>` cùng thư mục, mở lại bản sao kiểm số dòng tg_listings bằng bản gốc
(khác → dừng, trả 3), rồi `rawdesc.backfill(path=...)`. In: đủ điều kiện / đã ghi / lỗi / bỏ qua + tổng
cost_usd. Chạy lại lần hai: không gọi AI cho căn đã ghi. Không bao giờ in khoá API hay nội dung tin.
Thứ tự vận hành: chỉ chạy trên DB thật SAU khi cổng holdout đạt và Khanh bật cờ; chạy `--dry-run` trước.

## 6. Prompt nháp (`data/desc_ai_prompt.txt`)
```
You write the short Vietnamese "Mô tả" box of a rental listing in Da Nang.
Input JSON: "source" = the broker's original post (contacts removed), "known" = fields the app already
shows on its own lines (price, type, bedrooms, bathrooms, area, street/ward/district/building, furniture,
move-in date, deposit, lease, pets, foreigners, utilities, highlights, amenities).
Write 1 to 3 short sentences IN VIETNAMESE about what is special in "source" and NOT already in "known":
view, light, quietness, balcony/garden/rooftop, bathtub, kitchen, layout, building services, what is
nearby, who it suits, house rules that are not in "known".
Never: repeat price, address, number of rooms or any "known" value; write a person's name, nickname,
company or page name; a phone, Zalo, WhatsApp, Telegram, @name, email or link; any invitation to contact,
message, call or book a viewing; invent anything not in "source"; use emoji, hashtags or ALL CAPS.
Keep place names in their usual Vietnamese form. If nothing in "source" goes beyond "known", return [].
Answer ONLY JSON: {"sentences": ["...", "..."]}
```
Không chép câu nào từ measure-50.md hay bộ holdout vào prompt (feedback-ai-gate-holdout-31-10).

## 7. Cổng holdout (vòng chốt, không phải pytest)
1. Bộ giữ riêng: một agent Sonnet CHƯA đọc prompt, measure-50.md, code-spec này, chọn 60 tin từ
   `C:/tmp/rid_testdb/rid_test.db` (chỉ đọc, `mode=ro`), loại 50 id trong measure-50.md; phân tầng ≥15 tin có
   tên người/handle/câu mời, ≥10 tin tiếng Việt, ≥10 tin gần như không có gì ngoài dòng bot. Ghi
   `.coord/rawdesc/holdout-1/items.jsonl` (id, raw_text, parsed). Bộ nào đã nhìn để sửa prompt → bỏ, viết bộ mới.
2. Chạy: script cổng (ngoài sản phẩm) gọi `db.rawdesc.draft_from_source` với API thật, 3 lần, ghi
   outputs + token + cost từng lần. Khoá đọc từ env, không in.
3. Máy chấm mỗi lần: 0 câu lộ liên hệ (regex `filt.phoneleak` + `contact_names(raw)` + danh xưng); 100% câu
   có dấu tiếng Việt; ≤3 câu, ≤400 ký tự; không chứa số giá hay tên đường/phường của `known`.
4. Sonnet chấm mù (không thấy prompt): từ tin gốc liệt kê đặc điểm riêng rồi so với câu AI: không mất đặc
   điểm quan trọng ở ≥ 90% tin, 0 câu bịa (ngưỡng 90% cần Khanh duyệt — Q4).
5. Chi phí: báo token vào/ra trung bình, $ mỗi 1 000 căn; ước tính trước khi đo ~1 500 vào + ~100 ra
   ≈ $0.0002/căn ≈ $0.20/1 000 căn (theo giá hằng trong code, CHƯA đo). Cộng thêm phần dịch bài ngoại ngữ
   khi căn có mô tả (retranslate) — đo chung ở bước này.
6. Đạt cả 3 lần → báo Khanh, Khanh bật `DESC_AI` ở trang admin → chạy điền bù `--dry-run` rồi thật.

## 8. Test cũ sẽ đổi hành vi (brief của coder phải nêu tên, R2)
`tests/test_descbtn.py` (4 test: nút "Lấy từ bài đăng"), `tests/test_descfrompost_r2.py`,
`tests/acceptance/descfrompost/*` (DESCFROMPOST 23/10 — "Dùng làm mô tả căn"; thay bởi quyết định 07/11),
có thể `tests/test_aitrans1_clean.py:52` (chỉ tên tham số, kiểm khi chạy). `tests/test_err1_clean_sites.py:376-384`
dùng phản hồi giả cho pages-more.js nên giữ xanh. `scripts/e2e/scenarios/e.py:351-368` (E8) phải viết lại.
Đề xuất: lượt code đánh dấu các test DESCFROMPOST cũ là "thay bởi RAWDESC" trong báo cáo, xoá có danh sách
sau khi Khanh đồng ý (G12 dọn test cũ).

## 9. Câu cần Khanh quyết thêm
Q1 Gộp 4 bản gọi API (translate, listing_ai, reply_ai, desc_ai) thành một client chung: lượt riêng sau, hay bỏ qua?
Q2 Căn đã có mô tả do AI viết (`source='ai'`), môi giới forward lại tin mới (DUPUPDATE "Cập nhật căn cũ"): AI viết lại hay giữ?
Q3 Điền bù căn cũ: dựng lại bài vi đã lưu (bài đã gửi khách có thể đổi) hay chỉ để nhãn "Thông tin căn đã đổi"?
Q4 Ngưỡng "không mất đặc điểm" của cổng: 90% mỗi lần chạy?
Q5 Trần 300 lượt/ngày toàn hệ thống, không trần riêng từng môi giới cho nút Viết lại — được không?

CHỐT 8/11 (Khanh): Q1 không gộp client AI lượt này (desc_ai.py theo khuôn reply_ai). Q2 căn có mô tả nguồn 'ai' mà môi giới
Cập nhật căn cũ bằng tin mới: AI VIẾT LẠI theo tin mới (`rawdesc.refresh_if_ai`); nguồn 'broker' giữ nguyên.
Q3 điền bù: DỰNG LẠI bài vi đã lưu nếu bài chưa sửa tay (cả door backfill, thay dòng "Door backfill KHÔNG dựng lại bài"); bài đã sửa tay không đụng.
Q4 cổng holdout: ngưỡng 90% không mất đặc điểm mỗi lần chạy. Q5 trần 300 lượt/ngày chung cả hệ thống, không trần từng môi giới.
