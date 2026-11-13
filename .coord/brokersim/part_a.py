"""Phần A: mỗi tin một dòng. 30 bài corpus x 4 cách gửi + tin cố ý xấu."""
import json
import os
import sys
import time
import traceback

import common

SAVE = "✅ Đúng rồi, lưu tin"
ENOUGH = "✅ Đủ rồi, xử lý đi"
MODES = ("hand", "fwd2", "album", "photo_first")
MODE_VI = {"hand": "dán tay chữ+ảnh", "fwd2": "forward chữ rồi ảnh", "album": "forward album+chú thích",
           "photo_first": "ảnh trước chữ sau", "photo_only": "chỉ ảnh", "photo_caption": "ảnh có chú thích",
           "fwd_photo_caption": "forward ảnh có chú thích"}
GOLD_FIELDS = ("area_m2", "furnishing", "deposit_months", "min_lease_months")
PREFER = {"bedrooms": "2", "bathrooms": "1", "furnishing": "full", "available_from": "now",
          "min_lease_months": "6", "deposit_months": "1"}

BAD = [
    ("xe_may", "bài bán xe", None, ("hand", "fwd2")),
    ("rac", "chữ rác", "asdfgh qwerty zxcv 123 !!! ??? lorem ipsum", ("hand", "fwd2")),
    ("hai_can", "hai căn một tin", "TWO", ("hand", "album")),
    ("cau_thue", "tin cầu thuê", "Em cần thuê căn hộ 2 phòng ngủ khu Sơn Trà, ngân sách 12 triệu, vào ở từ 15/11. "
     "Anh chị nào có căn phù hợp inbox em, SĐT 0905123456", ("hand", "fwd2")),
    ("usd", "giá usd", "Cho thuê căn hộ 2PN Mỹ Khê, Sơn Trà, full nội thất, giá 500 usd/tháng. Liên hệ 0905123456", ("hand",)),
    ("6mlm", "giá 6mlm", "Cho thuê studio Hải Châu 6mlm/month, full nội thất, ban công. LH 0905123456", ("hand",)),
    ("6tr5", "giá 6tr5", "Cho thuê căn 1PN An Thượng, Ngũ Hành Sơn 6tr5/tháng, đủ đồ, gần biển. LH 0905123456", ("hand",)),
    ("6500k", "giá 6.500k", "Cho thuê căn 1PN Phước Mỹ, Sơn Trà giá 6.500k một tháng, cọc 1 tháng. LH 0905123456", ("hand",)),
    ("sao_tien", "giá $450", "For rent: 2BR apartment in My An, Ngu Hanh Son, $450 per month, fully furnished. Call 0905123456", ("hand",)),
    ("chi_anh", "chỉ ảnh", "", ("photo_only",)),
    ("anh_cap", "ảnh có chú thích", "Căn 2PN Mỹ Khê, Sơn Trà 9tr, full nội thất, LH 0905123456", ("photo_caption", "fwd_photo_caption")),
]


def parsed_of(row):
    p = row.get("parsed") or {}
    if isinstance(p, str):
        try:
            p = json.loads(p)
        except ValueError:
            p = {}
    return p


def first_questions(rig, mark):
    """Có hỏi tiếp không: còn trạng thái chờ trả lời, hoặc nút trả lời nhanh / mở form bổ sung."""
    aw = rig.bot.ctx(rig.uid).user_data.get("awaiting") or {}
    buttons = []
    for item in rig.bot.outbox[mark:]:
        for row in getattr(item.get("markup"), "inline_keyboard", None) or []:
            for b in row:
                buttons.append(b.callback_data or ("webapp:" + b.text))
    return aw, buttons


def feed(rig, mode, text, kind=None):
    """Đưa tin vào bot theo `mode`; trả về False nếu không bấm được Lưu."""
    from scripts.e2e.fake_telegram import origin_channel
    b, uid = rig.bot, rig.uid
    org = origin_channel("Kênh Cho Thuê Đà Nẵng", 7)
    if mode == "hand":
        b.text(uid, text)
        b.photo(uid, "hp-1")
        b.flush_buffers(uid)
    elif mode == "fwd2":
        b.fwd_text(uid, text, org)
        b.advance(0.3)
        b.fwd_photo(uid, "f2-1", origin=org)
        b.advance(0.5)
    elif mode == "album":
        rig.album(["al-1", "al-2"], text, mg="mg-sim")
        b.advance(0.5)
    elif mode == "photo_first":
        b.photo(uid, "pf-1")
        b.advance(2.0)
        b.text(uid, text)
        b.flush_buffers(uid)
    elif mode == "photo_only":
        b.photo(uid, "po-1")
        b.advance(1.0)
        b.flush_buffers(uid)
    elif mode == "photo_caption":
        b.photo(uid, "pc-1", caption=text)
        b.advance(1.0)
        b.flush_buffers(uid)
    elif mode == "fwd_photo_caption":
        b.fwd_photo(uid, "pc-2", caption=text, origin=org)
        b.advance(0.5)
    else:
        raise ValueError(mode)


def snapshot(rig, rows=None):
    rows = rig.ls() if rows is None else rows
    out = []
    for r in rows:
        p = parsed_of(r)
        out.append({"id": r.get("id"), "status": r.get("status"), "price": p.get("price_vnd"),
                    "bedrooms": p.get("bedrooms"), "district": p.get("district"), "area_m2": p.get("area_m2"),
                    "furnishing": p.get("furnishing"), "deposit_months": p.get("deposit_months"),
                    "min_lease_months": p.get("min_lease_months"), "property_type": p.get("property_type"),
                    "missing": r.get("missing_fields"), "photos": len(rig.photos(r))})
    return out


def answer_all(rig, web, codes):
    """Trả lời lần lượt mọi câu hỏi của bot (nút nhanh, chữ, form bổ sung). Trả về nhật ký."""
    log = []
    uid, b = rig.uid, rig.bot
    for _ in range(14):
        ctx = b.ctx(uid)
        aw = ctx.user_data.get("awaiting") or {}
        if not aw:
            break
        field = aw.get("field")
        lid = aw.get("listing_id")
        if field == "web_required_fields":
            row = next((r for r in rig.ls() if r.get("id") == lid), None)
            miss = json.loads(row["missing_fields"]) if row and isinstance(row.get("missing_fields"), str) else (row or {}).get("missing_fields") or []
            vals = {}
            for f in miss:
                if f == "bedrooms": vals[f] = 2
                elif f == "bathrooms": vals[f] = 1
                elif f == "furnishing": vals[f] = "full"
                elif f == "available_from": vals[f] = "2026-11-15"
                elif f == "min_lease_months": vals[f] = 6
                elif f == "deposit_months": vals[f] = 1
                elif f == "pet_policy": vals[f] = (codes.get(f) or ["allowed"])[0]
                elif f == "price_vnd": vals[f] = 8000000
                elif f == "district": vals[f] = "Hải Châu"
                elif f == "property_type": vals[f] = "apartment"
                elif codes.get(f): vals[f] = codes[f][0]
            st, body = web.call("PUT", f"/api/listing/{lid}", {"fields": vals}, uid)
            log.append(f"form web PUT {sorted(vals)} -> {st}" + ("" if st == 200 else " " + common.tidy(body, 120)))
            st2, body2 = web.call("PUT", f"/api/listing/{lid}/status", {"status": "submitted"}, uid)
            log.append(f"form web status=submitted -> {st2}" + ("" if st2 == 200 else " " + common.tidy(body2, 120)))
            ctx.user_data.pop("awaiting", None)
            break
        last = next((m for m in reversed(b.outbox) if getattr(m.get("markup"), "inline_keyboard", None)), None)
        def _fv(cd):
            # mã căn dạng tg:<hex> chứa ":", nên dùng đúng hàm tách của sản phẩm
            import feat_listings
            c = feat_listings.parse_edit_cb(cd, "editval")
            return c["field"], c["val"]
        btns = [x for row in (last["markup"].inline_keyboard if last else []) for x in row
                if (x.callback_data or "").startswith("editval:")]
        # như người thật: chỉ bấm nút của đúng trường bot đang hỏi; trường gõ chữ được thì gõ
        btns = [x for x in btns if _fv(x.callback_data)[0] == field]
        if btns:
            pick = None
            for x in btns:
                f, v = _fv(x.callback_data)
                if PREFER.get(f) == v:
                    pick = x
                    break
            pick = pick or btns[0]
            try:
                b.tap(uid, pick.callback_data)
                log.append("bấm " + pick.text)
            except Exception as exc:
                log.append("lỗi khi bấm " + pick.text + ": " + repr(exc)[:100])
                break
            continue
        text_ans = {"price_vnd": "8tr", "district": "Hải Châu", "primary_phone": "0905123456"}.get(field)
        if text_ans:
            b.text(uid, text_ans)
            log.append(f"gõ {text_ans} cho {field}")
            continue
        if field == "photos":
            b.photo(uid, "ans-photo")
            b.flush_buffers(uid)
            log.append("gửi thêm ảnh")
            continue
        log.append(f"không trả lời được câu hỏi trường {field!r}")
        break
    return log


def run_case(cid, post_text, mode, web, codes, gold_row=None, n_label=None, kind=None):
    sim = common.new_sim()
    from scripts.e2e.scenarios.q import Rig
    rig = Rig(sim, 770000 + (abs(hash(cid)) % 9000))
    rig.broker("free")
    rec = {"id": cid, "mode": mode, "mode_vi": MODE_VI[mode], "error": None}
    try:
        with rig.bot.session():
            rig.watch_loop()
            mark = len(rig.bot.outbox)
            feed(rig, mode, post_text, kind)
            msgs = [m.get("text", "") for m in rig.bot.outbox[mark:]]
            rec["first_reply"] = common.tidy(msgs[0] if msgs else "(im lặng)", 110)
            rec["replies_before_save"] = len(msgs)
            rec["rows_before_save"] = len(rig.ls())
            rec["drafts_kept"] = len(rig.drafts())
            can_save = any(SAVE in [x.text for row in getattr(m.get("markup"), "inline_keyboard", None) or [] for x in row]
                           for m in rig.bot.outbox[mark:])
            rec["summary_offered"] = can_save
            if can_save:
                rig.save()
            mark2 = len(rig.bot.outbox)
            rows = rig.ls()
            rec["n_listings"] = len(rows)
            rec["listings"] = snapshot(rig, rows)
            aw, btns = first_questions(rig, mark)
            rec["asked_followup"] = bool(aw) or any(x.startswith("editval:") or x.startswith("webapp:Mở form") for x in btns)
            rec["awaiting_field"] = aw.get("field")
            rec["after_save_reply"] = common.tidy(" / ".join(m.get("text", "") for m in rig.bot.outbox[mark2 - 3:mark2] if m.get("text")), 160)
            rec["strikes"] = rig.strikes()
            if rows:
                rec["answer_log"] = answer_all(rig, web, codes)
                rows2 = rig.ls()
                rec["after_answers"] = snapshot(rig, rows2)
                rec["live_after_answers"] = sum(1 for r in rows2 if r.get("status") == "submitted")
            if gold_row is not None and rows:
                rec["gold"] = compare_gold(rec["listings"][0], gold_row, len(rows))
    except Exception as exc:
        rec["error"] = repr(exc)[:200] + " @ " + traceback.format_exc().splitlines()[-3][:120]
    return rec


def same(g, p):
    if isinstance(g, (int, float)) and isinstance(p, (int, float)):
        return abs(g - p) <= max(1, abs(g) * 0.01)
    return str(g).lower() == str(p).lower()


def compare_gold(snap, gold, n_rows):
    out = {"multi_unit": bool(gold.get("multi_unit")), "n_listings": n_rows}
    for f in GOLD_FIELDS:
        g, v = gold.get(f), snap.get(f)
        v = None if v in ("", [], None) else v
        if g is None:
            out[f] = "thừa" if v is not None else "không có đáp án (cả hai trống)"
            out[f + "_vals"] = [g, v]
        elif v is None:
            out[f] = "trống"; out[f + "_vals"] = [g, v]
        elif same(g, v):
            out[f] = "đúng"; out[f + "_vals"] = [g, v]
        else:
            out[f] = "sai"; out[f + "_vals"] = [g, v]
    return out


def main(outpath, only=None, modes=MODES):
    corpus = common.load_corpus()
    gold = common.load_gold()
    by_n = {c["n"]: c for c in corpus}
    web = common.Web()
    import listing_codes
    codes = {k: list(listing_codes.codes(k)) for k in ("pet_policy", "property_type", "furnishing")}
    results = []
    t0 = time.time()
    for c in corpus:
        if only and c["n"] not in only:
            continue
        g = gold.get(c["nguon"])
        for mode in modes:
            rec = run_case(f"c{c['n']}", c["text"], mode, web, codes, g)
            rec.update({"group": "corpus", "n": c["n"], "nguon": c["nguon"], "label": f"#{c['n']}", "chars": len(c["text"]),
                        "lang": c.get("ngon_ngu"), "note": c.get("ghi_chu")})
            results.append(rec)
    for key, label, text, bad_modes in BAD:
        if only:
            break
        if key == "xe_may":
            text = by_n[9]["text"]
        elif text == "TWO":
            text = by_n[13]["text"] + "\n\n——————\n\n" + by_n[22]["text"]
        for mode in bad_modes:
            rec = run_case(f"b_{key}", text, mode, web, codes)
            rec.update({"group": "bad", "label": label, "chars": len(text), "key": key})
            results.append(rec)
    web.close()
    json.dump({"results": results, "seconds": round(time.time() - t0, 1), "codes": codes},
              open(outpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("A xong", len(results), "dòng", round(time.time() - t0), "giây")


if __name__ == "__main__":
    tree = common.boot(sys.argv[1])
    only = set(int(x) for x in sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else None
    main(sys.argv[2], only)
