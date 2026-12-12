"""Bản tin thị trường tiếng Anh (Khanh duyệt bảng 12/12, nhóm 1 và 1b): MARKET_TEXT_EN tra theo khoá,
câu ghép số theo lang, tiếng Việt giữ nguyên từng ký tự."""
import datetime as dt
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import market_bulletin_fixture as F  # noqa: E402

from db import vntime  # noqa: E402
from db.market import bulletin, cards as cards_mod, copy as C, store  # noqa: E402

SUN = dt.datetime(2026, 11, 29, 8, 5, tzinfo=vntime.VN_TZ)
MON = dt.datetime(2026, 11, 30, 8, 5, tzinfo=vntime.VN_TZ)
VI_CHARS = re.compile("[ạảãàáâấầẩẫậắằẳẵặẹẻẽèéêếềểễệỉĩìíịọỏõòóôốồổỗộơớờởỡợụủũùúưứừửữựỳỷỹýỵđ]", re.I)


def _holes(text):
    return set(re.findall(r"\{(\w+)\}", text))


def _gaps(vi, en):
    """Khoá lệch giữa hai bảng và khoá lệch chỗ trống; rỗng = khớp."""
    out = [("keys", sorted(set(vi) ^ set(en)))] if set(vi) != set(en) else []
    out += [(k, sorted(_holes(vi[k]) ^ _holes(en[k]))) for k in vi if k in en and _holes(vi[k]) != _holes(en[k])]
    return out


@pytest.fixture
def market(tmp_path):
    def make(**kw):
        return store.load_market(F.build_market_db(str(tmp_path / "m" / "market.db"), **kw))
    return make


def test_en_table_has_the_same_114_keys_and_holes():
    assert len(C.MARKET_TEXT) == 114 and set(C.MARKET_TEXT_EN) == set(C.MARKET_TEXT)
    assert _gaps(C.MARKET_TEXT, C.MARKET_TEXT_EN) == []


def test_mutation_dropping_or_changing_a_key_is_caught():
    broken = dict(C.MARKET_TEXT_EN)
    broken.pop("mk2.day.price")
    assert _gaps(C.MARKET_TEXT, broken)
    broken = dict(C.MARKET_TEXT_EN, **{"mk2.day.price": C.MARKET_TEXT_EN["mk2.day.price"].replace("{title}", "")})
    assert _gaps(C.MARKET_TEXT, broken) == [("mk2.day.price", ["title"])]


def test_en_table_has_no_vietnamese_diacritics_and_no_referral_wording():
    bad = {k: v for k, v in C.MARKET_TEXT_EN.items() if VI_CHARS.search(v)}
    assert bad == {}
    assert not any("client introduction fee" in v for v in C.MARKET_TEXT_EN.values())


def test_five_keys_with_the_same_vi_text_as_approved_sentences_keep_their_own_en():
    en = C.MARKET_TEXT_EN
    assert en["mk2.act.fields.btn"] == "Add details" and en["mk2.act.send.btn"] == "Choose clients"
    assert en["mk2.act.post.btn"] == "Ready-made post" and en["mk2.wk.budget.demand"] == "Renters"
    assert en["mk2.wk.budget.n"] == "{n} renters"


def test_text_lookup_is_by_key_and_vi_is_default():
    assert C.text("mk2.btn.todo") == C.MARKET_TEXT["mk2.btn.todo"] == "Xem việc nên làm"
    assert C.text("mk2.btn.todo", "vi") == C.text("mk2.btn.todo", None) == C.text("mk2.btn.todo", "fr")
    assert C.text("mk2.btn.todo", "en") == "See what to do"


def test_number_formats_vi_unchanged_en_per_khanh_convention():
    assert (C.fmt_m(15.5), C.fmt_pct1(71.23), C.fmt_n(1234)) == ("15,5", "71,2", "1.234")
    assert (C.fmt_m(15.5, "en"), C.fmt_pct1(71.23, "en"), C.fmt_n(1234, "en")) == ("15.5", "71.2", "1,234")
    assert C.fmt_m(22, "en") == "22" and C.fmt_pct1(57, "en") == "57.0"


def test_week_and_day_labels():
    assert C.week_label("2026-11-23", "2026-11-29") == "23–29/11"
    assert C.week_label("2026-11-30", "2026-12-06") == "30/11–6/12"
    assert C.week_label("2026-11-23", "2026-11-29", "en") == "23–29 Nov"
    assert C.week_label("2026-11-30", "2026-12-06", "en") == "30 Nov–6 Dec"
    assert C.day_label(dt.date(2026, 12, 12), "en") == "12 Dec" and C.day_label(dt.date(2026, 12, 12)) == "12/12"


def test_district_table_matches_build_and_ascii_only():
    from db.market import build
    assert {vi: en for en, vi in build.DIST_VI.items()} == {k: v for k, v in C.DISTRICT_EN.items() if k != "Tất cả"}
    assert C.DISTRICT_EN["Tất cả"] == "All" and not any(VI_CHARS.search(v) for v in C.DISTRICT_EN.values())


def test_vi_cards_are_byte_identical_with_and_without_lang(market):
    m = market()
    base = cards_mod.cards(F.broker_listings(), m)
    assert base == cards_mod.cards(F.broker_listings(), m, lang="vi") == cards_mod.cards(F.broker_listings(), m, lang=None)
    price = base[0]
    assert price["title"] == "Xem lại giá căn 2PN Võ Nguyên Giáp (22 tr)"
    assert price["why"] == ("Chỉ 28,8% khách tìm 2 phòng ngủ ở Sơn Trà có ngân sách từ 22 tr. 62,0% trong 100 tin cùng loại "
                            "tuần này chào bằng hoặc thấp hơn. Tính mọi khu: ở 22 tr có 26,9% khách 2 phòng ngủ đủ ngân sách, "
                            "hạ 20 tr là 39,4%.")
    assert price["sure"] == "52 khách có ngân sách, 90 ngày qua"
    assert base[2]["title"] == "Ghi wifi và độ yên tĩnh cho 2 căn" and base[2]["sure"] == "242 bài khách, tuần 23/11–29/11"


def test_en_cards_use_en_sentences_with_money_percent_district_week(market):
    cards = cards_mod.cards(F.broker_listings(), market(), lang="en")
    assert [c["kind"] for c in cards] == ["price", "threshold", "fields", "send", "post"]
    price, threshold, fields, send, post = cards
    assert price["title"] == "Review the price of 2-bed Võ Nguyên Giáp (22M)"
    assert price["why"] == ("Only 28.8% of renters looking for 2-bedroom in Son Tra have a budget of 22M or more. 62.0% of the 100 "
                            "similar listings this week ask the same or less. Across all areas: at 22M, 26.9% of 2-bedroom "
                            "renters can afford it; at 20M it's 39.4%.")
    assert (price["button"], price["sure"]) == ("Edit price", "52 renters with a budget, last 90 days")
    assert threshold["title"].endswith("8M instead of 8.5M reaches more renters")
    assert "studio in Ngu Hanh Son" in threshold["why"] and "49.2%" in threshold["why"]
    assert fields["title"] == "Add wifi and quiet to 2 listings" and fields["sure"] == "242 renter posts, week 23–29 Nov"
    assert "1-bedroom in Hai Chau" in send["why"] and send["sure"] == "only 4 renter posts this week: thin data"
    assert (post["title"], post["button"]) == ("State the deposit (in months) in the post", "Ready-made post")
    for c in cards:
        for field in ("why", "button", "sure"):
            assert not VI_CHARS.search(c[field]), (c["kind"], field, c[field])
        assert c["cell"] is None or c["cell"]["district"] in C.DISTRICT_EN       # khoá tra cứu vẫn là tên Việt


def test_en_bulletin_day_block(market):
    b = bulletin.morning_block(7001, SUN, market=market(), listings=F.broker_listings(), lang="en")
    assert b["title"] == "📊 Market yesterday: 2 tasks for your listings"
    assert b["lines"] == [
        "• 3 new renters looking for 2-bedroom in Son Tra. 2-bed Võ Nguyên Giáp at 22M is above the budget of 71.2% of these "
        "renters: review the price",
        "• 3 new renters looking for studio in Ngu Hanh Son: repost Studio Nguyễn Văn Thoại today"]
    assert (b["button"]["text"], b["stamp"]) == ("See what to do", "Calculated at 08:05 this morning.")


def test_vi_bulletin_day_block_unchanged(market):
    m = market()
    vi = bulletin.morning_block(7001, SUN, market=m, listings=F.broker_listings())
    assert vi == bulletin.morning_block(7001, SUN, market=m, listings=F.broker_listings(), lang="vi")
    assert vi["lines"][0] == ("• 3 khách mới tìm 2PN Sơn Trà. Căn 2PN Võ Nguyên Giáp 22 tr cao hơn ngân sách của 71,2% khách "
                              "loại này: xem lại giá")
    assert vi["title"] == "📊 Thị trường hôm qua: 2 việc cho căn của bạn" and vi["button"]["text"] == "Xem việc nên làm"


def test_bulletin_week_block_en_and_vi(market):
    m = market(data_day="2026-11-29")
    en = bulletin.monday_block(7001, MON, market=m, listings=F.broker_listings(), lang="en")
    assert en["lines"][0] == "📈 Week 23–29 Nov: 5 things to do"
    assert en["lines"][-1] == "Market: 57.0% of renters ask about the lease term, only 7.9% of listings mention it."
    assert en["button"]["text"] == "Weekly market bulletin"
    vi = bulletin.monday_block(7001, MON, market=m, listings=F.broker_listings())
    assert vi["lines"][0] == "📈 Tuần 23/11–29/11: 5 việc nên làm"
    assert vi["lines"][-1] == "Thị trường: 57,0% khách hỏi thời hạn thuê, chỉ 7,9% tin ghi."


def test_bulletin_lang_defaults_to_broker_lang(market, monkeypatch):
    import core.broker_lang as bl
    monkeypatch.setattr(bl, "broker_lang", lambda broker_id, path=None: "en")
    b = bulletin.morning_block(7001, SUN, market=market(), listings=F.broker_listings())
    assert b["button"]["text"] == "See what to do"


def test_api_market_en_and_vi(market, monkeypatch, tmp_path):
    from webapp import api_market
    m = market()
    meta = m["meta"]
    en_tab = api_market._market_tab(m, [], "en")
    assert en_tab["lead"].startswith("Week 23–29 Nov: 5 things worth knowing about the Da Nang rental market.")
    assert en_tab["stamp"] == "Weekly edition · sent Monday morning 30 Nov"
    titles = [i["title"] for i in en_tab["items"]]
    assert "Son Tra: many renters, few listings" in titles
    assert "More renters ask about deposit" in titles
    vi_tab = api_market._market_tab(m, [])
    assert vi_tab == api_market._market_tab(m, [], "vi")
    assert vi_tab["stamp"] == "Bản tuần · gửi sáng Thứ Hai 30/11"
    assert any(i["title"] == "Sơn Trà: nhiều khách, ít tin" for i in vi_tab["items"])
    lookup_en = api_market._lookup(m, "Sơn Trà", "2", "en")
    lookup_vi = api_market._lookup(m, "Sơn Trà", "2")
    assert lookup_en["district"] == "Sơn Trà" and lookup_en["district_label"] == "Son Tra" and lookup_en["bed_label"] == "2-bedroom"
    assert "district_label" not in lookup_vi and "bed_label" not in lookup_vi
    assert all("district_label" in row for row in lookup_en["compare"])
    weekly_en, weekly_vi = api_market._weekly(m, "en"), api_market._weekly(m)
    assert weekly_en["title"].startswith("Weekly figures · Week 23–29 Nov vs ")
    assert weekly_vi["title"].startswith("Số liệu tuần · Tuần 23–29/11 so với ")
    assert weekly_en["foot"] == C.MARKET_TEXT_EN["mk2.wk.foot"] and weekly_vi["foot"] == C.MARKET_TEXT["mk2.wk.foot"]
    json.dumps(weekly_en)
    del meta


def test_market_copy_js_matches_both_tables():
    path = os.path.join(os.path.dirname(HERE), "webapp", "static", "v3", "market-copy.js")
    text = open(path, encoding="utf-8").read()
    assert text == C.render_js()
    vi_json = re.search(r"window\.TN_MARKET_TEXT = (\{.*?\n\});\n", text, re.S).group(1)
    en_json = re.search(r"window\.TN_MARKET_TEXT_EN = (\{.*?\n\});\n", text, re.S).group(1)
    assert json.loads(vi_json) == C.MARKET_TEXT and json.loads(en_json) == C.MARKET_TEXT_EN


def test_pages_market_js_picks_table_by_ui_lang_and_keeps_vi_literals():
    path = os.path.join(os.path.dirname(HERE), "webapp", "static", "v3", "pages-market.js")
    text = open(path, encoding="utf-8").read()
    assert "UI.lang() === 'en'" in text and "window.TN_MARKET_TEXT_EN" in text
    assert "window.Telegram" not in text and "location." not in text and "fetch(" not in text
    for en in ("To do", "Figures", "Rental market", "See the Premium plan", "District", "Bedrooms", "listings · 30 days",
               "renters gave a budget", "Asking", "Most", "Renters pay", "few renters", "Last week: ", "This week",
               "the bulletin"):
        assert "'" + en in text or en + "'" in text or en + " " in text, en


def test_weekly_table_listing_count_singular_and_plural():
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    path = os.path.join(os.path.dirname(HERE), "webapp", "static", "v3", "pages-market.js")
    src = open(path, encoding="utf-8").read()
    fn = re.search(r"function listingsText\(n\) \{.*?\}\n", src).group(0)
    num = re.search(r"function number\(value\) \{.*?\n  \}\n", src, re.S).group(0)
    code = ("var UI={lang:function(){return LANG;}};var EN;" + num + fn +
            "var out=[];['vi','en'].forEach(function(l){EN=l==='en';[1,0,2,1234].forEach(function(n){out.push(listingsText(n));});});"
            "console.log(JSON.stringify(out));")
    res = subprocess.run([node, "-e", code], capture_output=True, text=True, encoding="utf-8", timeout=30)
    got = json.loads(res.stdout)
    assert got[:4] == ["1 tin", "0 tin", "2 tin", "1.234 tin"]
    assert got[4:] == ["1 listing", "0 listings", "2 listings", "1,234 listings"]
