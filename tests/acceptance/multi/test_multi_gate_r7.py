"""MULTI gate round 7 (owner 24/10, narrow round): deciding tests written by the gate.

Owner ruling 24/10 for round 7:
  (a) delete the dead code: shareListing in pages-listings.js (no caller left since the card
      "Chia sẻ" button starts the multi-pick) and the part after return; in send() of the
      "Căn phù hợp với khách" page in pages-more.js;
  (b) the review screen send and the no-client send open the tier prompt (UI.isTier /
      UI.tierPrompt: "Cần gói Pro" / "Xem các gói") on a 402 tier_required, as main's send
      paths did (main: pages-listings.js shareListing sheet, pages-more.js showSendErr card);
  (c) the two ERR1 site cases moved by the gate in round 6 stay (tests/test_err1_clean_sites.py).

The tier tests run the real pages in node through tests/err1_site_driver.py (the ERR1-CLEAN
guard driver: real api2.js, ui2.js and page files, fake fetch, DOM and Telegram); they read
what the broker sees, not the JS source. The dead-code test walks the JS of the two named
functions with a small scanner that skips strings and comments.

Written as strict xfail for round 7 (red by AssertionError on the round 6 code); the marks were removed in gate round 8, when all cases passed. The copy criterion of tests/acceptance/send_share_link/test_send_share_link_gate_r2.py (the message is copied when it cannot be shared, B5/B8) lives here now: that file ran the old shareLink, which no send path calls any more and round 8 deleted.
"""
import os
import re
import sys

import pytest

TESTS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.dirname(TESTS)
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)

import err1_site_driver as drv  # noqa: E402

TIER_VI = "Tính năng gửi nhiều căn cần gói Premium, anh/chị nâng cấp để dùng tiếp nhé."
TIER_402 = [402, {"error": "tier_required", "error_vi": TIER_VI, "required_tier": "premium"}]

# The script returns what the broker sees: is the upgrade link there, and the page text.
PROBE = """
const link = h.$('[data-go="/profile/upgrade"]');
return JSON.stringify({ link: !!link, title: h.text(), toast: h.toast() });
"""

CASES = [
    {"id": "review_402",
     "replies": {"POST /api/send/preview": [200, {"text": "Chào chị Lan", "templates": [],
                                                   "listings": [{"id": "L1", "title": "Căn 1PN"}]}],
                 "POST /api/share": TIER_402},
     "script": "h.mount('/send/review', {ids: 'L1', client: 'c1'}); await h.settle();"
               " h.main(); await h.settle();" + PROBE},
    {"id": "no_client_402",
     "replies": {"GET /api/send/clients": [200, {"clients": []}], "POST /api/share": TIER_402},
     "script": "h.mount('/send/clients', {ids: 'L1'}); await h.settle();"
               " h.click('[data-client-none]'); await h.settle();" + PROBE},
]


@pytest.fixture(scope="module")
def seen():
    import json
    out = drv.run_cases(CASES, chunks=1)
    res = {}
    for cid, r in out.items():
        res[cid] = json.loads(r["where"]) if isinstance(r.get("where"), str) else {}
        res[cid]["calls"] = r.get("calls")
        res[cid]["error"] = r.get("error")
    return res


@pytest.mark.parametrize("cid", ["review_402", "no_client_402"])
def test_402_on_a_send_path_opens_the_tier_prompt(seen, cid):
    s = seen[cid]
    assert not s.get("error"), f"{cid}: the page did not run: {str(s.get('error'))[:200]}"
    assert "POST /api/share" in (s.get("calls") or []), f"{cid}: the send never reached /api/share: {s}"
    # ui2.js tierPrompt: title "Cần gói Premium", server sentence verbatim, link "Xem các gói"
    assert s.get("link"), f"{cid}: no 'Xem các gói' link after a 402; toast={s.get('toast')!r}"
    assert "Cần gói Premium" in s["title"] and TIER_VI in s["title"], f"{cid}: {s['title'][-300:]!r}"


# ------------------------------------------------------------------ dead code
def _strip_js(src):
    """Blank out strings, template literals, regex-free comments; keep braces and length."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == "/" and src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i)); i = j
        elif c == "/" and src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", src[i:j])); i = j
        elif c in "'\"`":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            out.append(c + " " * (j - i - 1) + c); i = j + 1
        else:
            out.append(c); i += 1
    return "".join(out)


def _body(code, start):
    """Text between the brace that opens at or after start and its matching brace."""
    i = code.index("{", start)
    depth = 0
    for j in range(i, len(code)):
        if code[j] == "{":
            depth += 1
        elif code[j] == "}":
            depth -= 1
            if depth == 0:
                return code[i + 1:j]
    raise AssertionError("unbalanced braces")


def _code_after_top_level_return(body):
    depth = 0
    for m in re.finditer(r"[{}]|\breturn\b[^;{}]*;", body):
        t = m.group(0)
        if t == "{":
            depth += 1
        elif t == "}":
            depth -= 1
        elif depth == 0:
            before = body[:m.start()].rstrip()
            if before.endswith(")") or before.endswith("else"):
                continue  # "if (x) return;" is a guarded return, not the end of the function
            return body[m.end():].strip()
    return ""


def _read(rel):
    """(raw source, same source with strings and comments blanked; same offsets)."""
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        raw = fh.read()
    return raw, _strip_js(raw)


def test_client_match_page_send_has_no_code_after_its_return():
    raw, code = _read("webapp/static/v2/pages-more.js")
    route = raw.index("App.route('/clients/:id/matches'")
    send = code.index("function send()", route)
    rest = _code_after_top_level_return(_body(code, send))
    assert rest == "", f"unreachable statements after return; in send(): {rest[:120]!r}"


def test_listing_page_has_no_uncalled_share_listing():
    _raw, code = _read("webapp/static/v2/pages-listings.js")
    declared = len(re.findall(r"\bfunction\s+shareListing\s*\(", code))
    called = len(re.findall(r"(?<!function )\bshareListing\s*\(", code))
    assert declared == 0 or called > 0, "shareListing is declared but nothing calls it"


# ------------------------------------------------------------------ NEW in gate round 7
# Reproduced on the round 7 merge tree (C:\tmp\gm7_probe.py): when the Telegram share box
# cannot open (PF.openTelegramShare returns false: a browser, or a Telegram without
# openTelegramLink), "Gửi cho khách" and "Gửi không chọn khách" record the send on the
# server and then show nothing: no share, no copy, no toast. Main's send paths fell back to
# copying the message (pages-listings.js shareLink, guarded by SENDLINK
# tests/acceptance/send_share_link/test_send_share_link_gate_r2.py, B5/B8); shareLink is
# now uncalled, so that guard tests dead code.
NO_SHARE = ("const copied = []; TrueNestPlatform.openTelegramShare = () => false;"
            " TrueNestPlatform.copyText = t => { copied.push(t); return Promise.resolve(true); };")
SHOW = " return JSON.stringify({ copied: copied, toast: h.toast() });"
FALLBACK = [
    {"id": "review_no_share",
     "replies": {"POST /api/send/preview": [200, {"text": "MSG-TEXT", "templates": [],
                                                   "listings": [{"id": "L1", "title": "Căn 1PN"}]}],
                 "POST /api/share": [200, {"token": "t1", "message": "MSG-TEXT", "url": None,
                                           "client_name": "Lan"}]},
     "script": NO_SHARE + " h.mount('/send/review', {ids: 'L1', client: 'c1'}); await h.settle();"
                          " h.main(); await h.settle();" + SHOW},
    {"id": "no_client_no_share",
     "replies": {"GET /api/send/clients": [200, {"clients": []}],
                 "POST /api/share": [200, {"token": "t1", "message": "MSG-TEXT", "url": None}]},
     "script": NO_SHARE + " h.mount('/send/clients', {ids: 'L1'}); await h.settle();"
                          " h.click('[data-client-none]'); await h.settle();" + SHOW},
]


@pytest.fixture(scope="module")
def fallback():
    import json
    out = {}
    for cid, r in drv.run_cases(FALLBACK, chunks=1).items():
        out[cid] = json.loads(r["where"]) if isinstance(r.get("where"), str) else {"error": r.get("error")}
    return out


@pytest.mark.parametrize("cid", ["review_no_share", "no_client_no_share"])
def test_send_without_share_box_copies_the_message(fallback, cid):
    got = fallback[cid]
    assert not got.get("error"), got
    assert "MSG-TEXT" in (got.get("copied") or []), \
        f"{cid}: the message was neither shared nor copied: {got}"


# ------------------------------------------------------------------ NEW in gate round 8
# Coordinator 24/10: the copy fallback must not fire when the share box did open, and no
# "copied" toast may appear then.
SHARE_OK = ("const copied = [], shared = []; TrueNestPlatform.openTelegramShare = (u, t) => { shared.push(t); return true; };"
            " TrueNestPlatform.copyText = t => { copied.push(t); return Promise.resolve(true); };")
SHOW_OK = " return JSON.stringify({ copied: copied, shared: shared, toast: h.toast() });"
OPENED = [
    {"id": "review_shared", "replies": FALLBACK[0]["replies"],
     "script": SHARE_OK + " h.mount('/send/review', {ids: 'L1', client: 'c1'}); await h.settle();"
                          " h.main(); await h.settle();" + SHOW_OK},
    {"id": "no_client_shared", "replies": FALLBACK[1]["replies"],
     "script": SHARE_OK + " h.mount('/send/clients', {ids: 'L1'}); await h.settle();"
                          " h.click('[data-client-none]'); await h.settle();" + SHOW_OK},
]


@pytest.fixture(scope="module")
def opened():
    import json
    out = {}
    for cid, r in drv.run_cases(OPENED, chunks=1).items():
        out[cid] = json.loads(r["where"]) if isinstance(r.get("where"), str) else {"error": r.get("error")}
    return out


@pytest.mark.parametrize("cid", ["review_shared", "no_client_shared"])
def test_send_with_share_box_does_not_copy(opened, cid):
    got = opened[cid]
    assert not got.get("error"), got
    assert got.get("shared") == ["MSG-TEXT"], f"{cid}: the share box did not get the message: {got}"
    assert got.get("copied") == [], f"{cid}: copied although the share box opened: {got}"
    assert "sao chép" not in (got.get("toast") or "").lower(), f"{cid}: copy toast after a share: {got}"
