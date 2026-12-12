"""MTRANSGUARD 12/12 (Khanh duyet): /m/<slug>?lang=en queues the AI translation only for the homes of the first screen, and
never for a link-preview / search bot. No real AI, no network: translate.schedule_listings_translation is counted."""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "brokerkho"))

from brokerkho_harness import P, app, open_page, world  # noqa: E402,F401

BROWSER = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile Safari"}
CRAWLERS = ["Googlebot/2.1 (+http://www.google.com/bot.html)",
            "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uagent.php)",
            "TelegramBot (like TwitterBot)"]
HOMES = 12


def _get(app, slug, query, ua=None):
    path = "/m/%s" % slug + ("?" + query if query else "")
    return app.call("GET", path, headers={"User-Agent": ua} if ua else {})


def _spy(monkeypatch):
    from ai import translate
    calls = []
    monkeypatch.setattr(translate, "schedule_listings_translation",
                        lambda ids, lang, path=None: calls.append((list(ids), lang)))
    return calls


def _fill(app):
    for n in range(HOMES):
        app.world.add("L%02d" % n, P, price_vnd=5_000_000 + n * 1_000_000)
    return open_page(app, P)


def test_crawlers_never_queue_translation(app, monkeypatch):
    calls = _spy(monkeypatch)
    slug = _fill(app)
    for ua in CRAWLERS + [""]:
        assert _get(app, slug, "lang=en", ua)[0] == 200
    assert calls == [], calls


def test_browser_queues_featured_plus_first_n_in_display_order(app, monkeypatch):
    import webapp.broker_page as bpg
    calls = _spy(monkeypatch)
    slug = _fill(app)
    status, _d, raw, _h = _get(app, slug, "lang=en", BROWSER["User-Agent"])
    assert status == 200 and len(calls) == 1 and calls[0][1] == "en"
    ids = calls[0][0]
    assert len(set(ids)) == len(ids)
    assert len(ids) == bpg.FEATURED_AUTO + bpg.M_TRANSLATE_FIRST_SCREEN, len(ids)
    assert len(ids) < HOMES, "the whole list must not be queued"
    # display order read from the page itself: the featured cards first, then the list rows in the order drawn
    order = []
    for m in re.finditer(r'href="/m/%s/(L\d\d)' % re.escape(slug), raw):
        if m.group(1) not in order:
            order.append(m.group(1))
    assert ids == order[:len(ids)], (ids, order)


def test_vietnamese_queues_nothing(app, monkeypatch):
    calls = _spy(monkeypatch)
    slug = _fill(app)
    assert _get(app, slug, "", BROWSER["User-Agent"])[0] == 200
    assert _get(app, slug, "lang=vi", BROWSER["User-Agent"])[0] == 200
    assert calls == []


def test_small_page_queues_all_its_homes(app, monkeypatch):
    calls = _spy(monkeypatch)
    app.world.add("L01", P)
    app.world.add("L02", P)
    slug = open_page(app, P)
    _get(app, slug, "lang=en", BROWSER["User-Agent"])
    assert len(calls) == 1 and sorted(calls[0][0]) == ["L01", "L02"]


def test_detail_page_crawler_reads_only_and_browser_may_queue(app, monkeypatch):
    from ai import translate
    seen = []
    real = translate.listing_for_public_render

    def spy(listing, lang, path=None, schedule_missing=True):
        seen.append(schedule_missing)
        return real(listing, lang, path=path, schedule_missing=False)

    monkeypatch.setattr(translate, "listing_for_public_render", spy)
    app.world.add("L01", P)
    slug = open_page(app, P)
    for ua, expect in ((CRAWLERS[0], False), (CRAWLERS[2], False), (BROWSER["User-Agent"], True)):
        del seen[:]
        assert _get(app, slug + "/L01", "lang=en", ua)[0] == 200
        assert seen == [expect], (ua, seen)
