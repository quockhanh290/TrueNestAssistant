"""A6: SOFTREQ reads the wishes saved on the renter request first; the original text is only the fallback.

Entry: db.softreq.client_keys / request_keys - the functions the broker side calls (db/softreq.py:150-184) - with the
renter's virtual client id, on a temporary DB.
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ria_harness import STORE_KEY, base_fields, env, make_request, prod  # noqa: E402,F401

from db import softreq  # noqa: E402

TG = 881600


def _keys(rid):
    cid = softreq.VIRTUAL_PREFIX + rid
    by_request = softreq.request_keys({"client_id": cid})
    by_client = softreq.client_keys({"id": cid})
    assert by_request == by_client, (by_request, by_client)
    return by_request


def test_a6_kho_request_without_text_has_its_saved_wishes(env):
    # /kho drafts have an empty original_text (report 03/12); the wishes come from the edit screen / the AI
    rid = make_request(env, base_fields(**{STORE_KEY: ["car", "quiet"]}), "", tg=TG)
    assert _keys(rid) == ["quiet", "car"]


def test_a6_saved_list_wins_over_the_text_even_when_empty(env):
    rid = make_request(env, base_fields(**{STORE_KEY: []}), "Cần căn gần biển, yên tĩnh", tg=TG)
    assert _keys(rid) == [], "the renter removed every wish; the text must not bring them back"
    rid2 = make_request(env, base_fields(**{STORE_KEY: ["workspace"]}), "Cần căn gần biển", tg=TG + 1)   # one open request per renter
    assert _keys(rid2) == ["workspace"]
    # fallback kept: an old request saved before A1 (no key at all) still reads its text
    rid3 = make_request(env, base_fields(), "Cần căn gần biển, có chỗ để ô tô", tg=TG + 2)
    assert _keys(rid3) == ["near_beach", "car"]


def test_a6_an_edit_is_seen_at_once(env):
    rid = make_request(env, base_fields(**{STORE_KEY: ["quiet"]}), "", tg=TG)
    assert _keys(rid) == ["quiet"]                      # fills the 30 s cache (db/softreq.py:126)
    res = prod("renter.renter_rules").edit_request(TG, rid, {STORE_KEY: ["private_bath"]}, env.clock.now.timestamp())
    assert res.get("ok"), res
    assert _keys(rid) == ["private_bath"], "a saved edit must not wait for the cache"
