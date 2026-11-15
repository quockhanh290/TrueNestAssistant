"""PARSEFIX acceptance, round 2. Causes: r2_findings.md next to this file (round 1 gate, 2/11).
ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything here or in
r2_cases.py. If a test looks wrong, stop and report file:line and the reason.
All texts are written by hand (SYN); none is copied from RID or a holdout set.
GIU = round 1 already reads it right and must keep it; DOI = round 1 reads it wrong.
Cases marked QUYET are left out (coordinator 2/11): N2-c and N2-d because the Facebook header line keeps the order
main had (English body first, then the header), P6-a and P6-b because a type word only inside a link still says
nothing (round 1 TYPE_NOT only_in_telegram_link stays).
Run from the tree root:
    LISTING_AI=0 python -m pytest <path>/test_parsefix_r2.py -q -p no:cacheprovider
"""
import datetime as dt
import os
import sys
import tempfile

ROOT = os.path.abspath(os.environ.get("PF_ROOT") or os.getcwd())
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="parsefix_r2_"), "scratch.db")
os.environ["LISTING_AI"] = "0"
os.environ["ANTHROPIC_API_KEY"] = ""
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest  # noqa: E402

from ai import listing_ai  # noqa: E402
from db import vntime  # noqa: E402
from r2_cases import C  # noqa: E402

TODAY = dt.date(2026, 11, 1)
CASES = [c for c in C if c[4] in ("GIU", "DOI")]
assert len(CASES) >= 50, len(CASES)


@pytest.fixture(autouse=True)
def pinned_clock(monkeypatch):
    monkeypatch.setattr(vntime, "today", lambda: TODAY)


@pytest.mark.parametrize("cid,cause,field,want,kind,text", CASES, ids=[c[0] for c in CASES])
def test_round2_reads(cid, cause, field, want, kind, text):
    got = listing_ai.read_listing(text, 0)["fields"].get(field)
    if field in ("bedrooms",) and got is not None:
        got = float(got)
    assert got == want, f"{cid} ({cause}) {field}: got {got!r}, want {want!r}"
