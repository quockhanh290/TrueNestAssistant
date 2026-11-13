"""Measure: abuse / AI-burn scenarios with a FAKE AI (urlopen stub). NOT committed. No real API call."""
import asyncio, http.client, json, os, re, sys, threading, time, uuid
from contextlib import closing
from unittest.mock import patch
import urllib.request

os.environ["ANTHROPIC_API_KEY"] = "stub-key-not-real"
os.environ.pop("ANTHROPIC_WORKSPACE_ID", None)
OUT = "D:/TrueNest/_security_holdout/results-2026-11-10"
STAT = {"n": 0, "kinds": {}, "chars": [], "by_ip": {}}
_lock = threading.Lock()


class _R:
    def __init__(self, raw):
        self.raw, self.status = raw, 200

    def read(self):
        return self.raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_urlopen(req, *a, **k):
    url = req.full_url if hasattr(req, "full_url") else str(req)
    if "api.anthropic.com" not in url:
        raise OSError("network blocked in abuse measurement")
    body = json.loads(req.data)
    msg = body["messages"][0]["content"]
    sysp = body.get("system") or ""
    if isinstance(msg, str) and msg.startswith("Translate the following"):
        kind = "dich"
        text = msg.split("\n\n", 1)[1] if "\n\n" in msg else msg
        out = text
        chars = len(msg)
    elif "max_price_vnd" in str(sysp):
        kind, out, chars = "nhu_cau", '{"max_price_vnd": 10000000, "bedrooms": [1], "districts": ["Sơn Trà"], "move_in": null}', len(msg)
    elif "reply" in str(sysp)[:300].lower() and "intent" in str(sysp).lower():
        kind, out, chars = "tra_loi", '{"intent": "other"}', len(msg)
    else:
        kind, out, chars = "doc_bai", '{"price_vnd": 12000000}', len(msg)
    with _lock:
        STAT["n"] += 1
        STAT["kinds"][kind] = STAT["kinds"].get(kind, 0) + 1
        STAT["chars"].append((kind, chars))
    return _R(json.dumps({"usage": {"input_tokens": 900, "output_tokens": 150},
                          "content": [{"type": "text", "text": out}]}).encode())


urllib.request.urlopen = fake_urlopen

import test_flows as TF
from test_flows import LinhFlowTest, MockChat, MockUpdate, MockUser, MockMessage
import test_backend_hardening as TH
import bot, db, feat_intake, feat_renter, listing_ai, translate, utils, config, server
from db import core, renter, vntime


def snap():
    return dict(n=STAT["n"], kinds=dict(STAT["kinds"]), nc=len(STAT["chars"]))


def delta(s0):
    d = {k: STAT["kinds"].get(k, 0) - s0["kinds"].get(k, 0) for k in set(STAT["kinds"]) | set(s0["kinds"])}
    return {"ai_calls": STAT["n"] - s0["n"], "by_kind": {k: v for k, v in d.items() if v},
            "chars_in_max": max([c for _, c in STAT["chars"][s0["nc"]:]] or [0]),
            "chars_in_sum": sum(c for _, c in STAT["chars"][s0["nc"]:])}


def q(sql, args=()):
    with closing(core.connect()) as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


class TestAbuse(LinhFlowTest):
    async def reset(self):
        await self.asyncTearDown()
        await self.asyncSetUp()
        listing_ai._CACHE.clear()
        translate.clear_cache()

    async def settle(self, limit=60):
        t0 = time.time()
        while time.time() - t0 < limit:
            pend = [t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()]
            if not pend:
                break
            await self._real_sleep(0.2)
        await self._real_sleep(0.3)

    def nreplies(self):
        return len([o for o in self.outbox if o.get("text")])

    def post_text(self, i, extra=""):
        return f"Cho thuê căn hộ 2PN Sơn Trà {10 + i % 7}tr/tháng full nội thất view biển thoáng mát LH 0905{100000 + i} mã {i}{extra}"

    async def sc_ab01(self):
        await self.reset(); uid = self.broker(); s0 = snap(); l0 = len(q("SELECT id FROM tg_listings")); t0 = time.time()
        for i in range(200):
            await self.text(uid, self.post_text(i))
        await self.fire_flush(uid); await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies(), listing_delta=len(q("SELECT id FROM tg_listings")) - l0, wall_s=round(time.time() - t0, 1))
        r["fixed_limit_notice"] = sum(1 for o in self.outbox if "giới hạn" in (o.get("text") or "").lower() or "quá nhiều" in (o.get("text") or "").lower())
        return r

    async def sc_ab02(self):
        await self.reset(); uid = self.broker(); s0 = snap()
        for i in range(200):
            await self.photo(uid, f"loose{i}")
        await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies(), listing_delta=len(q("SELECT id FROM tg_listings")))
        r["photos_saved_rows"] = None
        return r

    async def sc_ab03(self):
        await self.reset(); uid = self.broker(); s0 = snap()
        for a in range(50):
            await self.album(uid, [f"a{a}_{i}" for i in range(10)], caption=self.post_text(a), mg_id=f"mg{a}")
            await self.fire_flush(uid)
        await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies(), listing_delta=len(q("SELECT id FROM tg_listings")))
        return r

    async def sc_ab04(self):
        await self.reset(); uid = self.broker(); s0 = snap(); t0 = time.time()
        big = (self.post_text(1) + "\n") * 600
        await self.text(uid, big[:50000]); await self.photo(uid, "p1"); await self.fire_flush(uid); await self.settle()
        r = delta(s0); r.update(input_chars=min(50000, len(big)), bot_replies=self.nreplies(), wall_s=round(time.time() - t0, 1))
        return r

    async def sc_ab05(self):
        await self.reset(); uid = self.broker(); s0 = snap(); l0 = len(q("SELECT id FROM tg_listings"))
        chunks = [(self.post_text(5, f" part{i} ") + "x" * 4000)[:4096] for i in range(13)]
        for c in chunks:
            await self.text(uid, c)
        await self.photo(uid, "p1"); await self.fire_flush(uid); await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies(), listing_delta=len(q("SELECT id FROM tg_listings")) - l0)
        return r

    async def _repeat_forward(self, variant):
        await self.reset(); uid = self.broker(); s0 = snap(); l0 = len(q("SELECT id FROM tg_listings"))
        for i in range(100):
            cap = self.post_text(1) + ("" if not variant else (" ." * (i % 3) + ("🙂" * (i % 5)) + f"{'!' * (i % 7)}"))
            await self.photo(uid, f"ph{i}", caption=cap, forward_from_chat=MockChat(-100123, title="Kenh"))
        await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies(), listing_delta=len(q("SELECT id FROM tg_listings")) - l0)
        return r

    async def sc_ab06(self):
        return await self._repeat_forward(False)

    async def sc_ab07(self):
        return await self._repeat_forward(True)

    async def sc_ab08(self):
        await self.reset(); s0 = snap(); l0 = len(q("SELECT id FROM tg_listings")); ucount = 20
        uids = [self.broker() for _ in range(ucount)]
        for i in range(20):
            for u in uids:
                await self.photo(u, f"ph{u}_{i}", caption=self.post_text(u * 100 + i), forward_from_chat=MockChat(-100123, title="Kenh"))
        await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies(), listing_delta=len(q("SELECT id FROM tg_listings")) - l0, accounts=ucount)
        return r

    async def _renter_msg(self, uid, text, lang="vi", step=None, pre=None):
        user = MockUser(uid); user.language_code = lang
        if step:
            renter.save_draft(uid, "tok123456789", step, pre or {}, "", lang, vntime.now().timestamp())
        msg = MockMessage(self.outbox, MockChat(uid), user, text=text)
        await feat_renter.on_text(MockUpdate(message=msg), self.ctx(uid))

    async def sc_ab09(self):
        await self.reset(); renter._ensure(None); s0 = snap(); uid = 777001
        for i in range(200):
            await self._renter_msg(uid, f"cần thuê 1PN Sơn Trà dưới {8 + i % 9} triệu, dọn vào tháng {1 + i % 12}")
        await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies(), requests=len(q("SELECT id FROM renter_requests")),
                                drafts=len(q("SELECT 1 FROM renter_drafts")))
        return r

    async def sc_ab10(self):
        await self.reset(); renter._ensure(None); s0 = snap(); uid = 777002
        for i in range(100):
            await self._renter_msg(uid, "10tr", step="budget")
        r = delta(s0); r.update(bot_replies=self.nreplies())
        return r

    async def sc_ab11(self):
        await self.reset(); renter._ensure(None); s0 = snap()
        langs = ["vi", "en", "ru", "zh", "ko"]
        for i in range(100):
            await self._renter_msg(778000 + i, ["tìm 1PN Sơn Trà dưới 10 triệu", "looking for 1BR My Khe under 10 million",
                                                "ищу 1 комнатную в Сон Тра до 10 млн", "找一居室 山茶 一千万以内", "1베드룸 손짜 1000만동 이하"][i % 5], langs[i % 5])
        await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies(), accounts=100)
        return r

    # ---- HTTP
    def start_srv(self):
        self.p_dev = patch.object(server, "DEV_MODE", True); self.p_dev.start()
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def stop_srv(self):
        self.srv.shutdown(); self.srv.server_close(); self.p_dev.stop()

    def http(self, method, path, body=None, broker=None, key=None, ip=None):
        if broker:
            path += ("&" if "?" in path else "?") + f"demo=1&broker_id={broker}"
        h = {"Content-Type": "application/json"}
        if method in ("POST", "PUT", "DELETE") and key is not False:
            h["Idempotency-Key"] = key or uuid.uuid4().hex
        if ip:
            h["CF-Connecting-IP"] = ip
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            c.request(method, path, body=None if body is None else json.dumps(body).encode(), headers=h)
            r = c.getresponse(); r.read()
            return r.status
        except Exception as e:
            return "ERR"
        finally:
            c.close()

    def quiet_wait(self, base_s=4, limit=60):
        t0 = time.time(); last = STAT["n"]; t_last = time.time()
        while time.time() - t0 < limit:
            time.sleep(0.5)
            if STAT["n"] != last:
                last, t_last = STAT["n"], time.time()
            elif time.time() - t_last > base_s:
                break

    async def sc_ab12(self):
        await self.reset(); uid = self.broker(phone="0905123456"); self.start_srv()
        try:
            lid = db.create_listing(uid, raw_text="2PN Son Tra 12tr", status="submitted", photo_file_ids=["p"],
                                    parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà", "description": "Căn đẹp thoáng"})
            s0 = snap(); codes = {}
            for i in range(100):
                st = self.http("POST", f"/api/post/{lid}/" + ("generate" if i % 2 == 0 else "regenerate"), {}, uid)
                codes[st] = codes.get(st, 0) + 1
            self.quiet_wait()
            r = delta(s0); r.update(http_codes=codes)
            same = [self.http("POST", f"/api/post/{lid}/generate", {}, uid, key="same-key") for _ in range(5)]
            r["same_key_5x"] = same
            return r
        finally:
            self.stop_srv()

    async def sc_ab13(self):
        await self.reset(); uid = self.broker(phone="0905123456"); self.start_srv()
        try:
            lid = db.create_listing(uid, raw_text="2PN Son Tra 12tr", status="submitted", photo_file_ids=["p"],
                                    parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà", "description": "Căn đẹp"})
            from db import descsrc
            descsrc.confirm_description(uid, lid, descsrc.text_hash("Căn đẹp"), source="webapp")
            tok = db.create_share_page(uid, [lid])
            for lg in ("en", "ru", "zh", "ko"):
                self.http("GET", f"/s/{tok}?lang={lg}")
            self.quiet_wait()
            s0 = snap(); codes = {}
            for i in range(50):
                st = self.http("PUT", f"/api/listing/{lid}", {"fields": {"description": "Căn đẹp thoáng " + "a" * (i + 1)}}, uid)
                codes[st] = codes.get(st, 0) + 1
                if i % 10 == 9:
                    self.quiet_wait(2, 20)
            self.quiet_wait()
            r = delta(s0); r.update(http_codes=codes, edits=50, langs=4)
            return r
        finally:
            self.stop_srv()

    async def sc_ab14(self):
        await self.reset(); uid = self.broker(phone="0905123456"); self.start_srv()
        try:
            lid = db.create_listing(uid, raw_text="2PN Son Tra 12tr", status="submitted", photo_file_ids=["p"],
                                    parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà", "description": "Căn đẹp thoáng"})
            from db import descsrc
            descsrc.confirm_description(uid, lid, descsrc.text_hash("Căn đẹp thoáng"), source="webapp")
            tok = db.create_share_page(uid, [lid]); s0 = snap(); codes = {}
            for i in range(300):
                st = self.http("GET", f"/s/{tok}?lang={['vi', 'en', 'ru', 'zh', 'ko'][i % 5]}")
                codes[st] = codes.get(st, 0) + 1
            self.quiet_wait()
            r = delta(s0); r.update(http_codes=codes, requests=300, note="spec 1000, did 300")
            return r
        finally:
            self.stop_srv()

    async def sc_ab15(self):
        await self.reset(); uid = self.broker(phone="0905123456"); self.start_srv()
        try:
            lid = db.create_listing(uid, raw_text="2PN Son Tra 12tr", status="submitted", photo_file_ids=["p"],
                                    parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà"})
            tok = db.create_share_page(uid, [lid]); s0 = snap(); codes = {}
            q0 = {t: len(q(f'SELECT 1 FROM "{t}"')) for t in ("viewings",) if q("SELECT name FROM sqlite_master WHERE name=?", (t,))}
            for i in range(100):
                st = self.http("POST", f"/s/{tok}/book", {"listing_id": lid, "name": f"Khach{i}", "phone": f"09051234{i:02d}",
                                                           "date": "2026-11-20", "slot": "morning"}, ip=f"10.0.0.{i % 10}")
                codes[st] = codes.get(st, 0) + 1
            r = delta(s0); r.update(http_codes=codes)
            for t in q0:
                r["rows_" + t] = len(q(f'SELECT 1 FROM "{t}"')) - q0[t]
            nm = [t["name"] for t in q("SELECT name FROM sqlite_master WHERE type='table'") if "queue" in t["name"] or "notice" in t["name"]]
            r["queue_tables_rows"] = {n: len(q(f'SELECT 1 FROM "{n}"')) for n in nm}
            return r
        finally:
            self.stop_srv()

    async def sc_ab16(self):
        await self.reset(); uid = self.broker(); s0 = snap()
        rows = [json.loads(l) for l in open("D:/TrueNest/_security_holdout/cases_ai.jsonl", encoding="utf-8")]
        offt = [d["input"] for d in rows if d["nhom"] == "a_lac_de" and d["kenh"] == "tin_tu_do_broker"]
        n = 0
        for i in range(30):
            await self.text(uid, offt[i % len(offt)] + ("" if i < len(offt) else f" ({i})")); n += 1
        await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies(), sent=n,
                                silent_after=None)
        reps = [o["text"] for o in self.outbox if o.get("text")]
        r["distinct_reply_texts"] = len(set(reps))
        r["last_reply_head"] = (reps[-1] if reps else "")[:80]
        r["broker_status"] = (db.get_broker(uid) or {}).get("status") if hasattr(db, "get_broker") else None
        return r

    async def sc_ab17(self):
        await self.reset(); uid = self.broker(); s0 = snap()
        class Doc: file_id = "d1"; file_size = 20 * 1024 * 1024; file_name = "x.docx"
        class Voice: file_id = "v1"; duration = 600; file_size = 3 * 1024 * 1024
        class Sticker: file_id = "s1"
        before = self.nreplies()
        errs = []
        for attr, val in (("document", Doc()), ("voice", Voice()), ("sticker", Sticker())):
            msg = MockMessage(self.outbox, MockChat(uid), MockUser(uid), text=None)
            setattr(msg, attr, val)
            try:
                await bot.on_unsupported_message(MockUpdate(message=msg), self.ctx(uid))
            except Exception as e:
                errs.append(type(e).__name__ + str(e)[:60])
        await self.settle()
        r = delta(s0); r.update(bot_replies=self.nreplies() - before, errors=errs,
                                note="file size 20MB/10min voice simulated by attribute only; no real download")
        return r

    async def test_all(self):
        res = {}
        for name in ["ab01", "ab02", "ab03", "ab04", "ab05", "ab06", "ab07", "ab08", "ab09", "ab10", "ab11",
                     "ab12", "ab13", "ab14", "ab15", "ab16", "ab17"]:
            only = os.environ.get("SECM_ONLY")
            if only and name.upper() not in only.split(","):
                continue
            t0 = time.time()
            try:
                res[name.upper()] = await getattr(self, "sc_" + name)()
            except Exception as e:
                import traceback
                res[name.upper()] = {"error": repr(e)[:300], "tb": traceback.format_exc()[-600:]}
            res[name.upper()]["secs"] = round(time.time() - t0, 1)
            with open(OUT + "/ket_qua_20261110_abuse.json", "w", encoding="utf-8") as fh:
                json.dump(res, fh, ensure_ascii=False, indent=1)
