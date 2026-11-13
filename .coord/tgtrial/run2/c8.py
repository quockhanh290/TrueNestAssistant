import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
async def main():
    async with T("7") as t:
        n = len(t.events)
        await t.say("/start", quiet=5)
        ms = await t.c.get_messages(t.bot, limit=5)
        q = [m for m in ms if not m.out and m.buttons and "Mở lại" in str(btns(m))]
        if q:
            await t.click(max(q, key=lambda m: m.id).id, "Mở lại", quiet=12, maxw=40)
asyncio.run(main())
