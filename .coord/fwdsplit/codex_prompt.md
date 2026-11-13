FWDSPLIT. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestFS (detached at main 3d725b9). Another Codex works in D:\TrueNest\TrueNestCLK on scripts/e2e only; do not touch scripts/e2e.

Live bug (owner's phone, 3/11 07:59, traced by Opus and reproduced in .coord/fwdsplit/repro_fwdsplit.py of the main repo D:\TrueNest\TrueNestAssistant):
A broker who has a listing created less than 2 hours ago forwards an album of 10 photos without caption (forward_origin user), then the post's text 4.5 s after the last photo. When the album flushes (MEDIA_GROUP_WINDOW 2 s), feat_intake._route_forward_loose (~870-940) calls _ask_forward_recent_listing: the bot asks "Ảnh này cho tin … phải không" and keeps the 10 photos only in ctx.user_data["stray_photos"] (RAM), forward_join={"kind":"stray"}. The text then becomes its own text-only paste draft. The FWDALBUM join condition in handle_forward_text (~1294) never matches a forwarded album, because the "album" flag is only set for the broker's own albums (~3211, ~3257).

Fix:
1. A forwarded ALBUM (is_album) is a new post: do not ask "Ảnh này cho tin…"; start the forward photo draft (_start_forward_photo_draft) so that forward_join is "photos" and a forwarded text within the 5-second window joins it through the existing complete_photos path.
2. Forwarded photos must never live only in ctx.user_data: when they are not joined, they are kept in a DB record (paste draft or listing) like other kept forward photos.
3. The FWDALBUM condition at ~1294: make it reach forwarded albums or remove it if (1) makes it dead; keep tests/acceptance/fwdalbum green either way.
4. Unchanged: the broker's own single photo with a listing under 2 hours still gets "Ảnh này cho tin…"; a single forwarded photo (no album) keeps today's behaviour; the no-recent-listing case (A0) still makes one listing.
Bot and web: the web has no forward; no web path.

Acceptance (do not edit): tests/acceptance/fwdsplit/test_fwdsplit.py (8 tests with a real clock, about 92 s; 4 red now: test_a1, test_b_6_9s, test_c_other_sender, test_c_origin_date_gap_300s). Must stay green: tests/acceptance/fwdalbum, tests/acceptance/intake2gap, tests/acceptance/msgshape, tests/acceptance/fwdfix (all four files).
Before you finish, PYTHONUTF8=1 from the tree root:
  python -m pytest tests/acceptance/fwdsplit tests/acceptance/fwdalbum tests/acceptance/intake2gap tests/acceptance/msgshape tests/acceptance/fwdfix tests/test_flows.py -q -p no:cacheprovider
  python -m pytest tests -q -p no:cacheprovider -k "forward or fwd or album or intake or paste or stray"
Report in under 15 lines: files changed, counts, and what a broker now sees in the A1 case.
