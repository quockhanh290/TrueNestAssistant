"""CB2b round 2 acceptance tests (gate, 30/10/2026, on top of round 1 of the product).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these tests; change product code only.
Each one comes from the gate reading round 1: a measured leak or a rule with no test holding it.
"""
import pathlib
import re
import subprocess
import sys
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cb2b_harness import B1, BASE_FIELDS, need, w  # noqa: E402,F401
from test_cb2b import EXTRA, _api, _d10, _send  # noqa: E402


@pytest.mark.parametrize("text", [
    "sdt0905123456", "SĐT0905123456", "sđt0905123456", "LH0905123456", "lh0905 123 456", "goi0905.123.456",
    "Zalo0905123456", "tel+84905123456",
])
def test_a_phone_glued_to_a_word_is_masked(text):
    out = need("renter.renter_post", "mask_contacts")(text)
    assert not re.search(r"\d{3}", re.sub(r"[ .,-]", "", out)), out


@pytest.mark.parametrize("text", ["12.000.000đ", "15,000,000đ", "2PN 15tr", "Q1 2PN", "Vincom2 15tr", "123456789k"])
def test_masking_a_glued_phone_keeps_what_was_not_a_phone(text):
    assert need("renter.renter_post", "mask_contacts")(text) == text


def test_the_rerun_of_a_bridge_still_mirrors_the_renter_expiry(w):
    """A crash between creating the match request and copying the expiry must heal on the next tick."""
    from db.core import connect
    bridge = need("db.renter_scan", "bridge_request")
    rid = w.queue_renter()
    mr = bridge(rid)
    wanted = need("db.renter", "get_request")(rid)["expires_at"]
    with closing(connect()) as conn:
        conn.execute("UPDATE match_requests SET expires_at=? WHERE id=?", (wanted + 999_999, mr))
        conn.commit()
    assert bridge(rid) == mr
    assert w.match.get_match_request(mr)["expires_at"] == wanted


def test_a_closed_request_drops_the_lead_even_for_a_broker_who_proposed(w):
    """D12: the proposer's exemption covers only the cap; a closed request sends that broker the closing notice."""
    due = need("db.renter_scan", "lead_still_due")
    rid, mr = _d10(w, cap=3, brokers=(B1,))
    assert _send(w, B1, mr)[1] == 200
    assert due(mr, B1) is True
    w.match.close_match_request(mr, notify=False)
    assert due(mr, B1) is False


@pytest.mark.parametrize("fields,shown", [
    ({"budget_max": 12_500_000}, r"12[.,]5"),
    ({"budget_min": 8_500_000, "budget_max": 12_500_000}, r"8[.,]5.*12[.,]5"),
])
def test_the_fallback_summary_does_not_round_a_budget_down(fields, shown):
    """The broker must read the renter's real budget; owner's 12,5tr case of 29/10."""
    text = need("renter.renter_post", "build_broker_post")({"parsed_fields": fields, "requirements_summary": ""})
    assert re.search(shown, text), text


def test_loading_the_pure_post_module_loads_no_telegram_and_no_database():
    """Measured, not read from import lines: the money format may be fetched only inside the fallback that needs it."""
    code = ("import sys; from renter import renter_post; "
            "print(sorted(m for m in ('telegram', 'sqlite3', 'db', 'utils', 'webapp') if m in sys.modules))")
    out = subprocess.run([sys.executable, "-c", code], cwd=str(HERE.parents[2]), capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "[]"


@pytest.mark.parametrize("text", ["+84.905.123.000", "090.512.000"])
def test_a_phone_ending_in_000_is_still_a_phone(text):
    """Owner's rule on 30/10: money needs all three of no leading +, no leading 0, a last group of 000."""
    out = need("renter.renter_post", "mask_contacts")("goi " + text + " nhe")
    assert "905" not in out and "512" not in out, out


def test_the_drop_rule_reads_the_renter_cap_not_the_old_constant_of_3(w):
    due = need("db.renter_scan", "lead_still_due")
    brokers = EXTRA[:4]
    rid, mr = _d10(w, cap=5, brokers=brokers)
    for b in brokers[:3]:
        assert _send(w, b, mr)[1] == 200
    assert due(mr, brokers[3]) is True


def test_preselect_follows_the_ranking_it_is_given(w):
    """Equal scores fall back to id order, so reversing the ranking is what tells rank from id."""
    from db import match as xmatch
    rid, mr = _d10(w)
    w.more_listings(B1, 6)
    real = xmatch.request_matching_listings

    def backwards(*a, **k):
        out = dict(real(*a, **k))
        out["items"] = list(reversed(out["items"]))
        return out
    w.mp.setattr(xmatch, "request_matching_listings", backwards)
    body, code = _api().get_propose(B1, mr)
    ranked = [x["id"] for x in body["listings"]]
    assert code == 200 and len(ranked) == 7
    assert body["preselect_ids"] == ranked[:5]


def test_the_channel_shows_the_stored_summary_not_a_second_one(w):
    from db.core import connect
    rid = w.queue_renter()
    mr = need("db.renter_scan", "bridge_request")(rid)
    with closing(connect()) as conn:
        conn.execute("UPDATE match_requests SET requirements_summary=? WHERE id=?", ("Tom tat da luu", mr))
        conn.commit()
    w.board()
    bot = w.bot()
    w.dispatch(bot)
    assert "Tom tat da luu" in bot.posts()[0]["text"]
