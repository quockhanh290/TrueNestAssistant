INTAKE2GAP. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestIG (detached at main 1cf9ce0).

Bug: a late photo of an album whose paste already became listing X is matched to X only through the in-memory dict `_media_groups` (feat_intake.py:72-146: `_retarget_materialized_album`, called near :217, :240, :2077; `_append_to_album_target`). After a bot restart the dict is empty and the late photo becomes a new kept post with no text.

Fix (smallest):
1. When an album's draft becomes a listing (the places that call `_retarget_materialized_album`), store (broker uid, media_group_id, listing_id, time) in the DB. Add the table through the normal migration path the repo uses (find how cec17f3 / earlier rounds add tables; start-all runs migrate). Keep rows small; old rows may be ignored after 24 hours.
2. When a photo arrives with a media_group_id that `_media_groups` does not know, look the (uid, media_group_id) up in that table. Found and the listing still exists and belongs to that broker: rebuild the entry with target_kind "listing" and let the existing `_append_to_album_target` add the photo (same caps and replies as today). Found but the listing is gone: do not create a draft, hold or kept post; reply one short sentence that the photo was not saved because the listing no longer exists (vi + every language the other intake replies support, through the existing text table). Not found: today's path, unchanged.
3. Lookup is keyed by the broker uid too: another broker sending the same media_group_id never joins X.
Bot and web: the web has no albums; do not add a web path.

Acceptance (do not edit): tests/acceptance/intake2gap/test_intake2gap.py — 4 tests, 2 red today. All must pass.
Before you finish run with PYTHONUTF8=1 from the tree root:
  python -m pytest tests/acceptance/intake2gap tests/acceptance/intake2* tests/acceptance/fwdfix* tests -q -p no:cacheprovider -k "intake or album or photo or media or fwd"
(fwdfix tests that need .coord/fwdfix/sim/corpus.json may error for a missing file: report them, do not fix.) Report in under 20 lines: files changed, the table, counts.
