MORNINGBRIEF. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestMB (detached at main 1cf9ce0).

Two live bugs (owner's bot, 3/11):
1. The morning brief fails at Telegram with "text buttons are not allowed in the inline keyboard". Cause (traced): feat_remind_backlog.py:104 builds a "Hôm nay" button with web_app when old items are folded ("Còn N việc cũ"); db/remind_digests.py:31-35 `_button_spec` keeps only text and callback_data, so the web_app is lost and the button has no action. Fix: carry every action field the repo builds (at least web_app and url) through the button spec and back when the digest is sent, so the button keeps its action. Bot and web: one spec function, no second path.
2. bot.log fills in about 3.5 hours because the per-second renter_send_tick job writes two apscheduler INFO lines a second. Fix: in bot.py logging setup (next to the httpx line, bot.py:78-80) set the logger "apscheduler.executors.default" to WARNING explicitly. Job errors still log (they are ERROR).

Acceptance (do not edit): tests/acceptance/morningbrief/test_morningbrief.py — 5 tests, 3 red today. All must pass.
Before you finish, with PYTHONUTF8=1 from the tree root run:
  python -m pytest tests/acceptance/morningbrief tests -q -p no:cacheprovider -k "remind or digest or backlog or brief or logging"
Report in under 15 lines: files changed and counts.
