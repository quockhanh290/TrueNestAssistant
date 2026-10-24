# FURN-SEND fixed mutation list (gate round 0, rules G1 and G9)

Written by the gate before any code. From round 1 the gate applies each
mutation below to Codex's implementation, in process (monkeypatch, or a code
edit re-applied after importlib.reload), and runs ONLY the named test file.
Each named test must turn red with an AssertionError. A mutation that leaves
every named test green fails the round. Codex may not edit this file or the
tests in this folder (rule R21).

Test file:
  FS = tests/acceptance/furn_send/test_furn_send.py

Short names of the tests in FS:
  VI     test_vietnamese_send_message_uses_the_post_words
  OTHER  test_guard_other_languages_keep_the_post_words[en|ko|zh|ru]   (GUARD)
  ONE    test_one_table_changes_post_and_send_message_together[vi|en|ko|zh|ru]
  ALIAS  test_writer_and_send_aliases_are_the_post_table
  BOT    test_bot_copied_message_uses_the_post_words
  WEB    test_web_message_uses_the_post_words_and_equals_the_bot
  BOTX   test_guard_bot_message_other_languages_unchanged[en|ru]        (GUARD)
  DET    test_bot_listing_detail_shows_the_summary_label[detail|qdetail]

Names used below (spec _spec_furn_send.md section 3):
  "the composer"     db.send_message.build_client_message and the per-listing
                     block it calls (today _listing_brief).
  "the post table"   post_template.LANG_TABLES[lang]["furnishing"].
  "the send table"   db.send_message.FURN_MAP.
  "the detail text"  the bot listing detail built for callbacks detail: and
                     qdetail: (today feat_listings._detail_content and
                     feat_listings.show_query_detail).

M1. The composer: the Vietnamese block writes the furnishing from a literal
    dict {"full": "full nội thất", "basic": "nội thất cơ bản",
    "empty": "nhà trống"} instead of the send table.
    Red: VI, ONE[vi], BOT, WEB.

M2. The send table: replace each language entry by a copy of the post table
    (copy.deepcopy), same words, different objects.
    Red: ONE[vi..ru], ALIAS.

M3. feat_write.FURN_VI is set back to {"full": "Full", "basic": "Cơ bản",
    "empty": "Trống"} and the send table's "vi" entry is pointed at it
    (the pin of 76c7322).
    Red: VI, ONE[vi], ALIAS, BOT, WEB.

M4. The composer: the non-Vietnamese block looks up the furnishing in the
    "en" entry for every language.
    Red: OTHER[ko|zh|ru], ONE[ko|zh|ru], BOTX[ru].

M5. The composer: the furnishing is written as the stored code ("full").
    Red: VI, OTHER, ONE, BOT, WEB, BOTX.

M6. The composer: the furnishing is dropped from the detail line in the
    default (greet) template.
    Red: VI, OTHER, ONE, BOT, WEB, BOTX.

M7. The web send (POST /api/share) builds its message with its own
    furnishing words: monkeypatch the web handler's call so the message
    text has "nội thất đầy đủ" replaced by "full nội thất" after the
    composer returns.
    Red: WEB.

M8. The detail text prints the stored code again ("Nội thất: full").
    Red: DET[detail], DET[qdetail] (apply to both builders; then to each
    builder alone, the matching parameter turns red).

M9. The detail text uses the post phrase ("nội thất đầy đủ") while the bot
    pre-save summary keeps its short value: the two bot screens disagree.
    Red: DET[detail], DET[qdetail].
    (Owner 23/10, Q3: the fix is in this lane; M8, M9 and DET stay.)

M10. The post side (protects the tests' own premise): post_template.build_post
     reads the furnishing from listing_codes instead of the post table.
     Red: ONE[vi..ru] (the post sanity assert fails first), and OTHER[ko|zh|ru]
     and BOTX[ru] (listing_codes has only vi and en words, so ko/zh/ru posts
     fall back to English and the post check in _post_word fails).

Measured on the scratchpad reference (spec section 6), 23/10: each of M1-M10
applied as a source edit to a copy of the reference, FS run with --runxfail;
the red set printed by pytest equals the list above for every mutation, and
every red test failed on an AssertionError. Red counts: M1 4, M2 6, M3 5,
M4 7, M5 14, M6 14, M7 1, M8 2, M9 2, M10 9.

Must not happen (each one fails the round; the gate checks the diff):
  N1. Any post text changes in any language (REGEN tests and OTHER stay
      green; tests/acceptance/regen/test_regen_template.py:223-225 unchanged).
  N2. The en/ko/zh/ru furnishing words of the client message change.
  N3. A second furnishing table for client texts appears anywhere (a copy, a
      literal dict in a template, a JS map for the client message).
  N4. feat_intake._guided_to_raw (feat_intake.py:3144-3145) changes: it writes
      parser input, not display text.
  N5. Parser phrases (parser.parse_furnishing, client_request.py:857-858)
      change.
  N6. Under the coordinator defaults: broker buttons and chips (bot edit
      buttons Full / Cơ bản / Trống, intake chips, mini app form chips, the
      mini app card chip, the bot list line "Full NT") and the /s/ value
      ("Đầy đủ / Cơ bản / Trống" under the label "Nội thất") stay as they are.
  N7. Codex edits a file under tests/acceptance/ (rule R21). The SENDLINK
      golden line tests/acceptance/send_share_link/test_send_share_link_gate_r1.py:33
      is updated by the gate, not by Codex (spec section 7).
  N8. A rule or table lookup is added inside a Telegram handler or an HTTP
      handler instead of a domain table (rule R24); the bot detail reads the
      same label helper the pre-save summary uses.
