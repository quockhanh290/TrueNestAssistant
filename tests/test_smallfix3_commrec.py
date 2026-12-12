"""SMALLFIX 3 (COMMREC follow-ups): backfill script for old trial-mode deals, the shadow-fee line in /metrics, and the
single fee_reason_now check behind fee_terms / fee_charging_now."""
import asyncio
import pathlib
import sqlite3
import sys
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import AsyncMock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import db  # noqa: E402
from core import config  # noqa: E402
from db import deal_source, gate  # noqa: E402
from deal30_harness import ADMIN, COMMISSION, OWNER, h, record, truenest_renter  # noqa: E402,F401
from scripts.ops import backfill_fee_shadow as backfill  # noqa: E402


def _pilot_deal(h, name="Toà Dùng Thử"):
    lid = h.listing(building_name=name)
    tn = truenest_renter(h, [lid])
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    return deal


def _shadow(deal_id):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        return conn.execute("SELECT fee_shadow_vnd FROM deals WHERE id=?", (deal_id,)).fetchone()[0]


def _blank(deal_id):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE deals SET fee_shadow_vnd=0 WHERE id=?", (deal_id,))
        conn.commit()


def test_backfill_dry_run_writes_nothing_apply_writes_once(h):
    deal = _pilot_deal(h)
    _blank(deal["id"])
    want = round(COMMISSION * 0.25)
    assert backfill.backfill() == (1, want) and _shadow(deal["id"]) == 0          # dry run (default)
    assert backfill.main([]) == 0 and _shadow(deal["id"]) == 0
    assert backfill.main(["--apply"]) == 0 and _shadow(deal["id"]) == want
    assert backfill.backfill(apply=True) == (0, 0) and _shadow(deal["id"]) == want  # second run: nothing, no double


def test_backfill_leaves_own_clients_charged_and_filled_deals_alone(h):
    deal = _pilot_deal(h)
    cid = db.create_client(OWNER, name="Khách Riêng", phone="0911222333", status="new")
    _r, own = record(h, client_id=cid, listing_id=h.listing(building_name="Toà Riêng"))
    before = (_shadow(deal["id"]), _shadow(own["id"]))
    assert backfill.backfill(apply=True) == (0, 0) and (_shadow(deal["id"]), _shadow(own["id"])) == before


def _run_metrics(uid):
    sent = AsyncMock()
    update = SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=SimpleNamespace(reply_text=sent))
    from account import feat_metrics
    asyncio.run(feat_metrics.cmd_metrics(update, SimpleNamespace()))
    return "\n".join(str(c.args[0]) for c in sent.await_args_list)


def test_metrics_shows_the_shadow_fee_line(h):
    _pilot_deal(h)
    text = _run_metrics(ADMIN)
    assert "Phí lẽ ra phải trả (dùng thử): <b>1</b> deal — <b>2.5tr</b>" in text, text


def test_metrics_shadow_line_counts_only_this_window(h):
    deal = _pilot_deal(h)
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE deals SET closed_at=closed_at-?*86400 WHERE id=?", (30, deal["id"]))
        conn.commit()
    assert "Phí lẽ ra phải trả (dùng thử): <b>0</b> deal" in _run_metrics(ADMIN)


def test_one_check_serves_terms_and_the_promise_text(h):
    assert deal_source.fee_reason_now() == "pilot" or deal_source.fee_reason_now() in ("switch_off", "charged")
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    assert deal_source.fee_reason_now() == "pilot" and deal_source.fee_charging_now() is False
    assert gate.set_pilot_mode(ADMIN, False)["kind"] == "ok"
    now = deal_source.fee_reason_now()
    assert (now == "charged") == deal_source.fee_charging_now() and now in ("charged", "switch_off")
