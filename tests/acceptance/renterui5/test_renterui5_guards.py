"""RENTERUI5 guards (Opus round 0, 09/11/2026). Rule R21: Codex must not edit this file.

NOT xfail: they hold today and must stay green after RENTERUI5 (R25 keep main, lane scope). Each is proven able to fail
by a mutation in MUTATIONS.md. BASE = the branch start (lane 2 code c6e81c8): these guards protect THIS branch; after the
merge into main they are retired with the lane's other scope guards (G12).
"""
import ast
import subprocess
from urllib.parse import urlparse

import pytest

from rui5_harness import ROOT, V2, booked
from rui5_harness import app, phone, rw  # noqa: F401  (fixtures)

# branch start after rebase onto main (coordinator 09/11)
_BASE_RESULT = subprocess.run(["git", "merge-base", "HEAD", "main"], cwd=str(ROOT), capture_output=True, text=True)
BASE = _BASE_RESULT.stdout.strip()
assert BASE, "no merge-base with main"
LANE5_SCHEDULE = {"contacts_page", "_contact_home_titles"}
OTHER_LANES = ["webapp/static/v2/pages-offers.js", "webapp/static/v2/pages-schedule.js", "webapp/static/v2/schedule.css",
               "webapp/static/v2/tokens.css", "webapp/static/v2/app2.css", "webapp/static/v2/pages-kho.js",
               "webapp/static/v2/pages-request.js", "webapp/api.py", "share.py", "renter/renter_offers.py",
               "renter/renter_rules.py", "renter_ended.py"]
SCREEN_FILES = ("pages-contacts.js", "pages-kept.js", "pages-me.js")


def _lane_base():
    return BASE


def _only_on_lane5():
    """Lane isolation guards protect the renterui5 branch only (landed on main a5dfedd, coordinator 10/11); on other
    branches the merge-base diff lists their own deliberate edits."""
    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(ROOT), capture_output=True,
                            text=True).stdout.strip()
    if branch != "renterui5":
        pytest.skip("lane 5 isolation guard only applies on the renterui5 branch")


def _show(path):
    out = subprocess.run(["git", "show", f"{BASE}:{path}"], cwd=str(ROOT), capture_output=True, check=True)
    return out.stdout.decode("utf-8")


def _serve_base(name):
    body = _show("webapp/static/v2/" + name)
    state = {"on": True}

    def hook(route):
        if state["on"] and urlparse(route.request.url).path.endswith("/static/v2/" + name):
            route.fulfill(status=200, body=body, content_type="application/javascript; charset=utf-8")
            return True
        return False
    hook.state = state
    return hook


def _functions(source):
    tree = ast.parse(source)
    return {n.name: ast.dump(n) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


@pytest.mark.parametrize("path,selector", [("/v2/me", "[data-me-page][data-me-state='ready']"),
                                           ("/v2/history/{rid}", "[data-history-page]")])
def test_r25_hub_and_history_markup_identical_to_the_branch_start(app, rw, phone, path, selector):
    """Lane 5 edits pages-me.js for /me/privacy only: the hub and /history render exactly as at BASE."""
    _only_on_lane5()
    s = booked(app, rw)
    url = path.format(rid=s.rid)

    def grab(p):
        p.page.goto(p.base + url, wait_until="domcontentloaded")
        p.wait(selector)
        p.page.wait_for_load_state("networkidle")
        return p.page.locator(selector.split("[data-me-state")[0].split(" ")[0]).first.evaluate("el => el.outerHTML")
    hook = _serve_base("pages-me.js")
    p = phone(hook=hook)
    old = grab(p)
    hook.state["on"] = False
    new = grab(p)
    assert new == old, f"{url} changed"


def test_r25_schedule_functions_of_other_lanes_unchanged():
    """renter_schedule.py is shared with lane 4 (booked_page, schedule_page): lane 5 edits contacts_page and
    _contact_home_titles only (spec section 2)."""
    _only_on_lane5()
    old =_functions(_show("renter/renter_schedule.py"))
    new = _functions((ROOT / "renter/renter_schedule.py").read_text(encoding="utf-8"))
    changed = sorted(n for n in old if n not in LANE5_SCHEDULE and new.get(n) != old[n])
    assert changed == [], changed


def test_renter_text_only_gains_lines():
    """Spec section 5: new keys only; no existing line of renter_text.py changes or disappears."""
    _only_on_lane5()
    old = _show("renter/renter_text.py").splitlines()
    new = (ROOT / "renter/renter_text.py").read_text(encoding="utf-8").splitlines()
    pos, missing = 0, []
    for line in old:
        try:
            pos = new.index(line, pos) + 1
        except ValueError:
            missing.append(line)
    assert missing == [], missing[:5]


def test_other_lanes_files_unchanged():
    _only_on_lane5()
    out = subprocess.run(["git", "diff", "--name-only", _lane_base(), "--", *OTHER_LANES], cwd=str(ROOT), capture_output=True,
                         text=True, check=True)
    assert [x for x in out.stdout.splitlines() if x.strip()] == []


@pytest.mark.parametrize("name", SCREEN_FILES)
def test_layers_in_the_screen_files(name):
    """Rule 8: screen files never call fetch, read window.Telegram or location."""
    text = (V2 / name).read_text(encoding="utf-8")
    for word in ("fetch(", "window.Telegram", "location.search", "location.href", "location.pathname"):
        assert word not in text, (name, word)
