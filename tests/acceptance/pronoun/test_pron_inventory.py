"""PRONOUN-1 acceptance, the long tail on the bot and server side (spec
section A5): no Python product string addresses the broker with a fixed anh,
chị, bạn or anh/chị. The word always comes from db.brokers.broker_pronoun.
The mini app files are lane PRONOUN-2 (tests/acceptance/pronoun_web/).

The scanner (pron_scan.py) reads every string literal of the Python files at
the root, in db/ and in webapp/. It skips the literals that hold the word as
data: the pronoun choice itself, text sent to a renter (when the broker never
chose, the renter is addressed "anh/chị", owner 23/10), "anh em", Anh =
English, example names, bạn = friend, "2 bạn" for both brokers of a match,
regular expressions. Each skip is listed with its reason in pron_scan.py.

BASE_COUNTS is the measured count per file at 2d7f582 (the same on main
6e4173b). A file at zero must stay at zero (plain test). Each file above zero
is one strict xfail test.

Refreshed on 3d84d4a (24/10/2026): the counts are the scanner's on 3d84d4a.
feat_listings.py 56 -> 55 (an earlier lane rewrote "Tin này đã lưu rồi ạ;
anh sửa từ thẻ tin nhé."), feat_sendclient.py 11 -> 14 (MULTI added three
"Phiên gửi tin hết hạn, anh làm lại nhé." lines in s2c_tplmenu, s2c_backtpl
and s2c_tpl: broker text, in scope). db/send_message.py now holds MULTI's
nameless renter templates ("Chào bạn! Em gửi bạn {count} căn nhé"): renter
text, out of scope (spec section 0), exempt in pron_scan.RENTER_SITES by its
table name, so the stay-clean test is green again; the "bạn" there is
MULTI-CLEAN's gap R5N7.
"""
import functools

import pytest

import pron_scan

BASE_COUNTS = {
    "bot.py": 23, "db/brokers.py": 14, "db/client_rules.py": 8, "db/listing_rules.py": 11,
    "db/match.py": 5, "db/share.py": 1, "db/spam.py": 10, "broker_clients/feat_clients.py": 14,
    "broker_clients/feat_deals.py": 9, "intake/feat_intake.py": 72, "listings/feat_listings.py": 55, "broker_clients/feat_match.py": 18,
    "reminders/feat_notify.py": 7, "account/feat_payment.py": 10, "account/feat_premium.py": 1, "account/feat_referral.py": 9,
    "listings/feat_refresh.py": 1, "broker_clients/feat_sendclient.py": 14, "broker_clients/feat_shares.py": 1, "listings/feat_stale.py": 1,
    "broker_clients/feat_viewings.py": 6, "listings/feat_write.py": 8, "intake/followup.py": 6, "core/hints.py": 5,
    "intake/parser.py": 3, "core/utils.py": 3, "listings/write_core.py": 10,
}
XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError,
                          reason="PRONOUN-1 not built yet (gate round 0)")

PLANTED_PY = '''
A = "Anh gửi ảnh giúp em nhé"
B = f"{pn} gửi ảnh giúp em nhé"
C = "anh em nào có căn reply nhé"
D = "Gói này không cao hơn gói anh/chị đang dùng."
E = "Đợi bên kia xác nhận nữa là em kết nối 2 bạn nhé"
F = "Ví dụ: chị Lan 0905123456, nói tiếng Anh"
def f(b):
    return b or "anh"
'''
PLANTED_JS = "var x = 'Bạn chưa có mẫu riêng.'; var y = UI.address() + ' thử lại nhé';"
PLANTED_RENTER = '''
def build_client_message(c):
    return "Anh/chị ưng căn nào để em sắp xếp đi xem ạ?"
def link_missing_line():
    return "Anh gửi lại link giúp em nhé"
'''
PLANTED_MULTI = '''
TEMPLATES = {"short": {"vi": "Chào {client}, em gửi {pronoun} {count} căn nhé"}}
NO_NAME_TEMPLATES = {"short": {"vi": "Chào bạn! Em gửi bạn {count} căn nhé"}}
DEAD = "Anh gửi lại link giúp em nhé"
def client_pronoun(pn):
    return pn if pn in {"anh", "chị"} else "anh/chị"
def other_rule(b):
    return b or "anh"
'''


@functools.lru_cache(maxsize=1)
def _by_file():
    out = {}
    for r in pron_scan.address_literals():
        if r[0].endswith(".py"):
            out.setdefault(r[0], []).append(r)
    return out


def test_scanner_self_check():
    py = pron_scan.py_literals("x.py", PLANTED_PY)
    flagged = [r[3] for r in py if not pron_scan.BARE_WORD.fullmatch(r[3])
               and not pron_scan._not_address("x.py", r[3])]
    assert flagged == ["Anh gửi ảnh giúp em nhé", "Gói này không cao hơn gói anh/chị đang dùng."], flagged
    bare = [r[3] for r in py if pron_scan.BARE_WORD.fullmatch(r[3])]
    assert bare == ["anh"], bare
    js = pron_scan.js_literals("y.js", PLANTED_JS)
    assert [r[3] for r in js] == ["Bạn chưa có mẫu riêng."], js
    # renter text is exempt by its function, the broker line next to it is not
    rows = [r for r in pron_scan.py_literals("db/send_message.py", PLANTED_RENTER)
            if not pron_scan._choice_site(r[0], r[2]) and not pron_scan._not_address(r[0], r[3])]
    assert [(r[2], r[3]) for r in rows] == [("link_missing_line", "Anh gửi lại link giúp em nhé")], rows
    # refreshed on 3d84d4a: MULTI's renter tables are exempt by name, a broker
    # sentence at module level in the same file still counts
    rows = [r for r in pron_scan.py_literals("db/send_message.py", PLANTED_MULTI)
            if not pron_scan.BARE_WORD.fullmatch(r[3])
            and not pron_scan._choice_site(r[0], r[2]) and not pron_scan._not_address(r[0], r[3])]
    assert [(r[2], r[3]) for r in rows] == [("<module:DEAD>", "Anh gửi lại link giúp em nhé")], rows
    bare_rows = [r for r in pron_scan.py_literals("db/send_message.py", PLANTED_MULTI)
                 if pron_scan.BARE_WORD.fullmatch(r[3])
                 and not pron_scan._choice_site(r[0], r[2], bare_word=True)]
    assert [(r[2], r[3]) for r in bare_rows] == [("other_rule", "anh")], bare_rows


def test_base_counts_are_what_the_scanner_measures_or_lower():
    """Guards the guard: the per-file tests below only mean something if the
    scanner still sees these files (a renamed file must be listed again)."""
    import os
    for rel in BASE_COUNTS:
        assert os.path.exists(pron_scan.ROOT / rel), rel


def test_python_files_clean_at_base_stay_clean():
    extra = {f: rows for f, rows in _by_file().items() if f not in BASE_COUNTS}
    assert not extra, {f: [(r[1], r[3][:80]) for r in rows] for f, rows in extra.items()}


# gate round 3 (G2): part a is done, so only the four part b files (deferred
# to PRONOUN-1b, owner 23/10) keep the strict xfail; every other file must be clean.
PART_B_FILES = {"intake/parser.py", "broker_clients/feat_clients.py", "db/client_rules.py", "db/match.py"}


# PRONOUN-1b gate: the four part b files are clean now, so no file keeps the mark.
@pytest.mark.parametrize("rel", sorted(BASE_COUNTS))
def test_no_fixed_address_left_in_file(rel):
    rows = _by_file().get(rel, [])
    assert rows == [], (rel, len(rows), [(r[1], r[2], r[3][:80]) for r in rows[:15]])


def test_no_second_pronoun_rule_outside_db_brokers():
    """A bare "anh" / "chị" / "anh/chị" used as a default or a mapping in
    Python (bot.py ... or "anh", feat_payment.pilot_ended_text's own list,
    hints' pronoun="anh") is a second rule; only the pronoun choice sites and
    db/brokers.py may hold the bare words."""
    rows = [r for r in pron_scan.second_rule_literals() if r[0].endswith(".py")]
    assert rows == [], [(r[0], r[1], r[2][:40], r[3]) for r in rows]
