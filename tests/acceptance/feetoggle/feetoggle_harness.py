"""FEETOGGLE acceptance harness (04/12/2026). Spec: docs/design/feetoggle-spec-2026-12-04.md
Copy (approved 04/12, verbatim): docs/research/fee-toggle-copy-2026-12-04.md (C2, C3, C4).

ACCEPTANCE FILE: written before the code. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Every test gets its OWN temporary SQLite file (tmp_path); config.DB_PATH and BOT_DB_PATH point there and the path is
checked against the real broker_bot.db. New product names (deal_source.fee_enforced / fee_started_at, terms_payload
"fee_status", get_pay "enforced") are reached through need(): missing = a clear failure of that test, not a
collection error for the folder.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import time
import uuid
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ADMIN = 7301
A = 7311            # agreed to the terms, pronoun "chị", free tier, owes the fee in the debt tests
B = 7312            # agreed to the terms, pronoun "anh"
C = 7313            # never agreed to the terms
DAY = 86400
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()
ENV_KEYS = ("TRUENEST_FEE_ENABLED", "TRUENEST_FEE_RATE", "TRUENEST_FEE_WINDOW_DAYS", "PILOT_MODE",
            "PAYMENT_BANK", "PAYMENT_MOMO")
FEE_KEY = "TRUENEST_FEE_ENABLED"

# --- approved copy (docs/research/fee-toggle-copy-2026-12-04.md), verbatim --------------------------------------
C2_OFF_VI = "Hiện tại TrueNest chưa thu phí giới thiệu khách."
C2_OFF_EN = "TrueNest does not charge the client introduction fee at the moment."
C2_ON_VI_HEAD = "Hiện tại TrueNest đang thu phí giới thiệu khách, áp dụng cho giao dịch ghi nhận từ"   # + {date}.
C2_ON_EN_HEAD = "TrueNest currently charges the client introduction fee on deals recorded from"       # + {date}.
C3_VI = ("Từ hôm nay ({date}), TrueNest bắt đầu thu phí giới thiệu khách: {rate} hoa hồng cho giao dịch với "
         "khách do TrueNest giới thiệu trong vòng {window} ngày. Phí chỉ tính cho giao dịch {pn} ghi từ bây giờ.")
C3_BUTTON_VI = "Xem điều khoản phí"
C4_FEE_HELP = ("Bật: giao dịch ghi từ lúc bật với khách TrueNest giới thiệu bị tính phí, và mọi môi giới đã đồng ý "
               "điều khoản nhận tin báo qua bot. Tắt: giao dịch mới không tính phí; nợ cũ giữ nguyên nhưng không "
               "nhắc, không chặn; thẻ gói ẩn câu phí.")
C4_PILOT_HELP = ("Bật: mọi môi giới dùng như Premium, giao dịch không tính phí, chỉ ghi «phí lẽ ra phải trả» cho "
                 "admin xem. Đang bật thì không thu phí dù công tắc Thu phí đang bật.")
C4_ASK_ON_HEAD = "Bật thu phí khách TrueNest? Giao dịch ghi từ bây giờ bị tính"         # + {rate}
C4_ASK_ON_TAIL = "hoa hồng, và môi giới nhận tin báo ngay."
C4_ASK_OFF = "Tắt thu phí khách TrueNest? Giao dịch mới không tính phí; nợ cũ tạm không nhắc, không chặn."
PLAN_FEE_HEAD = "Phí khách TrueNest"
PLAN_PREMIUM = "Gói Premium không miễn phí giới thiệu khách; phí tại điều này áp dụng cho cả gói Premium."


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa import được (FEETOGGLE): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (FEETOGGLE đặc tả)")
    return getattr(mod, attr)


def _conn():
    from core import config
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def sql(query, args=()):
    with closing(_conn()) as conn:
        conn.execute(query, args)
        conn.commit()


def rows(query, args=()):
    with closing(_conn()) as conn:
        try:
            return [dict(r) for r in conn.execute(query, args).fetchall()]
        except sqlite3.OperationalError:
            return []


def vn_date(ts):
    from db import vntime
    return dt.datetime.fromtimestamp(float(ts), vntime.VN_TZ).strftime("%d/%m/%Y")


class World:
    def __init__(self, monkeypatch, path):
        from core import config
        import db
        self.path, self.mp, self.config, self.db = path, monkeypatch, config, db
        for key in ENV_KEYS:
            monkeypatch.delenv(key, raising=False)
        monkeypatch.setenv("BOT_DB_PATH", path)
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
        monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
        assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
        db.init_db()
        for uid, pn in ((ADMIN, "anh"), (A, "chị"), (B, "anh"), (C, "anh")):
            db.get_or_create_broker(uid, f"u{uid}", f"User {uid}")
            db.update_broker(uid, pronoun=pn, phone="0905123456")
            db.set_tier(uid, "free")
        from db import broker_terms
        broker_terms.accept(A, broker_terms.CURRENT_VERSION)
        broker_terms.accept(A, broker_terms.CURRENT_VERSION)      # two rows, ONE broker: one notice
        broker_terms.accept(B, broker_terms.CURRENT_VERSION)

    # --- switch ---
    def setting(self, key, value, actor=ADMIN):
        from db import settings
        return settings.set(key, value, actor)

    def fee(self, on):
        from db import settings
        self.setting(FEE_KEY, bool(on))
        assert settings.get(FEE_KEY) is bool(on), "setup: switch did not stick"

    # --- data ---
    def overdue_deal(self, broker=A, age_days=10, fee=1_500_000, commission=5_000_000):
        """A TrueNest deal, fee charged, unpaid, closed age_days ago (DEBTGATE test shape)."""
        closed = time.time() - age_days * DAY - 3600
        did = self.db.create_deal(broker, client_id=None, client_name="Lan", commission_vnd=commission,
                                  closed_at=closed)
        sql("UPDATE deals SET source='truenest', fee_reason='charged', fee_rate=0.3, fee_vnd=?, closed_at=?,"
            " paid=0 WHERE id=?", (fee, closed, did))
        return did

    def truenest_client(self, broker=A, name="Hoa"):
        """A TrueNest renter whose contact the broker received 2 days ago (renter_schedule.confirm leftovers)."""
        import db.renter as renter
        renter.migrate()
        now = time.time()
        released = now - 2 * DAY
        rid = "rr:" + uuid.uuid4().hex[:12]
        cid = self.db.create_client(broker, name=name, phone="0977000111", status="new")
        with closing(_conn()) as conn:
            conn.execute("INSERT INTO renter_requests (id, renter_telegram_id, name, phone, language, status,"
                         " created_at, expires_at, contact_channel) VALUES (?,?,?,?,?,?,?,?,?)",
                         (rid, 88007301, name, "0977000111", "vi", "chosen", released - 3600,
                          released + 7 * DAY, "phone"))
            conn.execute("INSERT INTO renter_contact_intents (request_id, broker_id, status, created_at, slot_at,"
                         " viewing_id, client_id, contact_released_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                         (rid, broker, "booked", released - 1800, released + DAY, None, cid, released, released))
            conn.commit()
        return cid

    def outbox(self, ntype="broker_text"):
        out = []
        for r in rows("SELECT id, ntype, payload, created_at FROM outbox_notifications WHERE ntype=? ORDER BY id",
                      (ntype,)):
            r["payload"] = json.loads(r["payload"]) if r.get("payload") else {}
            out.append(r)
        return out

    def audit(self, key=FEE_KEY):
        return rows("SELECT key, old_value, new_value, actor_id, source, at FROM settings_audit WHERE key=?"
                    " ORDER BY id", (key,))

    def held(self, broker=A):
        return rows("SELECT listing_id FROM debt_held_drafts WHERE broker_id=?", (broker,))

    def child(self, code, timeout=60):
        """Run python -c in a SECOND process on the same DB file (bot vs webapp). Returns the last stdout line."""
        env = dict(os.environ, BOT_DB_PATH=self.path, ADMIN_TELEGRAM_ID=str(ADMIN), PYTHONIOENCODING="utf-8")
        for k in ENV_KEYS:
            env.pop(k, None)
        prog = ("import sys; sys.path.insert(0, %r)\n" % str(ROOT)) + code
        out = subprocess.run([sys.executable, "-c", prog], cwd=str(ROOT), env=env, capture_output=True,
                             text=True, timeout=timeout)
        assert out.returncode == 0, "child process failed:\n" + out.stderr[-2000:]
        return out.stdout.strip().splitlines()[-1]


@pytest.fixture
def w(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "feetoggle.db"))


def web_fields():
    return {"price_vnd": 12_500_000, "district": "Sơn Trà", "street": "Đường Hồ Nghinh",
            "primary_phone": "0905123456", "bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
            "furnishing": "full", "available_from": dt.date.today().isoformat(),
            "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"}


def submit(broker=A, photo="a"):
    from listings import write_core
    from media.listing_photos import add_entry
    return write_core.submit_listing(
        broker, raw_text="Cho thuê căn 2PN Hồ Nghinh 12,5tr", parsed=web_fields(),
        photos=add_entry([], web_url="/media/" + photo * 32 + ".jpg"),
        source="webapp", duplicate_action="new")


def markup_buttons(markup):
    """[(text, callback_data, web_app_url)] of a Telegram JSON dict (or its JSON string)."""
    if isinstance(markup, str):
        markup = json.loads(markup)
    out = []
    for row in (markup or {}).get("inline_keyboard", []):
        for btn in row:
            out.append((btn.get("text") or "", btn.get("callback_data") or "",
                        ((btn.get("web_app") or {}).get("url")) or ""))
    return out


def static(name):
    return (ROOT / "webapp" / "static" / "v3" / name).read_text(encoding="utf-8")
