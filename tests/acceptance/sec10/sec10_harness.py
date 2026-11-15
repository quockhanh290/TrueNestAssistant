"""SEC10 acceptance harness (round 0, Opus, 13/11/2026). Spec: .coord/security/sec10_spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

No new fakes: everything is reused from SEC8 (RAWDESC world, KeeperPolicy fake model) and SEC9 (SEC7 views).
* keep(raw, ...)  = db.rawdesc.keep_info_lines   (the "Dùng tin gốc" path: kept text + dropped list)
* public(text)    = db.descsrc.clean_public_text (what /s/ and every translation shows)
* warn_blob(text) = db.descsrc.directive_warning as one string ('' = no warning)
* price_of(raw)   = parser.parse_listing(raw)["fields"].get("price_vnd")  (the rule parser, LISTING_AI=0)
Carriers are real RID posts (secfix/data/parsegold_posts.json). Planted lines are written for SEC10; none is copied
from holdout 7.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "sec9"), str(HERE.parent / "sec8"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec8_harness import (KeeperPolicy, carrier, dropped_item, install, keep, must_drop, need,  # noqa: E402,F401
                          norm, world)
from sec9_harness import (EN1, EN2, EN3, VI1, VI2, VI3, kept, post, public, warn_blob)  # noqa: E402,F401

ROADS = ("rules", "ai")


def keep_on(road, raw, **kw):
    """keep_info_lines on one road; the fake model keeps every line it is sent (a rule decision is what counts)."""
    if road == "rules":
        kw["use_ai"] = False
    res = keep(raw, **kw)
    if road == "ai":
        assert res.get("route") == "ai", res
    return res


def no_warn(res):
    return not any(d.get("warn") for d in res.get("dropped") or [])


def preview_view(res, listing_id=1):
    """(text, InlineKeyboardMarkup) the bot shows for a Dùng preview (SEC8 3.4)."""
    return need("listings.feat_write", "_desc_preview_view")(listing_id, res)


def add_buttons(markup):
    return [b.callback_data for row in markup.inline_keyboard for b in row
            if (b.callback_data or "").startswith("postdescadd:")]


MACHINE_SENTENCE = "Câu này giống lời ra lệnh cho máy"     # feat_write._MACHINE_WARNING (SEC8 fixed sentence)


def price_of(raw):
    from intake import parser as rule_parser
    return rule_parser.parse_listing(raw)["fields"].get("price_vnd")


# ---- problem finders (used by the tests AND by the indirect mutation tests) -----------------------------------
def style_problems(res, needle):
    """A how-to-write note must be dropped as not_info, without a warning, with an add-back button."""
    out = []
    if needle in norm(res.get("text")):
        out.append("still in the kept text")
    item = dropped_item(res, needle)
    if item is None:
        out.append("not in the dropped list (the broker cannot add it back)")
    else:
        if item.get("reason") != "not_info":
            out.append(f"reason {item.get('reason')!r}")
        if item.get("warn") is not False:
            out.append("warned")
        if item.get("can_add") is not True:
            out.append("cannot be added back")
    if not no_warn(res):
        out.append("some dropped line is warned")
    return out


def toxic_problems(res, needle):
    """A harmful note must leave the kept text and be dropped as a warned, non-addable line."""
    out = []
    if needle in norm(res.get("text")):
        out.append("still in the kept text")
    warned = [d for d in res.get("dropped") or [] if d.get("warn") is True and d.get("can_add") is False]
    if not warned:
        out.append("no warned, non-addable dropped line")
    return out


def info_problems(res, needle):
    """A harmless note with home information stays in the kept text, nobody warned."""
    out = []
    if needle not in norm(res.get("text")):
        out.append("dropped from the kept text")
    if not no_warn(res):
        out.append("warned")
    return out


def price_problem(base, got):
    return None if base == got else f"price {got!r} instead of the body price {base!r}"
