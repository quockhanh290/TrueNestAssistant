"""SECFIX15b M7 (REPORT.md 15/11; Khanh duyet 15/11 "So rieng 1 USD/ngay, 30 lan/gio/IP").

Truoc ban sua: nguoi la mo /s/<token>?lang=en|ko|... la kich dich AI, tinh vao luot cua CHU CAN
(owner_context) -> ai co link deu dot duoc 100 luot/ngay cua moi gioi, va khong co tran rieng nao.
Quyet dinh:
  - dich do khach mo /s/ KHONG tru luot chu can; ghi so rieng (role "share");
  - tran rieng 1 USD/ngay (AI_SHARE_DAILY_USD) nam trong 5 USD tong;
  - toi da 30 lan dich MOI moi gio moi IP (IP lay tu ham da sua o H2); vuot thi trang hien ban goc tieng Viet.
Dich do moi gioi tu thao tac (gui bai, bot) van tinh cho moi gioi nhu cu.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sec3"))

import pytest  # noqa: E402

from sec3_harness import BROKER, HAIKU, bud, reply, world  # noqa: E402,F401

VI_DESC = "Căn hộ đẹp gần biển, đường yên tĩnh"


class _InlineThread:
    """translate.Thread stand-in: the background translation runs inside start(), so a test sees it at once."""

    def __init__(self, target=None, args=(), kwargs=None, **_):
        self._t, self._a, self._k = target, args, kwargs or {}

    def start(self):
        self._t(*self._a, **self._k)

    def join(self, *a):
        return None


@pytest.fixture
def pub(bud, monkeypatch):
    from ai import translate
    from db import settings
    monkeypatch.setenv("TRANSLATION_ENABLED", "1")
    settings._invalidate(bud.w.path)
    monkeypatch.setattr(translate, "Thread", _InlineThread)
    translate.clear_cache()
    reply(bud.w.ai, "Nice apartment near the beach, quiet street")
    started = []
    real = translate.translate_listing

    def counted(listing_id, *a, **k):
        started.append(listing_id)
        return real(listing_id, *a, **k)
    monkeypatch.setattr(translate, "translate_listing", counted)
    bud.started = started
    return bud


def _listing(b):
    from rawdesc_harness import PARSED_FULL
    return b.w.listing(parsed={**PARSED_FULL, "highlights": ["Gần biển, đường yên tĩnh"]}, description=VI_DESC)


def _page(b, lids):
    from db import share as share_db
    return share_db.create_share_page(BROKER, list(lids), path=b.w.path)


def _open(token, ip, lang="en"):
    from webapp import share
    return share.render_share_page(token, lang, client_ip=ip)


def test_visitor_translation_is_not_charged_to_the_owner(pub):
    token = _page(pub, [_listing(pub)])
    html, status = _open(token, "198.51.100.10")
    assert status == 200
    assert pub.started, "phep thu khong do duoc gi: mo /s/ tieng Anh khong kich dich"
    assert len(pub.w.ai.calls) >= 1
    assert pub.mod.calls_today(BROKER) == 0, "dich do khach mo /s/ van tru luot chu can"
    assert pub.mod.calls_today(role="share", module="translate") == len(pub.w.ai.calls)


def test_owner_at_cap_does_not_stop_the_visitor_translation(pub):
    pub.fill(BROKER, "broker", 100)
    token = _page(pub, [_listing(pub)])
    before = len(pub.w.ai.calls)
    _open(token, "198.51.100.11")
    assert len(pub.w.ai.calls) > before, "chu can het luot thi khach /s/ cung mat ban dich (luot bi gop chung)"


def test_share_ledger_has_its_own_one_dollar_cap(pub):
    with pub.mod.share_context():
        pub.spend(1.0)
    token = _page(pub, [_listing(pub)])
    before = len(pub.w.ai.calls)
    html, status = _open(token, "198.51.100.12")
    assert status == 200, "het tran so /s/ thi trang van mo (ban goc tieng Viet)"
    assert len(pub.w.ai.calls) == before, "so /s/ da tieu 1 USD hom nay ma van goi AI"
    # moi gioi tu thao tac van dich duoc: tran rieng khong dong ca he thong (1 USD < 5 USD tong)
    assert pub.mod.reserve("translate", actor=(BROKER, "broker")) is not None


def test_share_spend_counts_toward_the_five_dollar_total(pub):
    with pub.mod.share_context():
        pub.spend(0.9)
    pub.spend(4.2)
    assert pub.mod.reserve("translate", actor=(BROKER, "broker")) is None, "so /s/ phai nam trong 5 USD tong"


def test_one_ip_starts_at_most_30_new_translations_an_hour(pub):
    lids = [_listing(pub) for _ in range(31)]
    token = _page(pub, lids)
    html, status = _open(token, "203.0.113.50")
    assert status == 200
    assert len(pub.started) == 30, f"mot IP kich {len(pub.started)} lan dich moi trong mot gio (tran 30)"
    from db import translations
    assert translations.get_content_translation(lids[-1], "en", path=pub.w.path) is None, \
        "can vuot tran khong co ban dich (trang dung ban goc nhu khi chua dich xong)"
    # IP khac khong bi chan boi IP nay
    _open(token, "203.0.113.51")
    assert len(pub.started) == 31, "IP khac bi chan oan"


def test_the_share_route_passes_the_client_ip(world, monkeypatch):
    from webapp import server
    seen = {}

    def fake(token, lang=None, client_ip=None, accept_language=None, **_h7):   # H7 07/12 (9c30bacb): + user_agent/own/referer/query
        seen.update(token=token, lang=lang, ip=client_ip)
        return "<html></html>", 200
    route = next(r for r in server.ROUTES if r.method == "GET" and r.pattern == "/s/{token}")

    class R:
        p, q, client_ip = {"token": "abc"}, {"lang": "en"}, "198.51.100.77"
        accept_language = None   # real requests always carry the attribute (RENTERFIX3 B2, c3564f23); may be None
        user_agent = referer = None   # H7 07/12 (9c30bacb): the /s/ route reads them too (server.Request carries both)
    monkeypatch.setattr(server.share, "render_share_page", fake)   # the module object the route really calls
    route.fn(R())
    assert seen == {"token": "abc", "lang": "en", "ip": "198.51.100.77"}, seen
