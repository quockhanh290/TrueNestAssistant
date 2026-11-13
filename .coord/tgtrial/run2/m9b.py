import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from mini import *

DETAIL = "http://127.0.0.1:8080/v2/listings/tg%3A1627d9931ffa"
INFO = "document.querySelectorAll('input,textarea,select').length"


async def dump(pg, tag):
    print("==", tag, "PATH", pg.url.split("#")[0].split("?")[0][-60:])
    print((await pg.inner_text("body"))[:900].replace("\n", " | "))
    print("INPUTS", await pg.evaluate("[...document.querySelectorAll('input,textarea,select')].map(e=>[e.tagName,e.type,e.inputMode,e.placeholder,e.value])"))
    print("BTN", await pg.evaluate("[...document.querySelectorAll('button')].map(e=>(e.innerText||'').trim().slice(0,25)).filter(x=>x).slice(-14)"))


async def run():
    url = await get_url()
    async with async_playwright() as p:
        b, pg = await open_app(p, url)
        await pg.get_by_text("Quản lý căn").first.click()
        await pg.wait_for_timeout(1500)
        await pg.get_by_text("Studio · Hồ Nghinh, Sơn Trà").first.click()
        await pg.wait_for_timeout(2000)
        items = pg.get_by_text("+ Chưa có")
        print("count +Chưa có", await items.count())
        await items.nth(9).click()
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=str(SHOTS / "12_tap_phiquanly.png"))
        await dump(pg, "after tap idx9 (Phí quản lý expected)")
        await b.close()

asyncio.run(run())
