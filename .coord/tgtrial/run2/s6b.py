import sys, json
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
from c6 import lst, pds
IMG = lambda i: HERE / "img" / ("trial-%02d.jpg" % i)
async def main():
    async with T("6") as t:
        await t.click(147, "Đúng rồi", quiet=10)
        # anh cho C2
        await t.photo(IMG(14), quiet=15, maxw=45)
        ms = await t.c.get_messages(t.bot, limit=6)
        q = [m for m in ms if not m.out and m.buttons and "bài nào" in (m.raw_text or "")]
        if q:
            await t.click(max(q, key=lambda m: m.id).id, "Bài 3", quiet=15, maxw=50)
        lst(4); pds()
        await t.recent(6)
asyncio.run(main())
