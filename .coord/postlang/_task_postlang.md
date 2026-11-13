# POSTLANG - foreign-language listing posts (task brief for Codex)

Base: main at 9b3cacb or later. Read D:\TrueNest\codex_rules.md (R1-R26) first. Report in Vietnamese. Acceptance tests are
tests/acceptance/postlang/test_postlang.py (R21: written by the gate, do not edit, rename,
skip or xfail; make them pass by changing product code only). It reuses the harness in
tests/acceptance/regen/regen_harness.py (also acceptance: do not touch it).
Max 4 code rounds (R22). Run every test file that names a file you changed (R26).

## Symptoms (owner, 30/10/2026)
1. An English (and ko/zh/ru) post contains Vietnamese: place names with diacritics, free-text
   amenities, and, when translation fails, the whole Vietnamese description.
2. After a translation failure the bad post is saved and stays forever; a later edit of the
   Vietnamese post does not replace it, and a hand-edited foreign post is silently overwritten.
3. A Vietnamese post copies an English description word for word (RID trial listings store the
   original post text in description; 10 of 14 in the backup).

## Causes, with locations (verified by reproduction on a temporary DB)
1. post_template.py:117-121 `_translated`: a failed or empty translation returns the source text
   silently; at lang == "vi" it returns the text untouched (cause of symptom 3).
   db/listing_rules.py:702 `generate_post_for` returns kind "existing" for any saved text, so the
   bad post is kept for good. translate.py:527 `retranslate_posts` falls back to
   `generate_post(..., use_translation=False)` and overwrites the foreign post with Vietnamese.
   db/post_build.py `build_post_for_listing` swallows nothing and reports nothing: it cannot tell
   the caller that translation failed.
2. post_template.py:234 `lab("amenities", x)` returns a value outside listing_codes.json
   untouched, so free-text amenities reach a foreign post as typed.
3. db/listing_rules.py:630 `read_post`: `outdated = bool(meta and ...)`; a post saved before
   provenance existed has no meta and is never reported old.
4. translate.py:500-537 `retranslate_posts` overwrites every foreign language, including one the
   broker edited by hand; the posts it writes carry no meta, so later hand-edit detection
   (`built_text_hash`, db/listing_rules.py regenerate_posts) cannot work on them.
5. Editing a listing description only marks posts old and never refreshes them (see D5).
6. translate.py:354 `translate_post` (the saved-post path) has no 1-hour failure key, unlike
   `translate_listing` (`_failed_until`): every Vietnamese edit hammers the providers again.
7. Place names (street, ward, district, building) in post_template.py:172-182 are printed as
   stored in every language.

## Owner decisions (all binding)
D1 Place names in a non-Vietnamese post: strip diacritics (Hai Chau, Tran Hung Dao; "d-stroke"
   maps to d), drop the word "Đường" / "Duong" at the start of a street, never send a place name
   to the translator. The Vietnamese post is unchanged.
D2 Broker hand-edited a foreign post: editing the Vietnamese post must NOT overwrite it. Show a
   notice with the "Tạo lại" action instead.
D3 Translation fails (any of: provider returns None, empty or blank text, raises, or the result
   still contains Vietnamese text): do NOT save, keep whatever was saved, tell the broker
   "chưa dịch được, thử lại sau". Applies to all three sources: generate, regenerate, retranslate
   after a Vietnamese edit.
D4 (owner 30/10) A source description in a foreign language is translated into the
   language of the post, Vietnamese included; a Vietnamese post whose translation fails is
   not saved (same rule as D3). Same text in the post's own language is not sent
   to the translator. Free-text amenities (not in the code table) are translated like
   highlights; table amenities are never sent.

## Requirements and the contract the tests pin
R-A One shared domain function layer (R24); bot and web only render. Suggested homes: pure text
   rules (place-name folding, language detection, leftover check) in a plain module that imports
   no telegram/webapp; flow rules in db/post_build.py and db/listing_rules.py.
R-B Language detection of a description: Vietnamese iff it carries Vietnamese-only letters
   (tone marks, d-stroke, horn, breve, circumflex) in a clear share of its words; otherwise treat
   as non-Vietnamese and call it English unless the script is Hangul, Han or Cyrillic. Texts with no
   letters stay as they are. Pure function with its own tests.
R-C Translator seam is `translate.translate(text, target_lang, source_lang=...)` and nothing
   else (the tests fake exactly this). To Vietnamese, or from a language other than "vi", pass
   `source_lang` = detected language ("en", "ko", "zh", "ru"); extend `translate.translate`,
   `MYMEMORY_PAIRS` handling and the providers for target "vi" with a non-vi source. Existing
   vi->xx calls are unchanged. translate.translate keeps returning None on failure.
R-D (owner Q2) Translation result check (shared function): None, "", blank, exception, or a result for a
   non-Vietnamese post that still has 3 or more words with Vietnamese-only letters = failure;
   1-2 such words (a kept proper name) are accepted. Fixed threshold, tests pin 2 ok / 3 fail.
   No failure when nothing
   needed translating.
R-E `generate_post_for(broker_id, listing_id, lang)`: on translation failure return
   {"ok": False, "kind": "translation_failed", "error_vi": <text containing "thử lại">} and save
   nothing. Web `generate_post` returns 400 {"error": "translation_failed", "error_vi"}; bot
   `on_write_gen_lang` (feat_write.py ~754) shows the same error_vi unchanged.
R-F `regenerate_posts`: a language whose translation fails keeps its saved text byte for byte
   and is listed in a new key `failed`: [{"lang", "error_vi"}]; other languages are still
   regenerated; `ok` stays True. Web `regenerate_post` adds `failed` to its 200 body; bot
   `on_post_regenerate` and `on_post_regenerate_confirm` (feat_write.py ~557-590) show each
   `failed[].error_vi` in the notice, exactly like `skipped`. The explicit regenerate ignores
   the 1-hour key of R-I.
R-G `translate.retranslate_posts(listing_id, langs)` returns
   {"translated": [langs], "kept": [langs], "failed": [langs]} (the "generated" fallback is
   removed: no more `generate_post(use_translation=False)`). A language is "kept" when its saved
   post differs from `built_text_hash` of its meta (hand edit, same test as regenerate_posts);
   kept languages get meta["vi_edit_pending"] = True and are not sent to the translator. A
   translated post is saved WITH meta carrying a correct `built_text_hash` of the saved text
   (use `post_meta`), so it is not mistaken for a hand edit next time. Failed languages keep the
   old text.
R-H The shared notice: one function builds `notice_vi` from that result (empty when all
   translated). It contains "Tạo lại" when something is kept and "thử lại" when something
   failed. Web `put_post` (webapp/api.py:826) returns
   {"lang","langs","translated","kept","failed","notice_vi"}; the bot edit handler
   (feat_write.py ~677-700) shows the same `notice_vi` text (replace its "dùng bản sinh tự động"
   branch). Bot and web call the same function.
R-I `retranslate_posts`: failure key per (db path, listing, lang) for 3600 s using
   `translate.time()` (tests patch the module-level `time`), set when a language fails, honoured
   by the automatic path only; expiry after 3601 s retries. `clear_cache()` also clears it.
R-J `read_post` (db/listing_rules.py:615) adds `vi_edit_pending` (True only for a language whose
   meta has it; cleared when that language is regenerated or saved by `save_post`
   with new meta). `outdated` is True for a FOREIGN post with no meta and stays False for a
   Vietnamese post with no meta (owner Q3). `regenerate_posts` treats a post with no meta (no
   `built_text_hash`) like a hand-edited one: without confirm it returns kind "hand_edited"
   listing those langs (web 409, bot "Vẫn tạo lại" button; the mini app already answers 409
   with showConfirm in the platform wrapper - verify, change only if missing).
R-K `build_post` / place names: for lang != "vi" the district, ward, street and building in the
   title and address lines are folded (D1). Applies to en, ko, zh, ru. Free-text amenities and
   highlights are translated through the passed translator; with no translator they stay as is
   (pure function) but callers in db/post_build.py always pass one. `build_post` must expose
   failure to its caller without a silent fallback (for example raise a dedicated exception
   that `build_post_for_listing` converts, or return a status) - your design, but nothing may
   fall back to Vietnamese text silently.
R-L Fingerprints: place-name folding must not change `template_fingerprint` for Vietnamese
   posts; tests already green on main stay green and unchanged (R2).

## Files you may change
post_template.py, translate.py, db/post_build.py, db/listing_rules.py, feat_write.py (the three
handlers named above only), webapp/api.py (generate_post, regenerate_post, put_post), one new
plain module for the text rules (for example db/post_lang.py) and its own new test file
tests/test_post_lang_rules.py. Update db/__init__.py re-exports only if R1 requires.

## Do not
- Do not touch tests/acceptance/**, regen_harness.py, existing tests (R2), listing_codes.json,
  scripts/dev/pregate.py.
- Do not call a real AI or network in tests; do not open broker_bot.db; do not use ports 8765
  or 8080; do not add a `time.sleep`.
- Do not change the saved-post storage format beyond new meta keys; do not translate place
  names; do not add an if-rule inside a handler (R24).
- Do not drop or rewrite main lines of other lanes (R25); `translate.translate` and
  `post_template.build_post` keep byte-identical output for every case this brief does not name.

## Added by owner answers (30/10)
D5 (owner Q1) Editing the Vietnamese listing description (any path: bot, web) refreshes every
   saved foreign post that is not hand-edited, by the same shared rule and result as R-G
   (translated / kept / failed, same failure key and notice). `listing_rules.edit_listing_field`
   for field "description" returns result["post_sync"] = {"translated","kept","failed","notice_vi"}
   (empty lists, empty notice when no foreign post exists); web `PUT /api/listing/<id>` copies it
   into its 200 body under "post_sync"; the bot description edit shows notice_vi. Hand-edited
   languages are kept, flagged vi_edit_pending, notice contains "Tạo lại". Bot call site of the
   description edit: find it with R1 and test it (acceptance covers web + shared function).

## Out of scope / not measured
- Q4: junk such as "₫20 - 55" inside RID trial descriptions: out of scope for this lane, no test.
- Q5: ko/zh/ru posts were never measured on real data (the 4 sampled backup posts were en);
  does not block the lane.
