"""UIPOLISH5 acceptance, round 0 (written by Claude Sonnet; rule R21: Codex must not edit it).

Spec: .coord/uipolish5/_task_uipolish5.md. Base: main 9ed0e4d. UI review 30/10, items 8, 9.
Real path: the real single page app in headless Chromium (390 x 844) against the real server,
stub Telegram.WebApp, temp DB (harness of tests/acceptance/multi); HTTP API through the real server;
bot text through the real bot functions with a fake bot. Behaviour, numbers, geometry, never whole
sentences (G10): only the owner-decided keywords and slots are asserted as text.

Parts: A one "listed" set (API, score, bot) / B donut legend adds up / C reputation block /
D matches screen / E card title.

Guard tests (green on main 9ed0e4d on purpose, they protect what must NOT change):
  test_bot_picker_keeps_priced_label_for_same_name, test_send_item_title_keeps_old_label,
  test_notify_still_prints_numbers_when_scores_exist, test_status_groups_never_count_deleted,
  test_listed_group_matches_main_when_no_drafts.

RESULT ON main 8802f90 (re-run after the spec gaps): 35 tests = 29 red + 6 green (5 guards + test_no_penalty_line_without_false_reports, green only because the line does not exist yet).
(listed_count absent, drafts counted, no legend group, no h1, 12 not 9, select all picks 12, title with price, no title_plain), not a setup error.
"""
import asyncio
import os
import pathlib
import re
import sys
import tempfile
import unicodedata

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="uipolish5_"), "t.db"))

import pytest  # noqa: E402


def _find_root():
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "bot.py").exists() and (parent / "locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))

import db  # noqa: E402
import api  # noqa: E402
import utils  # noqa: E402
import feat_notify  # noqa: E402
from db import listing_rules, send_rules, vntime  # noqa: E402
from mt_harness import Harness, Mini, VIEW, buttons  # noqa: E402

pytest.importorskip("playwright.sync_api")


# ------------------------------------------------------------------ helpers
def fold(t):
    t = (t or "").lower().replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker):
        m = Mini(h, broker)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def load(m, path, ready):
    m.open(path)
    try:
        m.page.wait_for_selector(VIEW + " " + ready, state="visible", timeout=6000)
    except Exception as exc:  # noqa: BLE001 - absence is an assertion
        raise AssertionError(f"{path}: {ready!r} never appeared (path now {m.path()})") from exc
    m.settle(300)


def weak_listing(uid, status):
    """A low-quality listing (no photo, almost no fields): it drags a score down if it is counted."""
    return db.create_listing(uid, status=status, photo_file_ids=[], raw_text="can ho",
                             parsed={"district": "Sơn Trà"}, missing_fields=["price_vnd"])


def make_status_mix(h, uid, mix):
    ids = {}
    for status, n in mix.items():
        for i in range(n):
            if status in ("draft", "pending_info"):
                ids.setdefault(status, []).append(weak_listing(uid, status))
            else:
                ids.setdefault(status, []).append(h.listing(uid, f"{status[:3].upper()}{i}", status=status))
    return ids


def jget(h, path, uid):
    code, body = h.web("GET", path, None, uid)
    assert code == 200, f"GET {path} -> {code}: {body}"
    return body


def tap(m, locator):
    locator.first.evaluate("e => e.click()")
    m.settle(250)


# ------------------------------------------------------------------ A. one listed set
MIX_A = {"submitted": 2, "uncertain": 1, "draft": 1, "pending_info": 1, "rented": 1}


def test_profile_listed_today_and_open_group_are_one_number(h):
    me = h.broker(8101)
    make_status_mix(h, me, MIX_A)
    prof = jget(h, "/api/profile", me)
    today = jget(h, "/api/today", me)
    counts = today["status_counts"]
    open_group = sum(counts.get(s, 0) for s in ("submitted", "uncertain", "active"))
    assert open_group == 3, f"setup: expected 3 in the open group, got {counts}"
    assert today.get("listed_count") == open_group, f"/api/today listed_count {today.get('listed_count')} != open group {open_group}"
    assert prof["stats"]["active_listings"] == open_group, \
        f"profile active_listings {prof['stats']['active_listings']} != open group {open_group} (drafts / pending must not count)"
    assert prof["stats"]["total_listings"] == 6


def test_active_status_counts_as_listed_everywhere(h):
    me = h.broker(8102)
    make_status_mix(h, me, {"submitted": 1, "active": 2, "draft": 1})
    prof = jget(h, "/api/profile", me)
    today = jget(h, "/api/today", me)
    assert today.get("listed_count") == 3
    assert prof["stats"]["active_listings"] == 3


def test_listed_group_matches_main_when_no_drafts(h):
    """Guard: with only submitted + uncertain + rented the two screens already agree on main."""
    me = h.broker(8103)
    make_status_mix(h, me, {"submitted": 3, "uncertain": 1, "rented": 2})
    prof = jget(h, "/api/profile", me)
    counts = jget(h, "/api/today", me)["status_counts"]
    assert prof["stats"]["active_listings"] == counts["submitted"] + counts["uncertain"] == 4


def test_draft_and_pending_do_not_change_the_score(h):
    me = h.broker(8104)
    h.listings(me, 4)
    before = utils.broker_profile_score(me)
    assert before["score"] is not None
    for i in range(2):
        weak_listing(me, "draft")
    weak_listing(me, "pending_info")
    after = utils.broker_profile_score(me)
    assert after["score"] == before["score"], f"drafts changed the score {before['score']} -> {after['score']}"
    assert after["completeness"] == before["completeness"] and after["freshness"] == before["freshness"]
    assert after["active_listings"] == before["active_listings"] == 4


def test_only_drafts_means_no_score(h):
    me = h.broker(8105)
    weak_listing(me, "draft")
    weak_listing(me, "pending_info")
    got = utils.broker_profile_score(me)
    assert got["score"] is None, f"a broker with only drafts must have no score, got {got['score']}"
    assert got["active_listings"] == 0 and got["total_listings"] == 2
    assert jget(h, "/api/profile", me)["score"] is None


def test_bot_profile_text_has_same_score_and_count_as_web(h):
    me = h.broker(8106)
    h.listings(me, 3)
    h.listing(me, "UNC", status="uncertain")
    weak_listing(me, "draft")
    weak_listing(me, "pending_info")
    h.listing(me, "RNT", status="rented")
    web = jget(h, "/api/profile", me)
    text = utils.profile_score_text(me)
    m_score = re.search(r"Điểm uy tín:\s*(?:<b>)?\s*(\d+)\s*/\s*100", text)
    assert m_score, f"bot profile text shows no numeric score: {text!r}"
    assert int(m_score.group(1)) == web["score"], f"bot {m_score.group(1)} != web {web['score']}"
    m_cnt = re.search(r"Tin đang hoạt động:\s*(\d+)\s*/\s*(\d+)", text)
    assert m_cnt, f"bot profile text shows no listed count: {text!r}"
    assert (int(m_cnt.group(1)), int(m_cnt.group(2))) == (web["stats"]["active_listings"], web["stats"]["total_listings"]) == (4, 7)


def test_bot_profile_drafts_only_shows_no_score_like_web(h):
    me = h.broker(8107)
    weak_listing(me, "draft")
    text = utils.profile_score_text(me)
    assert not re.search(r"Điểm uy tín:\s*(?:<b>)?\s*\d+\s*/\s*100", text), f"drafts-only broker got a number: {text!r}"
    assert "None" not in text


@pytest.mark.parametrize("which", ["amenity", "refresh"])
def test_penalty_message_prints_dash_not_None_when_no_score(h, which):
    me = h.broker(8108)
    weak_listing(me, "draft")
    lid = h.listing(me, "RNT", status="rented")
    ctx = h.ctx(me)
    if which == "amenity":
        res = asyncio.run(feat_notify.penalize_false_amenity(ctx, lid))
    else:
        res = asyncio.run(feat_notify.penalize_false_refresh(ctx, lid))
    assert res, "the penalty pipeline did nothing"
    msgs = [t for t in h.texts(me) if "uy tín" in t]
    assert msgs, "no reputation warning was sent"
    line = next(ln for t in msgs for ln in t.splitlines() if ln.strip().startswith("Điểm uy tín:"))
    assert "None" not in "\n".join(msgs), f"word None leaked into the message: {line!r}"
    assert "—" in line, f"no em dash for a missing score: {line!r}"


def test_notify_false_refresh_prints_dash_for_missing_scores(h):
    me = h.broker(8109)
    asyncio.run(feat_notify.notify_false_refresh(h.ctx(me), me, "Tin thử", None, None, 1))
    text = "\n".join(h.texts(me))
    assert text, "no message sent"
    assert "None" not in text and "—" in text, text


def test_notify_still_prints_numbers_when_scores_exist(h):
    """Guard: only a missing score becomes a dash."""
    me = h.broker(8110)
    asyncio.run(feat_notify.notify_false_refresh(h.ctx(me), me, "Tin thử", 80, 70, 1))
    text = "\n".join(h.texts(me))
    assert "80" in text and "70" in text and "None" not in text, text


# ------------------------------------------------------------------ B. donut legend adds up
LEGEND_JS = r"""() => {
  const v = document.querySelector('.view:not([hidden])');
  const dn = v && v.querySelector('.tn-dn');
  if (!dn) return null;
  const card = dn.closest('.tn-chart') || dn.parentElement.parentElement;
  const items = Array.from(card.querySelectorAll('.tn-lg')).map((e) => {
    const b = e.querySelector('b'); const val = b ? b.innerText.trim() : '';
    return {value: Number(val.replace(/[^0-9]/g, '')), raw: val, label: (e.innerText || '').replace(val, '').trim()};
  });
  return {center: Number((dn.textContent || '').replace(/[^0-9]/g, '')), items: items};
}"""

GROUPS = {   # statuses of each owner group (spec B). deleted is never created here.
    "con trong": ("submitted", "uncertain", "active"),
    "dang chot": ("negotiating", "deposited"),
    "da thue": ("rented",),
    "chua dang": ("draft", "pending_info"),
    "het han": ("expired",),
}
COMBOS = {
    "drafts_and_pending_with_rented": {"submitted": 2, "draft": 1, "pending_info": 1, "rented": 1},
    "negotiating_deposited_expired": {"submitted": 1, "uncertain": 1, "negotiating": 1, "deposited": 1, "expired": 2},
    "drafts_only": {"draft": 3},
    "expired_and_rented_only": {"expired": 1, "rented": 1},
    "every_status_once": {"submitted": 1, "uncertain": 1, "active": 1, "negotiating": 1, "deposited": 1,
                          "rented": 1, "expired": 1, "draft": 1, "pending_info": 1},
}


@pytest.mark.parametrize("name", list(COMBOS))
def test_dashboard_legend_adds_up_to_centre(h, mini, name):
    mix = COMBOS[name]
    me = h.broker(8200 + list(COMBOS).index(name))
    make_status_mix(h, me, mix)
    m = mini(me)
    load(m, "/dashboard", ".tn-dn")
    got = m.page.evaluate(LEGEND_JS)
    total = sum(mix.values())
    assert got["center"] == total, f"centre shows {got['center']}, listings are {total}"
    assert got["items"], "no legend"
    assert sum(i["value"] for i in got["items"]) == got["center"], f"legend {got['items']} does not add up to centre {got['center']}"
    expected = {k: sum(mix.get(s, 0) for s in sts) for k, sts in GROUPS.items()}
    expected = {k: v for k, v in expected.items() if v}
    shown = {}
    for it in got["items"]:
        key = next((k for k in GROUPS if k in fold(it["label"])), None)
        assert key, f"legend row with an unknown label: {it}"
        shown[key] = it["value"]
    assert shown == expected, f"legend groups {shown} != expected {expected}"
    assert all(i["value"] > 0 for i in got["items"]), f"a zero group is shown: {got['items']}"


def test_status_groups_never_count_deleted(h):
    """Guard: a deleted listing is in no count at all."""
    me = h.broker(8210)
    h.listing(me, "DEL", status="submitted")
    lid = h.listing(me, "DEL2", status="submitted")
    db.set_listing_status(lid, "deleted")
    today = jget(h, "/api/today", me)
    assert "deleted" not in today["status_counts"]
    assert today["counts"]["listings"] == 1


# ------------------------------------------------------------------ C. reputation block
LG2_JS = r"""() => Array.from(document.querySelectorAll('.view:not([hidden]) .tn-lg2 > span')).map((e) => e.innerText.trim())"""


def test_reputation_bars_show_the_weights(h, mini):
    me = h.broker(8301)
    h.listings(me, 3)
    m = mini(me)
    load(m, "/profile", ".tn-lg2")
    labels = m.page.evaluate(LG2_JS)
    assert len(labels) == 2, f"expected the two reputation bars, got {labels}"
    assert "60%" in labels[0] and "40%" in labels[1], f"bar labels do not carry the weights: {labels}"


def _penalty_lines(m):
    return re.findall(r"Trừ\s+(\d+)\s+điểm", m.text())


@pytest.mark.parametrize("reports", [1, 2, 3, 12])   # 12: the score is clamped at 0, N is still reports x 10
def test_penalty_line_shows_ten_points_per_report(h, mini, reports):
    me = h.broker(8310 + reports)
    ids = h.listings(me, 3)
    for _ in range(reports):
        assert db.flag_false_refresh(ids[0])
    assert jget(h, "/api/profile", me)["false_refresh_reports"] == reports
    m = mini(me)
    load(m, "/profile", ".tn-lg2")
    found = _penalty_lines(m)
    assert found == [str(reports * 10)], f"penalty line shows {found}, expected {reports * 10}"


def test_no_penalty_line_without_false_reports(h, mini):
    me = h.broker(8320)
    h.listings(me, 3)
    m = mini(me)
    load(m, "/profile", ".tn-lg2")
    assert not _penalty_lines(m), "a penalty line is shown although there is no false report"
    assert "Trừ" not in m.text()


# ------------------------------------------------------------------ D. matches screen
def _matches_setup(h, name="Hồng Nhung", n_match=9, n_other=3):
    me = h.broker(8400 + (hash(name) % 50))
    h.listings(me, n_match)
    for i in range(n_other):
        h.listing(me, f"HC{i}", district="Hải Châu", bedrooms=3.0, price=20_000_000.0 + i * 100_000)
    cid = h.client(me, name)
    opts = send_rules.send_listing_options(me, cid)
    assert opts["ok"] and opts["matched_count"] == n_match and len(opts["items"]) == n_match + n_other, \
        f"setup: unexpected inventory {opts.get('matched_count')} / {len(opts.get('items', []))}"
    matched = [i["id"] for i in opts["items"] if i["matched"]]
    other = [i["id"] for i in opts["items"] if not i["matched"]]
    return me, cid, matched, other


H2_JS = r"""() => Array.from(document.querySelectorAll('.view:not([hidden]) h2')).map((e) => e.innerText.trim())"""
COUNT_JS = r"""() => { const c = document.querySelector('.view:not([hidden]) .tn-count > span'); return c ? c.innerText.trim() : null; }"""
TILE_JS = r"""() => { const t = Array.from(document.querySelectorAll('.view:not([hidden]) .tn-id__stats > div'))
  .map((d) => ({v: (d.querySelector('b') || {}).innerText, l: (d.querySelector('span') || {}).innerText})); return t; }"""


def test_matches_screen_prints_client_name(h, mini):
    me, cid, _, _ = _matches_setup(h, "Hồng Nhung")
    m = mini(me)
    load(m, f"/clients/{cid}/matches", ".tn-id__stats")
    assert m.page.locator(VIEW + " .tn-id__t h1").count() == 1, "no h1 inside the identity card"
    assert m.page.locator(VIEW + " .tn-id__t h1").inner_text().strip() == "Hồng Nhung"


def test_matches_tile_and_count_line_are_one_number_nine(h, mini):
    me, cid, matched, other = _matches_setup(h)
    m = mini(me)
    load(m, f"/clients/{cid}/matches", ".tn-id__stats")
    tiles = m.page.evaluate(TILE_JS)
    tile = next(t for t in tiles if "khớp" in (t["l"] or "") and "cao" not in (t["l"] or ""))
    assert tile["v"].strip() == "9", f"matching tile shows {tile}"
    line = m.page.evaluate(COUNT_JS)
    assert line is not None, "no count line"
    assert re.findall(r"\d+", line) == ["9"], f"count line {line!r} must carry only the number 9"
    assert "phu hop" not in fold(m.text()), "the old wording 'căn phù hợp' is still on the screen"


def test_matches_groups_are_headed_and_other_group_counts_three(h, mini):
    me, cid, matched, other = _matches_setup(h)
    m = mini(me)
    load(m, f"/clients/{cid}/matches", ".tn-id__stats")
    heads = [fold(x) for x in m.page.evaluate(H2_JS)]
    assert any("hop voi khach" in x for x in heads), f"no 'Hợp với khách' group: {heads}"
    rest = [x for x in heads if "tat ca" in x or "con trong" in x]
    assert rest and re.findall(r"\d+", rest[0]) == ["3"], f"the remaining group does not say 3: {heads}"
    groups = m.page.locator(VIEW + " [data-cards]")
    assert groups.count() == 2
    assert groups.nth(0).locator("[data-pick]").count() == 9 and groups.nth(1).locator("[data-pick]").count() == 3


def test_select_all_picks_only_matching_and_toggles_off_keeping_hand_picks(h, mini):
    me, cid, matched, other = _matches_setup(h)
    m = mini(me)
    load(m, f"/clients/{cid}/matches", ".tn-id__stats")
    all_btn = m.page.locator(VIEW + " [data-all]")
    assert all_btn.count() == 1, "no select-all control"
    tap(m, all_btn)
    assert sorted(m.pressed()) == sorted(matched), f"select all picked {len(m.pressed())}, expected exactly the 9 matches"
    sel = [t for t in m.page.evaluate(TILE_JS) if "chọn" in (t["l"] or "")]
    assert sel and sel[0]["v"].strip() == "9"
    tap(m, all_btn)   # again: clears those 9
    assert m.pressed() == [], f"second tap left {m.pressed()}"
    # a hand-picked unmatched listing survives select all / un-select all
    hand = m.page.locator(VIEW + " [data-cards]").nth(1).locator("[data-pick]").first
    hand_id = hand.get_attribute("data-pick")
    assert hand_id in other
    tap(m, hand)
    tap(m, all_btn)
    assert sorted(m.pressed()) == sorted(matched + [hand_id]), f"after select all: {m.pressed()}"
    tap(m, all_btn)
    assert m.pressed() == [hand_id], f"un-select all must keep the hand pick, got {m.pressed()}"


def test_no_match_has_no_select_all_no_count_line_no_match_heading(h, mini):
    me = h.broker(8460)
    for i in range(3):
        h.listing(me, f"HC{i}", district="Hải Châu", bedrooms=3.0, price=20_000_000.0)
    cid = h.client(me, "Lan")
    opts = send_rules.send_listing_options(me, cid)
    assert opts["matched_count"] == 0 and len(opts["items"]) == 3, "setup"
    m = mini(me)
    load(m, f"/clients/{cid}/matches", ".tn-id__stats")
    assert m.page.locator(VIEW + " [data-all]").count() == 0, "select all is offered although nothing matches"
    assert m.page.evaluate(COUNT_JS) is None, "a count line is shown although nothing matches"
    heads = [fold(x) for x in m.page.evaluate(H2_JS)]
    assert not any("hop voi khach" in x for x in heads), f"'Hợp với khách' heading without a match: {heads}"
    assert any("tat ca can con trong" in x and re.findall(r"\d+", x) == ["3"] for x in heads), f"no 'Tất cả căn còn trống (3)' group heading: {heads}"
    assert m.page.locator(VIEW + " [data-pick]").count() == 3, "the inventory group must still list the 3 listings"


# ------------------------------------------------------------------ E. card title
CARDS_JS = r"""() => Array.from(document.querySelectorAll('.view:not([hidden]) .tn-pk')).map((c) => {
  const t = c.querySelector('.tn-pk__t'); const cs = getComputedStyle(t);
  const ring = c.querySelector('[data-pick]');
  const lh = parseFloat(cs.lineHeight) || 20;
  return {id: c.getAttribute('data-id'), text: t.innerText.trim(), sw: t.scrollWidth, cw: t.clientWidth,
          sh: t.scrollHeight, ch: t.clientHeight, lines: Math.round(t.getBoundingClientRect().height / lh),
          ws: cs.whiteSpace, to: cs.textOverflow, clamp: cs.webkitLineClamp, aria: ring ? ring.getAttribute('aria-label') : null,
          hints: Array.from(c.querySelectorAll('.tn-pk__d')).map((d) => d.innerText.trim())};
})"""
PRICE_IN_TITLE = re.compile(r"\d+(?:[.,]\d+)?\s*(?:tr|triệu|m)\b|\d{1,3}(?:[.,]\d{3}){2}", re.I)


def _plain(lid):
    return listing_rules.listing_display_name(db.get_listing(lid).get("parsed") or {})


def _same_name_pair(h, prices=(9_000_000.0, 11_000_000.0), tag="TWIN"):
    me = h.broker(8500 + int(prices[1] // 1_000_000))
    a = h.listing(me, tag, price=prices[0])
    b = h.listing(me, tag, price=prices[1])
    cid = h.client(me, "Lan")
    return me, cid, a, b


def test_same_name_other_price_card_title_is_plain_and_whole(h, mini):
    me, cid, a, b = _same_name_pair(h)
    m = mini(me)
    load(m, f"/clients/{cid}/matches", ".tn-pk")
    cards = {c["id"]: c for c in m.page.evaluate(CARDS_JS)}
    assert set(cards) == {a, b}
    for lid, c in cards.items():
        assert c["text"] == _plain(lid), f"card title {c['text']!r} is not the plain name {_plain(lid)!r}"
        assert not PRICE_IN_TITLE.search(c["text"]), f"price repeated in the title: {c['text']!r}"
        assert "…" not in c["text"] and not c["text"].endswith("..."), c["text"]
        assert c["sw"] <= c["cw"] + 1, f"title is cut sideways ({c['sw']} > {c['cw']})"
        assert c["sh"] <= c["ch"] + 1, f"title is cut vertically ({c['sh']} > {c['ch']})"
        assert c["to"] != "ellipsis" and c["ws"] != "nowrap", f"title css still truncates: {c['to']} / {c['ws']}"
        assert c["clamp"] in (None, "none", ""), f"line clamp adds an ellipsis: {c['clamp']}"
        assert c["aria"] and _plain(lid) in c["aria"] and not PRICE_IN_TITLE.search(c["aria"]), f"aria label {c['aria']!r}"
        assert not any("đăng" in x for x in c["hints"]), "no hint line is wanted when the prices differ"


def test_long_real_name_takes_at_most_two_lines_without_cut(h, mini):
    me = h.broker(8520)
    lid = h.listing(me, "Monarchy Tower khu A tầng cao view sông Hàn")
    cid = h.client(me, "Lan")
    m = mini(me)
    load(m, f"/clients/{cid}/matches", ".tn-pk")
    c = m.page.evaluate(CARDS_JS)[0]
    assert c["text"] == _plain(lid)
    assert c["lines"] <= 2, f"a long name takes {c['lines']} lines at 390 px"
    assert c["sh"] <= c["ch"] + 1 and c["sw"] <= c["cw"] + 1 and c["to"] != "ellipsis" and c["ws"] != "nowrap", c


def test_same_name_price_and_area_get_a_posted_date_hint(h, mini):
    me, cid, a, b = _same_name_pair(h, prices=(9_500_000.0, 9_500_000.0), tag="CLONE")
    m = mini(me)
    load(m, f"/clients/{cid}/matches", ".tn-pk")
    day = vntime.fmt(db.get_listing(a).get("created_at") or 0, "%d/%m")
    for c in m.page.evaluate(CARDS_JS):
        assert c["text"] == _plain(c["id"])
        hints = [x for x in c["hints"] if "đăng" in x]
        assert len(hints) == 1 and re.search(r"đăng\s+\d{2}/\d{2}", hints[0]), f"hint line {c['hints']}, expected 'đăng {day}'"


def test_send_items_carry_plain_title_and_hint(h):
    me, cid, a, b = _same_name_pair(h, prices=(9_500_000.0, 9_500_000.0), tag="CLONE")
    c3 = h.listing(me, "SOLO", price=10_000_000.0)
    items = {i["id"]: i for i in send_rules.send_listing_options(me, cid)["items"]}
    day = vntime.fmt(db.get_listing(a).get("created_at") or 0, "%d/%m")
    for lid in (a, b):
        assert items[lid]["title_plain"] == _plain(lid)
        assert re.search(r"đăng\s+\d{2}/\d{2}", items[lid]["title_hint"]), items[lid].get("title_hint")
    assert items[c3]["title_plain"] == _plain(c3) and items[c3]["title_hint"] == ""
    body = jget(h, f"/api/send/listings?client_id={cid}", me)
    assert all("title_plain" in i and "title_hint" in i for i in body["items"])


def test_other_picker_responses_carry_the_same_fields(h):
    me, cid, a, b = _same_name_pair(h)
    listed, code = api.get_listings(me, client_id=cid)
    assert code == 200 and listed["items"]
    assert all("title_plain" in i and "title_hint" in i for i in listed["items"]), "get_listings(client_id) items miss the new fields"
    viewing, code = api.get_client_viewing_listings(me, cid)
    assert code == 200 and viewing["items"], "setup: no viewing candidates"
    assert all("title_plain" in i and "title_hint" in i for i in viewing["items"]), "viewing listing items miss the new fields"


def test_send_item_title_keeps_old_label(h):
    """Guard: item['title'] (consumed by the bot and old callers) stays the priced picker label."""
    me, cid, a, b = _same_name_pair(h)
    opts = send_rules.send_listing_options(me, cid)
    labels = listing_rules.picker_labels([db.get_listing(a), db.get_listing(b)])
    for i in opts["items"]:
        assert i["title"] == labels[i["id"]]
    pa = utils.fmt_price(9_000_000.0)
    assert pa in next(i for i in opts["items"] if i["id"] == a)["title"], "the priced label is gone"


def test_bot_picker_keeps_priced_label_for_same_name(h):
    """Guard: the bot picker still tells the two listings apart by price."""
    me, cid, a, b = _same_name_pair(h)
    since = h.tap(me, f"send2client:start:{cid}")
    msgs = [m for m in h.to(me, since) if m.get("markup") is not None]
    assert msgs, "bot picker did not open"
    toggles = {data[len("send2client:toggle:"):]: text for text, data in buttons(msgs[-1]) if data.startswith("send2client:toggle:")}
    assert utils.fmt_price(9_000_000.0) in toggles[a] and utils.fmt_price(11_000_000.0) in toggles[b], toggles
