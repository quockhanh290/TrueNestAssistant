"""OPSACT turn 4 acceptance harness. Spec: .coord/opsact/spec.md section 5 + contract .coord/opsact/spec-4.md.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder.

Built on the turn 2 world (`w`: temp DB, NOW = 22/11/2026 00:30 VN = a Sunday, fake Telegram, no network).
* The system edge is fake and only reachable the way spec-4 section 1 says: `subprocess.run` with an argument list
  (journalctl, systemctl), files named by env (TRUENEST_LOG_DIR, BOT_HEALTH_DIR, OPS_SSHD_CONFIG, OPS_ALERT_DIR).
* Every other program asked for answers rc 1, and a shell or a string command is an AssertionError.
* webapp.log lines are written in db/logsetup.FORMAT with the host clock (time.localtime), the way the web writes them.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import subprocess
import time
from types import SimpleNamespace

import pytest

from opsact_r2_harness import ADMIN, BROKER, DAY, HOUR, NOW, STRANGER, VN, coded, flat, need  # noqa: F401

SYSTEM = "account.ops_signals_system"
SIGNALS = ("ssh_login", "ssh_password", "webapp_dev", "queue_stuck", "web_slow", "web_5xx", "restore_fail",
           "service_silent")
KNOWN_FP = "SHA256:KnownLegionKeyAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
KNOWN_FP2 = "SHA256:KnownHatchKeyBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB"
ODD_FP = "SHA256:OddStrangerKeyCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC"
FULL_IP = "203.0.113.77"
FULL_IP6 = "2001:db8:85a3::8a2e:370:7334"
WHITELIST = {"restart": {"web", "broker", "renter"}, "logs": {"web", "broker", "renter"},
             "rollback": {None}, "restore_test": {None}}
# (signal, code, asks first, op of the run or None)
ACTIONS = [("ssh_login", "ssh_view", False, None), ("ssh_login", "mine", False, None),
           ("ssh_password", "recheck", False, None),
           ("webapp_dev", "restart", True, "restart"),
           ("queue_stuck", "restart", True, "restart"), ("queue_stuck", "logs", False, "logs"),
           ("web_slow", "restart", True, "restart"), ("web_slow", "logs", False, "logs"),
           ("web_5xx", "logs", False, "logs"), ("web_5xx", "rollback", True, "rollback"),
           ("restore_fail", "restore_test", True, "restore_test"),
           ("service_silent", "restart", True, "restart"), ("service_silent", "logs", False, "logs")]
LABELS = {"ssh_login": [("Xem đăng nhập", "ssh_view"), ("Đúng là tôi", "mine")],
          "ssh_password": [("Đã siết, kiểm lại", "recheck")],
          "webapp_dev": [("Khởi động lại web", "restart")],
          "queue_stuck": [("Khởi động lại", "restart"), ("Xem log", "logs")],
          "web_slow": [("Khởi động lại web", "restart"), ("Xem log", "logs")],
          "web_5xx": [("Xem log", "logs"), ("Lùi bản", "rollback")],
          "restore_fail": [("Thử lại", "restore_test")],
          "service_silent": [("Khởi động lại", "restart"), ("Xem log", "logs")]}


def need4(module=SYSTEM, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"OPSACT r4: {module} chưa có ({exc})")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"OPSACT r4: {module}.{attr} chưa có")
    return getattr(mod, attr)


def vn(day, hour, minute=0):
    return dt.datetime(2026, 11, day, hour, minute, tzinfo=VN).timestamp()


def stamp(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)) + ",123"


def paragraphs(text):
    return text.split("\n\n")


class System:
    """The fake host: journal, systemctl, and every other program (rc 1)."""

    def __init__(self, clock):
        self.clock = clock
        self.journal = []          # (ts, message)
        self.journal_rc = 0
        self.timer = "disabled"
        self.calls = []

    def __call__(self, argv, *a, **kw):
        if isinstance(argv, (str, bytes)) or kw.get("shell"):
            raise AssertionError(f"OPSACT r4: subprocess with a shell or a string command: {argv!r}")
        argv = [str(x) for x in argv]
        self.calls.append(argv)
        name = os.path.basename(argv[0])
        rc, out = 1, ""
        if name == "journalctl":
            assert "short-unix" in argv, f"journalctl must ask -o short-unix: {argv}"
            rc = self.journal_rc
            out = "".join(f"{ts:.6f} vps sshd[{4000 + i}]: {msg}\n"
                          for i, (ts, msg) in enumerate(self.journal) if ts <= self.clock.t) if rc == 0 else ""
        elif name == "systemctl" and argv[1:] == ["is-enabled", "truenest-restore-test.timer"]:
            rc, out = (0 if self.timer == "enabled" else 1), self.timer + "\n"
        text = kw.get("text") or kw.get("universal_newlines") or kw.get("encoding") or kw.get("errors")
        return SimpleNamespace(returncode=rc, stdout=out if text else out.encode(), stderr="" if text else b"")


class R4:
    def __init__(self, w, mp, tmp_path):
        self.w, self.mp = w, mp
        w.use_env("staging")
        self.logs = tmp_path / "logs"
        self.health = tmp_path / "health"
        self.logs.mkdir()
        self.health.mkdir()
        self.sshd = tmp_path / "sshd_config"
        self.sshd.write_text("PasswordAuthentication no\nPermitRootLogin prohibit-password\n", encoding="utf-8")
        self.webapp = self.logs / "webapp.log"
        self.webapp.write_text("", encoding="utf-8")
        mp.setenv("TRUENEST_LOG_DIR", str(self.logs))
        mp.setenv("BOT_HEALTH_DIR", str(self.health))
        mp.setenv("OPS_SSHD_CONFIG", str(self.sshd))
        mp.setenv("OPS_SSH_KNOWN_FP", f"{KNOWN_FP}, {KNOWN_FP2}")
        mp.setenv("OPS_HOST_ENV", "staging")
        mp.delenv("WEBAPP_DEV", raising=False)
        self.sys = System(w.clock)
        mp.setattr(subprocess, "run", self.sys)

    def __getattr__(self, name):
        return getattr(self.w, name)

    # ------------------------------------------------------------- the host
    def login_key(self, fp=ODD_FP, user="root", ip=FULL_IP, ago=60):
        self.sys.journal.append((self.w.t - ago, f"Accepted publickey for {user} from {ip} port 50122 ssh2: "
                                                 f"ED25519 {fp}"))

    def login_password(self, user="root", ip=FULL_IP, ago=60):
        self.sys.journal.append((self.w.t - ago, f"Accepted password for {user} from {ip} port 50122 ssh2"))

    def probes(self, n, ago=600):
        for i in range(n):
            self.sys.journal.append((self.w.t - ago - i, f"Failed password for invalid user admin from "
                                                          f"198.51.100.{i % 250} port {1000 + i} ssh2"))

    def password_on(self, on=True):
        self.sshd.write_text(f"PasswordAuthentication {'yes' if on else 'no'}\n", encoding="utf-8")

    def access(self, n, ms, code=200, method="GET", path="/api/v2/listings", ago=60, level="INFO",
               logger="webapp.access"):
        with open(self.webapp, "a", encoding="utf-8") as f:
            for i in range(n):
                f.write(f"{stamp(self.w.t - ago - i % 30)} {level} {logger} [4242] {method} {path} {code} {ms}ms\n")

    def raw(self, *lines, ago=60):
        with open(self.webapp, "a", encoding="utf-8") as f:
            for line in lines:
                f.write(f"{stamp(self.w.t - ago)} {line}\n")

    def heartbeat(self, kind, silent_for):
        """A bot whose last successful Bot API call was `silent_for` seconds ago."""
        path = self.health / f"telegram-heartbeat-{kind}.json"
        start = self.w.t - silent_for
        path.write_text(json.dumps({"started_at": start - 60, "last_success": start}), encoding="utf-8")
        return start

    def marker(self, key, age=120):
        from tgkit import admin_notify
        p = admin_notify._marker(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("", encoding="utf-8")
        os.utime(p, (self.w.t - age, self.w.t - age))
        return p

    def outbox(self, age=11 * 60):
        import db
        with self.w.past(age):
            return db.queue_notification("admin_action_notice", payload={"broker_id": BROKER, "text": "x"},
                                         path=self.w.path)

    def table(self, name):
        if name in ("send_queue", "renter_message_queue"):
            from db import renter
            renter.migrate(path=self.w.path)      # the renter bot creates these on start (db/renter.py)
        rows = self.w.sql("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,))
        assert rows, f"harness: bảng {name} không có trong DB thử (db.init_db)"

    # ------------------------------------------------------------- scenarios (one alert each, at NOW)
    def seed(self, signal):
        if signal == "ssh_login":
            self.login_key()
        elif signal == "ssh_password":
            self.password_on()
            self.probes(12)
        elif signal == "webapp_dev":
            self.mp.setenv("WEBAPP_DEV", "1")
        elif signal == "queue_stuck":
            self.outbox()
        elif signal == "web_slow":
            self.access(20, 3500)
        elif signal == "web_5xx":
            self.access(5, 7, code=500)
        elif signal == "restore_fail":
            self.marker("unit:truenest-restore-test.service")
        elif signal == "service_silent":
            self.heartbeat("broker", 9 * 60)
            self.heartbeat("renter", 10)
        else:
            raise AssertionError(signal)

    def raised(self, signal):
        """Scan once; the only alert of `signal`: (alert id, text sent, [(label, code)])."""
        need4()
        before = len(self.w.sink.delivered)
        self.w.scan()
        rows = self.w.alerts(signal)
        assert len(rows) == 1, f"OPSACT r4: {signal} must raise exactly one alert, got {rows}"
        aid = rows[0]["id"]
        for text, buttons in self.w.sink.delivered[before:]:
            if any(d.startswith(f"act:{self.w.env}:{aid}:") for _, d in flat(buttons)):
                return aid, text, coded(buttons, aid)
        pytest.fail(f"OPSACT r4: {signal} alert {aid} was not sent with act:{self.w.env}:{aid}:<code> buttons")

    def ready(self, signal):
        self.seed(signal)
        return self.raised(signal)

    def sent(self, signal=None):
        """Texts delivered since the start for `signal` (by its alert ids)."""
        ids = {r["id"] for r in self.w.alerts(signal)}
        out = []
        for text, buttons in self.w.sink.delivered:
            if any(int(d.split(":")[2]) in ids for _, d in flat(buttons) if d.startswith("act:")):
                out.append(text)
        return out

    def do(self, aid, code):
        first = self.w.act(aid, code)
        assert first["kind"] == "confirm", first
        return self.w.act(aid, code + ".ok")

    def everything(self):
        """Every stored or shown string of OPSACT, for the 'no full IP / no token' rule."""
        parts = [json.dumps(self.w.sql("SELECT * FROM ops_alerts"), ensure_ascii=False),
                 json.dumps(self.w.sql("SELECT * FROM ops_action_log"), ensure_ascii=False)]
        parts += [t for t, _ in self.w.sink.calls]
        return "\n".join(parts)


@pytest.fixture
def r4(w, monkeypatch, tmp_path):
    return R4(w, monkeypatch, tmp_path)
