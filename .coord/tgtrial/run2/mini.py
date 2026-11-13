import sys, json
sys.path.insert(0, r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\run2")
from lib import *
from telethon import functions
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
SHOTS = HERE / "shots"
async def get_url():
    async with T("mini") as t:
        r = await t.c(functions.messages.RequestMainWebViewRequest(peer=t.bot, bot=t.bot, platform="android"))
        return r.url.replace(urlsplit(r.url).netloc, '127.0.0.1:8080').replace('https://', 'http://', 1)
async def open_app(p, url, path=None):
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
        user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36 Telegram-Android/10.0")
    pg = await ctx.new_page()
    try:
        await pg.goto(url)
    except Exception as e:
        print('goto err', type(e).__name__); raise SystemExit(1)
    await pg.wait_for_timeout(4000)
    return b, pg
async def main():
    url = await get_url()
    async with async_playwright() as p:
        b, pg = await open_app(p, url)
        print("URL path", pg.url.split("#")[0].split("?")[0][-60:])
        await pg.screenshot(path=str(SHOTS / "00_home.png"))
        print((await pg.inner_text("body"))[:800])
        print("tg?", await pg.evaluate("!!(window.Telegram&&Telegram.WebApp&&Telegram.WebApp.initData)"))
        await b.close()
if __name__ == "__main__": asyncio.run(main())
