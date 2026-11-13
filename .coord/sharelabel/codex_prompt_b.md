You work in D:\TrueNest\TrueNestLBL, a detached tree at dd08164. Do not commit. Rules in D:\TrueNest\codex_rules.md apply.

Bug, verified: the public page /s/ in a non-Vietnamese language prints the Vietnamese availability label. webapp/share.py line 256 sets "available": availability(p, lst.get("status"))["label"], and listing_codes.availability only has Vietnamese labels from data/listing_codes.json. A listing with available_from today or earlier, or with no date on an active listing, shows "Trống ngay" on the English page. A dated one shows "Từ dd/mm". tests/acceptance/groupd/test_gd_r9_share_page.py::test_english_link_opens_an_english_page and ::test_english_compare_page_is_english_too are red from 1/11/2026 because the fixture date reached today.

Fix: the page shows the availability label in the page language, for every state that listing_codes.availability returns, in all five languages, through the existing text table in webapp/share_text.py. Keep listing_codes.availability and its Vietnamese labels unchanged: broker screens and other callers use them. share.py should use the returned state, not compare display text. Read how the page language reaches the code at line 256, including the ?lang= switch and the compare table.

Use these strings exactly:
- state now: en "Available now", ko "즉시 입주 가능", zh "可立即入住", ru "Свободно сейчас"
- state dated, with the date dd/mm or dd/mm/yyyy as today: en "From {date}", ko "{date}부터", zh "{date}起", ru "С {date}"
- state unknown: en "Move-in date to confirm", ko "입주일 확인 필요", zh "入住日期待确认", ru "Дата заселения уточняется"
- Any other state: read data/listing_codes.json and report it. If the table has a label and the page shows it, leave it Vietnamese-free by reusing an existing key of share_text.py if one means the same, and name that key in your report.

Files you may edit: webapp/share.py, webapp/share_text.py. Nothing else. Do not edit any test. Do not touch any file of the broker intake.
Run with PYTHONIOENCODING=utf-8 PYTHONUTF8=1, LISTING_AI=0 and a temp BOT_DB_PATH inside _e2e_run: tests/acceptance/groupd, tests/acceptance/clientgender, tests/acceptance/b12map, and every test file that names webapp/share.py or share_text (R26).
If your usage limit is reached, stop and say so.
Submit in English: lines changed, how the state reaches the text, counts of each run.

This tree already holds your partial work, stopped by a usage limit. Read git diff first and continue.
