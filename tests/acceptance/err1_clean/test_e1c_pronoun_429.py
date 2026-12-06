"""ERR1-CLEAN acceptance, owner answers Q1 (option b) and Q2, 23/10.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

Owner rule Q1 (re-decided with Q7, 23/10): every 429 on a mini app form shows
the server sentence plus one line saying the data is kept and the real strike
level, e.g. "Những gì bạn đã nhập vẫn còn. Đây là cảnh báo 1/3, ...", the <p>
part following the broker's pronoun. It never says "không bị phạt": the 429
now records one spam strike (Q7). A fresh broker is at level 1 (warning 1/3,
next one locks 1 hour, db/spam.py:108-111). Owner rule Q2 (also REQSPECS-CLEAN):
pronoun chị -> chị, anh -> anh, never chosen -> bạn (owner 23/10).

Sources (rule R8):
  db/listing_rules.py:123-133 listing_create_gate: the 429 sentence hardcodes "Anh".
  webapp/api.py:567-570: POST /api/listings answers 429 with error_vi = that sentence.
  forms.js:294: the 429 banner shows UI.errorText(e) and nothing else.
  pages-forms.js:318: rateLimitText is set on the add form and never read.
Path (rule R7): the real /listings/new page (ui2.js, api2.js, forms.js,
pages-forms.js in node, fake DOM) posts its own body; the real server answers it
for a broker at this hour's limit (web_call); that answer is replayed to the
page and the banner is read.
"""
import pytest

import e1c_pron_harness as P

CASES = [  # (pronoun stored, word in the fixed line, broker id)
    ("chị", "chị", 7601),
    ("anh", "anh", 7602),
    (None, "anh/chị", 7603),
]


@pytest.mark.parametrize("pronoun,word,uid", CASES, ids=["chi", "anh", "unset"])
def test_429_banner_shows_server_sentence_and_fixed_line(monkeypatch, tmp_path, pronoun, word, uid):
    P.fresh_db(monkeypatch, tmp_path, f"e1c_429_{uid}.db")
    P.make_broker(uid, pronoun)
    status, answer = P.real_429(tmp_path, uid)
    server_vi = answer.get("error_vi") or ""
    # Q2: the server sentence itself follows the pronoun (listing_rules.py:132)
    P.assert_pronoun(server_vi, pronoun)
    page = P.add_form_submit(tmp_path, uid, (status, answer))
    assert not page.get("error"), page.get("error")
    text = page.get("bannerText") or ""
    assert server_vi in text, (text, server_vi)                          # forms.js:294
    P.assert_strike_line(text, word, 1)                                  # Q1+Q7: one line, level 1
    P.assert_pronoun(text, pronoun)


def test_add_form_rate_limit_text_is_removed_or_shown(monkeypatch, tmp_path):
    uid = 7604
    P.fresh_db(monkeypatch, tmp_path, "e1c_429_rlt.db")
    P.make_broker(uid, "chị")
    status, answer = P.real_429(tmp_path, uid)
    page = P.add_form_submit(tmp_path, uid, (status, answer))
    assert not page.get("error"), page.get("error")
    rlt = page.get("rateLimitText")
    text = page.get("bannerText") or ""
    # Q1: delete the unused config, or wire it; a config that is set but never shown is the defect
    assert rlt is None or (rlt in text and not P.BARE_ANH.search(rlt)), (rlt, text)
    P.assert_strike_line(text, "chị", 1)
