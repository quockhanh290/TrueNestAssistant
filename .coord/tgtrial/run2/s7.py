import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
IMG = lambda i: HERE / "img" / ("trial-%02d.jpg" % i)
def card(ms):
    c = [m for m in ms if not m.out and m.buttons and "tóm tắt" in (m.raw_text or "")]
    return max(c, key=lambda m: m.id) if c else None
def show():
    for r in db("select id,status,parsed from tg_listings where broker_id=9119079238 order by created_at desc limit 1"): print("DB", r[0], r[1], r[2][:450])
async def main():
    async with T("7") as t:
        await t.cleanup()
        await t.say("Cho thuê studio gần biển Mỹ Khê, đường Hồ Nghinh số 33, giá 6tr/tháng, có bếp, máy giặt.", quiet=3)
        await t.photo(IMG(3), quiet=12, maxw=40)
        c = card(await t.c.get_messages(t.bot, limit=8)); print("CARD", c.id if c else None)
        if not c: return
        show()
        await t.say("khách đang thuê tới 15/12", reply_to=c.id, quiet=10)
        show()
        await t.click(c.id, "Đúng rồi", quiet=8)
        await t.recent(4); show()
asyncio.run(main())
