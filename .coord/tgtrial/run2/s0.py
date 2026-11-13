import asyncio, sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *


async def main():
    async with T("0") as t:
        print("me", t.me.id)
        await t.recent(25)
        print(db("select count(*) from tg_listings"), db("select count(*) from paste_drafts"))
        for g in (True, False):
            s = await t.src(g)
            print("src megagroup", g, bool(s))
            if s:
                ms = await t.c.get_messages(s, limit=30)
                for m in reversed(ms):
                    print("  src #%s grouped=%s %s" % (m.id, m.grouped_id, (m.raw_text or "<photo>")[:50].replace("\n", " ")))


asyncio.run(main())
