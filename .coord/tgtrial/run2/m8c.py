import sys
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from mini import *


async def run():
    url = await get_url()
    async with async_playwright() as p:
        b, pg = await open_app(p, url)
        await pg.get_by_text("Quản lý căn").first.click()
        await pg.wait_for_timeout(1500)
        await pg.get_by_text("Studio · Hồ Nghinh, Sơn Trà").first.click()
        await pg.wait_for_timeout(2000)
        await pg.get_by_text("+ Chưa có").nth(9).click()
        await pg.wait_for_timeout(1500)
        print("ACTIVE", await pg.evaluate("(()=>{const e=document.activeElement;return [e.tagName,e.placeholder,e.id,e.name, window.scrollY]})()"))
        fee = pg.locator("input[placeholder='Ví dụ 2tr hoặc 2000000']")
        await fee.fill("500")
        await fee.focus()
        vis = await pg.get_by_role("button", name="Lưu thay đổi").is_visible()
        print("save visible while fee focused:", vis)
        await pg.evaluate("document.activeElement.blur()")
        await pg.wait_for_timeout(600)
        print("save visible after blur:", await pg.get_by_role("button", name="Lưu thay đổi").is_visible())
        await pg.get_by_role("button", name="Lưu thay đổi").click()
        await pg.wait_for_timeout(2500)
        print("PATH", pg.url.split("#")[0].split("?")[0][-50:])
        txt = await pg.inner_text("body")
        i = txt.find("Ý anh là")
        print("HAS 500:", i >= 0, "|", txt[max(0, i - 120):i + 120].replace("\n", " | ") if i >= 0 else txt[:400].replace("\n", " | "))
        print("fee value now:", await fee.input_value() if await fee.count() else None)
        await pg.screenshot(path=str(SHOTS / "23_after_save_fee500.png"))
        await b.close()

asyncio.run(run())
