"""READFIX4 lỗi 3: who reads 二房东 as 2 bedrooms.  usage: python probe_zh.py <tree>"""
import os, sys, tempfile, datetime
os.environ["LISTING_AI"] = "0"; os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "z.db")
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
import parser as P, listing_ai as LA, client_request as CR, demand_ai as DA
NOW = datetime.datetime(2026, 11, 12, 10, 0)
CASES = [
    "我是二房东，美溪附近公寓出租，月租800万越南盾",
    "二房東直租，山茶区公寓，每月700万",
    "想找公寓，不要二房东，预算1500万",
    "想租两房公寓，预算1200万，美溪",
    "想租二房，预算1000万",
    "两房一厅出租，月租1200万",
    "二房一厅 出租 每月900万",
]
for t in CASES:
    row = {"text": t}
    for name, fn in (("parse_bedrooms", lambda: P.parse_bedrooms(t)), ("parse_bedrooms_listing", lambda: P.parse_bedrooms(t, listing=True)),
                     ("parse_listing", lambda: P._parse_listing_uncached(t)["fields"].get("bedrooms")),
                     ("la._bedrooms_in", lambda: sorted(LA._bedrooms_in(t))),
                     ("client_request", lambda: (lambda r: (r.get("bedrooms"), r.get("accepted_bedrooms")))(CR.parse_client_request(t, reference_time=NOW))),
                     ("demand_fallback", lambda: (lambda r: (r or {}).get("bedrooms"))(DA.read_demand(t, NOW)))):
        try: row[name] = fn()
        except Exception as e: row[name] = "ERR " + repr(e)[:80]
    print(row)
