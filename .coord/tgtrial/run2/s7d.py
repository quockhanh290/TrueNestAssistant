import sys, json, time
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
from c6 import lst, pds
IMG = lambda i: HERE / "img" / ("trial-%02d.jpg" % i)


def card(ms):
    c = [m for m in ms if not m.out and m.buttons and "tóm tắt" in (m.raw_text or "")]
    return max(c, key=lambda m: m.id) if c else None


def one(sql_id):
    for r in db("select id,status,created_at,json_extract(parsed,'$.available_from'),json_extract(parsed,'$.price_vnd'),json_extract(parsed,'$.availability_note') from tg_listings where broker_id=9119079238 order by created_at desc limit 1"):
        print("  DB", r)


async def main():
    async with T("7") as t:
        await t.cleanup()
        print("in-hour", db("select count(*) from tg_listings where broker_id=9119079238 and created_at>?", (time.time() - 3600,)))
        await t.say("Cho thuê studio gần biển Mỹ Khê, đường Hồ Nghinh số 55, giá 6,5tr/tháng, có bếp, máy giặt.", quiet=3)
        await t.photo(IMG(16), quiet=14, maxw=45)
        c = card(await t.c.get_messages(t.bot, limit=8))
        print("CARD", c.id if c else None, (c.raw_text or "")[:200].replace("\n", " | ") if c else "")
        if c:
            one(None)
            await t.say("hết hợp đồng tháng 12", reply_to=c.id, quiet=10)
            one(None)
            await t.say("khách đang thuê tới 15/12", reply_to=c.id, quiet=10)
            one(None)
asyncio.run(main())
