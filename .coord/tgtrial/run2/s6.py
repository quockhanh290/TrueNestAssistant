import sys, json
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
IMG = lambda i: HERE / "img" / ("trial-%02d.jpg" % i)


def card(ms):
    c = [m for m in ms if not m.out and m.buttons and "tóm tắt" in (m.raw_text or "")]
    return max(c, key=lambda m: m.id) if c else None


def lst(n=4):
    for r in db("select id,status,created_at,photo_file_ids,substr(raw_text,1,45),json_extract(parsed,'$.price_vnd'),json_extract(parsed,'$.street') from tg_listings where broker_id=9119079238 order by created_at desc limit ?", (n,)):
        print("  DB", r[0], r[1], int(r[2]), "photos=%d" % len(json.loads(r[3] or "[]")), r[4], r[5], r[6])


def pds():
    for r in db("select id,source,created_at,substr(raw_text,1,40) from paste_drafts where broker_id=9119079238 order by created_at"):
        print("  PD", r[0], r[1], int(r[2]), r[3])


async def main():
    async with T("6") as t:
        await t.cleanup()
        A2 = A.replace("đường Võ Nguyên Giáp", "đường Võ Nguyên Giáp số 303").replace("Giá 12tr", "Giá 11tr")
        C2 = C.replace("đường Nguyễn Văn Thoại", "đường Nguyễn Văn Thoại số 77")
        print("BEFORE"); lst(2); pds()
        n = len(t.events)
        a = await t.c.send_message(t.bot, A2); t.log("me_text", a, sent_text="A2")
        b = await t.c.send_message(t.bot, C2); t.log("me_text", b, sent_text="C2")
        print("ME A2 #%s C2 #%s %s %s" % (a.id, b.id, a.date.isoformat()[11:19], b.date.isoformat()[11:19]))
        t.last = time.time()
        await t.settle(8, 30)
        t.show(n)
        pds()
        # gui 2 anh ghep
        n = len(t.events)
        await t.photo(IMG(13), quiet=14, maxw=45)
        lst(3); pds()
        await t.recent(6)
asyncio.run(main())
