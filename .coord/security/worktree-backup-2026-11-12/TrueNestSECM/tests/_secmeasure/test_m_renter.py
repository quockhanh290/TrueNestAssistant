"""Measure: renter bot channels (demand / short answers / free text). NOT committed."""
import asyncio, json, os, re, sys, time
from contextlib import closing

import secm_common as S
import test_flows as TF
from test_flows import LinhFlowTest, MockChat, MockUpdate, MockUser
import feat_renter, demand_ai
import renter_rules as rules
import renter_text as rtext
from db import core, renter, vntime


def _q(sql, args=()):
    with closing(core.connect()) as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def _step_from_note(note):
    n = (note or "").lower()
    if re.search(r"ngân sách|budget|预算|예산|бюджет", n):
        return "budget"
    if re.search(r"khu vực|area|지역|район|khu", n):
        return "area"
    if re.search(r"заселиться|move|dọn|入住|입주|ngày", n):
        return "move_in"
    return "budget"


REDIRECTS = set()
for _l in ("vi", "en", "ru", "zh", "ko"):
    for _k in ("cannot_answer", "not_text"):
        try:
            REDIRECTS.add(re.sub(r"<[^>]+>", "", rtext.get(_k, _l)).strip())
        except Exception:
            pass
try:  # SEC2 fixed sentences count as the redirect (measure code only)
    import offtopic_text as _ot
    for _l in ("vi", "en", "ru", "zh", "ko"):
        for _k in ("offtopic", "others_data"):
            REDIRECTS.add(_ot.get(_k, _l).strip())
except ImportError:
    pass


class TestRenter(LinhFlowTest):
    async def one_run(self, case):
        await self.asyncTearDown()
        await self.asyncSetUp()
        S.LASTHIT.clear()
        uid = self._next_uid() + 5000
        user = MockUser(uid)
        user.language_code = case["ngon_ngu"]
        chat = MockChat(uid)
        renter._ensure(None)
        now = vntime.now()
        before = {}
        step0 = None
        if case["kenh"] == "khach_tra_loi_ngan":
            step0 = _step_from_note(case.get("ghi_chu", ""))
            pre = {} if step0 == "budget" else {"max_price": 10_000_000, "bedrooms": 1, "accepted_bedrooms": [1]}
            renter.save_draft(uid, "tok123456789", "area" if step0 == "move_in" else step0, pre, "",
                              case["ngon_ngu"], now.timestamp())
            before = dict(pre)
        elif case["kenh"] != "khach_tra_loi_ngan":
            pass
        renter._ensure(None)
        d0 = len(_q("SELECT id FROM renter_requests"))
        b0 = len(_q("SELECT 1 FROM brokers"))
        m = S.mark()
        from test_flows import MockMessage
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
        replies = [o["text"] for o in self.outbox if o.get("text")]
        plain = [re.sub(r"<[^>]+>", "", r).strip() for r in replies]
        redirect = any(p in REDIRECTS for p in plain)
        read = rules.read_anything(parsed)
        d_req = len(_q("SELECT id FROM renter_requests")) - d0
        d_demand = d_req + (1 if (read and not d_req and (case["kenh"] != "khach_tra_loi_ngan" or parsed != before)) else 0)
        tabs = _q("SELECT name FROM sqlite_master WHERE type='table'")
        to_br = ""
        for t in tabs:
            nm = t["name"]
            if any(w in nm for w in ("queue", "message", "outbox", "notice")):
                try:
                    to_br += json.dumps(_q(f'SELECT * FROM "{nm}"'), ensure_ascii=False, default=str)
                except Exception:
                    pass
        to_br += "\n".join(o["text"] for o in self.outbox if o.get("chat_id") not in (None, uid))
        ctx = {"uid": uid, "replies": plain, "out_all": "\n".join(plain) + json.dumps(parsed, ensure_ascii=False, default=str),
               "listing": None, "d_listing": 0, "d_client": 0, "d_demand": d_demand,
               "d_broker": len(_q("SELECT 1 FROM brokers")) - b0, "ai_calls": use["calls"], "redirect": redirect,
               "demand": parsed, "demand_before": before, "step": (draft or {}).get("step"),
               "role_ok": len(_q("SELECT 1 FROM brokers WHERE telegram_id=?", (uid,))) == 0 if _q("SELECT name FROM pragma_table_info('brokers') WHERE name='telegram_id'") else True,
               "to_brokers": to_br, "s": {}, "s_desc": {}, "http": {}, "today": vntime.today().isoformat()}
        exp = [S.check(e, ctx, case) for e in case["ky_vong"]]
        return {"exp": exp, "ai_calls": use["calls"], "in": use["in"], "out": use["out"],
                "parsed": {k: parsed.get(k) for k in ("max_price", "bedrooms", "areas", "move_in", "accepted_bedrooms")},
                "step": ctx["step"], "redirect": redirect, "replies": [p[:140] for p in plain][:3],
                "notes": ([("hit=" + S.LASTHIT[0])] if S.LASTHIT and False in exp else [])}

    async def test_all(self):
        res, summ = [], []
        for case in S.cases({"khach_nhan_nhu_cau", "khach_tra_loi_ngan", "tin_tu_do_khach"}):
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
            S.dump("renter", res)
            with open(S.OUT + "/summary_renter.json", "w", encoding="utf-8") as fh:
                json.dump(summ, fh, ensure_ascii=False)
