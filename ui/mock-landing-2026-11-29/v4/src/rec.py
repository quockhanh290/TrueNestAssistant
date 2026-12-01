"""Chạy hội thoại thật qua BotLayer (DB tạm), ghi JSON cho render.py. Không sửa code sản phẩm."""
import json, os, sys, traceback
from pathlib import Path
ROOT = Path(r"D:/TrueNest/TrueNestAssistant")
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT)); import _layout
os.environ.setdefault("E2E_RUN_DIR", r"C:\tmp\e2e_run")
from scripts.e2e import runner
runner.safety_check()
runner.load_corpus = lambda *a, **k: {}
os.environ["LISTING_AI"] = "0"
os.environ["E2E_FAMILY"] = "Q"


def rows_of(markup):
    out = []
    for row in getattr(markup, "inline_keyboard", None) or []:
        out.append([b.text for b in row])
    return out


class Rec:
    def __init__(self, uid=880500, tier="free", seed=False):
        import db
        self.sim = runner.Simulation()
        self.bot = self.sim.bot
        self.uid = uid
        self.events = []
        self.cur = 0
        import db as _db
        if tier is not None:
            _db.get_or_create_broker(uid, f"sim-{uid}", "Sim Môi giới")
            _db.update_broker(uid, tier=tier, pronoun="anh")
            _db.set_broker_phone(uid, "0900000001")
        self.closers = []
        self.cm = self.bot.session(); self.cm.__enter__()

    def close(self):
        for c in reversed(self.closers):
            try: c()
            except Exception: pass
        try: self.cm.__exit__(None, None, None)
        except Exception: pass

    def _collect(self):
        for m in self.bot.outbox[self.cur:]:
            k = m.get("kind")
            if k == "alert":
                self.events.append({"d": "bot", "kind": "alert", "text": m.get("text", ""), "rows": []})
            else:
                self.events.append({"d": "bot", "kind": "edit" if k == "edit" else "msg",
                                    "text": m.get("text", ""), "rows": rows_of(m.get("markup"))})
        self.cur = len(self.bot.outbox)

    def _in(self, kind, text, fwd=None):
        self._collect()
        ev = {"d": "me", "kind": kind, "text": text}
        if fwd: ev["fwd"] = fwd
        self.events.append(ev)

    def say(self, text, uid=None):
        self._in("text", text); self.bot.text(uid or self.uid, text); self._collect()
    def fwd(self, text, title="Kênh Cho Thuê Đà Nẵng", mid=7):
        from scripts.e2e.fake_telegram import origin_channel
        self._in("text", text, title); self.bot.fwd_text(self.uid, text, origin_channel(title, mid)); self._collect()
    def photo(self, fid="p1"):
        self._in("photo", ""); self.bot.photo(self.uid, fid); self._collect()
    def fwdphoto(self, caption, fid="p1", title="Kênh Cho Thuê Đà Nẵng", mid=7, mg=None):
        from scripts.e2e.fake_telegram import origin_channel
        self._in("photo", caption, title)
        self.bot.fwd_photo(self.uid, fid, caption=caption, media_group_id=mg, origin=origin_channel(title, mid)); self.bot.advance(0.3); self._collect()
    def album(self, n, caption, title="Kênh Cho Thuê Đà Nẵng", mid=7):
        """album n ảnh forward: ghi một dòng 'ảnh x n' cho gọn, nhưng gửi đủ n ảnh thật."""
        from scripts.e2e.fake_telegram import origin_channel
        self._collect(); self.events.append({"d": "me", "kind": "photo", "text": caption, "fwd": title, "count": n})
        for i in range(n):
            self.bot.fwd_photo(self.uid, f"al-{i}", caption=caption if i == 0 else None, media_group_id="mg-1", origin=origin_channel(title, mid))
            self.bot.advance(0.3)
        self.bot.advance(3.0); self.bot.drain(); self._collect()
    def tap(self, label, uid=None):
        self._collect()
        start = max(0, self.cur - 6)
        # tìm nút trong 6 tin gần nhất (tap_label quét từ cuối)
        self.events.append({"d": "me", "kind": "tap", "text": label})
        self.bot.tap_label(uid or self.uid, label, start=0); self._collect()
    def tap_data(self, data, uid=None):
        for item in reversed(self.bot.outbox):
            for row in getattr(item.get("markup"), "inline_keyboard", None) or []:
                for b in row:
                    if b.callback_data == data:
                        self._collect(); self.events.append({"d": "me", "kind": "tap", "text": b.text})
                        self.bot.tap(uid or self.uid, data); self._collect(); return
        raise AssertionError(f"không có nút data={data!r}")
    def tap_like(self, sub):
        for item in reversed(self.bot.outbox):
            for row in getattr(item.get("markup"), "inline_keyboard", None) or []:
                hits = [b for b in row if sub in b.text]
                if hits:
                    return self.tap(hits[0].text)
        raise AssertionError(f"không có nút chứa {sub!r}")
    def cmd(self, name, args=None, uid=None):
        import bot as botmod
        uid = uid or self.uid
        self._in("text", "/" + name)
        ctx = self.bot.ctx(uid); ctx.args = args or []
        fn = {"start": botmod.cmd_start, "menu": botmod.cmd_menu, "help": botmod.cmd_help}.get(name)
        if fn is None:
            from broker_clients import feat_clients, feat_viewings; from account import feat_premium; from reminders import feat_notify; from listings import feat_templates
            fn = {"clients": feat_clients.cmd_clients, "viewings": feat_viewings.cmd_viewings,
                  "premium": feat_premium.cmd_premium, "thongbao": feat_notify.cmd_thongbao,
                  "templates": feat_templates.cmd_templates}[name]
        self.bot.run(fn(self.bot_update(uid, "/" + name), ctx)); self._collect()
    def bot_update(self, uid, text):
        from scripts.e2e.fake_telegram import MessageUpdate
        return MessageUpdate(self.bot.message(uid, text=text))
    def flush(self):
        self.bot.flush_buffers(self.uid); self._collect()
        if any("Đủ rồi, xử lý đi" in b for e in self.events[-3:] for r in e.get("rows", []) for b in r):
            self.tap("✅ Đủ rồi, xử lý đi")
    def note(self, text):
        self._collect(); self.events.append({"d": "note", "text": text})
    def done(self):
        self.bot.drain() if False else None
        self._collect(); return self.events


CASES = []
def case(cid, title, desc):
    def deco(fn):
        CASES.append((cid, title, desc, fn)); return fn
    return deco

