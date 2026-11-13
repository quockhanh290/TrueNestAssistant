"""Phần A2: mức trễ giữa các tin (giả định, chưa đo trên Telegram thật).
Đồng hồ giả tăng tốc K lần: time.time chạy nhanh K lần và asyncio.sleep(d) chỉ ngủ d/K giây thật,
nên các cửa sổ thật (album 2 giây, gom 5 giây, thêm ảnh 3 giây) giữ nguyên số "ảo"."""
import asyncio
import datetime
import json
import sys
import time as _t
import time
import traceback

import common
import part_a

K = 25.0
GAPS = (0.2, 1, 3, 4.9, 5.1, 8, 30, 120)
ALBUM_GAPS = (0.1, 0.5, 1.9, 2.1, 4)
REPS = (13, 22, 3, 1, 25, 12)
SAVE = part_a.SAVE
_ORIG_SLEEP = asyncio.sleep


def speedup():
    real_time = _t.perf_counter
    base_v, base_r = 1792972800.0, real_time()

    def vtime():
        return base_v + (real_time() - base_r) * K

    async def vsleep(d, *a, **k):
        return await _ORIG_SLEEP(d / K, *a, **k)
    time.time = vtime
    asyncio.sleep = vsleep
    try:
        import db.vntime as vn
        vn.now = lambda: datetime.datetime.fromtimestamp(vtime(), vn.VN_TZ)
    except Exception:
        pass
    return real_time


def restore():
    asyncio.sleep = _ORIG_SLEEP


def evaluate(rig, expect):
    rows = rig.ls()
    drafts = rig.drafts()
    out = {"n_listings": len(rows), "n_drafts_kept": len(drafts), "listings": []}
    for r in rows:
        p = part_a.parsed_of(r)
        out["listings"].append({"status": r.get("status"), "price": p.get("price_vnd"), "photos": rig.photos(r),
                                "text_head": (r.get("raw_text") or ""),
                                "heads_inside": [e["head"] for e in expect if e["head"] in (r.get("raw_text") or "")]})
    right = 0
    for e in expect:
        hit = [x for x in rows if e["head"] in (x.get("raw_text") or "")]
        if len(hit) == 1 and set(rig.photos(hit[0])) == e["photos"]:
            right += 1
    out["matched_ok"] = right == len(expect) and len(rows) == len(expect)
    allp = set().union(*[e["photos"] for e in expect])
    got = [ph for x in rows for ph in rig.photos(x)]
    out["photos_all_landed"] = set(got) >= allp
    out["photos_dupe_or_stray"] = sorted(set(ph for ph in got if ph not in allp)) + (["dup"] if len(got) != len(set(got)) else [])
    return out


def settle_and_save(rig, pick_first=False):
    b = rig.bot
    b.advance(12)
    if pick_first:
        # như người thật: bot hỏi "ghép ảnh này vào bài nào" thì bấm Bài 1, rồi mới chấm kết quả
        for _ in range(2):
            labels = [x.text for m in b.outbox[-6:] for row in getattr(m.get("markup"), "inline_keyboard", None) or [] for x in row]
            if "Bài 1" in labels:
                b.tap_label(rig.uid, "Bài 1"); b.advance(1)
            else:
                break
    for _ in range(3):
        labels = [x.text for m in b.outbox[-4:] for row in getattr(m.get("markup"), "inline_keyboard", None) or [] for x in row]
        if "✅ Đủ rồi, xử lý đi" in labels:
            b.tap_label(rig.uid, "✅ Đủ rồi, xử lý đi"); b.advance(1)
        elif SAVE in labels:
            rig.save(); b.advance(1)
        else:
            break


def run(tag, desc, steps_fn, expect_fn, uidn, pick_first=False):
    sim = common.new_sim()
    from scripts.e2e.scenarios.q import Rig
    rig = Rig(sim, 660000 + uidn)
    rig.broker("free")
    rec = {"id": tag, "desc": desc, "error": None}
    try:
        with rig.bot.session():
            import feat_intake
            import utils
            feat_intake.MEDIA_GROUP_WINDOW = 2.0
            utils.MEDIA_GROUP_WINDOW = 2.0
            speedup()
            try:
                mark = len(rig.bot.outbox)
                steps_fn(rig)
                msgs = [m.get("text", "") for m in rig.bot.outbox[mark:]]
                rec["first_reply"] = common.tidy(msgs[0] if msgs else "(im lặng)", 100)
                settle_and_save(rig, pick_first)
                rec.update(evaluate(rig, expect_fn()))
                rec["bot_said"] = [common.tidy(m, 70) for m in msgs[:5]]
            finally:
                restore()
    except Exception as exc:
        rec["error"] = repr(exc)[:160] + " @ " + traceback.format_exc().splitlines()[-3][:100]
        restore()
    return rec


def main(outpath, reps=REPS):
    from scripts.e2e.fake_telegram import origin_channel
    corpus = {c["n"]: c["text"] for c in common.load_corpus()}
    org = lambda: origin_channel("Kênh Cho Thuê Đà Nẵng", 7)
    res, i = [], 0
    t0 = _t.time()
    for n in reps:
        text = corpus[n]
        head = text.strip()[:25]
        for g in GAPS:
            i += 1
            ph = f"s1-{n}-{g}"

            def s1(rig, text=text, g=g, ph=ph):
                rig.bot.fwd_text(rig.uid, text, org()); rig.bot.advance(g); rig.bot.fwd_photo(rig.uid, ph, origin=org())
            res.append(run(f"S1 #{n} cách {g}s", "forward chữ rồi forward ảnh", s1, lambda head=head, ph=ph: [{"head": head, "photos": {ph}}], i, pick_first=True))
            i += 1
            ph2 = f"s2-{n}-{g}"

            def s2(rig, text=text, g=g, ph=ph2):
                rig.bot.photo(rig.uid, ph); rig.bot.advance(g); rig.bot.text(rig.uid, text)
            res.append(run(f"S2 #{n} cách {g}s", "ảnh trước (tay) rồi chữ sau", s2, lambda head=head, ph=ph2: [{"head": head, "photos": {ph}}], i))
    for n in (3, 13):
        text = corpus[n]
        head = text.strip()[:25]
        for g in ALBUM_GAPS:
            for mg in (True, False):
                i += 1
                ids = [f"s3-{n}-{g}-{mg}-{k}" for k in range(3)]

                def s3(rig, text=text, g=g, mg=mg, ids=ids):
                    for k, f in enumerate(ids):
                        rig.bot.fwd_photo(rig.uid, f, caption=text if k == 0 else None,
                                          media_group_id="mgS3" if mg else None, origin=org())
                        if k < 2:
                            rig.bot.advance(g)
                res.append(run(f"S3 #{n} album 3 ảnh cách {g}s {'có' if mg else 'không'} media_group_id", "album forward", s3,
                               lambda head=head, ids=ids: [{"head": head, "photos": set(ids)}], i))
        i += 1
        ids = [f"s4-{n}-{k}" for k in range(3)]

        def s4(rig, text=text, ids=ids):
            rig.bot.fwd_photo(rig.uid, ids[0], media_group_id="mgS4", origin=org()); rig.bot.advance(0.5)
            rig.bot.fwd_photo(rig.uid, ids[1], media_group_id="mgS4", origin=org()); rig.bot.advance(0.5)
            rig.bot.fwd_text(rig.uid, text, org()); rig.bot.advance(0.5)
            rig.bot.fwd_photo(rig.uid, ids[2], media_group_id="mgS4", origin=org())
        res.append(run(f"S4 #{n} chữ tới giữa album", "ảnh1, ảnh2, CHỮ, ảnh3 cùng media_group_id", s4,
                       lambda head=head, ids=ids: [{"head": head, "photos": set(ids)}], i))
    for (a, b_) in ((13, 22), (3, 25), (12, 1)):
        for g in (1, 3, 6):
            i += 1
            ta, tb = corpus[a], corpus[b_]
            pa, pb = f"s5-{a}-{g}-A", f"s5-{b_}-{g}-B"

            def s5(rig, ta=ta, tb=tb, pa=pa, pb=pb, g=g):
                rig.bot.text(rig.uid, ta); rig.bot.photo(rig.uid, pa); rig.bot.advance(g)
                rig.bot.text(rig.uid, tb); rig.bot.photo(rig.uid, pb)
            res.append(run(f"S5 #{a} rồi #{b_} cách {g}s", "hai bài tay nối nhau (chữ+ảnh, chữ+ảnh)", s5,
                           lambda ta=ta, tb=tb, pa=pa, pb=pb: [{"head": ta.strip()[:25], "photos": {pa}}, {"head": tb.strip()[:25], "photos": {pb}}], i))
    json.dump({"results": res, "K": K, "seconds": round(_t.time() - t0, 1)}, open(outpath, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=str)
    print("D xong", len(res))


if __name__ == "__main__":
    common.boot(sys.argv[1])
    reps = tuple(int(x) for x in sys.argv[3].split(",")) if len(sys.argv) > 3 else REPS
    main(sys.argv[2], reps)
