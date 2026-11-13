SEEDDB. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestSEED (detached at main 1cf9ce0). Write only the new file scripts/dev/seed_test_db.py and its notes; change no product file.

Goal (owner decision 2/11): a SEPARATE test database filled with real RentInDanang posts, read the way a broker paste is read, under one test broker. Used later to measure concurrency (CONCUR) and to try the bot on a real phone. The live broker_bot.db is never touched.

Command:
  python scripts/dev/seed_test_db.py --out D:/TrueNest/test_dbs/seed_rid.db --limit 300 --seed 20261103 [--yes]
- Refuse when --out names broker_bot.db (any folder) or an existing file unless --force.
- Build the schema the same way start-all does for a fresh DB (find the migrate step it calls; reuse it, do not copy SQL).
- Source: D:/RentInDanang/rental-leads/rental.db, opened read only. See .coord/parsefix/diff_rid.py texts() in D:\TrueNest\TrueNestAssistant for how the 9,960 post texts are read; skip posts that is_rental_relevant / the sale rule would refuse, the same way the bot does. Draw --limit posts with random.Random(seed).
- One test broker: get_or_create_broker with a fixed fake user id (900000001) and name "Môi giới thử RID". Plan premium so the 300-listing cap is not hit at the plan level (listing_cap_refusal stops the 301st; keep --limit <= 300).
- Each post goes through listing_ai.read_listing (the AI reader the bot uses), then into the DB through the same function the bot uses when a paste becomes a listing (find it in feat_intake.py; do not call create_listing with hand-built fields if a shared function exists). No photos. Phone numbers and names in the text are kept as is (internal test DB only).
- Without --yes: print how many posts would be read and the estimated AI cost (0.008 USD per post) and stop. With --yes: run with 4 concurrent AI calls, print every 50 posts, and at the end print: listings created, posts refused and why (counts), AI calls, AI failures (parser fallback), total cost from the "listing_ai call ... cost_usd" figures.
- The API key comes from the ANTHROPIC_API_KEY env the coordinator sets; never print it.

Your sandbox has no network: test with --limit 5 and listing_ai._call_model monkeypatched to None (parser fallback) in a throwaway --out under the tree, and show the summary lines. Do not write pass/fail tests for this script. Report in under 20 lines: the shared functions you reused (file:line), the dry-run output, the stub-run summary.
