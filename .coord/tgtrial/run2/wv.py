import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
from telethon import functions
from urllib.parse import urlsplit
async def main():
    async with T("wv") as t:
        for name, req in (("main", lambda: functions.messages.RequestMainWebViewRequest(peer=t.bot, bot=t.bot, platform="android")),
                          ("menu", lambda: functions.messages.RequestWebViewRequest(peer=t.bot, bot=t.bot, platform="android", from_bot_menu=True, url=None))):
            try:
                r = await t.c(req())
                u = urlsplit(r.url)
                print(name, "OK", u.scheme, u.netloc, u.path, "query_len", len(u.query), "frag_len", len(u.fragment))
            except Exception as e:
                print(name, "ERR", type(e).__name__, str(e)[:150])
asyncio.run(main())
