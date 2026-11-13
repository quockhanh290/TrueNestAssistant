FWDALBUM. Read D:\TrueNest\codex_rules.md first. Work tree: D:\TrueNest\TrueNestFA (detached at 19d47df = main 1cf9ce0 + INTAKE2GAP; keep that work).

Live bug (owner's phone, 3/11): a broker forwarded a whole post (album + text). The bot answered "Nhận 3 ảnh (forward từ …)! … gửi thêm text mô tả", then nothing was read and no listing was made. Traced on main:
1. `_handle_album_photo` (feat_intake.py, the entry dict near "is_forward": bool(fwd_src)) fixes is_forward from the FIRST photo that arrives. When the first photo has no forward_origin and later ones do, it only sets forward_source, so the album runs the plain-album path.
2. `handle_forward_text` (feat_intake.py ~1248, called from bot.py ~674) ignores `_buffers[uid]`. A forwarded text that arrives inside the 5-second window of a photo buffer becomes its own text-only paste draft, and the photo buffer becomes a second photo-only draft: two halves, no listing.
3. There is no log line for incoming intake messages, so a phone report cannot be traced.

Fix:
- When any photo of a not-yet-processed album carries a forward origin, the album is a forward album (set is_forward once processing has not started).
- A forwarded text that arrives while `_buffers[uid]` holds photos and no text joins that buffer (same as a plain text joins it today, keeping forward_source and rental relevance checks), instead of making its own draft. Without such a buffer, today's path is unchanged.
- One INFO log line per intake photo and per intake text: uid, media_group_id (or none), whether forward_origin is present, caption/text length. Never the text itself, never a phone number.
Bot and web: the web has no forward; no web path.

Acceptance (do not edit): tests/acceptance/fwdalbum/test_fwdalbum.py (8 tests, 3 red now) and tests/acceptance/intake2gap/test_intake2gap.py (4, green; must stay green).
Before you finish, PYTHONUTF8=1 from the tree root:
  python -m pytest tests/acceptance/fwdalbum tests/acceptance/intake2gap tests/test_flows.py -q -p no:cacheprovider
  python -m pytest tests -q -p no:cacheprovider -k "forward or fwd or album or intake or paste"
Report in under 15 lines: files changed and counts.
