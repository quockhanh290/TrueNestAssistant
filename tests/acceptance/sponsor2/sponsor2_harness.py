"""SPONSOR2 (07/12/2026) — harness: căn tài trợ đợt 2 (giữ chỗ / trừ khi khách mở / nhả, mục riêng trang khách, ô tích).

ACCEPTANCE FILE: Opus viết trước code. Codex không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
Hợp đồng (tên hàm, route, khoá trả về) ghi ở README.md cùng thư mục, mục «Hợp đồng».

Dựng trên thế giới COMPARE (tests/acceptance/compare/compare_harness.py): SQLite tạm, MỘT đồng hồ giả (bắt đầu ở
giờ thật), máy chủ HTTP thật, hai token bot. Hàm sản phẩm mới chỉ gọi qua need()/prod(): thiếu = AssertionError
trong đúng ca đó, không vỡ cả tệp.
"""
import json
import pathlib
import sqlite3
import sys
from contextlib import closing
from unittest.mock import patch

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "compare"))

from compare_harness import (  # noqa: E402,F401
    B1, B2, B3, B4, B5, B6, BROKER_TOKEN, DAY, HOUR, H, L, M, OTHER_TG, RENTER_TG, ROOT, ROUTE, SALE_TOKEN, SON_TRA,
    T, THIRD_TG, CWorld, Http, need, prod, vn_date, walk_keys,
)

ADMIN = 99021
PRICE = 5000


def _clear_settings_cache():
    try:
        from db import settings
    except ImportError:
        return
    for name in ("_CACHE", "_cache"):
        cache = getattr(settings, name, None)
        if isinstance(cache, dict):
            cache.clear()


class SWorld(CWorld):
    # ---- switches ------------------------------------------------------------------------------------
    def setting(self, key, value):
        from core import config
        from db import settings
        with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN):
            settings.set(key, value, ADMIN)
        _clear_settings_cache()

    def switch(self, on):
        self.setting("SPONSOR_ENABLED", bool(on))

    # ---- product modules ------------------------------------------------------------------------------
    @property
    def so(self):
        return prod("db.sponsor_offers")

    @property
    def credit(self):
        return prod("db.sponsor_credit")

    # ---- renter side ----------------------------------------------------------------------------------
    def opt_in(self, tg=RENTER_TG, on=True, channel="renter_app", lang="vi"):
        fn = need("db.sponsor_offers", "set_opt_in")
        return fn(tg, on, channel, lang, self.clock.t)

    def opted_in(self, tg=RENTER_TG):
        return need("db.sponsor_offers", "opted_in")(tg)

    def consent_rows(self, tg=RENTER_TG):
        try:
            return self.q("SELECT * FROM renter_consent WHERE renter_telegram_id=? AND doc='sponsored'"
                          " ORDER BY rowid", tg)
        except sqlite3.OperationalError:
            return []

    def offers(self, rid, tg=RENTER_TG):
        body, code = prod("webapp.api_renter").get_offers(tg, rid, now=self.clock.t)
        assert code == 200, (code, body)
        return body

    def open_home(self, rid, key, tg=RENTER_TG):
        return prod("webapp.api_renter").get_offer_home(tg, rid, key, now=self.clock.t)

    # ---- broker side ----------------------------------------------------------------------------------
    def grant(self, uid, n):
        self.named_broker(uid)
        self.credit.grant(uid, n, actor="admin", note="sponsor2 test")

    def good_home(self, uid, price=11_500_000, **parsed):
        """A listing that passes db.sponsor_rules.listing_gaps (đợt 1) and fits the scene request."""
        base = dict(building_name="Monarchy", area_m2=66, pet_policy="allowed", furnishing="full",
                    bathrooms=2, deposit_months=1, min_lease_months=6, primary_phone="0905123456",
                    available_from=vn_date(self, 3))
        base.update(parsed)
        base = {k: v for k, v in base.items() if v is not None}
        lid = self.home(uid, price, **base)
        self.lift_to_50(lid)
        return lid

    def send(self, uid, mr, lid):
        fn = need("db.sponsor_offers", "send")
        return fn(mr, uid, lid, now=self.clock.t)

    def release_due(self):
        return need("db.sponsor_offers", "release_due")(now=self.clock.t)

    def holds(self, uid=None):
        if uid is None:
            return self.q("SELECT * FROM sponsor_holds ORDER BY id")
        return self.q("SELECT * FROM sponsor_holds WHERE broker_id=? ORDER BY id", uid)

    def ledger(self, uid=None):
        if uid is None:
            return self.q("SELECT kind, delta, ref, broker_id FROM sponsor_credit_ledger ORDER BY id")
        return self.q("SELECT kind, delta, ref, broker_id FROM sponsor_credit_ledger WHERE broker_id=? ORDER BY id",
                      uid)

    def gaps_ok(self, lid):
        rules = prod("db.sponsor_rules")
        return rules.listing_gaps(self.db.get_listing(lid), now=self.clock.t)

    # ---- natural round: FULL by default (Khanh 07/12, H9) ---------------------------------------------
    FILLER = B6

    def scene(self, tg=RENTER_TG, lang="vi", full=True):
        """Sample D (4 natural brokers) + with full=True a fifth natural broker (B6) so the round reaches its cap of
        5 (LEAD_BROKERS_PER_ROUND) — the only state in which a sponsored home may be sent (H9)."""
        rid, mr, ids = super().scene(tg=tg, lang=lang)
        self._last_ids = ids
        if full:
            ids["f"] = self.home(self.FILLER, 11_800_000, building_name="Pearl", area_m2=67, pet_policy="allowed",
                                 available_from=vn_date(self, 3), furnishing="full", bathrooms=2)
            self.offer(self.FILLER, mr, [ids["f"]])
        return rid, mr, ids

    def full_request(self, tg, lang="vi"):
        """A second renter request whose natural round is full: the same five natural brokers send."""
        rid = self.request({"areas": SON_TRA, "district": "Sơn Trà"}, tg=tg, lang=lang)
        mr = self.mr_of(rid)
        ids = self._last_ids
        for uid, key in ((H, "e"), (M, "b"), (T, "c"), (L, "a"), (self.FILLER, "f")):
            self.offer(uid, mr, [ids[key]])
        return rid, mr

    def is_full(self, mr):
        lp = prod("db.lead_priority")
        state = lp.round_state(mr, self.clock.t)
        return lp.held_count(mr, include_renter_asked=False) >= state["cap"]

    # ---- one ready scene ------------------------------------------------------------------------------
    def ready(self, opt_in=True, switch=True, credits=3, sponsor=B1, full=True):
        """Sample D (10 natural homes not needed: 5 natural homes, 4 brokers) + one more broker with an eligible
        listing and credits. Returns rid, mr, ids, sponsor listing id."""
        if switch:
            self.switch(True)
        rid, mr, ids = self.scene(full=full)
        if opt_in:
            self.opt_in(RENTER_TG, True)
        lid = self.good_home(sponsor)
        if credits:
            self.grant(sponsor, credits)
        return rid, mr, ids, lid


def sponsored_block(page):
    """None when the renter page has no sponsored section; else the dict {title, label, homes}."""
    block = page.get("sponsored")
    if not block:
        return None
    assert isinstance(block, dict) and isinstance(block.get("homes"), list), block
    return block


def sponsored_keys(page):
    block = sponsored_block(page)
    return [h["key"] for h in block["homes"]] if block else []


@pytest.fixture
def rw(monkeypatch, tmp_path):
    return SWorld(monkeypatch, str(tmp_path / "sponsor2.db"))


@pytest.fixture
def app(rw, monkeypatch):
    server = prod("webapp.server")
    monkeypatch.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setattr(server, "RENTER_BOT_TOKEN", SALE_TOKEN, raising=False)
    monkeypatch.setattr(server, "DEV_MODE", False)
    h = Http(server)
    h.world = rw
    yield h
    h.close()


def dumps(value):
    return json.dumps(value, ensure_ascii=False, default=str)


def read(*parts):
    with open(pathlib.Path(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def q_one(path, sql, *args):
    with closing(sqlite3.connect(path)) as conn:
        return conn.execute(sql, args).fetchone()
