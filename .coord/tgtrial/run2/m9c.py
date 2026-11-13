import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from mini import *

OV = "({sw: document.documentElement.scrollWidth, iw: innerWidth})"


async def run():
    url = await get_url()
    async with async_playwright() as p:
        b, pg = await open_app(p, url)
        await pg.get_by_text("Quản lý căn").first.click()
        await pg.wait_for_timeout(1500)
        await pg.get_by_text("Bài đăng sẵn").first.click()
        await pg.wait_for_timeout(2500)
        print("PATH", pg.url.split("#")[0].split("?")[0][-50:])
        await pg.screenshot(path=str(SHOTS / "30_posts.png"), full_page=True)
        print((await pg.inner_text("body"))[:700].replace("\n", " | "))
        print("overflow", await pg.evaluate(OV))
        rows = pg.get_by_text("Tạo bài đăng")
        print("rows", await rows.count())
        await rows.first.click()
        await pg.wait_for_timeout(2500)
        print("PATH2", pg.url.split("#")[0].split("?")[0][-60:])
        await pg.screenshot(path=str(SHOTS / "31_post_detail.png"), full_page=True)
        print((await pg.inner_text("body"))[:900].replace("\n", " | "))
        print("overflow", await pg.evaluate(OV))
        # language bar geometry
        print("LANG", await pg.evaluate("""[...document.querySelectorAll('button,[role=tab]')].filter(e=>/English|Tiếng|한국|中文|Русский|VI|EN/.test(e.innerText)).map(e=>{const r=e.getBoundingClientRect();return [e.innerText.trim().slice(0,14),Math.round(r.left),Math.round(r.top),Math.round(r.right)]})"""))
        print("has 'Không xác định':", "Không xác định" in await pg.inner_text("body"))
        await b.close()

asyncio.run(run())
