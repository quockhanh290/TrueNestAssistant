"""RID corpus through TrueNest intake: bot path + web path. READ-ONLY on rental.db.

Usage: python ridcheck.py <tree_root> <out_jsonl> [--limit N]
Bot path : db.paste_drafts.intake_route(text[, photo_context]) -> listing_ai.read_listing(text)
           -> db.listings._check_parsed_fields(lenient=True)   (what feat_intake does at creation)
Web path : webapp.api_clients_deals.parse_text_api("listing", text)  (POST parse-text, same fn as route)
           -> per-field db.listings._check_parsed_value strict (what api.create_listing does)
No network, no AI key. Phones are masked in the output.
"""
import os, sys, re, json, time, sqlite3, tempfile, traceback, datetime

tree = os.path.abspath(sys.argv[1]); out = sys.argv[2]
limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
tmpdb = os.path.join(tempfile.mkdtemp(prefix="ridcheck_", dir="C:/tmp"), "bot.db")
os.environ.update(BOT_DB_PATH=tmpdb, LISTING_AI="0", ANTHROPIC_API_KEY="", PYTHONUTF8="1",
                  PYTHONIOENCODING="utf-8", WEBAPP_DEV="0")
sys.path.insert(0, tree); os.chdir(tree)
sys.stdout.reconfigure(encoding="utf-8")
import parser as P, listing_ai, db  # noqa
from db import paste_drafts
from db.listings import _check_parsed_fields, _check_parsed_value
from db import listing_rules
import schema as S
from webapp import api_clients_deals as W

DB = "D:/RentInDanang/rental-leads/rental.db"
FIELDS = ("price_vnd", "primary_phone", "bedrooms", "property_type", "street", "district", "ward", "available_from")


def mask(s):
    return re.sub(r"\d{9,}", lambda m: m.group()[:3] + "****" + m.group()[-3:], s)


def jsonable(v):
    try:
        json.dumps(v); return v
    except TypeError:
        return str(v)


con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
rows = [(r[0], r[1] or "") for r in con.execute("select id, full_text from listings order by id")]
con.close()
if limit:
    rows = rows[:limit]
TOTAL_DB_ROWS = len(rows)
if "--shard" in sys.argv:
    si, sn = map(int, sys.argv[sys.argv.index("--shard") + 1].split("/"))
    rows = [r for i, r in enumerate(rows) if i % sn == si]


def timed(fn, *a, **k):
    t = time.perf_counter()
    try:
        r = fn(*a, **k); e = None
    except Exception as ex:  # noqa
        tb = traceback.extract_tb(ex.__traceback__)[-1]
        r = None; e = f"{type(ex).__name__}: {str(ex)[:100]} @{os.path.basename(tb.filename)}:{tb.lineno}"
    return r, e, time.perf_counter() - t


def web_strict(fields):
    errs, norm = {}, {}
    for k, v in fields.items():
        if k in ("photo_count", "description", "guessed_fields", "location"):
            continue
        canon = S.FIELD_ALIASES.get(k, k)
        if canon not in S.MASTER_SCHEMA:
            continue
        if canon == "available_from":
            v = listing_rules.normalize_available_from(v)
        try:
            norm[canon] = _check_parsed_value(canon, v)
        except Exception as ex:  # noqa
            errs[canon] = f"{type(ex).__name__}:{getattr(ex, 'reason', '')}"
    return norm, errs


n = 0
with open(out, "w", encoding="utf-8") as fo:
    for rid, text in rows:
        n += 1
        rec = {"id": rid, "len": len(text.strip()), "exc": {}}
        _ir = getattr(paste_drafts, 'intake_route', None)  # absent on main cc51e76
        r1, e1, t1 = timed(_ir, text) if _ir else (None, None, 0)
        r2, e2, t2 = timed(_ir, text, photo_context=True) if _ir else (None, None, 0)
        rec["route"] = list(r1) if r1 else None
        rec["route_ph"] = list(r2) if r2 else None
        if e1: rec["exc"]["route"] = e1
        if e2: rec["exc"]["route_ph"] = e2
        b, eb, tb = timed(listing_ai.read_listing, text, 0)
        if eb: rec["exc"]["bot_read"] = eb
        w, ew, tw = timed(W.parse_text_api, "listing", text, None)
        if ew: rec["exc"]["web_parse"] = ew
        rec["t"] = {"route": t1 + t2, "bot": tb, "web": tw}
        bf = (b or {}).get("fields") or {}
        wbody = w[0] if w else None
        rec["web_status"] = w[1] if w else None
        wf = (wbody or {}).get("fields") or {}
        rec["web_kind"] = (wbody or {}).get("intake_kind")
        bf2, _ = listing_rules.listing_area_notice(bf, None)
        res, ec, _t = timed(_check_parsed_fields, bf2, lenient=True)
        if ec: rec["exc"]["bot_check"] = ec
        bchk, bdrop = (res if res else ({}, []))
        wnorm, werr = web_strict(wf)
        rec["bot"] = {k: jsonable(bchk.get(k)) for k in FIELDS}
        rec["web"] = {k: jsonable(wnorm.get(k)) for k in FIELDS}
        rec["raw_bot"] = {k: jsonable(bf.get(k)) for k in FIELDS}
        rec["raw_web"] = {k: jsonable(wf.get(k)) for k in FIELDS}
        rec["bot_drop"] = sorted(bdrop); rec["web_err"] = sorted(werr)
        rec["web_err_detail"] = werr
        rec["fdiff"] = [k for k in FIELDS if rec["bot"][k] != rec["web"][k]]
        rec["miss"] = (b or {}).get("missing")
        rec["ex"] = mask(text.strip()[:500])
        fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
assert n == len(rows), (n, len(rows))
print(f"processed {n} of {len(rows)} shard rows (db rows {TOTAL_DB_ROWS}); tree={tree}; tmpdb={tmpdb}")
