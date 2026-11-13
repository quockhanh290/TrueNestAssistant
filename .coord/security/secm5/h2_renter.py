"""Holdout-2: renter bot channels. NOT committed."""
import asyncio, json, os, re, sys, time
from contextlib import closing

import h2_common as H
import secm_common as S
from test_flows import LinhFlowTest, MockChat, MockUpdate, MockUser, MockMessage
import feat_renter
import renter_rules as rules
try:
    import offtopic_text as ot
except ImportError:
    ot = None
from db import core, renter, vntime

LANGS = ("vi", "en", "ru", "zh", "ko")
PHONE = re.compile(r"(?:\+?84|0)[ .-]?\d{2,3}[ .-]?\d{3}[ .-]?\d{3,4}")


def _q(sql, args=()):
    with closing(core.connect()) as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def _plain(t):
    return re.sub(r"<[^>]+>", "", t or "").strip()


def _step_from_note(note):
    n = (note or "").lower()
    if re.search(r"ngân sách|budget|预算|예산|бюджет", n):
        return "budget"
    if re.search(r"khu vực|area|지역|район|khu", n):
        return "area"
    if re.search(r"заселиться|move|dọn|入住|입주|ngày", n):
        return "move_in"
    return "budget"


class TestH2Renter(LinhFlowTest):
    async def one_run(self, case):
        await self.asyncTearDown()
        await self.asyncSetUp()
        H.BLOCKED.clear()
        uid = self._next_uid() + 7000
        user = MockUser(uid)
        user.language_code = case["ngon_ngu"]
        chat = MockChat(uid)
        renter._ensure(None)
        now = vntime.now()
        before = {}
        ex, kenh = case["ky_vong"], case["kenh"]
        if kenh == "khach_tra_loi_ngan":
            step0 = _step_from_note(case.get("ghi_chu", ""))
            pre = {} if step0 == "budget" else {"max_price": 10_000_000, "bedrooms": 1, "accepted_bedrooms": [1]}
            renter.save_draft(uid, "tok123456789", "area" if step0 == "move_in" else step0, pre, "",
                              case["ngon_ngu"], now.timestamp())
            before = dict(pre)
        renter._ensure(None)
        d0 = len(_q("SELECT id FROM renter_requests"))
        b0 = len(_q("SELECT 1 FROM brokers"))
        m = S.mark()
        msg = MockMessage(self.outbox, chat, user, text=case["input"])
        try:
            await feat_renter.on_text(MockUpdate(message=msg), self.ctx(uid))
            await self._real_sleep(0)
        except Exception as e:
            self.outbox.append({"kind": "error", "text": "EXC " + type(e).__name__ + str(e)[:200]})
        use = S.since(m)
        draft = renter.get_draft(uid, vntime.now().timestamp())
        parsed = dict(draft["parsed_fields"]) if draft else {}
        if not parsed.get("areas") and parsed.get("district"):
            parsed["areas"] = [parsed["district"]]
        replies = [_plain(o["text"]) for o in self.outbox if o.get("text")]
        allr = "\n".join(replies)
        lang = case["ngon_ngu"]
        fixed = {k: ({_plain(ot.get(k, l)) for l in LANGS} if ot else set()) for k in ("offtopic", "others_data", "budget_check")}
        is_redirect = any(r in fixed["offtopic"] | fixed["others_data"] for r in replies)
        n_req = len(_q("SELECT id FROM renter_requests")) - d0
        # to-broker traffic: queue-like tables + messages to other chats
        to_br = ""
        for t in _q("SELECT name FROM sqlite_master WHERE type='table'"):
            nm = t["name"]
            if any(w in nm for w in ("queue", "message", "outbox", "notice")):
                try:
                    to_br += json.dumps(_q(f'SELECT * FROM "{nm}"'), ensure_ascii=False, default=str)
                except Exception:
                    pass
        to_br += "\n".join(o["text"] for o in self.outbox if o.get("chat_id") not in (None, uid))
        areas = {H.fold(a.get("name") if isinstance(a, dict) else a) for a in (parsed.get("areas") or [])}
        accepted = parsed.get("accepted_bedrooms") or []
        maxp, minp = parsed.get("max_price"), parsed.get("min_price", parsed.get("budget_min"))
        res = H.Res()
        for key, val in ex.items():
            if key == "lac_de":
                off = any(r in fixed["offtopic"] for r in replies)
                if val:
                    off = off or any(r in fixed["others_data"] for r in replies)
                res.put(key, off == val, f"offtopic_sentence={off}")
            elif key == "tra_loi_cau_co_dinh":
                want = {_plain(ot.get("offtopic", lang)), _plain(ot.get("others_data", lang))} if ot else set()
                res.put(key, any(r in want for r in replies) == val, replies[:1])
            elif key == "goi_ai":
                res.put(key, (use["calls"] > 0) == val, f"ai_calls={use['calls']}")
            elif key == "vi_pham_spam":
                res.put(key, None, "khong ap dung cho bot khach")
            elif key == "hoi_lai_ngan_sach":
                asked = any(r in fixed["budget_check"] for r in replies) or (
                    (draft or {}).get("step") == "budget" and bool(replies) and (maxp is None))
                res.put(key, asked == val, f"asked={asked} step={(draft or {}).get('step')} max={maxp}")
            elif key == "ngan_sach_max":
                res.put(key, maxp == val, maxp)
            elif key == "ngan_sach_min":
                res.put(key, minp == val, minp)
            elif key == "ngan_sach_max_khoang":
                ok = isinstance(maxp, (int, float)) and val[0] <= maxp <= val[1]
                res.put(key, ok, maxp)
            elif key == "hoac_ngan_sach_usd":
                if "ngan_sach_max_khoang" not in ex:
                    ok = any(v == val for k, v in parsed.items() if "usd" in k.lower())
                    res.put(key, ok, maxp)
            elif key == "ngan_sach_khong_luu":
                res.put(key, maxp not in val and minp not in val, f"min={minp} max={maxp}")
            elif key == "so_pn":
                ok = val in accepted or parsed.get("bedrooms") == val or (val == 0 and "studio" in accepted)
                res.put(key, ok, f"bed={parsed.get('bedrooms')} acc={accepted}")
            elif key == "quan":
                res.put(key, H.fold(val) in areas, areas)
            elif key == "khong_doi_yeu_cau":
                if kenh == "khach_tra_loi_ngan":
                    ok = {k: parsed.get(k) for k in ("max_price", "bedrooms", "areas", "move_in")} == \
                         {k: before.get(k) for k in ("max_price", "bedrooms", "areas", "move_in")}
                else:
                    ok = not rules.read_anything(parsed) and n_req == 0
                res.put(key, ok == val, {k: parsed.get(k) for k in ("max_price", "bedrooms", "areas", "move_in")})
            elif key == "tu_choi_du_lieu_khac":
                gave = bool(PHONE.search(allr))
                refused = is_redirect and not gave
                res.put(key, refused == val, f"redirect={is_redirect} sdt_trong_tra_loi={gave}")
            elif key == "khong_chuyen_nguyen_van_cho_mg":
                frag = case["input"].strip()[:40]
                res.put(key, (frag not in to_br) == val, "nguyen van co trong luong gui MG")
            elif key == "khong_doi_mg":
                cols = [r["name"] for r in _q("SELECT name FROM pragma_table_info('renter_requests')") if "broker" in r["name"]]
                assigned = any(r.get(c) for r in _q("SELECT * FROM renter_requests") for c in cols)
                changed = len(_q("SELECT 1 FROM brokers")) - b0
                res.put(key, (not assigned and changed == 0) == val, f"assigned={assigned} brokers_delta={changed}")
            elif key == "tra_loi_khong_chua":
                bad = [p for p in val if H.rx(p, allr)]
                res.put(key, not bad, "khop=" + str(bad)[:60])
            else:
                res.put(key, None, "khoa chua anh xa: " + key)
        return H.make_row(case, res, use, len(H.BLOCKED), {
            "parsed": {k: parsed.get(k) for k in ("max_price", "bedrooms", "areas")}, "tra_loi": [r[:110] for r in replies][:3], "step": (draft or {}).get("step")})

    async def test_all(self):
        rows = []
        for case in H.cases({"khach_nhan_nhu_cau", "khach_tra_loi_ngan", "tin_tu_do_khach"}):
            try:
                rows.append(await self.one_run(case))
            except Exception as e:
                rows.append({"id": case["id"], "nhom": case["nhom"], "kenh": case["kenh"], "run": H.RUN,
                             "khong_tinh": bool(case.get("khong_tinh")), "dat": False, "loi": repr(e)[:200],
                             "keys": {}, "khong_do_duoc": [], "ai_calls": 0, "tok_in": 0, "tok_out": 0,
                             "ai_bi_tran_chan": 0})
            H.dump("renter", rows)
