"""LANDING4 (Khanh 05/12/2026): build the public landing (truenest.vn) from landing/src into landing/dist.

Sources, one place each:
  src/strings.json      the Vietnamese-English sentence table: {"key": {"vi": "...", "en": "..."}}
  src/site.css          the one stylesheet of the three pages (page parts scoped by html[data-pg])
  src/partials/*.html   head, header, footer and the test-group block, shared by the three pages
  src/pages/*.html      one template per page
  src/js/*.js           the page scripts (inlined where the template says {{js:name}})
  src/numbers.json      the numbers printed when the server cannot be reached (the Pages Function replaces them)
  static/               images, fonts, _redirects (copied as they are)

Template language (nothing else):
  {{> name a="x"}}            include src/partials/name.html; inside it {{$a}} is "x" and {{#a}}...{{/a}} shows when
                              a is not empty
  {{vi:key}} / {{en:key}}     the sentence `key` of the table, in that language
  {{n:field}} / {{n:field:en}}  a number from the server between <!--n:field--> and <!--/n--> (comments do not change
                              how the text is drawn); the Pages Function rewrites what is between them
  {{N:field}} / {{N:field:en}}  the same inside <span data-n="field"> (only where the old page had such a span)
  {{when:fee_waived}}..{{/when}}  a part shown only while the referral fee is waived (Pages Function removes it)
  {{when:fee_on_rent}}..{{/when}} / {{when:fee_off_rent}}..{{/when}}  the rent-basis / commission-basis wording of the fee
                              (FEERENT 5): picked at build time by numbers "fee_on_rent", printed as plain text (no span)
  {{when:legal_links}}..{{/when}} a part shown only when numbers.json "legal_links" is true (links to app.truenest.vn/legal/*; default off)
  {{js:name}}                 src/js/name.js inlined
  {{bot}}                     the broker bot link of the target (staging or prod)

Run:  python landing/build.py [--target staging|prod] [--numbers FILE] [--out DIR]
"""
import argparse
import hashlib
import json
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "src"
STATIC = HERE / "static"
PAGES = ("index.html", "TrueNest-hoi-dap.html", "TrueNest-dieu-khoan.html")

# Targets. The bot link is the fallback the Function replaces with the server's own bot link (bot_url).
TARGETS = {
    "staging": {"api_base": "https://staging.truenest.vn", "bot": "https://t.me/truenest_assistant_stagingbot",
                "site": "https://truenest.vn"},
    "prod": {"api_base": "https://app.truenest.vn", "bot": "", "site": "https://truenest.vn"},
}

NUMBER_FIELDS = ("premium_price_vnd", "trial_days", "fee_rate_pct", "fee_window_days", "debt_grace_days",
                 "listing_rate_free_per_hour", "listing_rate_premium_per_hour", "photo_daily_cap",
                 "send_max_listings", "broadcast_daily_limit", "broadcast_weekly_limit", "broadcast_cooldown_hours",
                 "source_daily_cap", "fee_floor_vnd", "fee_cap_vnd", "fee_max_share_pct", "fee_short_months",
                 "fee_on_rent", "avail_priority_days", "avail_warn_days", "avail_hide_days")                    # fee_on_rent is a switch, never printed as a number
VND_FIELDS = ("premium_price_vnd", "fee_floor_vnd", "fee_cap_vnd")       # printed with « ₫» (FEERENT 5)
PCT_FIELDS = ("fee_rate_pct", "fee_max_share_pct")                      # percents may have a decimal part
# TERMSYNC 08/12: text fields of the Terms page (the date it applies from, the change waiting for its date)
TEXT_FIELDS = ("terms_effective_date", "terms_pending_date", "terms_pending_changes")


class BuildError(Exception):
    pass


# ---- numbers: the same rules as landing/lib/logic.mjs (tests/test_landing4.py runs both on the same values) ----

def _group(digits, sep):
    out = []
    while len(digits) > 3:
        out.insert(0, digits[-3:])
        digits = digits[:-3]
    out.insert(0, digits)
    return sep.join(out)


def fmt_number(field, value, lang="vi"):
    """Text of one number. vi: 149.000 ₫ and 27,5; en: 149,000 ₫ and 27.5."""
    if field in TEXT_FIELDS:
        return str(value)
    if field not in NUMBER_FIELDS:
        raise BuildError("unknown number field %s" % field)
    thousands, decimal = (",", ".") if lang == "en" else (".", ",")
    v = float(value)
    whole = int(abs(v))
    frac = round(abs(v) - whole, 2)
    text = _group(str(whole), thousands)
    if frac:
        text += decimal + ("%.2f" % frac)[2:].rstrip("0")
    if v < 0:
        text = "-" + text
    return text + " ₫" if field in VND_FIELDS else text


# ---- template engine -------------------------------------------------------------------------------------------

_INCLUDE = re.compile(r'\{\{> ([a-z0-9-]+)((?: [a-z_]+="[^"]*")*)\}\}')
_PARAM = re.compile(r'([a-z_]+)="([^"]*)"')
_STR = re.compile(r"\{\{(vi|en):([A-Za-z0-9_.-]+)\}\}")
_NUM = re.compile(r"\{\{([nN]):([a-z_]+)(?::(vi|en))?\}\}")
_WHEN = re.compile(r"\{\{when:([a-z_]+)\}\}(.*?)\{\{/when\}\}", re.S)
_JS = re.compile(r"\{\{js:([a-z0-9-]+)\}\}")


def _partial(name, params, partials):
    if name not in partials:
        raise BuildError("no partial %s" % name)
    text = partials[name]

    def cond(m):
        return m.group(2) if params.get(m.group(1)) else ""
    while True:
        new = re.sub(r"\{\{#([a-z_]+)\}\}(.*?)\{\{/\1\}\}", cond, text, flags=re.S)
        if new == text:
            break
        text = new
    return re.sub(r"\{\{\$([a-z_]+)\}\}", lambda m: params.get(m.group(1), ""), text)


def render_string(text, lang, numbers):
    """A table sentence: numbers become <span data-n>, a {{when}} part becomes <span data-when>."""
    def num(m):
        form, field, l2 = m.group(1), m.group(2), m.group(3) or lang
        value = numbers[field]
        if field == "terms_pending_changes" and l2 == "en":
            value = numbers.get("terms_pending_changes_en", value)
        text = fmt_number(field, value, l2)
        if form == "N":
            return '<span data-n="%s"%s>%s</span>' % (field, ' data-nl="en"' if l2 == "en" else "", text)
        return "<!--n:%s%s-->%s<!--/n-->" % (field, ":en" if l2 == "en" else "", text)

    def when(m):
        key = m.group(1)
        if key not in ("fee_waived", "legal_links", "fee_on_rent", "fee_off_rent"):
            raise BuildError("unknown condition %s" % key)
        if key in ("fee_on_rent", "fee_off_rent"):
            # FEERENT 5: build-time wording, no span, so the page printed while the switch is off stays byte for byte
            # as approved. The switch is read from the numbers the build is given (landing/deploy.py).
            on = bool(numbers.get("fee_on_rent", False))
            return m.group(2) if on == (key == "fee_on_rent") else ""
        visible = numbers.get(key, key == "fee_waived")
        hidden = "" if visible else " hidden"
        return '<span data-when="%s"%s>%s</span>' % (key, hidden, m.group(2))
    return _NUM.sub(num, _WHEN.sub(when, text))


def render(template, ctx):
    """Template text -> page HTML. ctx: strings, numbers, partials, js, bot."""
    text = template
    for _ in range(3):                                   # partials may include partials (one level is used)
        text = _INCLUDE.sub(lambda m: _partial(m.group(1), dict(_PARAM.findall(m.group(2))), ctx["partials"]), text)
    text = _JS.sub(lambda m: ctx["js"][m.group(1)], text)

    def s(m):
        lang, key = m.group(1), m.group(2)
        entry = ctx["strings"].get(key)
        if entry is None or lang not in entry:
            raise BuildError("no %s sentence for %s" % (lang, key))
        return render_string(entry[lang], lang, ctx["numbers"])
    # js is inlined first and never contains these markers, so a page script cannot be rewritten by accident
    text = _STR.sub(s, text)
    text = render_string(text, "vi", ctx["numbers"])
    text = text.replace("{{bot}}", ctx["bot"])
    left = re.findall(r"\{\{[^}]{0,40}", text)
    if left:
        raise BuildError("markers left: %s" % left[:5])
    return text


def load_context(target="staging", numbers=None):
    strings = json.loads((SRC / "strings.json").read_text(encoding="utf-8"))
    nums = json.loads((SRC / "numbers.json").read_text(encoding="utf-8"))
    if numbers:
        nums.update({k: v for k, v in numbers.items() if k in NUMBER_FIELDS or k in TEXT_FIELDS or k in ("fee_waived", "fee_on_rent", "legal_links", "phase", "terms_pending_changes_en")})
    partials = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "partials").glob("*.html")}
    js = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "js").glob("*.js")}
    bot = TARGETS[target]["bot"] or (numbers or {}).get("bot_url") or ""
    if not bot:
        raise BuildError("target %s has no bot link: pass --bot" % target)
    return {"strings": strings, "numbers": nums, "partials": partials, "js": js, "bot": bot}


_ASSET_REF = re.compile(r'(href|src)="([A-Za-z0-9_./-]+\.(?:css|js|json|mjs))"')


def version_assets(html, out):
    """Every local css/js/json the HTML links gets ?v=<first 8 of sha256 of its content>, so a browser
    holding an old copy (Cloudflare max-age=14400) cannot pair it with new HTML (LANDCACHE 11/12)."""
    def sub(m):
        f = pathlib.Path(out) / m.group(2).lstrip("/")
        if not f.is_file():
            raise BuildError("linked asset missing: %s" % m.group(2))
        return '%s="%s?v=%s"' % (m.group(1), m.group(2), hashlib.sha256(f.read_bytes()).hexdigest()[:8])
    return _ASSET_REF.sub(sub, html)


def build(out, target="staging", numbers=None, bot=None):
    """Write the three pages, site.css and the static files into `out`. Returns the context used."""
    ctx = load_context(target, dict(numbers or {}, **({"bot_url": bot} if bot else {})))
    if bot:
        ctx["bot"] = bot
    out = pathlib.Path(out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(STATIC, out)
    shutil.copy2(SRC / "site.css", out / "site.css")
    for name in PAGES:
        html = version_assets(render((SRC / "pages" / name).read_text(encoding="utf-8"), ctx), out)
        (out / name).write_text(html, encoding="utf-8", newline="")
    # the Pages Function runs only for the pages, never for the 160+ images and fonts
    html_routes = ["/"] + ["/" + n for n in PAGES] + ["/" + n[:-5] for n in PAGES if n != "index.html"] + ["/index"]
    (out / "_routes.json").write_text(json.dumps({"version": 1, "include": html_routes, "exclude": []}), encoding="utf-8")
    refs = set()
    for name in PAGES:
        refs |= set(re.findall(r"(?:img|fonts)/[0-9a-f]{12}\.(?:webp|woff2)", (out / name).read_text(encoding="utf-8")))
    refs |= set(re.findall(r"fonts/[0-9a-f]{12}\.woff2", (out / "site.css").read_text(encoding="utf-8")))
    missing = sorted(r for r in refs if not (out / r).is_file())
    if missing:
        raise BuildError("missing files: %s" % missing[:5])
    return ctx


def write_function_env(target, api_base=None):
    """landing/functions/_env.js: the server the Pages Function reads (not in git; written by every build)."""
    base = api_base or TARGETS[target]["api_base"]
    if not re.fullmatch(r"https://[a-z0-9.-]+", base) and not re.fullmatch(r"http://(127\.0\.0\.1|localhost):\d+", base):
        raise BuildError("bad API base %s" % base)
    (HERE / "functions" / "_env.js").write_text(
        "// written by landing/build.py, not in git\nexport const API_BASE = %s;\n" % json.dumps(base),
        encoding="utf-8")
    return base


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--target", choices=sorted(TARGETS), default="staging")
    ap.add_argument("--api-base", help="override the server the Pages Function reads (local test)")
    ap.add_argument("--numbers", help="JSON file of numbers to print instead of src/numbers.json")
    ap.add_argument("--bot", help="broker bot link (required for prod)")
    ap.add_argument("--out", default=str(HERE / "dist"))
    a = ap.parse_args(argv)
    nums = json.loads(pathlib.Path(a.numbers).read_text(encoding="utf-8")) if a.numbers else None
    try:
        build(a.out, a.target, nums, a.bot)
        base = write_function_env(a.target, a.api_base)
    except BuildError as e:
        print("LOI:", e, file=sys.stderr)
        return 1
    print("built", a.out, "| target", a.target, "| API", base)
    return 0


if __name__ == "__main__":
    sys.exit(main())
