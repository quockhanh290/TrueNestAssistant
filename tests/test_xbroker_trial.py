import asyncio

from core import config
import db
import pytest

from broker_clients import feat_match
from db import trial
from db import renter
from db.match import create_match_request
from webapp import api


@pytest.fixture
def trial_db(tmp_path, monkeypatch):
    path = str(tmp_path / "xb5.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path); monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    for uid in (5001, 5002, 5003): db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    db.get_or_create_broker(renter.PLATFORM_BROKER_ID, "platform", "Platform")
    listing = db.create_listing(5002, status="submitted", parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"}, raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
    return path, listing


def _request(owner=5001):
    cid = db.create_client(owner, name="Lan", requirements={"bedrooms": 2, "district": "Hải Châu"})
    return create_match_request(owner, cid, "2PN Hải Châu")


def _proposal(rid, listing):
    assert api.hold_xbroker_slot(5002, rid)[1] == 200
    return api.submit_propose(5002, rid, [listing])


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_first_proposal_consumes_one_trial(trial_db):
    _, listing = trial_db
    rid = _request()
    body, code = _proposal(rid, listing)
    assert code == 200 and trial.get_trial_usage(5002, "xbroker_match") == 1


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_resubmit_does_not_consume(trial_db):
    _, listing = trial_db
    rid = _request(); _proposal(rid, listing)
    body, code = api.submit_propose(5002, rid, [listing])
    assert code == 200 and trial.get_trial_usage(5002, "xbroker_match") == 1


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_release_and_rehold_does_not_consume_twice(trial_db):
    _, listing = trial_db
    rid = _request(); _proposal(rid, listing)
    db.match.release_empty_slot(rid, 5002)
    assert api.hold_xbroker_slot(5002, rid)[1] == 200
    api.submit_propose(5002, rid, [listing])
    assert trial.get_trial_usage(5002, "xbroker_match") == 1


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_renter_bot_request_does_not_consume(trial_db):
    _, listing = trial_db
    ordinary = _request(); _proposal(ordinary, listing)
    assert trial.get_trial_usage(5002, "xbroker_match") == 1
    virtual = _request(renter.PLATFORM_BROKER_ID)
    assert api.hold_xbroker_slot(5002, virtual)[1] == 200
    body, code = api.submit_propose(5002, virtual, [listing])
    assert code == 200 and trial.get_trial_usage(5002, "xbroker_match") == 1


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_unlimited_tier_does_not_consume(trial_db):
    _, listing = trial_db
    free = _request(); _proposal(free, listing)
    assert trial.get_trial_usage(5002, "xbroker_match") == 1
    db.set_tier(5002, "pro")
    pro = _request(); body, code = _proposal(pro, listing)
    assert code == 200 and trial.get_trial_usage(5002, "xbroker_match") == 1
    db.set_tier(5002, "max")
    max_req = _request(); _proposal(max_req, listing)
    assert trial.get_trial_usage(5002, "xbroker_match") == 1


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_failed_save_refunds(trial_db, monkeypatch):
    _, listing = trial_db
    rid = _request(); calls = []
    original_consume = db.consume_trial
    monkeypatch.setattr(db, "consume_trial", lambda *a, **k: (calls.append(1), original_consume(*a, **k))[1])
    monkeypatch.setattr(api.db, "save_propose_response", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("save failed")))
    try:
        _proposal(rid, listing)
    except RuntimeError:
        pass
    assert len(calls) == 1 and trial.get_trial_usage(5002, "xbroker_match") == 0


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_parallel_first_proposals_take_one_trial_each_at_most(trial_db):
    _, listing = trial_db
    for _ in range(3): _proposal(_request(), listing)
    assert trial.get_trial_usage(5002, "xbroker_match") == 3
    assert api.hold_xbroker_slot(5002, _request())[1] != 200


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_trial_count_same_on_bot_and_web(trial_db):
    _, listing = trial_db
    rid = _request(); _proposal(rid, listing)
    web, code = api.get_xbroker_requests(5002)
    assert code == 200 and web["trial"]["remaining"] == 2
    db.set_tier(5002, "pro")
    web, code = api.get_xbroker_requests(5002)
    assert code == 200 and web["trial"]["remaining"] == -1


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_exhausted_blocks_hold_on_bot_and_web(trial_db):
    path, listing = trial_db
    for _ in range(3): _proposal(_request(), listing)
    fourth = _request()
    assert api.hold_xbroker_slot(5002, fourth)[1] == 403
    with db.core.connect(path) as conn:
        conn.execute("UPDATE match_requests SET group_message_id = 99 WHERE id = ?", (fourth,)); conn.commit()
    class M:
        reply_to_message = type("R", (), {"message_id": 99})()
        async def reply_text(self, text, **kwargs): self.text = text
    msg = M(); update = type("U", (), {"effective_message": msg, "effective_user": type("E", (), {"id": 5002, "username": "b5002"})()})()
    asyncio.run(feat_match.on_group_reply(update, type("C", (), {})()))
    assert "hết 3 lượt" in msg.text.lower()


@pytest.mark.skip(reason="TIERSPLIT 06/12: Khanh chot Free NHAN yeu cau lien MG khong gioi han (khong tru luot); test nay giu luat cu 3 luot nhan, thay bang tests/test_tiersplit_0612.py")
def test_exhausted_rule_matches_screen_text(trial_db):
    _, listing = trial_db
    for _ in range(3): _proposal(_request(), listing)
    data, code = api.get_xbroker_requests(5002)
    assert code == 200 and data["trial"]["remaining"] == 0 and "Premium" in str(data)
