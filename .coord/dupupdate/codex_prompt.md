DUPUPDATE (bot side). Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestDUP. It was cut from main 0750939, and main has moved on. Before you code, `git fetch` and reset the tree to current main (ee28d67 or later; LATEPHOTO-2 may be in too). Keep the untracked tests/acceptance/dupupdate/ folder.

Spec: D:\TrueNest\TrueNestAssistant\.coord\dupupdate\spec.md. Read all of it, especially section 9: it holds the owner decisions of 5/11 and it overrides anything earlier in the spec.

The owner decisions, short:
- Q1: with no tap, the post is held and the bot reminds once after 10 minutes. It is never auto-created. Use loop.call_later(600).
- Q2: the mini-app screen is a separate round. This round adds the shared function, and the web returns 409 for a rented home instead of creating a second one.
- Q3: imgdup:merge becomes imgdup:update ("Cập nhật căn cũ").
- Q4: a draft or pending_info home counts as an old home.
- Q5: the held duplicate question lives in the DB and survives a restart.
- Q6: a photo or same-text match goes straight to that home; a fields-only match offers up to 3 homes, one button each.

What to build:
- db.find_duplicate_listing (spec section 1).
- db.update_listing_from_duplicate (section 2): one shared function, bot calls it with source="bot".
- Keyboard: "👀 Xem tin cũ", "✅ Vẫn tạo tin mới", "🔄 Cập nhật căn cũ". An old dup:skip callback is handled as dup:update.
- Held duplicate in the DB plus the single reminder (section 3).
- Web 409 for a rented home (section 4, w1 only).
- The old tests listed in section 6 change only skip→update and 60 s→held. Never delete a case. List every expectation you changed in the report.

Acceptance (do not edit): tests/acceptance/dupupdate/test_dupupdate.py. 20 tests: the 3 test_control_* are green and must stay green; the other 17 are red on main and must turn green. test_dupupdate_web.py stays skipped (DUPUPDATE_WEB=1 is the next round).
Must stay green, apart from the section 6 changes: tests/acceptance/intake2, intake3, fwdfix (fwdfix_r5:225 is red on main, ignore it), latephoto, paste_no_photo, pronoun; tests/test_flows.py; tests/test_listing_create_parity.py.
Before you finish, PYTHONUTF8=1 from the tree root. Your sandbox cannot write C:\tmp, so run outside it or note which reds are C:\tmp only:
  LISTING_AI=0 python -m pytest tests/acceptance/dupupdate -q -p no:cacheprovider
  python -m pytest tests/acceptance/intake2 tests/acceptance/intake3 tests/acceptance/fwdfix tests/acceptance/latephoto tests/acceptance/paste_no_photo tests/acceptance/pronoun tests/test_flows.py tests/test_listing_create_parity.py -q -p no:cacheprovider
Report in under 20 lines: files changed, the new table, the counts, every old-test expectation changed and why, and what the broker sees when forwarding a rented home again.
