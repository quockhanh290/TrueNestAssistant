"""PARSESTREET 27/11: how many Đà Nẵng catalog streets, written without accents, are read as a
different street (usually a shorter one inside the name). Run under pytest only:
    python -m pytest -q -s .coord/parsestreet-2026-11-27/measure_street_truncation.py -p no:cacheprovider
Measures the working-tree parser ("after") and the parser at git HEAD~0 of main's base ("before",
source given by PARSESTREET_BEFORE_REF, default the commit before PARSESTREET). Writes result.json."""
import json
import os
import re
import subprocess
import sys
import types
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = {
    "bare": "{name}",
    "vi_duong": "Cho thue nha nguyen can duong {name}, gia 10tr/thang",
    "en_street": "House for rent on {name} street, 10 million/month",
}
# Catalog entries that are not a plain street name a broker writes: house numbers, alleys,
# bridges, overpasses, roundabouts, tunnels, hamlet roads, expressways.
NOT_PLAIN = re.compile(r"\d|/|\(|-|^(?:cau|ham|vong xoay|quang truong|tba|lan |k\d|hem|kdc|kiet|"
                       r"duong (?:cao toc|dan|noi|truc|ven bien|so)|quoc lo|duong tinh|di )")


def _fold(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D").lower().strip()


def _parser_at(ref):
    src = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:intake/parser.py"],
                         capture_output=True, check=True).stdout.decode("utf-8")
    mod = types.ModuleType("intake._parser_before")
    mod.__file__ = str(ROOT / "intake" / "parser.py")
    mod.__package__ = "intake"
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def _measure(parser, L, d, keys):
    result = {}
    for tname, tpl in TEMPLATES.items():
        per = {"all": Counter(), "plain": Counter()}
        wrong = {"all": [], "plain": []}
        for key in keys:
            display = d["street_by_norm"][key]
            folded = _fold(display)
            plain = not NOT_PLAIN.search(folded)
            name = " ".join(w.capitalize() for w in _fold(L._strip_road_prefix(L._norm(display))).split())
            got, _conf = parser.parse_street(tpl.format(name=name))
            got_keys = {L._strip_road_prefix(L._norm(got)), L._norm(got)} if got else set()
            if key in got_keys:
                kind = "ok"
            elif not got:
                kind = "none"
            elif any(re.search(r"(?<![a-z0-9])" + re.escape(g) + r"(?![a-z0-9])", key) for g in got_keys):
                kind = "shorter"
            else:
                kind = "other"
            for bucket in (["all", "plain"] if plain else ["all"]):
                per[bucket][kind] += 1
                if kind in ("shorter", "other"):
                    wrong[bucket].append([kind, display, got])
        result[tname] = {"counts": {b: dict(c) for b, c in per.items()},
                         "wrong_plain": wrong["plain"], "wrong_all": wrong["all"]}
    return result


def test_measure():
    from geo import locations as L
    from intake import parser as after
    d = L._load()
    ambiguous = set(d.get("street_ambiguous", {}))
    keys = sorted(k for k in d["street_by_norm"]
                  if k and len(k) >= 3 and not k.isdigit() and k not in ambiguous)
    assert len(keys) > 1000
    before = _parser_at(os.environ.get("PARSESTREET_BEFORE_REF", "fd8be55b"))
    out = {"n_keys": len(keys), "n_ambiguous_skipped": len(ambiguous),
           "n_plain": sum(1 for k in keys if not NOT_PLAIN.search(_fold(d["street_by_norm"][k]))),
           "before": _measure(before, L, d, keys), "after": _measure(after, L, d, keys)}
    for side in ("before", "after"):
        for t, r in out[side].items():
            print(side, t, r["counts"], flush=True)
        print(side, "plain wrong (vi_duong):", out[side]["vi_duong"]["wrong_plain"], flush=True)
    Path(__file__).with_name("result.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
