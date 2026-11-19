"""DUPUPDATE2-L3 acceptance (Opus, written before the code, 19/11/2026).

Spec: D:/TrueNest/handoff-2026-11-17/dupupdate2-spec.md section 3 + 6, handoff dupupdate2-L3-handoff.md.
Owner decisions (Khanh 19/11): Q-a the bot shows three answers only, "Cập nhật tất cả" / "Vẫn tạo mới" /
"Xem tin cũ" ("Chọn trường…" waits for the L4 screen); Q-b the old per-field Đổi/Giữ chain is gone.

Rules under test:
  1. dup_update_preview(new_parsed, new_photos, old_id) -> rows (compare_rows), fill (old field empty),
     change (old field has another value, old -> new), photos_new, photos_dup.
  2. update_listing_from_duplicate(..., accept_fields=set|None): fill always applied; change applied only
     for chosen fields; a field not chosen keeps its value and makes NO conflict; None = old behaviour
     (every change becomes a supplement conflict).
  3. Bot = web: same post + photos -> same preview (bot message lines = web preview); same accept_fields
     -> the old home ends the same.

Data: REAL Nhà Tốt posts of Da Nang (tests/acceptance/dupupdate2/nhatot_ads_extract.json, pairs the owner
labelled "duplicate", each pair from the SAME seller re-posting): the post text is read by the real rule
parser, price/area/bedrooms come from the ad, and photo dHash/pHash are the real codes of the ad's photos.
Never import this file outside pytest (db.init_db has side effects): the sec1 world gives each test its own
temporary SQLite.
"""
import asyncio
import json
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
SEC1 = HERE.parent / "sec1"
for p in (str(SEC1), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec1_harness import app, sec, world  # noqa: E402,F401  (web fixtures)
from rawdesc_harness import BROKER  # noqa: E402

ADS = json.loads((HERE.parent / "dupupdate2" / "nhatot_ads_extract.json").read_text(encoding="utf-8"))["ads"]

# Same seller, labelled duplicate. D: price 17tr -> 17.5tr, district Sơn Trà -> Hải Châu, area 80 -> 82;
# the old post lacks the phone and the electricity/water units. C: type apartment -> studio, area 40 -> 38;
# the old post lacks min lease and lease type. A: price 8.6tr -> 9.6tr, three photos re-used.
PAIR_D = ("135104190", "134509783")
PAIR_C = ("134573595", "134878101")
PAIR_A = ("134735742", "134735798")
FROM_AD = ("price_vnd", "area_m2", "bedrooms")
SKIP = ("description", "highlights", "amenities", "amenities_auto")


def parsed_of(ad_id):
    from intake import parser as listing_parser
    ad = ADS[ad_id]
    fields = listing_parser.parse_listing(ad["description"])["fields"]
    out = {k: v for k, v in fields.items() if v not in (None, "", [], {}) and k not in SKIP}
    for key in FROM_AD:
        if ad.get(key) is not None:
            out[key] = ad[key]
    return out


def seed(w, ad_id, tag, status="submitted"):
    """A home made in the bot from this real post: Telegram photos with the ad's real photo codes."""
    ad = ADS[ad_id]
    fids = [f"AgRID{tag}{ad_id}_{i}" for i in range(len(ad["dhashes"]))]
    lid = w.db.create_listing(BROKER, raw_text=ad["description"], photo_file_ids=fids,
                              parsed=parsed_of(ad_id), status=status, path=w.path)
    for fid, dh, ph in zip(fids, ad["dhashes"], ad["phashes"]):
        w.db.add_photo_hash(lid, f"telegram:{fid}", dh, ph, path=w.path)
    return lid


def question(w, pair, tag="a"):
    """Old home + the same seller's later post saved as a new home + its open duplicate question."""
    from db import listing_dupupdate as dupupdate
    old_id = seed(w, pair[0], "o" + tag)
    new_id = seed(w, pair[1], "n" + tag)
    hold = dupupdate.create_duplicate_hold_once(BROKER, new_id, [old_id])
    assert hold, "câu hỏi trùng phải được tạo"
    return old_id, new_id, hold["token"]


def preview(w, pair, tag="a"):
    from intake import review_queue
    old_id, new_id, token = question(w, pair, tag)
    pv = review_queue.dup_preview(BROKER, token, old_id)
    assert pv, "preview phải có cho câu hỏi đang mở"
    return old_id, new_id, token, pv


def open_conflicts(w, listing_id):
    with closing(sqlite3.connect(w.path)) as conn:
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "listing_supplement_conflicts" not in names:
            return 0
        return conn.execute("SELECT COUNT(*) FROM listing_supplement_conflicts WHERE listing_id=? "
                            "AND status='open'", (listing_id,)).fetchone()[0]


def photo_count(w, lid):
    from media import listing_photos
    return listing_photos.photo_count(listing_photos.list_entries(w.db.get_listing(lid)))


# ================================================================= 1. preview groups
def test_1_preview_groups_fill_change_photos(app):
    from intake.review_queue import COMPARE_FIELDS
    old_id, _new, _tok, pv = preview(app, PAIR_D)
    change = {c["field"]: (c["old"], c["new"]) for c in pv["change"]}
    assert change == {"price_vnd": (17_000_000.0, 17_500_000.0), "district": ("Sơn Trà", "Hải Châu"),
                      "area_m2": (80.0, 82.0)}, pv["change"]
    fill = {f["field"]: f["value"] for f in pv["fill"]}
    assert set(fill) == {"primary_phone", "electricity_unit", "water_unit"}, pv["fill"]
    assert fill["primary_phone"] == "0333362613"
    assert all(c.get("label") for c in pv["change"] + pv["fill"]), "mỗi dòng phải có nhãn đọc được"
    assert [r["key"] for r in pv["rows"]][:2] == ["price_vnd", "address"]
    assert {r["key"] for r in pv["rows"]} == set(COMPARE_FIELDS), "rows là bảng compare_rows dùng chung"
    assert next(r for r in pv["rows"] if r["key"] == "district")["differs"] is True
    assert pv["photos_new"] + pv["photos_dup"] == len(ADS[PAIR_D[1]]["dhashes"])
    assert photo_count(app, old_id) == len(ADS[PAIR_D[0]]["dhashes"]), "preview không được ghi gì"


def test_1b_preview_counts_reused_photos(app):
    """Pair A re-uses three photos of the old post byte for byte (same codes): they are 'already there'."""
    _old, _new, _tok, pv = preview(app, PAIR_A)
    old_codes = set(ADS[PAIR_A[0]]["dhashes"])
    reused = sum(1 for h in ADS[PAIR_A[1]]["dhashes"] if h in old_codes)
    assert reused == 3
    assert pv["photos_dup"] >= reused, pv
    assert pv["photos_new"] == len(ADS[PAIR_A[1]]["dhashes"]) - pv["photos_dup"], pv
    assert {c["field"] for c in pv["change"]} == {"price_vnd"}


def test_1c_preview_lines_read_like_the_bot(app):
    from intake import review_queue
    _old, _new, _tok, pv = preview(app, PAIR_A)
    lines = review_queue.preview_lines(pv)
    price = next(line for line in lines if line.startswith("Giá"))
    assert "→" in price and "8,6" in price and "9,6" in price, lines
    assert f"+{pv['photos_new']} ảnh mới" in lines, lines
    assert any(str(pv["photos_dup"]) in line and "ảnh" in line for line in lines if not line.startswith("+")), lines


# ================================================================= 2. accept_fields
def test_2_accept_subset_applies_only_chosen_and_makes_no_conflict(app):
    from intake import review_queue
    old_id, new_id, token, pv = preview(app, PAIR_D)
    done = review_queue.dup_update(BROKER, token, old_id, source="bot", accept_fields={"price_vnd"})
    assert done.get("ok"), done
    p = app.db.get_listing(old_id)["parsed"]
    assert p["price_vnd"] == 17_500_000.0, "trường được chọn phải lấy giá trị mới"
    assert p["district"] == "Sơn Trà" and p["area_m2"] == 80.0, "trường không chọn phải giữ giá trị cũ"
    assert p.get("primary_phone") == "0333362613" and p.get("electricity_unit") and p.get("water_unit"), \
        "trường trống luôn được điền"
    assert done["result"]["conflicts"] == [] and open_conflicts(app, old_id) == 0, "không được tạo conflict"
    assert photo_count(app, old_id) == len(ADS[PAIR_D[0]]["dhashes"]) + pv["photos_new"]
    assert app.db.get_listing(new_id)["status"] == "deleted"


def test_2b_accept_empty_set_fills_only(app):
    import db
    old_id, new_id, _tok, _pv = preview(app, PAIR_C)
    new = db.get_listing(new_id)
    res = db.update_listing_from_duplicate(BROKER, old_id, parsed=new["parsed"], source="bot",
                                           accept_fields=set())
    p = db.get_listing(old_id)["parsed"]
    assert p["property_type"] == "apartment" and p["area_m2"] == 40.0
    assert p.get("min_lease_months") == 6 and p.get("lease_type") == "flexible"
    assert res["conflicts"] == [] and open_conflicts(app, old_id) == 0


def test_2c_none_keeps_the_old_conflicts(app):
    import db
    old_id, new_id, _tok, _pv = preview(app, PAIR_C)
    new = db.get_listing(new_id)
    res = db.update_listing_from_duplicate(BROKER, old_id, parsed=new["parsed"], source="bot")
    p = db.get_listing(old_id)["parsed"]
    assert {c["field"] for c in res["conflicts"]} == {"property_type", "area_m2"}, res
    assert p["property_type"] == "apartment" and p["area_m2"] == 40.0
    assert p.get("min_lease_months") == 6, "None vẫn điền trường trống như cũ"
    assert open_conflicts(app, old_id) == 2


def test_2d_update_all_takes_every_new_value(app):
    from intake import review_queue
    old_id, _new, token, pv = preview(app, PAIR_D)
    done = review_queue.dup_update(BROKER, token, old_id, source="bot")
    p = app.db.get_listing(old_id)["parsed"]
    for c in pv["change"]:
        assert p[c["field"]] == c["new"], c
    for f in pv["fill"]:
        assert p[f["field"]] == f["value"], f
    assert done["result"]["conflicts"] == [] and open_conflicts(app, old_id) == 0


# ================================================================= 3. bot = web
class _Sent:
    def __init__(self, n):
        self.message_id = n


class _Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append({"chat_id": chat_id, "text": text, "markup": kw.get("reply_markup")})
        return _Sent(1000 + len(self.sent))


def _buttons(markup):
    return [b for row in (markup.inline_keyboard if markup else []) for b in row]


def test_3_bot_message_equals_web_preview(app):
    """The bot notice lists the same changes the mini app gets; three answers, no 'Chọn trường'."""
    import html
    from db import listing_dupupdate as dupupdate
    from intake import feat_intake, review_queue
    old_id, _new, token, _pv = preview(app, PAIR_D)
    code, body = app.call("GET", f"/api/canxem/dup/{token}", BROKER)
    assert code == 200, body
    web = body["olds"][0]["preview"]
    assert web == review_queue.dup_preview(BROKER, token, old_id), "web và bot phải dùng cùng một preview"
    bot = _Bot()
    asyncio.run(feat_intake.send_duplicate_notice(bot, BROKER, dupupdate.get_duplicate_hold(BROKER, token)))
    assert len(bot.sent) == 1, bot.sent
    text = html.unescape(bot.sent[0]["text"])
    for line in review_queue.preview_lines(web):
        assert line in text, (line, text)
    labels = [b.text for b in _buttons(bot.sent[0]["markup"])]
    # L4b (Khanh 19/11) replaced "no 'Chọn trường'": a fourth button opens the mini app screen
    # (tests/acceptance/dupupdate2_l4b/test_l4b_bot.py).
    assert len(labels) == 4, labels
    assert "Cập nhật tất cả" in labels[0] and "Vẫn tạo mới" in labels[1] and "Xem tin cũ" in labels[2], labels
    assert "Chọn trường" in labels[3], labels


def test_3b_same_accept_fields_same_home_bot_and_web(app):
    from intake import review_queue
    old_bot, _n1, tok_bot = question(app, PAIR_D, "b")
    done = review_queue.dup_update(BROKER, tok_bot, old_bot, source="bot", accept_fields={"price_vnd", "area_m2"})
    assert done.get("ok"), done
    old_web, _n2, tok_web = question(app, PAIR_D, "w")
    code, body = app.call("POST", f"/api/canxem/dup/{tok_web}/update", BROKER,
                          {"old_id": old_web, "accept_fields": ["price_vnd", "area_m2"]})
    assert code == 200, body
    a, b = app.db.get_listing(old_bot), app.db.get_listing(old_web)
    assert a["parsed"] == b["parsed"], (a["parsed"], b["parsed"])
    assert a["parsed"]["district"] == "Sơn Trà" and a["parsed"]["area_m2"] == 82.0
    assert photo_count(app, old_bot) == photo_count(app, old_web)
    assert a["status"] == b["status"]
    assert open_conflicts(app, old_bot) == open_conflicts(app, old_web) == 0


def test_3c_web_update_without_choice_is_update_all(app):
    """The mini app's update with no list = the bot's 'Cập nhật tất cả', never the old conflicts."""
    old_id, _new, token = question(app, PAIR_C)
    code, body = app.call("POST", f"/api/canxem/dup/{token}/update", BROKER, {"old_id": old_id})
    assert code == 200, body
    p = app.db.get_listing(old_id)["parsed"]
    assert p["property_type"] == "studio" and p["area_m2"] == 38.0 and p.get("min_lease_months") == 6
    assert open_conflicts(app, old_id) == 0 and not body.get("conflicts")


# ================================================================= 4. the Đổi/Giữ chain is gone
def test_4_update_result_never_asks_doi_giu():
    from intake import feat_intake

    class _Ctx:
        bot = _Bot()

    result = {"listing_id": "x1", "photos_added": 2, "conflicts": [
        {"field": "price_vnd", "current": 1, "value": 2, "token": "tok1"}]}
    asyncio.run(feat_intake._send_duplicate_update_result(_Ctx, BROKER, BROKER, result))
    assert len(_Ctx.bot.sent) == 1, _Ctx.bot.sent
    datas = [getattr(b, "callback_data", None) or "" for m in _Ctx.bot.sent for b in _buttons(m["markup"])]
    assert not any(d.startswith("paste:conflict") for d in datas), datas
    assert "Đổi hay Giữ" not in _Ctx.bot.sent[0]["text"]
