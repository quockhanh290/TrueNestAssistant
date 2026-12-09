"""LANDING4 one-time move (06/12/2026): turn the hand-edited pages of ui/mock-landing-2026-11-29/v8/web (main 13a34faf)
into landing/src: page templates, shared partials, the sentence table, one stylesheet, the page scripts.

Kept in git to show how src/ was made; run again only to redo the move from the same three pages:
  python landing/tools/extract_v8.py <folder with the old index.html, TrueNest-hoi-dap.html, TrueNest-dieu-khoan.html>

It checks itself: building the result with the old numbers gives back each old page byte for byte, apart from the
planned changes (stylesheet link, data-pg, no price.js/gate.js, number marks, condition spans, Terms marks).
"""
import json
import pathlib
import re
import sys


HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402

SRC = HERE / "src"
PAGES = {"index.html": ("home", "idx"), "TrueNest-hoi-dap.html": ("legal", "hd"), "TrueNest-dieu-khoan.html": ("legal", "dk")}
HTML_ATTRS = ("data-lang", "data-sc", "data-palette", "data-show", "data-pg")   # attributes that live on <html>


def one(text, old, new, n=1):
    c = text.count(old)
    assert c == n, (old[:90], c, n)
    return text.replace(old, new)


# ---------------------------------------------------------------------------------------------- stylesheet ----

def _blocks(css):
    """Top-level pieces of a stylesheet, as written: ("rule", prelude, body) / ("text", raw, None).
    Bodies keep their exact text (a CSS parser would rewrite quotes in custom properties)."""
    out, i, n = [], 0, len(css)
    while i < n:
        j, depth, quote = i, 0, None
        while j < n:
            ch = css[j]
            if quote:
                if ch == "\\":
                    j += 1
                elif ch == quote:
                    quote = None
            elif css.startswith("/*", j):
                j = css.index("*/", j) + 1
            elif ch in "\"'":
                quote = ch
            elif ch == "{":
                if depth == 0:
                    start = j
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    out.append(("rule", css[i:start], css[start + 1:j]))
                    i = j + 1
                    break
            elif ch == ";" and depth == 0:
                out.append(("text", css[i:j + 1], None))
                i = j + 1
                break
            j += 1
        else:
            out.append(("text", css[i:], None))
            break
    return out


def _split_selectors(prelude):
    out, depth, cur = [], 0, ""
    for ch in prelude:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def _scope_selector(sel, pg):
    """Scope one selector to html[data-pg=pg] without changing its specificity (:where adds none)."""
    lead = re.match(r"(?:\s|/\*.*?\*/)*", sel, re.S).group(0)        # whitespace and comments stay in front
    sel = sel[len(lead):].strip()
    mark = ':where([data-pg="%s"])' % pg
    m = re.match(r'^((?:html|:root)?(?:\[[^\]]+\]|:[a-z-]+(?:\([^)]*\))?)*)(.*)$', sel, re.S)
    first, rest = m.group(1), m.group(2)
    on_html = first.startswith(("html", ":root")) or (
        first.startswith("[") and re.fullmatch(r"(?:\[[^\]]+\])+", first) is not None
        and all(a.split("=")[0].strip("[ ") in HTML_ATTRS for a in re.findall(r"\[[^\]]+\]", first)))
    if on_html:
        return lead + first + mark + rest
    return lead + ':where(html[data-pg="%s"]) ' % pg + sel


def _scope(css, pg):
    out = []
    for kind, head, body in _blocks(css):
        if kind == "text":
            out.append(head)
            continue
        lead = re.match(r"(?:\s|/\*.*?\*/)*", head, re.S).group(0)   # a comment in front stays in front, unscoped
        head = head[len(lead):]
        out.append(lead)
        h = head.strip()
        if h.startswith("@"):
            word = re.match(r"@([a-z-]+)", h).group(1)
            if word in ("media", "container", "supports"):
                out.append(head + "{" + _scope(body, pg) + "}")
            elif word in ("keyframes", "font-face", "-webkit-keyframes"):
                out.append(head + "{" + body + "}")
            else:
                raise AssertionError("unexpected at-rule %s" % word)
            continue
        out.append(",".join(_scope_selector(s, pg) for s in _split_selectors(head)) + "{" + body + "}")
    return "".join(out)


def site_css(home_css, legal_css, gate_css):
    """Common head of both sheets as it is, then each page's own rules scoped to its html[data-pg]."""
    a, b = _blocks(home_css), _blocks(legal_css)
    k = 0
    while k < min(len(a), len(b)) and a[k] == b[k]:
        k += 1
    def text(blocks):
        return "".join(h if kind == "text" else h + "{" + body + "}" for kind, h, body in blocks)
    common = text(a[:k])
    assert home_css.startswith(common) and legal_css.startswith(common) and len(common) > 8000, len(common)
    parts = ["/* LANDING4: one stylesheet for the three pages (landing/tools/extract_v8.py made it from v8/web).\n"
             "   1) tokens + fonts shared by every page  2) home page rules  3) Terms + FAQ rules  4) test-group block.\n"
             "   Page rules are scoped with :where(), which adds no specificity, so each page cascades as before. */\n",
             common, "\n/* ---- home (index.html) ---- */\n", _scope(home_css[len(common):], "home"),
             "\n/* ---- Terms + FAQ ---- */\n", _scope(legal_css[len(common):], "legal"),
             "\n/* ---- test-group block (all pages) ---- */\n", gate_css, "\n"]
    return "".join(parts)


# ---------------------------------------------------------------------------------------------- sentences ----

_OPEN = re.compile(r'<([a-z0-9]+)\b[^>]*\bdata-l="(vi|en)"[^>]*>')


def _close_of(text, tag, start):
    """Index just after the element that opens at `start` (counts nested tags of the same name)."""
    depth, i = 0, start
    pat = re.compile(r"<(/?)%s\b[^>]*>" % tag)
    while True:
        m = pat.search(text, i)
        assert m, (tag, text[start:start + 80])
        if m.group(1):
            depth -= 1
            if depth == 0:
                return m.start(), m.end()
        elif not m.group(0).endswith("/>"):
            depth += 1
        i = m.end()


def take_sentences(text, prefix, table):
    """Each data-l element's inner HTML goes to the table; the template keeps {{vi:key}} / {{en:key}}.
    A vi element right next to an en element (nothing but spaces between) shares one key."""
    out, i, n, last = [], 0, 0, None          # last = (key, lang, end) of the previous element, while unpaired
    while True:
        m = _OPEN.search(text, i)
        if not m:
            out.append(text[i:])
            break
        tag, lang = m.group(1), m.group(2)
        inner_end, end = _close_of(text, tag, m.start())
        inner = text[m.end():inner_end]
        assert 'data-l="' not in inner, inner[:120]
        if last and last[1] != lang and not text[last[2]:m.start()].strip():
            key, last = last[0], None
        else:
            n += 1
            key = "%s.%03d" % (prefix, n)
            last = (key, lang, end)
        assert lang not in table.get(key, {}), key
        table.setdefault(key, {})[lang] = inner
        out.append(text[i:m.end()] + "{{%s:%s}}" % (lang, key) + text[inner_end:end])
        i = end
    return "".join(out)



# ------------------------------------------------------------------------------------ numbers (planned change) ----
# Every place the landing shows a number the admin page sets: {{n:field}} (the Pages Function rewrites it).
# The waiver sentences (Khanh 06/12, approved word for word): shown only while the fee is waived.
# Terms page: the four money numbers keep a <!--terms:KEY--> mark (TERMSYNC); the seven limits are live ({{n:..}}).
W = "{{when:fee_waived}}%s{{/when}}"
NUM = "{{n:%s}}"
SPAN = "{{N:%s}}"          # where the old page already had <span data-price>: keep an element there


# LIMITS-LIVE 09/12 (Khanh): the seven limits of the Terms page are live numbers too, applied at once (no 7-day wait).
LIVE_LIMITS = {"LISTING_RATE_FREE_PER_HOUR": "listing_rate_free_per_hour", "LISTING_RATE_PREMIUM_PER_HOUR": "listing_rate_premium_per_hour",
               "PHOTO_DAILY_CAP": "photo_daily_cap", "SEND_MAX_LISTINGS": "send_max_listings",
               "BROADCAST_DAILY_LIMIT": "broadcast_daily_limit", "BROADCAST_WEEKLY_LIMIT": "broadcast_weekly_limit",
               "BROADCAST_COOLDOWN_HOURS": "broadcast_cooldown_hours"}


def T(key, value):
    if key in LIVE_LIMITS:
        return '<span class="num">{{n:%s}}</span>' % LIVE_LIMITS[key]
    return '<span class="num"><!--terms:%s-->%s</span>' % (key, value)


def M(key, value):
    return "<!--terms:%s-->%s" % (key, value)


STRING_EDITS = [
    ("idx.073", "vi", "Tối đa 500 ảnh mỗi ngày và 5 căn", "Tối đa %s ảnh mỗi ngày và %s căn" % (NUM % "photo_daily_cap", NUM % "send_max_listings")),
    ("idx.073", "en", "Up to 500 photos per day and 5 homes", "Up to %s photos per day and %s homes" % (NUM % "photo_daily_cap", NUM % "send_max_listings")),
    ("idx.079", "vi", "Tối đa 10 tin", "Tối đa %s tin" % (NUM % "listing_rate_free_per_hour")),
    ("idx.079", "en", "Up to 10 new", "Up to %s new" % (NUM % "listing_rate_free_per_hour")),
    ("idx.100", "vi", "Tối đa 30 tin", "Tối đa %s tin" % (NUM % "listing_rate_premium_per_hour")),
    ("idx.100", "en", "Up to 30 new", "Up to %s new" % (NUM % "listing_rate_premium_per_hour")),
    ("idx.101", "vi", '<span data-price="trial-days">14</span>', SPAN % "trial_days"),
    ("idx.101", "en", '<span data-price="trial-days">14</span>', SPAN % "trial_days"),
    ("idx.103", "vi", "Phí 30%", "Phí %s%%" % (NUM % "fee_rate_pct")),
    ("idx.103", "vi", "trong vòng 90 ngày", "trong vòng %s ngày" % (NUM % "fee_window_days")),
    ("idx.103", "vi", " Trong giai đoạn thử nghiệm, TrueNest miễn khoản phí này.", W % " Trong giai đoạn thử nghiệm, TrueNest miễn khoản phí này."),
    ("idx.103", "en", "within 90 days: a 30% fee", "within %s days: a %s%% fee" % (NUM % "fee_window_days", NUM % "fee_rate_pct")),
    ("idx.103", "en", " Not charged during the pilot.", W % " Not charged during the pilot."),
    ("idx.113", "vi", "tối đa 5 căn", "tối đa %s căn" % (NUM % "send_max_listings")),
    ("idx.113", "en", "Pick up to 5 homes", "Pick up to %s homes" % (NUM % "send_max_listings")),
    ("hd.030", "vi", "tối đa 5 căn", "tối đa %s căn" % (NUM % "send_max_listings")),
    ("hd.030", "en", "Pick up to 5 homes", "Pick up to %s homes" % (NUM % "send_max_listings")),
    ("hd.035", "vi", "tối đa 10 căn mới mỗi giờ, 500 ảnh mỗi ngày và 5 căn",
     "tối đa %s căn mới mỗi giờ, %s ảnh mỗi ngày và %s căn" % (NUM % "listing_rate_free_per_hour", NUM % "photo_daily_cap", NUM % "send_max_listings")),
    ("hd.035", "en", "10 new homes an hour, 500 photos a day and up to 5 homes",
     "%s new homes an hour, %s photos a day and up to %s homes" % (NUM % "listing_rate_free_per_hour", NUM % "photo_daily_cap", NUM % "send_max_listings")),
    ("hd.037", "vi", '<span data-price="premium">149.000 ₫</span>', SPAN % "premium_price_vnd"),
    ("hd.037", "en", '<span data-price="premium">149,000 ₫</span>', SPAN % "premium_price_vnd"),
    ("hd.037", "vi", '<span data-price="trial-days">14</span>', SPAN % "trial_days"),
    ("hd.037", "en", '<span data-price="trial-days">14</span>', SPAN % "trial_days"),
    ("hd.037", "vi", "giới hạn 30 căn mới", "giới hạn %s căn mới" % (NUM % "listing_rate_premium_per_hour")),
    ("hd.037", "en", "and 30 new homes an hour", "and %s new homes an hour" % (NUM % "listing_rate_premium_per_hour")),
    ("hd.038", "vi", "khách 30%", "khách %s%%" % (NUM % "fee_rate_pct")),
    ("hd.038", "en", "the 30% client", "the %s%% client" % (NUM % "fee_rate_pct")),
    ("hd.039", "vi", "trong vòng 90 ngày", "trong vòng %s ngày" % (NUM % "fee_window_days")),
    ("hd.039", "vi", "TrueNest 30% số", "TrueNest %s%% số" % (NUM % "fee_rate_pct")),
    ("hd.039", "vi", "sau 90 ngày", "sau %s ngày" % (NUM % "fee_window_days")),
    ("hd.039", "vi", " Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này.", W % " Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này."),
    ("hd.039", "en", "within 90 days", "within %s days" % (NUM % "fee_window_days")),
    ("hd.039", "en", "TrueNest 30% of", "TrueNest %s%% of" % (NUM % "fee_rate_pct")),
    ("hd.039", "en", "after 90 days", "after %s days" % (NUM % "fee_window_days")),
    ("hd.039", "en", " During the pilot, TrueNest does not charge this fee yet.", W % " During the pilot, TrueNest does not charge this fee yet."),
    ("hd.045", "vi", "trong 7 ngày", "trong %s ngày" % (NUM % "debt_grace_days")),
    ("hd.045", "vi", "quá 7 ngày", "quá %s ngày" % (NUM % "debt_grace_days")),
    ("hd.045", "vi", " Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này.", W % " Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này."),
    ("hd.045", "en", "within 7 days", "within %s days" % (NUM % "debt_grace_days")),
    ("hd.045", "en", "After 7 days", "After %s days" % (NUM % "debt_grace_days")),
    ("hd.045", "en", " During the pilot, TrueNest does not charge this fee yet.", W % " During the pilot, TrueNest does not charge this fee yet."),
    # Terms: marks only, the text stays as printed
    ("dk.027", "vi", '<span class="num">149.000 ₫</span>', T("PREMIUM_PRICE_VND", "149.000 ₫")),
    ("dk.027", "en", '<span class="num">149,000 ₫</span>', T("PREMIUM_PRICE_VND", "149,000 ₫")),
    ("dk.027", "vi", 'giới hạn <span class="num">30</span>', "giới hạn " + T("LISTING_RATE_PREMIUM_PER_HOUR", "30")),
    ("dk.027", "en", 'up to <span class="num">30</span>', "up to " + T("LISTING_RATE_PREMIUM_PER_HOUR", "30")),
    ("dk.028", "vi", "(30% hoa hồng)", '(<!--terms:TRUENEST_FEE_RATE-->30% hoa hồng)'),
    ("dk.028", "en", "(30% of commission)", '(<!--terms:TRUENEST_FEE_RATE-->30% of commission)'),
    ("dk.037", "vi", "trong vòng 90 ngày", 'trong vòng <!--terms:TRUENEST_FEE_WINDOW_DAYS-->90 ngày'),
    ("dk.037", "vi", "bằng 30% hoa", 'bằng <!--terms:TRUENEST_FEE_RATE-->30% hoa'),
    ("dk.037", "en", "within 90 days", 'within <!--terms:TRUENEST_FEE_WINDOW_DAYS-->90 days'),
    ("dk.037", "en", "fee of 30% of", 'fee of <!--terms:TRUENEST_FEE_RATE-->30% of'),
    ("dk.038", "vi", "sau 90 ngày", 'sau <!--terms:TRUENEST_FEE_WINDOW_DAYS-->90 ngày'),
    ("dk.038", "en", "after 90 days", 'after <!--terms:TRUENEST_FEE_WINDOW_DAYS-->90 days'),
    ("dk.044", "vi", "trong 7 ngày", 'trong <!--terms:DEBT_GRACE_DAYS-->7 ngày'),
    ("dk.044", "en", "within 7 days", 'within <!--terms:DEBT_GRACE_DAYS-->7 days'),
    ("dk.048", "vi", "Quá 7 ngày", 'Quá <!--terms:DEBT_GRACE_DAYS-->7 ngày'),
    ("dk.048", "en", "after 7 days", 'after <!--terms:DEBT_GRACE_DAYS-->7 days'),
    ("dk.067", "vi", 'Đăng tối đa <span class="num">10</span> căn mới mỗi giờ (gói Premium: <span class="num">30</span>)',
     "Đăng tối đa %s căn mới mỗi giờ (gói Premium: %s)" % (T("LISTING_RATE_FREE_PER_HOUR", "10"), T("LISTING_RATE_PREMIUM_PER_HOUR", "30"))),
    ("dk.067", "en", 'Up to <span class="num">10</span> new homes an hour (Premium: <span class="num">30</span>)',
     "Up to %s new homes an hour (Premium: %s)" % (T("LISTING_RATE_FREE_PER_HOUR", "10"), T("LISTING_RATE_PREMIUM_PER_HOUR", "30"))),
    ("dk.068", "vi", '<span class="num">500</span>', T("PHOTO_DAILY_CAP", "500")),
    ("dk.068", "en", '<span class="num">500</span>', T("PHOTO_DAILY_CAP", "500")),
    ("dk.069", "vi", '<span class="num">5</span>', T("SEND_MAX_LISTINGS", "5")),
    ("dk.069", "en", '<span class="num">5</span>', T("SEND_MAX_LISTINGS", "5")),
    ("dk.070", "vi", 'tối đa <span class="num">3</span> lần mỗi ngày, <span class="num">10</span> lần mỗi tuần, cách nhau ít nhất <span class="num">6</span> giờ',
     "tối đa %s lần mỗi ngày, %s lần mỗi tuần, cách nhau ít nhất %s giờ" % (T("BROADCAST_DAILY_LIMIT", "3"), T("BROADCAST_WEEKLY_LIMIT", "10"), T("BROADCAST_COOLDOWN_HOURS", "6"))),
    ("dk.070", "en", 'up to <span class="num">3</span> a day, <span class="num">10</span> a week, at least <span class="num">6</span> hours',
     "up to %s a day, %s a week, at least %s hours" % (T("BROADCAST_DAILY_LIMIT", "3"), T("BROADCAST_WEEKLY_LIMIT", "10"), T("BROADCAST_COOLDOWN_HOURS", "6"))),
]
TEMPLATE_EDITS = [
    ("index.html", '<span data-price="premium">149.000 ₫</span>', SPAN % "premium_price_vnd"),
]


def apply_number_edits(table, templates):
    for key, lang, old, new in STRING_EDITS:
        table[key][lang] = one(table[key][lang], old, new)
    for name, old, new in TEMPLATE_EDITS:
        templates[name] = one(templates[name], old, new)
    for name, t in templates.items():
        assert "data-price" not in t, name
    for key, entry in table.items():
        for lang, s in entry.items():
            assert "data-price" not in s, key


# ----------------------------------------------------------------------------------------------------- main ----

def main(old_dir):
    old = {name: (pathlib.Path(old_dir) / name).read_text(encoding="utf-8") for name in PAGES}
    partials = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "partials").glob("*.html")}
    table, templates, css, js = {}, {}, {}, {}
    pstrings = json.loads((HERE / "tools" / "partial_strings.json").read_text(encoding="utf-8"))
    for name, (pg, prefix) in PAGES.items():
        t = old[name]
        head = re.match(r'<!doctype html><html lang="vi" data-palette="cl"><head><meta charset="utf-8"><meta name="viewport"'
                        r' content="width=device-width,initial-scale=1,viewport-fit=cover"><title>([^<]*)</title>(<link rel="icon".*?'
                        r'<link rel="apple-touch-icon"[^>]*>)(<meta name="description".*?)?<script>(.*?)'
                        r'</script><style>(.*?)</style></head><body>', t, re.S)
        assert head, name
        title, icons, og, theme, sheet = head.groups()
        assert icons in open(SRC / "partials" / "head.html", encoding="utf-8").read(), name  # brand 06/12
        js.setdefault("theme-head", theme)
        assert js["theme-head"] == theme, name
        css[pg] = css.get(pg) or sheet
        assert css[pg] == sheet, name
        t = '{{> head pg="%s" title="%s"%s}}' % (pg, title, ' og="1"' if og else '') + t[head.end():]
        for s in ('<script src="gate.js" defer></script>', '<script src="price.js" defer></script>'):
            t = t.replace(s, "")
        gate_style = re.search(r"<style>(\.gg-join\{.*?)</style>", t).group(1)
        css.setdefault("gate", gate_style)
        gblock = t[t.index("<style>.gg-join"):t.index("</section>", t.index('id="mg-tham-gia"')) + 10]
        t = one(t, gblock, "{{> gate}}")
        # page scripts -> src/js (inlined back by the build)
        k = 0

        def to_js(m):
            nonlocal k
            k += 1
            body = m.group(1)
            jname = "%s-%d" % ("home" if pg == "home" else "legal", k)
            if jname in js:
                assert js[jname] == body, jname
            js[jname] = body
            return "<script>{{js:%s}}</script>" % jname
        t = re.sub(r"<script>(.*?)</script>", to_js, t, flags=re.S)
        templates[name] = t
    # headers + footers: the shared partials must give the old markup back exactly
    swaps = {
        "index.html": [
            ('{{> header brand="#moi-gioi" lang_id="langBtn" cta_daisy_icon="1"}}', 'header'),
            ('{{> header brand="#nguoi-thue" lang_id="langBtn2" cta_agents="1"}}', 'header'),
            ('{{> footer rich="1" mg="1" bot_link="1" home="#mg-tham-gia" ember="#nguoi-thue" path="#mg-path" feat="#mg-more"}}', 'footer'),
            ('{{> footer rich="1" kh="1" home="#moi-gioi" ember="#kh-top" path="#kh-path" feat="#kh-feat"}}', 'footer'),
        ],
        "TrueNest-hoi-dap.html": [
            ('{{> header brand="/" keep="1" lang_id="langBtn" cta_daisy="1"}}', 'header'),
            ('{{> footer slim="1" faq_current="1"}}', 'footer'),
        ],
        "TrueNest-dieu-khoan.html": [
            ('{{> header brand="/" keep="1" lang_id="langBtn" cta_daisy="1"}}', 'header'),
            ('{{> footer slim="1" terms_current="1"}}', 'footer'),
        ],
    }
    ctx0 = {"strings": pstrings, "numbers": json.loads((SRC / "numbers.json").read_text(encoding="utf-8")),
            "partials": partials, "js": js, "bot": B.TARGETS["staging"]["bot"]}
    for name, items in swaps.items():
        t = templates[name]
        for inc, tag in items:
            m = re.search(r"<%s\b.*?</%s>" % (tag, tag), t, re.S)
            want = m.group(0)
            got = B.render(inc, ctx0)
            assert got == want, (name, inc, "\n" + got + "\n" + want)
            t = t[:m.start()] + inc + t[m.end():]
        assert "<header" not in t and "<footer" not in t, name
        templates[name] = t
    for name, (pg, prefix) in PAGES.items():
        templates[name] = take_sentences(templates[name], prefix, table)
    for key, entry in table.items():
        assert "{{" not in entry.get("vi", "") + entry.get("en", ""), key
    table.update(pstrings)
    # self-check before the planned number edits: same bytes as the old pages, apart from head/scripts
    ctx = dict(ctx0, strings=table)
    for name, (pg, prefix) in PAGES.items():
        got = re.sub(r' data-en="[^"]*"', "", B.render(templates[name], ctx))   # og in English (Function, ?lang=en)
        want = old[name]
        want = re.sub(r"<style>.*?</style></head>", '<link rel="stylesheet" href="site.css"></head>', want, count=1, flags=re.S)
        want = want.replace('<html lang="vi" data-palette="cl">', '<html lang="vi" data-palette="cl" data-pg="%s">' % pg, 1)
        want = want.replace("<style>%s</style>" % css["gate"], "", 1)
        want = want.replace('<script src="gate.js" defer></script>', "").replace('<script src="price.js" defer></script>', "")
        assert got == want, (name, _first_diff(got, want))
    apply_number_edits(table, templates)
    (SRC / "pages").mkdir(parents=True, exist_ok=True)
    (SRC / "js").mkdir(parents=True, exist_ok=True)
    for name, t in templates.items():
        (SRC / "pages" / name).write_text(t, encoding="utf-8", newline="")
    for jname, body in js.items():
        (SRC / "js" / (jname + ".js")).write_text(body, encoding="utf-8", newline="")
    (SRC / "site.css").write_text(site_css(css["home"], css["legal"], css["gate"]), encoding="utf-8", newline="")
    (SRC / "strings.json").write_text(json.dumps(table, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
    print("pages", len(templates), "| sentences", len(table), "| scripts", len(js))


def _first_diff(a, b):
    k = 0
    while k < min(len(a), len(b)) and a[k] == b[k]:
        k += 1
    return k, a[max(0, k - 80):k + 80], b[max(0, k - 80):k + 80]


if __name__ == "__main__":
    main(sys.argv[1])
