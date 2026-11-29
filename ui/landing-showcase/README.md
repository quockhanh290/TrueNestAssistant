# TrueNest landing showcase

Mobile-first prototype with separate broker/renter journeys, pain-point-first sections and original UI capture slots.

## Local preview

From the repository root, using the project's development Python environment:

```sh
python -m pip install pytest playwright
python -m playwright install chromium
python ui/landing-showcase/capture.py
python -m http.server 8765 --bind 127.0.0.1
```

Open http://127.0.0.1:8765/ui/landing-showcase/ . Existing repository dependencies must already be installed. The capture runner calls existing test harnesses with temporary SQLite data and mock Telegram / media fixtures, not production APIs.

## Status and guardrails

- The HTML is a draft, not deployed. The capture runner has not been executed by the author; inspect failures and images before release.
- Existing checked-in captures from 27 November are reused where available. Other images are generated locally, not invented. Missing images show an explicit placeholder.
- Some existing fixtures may use real listing photos or names. Audit and replace those with authorized synthetic/demo assets and fully fictional identities before public release. No real contact details should be published.
- 15 Telegram-inspired animated chat scenes use source-derived message fragments, button labels and fictional values. These are curated excerpts, not verified end-to-end bot transcripts; remaining bot features still lack chat scenes.
- Miniapp screens remain static captures. Bot scenes autoplay on entering the viewport and support replay and a Bot Telegram / Miniapp switch. Miniapp interaction is not implemented.
- Feature inventory is a first pass, not a verified exhaustive audit. Confirm behavior, feature flags and current availability before publishing.
- No changes to production app, main branch, or deployment.

- Internal daily database backup was removed from the customer-facing feature inventory (42 sections remain).
- Browser visual verification is still pending.
