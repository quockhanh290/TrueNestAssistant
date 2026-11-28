"""OPSACT turn 6 acceptance harness. Contract: .coord/opsact/spec-6.md (S10, S11, S14, S19, S21, S25).

Built on the turn 4 world (`r4`: temp DB, fake journal/systemctl, webapp.log written in db/logsetup.FORMAT, env staging).
New here: `webapp.security` lines, the S14 baseline file, deploy-{env}.json, ai_calls rows with ok, the maps counter.
"""
import importlib
import json
import os

import pytest

from opsact_r2_harness import ADMIN, DAY, HOUR, coded, flat  # noqa: F401
from opsact_r4_harness import R4, stamp  # noqa: F401

GAPS = "account.ops_signals_gaps"
SIGNALS = ("admin_stranger", "login_probe", "unlimited_changed", "deploy_fail", "ai_fail", "maps_usage")
LABELS = {"admin_stranger": [("Xem log", "logs")], "login_probe": [("Xem log", "logs")],
          "unlimited_changed": [("Đúng là tôi", "ack")], "deploy_fail": [("Xem log", "logs")],
          "ai_fail": [("Xem log", "logs")], "maps_usage": None}   # maps: a url button, checked on its own
BILLING = "https://console.cloud.google.com/billing"
STRANGER_TG = 5550123


def need6(module=GAPS):
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"OPSACT r6: {module} chưa có ({exc})")


def paragraphs(text):
    return text.split("\n\n")


class R6(R4):
    def __init__(self, w, mp, tmp_path):
        super().__init__(w, mp, tmp_path)
        self.alerts_dir = tmp_path / "alerts"
        self.alerts_dir.mkdir(exist_ok=True)
        mp.setenv("OPS_ALERT_DIR", str(self.alerts_dir))
        mp.setenv("UNLIMITED_TELEGRAM_IDS", "111,222")
        mp.delenv("OPS_MAPS_DAILY_LIMIT", raising=False)

    # ------------------------------------------------------------- S10 / S11: webapp.security lines
    def sec(self, code, ip="203.0.113.x", tg="-", path="/api/me", n=1, ago=60):
        for i in range(n):
            self.raw(f"WARNING webapp.security [4242] sec {code} ip={ip} tg={tg} {path}", ago=ago + i % 20)

    # ------------------------------------------------------------- S14
    @property
    def baseline(self):
        return self.alerts_dir / "unlimited-ids.sha"

    def set_unlimited(self, value):
        self.mp.setenv("UNLIMITED_TELEGRAM_IDS", value)

    # ------------------------------------------------------------- S19
    def deploy(self, result, hash="0123456789ab", ago=300, env="staging"):
        (self.alerts_dir / f"deploy-{env}.json").write_text(
            json.dumps({"hash": hash, "env": env, "at": self.w.t - ago, "result": result}), encoding="utf-8")

    # ------------------------------------------------------------- S21
    def ai_calls(self, ok, n, ago=600, module="listing_ai"):
        from ai import ai_budget
        from db.core import connect
        from contextlib import closing
        with closing(connect(self.w.path)) as conn:
            ai_budget._migrate(conn)
            for i in range(n):
                conn.execute("INSERT INTO ai_calls (actor_id, role, module, called_at, vn_day, cost_usd, ok) "
                             "VALUES (?,?,?,?,?,?,?)",
                             (BROKER_ID, "broker", module, self.w.t - ago - i, "2026-11-22", 0.001, 1 if ok else 0))
            conn.commit()

    # ------------------------------------------------------------- S25
    def maps(self, n):
        from db import ops_act
        for _ in range(n):
            ops_act.bump_counter("maps_url", now=self.w.t, path=self.w.path)

    # ------------------------------------------------------------- scenarios
    def seed(self, signal):
        if signal == "admin_stranger":
            self.sec(403, tg=STRANGER_TG, path="/api/admin/settings")
        elif signal == "login_probe":
            self.sec(401, n=20)
        elif signal == "unlimited_changed":
            need6()
            self.w.scan()                       # first scan only writes the baseline
            self.set_unlimited("111,222,333")
        elif signal == "deploy_fail":
            self.deploy("fail")
        elif signal == "ai_fail":
            self.ai_calls(False, 5)
        elif signal == "maps_usage":
            self.maps(1000)
        else:
            raise AssertionError(signal)

    def raised(self, signal):
        before = len(self.w.sink.delivered)
        self.w.scan()
        rows = self.w.alerts(signal)
        assert len(rows) == 1, f"OPSACT r6: {signal} must raise exactly one alert, got {rows}"
        aid = rows[0]["id"]
        head = f"act:{self.w.env}:{aid}:"
        for text, buttons in self.w.sink.delivered[before:]:
            pairs = [(b[0], b[1]) for row in (buttons or []) for b in row]
            if head + "dismiss" in [d for _, d in pairs if isinstance(d, str)]:
                return aid, text, [(label, d[len(head):] if isinstance(d, str) else d) for label, d in pairs]
        pytest.fail(f"OPSACT r6: {signal} alert {aid} was not sent with a Bỏ qua button")

    def ready(self, signal):
        self.seed(signal)
        return self.raised(signal)


BROKER_ID = 7001


@pytest.fixture
def r6(w, monkeypatch, tmp_path):
    return R6(w, monkeypatch, tmp_path)
