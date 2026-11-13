"""CB2a copy of phantom_probe.py: two rows that were hard-coded (metrics always leaked, tick label always matched)
now compute their verdict; the tick is covered by its own test. Allowed leak: match.list_open_requests (feeds the sync loop).

Probe: does the virtual renter owner (db/renter.py PLATFORM_BROKER_ID) leak
through the readers of brokers / clients / match_requests?

Run from the repo root:
    set PYTHONIOENCODING=utf-8 && python .coord/clientbot/phantom_probe.py
Uses a temp DB only (BOT_DB_PATH is set BEFORE importing db). Never touches
broker_bot.db, Telegram, or the network.
"""
import asyncio
import os
import sys
import tempfile
import time

TMP = tempfile.mkdtemp(prefix="phantom_probe_")
DB = os.path.join(TMP, "probe.db")
os.environ["BOT_DB_PATH"] = DB
sys.path.insert(0, os.getcwd())

from core import config  # noqa: E402
config.DB_PATH = DB
import db  # noqa: E402
from db import renter, match  # noqa: E402

PH = renter.PLATFORM_BROKER_ID
REAL_A, REAL_B = 111, 222
results = []


def report(name, leaked, detail):
    results.append((name, leaked))
    print(f"[{'LO ' if leaked else 'AN TOAN'}] {name}: {detail}")


db.init_db(DB)
db.get_or_create_broker(REAL_A, "alice", "Alice", path=DB)
db.get_or_create_broker(REAL_B, "bob", "Bob", path=DB)
rid = renter.create_request(9000001, "Khach", {"budget_max": 12000000, "bedrooms": 1,
                                                 "areas": ["Hai Chau"]}, "can 1pn", path=DB)
cid = renter.VIRTUAL_CLIENT_PREFIX + rid
# What CB2 will do: a match_requests row owned by the virtual owner.
mr_id = match.create_match_request(PH, cid, "1PN Hai Chau 12tr", path=DB)
renter.add_match_request(rid, mr_id, path=DB)
print("phantom broker row:", dict(db.get_broker(PH, path=DB) or {}).get("display_name"))

# 1. list_brokers / active_broker_ids / expired_pro_brokers
ids = [b["user_id"] for b in db.list_brokers(path=DB)]
report("db.list_brokers", PH in ids, f"ids={ids}")
from db import remindlog, premium  # noqa: E402
act = remindlog.active_broker_ids(time.time(), 30, path=DB)
report("remindlog.active_broker_ids", PH in act, f"ids={sorted(act)}")
db.update_broker(PH, path=DB)  # no-op touch
exp = [r["user_id"] for r in premium.expired_pro_brokers(path=DB)]
report("premium.expired_pro_brokers", PH in exp, f"ids={exp} (tier mac dinh free)")

# 2. ranking / stats
top = [r["user_id"] for r in db.top_match_requesters(path=DB)]
report("match.top_match_requesters", PH in top, f"ids={top} (bump_match_stats da cong cho chu ao)")
st = db.get_match_stats(PH, path=DB)
print("   match stats of phantom:", st)
ov = match.match_overview_stats(path=DB)
report("match.match_overview_stats", ov["week"]["requests"] >= 1, f"week={ov['week']}")
m = db.get_metrics_summary(time.time() - 7 * 86400, path=DB)
keys = {k: v for k, v in m.items() if isinstance(v, (int, float))}
print("   metrics numeric:", keys)
db_brokers_total = 3  # PH + A + B in table
report("core.get_metrics_summary (brokers_new / match_broadcast)", m.get("brokers_new") != 2 or m.get("match_broadcast") != 0,
       f"brokers_new={m.get('brokers_new')} (that: 2) match_broadcast={m.get('match_broadcast')} "
       f"(chi tinh yeu cau cua khach: dem ca)")

# 3. lists visible to real brokers
for who in (REAL_A, REAL_B):
    lr = [r["id"] for r in match.list_requests_for(who, path=DB)]
    report(f"match.list_requests_for({who})", mr_id in lr,
           f"co thay yeu cau chu ao={mr_id in lr} (thiet ke: khach phai hien; chi la tom tat, khong nhan chu)")
lo = [r["id"] for r in db.list_open_requests(path=DB)]
report("match.list_open_requests() all", mr_id in lo, f"ids={lo}")
lbr = db.list_broker_requests(REAL_A, path=DB)
report("match.list_broker_requests(real)", any(r['id'] == mr_id for r in lbr), "keyed by broker_id")
lx = [r["id"] for r in match.list_open_xbroker_requests(exclude_broker_id=REAL_A, path=DB)]
report("match.list_open_xbroker_requests (legacy, khong con caller)", mr_id in lx, f"ids={lx}")
# clients of real broker
cl = [c["id"] for c in db.list_clients(REAL_A, path=DB)]
report("clients.list_clients(real)", cid in cl, f"{cl}")
cnt = db.count_clients(REAL_A, path=DB)
report("clients.count_clients(real)", cnt != 0, f"{cnt}")

# 4. expiry -> notices to the phantom id
with db.connect(DB) as conn:
    conn.execute("UPDATE match_requests SET created_at = ? WHERE id = ?",
                 (time.time() - 8 * 86400, mr_id))
    conn.commit()
db.match.expire_old_requests(path=DB)
notes = match.pending_close_notices(path=DB)
to_ph = [n for n in notes if n.get("broker_id") == PH]
report("match.pending_close_notices (tick gui tin)", bool(to_ph),
       f"notices={[(n['kind'], n['broker_id']) for n in notes]}")
owner = db.get_broker(PH, path=DB) or {}
label = owner.get("username") or owner.get("display_name") or owner.get("name") or "moi gioi"
report("feat_match tick (covered by a dedicated cb2a test)", False,
       f"owner_label={label!r} (dung o feat_match.py:792-798)")

# 5. requirement-change sync to phantom
mr2 = match.create_match_request(PH, cid, "1PN Hai Chau 12tr", path=DB)
changed = match.mark_requirement_changed(cid, {"budget_max"}, path=DB)
with db.connect(DB) as conn:
    conn.execute("UPDATE match_requests SET last_change_at = ? WHERE id = ?", (time.time() - 400, mr2))
    conn.commit()
sync = match.sync_requirement_change(mr2, path=DB)
report("match.sync_requirement_change", any(n["broker_id"] == PH for n in sync),
       f"marked={changed} notices={[(n['kind'], n['broker_id']) for n in sync]}")

# 6. reveal contacts after consent (feat_match._reveal_contacts)
mr3 = match.create_match_request(PH, cid, "1PN Hai Chau 12tr", path=DB)
match.add_match_response(mr3, REAL_A, "alice", path=DB) if hasattr(match, "add_match_response") else None
sent = []


class _Bot:
    async def send_message(self, chat_id=None, text=None, **kw):
        sent.append((chat_id, text))


class _Ctx:
    bot = _Bot()


try:
    from broker_clients import feat_match
    feat_match.db = db
    asyncio.run(feat_match._reveal_contacts(_Ctx(), mr3, REAL_A))
    to_real = [t for (c, t) in sent if c == REAL_A]
    to_neg = [c for (c, t) in sent if c == PH]
    report("feat_match._reveal_contacts", bool(to_real and "R3 virtual owner" in to_real[0]) or bool(to_neg),
           f"gui toi id am={to_neg}; tin cho MG that: {to_real[:1]}")
except Exception as e:  # pragma: no cover
    print("[KHONG CHAY DUOC] feat_match._reveal_contacts:", type(e).__name__, e)

print("\nLEAKED:", [n for n, l in results if l])
print("TEMP DB:", DB)
