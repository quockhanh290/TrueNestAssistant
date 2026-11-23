"""OPSACT turn 5 acceptance harness. Spec: .coord/opsact/spec.md section 6 + contract .coord/opsact/spec-5.md.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder.

Built on the turn 2 world (`w`: temp DB, NOW = 22/11/2026 00:30 VN, fake Telegram, no network).
Rows are seeded through the project's own functions (kho_review.offer_pairs/set_label, photo_retry.record/finish,
share.create_listing_report, the turn 2 deal helpers); SQL only where no setter exists (a listing row, an expired
duplicate question, a synthetic ops_alerts row for the ordering rule).
"""
import importlib
import json
import uuid

import pytest

from opsact_r2_harness import (ADMIN, BROKER, BROKER2, DAY, HOUR, NOW, STRANGER, VN, flat)  # noqa: F401

WEBAPP = "https://tn-staging.example.vn/app"
REVIEW_URL = WEBAPP + "/v2/admin/khoreview"
DATA_SIGNALS = ("kho_wait", "photo_fail", "report_wait")


def need5(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"OPSACT r5: {module} chưa có ({exc})")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"OPSACT r5: {module}.{attr} chưa có")
    return getattr(mod, attr)


def paragraphs(text):
    return text.split("\n\n")


def buttons_of(buttons):
    """[(label, data)] where data is a str callback or a dict (web_app)."""
    return [(b[0], b[1]) for row in (buttons or []) for b in row]


class R5:
    def __init__(self, w, mp):
        self.w, self.mp = w, mp
        from core import config
        mp.setattr(config, "WEBAPP_URL", WEBAPP, raising=False)

    def __getattr__(self, name):
        return getattr(self.w, name)

    # ------------------------------------------------------------- seeding
    def listing(self, uid=BROKER, district="Hải Châu", status="submitted", building=None):
        lid = "lst" + uuid.uuid4().hex[:8]
        parsed = {"district": district}
        if building:
            parsed["building_name"] = building
        self.w.sql("INSERT INTO tg_listings (id, broker_id, parsed, status, created_at, updated_at) "
                   "VALUES (?, ?, ?, ?, ?, ?)",
                   (lid, uid, json.dumps(parsed, ensure_ascii=False), status, self.w.t - 5 * DAY, self.w.t - 5 * DAY))
        return lid

    def status(self, lid):
        return self.w.sql("SELECT status FROM tg_listings WHERE id=?", (lid,))[0]["status"]

    def events(self, lid, by="admin"):
        return self.w.sql("SELECT old_status, new_status, changed_by FROM tg_events WHERE listing_id=? AND changed_by=?"
                          " ORDER BY rowid", (lid, by))

    def pair(self, age):
        """One kho pair (two brokers) offered `age` seconds ago; returns (a, b)."""
        from db import kho_review
        a, b = self.listing(BROKER), self.listing(BROKER2)
        added = kho_review.offer_pairs([(a, b, 0.91)], source="lf", path=self.w.path, now=self.w.t - age)
        assert added == 1, "seeding: kho pair was not offered"
        return a, b

    def label(self, a, b, label="different"):
        from db import kho_review
        kho_review.set_label(ADMIN, a, b, label, path=self.w.path, now=self.w.t)

    def photo_failures(self, n, age=0):
        """n photos that used all their tries `age` seconds ago (photo_retry.record + 3 x finish('fail'))."""
        from db import photo_retry
        at = self.w.t - age
        lid = self.listing(BROKER)
        for i in range(n):
            photo_retry.record(lid, f"e{i}", "fetch", error="download failed", now=at - 3 * HOUR)
        for _ in range(3):
            for row in photo_retry.list_retries(listing_id=lid, status="pending"):
                photo_retry.finish(row, "fail", at, error="download failed")
        assert len(photo_retry.list_retries(listing_id=lid, status="failed")) == n
        return lid

    def report(self, lid, uid=BROKER, age=25 * HOUR, reason="rented"):
        from db import share
        with self.w.past(age):
            rid = share.create_listing_report("shr" + uuid.uuid4().hex[:9], lid, uid, reason, path=self.w.path)
        assert rid
        return rid

    def expired_question(self, age, status="expired"):
        self.w.sql("INSERT INTO listing_duplicate_holds (token, broker_id, draft_id, held_kind, old_ids, status,"
                   " created_at, updated_at) VALUES (?, ?, ?, 'listing', '[]', ?, ?, ?)",
                   ("dh" + uuid.uuid4().hex[:8], BROKER, "d" + uuid.uuid4().hex[:6], status,
                    self.w.t - age - DAY, self.w.t - age))

    def outbox_count(self):
        return self.w.sql("SELECT COUNT(*) n FROM outbox_notifications")[0]["n"]

    # ------------------------------------------------------------- reading
    def sent(self, signal, since=0):
        """(row, text, [(label, data)]) of the only alert of `signal`, from what scan delivered after `since`."""
        need5("account.ops_signals_data")
        rows = [r for r in self.w.alerts(signal)]
        assert rows, f"OPSACT r5: {signal} raised no alert"
        aid = rows[-1]["id"]
        for text, buttons in self.w.sink.delivered[since:]:
            datas = [d for _, d in buttons_of(buttons)]
            if f"act:{self.w.env}:{aid}:dismiss" in datas:
                return rows[-1], text, buttons_of(buttons)
        pytest.fail(f"OPSACT r5: {signal} alert {aid} was not sent with a Bỏ qua act:{self.w.env}:{aid}:dismiss button")

    def raise_one(self, signal):
        before = len(self.w.sink.delivered)
        self.w.scan()
        rows = self.w.alerts(signal)
        assert len(rows) == 1, f"OPSACT r5: {signal} must raise exactly one alert, got {rows}"
        return self.sent(signal, before)

    def audit(self):
        have = {r["name"] for r in self.w.sql("SELECT name FROM sqlite_master WHERE type='table'")}
        if "ops_admin_audit" not in have:
            return []
        return self.w.sql("SELECT * FROM ops_admin_audit ORDER BY id")


@pytest.fixture
def r5(w, monkeypatch):
    return R5(w, monkeypatch)


def codes(buttons, aid, env="staging"):
    head = f"act:{env}:{aid}:"
    return [(label, data[len(head):]) for label, data in buttons if isinstance(data, str) and data.startswith(head)]
