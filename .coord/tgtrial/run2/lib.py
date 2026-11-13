import sys, asyncio, json, time, sqlite3
from pathlib import Path
from datetime import datetime, timezone
from telethon import TelegramClient, events
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
S = Path(r"D:\TrueNest\secrets")
HERE = Path(__file__).parent
LOG = HERE / "trial.jsonl"
DB = r"D:\TrueNest\TrueNestAssistant\broker_bot.db"
env = dict(l.split("=", 1) for l in (S / "tg_trial.env").read_text(encoding="utf-8-sig").splitlines() if "=" in l)
BOT = env["BOT_USERNAME"].lstrip("@")
SRC = "TrueNest trial source"
A = "Cho thuê căn hộ 2 phòng ngủ đường Võ Nguyên Giáp, phường Mỹ An, quận Ngũ Hành Sơn.\nGiá 12tr/tháng, đã gồm phí quản lý. Full nội thất, có ban công, thang máy, cho nuôi thú cưng.\nTrống từ 15/11. Liên hệ: 0900000000"
B = "Cho thuê studio gần biển Mỹ Khê, đường Hồ Nghinh, có bếp, máy giặt, ban công. Trống ngay."
C = "Cho thuê nhà nguyên căn 3 phòng ngủ đường Nguyễn Văn Thoại, giá 18tr/tháng, sân đậu ô tô, trống từ 1/12. Liên hệ 0900000000"


def db(sql, args=()):
    c = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
    try:
        return c.execute(sql, args).fetchall()
    finally:
        c.close()


def btns(m):
    return [[b.text for b in row] for row in (m.buttons or [])]


class T:
    def __init__(self, scen):
        self.scen = scen
        self.c = TelegramClient(str(S / "tg_trial"), int(env["TG_API_ID"]), env["TG_API_HASH"])
        self.events = []

    async def __aenter__(self):
        await self.c.start()
        self.bot = await self.c.get_entity(BOT)
        self.me = await self.c.get_me()
        self.c.add_event_handler(self._new, events.NewMessage(chats=self.bot, incoming=True))
        self.c.add_event_handler(self._edit, events.MessageEdited(chats=self.bot, incoming=True))
        self.last = time.time()
        return self

    async def __aexit__(self, *a):
        await self.c.disconnect()

    def log(self, kind, m=None, **kw):
        row = {"scen": self.scen, "kind": kind, "wall": datetime.now(timezone.utc).isoformat()}
        if m is not None:
            row.update(id=m.id, date=m.date.isoformat(), reply_to=m.reply_to_msg_id, text=(m.raw_text or "")[:700], buttons=btns(m),
                       photo=bool(m.photo), edit_date=m.edit_date.isoformat() if m.edit_date else None)
        row.update(kw)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    async def _new(self, ev):
        self.last = time.time()
        r = self.log("bot_new", ev.message)
        self.events.append(r)

    async def _edit(self, ev):
        self.last = time.time()
        r = self.log("bot_edit", ev.message)
        self.events.append(r)

    async def settle(self, quiet=7, maxw=45):
        t0 = time.time()
        while time.time() - t0 < maxw:
            await asyncio.sleep(1)
            if time.time() - self.last >= quiet:
                break

    def show(self, since=0):
        for r in self.events[since:]:
            print("  [%s #%s %s%s] %s %s" % (r["kind"][4:], r["id"], r["date"][11:19], (" r>%s" % r["reply_to"]) if r["reply_to"] else "", r["text"][:600].replace("\n", " | "), r["buttons"] if r["buttons"] else ""))

    async def say(self, text, reply_to=None, quiet=7, maxw=45):
        n = len(self.events)
        self.last = time.time()
        m = await self.c.send_message(self.bot, text, reply_to=reply_to)
        self.log("me_text", m, sent_text=text[:300])
        print("ME #%s %s: %s" % (m.id, m.date.isoformat()[11:19], text[:80].replace("\n", " | ")))
        await self.settle(quiet, maxw)
        self.show(n)
        return m

    async def photo(self, path, quiet=7, maxw=45, wait=True):
        n = len(self.events)
        self.last = time.time()
        m = await self.c.send_file(self.bot, str(path))
        self.log("me_photo", m)
        print("ME photo #%s %s" % (m.id, m.date.isoformat()[11:19]))
        if wait:
            await self.settle(quiet, maxw)
            self.show(n)
        return m

    async def click(self, msg_id, label, quiet=7, maxw=45):
        m = await self.c.get_messages(self.bot, ids=msg_id)
        n = len(self.events)
        self.last = time.time()
        if not m:
            print("NO MSG", msg_id)
            return None
        for row in (m.buttons or []):
            for b in row:
                if label in b.text:
                    print("CLICK #%s '%s'" % (msg_id, b.text))
                    self.log("click", m, label=b.text)
                    try:
                        r = await b.click()
                        if r is not None and getattr(r, "message", None):
                            print("  answer:", r.message)
                            self.log("cb_answer", answer=r.message)
                    except Exception as e:
                        print("  click err", type(e).__name__, e)
                    await self.settle(quiet, maxw)
                    self.show(n)
                    return True
        print("NO BUTTON", label, "in", msg_id, btns(m))
        return False

    async def recent(self, n=12):
        ms = await self.c.get_messages(self.bot, limit=n)
        for m in reversed(ms):
            print("%s #%s %s %s %s" % ("ME" if m.out else "BOT", m.id, m.date.isoformat()[11:19], (m.raw_text or ("<photo>" if m.photo else ""))[:260].replace("\n", " | "), btns(m) or ""))
        return ms

    async def src(self, megagroup=True):
        async for d in self.c.iter_dialogs():
            e = d.entity
            if d.name == SRC and bool(getattr(e, "megagroup", False)) == megagroup:
                return e

    async def fwd(self, ids, source, album=False, quiet=7, maxw=45, wait=True):
        n = len(self.events)
        self.last = time.time()
        r = await self.c.forward_messages(self.bot, ids, from_peer=source, as_album=album)
        r = r if isinstance(r, list) else [r]
        for m in r:
            self.log("me_fwd", m)
        print("FWD ids=%s -> %s" % (ids, [m.id for m in r]))
        if wait:
            await self.settle(quiet, maxw)
            self.show(n)
        return r

    async def cleanup(self, rounds=8):
        """Huy moi bai cho bang chinh nut bot dua ra."""
        for _ in range(rounds):
            ms = await self.c.get_messages(self.bot, limit=40)
            clicked = False
            for m in ms:
                if m.out or not m.buttons:
                    continue
                for row in m.buttons:
                    for b in row:
                        if "Huỷ" in b.text or "Hủy" in b.text:
                            print("CLEAN click #%s '%s'" % (m.id, b.text))
                            self.log("clean", m, label=b.text)
                            try:
                                await b.click()
                            except Exception as e:
                                print("  err", type(e).__name__)
                            await self.settle(4, 10)
                            clicked = True
                            break
                    if clicked:
                        break
                if clicked:
                    break
            if not clicked:
                break
