# AIMEASURE: AI reader against the rule parser on a blind set (coordinator, 2/11)

Owner decision 2/11: after PARSEFIX round 2, measure whether the AI reads listings better than the rule parser, for
price_vnd and street (fields the AI reads today) and for property_type, bedrooms, available_from (fields only the
parser reads today). Measurement only: no product file changes.

## Script: .coord/aimeasure/ai_holdout.py

Usage:
  python ai_holdout.py --tree <repo tree> --set <dir with to_label.jsonl> --mode product|extended --runs 3 --out <dir>

- Loads `listing_ai` and `db.vntime` from `--tree` (sys.path insert, BOT_DB_PATH to a temp file under C:/tmp,
  WEBAPP_DEV=0). Pins vntime.today to 2026-11-01 (monkeypatch the module attribute, as tests do).
- Reads `<set>/to_label.jsonl` rows {n, id, text}. Never prints a text, an id or a single row's values.
- mode product: for each row and run, `listing_ai.read_listing(text, 0)["fields"]` with LISTING_AI=1 and the key
  already in the environment. Clear `listing_ai._CACHE` before each run so every run calls the model. Also one run
  with LISTING_AI=0 (the parser alone).
- mode extended: call the model directly with the product system prompt (`listing_ai._prompt()`) plus the text of
  `.coord/aimeasure/extended_addendum.txt` appended, same model, max_tokens and user content as
  `listing_ai._call_model`. Copy the request code; do not import private network helpers that log. Take
  property_type, bedrooms, available_from from the JSON reply (available_from as YYYY-MM-DD or null).
- Writes `<out>/<mode>_run<k>.jsonl`: {n, fields...} for the five fields, plus `<out>/<mode>_usage.json` with total
  input tokens, output tokens, calls, failures (None replies), seconds.
- Before any call: count rows, print estimated calls = rows x runs, and stop unless `--yes` is given.
- Stop at the first HTTP 400/401/402/403 or credit error and print the status only (never the key, never headers).
- Concurrency: at most 4 calls at a time, retry 429/5xx twice (2 s, 5 s).

## Script: .coord/aimeasure/score.py

  python score.py --set <dir> --runs-dir <dir> --labels <set>/labels.jsonl

Reuses `right()` and `want_date()` from .coord/parsefix/score_holdout.py (import by path; do not copy). Prints, per
field and per source (parser, product run 1..3, extended run 1..3): right / total, and the run-to-run agreement of the
AI (rows where all 3 runs give the same value). Totals only, never a row.

## Rules
- Codex must NOT open .coord/parsefix/holdout*/ or rental.db, must NOT run ai_holdout.py with a real key or without
  LISTING_AI=0 / a stub. Test both scripts on a synthetic set of 5 hand-written posts in .coord/aimeasure/fake_set/
  with a stub model (monkeypatch `urllib.request.urlopen` or an injected function), never the network.
- Python standard library only. Files you may create: everything under .coord/aimeasure/ except extended_addendum.txt
  and spec.md. Nothing else.
