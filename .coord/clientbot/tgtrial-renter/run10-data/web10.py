"""Open a bot's web_app button as the trial account in a 390px browser and run steps.
web.py <bot> <msg_id> <button label> <out.png> [step ...]
step: click:<text>  |  clicksel:<css>  |  fill:<css>=<value>  |  wait:<ms>  |  shot:<png>
Never prints the webview URL (it carries initData).
"""
import asyncio
import sys

sys.path.insert(0, r"D:\TrueNest\TrueNestTGT\scripts\dev\tgtrial")
from common import SESSION_PATH, ENV_PATH, read_env  # noqa: E402
from telethon import TelegramClient, functions  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


async def _retry(route):
    import asyncio as a
    for i in range(6):
        r = await route.fetch()
        if r.status != 502:
            break
        await a.sleep(0.4 * (i + 1))
    await route.fulfill(response=r)


async def main():
    bot_name, msg_id, label, out, steps = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:]
    env = read_env(ENV_PATH)
    client = TelegramClient(str(SESSION_PATH), int(env["TG_API_ID"]), env["TG_API_HASH"])
    await client.connect()
    try:
        bot = await client.get_entity(bot_name)
        msg = await client.get_messages(bot, ids=msg_id)
        target = [b for row in (msg.buttons or []) for b in row if b.text.strip() == label.strip()]
        if not target:
            print("không thấy nút", label); return
        raw = getattr(target[0].button, "type", None) or target[0].button
        res = await client(functions.messages.RequestWebViewRequest(
            peer=bot, bot=bot, platform="android", url=raw.url, from_bot_menu=False))
        url = res.url
        import os
        if os.environ.get('SWAP'):
            import re as _re
            url = _re.sub(r'(https://[^/]+)/v2/[^?#]*', lambda m: m.group(1)+os.environ['SWAP'], url, count=1)
    finally:
        await client.disconnect()
    async with async_playwright() as p:
        br = await p.chromium.launch()
        page = await br.new_page(viewport={"width": 390, "height": 844}); await page.route("**/static/**", _retry); page.on("dialog", lambda d: (print("dialog:", d.message[:100]), asyncio.ensure_future(d.accept())))
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("response", lambda r: errors.append(f"{r.status} {r.url.split('?')[0].split('#')[0]}") if r.status >= 400 else None)
        for attempt in range(4):
            if attempt:
                await page.close()
                page = await br.new_page(viewport={"width": 390, "height": 844}); await page.route("**/static/**", _retry); page.on("dialog", lambda d: (print("dialog:", d.message[:100]), asyncio.ensure_future(d.accept())))
                page.on("response", lambda r: errors.append(f"{r.status} {r.url.split('?')[0].split('#')[0]}") if r.status >= 400 else None)
            errors.clear()
            await page.goto(url)
            await page.wait_for_timeout(8000)
            if not any(e.startswith("502") for e in errors):
                break
            print("lần mở", attempt + 1, "gặp 502:", [e for e in errors if e.startswith("502")])
        for step in steps:
            kind, _, arg = step.partition(":")
            try:
                if kind == "click":
                    await page.get_by_text(arg, exact=True).first.click(timeout=5000)
                elif kind == "clicksel":
                    await page.locator(arg).first.click(timeout=5000)
                elif kind == "fill":
                    sel, _, val = arg.rpartition("=")
                    await page.locator(sel).first.fill(val, timeout=5000)
                elif kind == "js":
                    print("js:", str(await page.evaluate(arg))[:400])
                elif kind == "db":
                    import sqlite3
                    c = sqlite3.connect("file:D:/TrueNest/TrueNestAssistant/broker_bot.db?mode=ro", uri=True)
                    print("db skips:", c.execute("select request_id,listing_id,broker_id from renter_offer_skips").fetchall()); c.close()
                elif kind == "text":
                    print("text:", (await page.inner_text("body"))[:700].replace(chr(10), " / "))
                elif kind == "wait":
                    await page.wait_for_timeout(int(arg))
                elif kind == "shot":
                    await page.screenshot(path=arg, full_page=True)
                await page.wait_for_timeout(600)
            except Exception as exc:
                print("bước lỗi", step, type(exc).__name__, str(exc).splitlines()[0][:120])
        await page.wait_for_timeout(1500)
        await page.screenshot(path=out, full_page=True)
        print("chụp:", out)
        print("chữ trang:", (await page.inner_text("body"))[:900].replace("\n", " / "))
        if errors:
            print("lỗi console:", errors[:3])
        await br.close()


asyncio.run(main())
