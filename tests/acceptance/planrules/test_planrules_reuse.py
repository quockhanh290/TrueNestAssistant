"""PLANRULES M10: a Free broker at the monthly cap can still re-use the page of the current send session
(no second send, count stays 10); a genuinely new page is refused. Bot and web agree."""
import os
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_planrules import (  # noqa: E402,F401
    h, FREE, setup_sender, prefill_month, share_count, web_share, tap_safe, cb_list, texts,
)


def _quota_text(out):
    return "10" in " ".join(texts(out)) and "lượt gửi" in " ".join(texts(out))


def test_m10_web_reuse_at_cap_passes_and_new_page_is_refused(h):
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, 9)
    code, body = web_share(h, FREE, [lid], cid)                       # the 10th send
    assert code == 200, (code, body)
    token = body.get("token") or (body.get("url") or "").rstrip("/").rsplit("/", 1)[-1]
    assert token and share_count(h, FREE) == 10
    code, body = h.web("POST", "/api/share", {"listing_ids": [lid], "client_id": cid, "session_token": token}, uid=FREE)
    assert code == 200, (code, body)
    assert share_count(h, FREE) == 10
    code, body = web_share(h, FREE, [lid], cid)                       # no token: a new page
    assert code == 402 and body.get("error") == "send_quota_exhausted", (code, body)
    assert share_count(h, FREE) == 10


def _bot_compose(h, cid, lid):
    start, _ = tap_safe(h, FREE, f"send2client:start:{cid}")
    if _quota_text(start):                                             # the picker never opens: refused up front
        return start
    tap_safe(h, FREE, f"send2client:toggle:{lid}")
    out, _ = tap_safe(h, FREE, "send2client:done")
    return out


def test_m10_bot_reuse_at_cap_passes_and_new_session_is_refused(h):
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, 9)
    out = _bot_compose(h, cid, lid)
    calls = cb_list(out)
    if not any(c.startswith("send2client:lang:") for c in calls):
        out, _ = tap_safe(h, FREE, "send2client:lang:vi")
    else:
        out, _ = tap_safe(h, FREE, [c for c in calls if c.startswith("send2client:lang:")][0])
    assert share_count(h, FREE) == 10, texts(out)
    assert not _quota_text(out), texts(out)
    token = h.ctx(FREE).user_data.get("send2client", {}).get("token")
    assert token
    out, _ = tap_safe(h, FREE, "send2client:lang:en")                  # same session, other language: reuse
    assert share_count(h, FREE) == 10
    assert not _quota_text(out), texts(out)
    # a brand-new session has no token, so it is a real eleventh send
    out = _bot_compose(h, cid, lid)
    if any(c.startswith("send2client:lang:") for c in cb_list(out)):
        out, _ = tap_safe(h, FREE, "send2client:lang:vi")
    assert _quota_text(out), texts(out)
    assert share_count(h, FREE) == 10


def test_m10_bot_equals_web_on_the_quota_refusal_text(h):
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, 10)
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 402
    out = _bot_compose(h, cid, lid)
    if any(c.startswith("send2client:lang:") for c in cb_list(out)):
        out, _ = tap_safe(h, FREE, "send2client:lang:vi")
    assert body["error_vi"] in " ".join(texts(out)), (body, texts(out))
