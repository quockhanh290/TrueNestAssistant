import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from mini import *
import json


async def body(pg, n=1400):
    return (await pg.inner_text("body"))[:n].replace("\n", " | ")


def sp():
    r = db("select saved_post from tg_listings where id='tg:8ccff370f497'")[0][0]
    d = json.loads(r)
    for k, v in d.items():
        print("  DB", k, "...", v[-70:].replace("\n", " | "))


async def edit(pg, tab, extra):
    await pg.get_by_text(tab).first.click()
    await pg.wait_for_timeout(1200)
    await pg.get_by_text("Sửa bài").last.click()
    await pg.wait_for_timeout(1000)
    ta = pg.locator("textarea").first
    await ta.fill((await ta.input_value()) + "\n" + extra)
    await pg.evaluate("document.activeElement.blur()")
    await pg.wait_for_timeout(400)
    await pg.get_by_text("Lưu bài").last.click()
    await pg.wait_for_timeout(5000)


async def run():
    url = await get_url()
    async with async_playwright() as p:
        b, pg = await open_app(p, url.replace("/#", "/v2/listings/tg%3A8ccff370f497/post#", 1))
        await pg.wait_for_timeout(1500)
        await edit(pg, "English", "HANDEDIT-EN quiet street.")
        print("after EN hand edit"); sp()
        await edit(pg, "Tiếng Việt", "Sửa tiếp bản Việt lần hai.")
        print("after VI second edit"); sp()
        await pg.get_by_text("English").first.click()
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=str(SHOTS / "44_en_after_hand_then_vi.png"), full_page=True)
        print("EN view:", await body(pg, 1500))
        await b.close()

asyncio.run(run())
