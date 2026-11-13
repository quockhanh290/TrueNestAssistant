import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from mini import *
import json


async def body(pg, n=1400):
    return (await pg.inner_text("body"))[:n].replace("\n", " | ")


def meta():
    r = db("select saved_post, saved_post_meta from tg_listings where id='tg:8ccff370f497'")[0]
    print("DB saved_post", (r[0] or "")[:300].replace("\n", " | "))
    print("DB meta", (r[1] or "")[:700])


async def run():
    meta()
    url = await get_url()
    async with async_playwright() as p:
        b, pg = await open_app(p, url.replace("/#", "/v2/listings/tg%3A8ccff370f497/post#", 1))
        await pg.wait_for_timeout(1500)
        print("CHIPS0:", (await body(pg, 300)))
        await pg.get_by_text("Sửa bài").last.click()
        await pg.wait_for_timeout(1500)
        ta = pg.locator("textarea")
        print("textarea", await ta.count())
        cur = await ta.first.input_value()
        await ta.first.fill(cur + "\nGần siêu thị, yên tĩnh.")
        await pg.screenshot(path=str(SHOTS / "42_edit_vi.png"))
        await pg.evaluate("document.activeElement.blur()")
        await pg.wait_for_timeout(500)
        print("BTNS", await pg.evaluate("[...document.querySelectorAll('button')].map(e=>(e.innerText||'').trim().slice(0,20)).filter(x=>x).slice(-8)"))
        await pg.get_by_text("Lưu").last.click()
        await pg.wait_for_timeout(3000)
        print("AFTER SAVE VI:", await body(pg, 900))
        await pg.get_by_text("English").first.click()
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=str(SHOTS / "43_en_after_vi_edit.png"), full_page=True)
        print("EN after VI edit:", await body(pg, 1400))
        await b.close()
    meta()

asyncio.run(run())
