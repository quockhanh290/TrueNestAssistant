import sys, json
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
from c6 import lst, pds
IMG = lambda i: HERE / "img" / ("trial-%02d.jpg" % i)
async def main():
    async with T("6") as t:
        await t.click(152, "Đúng rồi", quiet=10)
        A2 = A.replace("đường Võ Nguyên Giáp", "đường Võ Nguyên Giáp số 303").replace("Giá 12tr", "Giá 11tr")
        m = await t.say(A2, quiet=12, maxw=40)
        ms = await t.c.get_messages(t.bot, limit=6)
        q = [x for x in ms if not x.out and x.buttons and "giống" in (x.raw_text or "")]
        print("DUPQ", [x.id for x in q])
        if q:
            qq = max(q, key=lambda x: x.id)
            await t.click(qq.id, "Vẫn tạo", quiet=14, maxw=45)
        lst(3); pds()
        await t.recent(6)
asyncio.run(main())
