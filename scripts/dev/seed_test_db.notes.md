# SEEDDB notes

- Owner decision 2/11: this tool creates a separate internal test database from real RID text; it never targets `broker_bot.db`.
- The source is `D:/RentInDanang/rental-leads/rental.db`, opened with SQLite `mode=ro`; `--limit` is a seeded sample from its ordered `listings` rows.
- `parser.intake_verdict` applies the bot's sale, renter-request, spam, and rental-relevance decision before any paid AI call.
- `db.migrate.main` is the same migration entry point invoked by `start-all.ps1` for a fresh database.
- The fake broker is Telegram user `900000001`, display name `Môi giới thử RID`, with non-expiring Premium.
- `write_core.submit_listing` is the shared write workflow called by `feat_intake.py`; with no photos, its normal missing-field rules may keep rows in `pending_info`.
- Exactly four worker threads call `listing_ai.read_listing`; SQLite writes remain serial.
- The final cost is summed only from `listing_ai call ... cost_usd=...` log records. The API key is read by `listing_ai` from the environment and is never printed.
