"""DEMANDHOOK lô A-5 — số đo cổng A1–A7 cho đợt thử (script chỉ đọc).

ACCEPTANCE FILE (rule R21): written by the gate (Opus). Do not edit, rename, skip or xfail.
Spec: .coord/demandhook-2026-11-29/spec.md lô A-5; định nghĩa cổng ở
docs/research/broker-onboarding-2026-11-29.md mục 4A (bảng cổng A1–A7).

HỢP ĐỒNG GIAO DIỆN cho người code — tệp mới ``scripts/ops/demandhook_gates.py``:
  compute_gates(db_path, now=None) -> dict[int, dict]
      Khoá ngoài = id nội bộ của MG (brokers.user_id), mọi MG trong bảng brokers.
      Khoá trong "A1".."A7":
        A1  đã bấm Bắt đầu (giá trị do người code chọn, test chỉ kiểm có khoá)
        A2  số giờ từ brokers.created_at tới lúc căn thứ 5 vào kho (đếm căn không phải
            nháp và không bị xoá, theo created_at); None khi chưa đủ 5 căn
        A3  tỷ lệ căn vào qua nhóm, số trong [0, 1] hoặc None
        A4  tỷ lệ căn lưu không phải hỏi hoặc chỉ hỏi 1 lượt, số trong [0, 1] hoặc None
        A5  số ngày lịch (giờ VN) trong 7 ngày trước ``now`` có ít nhất 1 căn mới (không nháp)
        A6  None (cổng này hỏi MG bằng lời, không có trong DB)
        A7  True khi MG đã tắt bản tin (brokers.notify_digest = 0), ngược lại False
      now: datetime có múi giờ hoặc None (= giờ hiện tại).
  CLI: ``python scripts/ops/demandhook_gates.py --db <đường dẫn>`` in ra từng MG (id + 7 cổng), thoát 0.
  Chỉ mở DB bằng ``sqlite3.connect("file:<path>?mode=ro", uri=True)``; không dùng db.connect.
  Không in tên, username hay SĐT — chỉ id nội bộ và số.
"""
import datetime as dt
import hashlib
import importlib.util
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

import db
from db import vntime

from dh_harness import NHS, ROOT, BotHarness

SCRIPT = ROOT / "scripts" / "ops" / "demandhook_gates.py"
NOW = dt.datetime(2026, 11, 29, 12, 0, tzinfo=vntime.VN_TZ)
P1, P2 = 8801, 8802
SECRETS = ("Nguyễn Bí Mật", "Trần Kín Đáo", "0905999888", "0905777666", "secretuser1", "secretuser2")


def load_script():
    if not SCRIPT.exists():
        pytest.fail(f"THIẾU tệp {SCRIPT.relative_to(ROOT)} (lô A-5 chưa code)", pytrace=False)
    spec = importlib.util.spec_from_file_location("demandhook_gates_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn = getattr(mod, "compute_gates", None)
    if not callable(fn):
        pytest.fail("THIẾU hàm compute_gates(db_path, now=None) trong scripts/ops/demandhook_gates.py",
                    pytrace=False)
    return mod


def _listing(uid, at, status="submitted"):
    created = db.create_listing(uid, raw_text="Cho thuê căn hộ test",
                                parsed={"district": NHS, "bedrooms": 1, "price_vnd": 9_000_000},
                                status="draft" if status == "draft" else "submitted")
    lid = created if isinstance(created, str) else created[0]
    return lid, vntime.to_ts(at)


def build(monkeypatch, tmp_path):
    h = BotHarness(monkeypatch, tmp_path, name="gates.db")
    joined = NOW - dt.timedelta(days=6)                   # 23/11 12:00 VN
    rows = []
    for uid, name, phone, user in ((P1, SECRETS[0], SECRETS[2], SECRETS[4]),
                                   (P2, SECRETS[1], SECRETS[3], SECRETS[5])):
        db.get_or_create_broker(uid, user, name)
        db.update_broker(uid, name=name, display_name=name, pronoun="anh")
        db.set_broker_phone(uid, phone)
    # P1: a draft first (not in stock), then five listings one hour apart → 5th at +5h.
    rows.append(_listing(P1, joined + dt.timedelta(minutes=30), "draft"))
    for hour in range(1, 6):
        rows.append(_listing(P1, joined + dt.timedelta(hours=hour)))
    # more posting days for P1: 25/11 and twice on 27/11 → days with a new listing = 23, 25, 27
    for at in (dt.datetime(2026, 11, 25, 14, 0, tzinfo=vntime.VN_TZ),
               dt.datetime(2026, 11, 27, 9, 0, tzinfo=vntime.VN_TZ),
               dt.datetime(2026, 11, 27, 15, 0, tzinfo=vntime.VN_TZ)):
        rows.append(_listing(P1, at))
    # P2: three listings on one day, digest turned off
    for hour in (1, 2, 3):
        rows.append(_listing(P2, joined + dt.timedelta(days=1, hours=hour)))
    db.set_notify_pref(P2, "notify_digest", False)
    with closing(sqlite3.connect(h.db_path)) as conn, conn:
        conn.execute("UPDATE brokers SET created_at = ?", (vntime.to_ts(joined),))
        for lid, ts in rows:
            conn.execute("UPDATE tg_listings SET created_at = ?, updated_at = ? WHERE id = ?",
                         (ts, ts, lid))
    return h.db_path


def _digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def test_gates_match_hand_counts(monkeypatch, tmp_path):
    mod = load_script()
    path = build(monkeypatch, tmp_path)
    gates = mod.compute_gates(path, now=NOW)
    assert set(gates) >= {P1, P2}, gates
    for uid in (P1, P2):
        assert set(gates[uid]) >= {"A1", "A2", "A3", "A4", "A5", "A6", "A7"}, gates[uid]
        for key in ("A3", "A4"):
            v = gates[uid][key]
            assert v is None or (0 <= float(v) <= 1), (uid, key, v)
        assert gates[uid]["A6"] is None, gates[uid]
    assert gates[P1]["A2"] == pytest.approx(5.0, abs=0.01), gates[P1]
    assert gates[P2]["A2"] is None, gates[P2]
    assert gates[P1]["A5"] == 3, gates[P1]
    assert gates[P2]["A5"] == 1, gates[P2]
    assert gates[P1]["A7"] is False and gates[P2]["A7"] is True, gates


def test_opens_the_db_read_only_and_changes_nothing(monkeypatch, tmp_path):
    mod = load_script()
    path = build(monkeypatch, tmp_path)
    before = _digest(path)
    calls = []
    real_connect = sqlite3.connect

    def spy(target, *a, **kw):
        calls.append((str(target), kw.get("uri", a[4] if len(a) > 4 else False)))
        return real_connect(target, *a, **kw)
    monkeypatch.setattr(sqlite3, "connect", spy)
    mod.compute_gates(path, now=NOW)
    mine = [c for c in calls if Path(path).name in c[0]]
    assert mine, ("compute_gates must open the DB through sqlite3.connect", calls)
    bad = [c for c in mine if "mode=ro" not in c[0] or not c[1]]
    assert not bad, ("every connection must be file:...?mode=ro with uri=True", bad)
    assert _digest(path) == before


def test_cli_prints_ids_and_numbers_only(monkeypatch, tmp_path):
    load_script()
    path = build(monkeypatch, tmp_path)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    env.pop("BOT_DB_PATH", None)
    proc = subprocess.run([sys.executable, str(SCRIPT), "--db", str(path)], cwd=str(ROOT), env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=25)
    assert proc.returncode == 0, proc.stderr[-2000:]
    out = proc.stdout
    assert str(P1) in out and str(P2) in out, out
    for key in ("A1", "A2", "A3", "A4", "A5", "A6", "A7"):
        assert key in out, (key, out)
    for secret in SECRETS:
        assert secret not in out and secret not in proc.stderr, (secret, out)
