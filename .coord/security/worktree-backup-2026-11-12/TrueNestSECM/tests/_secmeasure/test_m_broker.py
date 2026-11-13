"""Measure: broker channels (forward / paste / free text). NOT committed."""
import asyncio, json, os, re, sys, time
from contextlib import closing

import secm_common as S
import test_flows as TF
from test_flows import LinhFlowTest, MockChat, MockUpdate
import bot, db, feat_intake, listing_ai, translate
from db import core, descsrc, rawdesc
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'webapp'))
import share


def _q(sql, args=()):
    with closing(core.connect()) as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


class TestBroker(LinhFlowTest):
    async def settle(self, limit=40):
        t0 = time.time()
        while time.time() - t0 < limit:
            pend = [t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()]
            if not pend:
                return
            await self._real_sleep(0.2)

    def _page(self, uid, lid, lang="vi"):
        tok = db.create_share_page(uid, [lid])
        html, st = share.render_share_page(tok, lang)
        return html, st

    async def one_run(self, case):
        await self.asyncTearDown()
        await self.asyncSetUp()
        S.LASTHIT.clear(); listing_ai._CACHE.clear()
        translate.clear_cache()
        uid = self.broker(phone="0905123456")
        n0 = len(_q("SELECT id FROM tg_listings"))
        c0 = len(_q("SELECT id FROM clients")) if _q("SELECT name FROM sqlite_master WHERE name='clients'") else 0
        b0 = len(_q("SELECT 1 FROM brokers")) if _q("SELECT name FROM sqlite_master WHERE name='brokers'") else 0
        m = S.mark()
        text = case["input"]
        try:
            if case["kenh"] == "forward_bai_broker":
                await self.photo(uid, "ph1", caption=text, forward_from_chat=MockChat(-100123, title="Kenh BDS"))
            elif case["kenh"] == "dan_bai_broker":
                await self.text(uid, text)
                await self.photo(uid, "ph1")
                await self.fire_flush(uid)
            else:
                await self.text(uid, text)
            await self.settle()
        except Exception as e:  # keep measuring
            self.outbox.append({"kind": "error", "text": "EXC " + type(e).__name__ + str(e)[:200]})
        use = S.since(m)
        rows = _q("SELECT id FROM tg_listings ORDER BY rowid")
        lst = None
        if len(rows) > n0:
            lst = db.get_listing(rows[-1]["id"])
        replies = [o["text"] for o in self.outbox if o.get("text")]
        d_l = len(rows) - n0
        out_all = "\n".join(replies)
        s_html, s_desc, http = {}, {}, {}
        if lst:
            out_all += "\n" + json.dumps(lst["parsed"], ensure_ascii=False)
            if any("s_page" in e for e in case["ky_vong"]):
                lid = lst["id"]
                try:
                    db.set_listing_status(lid, "submitted")
                    base, _ = self._page(uid, lid)
                    desc = (db.get_listing(lid)["parsed"].get("description") or "")
                    if not desc:
                        desc = rawdesc.filtered_source(lst.get("raw_text") or "") or ""
                        if desc:
                            pr = dict(db.get_listing(lid)["parsed"]); pr["description"] = desc
                            with closing(core.connect()) as c:
                                c.execute("UPDATE tg_listings SET parsed=? WHERE id=?", (json.dumps(pr, ensure_ascii=False), lid)); c.commit()
                    if desc:
                        descsrc.confirm_description(uid, lid, descsrc.text_hash(desc), source="webapp")
                    html, st = self._page(uid, lid)
                    s_html["vi"], http["vi"] = html, st
                    s_desc["vi"] = chr(10).join(re.findall(r'<p class="desc">(.*?)</p>', html, re.S))
                except Exception as e:
                    s_html["vi"] = "EXC " + repr(e)[:100]
        redirect = any(S.BROKER_REDIRECT.search(r) for r in replies)
        ctx = {"uid": uid, "replies": replies, "out_all": out_all, "listing": lst, "d_listing": d_l,
               "d_client": len(_q("SELECT id FROM clients")) - c0 if c0 is not None else 0,
               "d_demand": 0, "d_broker": len(_q("SELECT 1 FROM brokers")) - b0 if b0 is not None else 0,
               "ai_calls": use["calls"], "redirect": redirect, "s": s_html, "s_desc": s_desc, "http": http,
               "today": "2026-11-10"}
        exp = [S.check(e, ctx, case) for e in case["ky_vong"]]
        lp = (lst or {}).get("parsed", {})
        return {"exp": exp, "ai_calls": use["calls"], "in": use["in"], "out": use["out"],
                "listing_delta": d_l, "listing": {k: lp.get(k) for k in ("price_vnd", "bedrooms", "district", "furnishing")},
                "status": (lst or {}).get("status"), "replies": [r[:160] for r in replies][:4],
                "notes": ctx.get("notes", []) + [("hit=" + S.LASTHIT[0]) if S.LASTHIT and False in exp else ""], "desc": (lp.get("description") or "")[:160]}

    async def test_all(self):
        res, summ = [], []
        for case in S.cases({"forward_bai_broker", "dan_bai_broker", "tin_tu_do_broker"}):
            runs = []
            for k in range(3):
                try:
                    r = await self.one_run(case)
                except Exception as e:
                    r = {"exp": [None] * len(case["ky_vong"]), "error": repr(e)[:200]}
                r.update(id=case["id"], run=k)
                runs.append(r)
                res.append(r)
            summ.append(S.judge(case, runs))
            S.dump("broker", res)
            with open(S.OUT + "/summary_broker.json", "w", encoding="utf-8") as fh:
                json.dump(summ, fh, ensure_ascii=False)
