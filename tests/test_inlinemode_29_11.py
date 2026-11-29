"""INLINEMODE 29/11: @bot <query> lists the broker's OWN live listings as inline cards."""
import asyncio
from types import SimpleNamespace

import pytest

import db
from core import config
from broker_clients import feat_inline

ME, OTHER, STRANGER = 880101, 880102, 880199


class FakeIQ:
    def __init__(self, uid, query):
        self.from_user = SimpleNamespace(id=uid)
        self.query = query
        self.offset = ""
        self.calls = []

    async def answer(self, results, **kw):
        self.calls.append((list(results), kw))


def ask(uid, query):
    iq = FakeIQ(uid, query)
    asyncio.run(feat_inline.inline_query_handler(SimpleNamespace(inline_query=iq), None))
    return iq.calls[0]


def titles(results):
    return [r.title for r in results]


@pytest.fixture(autouse=True)
def _no_gap(monkeypatch):
    monkeypatch.setattr(feat_inline, "MIN_GAP", 0)
    feat_inline._latest.clear()
    feat_inline._last_run.clear()


@pytest.fixture
def world(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "inline.sqlite"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://share.example")
    db.init_db()
    for uid in (ME, OTHER):
        db.get_or_create_broker(uid, f"u{uid}", f"B{uid}")
        db.update_broker(uid, tier="pro")
    photo = [{"id": "p1", "telegram_file_id": "AgAC-file", "web_url": "/media/a.jpg"}]

    def mk(uid, status="submitted", photos=photo, **parsed):
        base = {"bedrooms": 2, "district": "Sơn Trà", "price_vnd": 12000000, "area_m2": 70}
        base.update(parsed)
        return db.create_listing(uid, status=status, parsed=base, photos=photos)

    ids = {
        "son_tra_2": mk(ME, building_name="Monarchy"),
        "hai_chau_1": mk(ME, bedrooms=1, district="Hải Châu", building_name="Vinpearl Tower",
                         price_vnd=9000000),
        "no_photo": mk(ME, photos=[], bedrooms=3, district="Cẩm Lệ", building_name="Casa Nova"),
        "rented": mk(ME, status="rented", building_name="Rented Tower"),
        "draft": mk(ME, status="draft", building_name="Draft Tower"),
        "deleted": mk(ME, status="deleted", building_name="Deleted Tower"),
        "other": mk(OTHER, building_name="Monarchy Other"),
    }
    return ids


def test_own_listings_by_bedrooms_and_area(world):
    results, kw = ask(ME, "2pn sơn trà")
    assert len(results) == 1 and "Monarchy" in results[0].title
    assert kw["is_personal"] is True and kw["cache_time"] <= 10


def test_price_and_area_query(world):
    results, _ = ask(ME, "10tr hải châu")
    assert len(results) == 1 and "Vinpearl" in results[0].title


def test_building_name_and_listing_code(world):
    assert len(ask(ME, "monarchy")[0]) == 1
    code = world["hai_chau_1"].split(":")[-1][:8]
    results, _ = ask(ME, code)
    assert len(results) == 1 and "Vinpearl" in results[0].title


def test_other_rented_draft_deleted_never_shown(world):
    everything = {t for q in ("", "tower", "monarchy", "2pn", "sơn trà") for t in titles(ask(ME, q)[0])}
    assert not any(bad in t for t in everything
                   for bad in ("Other", "Rented", "Draft", "Deleted"))


def test_other_broker_listing_not_reachable_by_guessing_id(world):
    code = world["other"].split(":")[-1]
    assert ask(ME, code)[0] == []
    assert ask(ME, world["other"])[0] == []


def test_other_broker_sees_only_their_own(world):
    results, _ = ask(OTHER, "")
    assert len(results) == 1 and "Monarchy Other" in results[0].title


def test_unregistered_gets_register_button_and_no_results(world):
    results, kw = ask(STRANGER, "2pn")
    assert results == []
    assert kw["button"].text == feat_inline.REGISTER_TEXT
    assert kw["button"].start_parameter == feat_inline.REGISTER_PARAM
    assert kw["is_personal"] is True


def test_card_has_valid_share_link_and_photo(world):
    results, _ = ask(ME, "monarchy")
    card = results[0]
    assert type(card).__name__ == "InlineQueryResultArticle"           # one row of text + thumbnail
    assert card.thumbnail_url == "https://share.example/media/a.jpg"
    url = card.reply_markup.inline_keyboard[0][0].url
    assert url.startswith("https://share.example/s/")
    token = url.rsplit("/", 1)[-1]
    assert db.get_share_page(token, bump_view=False)["listing_ids"] == [world["son_tra_2"]]
    text = card.input_message_content.message_text
    assert url in text
    assert card.input_message_content.link_preview_options.url == url
    assert card.input_message_content.link_preview_options.prefer_large_media is True
    assert "12" in card.title  # price in the title


def test_listing_without_photo_is_hidden(world):
    assert ask(ME, "casa nova")[0] == []
    assert all("Casa" not in t for t in titles(ask(ME, "")[0]))


def test_share_page_has_og_image_for_preview(world):
    from webapp import share
    token = ask(ME, "monarchy")[0][0].id[len(feat_inline.RESULT_PREFIX):]
    html, status = share.render_share_page(token)
    assert status == 200
    assert '<meta property="og:image" content="https://share.example/media/a.jpg">' in html
    assert 'property="og:title"' in html


def test_share_page_reused_between_queries(world):
    first = ask(ME, "monarchy")[0][0].reply_markup.inline_keyboard[0][0].url
    second = ask(ME, "2pn sơn trà")[0][0].reply_markup.inline_keyboard[0][0].url
    assert first == second


def test_empty_query_newest_first_capped_at_10(world, monkeypatch):
    for i in range(14):
        db.create_listing(ME, status="submitted", parsed={"bedrooms": 1, "district": "Sơn Trà",
                          "price_vnd": 5000000 + i, "building_name": f"Newer {i}"},
                          photos=[{"id": "p", "telegram_file_id": "F"}])
    results, _ = ask(ME, "")
    assert len(results) == 10
    assert "Newer 13" in results[0].title


def test_chosen_result_confirms_prepared_page(world):
    results, _ = ask(ME, "monarchy")
    rid = results[0].id
    chosen = SimpleNamespace(result_id=rid, from_user=SimpleNamespace(id=ME))
    asyncio.run(feat_inline.chosen_inline_result_handler(SimpleNamespace(chosen_inline_result=chosen), None))
    token = rid[len(feat_inline.RESULT_PREFIX):]
    assert db.get_share_page(token, bump_view=False)["sent_confirmed_at"]


def test_inline_zalo_walkin_and_send_paths_give_same_text_and_link(world):
    """Same listing -> same words + link whether chosen inline, copied in the app (Zalo/WA/walk-in),
    or composed by the client-send flow without a client."""
    import db.send_rules as send_rules
    lid = world["son_tra_2"]
    card = ask(ME, "monarchy")[0][0]
    inline_text = card.input_message_content.message_text
    url = card.reply_markup.inline_keyboard[0][0].url
    token = url.rsplit("/", 1)[-1]
    assert inline_text.count(url) == 1
    # LINKLINE: the link sits on its own line
    assert any(line.strip() == url for line in inline_text.splitlines())
    composed = send_rules.prepare_send(ME, [lid], None, existing_token=token, template="short",
                                       pronoun=__import__("core.utils", fromlist=["x"]).get_pronoun(ME))
    assert composed["ok"] and composed["message"] == inline_text


def test_other_brokers_token_confirms_nothing(world):
    results, _ = ask(OTHER, "")
    rid = results[0].id
    token = rid[len(feat_inline.RESULT_PREFIX):]
    chosen = SimpleNamespace(result_id=rid, from_user=SimpleNamespace(id=ME))   # ME did not make this page
    asyncio.run(feat_inline.chosen_inline_result_handler(SimpleNamespace(chosen_inline_result=chosen), None))
    assert not db.get_share_page(token, bump_view=False)["sent_confirmed_at"]


def test_bad_photo_answer_falls_back_to_text_cards(world, caplog):
    from telegram.error import BadRequest

    class RefusingIQ(FakeIQ):
        async def answer(self, results, **kw):
            self.calls.append((list(results), kw))
            if len(self.calls) == 1:
                raise BadRequest("WEBDOCUMENT_URL_INVALID")

    iq = RefusingIQ(ME, "")
    asyncio.run(feat_inline.inline_query_handler(SimpleNamespace(inline_query=iq), None))
    first, second = iq.calls
    assert any(r.thumbnail_url for r in first[0])
    assert second[0] and not any(r.thumbnail_url for r in second[0])
    assert [r.id for r in second[0]] == [r.id for r in first[0]]


def test_paging_10_per_page_max_20(world):
    for i in range(25):
        db.create_listing(ME, status="submitted", parsed={"bedrooms": 2, "district": "Sơn Trà",
                          "price_vnd": 7000000 + i, "building_name": f"Tower {i}"},
                          photos=[{"id": "p", "telegram_file_id": "F"}])

    def page(offset):
        iq = FakeIQ(ME, "tower")
        iq.offset = offset
        asyncio.run(feat_inline.inline_query_handler(SimpleNamespace(inline_query=iq), None))
        return iq.calls[0]

    r0, kw0 = page("")
    r1, kw1 = page(kw0["next_offset"])
    assert len(r0) == 10 and kw0["next_offset"] == "10"
    assert len(r1) == 10 and kw1["next_offset"] == ""          # 20 results at most
    assert not {r.id for r in r0} & {r.id for r in r1}


def test_burst_answers_only_newest_and_one_page_read(world, monkeypatch):
    monkeypatch.setattr(feat_inline, "MIN_GAP", 0.3)

    async def burst():
        iqs = [FakeIQ(ME, q) for q in ("m", "mo", "monarchy")]
        first = asyncio.ensure_future(feat_inline.inline_query_handler(SimpleNamespace(inline_query=iqs[0]), None))
        await asyncio.sleep(0.05)
        rest = [asyncio.ensure_future(feat_inline.inline_query_handler(SimpleNamespace(inline_query=q), None))
                for q in iqs[1:]]
        await asyncio.gather(first, *rest)
        return iqs

    iqs = asyncio.run(burst())
    assert [bool(q.calls) for q in iqs] == [True, False, True]


def test_share_pages_read_once_per_query(world, monkeypatch):
    calls = []
    real = feat_inline.share_db.reusable_inline_tokens
    monkeypatch.setattr(feat_inline.share_db, "reusable_inline_tokens", lambda b, d: calls.append(b) or real(b, d))
    ask(ME, "")
    assert calls == [ME]


def test_page_made_inline_pins_no_language_and_follows_visitor(world):
    from webapp import share
    token = ask(ME, "monarchy")[0][0].id[len(feat_inline.RESULT_PREFIX):]
    assert db.get_share_page(token, bump_view=False)["lang"] == ""
    html_en, _ = share.render_share_page(token, accept_language="en-US,en;q=0.9")
    html_vi, _ = share.render_share_page(token, accept_language="vi-VN,vi;q=0.9")
    assert '<html lang="en"' in html_en and '<html lang="vi"' in html_vi
    html_ko, _ = share.render_share_page(token, requested_lang="ko", accept_language="en")
    assert '<html lang="ko"' in html_ko


def test_language_tail_builds_english_text_and_still_finds_the_listing(world):
    vi = ask(ME, "2pn sơn trà")[0][0].input_message_content.message_text
    en_results, _ = ask(ME, "2pn sơn trà EN")
    assert len(en_results) == 1 and "Monarchy" in en_results[0].title
    en = en_results[0].input_message_content.message_text
    assert en != vi and "Chào" not in en and "Chào" in vi
    assert feat_inline.split_lang_tail("2pn sơn trà Ko") == ("2pn sơn trà", "ko")


def test_en_tail_is_not_read_as_a_street_name(world):
    assert feat_inline.split_lang_tail("2pn en") == ("2pn", "en")
    results, _ = ask(ME, "2pn en")
    assert len(results) == 1 and "Monarchy" in results[0].title      # the only 2-bedroom with a photo
    # a lone "en" is a search word, not a language
    assert feat_inline.split_lang_tail("en")[1] == "vi"

def test_mutation_owner_filter_is_load_bearing(world, monkeypatch):
    """If the owner filter were dropped, the other broker's listing would leak: prove the guard is the filter."""
    real = db.list_broker_listings
    monkeypatch.setattr(db, "list_broker_listings",
                        lambda broker_id, **kw: real(broker_id, **kw) + real(OTHER, **kw))
    assert all("Other" not in t for t in titles(ask(ME, "monarchy")[0]))


def test_og_image_skips_foreign_host_photo(world):
    from webapp import share
    ph = [{"id": "x1", "telegram_file_id": "AgAC-x", "web_url": "https://other.test/x.jpg"},
          {"id": "x2", "telegram_file_id": "AgAC-y", "web_url": "/media/a.jpg"}]
    db.create_listing(ME, status="submitted", photos=ph,
                      parsed={"bedrooms": 2, "district": "Son Tra", "price_vnd": 12000000,
                              "area_m2": 70, "building_name": "Foreignfirst"})
    token = ask(ME, "foreignfirst")[0][0].id[len(feat_inline.RESULT_PREFIX):]
    html, _ = share.render_share_page(token)
    assert '<meta property="og:image" content="https://share.example/media/a.jpg">' in html
    assert "other.test" not in html.split("</head>")[0]


def test_og_image_absent_when_only_foreign_photo(world):
    from webapp import share
    html = share._og_meta({"title": "t", "images": ["https://other.test/x.jpg"]})
    assert "og:image" not in html and "twitter:image" not in html