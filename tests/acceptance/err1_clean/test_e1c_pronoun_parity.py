"""ERR1-CLEAN acceptance, owner answer Q2 (23/10): the pronoun in server error
sentences is the same pronoun the bot uses (bot = mini app).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

Domain modules cannot import utils (utils.py:7-13 imports telegram and db), so
ERR1-CLEAN adds a pronoun function in the domain layer while utils.get_pronoun
(utils.py:295) stays the bot's function; REQSPECS-CLEAN changes its default to
bạn (owner 23/10). These tests pin the two to one answer.

LANE ORDER: the "unset" case needs REQSPECS-CLEAN's get_pronoun change. It is
red until REQSPECS-CLEAN has landed, so ERR1-CLEAN must land after
REQSPECS-CLEAN (spec section 6). The "chi" case passes in either order.
Path (rule R7): the real 429 answer of POST /api/listings (web_call) and the
real bot function utils.get_pronoun for the same broker row.
"""
import pytest

from core import utils
import e1c_pron_harness as P
from parity_helpers import web_call


@pytest.mark.parametrize("pronoun,uid", [("chị", 7641), (None, 7642)], ids=["chi", "unset"])
def test_server_429_uses_the_bot_pronoun(monkeypatch, tmp_path, pronoun, uid):
    P.fresh_db(monkeypatch, tmp_path, f"e1c_par_{uid}.db")
    P.make_broker(uid, pronoun)
    status, answer = P.real_429(tmp_path, uid)
    server_vi = answer.get("error_vi") or ""
    bot_word = utils.get_pronoun(uid)
    expected = "chị" if pronoun == "chị" else "anh/chị"                  # owner rule Q2
    assert bot_word == expected, (bot_word, expected)
    P.assert_pronoun(server_vi, pronoun)
    P.assert_pronoun(server_vi, None if bot_word == "anh/chị" else bot_word)   # same word as the bot
