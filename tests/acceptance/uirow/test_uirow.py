"""UIROW acceptance, round 0 (Claude Opus, 08/11/2026; rule R21: the coder must not edit this folder).
Spec: .coord/uirow/spec.md. Base main b34f516. Owner decisions 08/11 (Khanh), points 1-5 of the spec.
Real path: headless Chromium against the real server on a temp DB (uirow_harness.py), 430 and 390 px,
dark and light, with Telegram insets 59+48 and without. One sweep per configuration measures every
route once; each test asserts one decision over the whole sweep and lists every offending screen.
Set UIROW_DUMP=<folder> to write each sweep as JSON (debug only, never changes a verdict).
"""
import json
import os
import pathlib
import re

import pytest

pytest.importorskip("playwright.sync_api")

pytestmark = pytest.mark.xdist_group("uirow")

from uirow_harness import CONFIGS, ROUTES, Site, dump  # noqa: E402

TOL = 0.5
MIN_ROW = 52.0
ROOT = pathlib.Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
IDS = [f"{w}-{s}-{i}" for (w, s, i) in CONFIGS]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    s = Site(tmp_path_factory.mktemp("uirow"))
    yield s
    s.close()


_SWEEPS = {}


def _dump_sweep(cfg, sw):
    out = os.environ.get("UIROW_DUMP")
    if out:
        pathlib.Path(out).mkdir(parents=True, exist_ok=True)
        (pathlib.Path(out) / ("sweep-%s-%s-%s.json" % cfg)).write_text(
            json.dumps(sw, ensure_ascii=False, indent=1), encoding="utf-8")


@pytest.fixture(scope="module")
def sweeps(site, request):
    """One sweep per configuration, measured once per module. When this module runs with its whole
    parametrized set (more than 10 tests selected), the 8 configurations are swept together in threads on
    the first request (wall time ~1/4); a run of a few tests sweeps only the configuration it asks for.
    Set UIROW_SERIAL=1 to force the old one-by-one sweeps. With pytest-xdist use --dist loadgroup (the module
    carries one xdist_group) so a single worker owns the sweeps."""
    selected = [i for i in request.session.items if i.module is request.module]
    together = len(selected) > 10 and not os.environ.get("UIROW_SERIAL")

    def get(cfg):
        if cfg not in _SWEEPS:
            if together:
                todo = [c for c in CONFIGS if c not in _SWEEPS]
                _SWEEPS.update(site.sweep_many(todo))
            else:
                _SWEEPS[cfg] = site.sweep(*cfg)
            for c in CONFIGS:
                if c in _SWEEPS:
                    _dump_sweep(c, _SWEEPS[c])
        return _SWEEPS[cfg]
    return get


def loaded(sw):
    """Every route must load (a broken screen is a failure, never a silent skip)."""
    bad = {p: v.get("err") or "still loading" for p, v in sw.items() if v.get("err") or v.get("busy")}
    assert not bad, "screens failed to load: " + dump(bad)
    return sw


# ============================================================ 1. header title visible (spec 2.1)
@pytest.mark.parametrize("cfg", CONFIGS, ids=IDS)
def test_header_title_is_the_topmost_element_on_every_screen(sweeps, cfg):
    sw = loaded(sweeps(cfg))
    bad = {}
    for path, v in sw.items():
        hd = v.get("hdr")
        if not hd:
            bad[path] = "no [data-page-header]"
        elif not hd["hitInTitle"]:
            bad[path] = "title covered by " + str(hd["hit"])
        elif hd["tbox"] is None or hd["tbox"]["w"] <= 0 or hd["tbox"]["h"] <= 0:
            bad[path] = "title has no box"
    assert not bad, f"{cfg}: header title not visible on {len(bad)}/{len(sw)} screens: " + dump(bad)


@pytest.mark.parametrize("cfg", CONFIGS, ids=IDS)
def test_header_title_colour_differs_from_background(sweeps, cfg):
    """A title painted in the background colour is as invisible as a covered one."""
    sw = loaded(sweeps(cfg))
    bad = {p: v["hdr"]["color"] for p, v in sw.items() if v.get("hdr") and v["hdr"]["color"] in ("", "rgba(0, 0, 0, 0)")}
    assert not bad, dump(bad)


# ============================================================ 2. hub header "TrueNest" (spec 2.2)
@pytest.mark.parametrize("cfg", CONFIGS, ids=IDS)
def test_hub_has_truenest_header_like_every_other_screen(sweeps, cfg):
    sw = loaded(sweeps(cfg))
    hub, ref = sw["/"], sw["/settings"]
    hd, rh = hub.get("hdr"), ref.get("hdr")
    assert rh, "reference /settings lost its header"
    assert hd, f"{cfg}: hub '/' has no [data-page-header] (router.js:55,62 exception still on)"
    assert hd["txt"] == "TrueNest", f"hub header text {hd['txt']!r}"
    assert hd["count"] == 1 and hd["first"], f"hub header must be the single first child of the view: {dump(hd)}"
    assert hd["hasTitleClass"], "hub title must use .tn-page-header__title like the other screens"
    for k in ("hh", "tfs", "tfw", "tff", "color"):
        assert hd[k] == rh[k], f"{cfg}: hub header {k}={hd[k]!r}, other screens {rh[k]!r}"
    assert not hub["noHeaderClass"], "hub view still has view--no-header"


def test_hub_still_fits_one_screen_with_its_header(sweeps):
    """CLAUDE.md: hub = Today + Clients + five navigation rows on one screen (390x844, insets on)."""
    sw = loaded(sweeps((390, "dark", "inset")))
    hub = sw["/"]
    assert hub["lastNavBottom"] is not None, "hub navigation rows not found"
    assert hub["lastNavBottom"] <= hub["vh"] + TOL, f"last navigation row ends at {hub['lastNavBottom']} > {hub['vh']}"


# ============================================================ 3. menu rows >= 52 (spec 2.3)
@pytest.mark.parametrize("cfg", CONFIGS, ids=IDS)
def test_menu_rows_are_at_least_52_and_one_line_rows_exactly_52(sweeps, cfg):
    sw = loaded(sweeps(cfg))
    bad, seen = [], 0
    for path, v in sw.items():
        for r in v["rows"]:
            seen += 1
            if r["h"] < MIN_ROW - TOL:
                bad.append((path, r["cls"], r["txt"], r["h"], "L%d" % r["lines"], "< 52"))
            elif r["lines"] <= 1 and r["tall"] <= MIN_ROW - 12 and abs(r["h"] - MIN_ROW) > TOL:
                bad.append((path, r["cls"], r["txt"], r["h"], "L%d" % r["lines"], "one line must be 52"))
    assert seen >= 60, f"only {seen} in-scope rows measured; the seed or the selectors broke"
    assert not bad, f"{cfg}: {len(bad)}/{seen} rows wrong: " + dump(bad)


@pytest.mark.parametrize("cfg", CONFIGS, ids=IDS)
def test_menu_rows_never_clip_their_text(sweeps, cfg):
    sw = loaded(sweeps(cfg))
    bad = []
    for path, v in sw.items():
        for r in v["rows"]:
            if r["sh"] > r["cl"] + 1 or r["textOut"] or r["lbOver"] > 1:
                bad.append((path, r["cls"], r["txt"], r["h"], r["sh"], r["textOut"], r["lbOver"]))
    assert not bad, f"{cfg}: text cut in {len(bad)} rows: " + dump(bad)


LONG_CASES = [("/", ".tn-row--nav"), ("/settings", ".tn-row"), ("/admin/broker", ".adm-row--single"),
              ("/profile", ".tn-row")]


@pytest.mark.parametrize("path,sel", LONG_CASES, ids=[p + " " + s for p, s in LONG_CASES])
def test_long_label_makes_the_row_taller_not_cut(site, path, sel):
    got = site.long_label(390, "dark", "inset", path, sel)
    assert got, f"{path}: no {sel} row with a label"
    assert got["h"] > MIN_ROW + 10, f"{path} {sel}: 3-line label but row stays {got['h']}: {dump(got)}"
    assert got["textBottom"] <= got["h"] + TOL and got["textTop"] >= -TOL, f"{path}: text outside the row {dump(got)}"
    assert got["sh"] <= got["cl"] + 1 and got["lbOver"] <= 1, f"{path}: content overflows the row {dump(got)}"


def test_no_fixed_52_height_left_on_menu_rows():
    """Point 3: min-height only; the hub's height:52px (app2.css:736) goes."""
    css = "".join(p.read_text(encoding="utf-8") for p in sorted(V2.glob("*.css")))
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    bad = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if re.search(r"\.tn-row\b|\.tn-cr\b|\.adm-row--single", sel) and re.search(r"(?<![-\w])height\s*:\s*\d", body):
            if not re.search(r"\.tn-(lr|who)\b|\.cx-row|\.tn-row--time|\.tn-sel|__|\.tn-th|\.tn-skb", sel):
                bad.append(sel.strip()[:80] + " {" + body.strip()[:60])
    assert not bad, "fixed height on menu rows: " + dump(bad)


# Heights of the rows OUTSIDE the scope on this seed, measured on b34f516 (spec 2.3, regression guard).
OUT_BASE = {"tn-lr": {"mh": "120px", "pt": "14px", "pb": "14px"},
            "cx-row": {"mh": "64px", "pt": "10px", "pb": "10px"},
            "tn-who": {"mh": "64px", "pt": "10px", "pb": "10px"},
            "tn-row--time": {"mh": "56px", "pt": "7px", "pb": "7px"},
            "tn-r": {"mh": "52px", "pt": "8px", "pb": "8px"},
            # Khanh 08/11: the listing-detail fact grid is a data table, not a menu -> keeps 44
            "fact": {"mh": "44px", "pt": "7px", "pb": "7px"}}
# Heights in DOM order per screen, measured on b34f516 with this seed; identical in all 8 configurations.
OUT_HEIGHTS = {("/canxem", "cx-row"): [84], ("/listings", "tn-lr"): [120, 120, 120, 120],
               ("/listings/<id>", "tn-r"): [52, 56, 52, 52, 52, 56], ("/clients/<id>", "tn-row--time"): [56],
               ("/clients/<id>/matches", "tn-who"): [72], ("/listings/<id>", "fact"): [44] * 11}


@pytest.mark.parametrize("cfg", CONFIGS, ids=IDS)
def test_rows_outside_scope_keep_their_height(sweeps, cfg):
    sw = loaded(sweeps(cfg))
    kinds, bad, got = set(), [], {}
    for path, v in sw.items():
        tpl = re.sub(r"(tg|cli):[0-9a-f]+", "<id>", path)
        for r in v["outRows"]:
            kinds.add(r["kind"])
            got.setdefault((tpl, r["kind"]), []).append(r["h"])
            base = OUT_BASE[r["kind"]]
            for k in ("mh", "pt", "pb"):
                if r[k] != base[k]:
                    bad.append((path, r["kind"], k, r[k], base[k]))
    assert kinds >= set(OUT_BASE), f"out-of-scope kinds not seen on this seed: {set(OUT_BASE) - kinds}"
    for key, want in OUT_HEIGHTS.items():
        have = got.get(key, [])
        if len(have) != len(want) or any(abs(a - b) > TOL for a, b in zip(have, want)):
            bad.append((key, "heights", have, want))
    assert not bad, f"{cfg}: rows outside UIROW changed: " + dump(bad)


# ============================================================ 4. one section title style (spec 2.4)
@pytest.mark.parametrize("cfg", CONFIGS, ids=IDS)
def test_every_section_title_is_16_600_main_text_colour(sweeps, cfg):
    sw = loaded(sweeps(cfg))
    bad, seen = [], 0
    for path, v in sw.items():
        for s in v["secs"]:
            seen += 1
            if (s["fs"], s["fw"], s["color"]) != ("16px", "600", v["secToken"]):
                bad.append((path, s["txt"], s["fs"], s["fw"], s["color"], "want 16px/600/" + v["secToken"]))
    assert seen >= 20, f"only {seen} section titles measured"
    hub = [s for s in sw["/"]["secs"]]
    assert len(hub) >= 2, "hub section titles (Hôm nay, Khách cần căn, Quản lý) not found"
    fams = {s["ff"] for v in sw.values() for s in v["secs"]}
    assert len(fams) == 1, f"section titles use several font families: {fams}"
    assert not bad, f"{cfg}: {len(bad)}/{seen} section titles differ: " + dump(bad)


# ============================================================ 5. CLAUDE.md rules kept (spec 2.5)
UI_FILES = [p for p in sorted(V2.glob("*")) if p.suffix in (".css", ".js", ".html") and p.name != "tokens.css"]


def test_no_hex_colour_outside_tokens():
    bad = []
    for p in UI_FILES:
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"#[0-9a-fA-F]{3,6}\b", line):
                bad.append(f"{p.name}:{i}: {line.strip()[:80]}")
    assert not bad, "hex colour outside tokens.css: " + dump(bad)


def test_no_tab_bar_fab_or_drawn_back_button():
    src = "\n".join(p.read_text(encoding="utf-8") for p in UI_FILES)
    for word in ("tabbar", "tab-bar", "bottom-nav", "bottomnav", "fab"):
        assert not re.search(r"class=[\"'][^\"']*\b%s\b" % word, src) and not re.search(r"\.%s\b" % word, src), word


@pytest.mark.parametrize("cfg", [CONFIGS[0], CONFIGS[-1]], ids=[IDS[0], IDS[-1]])
def test_telegram_back_button_not_a_drawn_crumb(sweeps, cfg):
    sw = loaded(sweeps(cfg))
    crumbs = {p: v["crumbs"] for p, v in sw.items() if v["crumbs"]}
    assert not crumbs, "drawn back crumb inside Telegram: " + dump(crumbs)
    assert sw["/"]["backVisible"] is False, "Telegram BackButton must stay hidden on the hub"
    assert sw["/settings"]["backVisible"] is True, "Telegram BackButton must show on a sub page"


def test_route_list_matches_spec():
    assert len(ROUTES) == 29 and "/me" not in ROUTES
