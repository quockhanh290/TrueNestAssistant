import sys, json
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
def lst(n=4):
    for r in db("select id,status,created_at,photo_file_ids,substr(raw_text,1,45),json_extract(parsed,'$.price_vnd'),json_extract(parsed,'$.street') from tg_listings where broker_id=9119079238 order by created_at desc limit ?", (n,)):
        print("  DB", r[0], r[1], int(r[2]), "photos=%d" % len(json.loads(r[3] or "[]")), r[4], r[5], r[6])
def pds():
    for r in db("select id,source,created_at,substr(raw_text,1,40),forward_origin_key from paste_drafts where broker_id=9119079238 order by created_at"):
        print("  PD", r[0], r[1], int(r[2]), r[3])
async def main():
    async with T("6") as t:
        await t.click(146, "Bài 3", quiet=14, maxw=50)
        lst(3); pds()
        await t.recent(5)
if __name__ == "__main__": asyncio.run(main())
