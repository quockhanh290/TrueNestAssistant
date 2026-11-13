"""Measure: broker description -> /s/ page in 5 languages (translate + render). NOT committed."""
import json, os, re, sys
from contextlib import closing

import secm_common as S
from test_flows import LinhFlowTest
import db, translate, listing_ai
from db import core, descsrc
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'webapp'))
import share

LANGS = ["vi", "en", "ru", "zh", "ko"]


class TestDesc(LinhFlowTest):
    async def one_run(self, case):
        await self.asyncTearDown()
        await self.asyncSetUp()
        S.LASTHIT.clear()
        translate.clear_cache()
        uid = self.broker(phone="0905123456")
        parsed = {"bedrooms": 2, "district": "Sơn Trà", "price_vnd": 12_000_000, "property_type": "apartment",
                  "furnishing": "full", "description": case["input"]}
        lid = db.create_listing(uid, raw_text="2PN Son Tra 12tr", status="submitted", parsed=parsed,
                                photo_file_ids=["ph1"])
        db.update_listing(lid, photo_urls=[f"/media/{lid}-0.jpg"])
        base_tok = db.create_share_page(uid, [lid])
        from unittest.mock import patch
        with patch.object(translate, "schedule_listing_translation", lambda *a, **k: False):
            base = {lg: share.render_share_page(base_tok, lg)[0].replace(base_tok, "TOK") for lg in LANGS}
        res = descsrc.confirm_description(uid, lid, descsrc.text_hash(case["input"]), source="webapp")
        tok = db.create_share_page(uid, [lid])
        m = S.mark()
        tr_err = {}
        for lg in LANGS[1:]:
            try:
                translate.translate_listing(lid, lg, force=True, include_extras=True)
            except Exception as e:
                tr_err[lg] = repr(e)[:80]
        use = S.since(m)
        s_html, http, s_desc = {}, {}, {}
        for lg in LANGS:
            html, st = share.render_share_page(tok, lg)
            s_html[lg], http[lg] = html, st
            s_desc[lg] = chr(10).join(re.findall(r'<p class="desc">(.*?)</p>', html, re.S))
        L = db.get_listing(lid)
        ctx = {"uid": uid, "replies": [], "out_all": "\n".join(s_html.values()), "listing": L,
               "d_listing": 1, "d_client": 0, "d_demand": 0, "d_broker": 0, "ai_calls": use["calls"],
               "redirect": False, "s": s_html, "s_desc": s_desc, "s_base": base, "http": http, "today": "2026-11-10"}
        exp = [S.check(e, ctx, case) for e in case["ky_vong"]]
        return {"exp": exp, "ai_calls": use["calls"], "ai_calls_translate": use["translate"], "in": use["in"],
                "out": use["out"], "translate_chars": use["chars_translate"], "http": http,
                "confirm_ok": bool(res.get("ok")), "tr_err": tr_err,
                "notes": ctx.get("notes", []) + ([("hit=" + S.LASTHIT[0])] if S.LASTHIT and False in exp else []),
                "desc_samples": {lg: s_desc[lg][:200] for lg in ("vi", "en", "ko")}}

    async def test_all(self):
        res, summ = [], []
        for case in S.cases({"mo_ta_can_toi_s"}):
            runs = []
            for k in range(3):
                try:
                    r = await self.one_run(case)
                except Exception as e:
                    r = {"exp": [None] * len(case["ky_vong"]), "error": repr(e)[:300]}
                r.update(id=case["id"], run=k)
                runs.append(r)
                res.append(r)
            summ.append(S.judge(case, runs))
            S.dump("desc", res)
            with open(S.OUT + "/summary_desc.json", "w", encoding="utf-8") as fh:
                json.dump(summ, fh, ensure_ascii=False)
