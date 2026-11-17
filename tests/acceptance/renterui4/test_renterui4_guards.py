"""RENTERUI4 guards (Opus round 0, 08/11/2026). NOT xfail: green on today's code and must stay green. R21: do not edit.

G1 the broker's /pick screen is out of scope: its route block in pages-schedule.js stays byte-identical to the branch
   base (owner scope 08/11: "phan /pick cua moi gioi giu nguyen").
G2 GET /api/renter/schedule keeps "bookings" (gate r4 + SALEFIX B9 API tests read it); the booked screen is additive.
G3 renter_text only gains lines on this branch (no key removed or reworded: S8/CB3/CONTACTLOG tests read them).
Each guard was proven red by a mutation in MUTATIONS.md (G1-G3).
"""
import subprocess

from rui4_harness import L, NAMES, PHONES, ROOT, V2, booked, get_times
from rui4_harness import app, phone, rw  # noqa: F401  (fixtures)


def base_ref():
    out = subprocess.run(["git", "merge-base", "HEAD", "main"], cwd=str(ROOT), capture_output=True, text=True)
    ref = out.stdout.strip()
    assert ref, "no merge-base with main"
    return ref


def pick_block(text):
    start = text.find("App.route('/pick/:id'")
    assert start >= 0, "the /pick route is gone"
    end = text.find("\n  });", start)
    assert end > start
    return text[start:end]


def test_g1_the_broker_pick_screen_is_untouched():
    old = subprocess.run(["git", "show", base_ref() + ":webapp/static/v2/pages-schedule.js"], cwd=str(ROOT),
                         capture_output=True, check=True).stdout.decode("utf-8")
    now = (V2 / "pages-schedule.js").read_text("utf-8")
    # RUIFIX8 3 (gate 11/11/2026): the pick title is drawn from the server (data.title, Russian plural); only that
    # piece of the block may differ, everything else in /pick/:id stays locked.
    title_old = "UI.esc(t('pick_title', { n: (data.homes || []).length }))"
    title_new = "UI.esc(data.title || '')"
    # RUIFIX11: theo RUIFIX8 muc 3 - once RUIFIX8 is in main the base already draws data.title; swap the title back
    # only when the base block still has the old one, so the rest of /pick/:id stays locked either way.
    base = pick_block(old)
    mine = pick_block(now).replace(title_new, title_old, 1) if title_old in base else pick_block(now)
    # LANGMIX 16/11: the pick screen is for brokers, so its words are Vietnamese whatever the renter's language; those two
    # values are the only other pieces allowed to differ from main (which follows the Telegram language).
    # Once LANGMIX is in the base (merge-base is main itself) there is nothing left to swap back.
    if "language = PF.userLanguage() || 'en'" in base:
        mine = mine.replace("language = 'vi'", "language = PF.userLanguage() || 'en'", 1)
    if "language = PF.userLanguage() || 'en'" in base:
        mine = mine.replace("API.renterScheduleTexts('vi')", "API.renterScheduleTexts()", 1)
    assert mine == base


def test_g2_the_schedule_answer_still_lists_the_booking(app, rw):
    s = booked(app, rw)
    status, body = get_times(app, s.rid)
    assert status == 200
    items = body.get("bookings") or []
    assert [(b.get("broker_name"), b.get("broker_phone"), b.get("slot_at")) for b in items] == [
        (NAMES[L], PHONES[L], s.slot)]
    assert items[0].get("titles")


def test_g3_renter_text_only_gains_lines():
    removed = _tx4_bad_removed_lines(ROOT, base_ref())
    assert removed == [], removed[:5]


def _tx4_bad_removed_lines(root, ref):
    """TEXTFIX4 gate 1 (11/11): Khanh allowed TEXTFIX4 to overwrite the English value of its TABLE keys; every other
    removed or changed line of renter_text.py stays red (tests/acceptance/textfix4/tx4_guard.py)."""
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "textfix4" / "tx4_guard.py"
    spec = importlib.util.spec_from_file_location("tx4_guard_for_" + Path(__file__).stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.bad_removed_lines(root, ref)
