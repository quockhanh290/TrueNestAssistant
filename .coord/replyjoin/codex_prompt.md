REPLYJOIN. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestRJ (detached at main 88fd56c).

Owner decision (3/11): when a broker swipe-REPLIES (reply_to_message) to the bot's intake SUMMARY CARD of a listing ("Em tóm tắt lại tin này nhé", built by utils._confirm_summary, sent from feat_intake.py ~1519-1555 and the other call sites ~1680, 1707, 2492, 2637, 2681, 2751) with a text, that text SUPPLEMENTS that card's listing:
- Read the text with the same reader the intake already uses (listing_ai.read_listing, parser fallback).
- Fill the listing's missing fields.
- Never blank a field that already has a value.
- Show the updated card.
It is NOT a new post: no "Em nhận bài mới rồi… gửi ảnh trong 5s", no new text-only draft, and no "quá ngắn" refusal for a short supplement such as "Giá 5,9tr".

Today: while ctx.user_data["confirming"] is alive, any text is already applied to that listing ("Em cập nhật rồi nhé"). The bug shows when that RAM state is gone (restart, or the broker did something else in between). bot.on_text (bot.py ~644) never reads reply_to_message on the intake path, and the card's message_id is thrown away (feat_intake.py ~1555).

Fix:
1. When a summary card is sent, store (broker_id, chat_id, message_id) -> listing_id in the DB. Use a small table like album_listing_links (db/album_links.py, created in db/core.py) with a TTL you choose and state in the report, e.g. 7 days.
2. In on_text, before the normal intake routing: if the message replies to a stored card of THIS broker, apply the text as a supplement to that listing through the existing update path, then show the card. Another broker's card, or an unknown message_id, keeps today's path.
3. A reply to any other bot message, and a text that replies to nothing, keep today's behaviour.
4. Bot and web: the web has no reply; there is no web path. The fields must still be written through the same shared function the web edit uses, if one exists (check db/ write_core or listing update helpers), so bot = web.

Acceptance (do not edit): tests/acceptance/replyjoin/test_replyjoin.py. 9 tests with a real clock, about 4 minutes. 5 are red now: test_1, test_2, test_2b, test_6 and one more; 4 are green.
Also set scripts/e2e/runner.py SCENARIO_COUNTS "Q" from 38 to 39, so sim scenario Q39 (REAL-C, already written in scripts/e2e/scenarios/q.py) runs. Do not edit Q39. It must then print "Q39  ĐẠT".
Must stay green: tests/acceptance/fwdsplit, fwdalbum, intake2gap, msgshape, fwdfix; tests/test_flows.py; sim Q36-Q38, Q20, Q21.
Before you finish, PYTHONUTF8=1 from the tree root, without setting BOT_DB_PATH:
  python -m pytest tests/acceptance/replyjoin tests/acceptance/fwdsplit tests/acceptance/fwdalbum tests/acceptance/msgshape tests/test_flows.py -q -p no:cacheprovider
  python -m scripts.e2e.runner --scenario Q39   (and Q38, Q36)
  python -m pytest tests -q -p no:cacheprovider -k "confirm or summary or reply or intake or paste"
Report in under 15 lines: files changed, table and TTL, counts, and what the broker sees after replying to a card.
