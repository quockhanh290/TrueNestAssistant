"""COMPARE spec section 8: the "cheaper elsewhere" sentence. Everything is built, one function decides, and in this lane
that function answers None. A later lane (photo hash) replaces only its body."""
import inspect
import json
import pathlib
import re

import pytest

from compare_harness import (H, L, LANGS, M, NAMES, RENTER_TG, ROOT, ROUTE, SON_TRA, T, app, home_of, key_for, need,
                             order, page_of, phone, prod, rw)

GAP = 500_000


def only_for(price):
    def fake(listing, *a, **k):
        return GAP if (listing.get("parsed") or {}).get("price_vnd") == price else None
    return fake


def fragments(lang):
    """The fixed words of the sentence, without its slot, in this language."""
    text = prod("renter.renter_text")
    need("renter.renter_text", "OFFER_KINDS")
    out = []
    for kind in ("offer_cheaper", "offer_cheaper_short"):
        out += [p.strip() for p in text.get(kind, lang, gap="\x00").split("\x00") if len(p.strip()) >= 4]
    out.append(text.get("offer_row_negotiate", lang))
    return [x for x in out if x]


def test_the_function_answers_none_in_this_lane_even_for_a_perfect_twin(app, rw):
    """Same building, rooms, size: cheaper at another broker. Nothing in this lane may notice."""
    fn = need("renter.renter_offers", "cheaper_by_vnd")
    a = rw.home(L, 11_000_000, building_name="Monarchy", area_m2=68)
    b = rw.home(M, 10_500_000, building_name="Monarchy", area_m2=68)
    assert fn(rw.db.get_listing(a)) is None
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    mr = rw.mr_of(rid)
    rw.offer(L, mr, [a])
    rw.offer(M, mr, [b])
    assert all(h["cheaper_by_vnd"] is None and h["cheaper_text"] is None for h in page_of(app, rid)["homes"])


def test_there_is_one_function_with_one_argument_and_no_comparison_logic():
    fn = need("renter.renter_offers", "cheaper_by_vnd")
    assert list(inspect.signature(fn).parameters)[:1] == ["listing"]
    src = (pathlib.Path(ROOT) / "renter/renter_offers.py").read_text(encoding="utf-8")
    assert len(re.findall(r"^def cheaper_by_vnd\b", src, re.M)) == 1
    for word in ("find_potential_duplicates", "photo_hashes", "photo_phashes", "find_photos_by_hash", "duplicate_of"):
        assert word not in src, f"{word}: no logic comparing two brokers' homes in this lane"
    import ast
    node = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "cheaper_by_vnd")
    stmts = [n for n in node.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    assert len(stmts) == 1 and isinstance(stmts[0], ast.Return), "the body only returns None"
    assert stmts[0].value is None or (isinstance(stmts[0].value, ast.Constant) and stmts[0].value.value is None)


def test_with_a_value_the_home_shows_the_gap_and_nothing_about_the_other_broker(app, rw, monkeypatch):
    rid, _, ids = rw.scene()
    monkeypatch.setattr(prod("renter.renter_offers"), "cheaper_by_vnd", only_for(11_000_000))
    page = page_of(app, rid)
    home = home_of(page, key_for(page, 11_000_000))
    assert home["cheaper_by_vnd"] == GAP
    gap = prod("renter.renter_text").money(0.5, "vi", short=True)
    assert gap in home["cheaper_text"]
    assert "thương lượng" in home["cheaper_text"].lower()
    for other in (NAMES[M], NAMES[T], NAMES[H], "10,5"):
        assert other not in home["cheaper_text"]
    assert home["cheaper_short"] and gap in home["cheaper_short"]
    others = [h for h in page["homes"] if h["key"] != home["key"]]
    assert all(h["cheaper_by_vnd"] is None and h["cheaper_text"] is None for h in others)
    assert page["texts"].get("offer_row_negotiate"), "the table row appears because one home has it"


@pytest.mark.parametrize("lang", LANGS)
def test_each_language_prints_the_gap_with_money(app, rw, monkeypatch, lang):
    rid, _, _ = rw.scene(lang=lang)
    monkeypatch.setattr(prod("renter.renter_offers"), "cheaper_by_vnd", lambda listing, *a, **k: GAP)
    page = page_of(app, rid)
    want = prod("renter.renter_text").money(0.5, lang, short=True)
    assert page["homes"]
    assert all(want in h["cheaper_text"] for h in page["homes"])


def test_the_detail_shows_it_too(app, rw, monkeypatch):
    rid, _, _ = rw.scene()
    monkeypatch.setattr(prod("renter.renter_offers"), "cheaper_by_vnd", only_for(11_000_000))
    key = key_for(page_of(app, rid), 11_000_000)
    _, body = app.call("GET", ROUTE + rid + "/home/" + key, uid=RENTER_TG)
    assert body["home"]["cheaper_by_vnd"] == GAP and body["home"]["cheaper_text"]


def test_a_gone_home_never_carries_the_sentence(app, rw, monkeypatch):
    rid, _, ids = rw.scene()
    monkeypatch.setattr(prod("renter.renter_offers"), "cheaper_by_vnd", lambda listing, *a, **k: GAP)
    key = key_for(page_of(app, rid), 11_000_000)
    rw.set_status(ids["a"], "rented")
    home = home_of(page_of(app, rid), key)
    assert home["cheaper_by_vnd"] is None and home["cheaper_text"] is None


@pytest.mark.parametrize("lang", LANGS)
def test_when_none_not_one_word_of_the_sentence_gets_out(app, rw, lang):
    rid, _, _ = rw.scene(lang=lang)
    page = page_of(app, rid)
    raw = json.dumps(page, ensure_ascii=False)
    for piece in fragments(lang):
        assert piece not in raw, piece
    public = app.call("GET", "/api/renter/texts/" + lang)[1]
    for piece in fragments(lang):
        assert piece not in json.dumps(public, ensure_ascii=False), piece


def test_on_the_screen_the_sentence_and_the_row_appear_only_with_a_value(app, rw, monkeypatch, phone):
    rid, _, _ = rw.scene()
    p = phone()
    p.open(rid)
    p.wait("[data-broker]")
    assert p.count("[data-cheaper]") == 0
    p.to_view("compare")
    p.wait("[data-compare-table]")
    assert p.count("[data-row-negotiate]") == 0
    for piece in fragments("vi"):
        assert piece not in p.text()
    p.close()                                      # one Playwright per thread
    monkeypatch.setattr(prod("renter.renter_offers"), "cheaper_by_vnd", only_for(11_000_000))
    p2 = phone()
    p2.open(rid)
    p2.wait("[data-cheaper]")
    assert len(p2.visible("[data-cheaper]")) == 1
    p2.to_view("compare")
    p2.wait("[data-row-negotiate]")
