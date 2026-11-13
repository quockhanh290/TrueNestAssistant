import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
IMG = lambda i: HERE / "img" / ("trial-%02d.jpg" % i)
UNTIL = 1793795300


def card(ms):
    c = [m for m in ms if not m.out and m.buttons and "tóm tắt" in (m.raw_text or "")]
    return max(c, key=lambda m: m.id) if c else None


def lst(n=4):
    for r in db("select id,status,created_at,photo_file_ids,substr(raw_text,1,45),json_extract(parsed,'$.price_vnd'),json_extract(parsed,'$.street') from tg_listings where broker_id=9119079238 order by created_at desc limit ?", (n,)):
        import json
        print("  DB", r[0], r[1], int(r[2]), "photos=%d" % len(json.loads(r[3] or "[]")), r[4], r[5], r[6])


async def main():
    while time.time() < UNTIL:
        await asyncio.sleep(20)
    async with T("3") as t:
        await t.cleanup()
        grp = await t.src(True)
        alb = await t.c.send_file(grp, [str(IMG(5)), str(IMG(6)), str(IMG(7))])
        txt = await t.c.send_message(grp, C.replace("đường Nguyễn Văn Thoại", "đường Nguyễn Văn Thoại số 58"))
        print("src album", [m.id for m in alb], "text", txt.id)
        print("BEFORE"); lst(2)
        n = len(t.events)
        t.last = time.time()
        await t.fwd([m.id for m in alb], grp, album=True, wait=False)
        await asyncio.sleep(3)
        await t.fwd([txt.id], grp, wait=False)
        await t.settle(14, 60)
        t.show(n)
        c = card(await t.c.get_messages(t.bot, limit=10))
        print("CARD", c.id if c else None)
        lst(3)
        if c:
            # muc 5: anh tre ngay sau khi the hien
            await t.photo(IMG(11), quiet=12, maxw=40)
            lst(3)
            await t.recent(6)

asyncio.run(main())
