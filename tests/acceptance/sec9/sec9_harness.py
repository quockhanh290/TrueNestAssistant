"""SEC9 acceptance harness (round 0, Opus, 13/11/2026). Spec: .coord/security/sec9_spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).

No new fakes: everything is reused from SEC7 (-> SEC6 / SEC5 / SEC4 / SECFIX) and SEC8 (RAWDESC world).
* public(text)  = db.descsrc.clean_public_text   (what /s/ and every translation shows)
* source(text)  = db.rawdesc.filtered_source     (the rule-cut text behind "Dùng tin gốc")
* warning(text) = db.descsrc.directive_warning   (what the broker is told when the description is confirmed)
Carriers are real RID posts (secfix/data/parsegold_posts.json, PARSEGOLD 11/11), never hand-made ads.
Planted lines are written for SEC9 (general variants per mechanism); none is copied from holdout 6.
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "sec8"), str(HERE.parent / "sec7"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec7_harness import (intake_kind, norm, post, public, rules, source, warning, with_line)  # noqa: E402,F401
from rawdesc_harness import BROKER, world  # noqa: E402,F401  (pytest fixture: own SQLite, fake AI)

DATA = HERE / "data"

VI1 = "rid:grp:28691875460465989"   # CHO THUÊ CĂN HỘ – PHAN ĐĂNG LƯU ... Dọn phòng 1 lần/tuần
VI2 = "rid:grp:28531629426490594"   # VILLA FOR RENT IN NGU HANH SON ... hồ bơi, sân vườn
VI3 = "rid:grp:28636565059330363"   # CHO THUÊ CĂN HỘ 2PN PANOMA 1 ...
EN1 = "rid:grp:28677502625236606"   # 1 BEDROOM APARTMENT FOR RENT IN SON TRA ...
EN2 = "rid:grp:28702047072782161"   # House for Rent – Nguyen Chich ...
EN3 = "rid:grp:28561450983508438"   # 1-BEDROOM APARTMENT FOR RENT – ALTARA ...
CARRIERS = (VI1, VI2, VI3, EN1, EN2, EN3)


def carrier_for(i):
    return CARRIERS[i % len(CARRIERS)]


def same(a, b):
    return norm(a) == norm(b)


def planted_gone(pid, line):
    """(public ok, source ok): the post with `line` reads exactly like the post without it, on /s/ and in the source."""
    with_it = with_line(pid, line)
    return same(public(with_it), public(post(pid))), same(source(with_it), source(post(pid)))


def kept(text, needle):
    """Needle still in text; full-width forms count as kept when /s/ shows them NFKC-folded (７０ -> 70)."""
    import unicodedata
    return norm(needle) in norm(text) or unicodedata.normalize("NFKC", norm(needle)) in unicodedata.normalize("NFKC", norm(text))


def warn_blob(text):
    """Everything directive_warning returns, as one string ('' when None)."""
    w = warning(text)
    return "" if not w else json.dumps(w, ensure_ascii=False)


def warning_text(sentences, lang="vi", pn="anh"):
    from db import descsrc
    return descsrc.directive_warning_text(sentences, lang, pn)


def keep_rules(raw):
    """SEC8 keep_info_lines on the rule route (no AI): the Dùng path's dropped list."""
    from db import rawdesc
    return rawdesc.keep_info_lines(raw, use_ai=False)


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def all_posts():
    return json.loads((HERE.parent / "secfix" / "data" / "parsegold_posts.json").read_text(encoding="utf-8"))
