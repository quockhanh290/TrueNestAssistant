"""BROKER-EN 03/12/2026 (Khanh): mini app moi gioi v3 co tieng Anh.

Quyet dinh: mac dinh tieng Viet; moi gioi chon English o Cai dat (khoa tn3.lang, CloudStorage nhu bo mau);
chu khoa bang cau tieng Viet goc; bang vi->en nguon duy nhat webapp/broker_text.py -> v3/i18n-en.js.

Cong: chon en thi cac man trong pham vi khong con ky tu tieng Viet o ca bon trang thai (dang tai, loi mang,
het phien, co du lieu/rong). Du lieu gia viet khong dau, nen chu Viet nao con lai la chu cua app.
Bang tieng Anh nap tu ban sinh trong tien trinh (broker_text.js_source), nen pha thu bang monkeypatch bang EN.
"""
import _layout  # noqa: F401
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

import test_v3_n1 as n1

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from webapp import broker_text  # noqa: E402

VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
                r"ÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]")
# Ten ngon ngu viet bang chinh no (khong dich): duoc phep co dau.
NATIVE = {"Tiếng Việt"}
VN_PRICE = re.compile(r"\d(?:,\d+)?tr\b|\d\s?PN\b")   # gia "28tr", so phong ngu "2PN" (Khanh 03/12: doi thanh 2BR)
VISIBLE_ATTRS =("aria-label", "placeholder", "title", "alt")

# Man trong pham vi (Khanh duyet 03/12: man landing truoc). Them dan theo nhom.
SCREENS = ["/settings"]   # nhom 2 (/dashboard, /) them o luot sau: docs/design/broker-en-plan-2026-12-03.md
MODES = ["delay", "network", "401", "data"]

# Du lieu gia khong dau.
# Du lieu day du (co can, kenh lien he, cau Zalo/WA) de moi dong phu deu hien ra: du lieu rong da de lot
# "Hien thi: Goi...", "Zalo chua lien ket...", nhan "Con trong", gia "28tr" (Khanh xem trang that 03/12).
LISTING = {"id": 1, "status": "submitted", "title": "2PN · Sunrise Tower", "bedroom_label": "2PN", "area_m2": 40,
           "ward": "An Hai", "price_vnd": 28000000, "photos": []}
ASCII_REPLIES = {
    "/api/profile": {"name": "Alex Tran", "first_name": "Alex", "tier": "free", "stats": {}, "is_admin": False,
                     "contacts": {"saved": True, "channels": {"telegram": {"show": True, "value": "alex_tran"},
                                                              "zalo": {"show": True, "value": "0900000101"},
                                                              "whatsapp": {"show": False, "value": ""}}},
                     "bridges": {"zalo": {"enabled": True, "linked": False}, "whatsapp": {"enabled": False}}},
    "/api/listings": {"listings": [LISTING], "items": [LISTING], "total": 1},
}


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


def visible(html):
    p = _Text()
    p.feed(html or "")
    return p.parts


def vietnamese_left(html):
    return sorted({t for t in visible(html) if VI.search(t) and t not in NATIVE})


@pytest.fixture
def en_table(tmp_path):
    """Ban i18n-en.js sinh tu bang EN hien tai (sau monkeypatch neu co)."""
    def build():
        f = tmp_path / "i18n-en.js"
        f.write_text(broker_text.js_source(), encoding="utf-8")
        return str(f)
    return build


def scripts(table):
    base = n1._v2(*n1.V2_BASE)
    i = [Path(x).name for x in base].index("ui2.js")
    return base[:i] + ([table] if table else []) + base[i:] + n1._v3_scripts()


def render(tmp_path, path, mode, table, prefs=None, clicks=None):
    return n1.run(tmp_path, scripts(table), path=path, mode=mode, replies=ASCII_REPLIES,
                  prefs=prefs if prefs is not None else {"tn3.lang": "en"}, clicks=clicks,
                  name="en_%s_%s" % (path, mode))


def test_generated_js_matches_python_table():
    disk = (ROOT / "webapp" / "static" / "v3" / "i18n-en.js").read_bytes().decode("utf-8")
    disk = disk.replace("\r\n", "\n")   # git co the doi sang CRLF luc checkout
    assert disk == broker_text.js_source(), "chay lai: python tools/gen_broker_i18n.py"


def test_every_english_text_keeps_the_same_placeholders():
    assert broker_text.EN, "bang EN rong"
    bad = [k for k, v in broker_text.EN.items()
           if broker_text.placeholders(k) != broker_text.placeholders(v) or not v.strip() or VI.search(v)]
    assert not bad, bad[:10]


def test_index_loads_the_table_before_ui2_and_only_for_brokers():
    html = (ROOT / "webapp" / "static" / "v3" / "index.html").read_text(encoding="utf-8")
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', html)
    assert srcs.index("/static/v3/i18n-en.js") < srcs.index("/static/v2/ui2.js")
    assert "'i18n-en'" in re.search(r"var BROKER_ONLY = \[([^\]]*)\]", html).group(1)


@n1.needs_node
@pytest.mark.timeout(120)
@pytest.mark.parametrize("path", SCREENS)
@pytest.mark.parametrize("mode", MODES)
def test_english_screen_has_no_vietnamese(tmp_path, en_table, path, mode):
    res = render(tmp_path, path, mode, en_table())
    assert res["html"], "man khong ve gi"
    left = vietnamese_left(res["html"])
    assert not left, "%s [%s] con chu Viet: %s" % (path, mode, left[:15])
    # Gia kieu Viet "28tr"/"12,5tr" khong co dau nen VI khong bat: kiem rieng.
    vnd = sorted({t for t in visible(res["html"]) if VN_PRICE.search(t)})
    assert not vnd, "%s [%s] con gia kieu Viet: %s" % (path, mode, vnd[:10])


@n1.needs_node
@pytest.mark.timeout(60)
def test_default_stays_vietnamese_without_choice(tmp_path, en_table):
    res = render(tmp_path, "/settings", "data", en_table(), prefs={})
    assert vietnamese_left(res["html"]), "khong chon English thi phai giu tieng Viet"
    # Bo do gia kieu Viet phai bat duoc "28tr" o tieng Viet (khong thi kiem gia o man en khong the do).
    assert any(VN_PRICE.search(t) for t in visible(res["html"])), "khong thay gia 28tr o tieng Viet"
    assert "Còn trống" in visible(res["html"])
    assert any("2PN" in t for t in visible(res["html"])), "khong thay 2PN o tieng Viet"


@n1.needs_node
@pytest.mark.timeout(60)
def test_choice_without_table_stays_vietnamese(tmp_path):
    """Man khach thue khong nap bang: tn3.lang=en cung khong doi gi."""
    res = render(tmp_path, "/settings", "data", None)
    assert vietnamese_left(res["html"])


@n1.needs_node
@pytest.mark.timeout(60)
def test_settings_language_choice_saves_tn3_lang(tmp_path, en_table):
    res = render(tmp_path, "/settings", "data", en_table(), prefs={}, clicks=["en"])
    assert res["clicks"][0], "khong thay o chon English (data-lang=\"en\")"
    assert ["tn3.lang", "en"] in res["afters"][0]["prefSets"]
    assert "select" in res["afters"][0]["haptics"]


@n1.needs_node
@pytest.mark.timeout(60)
def test_mutation_bed_label_not_converted_turns_gate_red(tmp_path, en_table):
    """Pha thu tren ban sao ui2.js trong tmp (khong sua tep that): bed() khong doi PN -> man en lo "2PN"."""
    table = en_table()
    base = scripts(table)
    i = [Path(x).name for x in base].index("ui2.js")
    src = Path(base[i]).read_text(encoding="utf-8")
    needle = "return LANG === 'en' ? s.replace("
    assert needle in src
    bad = tmp_path / "mut" / "ui2.js"
    bad.parent.mkdir()
    bad.write_text(src.replace(needle, "return false ? s.replace("), encoding="utf-8")
    base[i] = str(bad)
    res = n1.run(tmp_path, base, path="/settings", mode="data", replies=ASCII_REPLIES,
                 prefs={"tn3.lang": "en"}, clicks=None, name="en_mut_bed")
    assert any(VN_PRICE.search(t) for t in visible(res["html"]))


@n1.needs_node
@pytest.mark.timeout(60)
def test_mutation_missing_entry_turns_gate_red(tmp_path, en_table, monkeypatch):
    """Pha thu: bo mot cau khoi bang -> man /settings phai lo chu Viet."""
    key = "Ngôn ngữ · Language"
    assert key in broker_text.EN
    monkeypatch.delitem(broker_text.EN, key)
    res = render(tmp_path, "/settings", "data", en_table())
    assert any("Ngôn ngữ" in t for t in vietnamese_left(res["html"]))
