import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
IMG = lambda i: HERE / "img" / ("trial-%02d.jpg" % i)
def card(ms):
    c = [m for m in ms if not m.out and m.buttons and "tóm tắt" in (m.raw_text or "")]
    return c[-1] if c else None
async def main():
    async with T("2") as t:
        await t.cleanup()
        await t.say(B.replace("Hồ Nghinh", "Hồ Nghinh số 22"), quiet=3)
        await t.photo(IMG(2), quiet=12, maxw=40)
        ms = await t.c.get_messages(t.bot, limit=8); c = card(ms)
        print("CARD", c.id if c else None)
        if not c: return
        await t.say("Giá 5,9tr", reply_to=c.id, quiet=10)
        await t.say("2 phòng ngủ đường Hồ Nghinh", reply_to=c.id, quiet=10)
        await t.say("Giá 6tr", reply_to=c.id, quiet=10)
        await t.say("Giá 5,9tr", quiet=8)
        print("SUMMARY card id", c.id)
        for r in db("select id,status,created_at,parsed,raw_text from tg_listings where broker_id=9119079238 order by created_at desc limit 3"): print(r[0],r[1],r[2],r[3][:400]); print("   RAW:", r[4][-150:])
        print(db("select id,source,substr(raw_text,1,60),created_at from paste_drafts where broker_id=9119079238 order by created_at desc limit 3"))
asyncio.run(main())
