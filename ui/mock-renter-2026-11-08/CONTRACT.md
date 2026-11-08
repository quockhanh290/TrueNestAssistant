# CONTRACT - renter mock 08/11/2026 (read before writing a screen)

Screens list: `screens.json` (id, files, states, main question, required components). Groups a..e, one agent each.

## Ownership
- Write ONLY inside your group folder: `a/ b/ c/ d/ e/` (files named in screens.json: `<id>.html`, or `<id>-A.html` + `<id>-B.html` for main screens).
- NEVER edit `_base/`, `screens.json`, `tools/`. Need a component that does not exist: define it in `<group>/group.css`, colours only via `var(--...)`.
- Hex colours exist only in `_base/tokens.css`. Do not write `#xxxxxx` anywhere else (also not in inline style, SVG fill, JS).
- No http(s) URLs, no CDN, no Google Fonts, no Google key. Map = `_base/img/map-light.png` / `map-dark.png` (placeholder; real build uses Google Static signed server-side).

## Page skeleton (file lives in `<group>/`, so assets are `../_base/...`)
```html
<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>s2 detail A</title>
<link rel="stylesheet" href="../_base/tokens.css"><link rel="stylesheet" href="../_base/fonts.css">
<link rel="stylesheet" href="../_base/base.css"><link rel="stylesheet" href="group.css"></head>
<body><main class="app"> ...sections with data-state... </main>
<script src="../_base/icons.js"></script><script src="../_base/data.js"></script><script src="../_base/mock.js"></script></body></html>
```
Icons: `<svg class="ic"><use href="#i-bed"/></svg>` (sprite injected by icons.js; names in `_base/icons.svg`). Photos: `../_base/img/l1-1.jpg` etc. (see data.js `photos`).

## Query convention (mock.js sets attributes on `<html>`)
`?theme=light|dark` -> `data-theme`; `?state=ok|loading|empty|error|expired` -> `data-st`; `?lang=en|vi|both` -> `data-lang` (default en); `?view=x` -> `data-view` (for sub-views listed in screens.json `views`).
- State: every state-dependent block carries `data-state="ok|loading|empty|error|expired"`; base.css shows only the matching one. Every screen must have all its states (screens.json `states`). `expired` = mini app session ended (401) OR /s/ link expired; same label. State blocks: `.st-loading` (use `.sk` skeletons), `.st st-empty`, `.st st-error`, `.st st-expired` (icon `.st__ic`, `h2`, `p`, optional button).
- Main question: put `data-q="main"` on the element that answers the screen's main question (screens.json `q`). Check: its bottom edge must be inside 390x844 minus the action bar height (state ok, light + dark), no scroll. For empty/error/expired the same attribute should sit on the `.st` block.
- Bilingual: `<span data-en>English</span><span data-vi>Tiếng Việt</span>` on every text; counts of `data-en` and `data-vi` must be equal. English first. Real data (street names, titles from data.js) can be plain text. Helper: `MockUI.bi(en, vi)`.
- Sub-views: CSS `html[data-view="sent"] .x{...}` in group.css.

## Components in `_base/base.css` (use these names)
`.tg-head` faux Telegram header (optional) - `.pagehead` - `.hero` (+ `.hero__badge .hero__count .hero__thumbs .hero__shade`, `.hero--round`) - `.price-block` `.price` (`--l`, `--m`) `.price__per` - `.chips .chip` (`--open --soon --rented --attn --blue --orange --purple --red --green --teal --sel`) - `.spec-grid .spec > svg + .spec__v + .spec__l` - `.group .group__t .grow` (`.grow__ic .grow__b .grow__t .grow__s .grow__r`) - `.list .lrow` (`.lrow__img .lrow__body .lrow__l1/l2/l3 .lrow__side`) chat-style row - `.avatar` (`--orange --purple --red --green --teal --l`) - `.mapcard` (+ `.map-light`/`.map-dark` imgs) - `.callout` (`--info --ok`) - `.slots .slot` - `.btn` (`--sub --danger --block`) - `.actionbar` (fixed bottom, max 2 `.btn`, one per page, safe-area aware; add `.app.no-bar` when none) - `.sec .sec__h`.
Rules from CLAUDE.md: no bottom tab bar / FAB; list rows have no button row (exception: s7 Shortlist/Skip); one main action per screen; `user-select:none` only on buttons/icons.
Data: `window.MOCK` (`listings[]` with `photos`, `price_vnd`, `broker`, ...; `requests`, `availability_slots`, `contact_intents`, `debriefs`; `_built` = constructed). Phones masked. `MockUI.fmt.vnd/mil/date/time`, `MockUI.icon(name)`.

## Commands (run from the mock folder)
```
python tools/check.py --group a        # your group only; exit 1 on any failure
python tools/shoot.py --group a        # shots/<id>-<A|B>-<theme>-<state>[-<view>].png
python tools/check.py --group _base    # sanity of the base itself
```
check.py: (a) no hex outside tokens.css (b) all states present, only that state visible (c) data-q=main in first viewport (d) required component counts (e) no external URLs (f) no `AIza` (g) <=2 action buttons, no tab bar/FAB, data-en/data-vi balanced, no JS errors. Fix every FAIL before reporting; then LOOK at your shots (390px, light + dark) and compare against `UI/Main.dc.html` richness.
Map: placeholder drawn with Pillow (no Google key was available), real map is a signed Google Static image in the app.
