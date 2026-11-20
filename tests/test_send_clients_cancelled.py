"""Man 'Chon khach' cua Gui cho khach (/send/clients): khach da huy khong lan voi khach dang mo,
va cau bao 'khach da huy' chi hien mot lan (Khanh duyet 20/11). Duong that: Chromium 390x844, may chu that, DB tam."""
import os
import pathlib
import sys
import tempfile

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="sendcli_"), "t.db"))
import pytest  # noqa: E402


def _root():
    if os.environ.get("TN_ROOT"):
        return pathlib.Path(os.environ["TN_ROOT"])
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
from db import client_rules  # noqa: E402
from mt_harness import Harness, Mini, VIEW  # noqa: E402

pytest.importorskip("playwright.sync_api")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(b):
        m = Mini(h, b)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def _open(h, mini, names_open, names_cancelled, broker):
    me = h.broker(broker)
    lid = h.listing(me, "Snd")
    open_ids = [h.client(me, n) for n in names_open]
    gone_ids = [h.client(me, n, status="cancelled") for n in names_cancelled]
    m = mini(me)
    m.open("/send/clients?ids=%s" % lid)
    m.wait("[data-client]", "client rows")
    m.settle(600)
    return m, open_ids, gone_ids


def test_open_clients_come_first_and_the_cancelled_ones_sit_in_one_group_at_the_end(h, mini):
    m, open_ids, gone_ids = _open(h, mini, ["Lan", "Minh"], ["Huy1", "Huy2", "Huy3", "Huy4", "Huy5", "Huy6"], 9301)
    order = m.page.evaluate("""() => Array.from(document.querySelectorAll('.view:not([hidden]) [data-client]'))
        .map(e => [e.getAttribute('data-client'), e.getAttribute('aria-disabled')])""")
    assert len(order) == 8, order
    flags = [d for _, d in order]
    assert flags == ["false"] * 2 + ["true"] * 6, f"open clients first, cancelled last: {order}"
    # open rows carry no cancelled sentence and are not inside the cancelled group
    grp = m.page.evaluate("""() => { const g = document.querySelector('.view:not([hidden]) [data-cancelled-group]');
        return g ? Array.from(g.querySelectorAll('[data-client]')).length : -1; }""")
    assert grp == 6, "the six cancelled clients must be inside one [data-cancelled-group]"


def test_the_cancelled_sentence_shows_at_most_once(h, mini):
    m, _, _ = _open(h, mini, ["Lan"], ["Huy1", "Huy2", "Huy3", "Huy4", "Huy5", "Huy6"], 9302)
    txt = m.page.inner_text(VIEW)
    sentence = client_rules.CLIENT_CANCELLED_REFUSAL_TEXT
    assert txt.count(sentence) <= 1, f"sentence repeated {txt.count(sentence)} times"
    assert txt.count(sentence) == 1, "the reason must still be visible once"


def test_no_cancelled_clients_means_no_group_and_no_sentence(h, mini):
    m, _, _ = _open(h, mini, ["Lan", "Minh"], [], 9303)
    assert m.page.locator(".view:not([hidden]) [data-cancelled-group]").count() == 0
    assert client_rules.CLIENT_CANCELLED_REFUSAL_TEXT not in m.page.inner_text(VIEW)


def test_shot_first_frame_390(h, mini):
    """Chup khung dau 390px khi dat SHOT_DIR (bang chung cho bao cao); khong dat thi bo qua."""
    out = os.environ.get("SHOT_DIR")
    if not out:
        pytest.skip("SHOT_DIR not set")
    m, _, _ = _open(h, mini, ["Lan Nguyen", "Minh Tran", "Hoa Le"], ["Huy 1", "Huy 2", "Huy 3", "Huy 4", "Huy 5", "Huy 6"], 9304)
    os.makedirs(out, exist_ok=True)
    m.page.screenshot(path=os.path.join(out, "send_clients_390.png"))
