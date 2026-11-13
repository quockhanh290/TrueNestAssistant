# FWDFIX owner decisions, 31/10 (popup). These replace every CHO DUYET mark in _task_fwdfix.md.

1. Auto-merge window: 5 seconds, same source, original posts at most 120 seconds apart. Outside it: ask one tap. Both numbers are unmeasured on real Telegram; re-tune after the real session.
2. Accepted risk: text of listing A then captionless photo of listing B, same source, inside the window, merges into A. The broker still sees the summary before saving. Real Telegram session must try this case.
3. Captionless forwarded photo after a save: follows context. Add-photo mode, bot asking for a photo, or mini app waiting: goes to that listing. A listing created in the last 2 hours: ask "Ảnh này cho tin X?" once per batch. Otherwise hold waiting for text, create no listing. A photo with a caption is still a new listing. The two old tests named in old-tests.md change.
4. NEW, not yet in the spec or tests: a forwarded post goes through the same rental-relevance check as a hand paste. Measured failure: motorbike sale 24.5m became listing "Nhà, 24,5tr" (.coord/fwdfix/sim/checks.py FW3). Gate: the 30 real posts in sim/corpus.json, 0 rental posts wrongly stopped, the motorbike post makes no listing.

5. Tighten the one shared is_rental_relevant, which also changes the hand-paste path (owner 31/10). One rule, one function. If tightening stops even 1 of the 29 rental posts, STOP and report.
6. A forwarded non-rental post earns no strike, only a reply (owner 31/10). Hand paste keeps its current strike.

Also in this round, chosen by the owner 30/10: broker-type sim scenarios with real posts (.coord/fwdfix/sim/plan.md) and a real Telegram session in the gate.
Still to do before Codex: add acceptance tests for item 4, cross-check tests against the spec (G12), copy tests to tests/acceptance/fwdfix/.
