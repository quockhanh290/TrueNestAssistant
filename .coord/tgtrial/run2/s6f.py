import sys, json, time
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
from c6 import lst, pds
async def main():
    async with T("6") as t:
        A2 = A.replace("đường Võ Nguyên Giáp", "đường Võ Nguyên Giáp số 303").replace("Giá 12tr", "Giá 11tr").replace("Liên hệ: 0900000000", "LH 0900 000 000").replace("Full nội thất", "Đầy đủ nội thất")
        await t.say(A2, quiet=12, maxw=40)
        ms = await t.c.get_messages(t.bot, limit=6)
        q = [x for x in ms if not x.out and x.buttons and "giống" in (x.raw_text or "")]
        if q:
            await t.click(max(q, key=lambda x: x.id).id, "Gộp", quiet=12, maxw=40)
        lst(3); pds()
        print(db("select id,duplicate_of from tg_listings where duplicate_of is not null and broker_id=9119079238"))
asyncio.run(main())
