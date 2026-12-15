"""LEGALSEC 15/12 (Khanh): the privacy policy gives terms to two secretary logs; the periodic sweep (secretary.purge_old)
clears them even when the broker gets no new message: business_intent_log after 2 days, business_notice_last after
30 days.  The digest marker (chat_id -1, a day number, not a time) must survive."""
import pytest

DAY = 86400.0
NOW = 1797000000.0


@pytest.fixture()
def path(tmp_path):
    from db.core import init_db
    p = str(tmp_path / "purge.db")
    init_db(p)
    return p


def _fill(path):
    from db import secretary, secretary_aigate, secretary_notice
    for at in (NOW - 3 * DAY, NOW - 1 * DAY):
        secretary._run("INSERT INTO business_intent_log (broker_id, chat_id, text_hash, verdict, vn_day, at)"
                       " VALUES (1, 5, 'h', 0, 'd', ?)", (at,), path)
    for chat, at in ((7, NOW - 31 * DAY), (8, NOW - 29 * DAY), (secretary_notice.DIGEST_CHAT, 739000)):
        secretary._run("INSERT INTO business_notice_last (broker_id, chat_id, last_at) VALUES (1, ?, ?)", (chat, at), path)


def test_the_sweep_clears_old_logs_without_any_new_message(path):
    from db import secretary
    _fill(path)
    secretary.purge_old(path=path, now=NOW)
    assert [r["at"] for r in secretary._rows("SELECT at FROM business_intent_log", (), path)] == [NOW - 1 * DAY]
    left = sorted(r["chat_id"] for r in secretary._rows("SELECT chat_id FROM business_notice_last", (), path))
    assert left == [-1, 8]


def test_the_terms_are_the_ones_in_the_policy():
    from db import secretary_aigate, secretary_notice
    assert secretary_aigate.KEEP_SECONDS == 2 * DAY and secretary_notice.LAST_KEEP_SECONDS == 30 * DAY
