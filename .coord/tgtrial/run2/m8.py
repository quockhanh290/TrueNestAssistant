import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from mini import *


async def run():
    url = await get_url()
    async with async_playwright() as p:
        b, pg = await open_app(p, url)
        await pg.get_by_text("Quản lý căn").first.click()
        await pg.wait_for_timeout(2500)
        print("PATH", pg.url.split("#")[0].split("?")[0][-40:])
        await pg.screenshot(path=str(SHOTS / "10_listings.png"))
        print((await pg.inner_text("body"))[:1800])
        await b.close()

asyncio.run(run())
