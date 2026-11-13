# GROUPD round 0 spec (gate, 25/10/2026, main 57668a7)

Report in Vietnamese only. Read D:\TrueNest\codex_rules.md (R1-R26) before coding.
Items: C6, S1, S5, R9 of docs/reviews/e2e-gaps-ranked-2026-10-25.md (rows 11 and 12),
plan rows in docs/reviews/e2e-sim-plan-2026-10-25.md (C6 :135, S1 :145, S5 :149, R9 :170),
check specs D:\TrueNest\TrueNestE2E\docs\e2e-checks\E_S.md (S1 :141, S5 :178) and R_V.md
(R9 :210), sim script TrueNestE2E\scripts\e2e\scenarios\c.py:223 (C6 reads the key
"language" of the client row). Review gate for S1: docs/reviews/bot-ux-review-2026-10-24.md
:285-297. Owner order 25/10: D runs after A, B, C. Acceptance tests:
tests/acceptance/groupd/ (written by the gate, rule R21).

Owner decisions that apply (rule R10):
- Language 19/10: the /s/ link carries the language chosen at send time (same as the
  message); the page has a switch to the other four languages. vi + en for every plan,
  ko/zh/ru posts gated by fb_multilang (posts only; client messages are not gated today,
  db/send_message.py:7 LANGS, no gate in db/send_rules.py, kept).
- Language 21/10 and 22/10: the page never waits for a translation; it reads the stored
  one, else Vietnamese description plus the label; translation runs in the background.
- Bot UX review 24/10 (4.3): "Ngôn ngữ mặc định theo khách, không hỏi lại mỗi lần"; gate
  "<= 3 chạm từ thẻ khách tới tin soạn sẵn" for one listing and a client with a language.
- Bot = mini app 18/10: rules in shared functions, a parity test per lane.
- Voice 21/10 / PRONOUN 23/10: broker-facing sentences take db.brokers.broker_pronoun
  through {Pn}/{pn}; the /s/ page speaks to the tenant. CLIENTGENDER 25/10 Q2: the
  Vietnamese /s/ sentences address the tenant by db.send_message.client_pronoun(client)
  (after CLIENTGENDER merges). English, Korean, Chinese, Russian pages have no address word.

## 0. Split (recommendation)

17 product files in total (section 6) > 12, so two lanes. They share only webapp/server.py
(different routes) and can run in either order:

- LANG-1 "ngôn ngữ của khách" (C6, S1, bot and mini app half of S5): 12 files, includes the
  mini app review page and client page, so the CLAUDE.md UI gate applies (390px shots).
  Tests: test_gd_c6_client_language.py, test_gd_s1_bot_send.py, test_gd_s5_web_send.py.
- LANG-2 "trang /s/ theo ngôn ngữ" (R9, page half of S5): 6 files, server-rendered public
  page only (no mini app file). Tests: test_gd_r9_share_page.py.

## 1. Measurements on main (rule: measure before saying)

Probe on main 57668a7 through the real paths (bot.on_callback / on_text, webapp/server.py on
127.0.0.1 with WEBAPP_URL https://sim.example.test, fresh temp DB):

- C6: the clients table has no language column (db/core.py:95-122; _migrate_clients
  db/core.py:426). Bot paste "English client, 2br near beach, budget 600 usd" (Thêm khách ->
  paste -> clients:pasteok, feat_clients.py:836-840 create_client) saves bedrooms 2,
  budget_max 15,600,000, accepted_areas Sơn Trà + Ngũ Hành Sơn, requirements_raw = the whole
  text; nothing records English. POST /api/clients/parse returns fields name, phone,
  requirements, area_outside, requirements_raw (the whole text), urgency; no language
  (db/client_rules.py:300 read_client_requirements). POST /api/clients with a "language"
  key answers 400 bad_field unknown_field (webapp/api_clients_deals.py:244 allowed set).
  The bot card (feat_clients.py:1123 _client_detail_text) and the mini app client page
  (pages-lists.js:82) show no language. The reading part of C6 already passes.
- S1: client card -> "📤 Gửi tin cho khách 💎" (send2client:start, feat_clients.py:1162) ->
  tick (send2client:toggle) -> "✅ Xong, tạo tin nhắn" (send2client:done) shows "Chọn ngôn
  ngữ tin nhắn gửi cho <b>..</b> (1 căn):" with 5 buttons (feat_sendclient.py:331-362); the
  message comes on the 4th tap (send2client:lang:<code>, feat_sendclient.py:365-416). "🌐
  Đổi ngôn ngữ" is wired to send2client:done (feat_sendclient.py:414, :486, :522). Nothing
  is remembered. The sim counted "✅ Đã gửi cho khách" as tap 5; the review gate stops at the
  composed message, so the target is 3 taps (start, tick, Xong).
- S5 (bot, server, mini app): POST /api/send/preview and POST /api/share default to "vi"
  when the body has no lang (webapp/server.py:352 and :366, webapp/api.py:879 and :889,
  db/send_rules.py:117 prepare_send and :160 preview_send); the preview answer has no lang
  key (webapp/api.py:886). The mini app review page starts with lang = 'vi'
  (pages-more.js:119) and paints five plain buttons with no pressed state (:128).
- R9 (page half of S5): POST /api/share {"lang":"en"} stores share_pages.lang = "en"
  (db/send_rules.py:146-149, db/share.py:129 set_share_page_lang), then GET /s/<token> answers
  <html lang="vi"> (webapp/share.py:961 _page), localizes the listing with a fixed "vi"
  (webapp/share.py:916), and holds "Đặt lịch xem", "Báo tin sai", "Gửi yêu cầu", "Gọi ngay",
  "Còn trống"; no switch ("Tiếng Việt" and "English" absent); ?lang=vi gives the same page.
  Vietnamese text in webapp/share.py: 127 Python lines outside CSS/JS (labels, facts values,
  headings, booking replies :136-146 and :977-1051, report replies :1053-1079) and 11 lines in
  PAGE_JS (:788-867). translate.listing_for_public_render (translate.py:478) already returns
  a stored translation for any lang (fallback: Vietnamese description +
  db/translations.py:8 FALLBACK_LABEL, a Vietnamese label). The broker notice of a booking is
  Vietnamese (kept).

## 2. LANG-1: the client's language (C6, S1, S5 bot and mini app)

2.1 Storage. New column clients.language TEXT, NULL = not known; values exactly
db.send_message.LANGS ("vi", "en", "ko", "zh", "ru"). Add it to CREATE TABLE clients
(db/core.py:95) and to the ALTER loop of _migrate_clients (db/core.py:426; CLIENTGENDER adds
gender in the same loop: add a line, do not rewrite the loop). Old rows stay NULL. db.clients
get/list return it; create_client and update_client take language=None and check it with
db.validate.choice (db/validate.py:171), FieldError("language", ...) on anything else.

2.2 One reader. New db.client_rules.read_client_language(text) -> code or None, called by
read_client_requirements (db/client_rules.py:300), which returns key "language" (None when
not sure). Rule, in this order:
  a. Hangul letters -> "ko"; Cyrillic -> "ru"; CJK ideographs -> "zh";
  b. any Vietnamese-only letter (ă â đ ê ô ơ ư or a tone mark on a vowel) -> "vi";
  c. at least two distinct English words from one fixed list in the module (for example:
     looking, need, budget, near, bedroom, bedrooms, br, apartment, house, month, per, usd,
     rent, move, from, with, the, for, and, hi, hello, please, beach) -> "en";
  d. else, a Vietnamese word written without accents from one fixed list (can, thue, tim,
     phong, pn, tr, trieu, gan, bien, khach) -> "vi"; otherwise None.
  A Vietnamese note about a foreign client ("Khách Tây cần 2br gần biển 600 usd") reads "vi"
  (rule b); the broker changes it at send (2.4). Measure the rule in round 1 on the RID leads
  (G4, read-only): count en / vi / ko / zh / ru / None, 12 hand-checked samples.

2.3 Where it is written.
  - Bot paste (feat_clients.py:836-840): pass parsed["language"] to create_client.
  - Web: POST /api/clients/parse returns fields.language (same reader). POST /api/clients
    accepts "language" (choice check, 400 with the existing bad_field reason in Vietnamese
    and a sentence that names "ngôn ngữ", through broker_pronoun); when the body has no
    "language", the server reads it from requirements_raw with read_client_language (a
    shared domain call, so the mini app paste box, which fills requirements_raw with the
    pasted text, pages-forms.js:103, needs no change). GET /api/client/<id> returns language.
  - Send: db.send_rules.prepare_send stores the language used for a send on the client when
    client_id is given (the bot compose and POST /api/share both call it). preview_send never
    writes. Requirement edits do not change the language.

2.4 Bot send (feat_sendclient.py).
  - s2c_done: if the client has a language, compose at once in that language (the same
    path as s2c_lang: prepare_send, message, buttons), no picker; 3 taps from the card.
    If the language is NULL, show the picker as today (owner Q1, proposed A).
  - "🌐 Đổi ngôn ngữ" (:414, :486, :522) opens the picker through a callback that always
    shows it (proposal: send2client:lang:pick, read in s2c_lang, so bot.py is unchanged);
    the old send2client:lang:<code> buttons keep working.
  - The composed footer keeps "(🇬🇧 English)".
  The language choice, the default and the write live in db/send_rules.py (one function,
  for example send_language(client) -> client language or None, used by bot and web, R24).

2.5 Web send.
  - POST /api/send/preview and POST /api/share: a missing lang means "the client's
    language, else vi" (server.py:352, :366 stop forcing "vi"; api.py:879, :889 default None;
    send_rules decides). The preview answer adds "lang" (the language it used).
  - Mini app /send/review (pages-more.js:116-139): start with the server's lang (first
    preview without lang, then use r.lang), mark the active chip aria-pressed="true" (others
    "false"), send the active lang with POST /api/share. Labels may stay codes or become
    native names; no new colour, tokens only (CLAUDE.md A1).
  - Mini app client page (pages-lists.js:82): one line "Ngôn ngữ: English" (native name)
    when known, nothing when NULL. Bot card (feat_clients.py:1123): "🌐 Ngôn ngữ: English"
    when known, no line when NULL.

## 3. LANG-2: the /s/ page in the link language (R9, S5 page)

3.1 Page language rule (domain, db/share.py): page_language(page, requested) -> requested
when it is in LANGS, else page["lang"] when in LANGS, else "vi". GET /s/<token>?lang=<code>
passes the query (server.py:291 route); the stored share_pages.lang never changes on a GET.

3.2 Rendering (webapp/share.py render_share_page :887, _page :960, the card, detail,
compare, contact bar, footer, status pill and fact helpers):
  - <html lang="<page language>">; translate.listing_for_public_render(row, lang) with the
    page language (no wait; background schedule as today).
  - Every fixed text the tenant reads comes from one table of the five languages, keyed by
    a text id, in a new data module webapp/share_text.py (no logic). Vietnamese entries are
    main's strings word for word (and CLIENTGENDER's tenant word where it applies). This
    includes labels, headings, fact values (furnishing, direction, pets, property type,
    dates, months), the status pill, buttons, the booking and report forms, placeholders,
    the footer and the fallback label for a missing translation (label in the page
    language; the description itself stays Vietnamese).
  - PAGE_JS gets its texts from the page (for example one JSON object of the page language
    in a data attribute); the script itself holds no Vietnamese literal.
  - The switch: on every page, one plain link per other language, href
    /s/<token>?lang=<code>, text the native name (Tiếng Việt, English, 한국어, 中文, Русский),
    no link to the current language. A reload keeps the address, so it keeps the choice.
    Proper names stay as written (place names, building, broker name).
  - Error pages (404/410 without a usable page) stay Vietnamese (no page language known);
    a cancelled page may use its stored language (not tested).

3.3 Replies. POST /s/<token>/book and /report accept "lang" in the body; the page script
sends its language. Every error and success reply keeps "error_vi" (Vietnamese, unchanged
for old pages) and adds "message" in the requested language (vi when missing). The script
shows "message". The broker notice of a booking or report stays Vietnamese with the
broker's pronoun.

## 4. Text (Vietnamese product text, broker-facing, through {Pn}/{pn})

- Bot card line: "🌐 Ngôn ngữ: <native name>".
- Mini app client page line: "Ngôn ngữ: <native name>".
- POST /api/clients bad language: "Ngôn ngữ của khách chưa hợp lệ, {pn} chọn lại giúp em nhé."
- Bot picker title unchanged ("Chọn ngôn ngữ tin nhắn gửi cho <b>..</b> (N căn):").
Tenant-facing /s/ texts in en/ko/zh/ru: written by Codex in the table, reviewed by the gate
on a 390px shot per language; no address word, no "bạn".

## 5. Tests (tests/acceptance/groupd/, strict xfail through XF, red on main by AssertionError)

Harness gd_harness.py (copy of groupb/gb_harness.py plus a public https WEBAPP_URL, raw
public GET/POST for /s/, client language helpers, bot paste and send paths, background
translation off). gd_page.js = groupb/gb_page.js plus ctx.query and data-attribute typing.
The node runner cannot render the Thêm khách paste box (insertAdjacentHTML stub), so the
paste box is tested as its HTTP sequence and the mini app screen half on /send/review and
/clients/:id.

| Test file | XF on main | green controls |
|---|---|---|
| test_gd_c6_client_language.py | 22 cases (column, migration, reader x6 + no-accent Vietnamese, bot paste en/vi, web parse, parity x3, web create read/keep/refuse, paste-box sequence, web detail, bot card, mini app client page in node) | 4 (READER-EN reading, bot paste needs, card without line, other broker 403/404) |
| test_gd_s1_bot_send.py | 5 (3 taps en, 3 taps vi, link lang, Đổi ngôn ngữ picker + remember, ask once then remember) | 3 (picker for unknown, old lang button, other broker) |
| test_gd_s5_web_send.py | 5 (preview default, share default, share remembers, bot = web English message, mini app review in node) | 3 (preview never writes, unknown stays vi, mini app unknown vi) |
| test_gd_r9_share_page.py | 11 (en page, en script, stored translation, en compare, switch of 4, switch to vi + reload, link unchanged, unknown ?lang, ko page + label, booking reply en, bad input en) | 4 (lang stored, vi page unchanged, no lang = vi reply, broker notice Vietnamese) |

Total 57: 43 strict xfail, 14 green on main. Existing tests that may change (R26): every
test that taps send2client:done and expects the picker for a client that now has a
language (tests/acceptance/clientgender/cg_harness.py bot_send_message, multi/mt_harness.py,
send_share_link/sl_harness.py and its three test files, tests/test_client_flow_fixes.py,
tests/test_flows.py: they create clients without a language, so the picker still shows;
run them); tests reading the /s/ html (70 test files mention /s/ or render_share_page; at
least descfrompost, multi, regen, send_share_link harnesses and tests/test_miniapp_u1d.py);
the pronoun scanner (tests/acceptance/pronoun, webapp/share.py is in RENTER_FILES): the new
text table must pass it.

## 6. Files, overlap with lanes in flight

| File | Lane | Layer (R24) | Lane in flight that also edits it |
|---|---|---|---|
| db/core.py | LANG-1 | domain | CLIENTGENDER (same _migrate_clients loop) |
| db/clients.py | LANG-1 | domain | CLIENTGENDER |
| db/client_rules.py | LANG-1 | domain | CLIENTGENDER (read_client_requirements gets gender) |
| db/send_rules.py | LANG-1 | domain | none |
| feat_sendclient.py | LANG-1 | bot UI | none |
| feat_clients.py | LANG-1 | bot UI | CLIENTGENDER |
| webapp/api.py | LANG-1 | web handler | XBFIX-1 (other functions) |
| webapp/server.py | LANG-1, LANG-2 | web handler | none named (GROUPB-2 none) |
| webapp/api_clients_deals.py | LANG-1 | web handler | CLIENTGENDER, GROUPB-2 |
| webapp/static/v2/pages-more.js | LANG-1 | front-end | none named |
| webapp/static/v2/pages-lists.js | LANG-1 | front-end | GROUPB-2 (viewings sheet) |
| webapp/static/v2/api2.js | LANG-1 (maybe, doc comment only) | front-end | GROUPB-2 |
| db/share.py | LANG-2 | domain | CLIENTGENDER, GROUPB-1 |
| webapp/share.py | LANG-2 | web handler | CLIENTGENDER (7 tenant sentences) |
| webapp/share_text.py (new) | LANG-2 | data | none |
| translate.py | LANG-2 | domain | none |
| db/translations.py | LANG-2 | domain | none |

LANG-1 needs CLIENTGENDER merged (core, clients, client_rules, feat_clients,
api_clients_deals) and, for webapp/api.py, XBFIX-1. LANG-2 needs CLIENTGENDER merged
(db/share.py, webapp/share.py: the Vietnamese tenant sentences take its word) and GROUPB-1
(db/share.py report buttons). Tests are written for the behaviour after CLIENTGENDER: they
check language, never the Vietnamese address word. Not touched: DECIDE25 files, XBFIX
files other than webapp/api.py, feat_match.py, bot.py (if 2.4 keeps the callback inside
s2c_lang).

## 7. Mutations (G1; in-process monkeypatch, each against the named file only, G7)

See tests/acceptance/groupd/MUTATIONS.md (20 mutations, each with the product function,
the break and the test that must turn red).

## 8. Must not happen

- A language other than the five codes stored; a requirement edit or a preview changing the
  stored language; another broker's send changing my client's language.
- The bot asking for a language when the client has one, or not asking when it has none
  (under Q1 A); "Đổi ngôn ngữ" composing without showing the picker.
- Bot and web giving different messages or different defaults for the same client.
- A GET of /s/ writing share_pages.lang; the page waiting for or calling a translation
  service; a Vietnamese literal left in PAGE_JS on a non-Vietnamese page.
- The tenant page showing the broker's private fields (rule of 19/10 unchanged) or a
  Vietnamese address word on a non-Vietnamese page.
- The broker's booking or report notice switching to the tenant's language.
- Business rules in feat_*.py, webapp handlers or JS (R24): the language reader, the
  default, the write on send and the page language rule live in db/.

## 9. Questions for the owner (open points only)

Q1 (S1) Khách chưa có ngôn ngữ (khách cũ, khách thêm bằng form): lúc gửi thì sao?
A: hỏi một lần như bây giờ, ngôn ngữ chọn được ghi vào khách, lần sau không hỏi (đề xuất) ·
B: mặc định tiếng Việt, không bao giờ hỏi, muốn đổi thì bấm "Đổi ngôn ngữ".
Q2 (C6, S5) Môi giới sửa ngôn ngữ của khách ở đâu?
A: ngôn ngữ chọn khi gửi (kể cả "Đổi ngôn ngữ") thành ngôn ngữ của khách; thẻ khách bot và
trang khách mini app chỉ hiện một dòng, không thêm ô trong form (đề xuất, 12 tệp) ·
B: thêm chip ngôn ngữ vào form Thêm/Sửa khách (bot + mini app), chọn khi gửi không ghi lại
(thêm pages-forms.js và màn sửa của bot, 13-14 tệp, chồng CLIENTGENDER).
Q3 (R9) Chữ cố định của trang /s/ bằng tiếng Hàn, Trung, Nga: ai viết?
A: Codex viết một bảng chữ năm ngôn ngữ, cổng soát trên ảnh 390px, tiếng Anh do cổng đọc
kỹ (đề xuất) · B: chỉ làm tiếng Anh, trang ko/zh/ru hiện tiếng Anh cho tới khi có bản dịch
duyệt tay (test ko đổi theo).

## Owner answers (25/10)

Q1 = A (ask once, store, do not ask again), Q2 = A (the language chosen at send becomes the
client's language; the client card shows one line), Q3 = A (five-language table, gate checks
390px shots). The tests as written (option A) stand.
