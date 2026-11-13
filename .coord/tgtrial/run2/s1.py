import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
IMG = lambda i: HERE / "img" / ("trial-%02d.jpg" % i)
async def main():
    async with T("1") as t:
        await t.cleanup()
        txt = A.replace("đường Võ Nguyên Giáp", "đường Võ Nguyên Giáp số 101")
        await t.say(txt, quiet=3)
        await t.photo(IMG(1), quiet=10)
        ms = await t.recent(6)
        card = [m for m in ms if not m.out and m.buttons and "tóm tắt" in (m.raw_text or "")]
        if card:
            await t.click(card[-1].id, "Đúng rồi", quiet=10)
        await t.recent(5)
    for r in db("select id,status,created_at,photo_file_ids,parsed from tg_listings where broker_id=9119079238 order by created_at desc limit 2"): print(r)
asyncio.run(main())
