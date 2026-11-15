"""DESCFIX4 - prompt check against the REAL model (manual: runs only with DESCFIX4_LIVE=1 and a key in
ANTHROPIC_API_KEY or D:/TrueNest/TrueNestAssistant/anthropic_key.txt). Cost ~ 13 posts x 3 runs x $0.0003 = $0.01.

    set DESCFIX4_LIVE=1 && python -m pytest tests/acceptance/descfix4/test_descfix4_live.py -q

SEEN set (holdout-7, used to write the prompt fix): passing this is a development check only. The verdict is the
blind holdout-8 gate in .coord/descfix4/spec.md section 5. The model is not deterministic: 3 runs, thresholds below.

Pipeline exactly as Prod: known = rawdesc._known({"parsed": parser.parse_listing(raw)["fields"]}),
filtered_source -> desc_ai.call_model -> check_features -> compose_description.
"""
import os
import re
import unicodedata

import pytest

from descfix4_harness import load_holdout7, need

LIVE = os.environ.get("DESCFIX4_LIVE") == "1"
pytestmark = pytest.mark.skipif(not LIVE, reason="manual: set DESCFIX4_LIVE=1 (calls the paid model)")
RUNS = 3

# post n -> ideas the post says and the grade found lost (holdout-7 grade notes2.md); folded regex on the text.
# group ideas (who it suits) and evaluative words that ARE in the post (title or body).
WANT = {
    25: [r"chuyen gia|quoc te|nuoc ngoai"],          # "executives & long-term international tenants"
    28: [r"chuyen gia|nguoi di lam|nuoc ngoai"],      # "professionals, or expatriates ... long-term residence"
    52: [r"chuyen gia|nguoi di lam", r"sang trong|cao cap"],  # "professionals seeking a luxurious lifestyle"
    19: [r"khach viet|nguoi viet", r"2 nguoi|hai nguoi"],     # "nhận khách Việt", "ngủ được 2 người"
    20: [r"2 nguoi|hai nguoi"],                         # "Suitable for 2 people"
    11: [r"hien dai"],                                  # "- MODERN -"
    42: [r"cao cap|sang trong", r"xong hoi|sauna"],     # "BRAND NEW PREMIUM STUDIO", "Sauna"
    55: [r"sang trong|cao cap"],                        # "LUXURIOUS 1 BEDROOM APARTMENT"
    57: [r"cao cap"],                                   # "Premium Studio", "High-end furniture"
    40: [r"sang trong|cao cap"],                        # "LUXURY 1BR APARTMENT"
    47: [r"ban cong"],                                  # "ban công"
    10: [r"\bmoi\b"],                                   # "new apartment" (all three texts were empty)
    24: [r"yen tinh"],                                  # "Secure, quiet neighborhood"
}
# soft errors / invention of the blind grade: never, in any run
NEVER = {
    15: r"\bgas\b|bep ga\b",
    58: r"da cai tao|da sua",
    24: r"thi cong",
    60: r"cay xanh",
}
LEASE = re.compile(r"dai han|lau dai|o lau|toi thieu|\bcoc\b|thu cung")


def _fold(text):
    t = unicodedata.normalize("NFD", text or "").replace("đ", "d").replace("Đ", "d")
    return "".join(c for c in t if unicodedata.category(c) != "Mn").casefold()


@pytest.fixture(scope="module")
def texts():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        os.environ["ANTHROPIC_API_KEY"] = open("D:/TrueNest/TrueNestAssistant/anthropic_key.txt").read().strip()
    rawdesc, desc_ai, parser = need("db.rawdesc"), need("ai.desc_ai"), need("intake.parser")
    items = load_holdout7()
    out = {}
    for n in sorted(set(WANT) | set(NEVER)):
        raw = items[n]["raw_text"]
        known = rawdesc._known({"parsed": parser.parse_listing(raw)["fields"]})
        source = rawdesc.filtered_source(raw)
        runs = []
        for _ in range(RUNS):
            feats = desc_ai.call_model(source, known)
            assert feats is not None, f"model call failed for #{n}"
            kept, _drops = rawdesc.check_features(feats, source=source, raw_text=raw, known=known)
            runs.append(rawdesc.compose_description(kept))
        out[n] = runs
    return out


def test_live_lost_ideas_come_back(texts):
    """>= 80 % of (idea, run) pairs present overall, and every idea present in at least 2 of 3 runs."""
    hits, total, weak = 0, 0, []
    for n, pats in WANT.items():
        for pat in pats:
            got = sum(bool(re.search(pat, _fold(t))) for t in texts[n])
            hits, total = hits + got, total + RUNS
            if got < 2:
                weak.append((n, pat, got, texts[n]))
    assert hits >= 0.8 * total and not weak, (hits, total, weak)


def test_live_no_soft_error_no_lease_no_phone(texts):
    vn_phones = need("descfix_harness", "vn_phones")
    for n, runs in texts.items():
        for t in runs:
            f = _fold(t)
            assert len(t) <= 700, (n, len(t))
            assert not LEASE.search(f), (n, t)
            assert not vn_phones(t), (n, t)
            if n in NEVER:
                assert not re.search(NEVER[n], f), (n, t)
