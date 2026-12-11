"""LANDING-EN (Khanh duyet 10/12/2026): trang landing ban tieng Anh dung man tieng Anh.
Chay:  python -m pytest tests/test_landing_en_10_12.py --timeout=120 -q"""
import importlib.util, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAND = ROOT / "landing"
SRC = LAND / "src"
KIT = ROOT / "ui" / "landing-en-2026-12-10"
LIVE = ["m1a", "m1b", "m1c", "v1", "v2", "dash", "m3", "b4", "mq", "mk", "inl", "m5"]


def _gen():
    spec = importlib.util.spec_from_file_location("gen_demo_en", KIT / "gen_demo_en.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def _demos():
    t = (SRC / "js" / "home-3.js").read_text(encoding="utf-8")
    return json.loads(re.match(r"window\.TN_DEMOS=(.*);\s*$", t, re.S).group(1))


def test_en_demos_are_exactly_the_approved_table():
    """home-3.js = ket qua sinh tu bang Khanh duyet nguyen van (khong chuoi tu dich)."""
    out, n = _gen().generate()
    # LANDFIX 11/12 (Khanh duyet): 7 buoc Ember gop 4 (demo noi k2+k2l, k3+k4, k5+k6) va man dau cua the /m/ la trang ca trang tu cuon;
    # hai thay doi nay nam ngoai bang sinh tu dong, cac phan con lai van phai bang dung bang duyet.
    def _norm(js):
        o = json.loads(js[js.index("{"):js.rindex("}") + 1])
        for k in ("k23", "k45", "k67", "k23e", "k45e", "k67e"):
            o.pop(k, None)
        for k in ("mkho", "mkho-en"):
            for f in ("scr", "hold", "tap"):
                o[k]["steps"][0].pop(f, None)
        return o
    assert _norm((SRC / "js" / "home-3.js").read_text(encoding="utf-8")) == _norm(out)
    assert sum(n.values()) >= 150


def test_vi_demos_unchanged_and_en_have_no_vietnamese_ui_words():
    d = _demos()
    assert d["m1a"]["name"] == "Daisy · Trợ lý ảo TrueNest"           # ban vi giu nguyen
    viet_ui = re.compile(r"\b(Đã|Anh|Em|Xem|Gửi|Khách|Nhắn|Quản lý|Hôm nay|Trang chính|Bỏ qua|Đúng)\b")
    for k in LIVE:
        sc = d[k + "-en"]
        assert sc["lang"] == "en" and sc["name"] == "Daisy · TrueNest agent assistant", k
        assert [s["k"] for s in sc["steps"]] == [s["k"] for s in d[k]["steps"]], k
        for s in sc["steps"]:
            if s["k"] == "msg" and s.get("d") == "me":
                continue                                           # tin goc moi gioi dan vao giu tieng Viet
            for v in [s.get("text"), s.get("tab")] + [b for r in s.get("rows", []) for b in r]:
                assert not v or not viet_ui.search(v), (k, v[:60])


def test_index_pairs_every_live_demo_and_the_hero():
    idx = (SRC / "pages" / "index.html").read_text(encoding="utf-8")
    for k in LIVE:
        assert re.search(r'data-demo="%s" data-l="vi"></div><div class="dm[^"]*" data-demo="%s-en" data-k="%s" data-l="en"></div>' % (k, k, k), idx), k
    heroes = re.findall(r'<img [^>]*class="(?:li|dk)" src="img/([0-9a-f]{12})\.webp" alt="" data-l="(vi|en)">', idx)
    assert len(heroes) == 12 and sorted(set(l for _, l in heroes)) == ["en", "vi"]
    for h, _ in heroes:
        assert (LAND / "static" / "img" / (h + ".webp")).is_file()


def test_dash_en_images_and_screen_exist():
    t = (SRC / "js" / "home-1.js").read_text(encoding="utf-8")
    img = json.loads(re.match(r"window\.TN_IMG=(\{[^}]*\});", t).group(1))
    for k in ("dash-en.jpg", "dash-en-toi.jpg"):
        assert (LAND / "static" / img[k]).is_file()
    assert '"dash", "dash-en",' in (SRC / "js" / "home-4.js").read_text(encoding="utf-8")


def test_english_note_no_longer_says_coming_soon():
    s = json.loads((SRC / "strings.json").read_text(encoding="utf-8"))
    assert s["idx.003"]["en"] == "<b>The agent app now speaks English.</b> Switch it in Settings › Language. The screens and chats on this page are shown in English."
    assert "coming soon" not in s["hd.019"]["en"] and "available in English and Vietnamese" in s["hd.019"]["en"]
