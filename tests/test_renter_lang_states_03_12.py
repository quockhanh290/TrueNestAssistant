"""RENTERLANG 03/12/2026 (Khanh): khach noi en/ru/zh/ko khong thay chu tieng Viet o bon trang thai.

Dung cac man khach that (thu tu nap cua webapp/static/v3/index.html, bo nhom BROKER_ONLY va platform.js) trong node
bang driver cua tests/test_r3_renter.py, ngon ngu khach lay qua lop boc nen tang (userLanguage) nhu app that.
Bon trang thai: dang tai (khong tra loi), loi mang (fetch bi tu choi), het phien (401), rong (200, du lieu rong ASCII).
Chu cua man lay tu renter_text that cua ngon ngu do. Du lieu gia khong dau, nen chu Viet nao con lai la chu cua app.
"""
import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

from renter import renter_text, renter_offers, renter_debrief, broker_review
import test_r3_renter as r3

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "webapp" / "static"
INDEX = STATIC / "v3" / "index.html"
RID = r3.RID
LANGS = ("en", "ru", "zh", "ko")
# loading/network: MOI lenh treo/hong (mat mang that: ca lenh lay chu cung hong, app dung chu du phong);
# loading_data/network_data: chu da ve, chi lenh du lieu treo/hong.
MODES = ("loading", "loading_data", "network", "network_data", "401", "empty")
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")

VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
                r"ÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]")
NATIVE = {"Tiếng Việt"}            # ten ngon ngu viet bang chinh no
ASCII_VI = {"Trang"}               # chu Viet khong dau da gap: tieu de du phong cua router.js
VISIBLE_ATTRS = ("aria-label", "placeholder", "title", "alt")

# Driver cua r3, them: ngon ngu khach theo tham so, va gom ca body (toast) vao HTML do.
DRIVER = r3.DRIVER.replace("userLanguage: () => 'vi', chosenLanguage: () => 'vi'",
                           "userLanguage: () => a.lang, chosenLanguage: () => a.lang")
DRIVER = DRIVER.replace("out.html = ss.length ? dump(ss[ss.length - 1]) : '';",
                        "out.html = ss.length ? dump(ss[ss.length - 1]) : ''; out.body = dump(document.body);")
DRIVER = DRIVER.replace("const r = a.replies[k] ||", "const r = (a.all && [a.all, '']) || a.replies[k] ||")
assert "a.lang" in DRIVER and "out.body" in DRIVER and "a.all" in DRIVER, "driver cua test_r3_renter da doi, sua lai cho thay"


def renter_scripts():
    """Tep khach thue tai that: thu tu index.html, bo BROKER_ONLY (chooseSet) va platform.js (thay bang PFbase)."""
    html = INDEX.read_text(encoding="utf-8")
    srcs = re.findall(r'x-truenest-script" src="/static/([^"]+)"', html)
    broker_only = set(re.findall(r"'([\w-]+)'", re.search(r"var BROKER_ONLY = \[([^\]]*)\]", html).group(1)))
    keep = [s for s in srcs if Path(s).stem not in broker_only and Path(s).name != "platform.js"]
    assert len(keep) >= 15, keep
    return [str(STATIC / s) for s in keep]


def _j(obj):
    return json.dumps(obj, ensure_ascii=False)


def text_replies(lang):
    out = {}
    for feat in ("hub-" + lang, lang, "kho-" + lang, "debrief-" + lang):
        out["GET /api/renter/texts/" + feat] = [200, _j({"texts": renter_text.public_miniapp_texts(feat)})]
    out["GET /api/renter/schedule-texts/" + lang] = [200, _j({"texts": renter_text.public_schedule_texts(lang)})]
    out["GET /api/renter/request/" + RID] = [200, _j({"lang": lang})]
    return out


def empty_bodies(lang):
    """Cau tra loi rong cua tung man, chu cua ngon ngu khach, du lieu ASCII."""
    hub = renter_text.public_miniapp_texts("hub-" + lang)
    st = renter_text.public_schedule_texts(lang)
    ot = dict(renter_text.public_miniapp_texts(lang), **renter_offers._page_texts(lang, True))
    dt = {k: renter_text._TEXT[lang][k] for k in renter_text.DEBRIEF_KINDS}
    dt.update(renter_debrief._labels(lang))
    dt.update(broker_review.texts(lang))
    ht = dict(renter_text.hub_texts(lang), **{"debrief_verdict_" + v: renter_text.get("debrief_verdict_" + v, lang)
                                              for v in ("liked", "disliked", "may_close", "not_viewed")})
    rt = renter_text.public_miniapp_texts(lang)
    kt = renter_text.public_miniapp_texts("kho-" + lang)
    return {
        "/me": ("GET /api/renter/me", {"lang": lang, "texts": hub, "request": None}),
        "/me/privacy": ("GET /api/renter/me", {"lang": lang, "texts": hub, "request": None, "privacy": None}),
        "/me/profile": ("GET /api/renter/profile", {"texts": hub, "profile": None}),
        "/offers/" + RID: ("GET /api/renter/offers/" + RID,
                           {"lang": lang, "texts": ot, "brokers": [], "homes": [], "summary": {"shown": 0, "homes": 0, "skipped": 0},
                            "best": {}, "filters": {"price_chip": None}, "request": {"read_only": False, "can_request_more": True}}),
        "/offers/" + RID + "/home/k1": ("GET /api/renter/offers/" + RID + "/home/k1", None),
        "/schedule/" + RID: ("GET /api/renter/schedule/" + RID,
                             {"lang": lang, "texts": st, "summary": {"homes": 0}, "slots": [], "locked": False}),
        "/booked/" + RID: ("GET /api/renter/booked/" + RID,
                           {"lang": lang, "texts": st, "request": RID, "ended": False, "bookings": [], "waiting": [],
                            "viewing_tips": {"questions_head": "", "questions": [], "checks": []}}),
        "/contacts/" + RID: ("GET /api/renter/contacts/" + RID,
                             {"lang": lang, "texts": st, "request": RID, "count": 0, "ended": False, "contact": "", "channel": "telegram", "items": []}),
        "/request/" + RID: ("GET /api/renter/request/" + RID, None),
        "/kho/" + RID: ("GET /api/renter/stock/" + RID, {"texts": kt, "read_only": False, "request": {"summary": "2BR"}, "items": []}),
        "/debrief/" + RID: ("GET /api/renter/debrief/" + RID,
                            {"lang": lang, "texts": dt, "next": None, "done": False, "finished": False, "summary": [], "review_due": [], "viewings": []}),
        "/kept/" + RID: ("GET /api/renter/kept/" + RID,
                         {"request": RID, "status": "closed", "choice": None, "lang": lang, "texts": st, "until": r3.SLOT, "homes": []}),
        "/history/" + RID: ("GET /api/renter/history/" + RID, {"lang": lang, "texts": ht, "homes": []}),
        "/deal/" + RID + "/h1": ("GET /api/renter/deal-check/" + RID + "/h1", None),
    }


SCREENS = list(empty_bodies("en"))
MODE_REPLY = {"loading_data": ["hang", ""], "network_data": ["network", ""], "401": [401, _j({"error": "unauthorized"})]}
MODE_ALL = {"loading": "hang", "network": "network"}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in VISIBLE_ATTRS and v:
                self.parts.append(v)

    def handle_data(self, data):
        if data.strip():
            self.parts.append(data.strip())


def vietnamese_left(html):
    p = _Text()
    p.feed(html or "")
    return sorted({t for t in p.parts if (VI.search(t) or t in ASCII_VI) and t not in NATIVE})


def render(tmp_path, route, lang, mode):
    api, body = empty_bodies(lang)[route]
    replies = text_replies(lang)
    if mode == "empty":
        if body is None:            # man khong co dang rong: 404 la "khong co"
            replies[api] = [404, _j({"error": "not_found"})]
        else:
            replies[api] = [200, _j(body)]
    elif mode in MODE_REPLY:
        replies[api] = MODE_REPLY[mode]
    spec = {"scripts": renter_scripts(), "path": route, "lang": lang, "replies": replies, "all": MODE_ALL.get(mode)}
    arg = Path(tmp_path) / ("rl_%s_%s_%s.json" % (re.sub(r"\W+", "_", route), lang, mode))
    arg.write_text(_j(spec), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    try:
        res = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise AssertionError("node driver: " + (done.stderr or done.stdout)[-2000:])
    assert not res.get("error"), res["error"][:2000]
    assert res["html"], (route, lang, mode, "khong ve gi")
    return res


def leaks(tmp_path, route, lang, mode):
    res = render(tmp_path, route, lang, mode)
    return vietnamese_left(res["html"] + "\n" + (res.get("body") or ""))


@needs_node
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("route", SCREENS)
def test_no_vietnamese_in_four_states(tmp_path, route, lang):
    assert SCREENS, "danh sach man rong"
    found = {mode: leaks(tmp_path, route, lang, mode) for mode in MODES}
    bad = {m: v for m, v in found.items() if v}
    assert not bad, (route, lang, bad)


@needs_node
def test_detector_sees_vietnamese_when_renter_speaks_vi(tmp_path):
    """Bo dem khong mu: cung man, cung trang thai, khach noi tieng Viet thi phai thay chu Viet."""
    for route in ("/me", "/history/" + RID):
        assert leaks(tmp_path, route, "vi", "network_data"), route


@needs_node
def test_breaking_router_title_fallback_turns_red(tmp_path, monkeypatch):
    """Pha thu trong tien trinh: router.js voi tieu de du phong cu "Trang" (ban truoc RENTERLANG) phai bi bat."""
    real = renter_scripts()
    router = next(s for s in real if s.endswith("router.js"))
    src = Path(router).read_text(encoding="utf-8")
    assert "title || 'TrueNest'" in src, "router.js da doi, sua lai phep pha thu"
    broken = tmp_path / "router.js"
    broken.write_text(src.replace("title || 'TrueNest'", "title || 'Trang'"), encoding="utf-8")
    monkeypatch.setattr(__import__(__name__), "renter_scripts", lambda: [str(broken) if s == router else s for s in real])
    assert "Trang" in leaks(tmp_path, "/me", "en", "loading")
    assert "Trang" in leaks(tmp_path, "/history/" + RID, "ko", "loading")
