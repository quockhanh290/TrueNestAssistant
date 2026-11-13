"""One action per call against a bot, as the trial account.
tg.py <bot> dump [n]            last n messages (default 6)
tg.py <bot> send <text>         send text, wait, print new messages
tg.py <bot> click <id> <label>  press the inline button with that label on message id
tg.py <bot> shot <id> <label> <png>  open the web_app button in a 390px browser and screenshot it
"""
import asyncio
import sys
import time

sys.path.insert(0, r"D:\TrueNest\TrueNestTGT\scripts\dev\tgtrial")
from common import SESSION_PATH, ENV_PATH, read_env  # noqa: E402
from telethon import TelegramClient, functions  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def describe(m):
    out = [f"#{m.id} {'>>' if m.out else '<<'} {m.date:%H:%M:%S} " + (m.raw_text or "").replace("\n", " / ")]
    if m.photo:
        out.append("   [ảnh]")
    for row in (m.buttons or []):
        cells = []
        for b in row:
            raw = getattr(b.button, "type", None) or b.button
            name = type(raw).__name__
            if "WebView" in name:
                kind = "web:" + raw.url.split("?")[0].split("#")[0][-40:]
            elif getattr(raw, "url", None):
                kind = "url:" + raw.url[:50]
            elif getattr(raw, "data", None) is not None:
                kind = "cb:" + raw.data.decode(errors="replace")
            else:
                kind = name
            cells.append(f"[{b.text} | {kind}]")
        out.append("   " + " ".join(cells))
    return "\n".join(out)


async def recent(client, bot, after=0, n=6):
    msgs = await client.get_messages(bot, limit=n)
    return [m for m in reversed(msgs) if m.id > after]


async def settle(client, bot, after, wait=25):
    deadline, seen, last = time.time() + wait, {}, None
    while time.time() < deadline:
        for m in await client.get_messages(bot, limit=15, min_id=after):
            if m.id not in seen:
                seen[m.id], last = m, time.time()
        if last and time.time() - last > 3:
            break
        await asyncio.sleep(1)
    return [seen[k] for k in sorted(seen)]


async def main():
    env = read_env(ENV_PATH)
    bot_name, action, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    client = TelegramClient(str(SESSION_PATH), int(env["TG_API_ID"]), env["TG_API_HASH"])
    await client.connect()
    try:
        bot = await client.get_entity(bot_name)
        last = (await client.get_messages(bot, limit=1) or [None])[0]
        last_id = last.id if last else 0
        if action == "dump":
            for m in await recent(client, bot, n=int(args[0]) if args else 6):
                print(describe(m))
            return
        if action == "send":
            await client.send_message(bot, " ".join(args))
        elif action == "photo":
            from common import generate_trial_images
            from pathlib import Path
            img = generate_trial_images(Path(__file__).with_name("img"), 1)[0]
            await client.send_file(bot, str(img), caption=" ".join(args))
        elif action in ("click", "shot"):
            msg = await client.get_messages(bot, ids=int(args[0]))
            target = None
            for row in (msg.buttons or []):
                for b in row:
                    if b.text.strip() == args[1].strip():
                        target = b
            if target is None:
                print("không thấy nút", args[1]); return
            if action == "click":
                try:
                    await target.click()
                except Exception as exc:  # callback answer timeouts are fine
                    print("click:", type(exc).__name__)
                # an edit keeps the id: print that message again too
                await asyncio.sleep(3)
                print(describe(await client.get_messages(bot, ids=int(args[0]))))
            else:
                raw = getattr(target.button, "type", None) or target.button
                res = await client(functions.messages.RequestWebViewRequest(
                    peer=bot, bot=bot, platform="android", url=raw.url, from_bot_menu=False))
                from playwright.async_api import async_playwright
                async with async_playwright() as p:
                    br = await p.chromium.launch()
                    page = await br.new_page(viewport={"width": 390, "height": 844})
                    await page.goto(res.url)
                    await page.wait_for_timeout(6000)
                    await page.screenshot(path=args[2])
                    print("chụp:", args[2], "| tiêu đề:", await page.title())
                    body = (await page.inner_text("body"))[:600].replace("\n", " / ")
                    print("chữ trang:", body)
                    await br.close()
                return
        for m in await settle(client, bot, last_id):
            print(describe(m))
    finally:
        await client.disconnect()


asyncio.run(main())
