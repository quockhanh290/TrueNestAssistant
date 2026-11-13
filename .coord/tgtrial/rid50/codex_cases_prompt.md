TGTRIAL CASES MODE (tree: D:\TrueNest\TrueNestTGT; first run: git fetch is not needed, do: git checkout --detach main and git reset --hard main inside that tree ONLY after checking git status there is clean of real work; if it has uncommitted changes other than scripts/dev/tgtrial files, STOP and report).
Do NOT git commit. Read D:\TrueNest\codex_rules.md first. Report in Vietnamese.

Goal: scripts/dev/tgtrial/run_trial.py can replay the 50 real RID posts in
D:\TrueNest\TrueNestAssistant\.coord\tgtrial\rid50\cases.jsonl into the broker bot through the trial Telegram account,
and measure the readiness bar: every bot reply within 5 s (REPLY_LIMIT_S), the photo acknowledgement within 2 s
(ACK_LIMIT_S), and zero bot messages containing "trục trặc".

Each JSONL row: id, labels, photos (absolute .jpg paths, 0 to 6), send_mode, text. send_mode is one of:
album_with_caption (one album, text as caption), album_then_text, text_then_album, text_only.
Telegram captions are limited to 1024 characters: for album_with_caption with a longer text, do NOT cut the caption
(it changes the case); instead send text_then_album and record "caption_too_long_fallback"
on that case. If photos is empty for a non-text mode, send text only and record "no_photos_fallback".

Add to run_trial.py (or a new module next to it, your choice, keep run_trial.py the entry point):
- --cases PATH, --limit N, --start-at CASE_ID, --run-tag TEXT (written into every JSONL line), --gap SECONDS
  (pause between two cases, default 70, never below 65 because of the bot's collect windows).
- Messages go DIRECTLY to the bot chat as the broker (no source channel, no forwarding).
- After each case wait until the bot is quiet (reuse the existing collect logic), record every bot reply in full with
  its buttons and latency like the existing scenarios do. Do NOT tap any button and do NOT answer questions: the
  trial measures the first reaction only. Then send /huy so a pending question does not leak into the next case,
  and record the reply.
- The MAX_MESSAGES = 200 guard must not stop a 50-case run: in cases mode count only messages we send and cap at
  400; keep FloodWait handling.
- End of run summary (stdout and a summary JSONL line): per case: id, send_mode, fallbacks, number of bot replies,
  max reply latency, photo ack latency (first bot reply after the first photo), any "trục trặc", any reply over limit;
  totals: cases over 5 s, photo acks over 2 s, "trục trặc" count, cases with no bot reply.
- --dry-run --cases prints the plan (id, mode, photo count, text length, fallbacks) without connecting.

Do NOT change bot production code. Do NOT change the existing scenarios 1-7/TEXTFIRST behaviour.
Files you may edit: scripts/dev/tgtrial/run_trial.py, scripts/dev/tgtrial/common.py, a new
scripts/dev/tgtrial/cases_mode.py if you want, and new tests scripts/dev/tgtrial/test_cases_mode.py.

Tests (unittest, no network, fake client): the four send modes produce the right message sequence; the 1024 fallback;
the gap is respected (fake clock); the summary counts over-limit replies and "trục trặc"; dry-run prints 50 lines
for the real cases.jsonl. Run: python -m unittest discover -s scripts/dev/tgtrial -p "test_*.py" -v
plus python scripts/dev/tgtrial/run_trial.py --dry-run --cases D:\TrueNest\TrueNestAssistant\.coord\tgtrial\rid50\cases.jsonl
Report at most 30 lines: files changed, test summary line, the dry-run totals (modes, fallbacks), anything odd.
