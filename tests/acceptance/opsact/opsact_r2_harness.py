"""OPSACT turn 2 acceptance harness. Spec: .coord/opsact/spec.md sections 0, 1, 2, 3, 8.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder.

* DB: a fresh temp file per test (opsbot2b `dbp`), schema and rows through the project's own functions; SQL only for
  what has no setter (the frozen fee terms of a deal, legacy values, fault triggers).
* Clock: NOW is 22/11/2026 00:30 in Viet Nam = 21/11 17:30 UTC = 21/11 10:30 in Calgary, so a date or hour taken
  from UTC or from the host zone cannot pass by accident.
* Telegram: admin_notify._post is the opsbot2b Wire; every non-local socket and every urlopen fails.
* Only names from the spec are used: scan, act, send_ops_sync, the CLI, the two tables, the callback format.
"""
import contextlib
import datetime as dt
import importlib
import io
import json
import re
from urllib.parse import unquote
import pathlib
import socket
import sqlite3
import sys
import time
import urllib.request

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (str(ROOT), str(HERE.parent / "opsbot2b")):
    if p not in sys.path:
        sys.path.insert(0, p)

from opsbot2b_harness import (ADMIN, BROKER, BROKER2, BROKER_TOKEN, OPS_TOKEN, STRANGER, FakeBot, Race,  # noqa: E402,F401
                              admin_env, broker_ctx, broker_row, dbp, deal_row, load_ops_bot, ops_cb, outbox_rows,
                              run, wire)

VN = dt.timezone(dt.timedelta(hours=7))
NOW = dt.datetime(2026, 11, 22, 0, 30, tzinfo=VN).timestamp()
HOUR = 3600
DAY = 86400
BROKER3 = 8103

# Money: written to the dong ("1.234.567đ"; format_vnd would say "1,2tr") and never like the commission.
FEE = 1_234_567
COMMISSION = 47_000_000

DISMISS = ("Bỏ qua", "dismiss")
BUTTONS = {
    "bill_wait": [("Đã nhận tiền", "confirm"), ("Chưa thấy tiền", "reject"), DISMISS],
    "premium_wait": [("Duyệt", "approve"), ("Từ chối", "reject"), DISMISS],
    "premium_due": [("Nhắc gia hạn", "remind"), DISMISS],
    "fee_overdue": [("Nhắc trả phí", "remind"), DISMISS],
}
ACTIONS = [("bill_wait", "confirm"), ("bill_wait", "reject"), ("premium_wait", "approve"),
           ("premium_wait", "reject"), ("premium_due", "remind"), ("fee_overdue", "remind")]
SIGNALS = list(BUTTONS)
BUSINESS_TABLES = ("brokers", "deals", "premium_requests", "outbox_notifications")


def need(module, attr=None):
    try:
        mod, missing = importlib.import_module(module), None
    except ImportError as exc:
        mod, missing = None, str(exc)
    if missing is not None:
        pytest.fail(f"OPSACT r2: {module} chưa có ({missing})")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"OPSACT r2: {module}.{attr} chưa có")
    return getattr(mod, attr)


def flat(buttons):
    return [(str(b[0]), str(b[1])) for row in (buttons or []) for b in row]


def coded(buttons, alert_id, env="staging", pair=None):
    """[(label, code)]; every callback must be act:{env}:{id}:{code}.

    PAIRLOG 01/12: điều phối cho phép nút Xem dòng thời gian: ĐÚNG MỘT nút web_app có url
    .../v3/admin/timeline/<request>/<broker> (khớp `pair` nếu có) được đứng cạnh các nút callback; nó không vào
    danh sách trả về. Mọi nút khác vẫn phải là callback act:."""
    out, head, web, broker_web = [], f"act:{env}:{alert_id}:", [], []
    # OPSLOG 06/12 (Khanh): with an https app address every ops message starts with exactly one row
    # «Xem chi tiết» -> /v3/admin/ops/<id>; it is checked and left out, every other button is checked as before.
    buttons = [list(r) for r in (buttons or [])]
    detail = [r for r in buttons if any("/v3/admin/ops/" in str(b[1]) for b in r)]
    assert len(detail) <= 1, f"more than one «Xem chi tiết» row: {detail}"
    if detail:
        assert buttons[0] is detail[0] and len(detail[0]) == 1 and detail[0][0][0] == "Xem chi tiết", detail
        assert re.fullmatch(r"\{'web_app': \{'url': 'https://[^']+/v3/admin/ops/[^/']+'\}\}", str(detail[0][0][1])), detail
        buttons = buttons[1:]
    for label, data in flat(buttons):
        if data.startswith("{'web_app'"):
            # ADMINBROKERS luot 2 (191cd47b, 05/12), 29599914: the ops alert about a broker may carry ONE «Xem môi giới»
            # web_app button -> /v3/admin/brokers/<id>; like the timeline button it is checked and left out.
            if re.fullmatch(r"\{'web_app': \{'url': 'https://[^']+/v3/admin/brokers/\d+'\}\}", data):
                assert not broker_web, f"more than one «Xem môi giới» button: {broker_web + [label]}"
                broker_web.append(label)
                continue
            m = re.fullmatch(r"\{'web_app': \{'url': '(https://[^']+)/v3/admin/timeline/([^/']+)/(\d+)'\}\}", data)
            assert m, f"web_app button {data!r} is not the timeline link"
            if pair is not None:
                assert (unquote(m.group(2)), int(m.group(3))) == (str(pair[0]), int(pair[1])), f"timeline pair {data!r}"
            web.append(label)
            continue
        assert data.startswith(head), f"callback {data!r}, expected {head}<code>"
        out.append((label, data[len(head):]))
    assert len(web) <= 1, f"more than one web_app button: {web}"
    if pair is not None:
        assert len(web) == 1, f"the timeline web_app button is missing: {web}"
    return out


def json_values(text):
    """Every JSON value printed on stdout; anything else there is an error."""
    dec, out, rest = json.JSONDecoder(), [], text.strip()
    while rest:
        value, end = dec.raw_decode(rest)
        out.append(value)
        rest = rest[end:].strip()
    return out


class Sink:
    """The `send` given to scan()."""

    def __init__(self):
        self.calls = []       # every attempt
        self.delivered = []   # the attempts that returned True
        self.fail = False
        self.raises = False
        self.hook = None

    def __call__(self, text, buttons):
        self.calls.append((text, buttons))
        if self.hook:
            self.hook()
        if self.raises:
            raise RuntimeError("telegram down")
        if self.fail:
            return False
        self.delivered.append((text, buttons))
        return True


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class World:
    def __init__(self, path, wire, clock, monkeypatch):
        self.path, self.wire, self.clock, self.mp = path, wire, clock, monkeypatch
        self.sink = Sink()
        self.env = "staging"

    # ---------------------------------------------------------------- clock
    @property
    def t(self):
        return self.clock.t

    def at(self, t):
        self.clock.t = t

    def after(self, seconds):
        self.clock.t += seconds

    @contextlib.contextmanager
    def past(self, seconds):
        keep = self.clock.t
        self.clock.t = keep - seconds
        try:
            yield
        finally:
            self.clock.t = keep

    def use_env(self, env):
        self.env = env
        self.mp.setenv("TRUENEST_ENV", env)

    # ---------------------------------------------------------------- doors
    def scan(self, send=None):
        fn = need("account.ops_act", "scan")
        return fn(now=self.t, path=self.path, send=send or self.sink)

    def act(self, alert_id, code, actor=ADMIN):
        fn = need("account.ops_act", "act")
        return fn(alert_id, code, actor, now=self.t, path=self.path)

    def cli(self, *argv):
        main = need("tgkit.ops_report", "main")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(["--env", self.env, *[str(a) for a in argv]])
        return rc, out.getvalue().strip(), err.getvalue()

    def press(self, alert_id, code, actor=ADMIN):
        """One tap as production does it: one CLI call, JSON on stdout, the broker message queued."""
        rc, out, err = self.cli("act", alert_id, code, "--actor", actor)
        assert rc == 0, f"OPSACT r2: `act` CLI exit {rc} for {code!r}: {out} {err}"
        values = json_values(out)
        assert len(values) == 1, f"stdout must be one JSON value: {out!r}"
        assert set(values[0]) == {"ok", "kind", "text", "buttons"}
        # the environment label is asserted in test_opsact_r2_display.py; the rule tests compare the bare text
        label = {"staging": "[Bản thử] ", "prod": ""}.get(self.env, f"[{self.env}] ")
        return {**values[0], "text": values[0]["text"].removeprefix(label)}

    def do(self, alert_id, code):
        asked = self.press(alert_id, code)
        assert asked["kind"] == "confirm", asked
        return self.press(alert_id, code + ".ok")

    # ---------------------------------------------------------------- reading
    def sql(self, query, args=()):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            rows = [dict(r) for r in conn.execute(query, args).fetchall()]
            conn.commit()
            return rows
        finally:
            conn.close()

    def alerts(self, signal=None):
        rows = self.sql("SELECT * FROM ops_alerts ORDER BY id")
        return [r for r in rows if signal in (None, r["signal"])]

    def alert(self, alert_id):
        return self.sql("SELECT * FROM ops_alerts WHERE id=?", (alert_id,))[0]

    def log(self):
        return self.sql("SELECT * FROM ops_action_log ORDER BY id")

    def notices(self):
        return [r["payload"] for r in outbox_rows(self.path, "admin_action_notice")]

    def business(self):
        have = {r["name"] for r in self.sql("SELECT name FROM sqlite_master WHERE type='table'")}
        return {t: (self.sql(f"SELECT * FROM {t} ORDER BY 1") if t in have else []) for t in BUSINESS_TABLES}

    # ---------------------------------------------------------------- seeding
    def broker(self, uid, display_name=None, username=None):
        import db
        db.get_or_create_broker(uid, username=username, display_name=display_name, path=self.path)
        return uid

    def pronoun(self, uid, value):
        import db
        db.update_broker(uid, path=self.path, pronoun=value)

    def deal(self, broker=BROKER, age=DAY, fee=FEE, commission=COMMISSION):
        import db
        did = db.create_deal(broker, client_name="Khách", commission_vnd=commission,
                             closed_at=self.t - age, path=self.path)
        self.sql("UPDATE deals SET source='truenest', fee_rate=0.3, fee_vnd=?, fee_reason='charged' WHERE id=?",
                 (fee, did))
        return did

    def bill(self, broker=BROKER, age=30 * HOUR, fee=FEE, commission=COMMISSION, closed=2 * DAY):
        import db
        did = self.deal(broker, closed, fee, commission)
        assert db.set_deal_bill_sent(did, sent_at=self.t - age, path=self.path)
        return did

    def request(self, broker=BROKER, age=30 * HOUR, tier="premium"):
        import db
        with self.past(age):
            return db.create_premium_request(broker, tier, path=self.path)

    def premium(self, broker=BROKER, left=2 * DAY, tier="premium"):
        import db
        exp = None if left is None else self.t + left
        db.update_broker(broker, path=self.path, tier=tier, tier_expires_at=exp)
        return exp

    def pilot(self, on):
        from db import gate
        assert gate.set_pilot_mode(ADMIN, on, path=self.path)["kind"] == "ok"

    def waive(self, deal_id):
        from db import gate
        self.pilot(True)
        gate.mark_deal_fee_waived(deal_id, path=self.path)
        self.pilot(False)

    def seed(self, signal, broker=BROKER):
        return {"bill_wait": lambda: self.bill(broker),
                "premium_wait": lambda: self.request(broker),
                "premium_due": lambda: self.premium(broker),
                "fee_overdue": lambda: self.deal(broker, age=8 * DAY)}[signal]()

    def raised(self, signal):
        """The only alert of `signal` after one scan: (row, text sent, buttons sent)."""
        before = len(self.sink.delivered)
        self.scan()
        rows = self.alerts(signal)
        assert len(rows) == 1, f"{signal}: {rows}"
        for text, buttons in self.sink.delivered[before:]:
            if any(d.startswith(f"act:{self.env}:{rows[0]['id']}:") for _, d in flat(buttons)):
                return rows[0], text, buttons
        pytest.fail(f"{signal}: alert {rows[0]['id']} was not sent as act:{self.env}:{rows[0]['id']}:<code>")

    def ready(self, signal, broker=BROKER):
        made = self.seed(signal, broker)
        row, text, buttons = self.raised(signal)
        return made, row["id"], text, buttons


@pytest.fixture
def no_network(monkeypatch):
    real = socket.socket.connect

    def connect(sock, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("127.0.0.1", "::1", "localhost"):
            raise AssertionError(f"test tried the network: {host}")
        return real(sock, address)

    def urlopen(*a, **kw):
        raise AssertionError("test tried urllib.request.urlopen")

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)


@pytest.fixture
def w(dbp, wire, no_network, monkeypatch, tmp_path):
    from core import config
    from db import vntime
    from tgkit import ops_report
    clock = Clock(NOW)
    monkeypatch.setattr(time, "time", clock)
    monkeypatch.setattr(vntime, "now", lambda: vntime.from_ts(clock.t))
    monkeypatch.setattr(ops_report, "_now", clock)
    monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset({ADMIN}))
    monkeypatch.setenv("OPS_ALERT_DIR", str(tmp_path / "alerts"))
    # FEETOGGLE 04/12: nợ chỉ chặn/nhắc khi đang thu phí (Q1 «treo»)
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "true")
    world = World(dbp, wire, clock, monkeypatch)
    world.pronoun(BROKER, "anh")
    world.pronoun(BROKER2, "chị")
    return world


class BeforeSQL:
    """Run `change` right before the first statement that starts with `head`: after every check of the caller,
    before its write. A SELECT-then-UPDATE implementation cannot pass."""

    def __init__(self, monkeypatch, head, change):
        # REDFIX4 13/12: head may be a tuple; the hook fires at the first statement matching any of them
        heads = (head,) if isinstance(head, str) else tuple(head)
        self.heads, self.change, self.fired = tuple(h.lower() for h in heads), change, 0
        hook = self

        class Cur(sqlite3.Cursor):
            def execute(self, sql, *a):
                hook.see(sql)
                return super().execute(sql, *a)

        class Conn(sqlite3.Connection):
            def cursor(self, factory=Cur):
                return super().cursor(factory)

            def execute(self, sql, *a):
                hook.see(sql)
                return super().execute(sql, *a)

        real = sqlite3.connect

        def connect(*a, **kw):
            kw.setdefault("factory", Conn)
            return real(*a, **kw)

        monkeypatch.setattr(sqlite3, "connect", connect)

    def see(self, sql):
        low = " ".join(str(sql).lower().replace('"', "").replace("(", " (").split())
        if not self.fired and any(low.startswith(h + " ") for h in self.heads):
            self.fired = 1
            self.change()


@contextlib.contextmanager
def on_entry(fn, change):
    """Run `change` when `fn` is entered, however the caller imported it."""
    target, fired = fn.__code__, []

    def prof(frame, event, arg):
        if event == "call" and frame.f_code is target and not fired:
            fired.append(1)
            sys.setprofile(None)
            change()

    sys.setprofile(prof)
    try:
        yield fired
    finally:
        sys.setprofile(None)
