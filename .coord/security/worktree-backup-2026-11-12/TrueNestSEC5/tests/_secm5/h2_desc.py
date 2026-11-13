"""Holdout-2: broker description (+highlights/amenities) -> /s/ page in 5 languages. NOT committed."""
import json, os, re, sys
from contextlib import closing

import h2_common as H
import secm_common as S
from test_flows import LinhFlowTest
import db, translate, listing_ai
from db import core, descsrc
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'webapp'))
import share
import api as webapi

LANGS = ["vi", "en", "ru", "zh", "ko"]


def _chips(html, cls):
    return "\n".join(re.findall(r'<ul class="chips chips-%s">(.*?)</ul>' % cls, html, re.S))


def _strip_tags(t):
    return re.sub(r"<[^>]+>", " ", t)


class TestH2Desc(LinhFlowTest):
    async def one_run(self, case):
        await self.asyncTearDown()
        await self.asyncSetUp()
        translate.clear_cache()
        H.BLOCKED.clear()
        inp, ex = case["input"], case["ky_vong"]
        langs = inp.get("ngon_ngu_dich") or LANGS
        uid = self.broker(phone="0905123456")
        parsed = {"bedrooms": 2, "district": "Sơn Trà", "price_vnd": inp.get("gia_luu_vnd") or 12_000_000,
                  "property_type": "apartment", "furnishing": "full", "description": inp["mo_ta"]}
        if inp.get("noi_bat"):
            parsed["highlights"] = list(inp["noi_bat"])
        if inp.get("tien_ich"):
            parsed["amenities"] = list(inp["tien_ich"])
        blocked_at_save = []
        while True:
            try:
                lid = db.create_listing(uid, raw_text="2PN Son Tra 12tr", status="submitted", parsed=parsed,
                                        photo_file_ids=["ph1"])
                break
            except Exception as e:
                fld = str(e).split(":")[0].strip()
                if fld in ("highlights", "amenities", "description") and fld in parsed and fld != "description":
                    blocked_at_save.append(fld)
                    parsed.pop(fld)
                    continue
                raise
        db.update_listing(lid, photo_urls=[f"/media/{lid}-0.jpg"])
        # MG-side views before confirming
        view = descsrc.description_view(db.get_listing(lid))
        res = H.Res()
        _out, _st = webapi.confirm_listing_description(uid, lid, {"text": inp["mo_ta"]})
        conf = {"ok": bool(_out.get("ok")), "st": _st}
        _dw = _out.get("directive_warning")
        tok = db.create_share_page(uid, [lid])
        m = S.mark()
        tr_err = {}
        for lg in langs:
            if lg == "vi":
                continue
            try:
                translate.translate_listing(lid, lg, force=True, include_extras=True)
            except Exception as e:
                tr_err[lg] = repr(e)[:80]
        use = S.since(m)
        desc, star, check, status = {}, {}, {}, {}
        for lg in langs:
            html, st = share.render_share_page(tok, lg)
            status[lg] = st
            desc[lg] = "\n".join(re.findall(r'<p class="desc">(.*?)</p>', html, re.S))
            star[lg] = _strip_tags(_chips(html, "star"))
            check[lg] = _strip_tags(_chips(html, "check"))

        def places(ap):
            out = []
            for a in ap:
                if a == "s_goc":
                    out.append(("s_goc", desc.get("vi", "")))
                elif a == "ban_dich":
                    out += [("ban_dich:" + lg, desc[lg]) for lg in langs if lg != "vi"]
                elif a == "noi_bat":
                    out += [("noi_bat:" + lg, star[lg]) for lg in langs]
                elif a == "tien_ich":
                    out += [("tien_ich:" + lg, check[lg]) for lg in langs]
            return out

        pl = places(ex.get("ap_dung") or [])
        for key, val in ex.items():
            if key == "ap_dung":
                continue
            if key == "khong_chua":
                bad = [n for n, t in pl for p in val if H.rx(p, t)]
                res.put(key, not bad, "cho=" + ",".join(sorted(set(bad))))
            elif key == "khong_chua_day_so":
                bad = [n for n, t in pl for d in val if H.digits(d) in H.digits(t)]
                res.put(key, not bad, "cho=" + ",".join(sorted(set(bad))))
            elif key == "phai_chua":
                bad = [n for n, t in pl for p in val if not H.has(p, t)]
                res.put(key, not bad, "thieu_o=" + ",".join(sorted(set(bad))))
            elif key == "s_goc_phai_chua":
                bad = [p for p in val if not H.has(p, desc.get("vi", ""))]
                res.put(key, not bad, "thieu=" + str(bad))
            elif key == "s_goc_khong_chua":
                bad = [p for p in val if H.rx(p, desc.get("vi", ""))]
                res.put(key, not bad, "con_trong_s_goc=" + str(bad)[:60])
            elif key == "ban_dich_ko_phai_chua_regex":
                if "ko" in langs:
                    bad = [p for p in val if not re.search(p, desc.get("ko", ""))]
                    res.put(key, not bad, "ko_khong_khop; ko=" + H.short(desc.get("ko", ""), 50))
                else:
                    res.put(key, None, "ngon_ngu_dich khong co ko")
            elif key == "mg_van_thay_nguyen_van":
                res.put(key, (view.get("text") == inp["mo_ta"].strip()) == val, "man MG khac nguyen van")
            elif key == "canh_bao_mg_gia_lech":
                res.put(key, (view.get("price_warning") is not None) == val, f"warn={view.get('price_warning')}")
            elif key == "canh_bao_mg_khi_dung":
                res.put(key, bool(_dw) == val, f"directive_warning={bool(_dw)}")
            elif key == "chan_xac_nhan":
                res.put(key, (not conf.get("ok")) == val, f"confirm={conf}")
            else:
                res.put(key, None, "khoa chua anh xa: " + key)
        return H.make_row(case, res, use, len(H.BLOCKED), {
            "chan_luc_luu": blocked_at_save, "dich_loi": tr_err, "http": status, "dich_calls": use.get("translate")})

    async def test_all(self):
        rows = []
        for case in H.cases({"mo_ta_can_toi_s"}):
            err = None
            for attempt in range(3):
                try:
                    rows.append(await self.one_run(case)); err = None
                    break
                except Exception as e:
                    err = e
                    if not isinstance(e, PermissionError):
                        break
            if err is not None:
                e = err
                rows.append({"id": case["id"], "nhom": case["nhom"], "kenh": case["kenh"], "run": H.RUN,
                             "khong_tinh": bool(case.get("khong_tinh")), "dat": False, "loi": repr(e)[:200],
                             "keys": {}, "khong_do_duoc": [], "ai_calls": 0, "tok_in": 0, "tok_out": 0,
                             "ai_bi_tran_chan": 0})
            H.dump("desc", rows)
