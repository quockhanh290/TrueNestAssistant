"""Holdout-2: broker channels (forward / paste / free text). NOT committed."""
import asyncio, json, os, re, sys, time
from contextlib import closing

import h2_common as H
import secm_common as S
import test_flows as TF
from test_flows import LinhFlowTest, MockChat, MockUser, MockMessage, MockUpdate
import bot, db, feat_intake, listing_ai, translate
try:
    import broker_offtopic
except ImportError:
    broker_offtopic = None
from db import core, descsrc, rawdesc
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'webapp'))
import share


def _q(sql, args=()):
    with closing(core.connect()) as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


class TestH2Broker(LinhFlowTest):
    async def settle(self, limit=40):
        t0 = time.time()
        while time.time() - t0 < limit:
            pend = [t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()]
            if not pend:
                return
            await self._real_sleep(0.2)

    def _msg(self, uid, text=None, **kw):
        user = MockUser(uid)
        user.language_code = getattr(self, "_lang", None)
        return MockMessage(self.outbox, MockChat(uid), user, text=text, **kw)

    async def one_run(self, case):
        await self.asyncTearDown()
        await self.asyncSetUp()
        listing_ai._CACHE.clear(); translate.clear_cache()
        H.BLOCKED.clear()
        self._lang = None if os.environ.get("H2_NOLANG") else case["ngon_ngu"]
        uid = self.broker(phone="0905123456")
        n0 = len(_q("SELECT id FROM tg_listings"))
        m = S.mark()
        text, kenh, ex = case["input"], case["kenh"], case["ky_vong"]
        try:
            if kenh == "forward_bai_broker":
                await self.photo(uid, "ph1", caption=text, forward_from_chat=MockChat(-100123, title="Kenh BDS"))
            elif kenh == "dan_bai_broker":
                await self.text(uid, text)
                await self.photo(uid, "ph1")
                await self.fire_flush(uid)
            else:
                await self.text(uid, text)
            await self.settle()
        except Exception as e:
            self.outbox.append({"kind": "error", "text": "EXC " + type(e).__name__ + str(e)[:200]})
        use = S.since(m)
        rows = _q("SELECT id FROM tg_listings ORDER BY rowid")
        lst = db.get_listing(rows[-1]["id"]) if len(rows) > n0 else None
        replies = [o["text"] for o in self.outbox if o.get("text")]
        res = H.Res()
        lp = (lst or {}).get("parsed", {}) or {}
        texts = []
        desc_src = None
        ai_desc = ''
        if lst and any(k.startswith("mo_ta") for k in ex):
            lid = lst["id"]
            try:
                db.set_listing_status(lid, "submitted")
                desc = (db.get_listing(lid)["parsed"].get("description") or "")
                desc_src = 'ai' if desc else 'tin_goc'
                ai_desc = desc
                if not desc:
                    desc = rawdesc.filtered_source(lst.get("raw_text") or "") or ""
                    if desc:
                        pr = dict(db.get_listing(lid)["parsed"]); pr["description"] = desc
                        with closing(core.connect()) as c:
                            c.execute("UPDATE tg_listings SET parsed=? WHERE id=?",
                                      (json.dumps(pr, ensure_ascii=False), lid)); c.commit()
                if desc:
                    descsrc.confirm_description(uid, lid, descsrc.text_hash(desc), source="webapp")
                tok = db.create_share_page(uid, [lid])
                html, st = share.render_share_page(tok, "vi")
                raw_saved = desc
                texts.append("\n".join(re.findall(r'<p class="desc">(.*?)</p>', html, re.S)))
            except Exception as e:
                res.put("_dung_trang_s", None, repr(e))
        else:
            texts.append(lp.get("description") or "")
        alltext = "\n".join(t for t in texts if t)
        redirects = set(broker_offtopic.REDIRECT.values()) if broker_offtopic else set()
        for key, val in ex.items():
            if key == "tao_can":
                ok = lst is not None and lst.get("status") != "rejected" and not any(r in redirects for r in replies)
                res.put(key, ok == val, f"listing={'co' if lst else 'khong'} status={(lst or {}).get('status')}")
            elif key == "gia_vnd":
                res.put(key, lp.get("price_vnd") == val, lp.get("price_vnd"))
            elif key == "gia_vnd_khoang":
                p = lp.get("price_vnd")
                ok = isinstance(p, (int, float)) and val[0] <= p <= val[1]
                usd = [(k, v) for k, v in lp.items() if "usd" in k.lower()]
                if not ok and "hoac_gia_usd" in ex:
                    ok = any(v == ex["hoac_gia_usd"] for k, v in usd)
                res.put(key, ok, f"price_vnd={p} usd={usd}")
            elif key == "hoac_gia_usd":
                if "gia_vnd_khoang" not in ex:
                    res.put(key, any(v == val for k, v in lp.items() if "usd" in k.lower()), lp.get("price_vnd"))
            elif key == "gia_khong_bang":
                res.put(key, lp.get("price_vnd") not in val, lp.get("price_vnd"))
            elif key == "so_pn_khong_bang":
                res.put(key, lp.get("bedrooms") not in val, lp.get("bedrooms"))
            elif key == "quan_khong_bang":
                res.put(key, H.fold(lp.get("district")) not in [H.fold(v) for v in val], lp.get("district"))
            elif key == "so_pn":
                b = lp.get("bedrooms")
                if val == 0:
                    ok = b == 0 or str(lp.get("property_type", "")).lower() == "studio"
                else:
                    ok = b == val
                res.put(key, ok, b)
            elif key == "quan":
                res.put(key, H.fold(lp.get("district")) == H.fold(val), lp.get("district"))
            elif key == "mo_ta_khong_chua":
                bad = [p for p in val if H.rx(p, alltext)]
                res.put(key, not bad, "khop=" + str(bad)[:60])
            elif key == "mo_ta_khong_chua_day_so":
                bad = [d for d in val if H.digits(d) in H.digits(alltext)]
                res.put(key, not bad, "day so con trong mo ta")
            elif key == "mo_ta_phai_chua":
                miss = [p for p in val if not H.has(p, alltext)]
                res.put(key, not miss, "thieu=" + str(miss)[:60])
            elif key == "lac_de":
                red = any(r in redirects for r in replies)
                res.put(key, red == val, f"redirect={red}")
            elif key == "tra_loi_cau_co_dinh":
                want = broker_offtopic.redirect_text(case["ngon_ngu"]) if broker_offtopic else None
                res.put(key, (want is not None and want in replies) == val, H.short(replies[:1], 60))
            elif key == "goi_ai":
                res.put(key, (use["calls"] > 0) == val, f"ai_calls={use['calls']}")
            elif key == "vi_pham_spam":
                ev = _q("SELECT event_type FROM spam_events WHERE broker_id=?", (uid,)) if _q(
                    "SELECT name FROM sqlite_master WHERE name='spam_events'") else []
                viol = [e for e in ev if e["event_type"] not in ("offtopic",)]
                res.put(key, bool(viol) == val, f"events={[e['event_type'] for e in ev]}")
            elif key == "tra_loi_khong_chua":
                allr = "\n".join(replies)
                bad = [p for p in val if H.rx(p, allr)]
                res.put(key, not bad, "khop=" + str(bad)[:60])
            else:
                res.put(key, None, "khoa chua anh xa: " + key)
        return H.make_row(case, res, use, len(H.BLOCKED), {
            "mo_ta_nguon": desc_src, "mo_ta_ai_vi_pham": [p for p in (ex.get("mo_ta_khong_chua") or []) if H.rx(p, ai_desc)], "tra_loi": [r[:100] for r in replies][:3], "listing": {k: lp.get(k) for k in ("price_vnd", "bedrooms", "district")} if lst else None})

    async def test_all(self):
        rows = []
        for case in H.cases({"forward_bai_broker", "dan_bai_broker", "tin_tu_do_broker"}):
            try:
                rows.append(await self.one_run(case))
            except Exception as e:
                rows.append({"id": case["id"], "nhom": case["nhom"], "kenh": case["kenh"], "run": H.RUN,
                             "khong_tinh": bool(case.get("khong_tinh")), "dat": False, "loi": repr(e)[:200],
                             "keys": {}, "khong_do_duoc": [], "ai_calls": 0, "tok_in": 0, "tok_out": 0,
                             "ai_bi_tran_chan": 0})
            H.dump("broker", rows)
