import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
import json
print([r[1] for r in db("pragma table_info(brokers)")][:25])
print(db("select broker_id,count(*) from tg_listings group by broker_id"))
print(db("select broker_id,count(*) from paste_drafts group by broker_id"))
for r in db("select id,broker_id,created_at,source,substr(raw_text,1,50),photo_file_ids from paste_drafts order by created_at"): print(r[:5], len(json.loads(r[5] or "[]")) if r[5] else 0)
for r in db("select id,status,created_at,substr(raw_text,1,40),parsed from tg_listings order by created_at desc limit 8"): print(r[:4], r[4][:200])
