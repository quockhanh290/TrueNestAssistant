import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from mini import *


async def body(pg, n=1400):
    return (await pg.inner_text("body"))[:n].replace("\n", " | ")


async def run():
    url = await get_url()
    async with async_playwright() as p:
        b, pg = await open_app(p, url)
        await pg.get_by_text("Quản lý căn").first.click()
        await pg.wait_for_timeout(1500)
        await pg.get_by_text("Bài đăng sẵn").first.click()
        await pg.wait_for_timeout(2000)
        await pg.get_by_text("Tạo bài đăng").nth(2).click()
        await pg.wait_for_timeout(2000)
        print("PATH", pg.url.split("#")[0].split("?")[0][-50:])
        await pg.get_by_text("Tạo bài đăng").last.click()
        await pg.wait_for_timeout(9000)
        await pg.screenshot(path=str(SHOTS / "40_vi_post.png"), full_page=True)
        print("VI:", await body(pg, 1500))
        await pg.get_by_text("English").first.click()
        await pg.wait_for_timeout(1500)
        print("EN tab:", await body(pg, 500))
        await pg.get_by_text("Tạo bài đăng").last.click()
        await pg.wait_for_timeout(15000)
        await pg.screenshot(path=str(SHOTS / "41_en_post.png"), full_page=True)
        print("EN:", await body(pg, 1800))
        await b.close()

asyncio.run(run())
