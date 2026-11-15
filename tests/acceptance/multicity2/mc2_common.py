"""MULTICITY2 shared helpers: Da Nang values measured on main 91181d6, a made-up second city,
and a source scanner that skips comments and docstrings.

The anchors below were copied by hand from the hard-coded code on main 91181d6 (parser.py,
market_cells.py, utils.py, locations.py, feat_match.py, offtopic.py, listing_codes.py,
feat_clients.py, feat_intake.py, feat_listings.py, templates_core.py, client_request.py).
They are NEVER read back from cities.py: a test that compares cities.py with itself proves nothing.
"""
import ast
import io
import json
import re
import sys
import tokenize
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(ROOT), str(ROOT / "tests"), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# ---------------------------------------------------------------- anchors (main 91181d6)
DN = "danang"
DN_DISTRICTS = ("Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang")
# parser.py:14-26 order (differs from the registry order; parse_district's fallback takes the first hit)
DN_PRIORITY = ("Sơn Trà", "Hải Châu", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Thanh Khê", "Hòa Vang")
DN_FOLDED = {"hai chau": "Hải Châu", "thanh khe": "Thanh Khê", "son tra": "Sơn Trà",
             "ngu hanh son": "Ngũ Hành Sơn", "lien chieu": "Liên Chiểu", "cam le": "Cẩm Lệ",
             "hoa vang": "Hòa Vang"}   # market_cells.py:28-36
DN_ADJACENCY = {                                                    # feat_match.py:46-54
    "Sơn Trà": ("Ngũ Hành Sơn", "Hải Châu"),
    "Hải Châu": ("Sơn Trà", "Ngũ Hành Sơn", "Cẩm Lệ", "Thanh Khê", "Liên Chiểu"),
    "Ngũ Hành Sơn": ("Sơn Trà", "Hải Châu", "Cẩm Lệ"),
    "Liên Chiểu": ("Thanh Khê", "Hải Châu"),
    "Cẩm Lệ": ("Hải Châu", "Ngũ Hành Sơn", "Thanh Khê"),
    "Thanh Khê": ("Hải Châu", "Liên Chiểu", "Cẩm Lệ"),
}
DN_TRANSLIT = {                                                     # offtopic.py:160-167
    "Sơn Trà": ("선짜", "손짜", "山茶", "шон тра", "сонча"),
    "Hải Châu": ("하이쩌우", "하이짜우", "海洲", "хайчау", "хай тяу"),
    "Ngũ Hành Sơn": ("응우한선", "오행산", "五行山", "нгу хань шон"),
    "Thanh Khê": ("탄케", "清溪", "тханьке"),
    "Liên Chiểu": ("리엔찌에우", "莲沼", "льен тьеу"),
    "Cẩm Lệ": ("껌레", "锦丽", "кам ле"),
}
DN_ABBREV = {"st": "Sơn Trà", "hc": "Hải Châu", "nhs": "Ngũ Hành Sơn",   # utils.py:306-309
             "lc": "Liên Chiểu", "cl": "Cẩm Lệ", "tk": "Thanh Khê"}
DN_BUTTONS = ("Hải Châu", "Sơn Trà", "Ngũ Hành Sơn", "Thanh Khê", "Cẩm Lệ")  # feat_clients.py:780-782
DN_BUTTON_CODES = ("hai_chau", "son_tra", "ngu_hanh_son", "thanh_khe", "cam_le")
DN_EXAMPLES = ("Sơn Trà", "Hải Châu")        # feat_clients / feat_intake "vd:" texts
DN_EXAMPLE_ADDRESS = "The Monarchy, Sơn Trà"   # feat_listings.py:1037, 1187
DN_CENTER = "Hải Châu"                         # client_request.py:434 (owner decision 19/10)
DN_BEACH = ("Sơn Trà", "Ngũ Hành Sơn")         # client_request.py:564
DN_WARD_ORIGIN = "danang_old"                  # locations.py:279/450/862, parser.py:776
DN_WARD_HISTORY = {"hoa minh": "Hòa Khánh", "thuan phuoc": "Hải Châu", "tho quang": "Sơn Trà"}  # locations.py:439-442
DN_WARD_NO_TARGET = {"hoa lien": "Hòa Vang"}   # locations.py:443-444
DN_NEIGHBOURS = ("Hội An",)                    # offtopic.py:5, locations.py:651
DN_FIXED_PLACES = {"hoang sa": {"district": "Sơn Trà", "ward": "Sơn Trà"}}  # locations.py:653-658
DN_NAME_FORMS = ("da nang", "thanh pho da nang")   # locations.py:415
DN_TEMPLATE_VI, DN_TEMPLATE_EN = "Đà Nẵng", "Da Nang"   # templates_core.py:14,17

GOLDEN = ROOT / "tests" / "acceptance" / "multicity1" / "golden_multicity1.json"
# GEOSEG 15/11: golden patched for the street segment table (264 texts, 50 RID, 1 catalogue; see its "note"); was dee6d230... (main 91181d6)
GOLDEN_SHA256 = "f2eeeadf84c9a293aaa181b67c3f54c83ca96f1004d4a5958eab60224059aaff"   # geoseg 15/11

FILES_2B = ("intake/parser.py", "geo/market_cells.py", "core/utils.py", "geo/locations.py", "broker_clients/feat_match.py",
            "moderation/offtopic.py", "listings/listing_codes.py")
FILES_2C = ("broker_clients/feat_clients.py", "intake/feat_intake.py", "listings/feat_listings.py", "listings/templates_core.py",
            "webapp/static/v2/pages-forms.js")

# ---------------------------------------------------------------- the made-up city
FAKE = "thuthu"
FAKE_DISTRICTS = ("Bắc Thử", "Nam Thử", "Tây Thử")
FAKE_WARD = "Phường Thử"
FAKE_EXTRAS = {
    "district_adjacency": {"Bắc Thử": ("Nam Thử",), "Nam Thử": ("Bắc Thử",)},
    "district_translit": {"Bắc Thử": ("박트", "北试", "бак тху")},
    "district_abbrev": {"bt": "Bắc Thử", "nt": "Nam Thử", "tt": "Tây Thử"},
    "button_districts": ("Nam Thử", "Bắc Thử"),
    "example_districts": ("Tây Thử", "Nam Thử"),
    "example_address": "Tháp Thử, Tây Thử",
    "city_center_district": "Bắc Thử",
    "beach_districts": ("Tây Thử",),
    "ward_origin": "thuthu_old",
    "ward_history": {},
    "ward_history_no_target": {},
    "neighbour_places": ("Làng Thử",),
    "fixed_places": {},
}


def fake_files(tmp_path):
    files = {"locations": "l.json", "ward_map": "w.json", "ward_aliases": "a.json",
             "legacy_catalog": "c.json", "street_conflicts": "s.json",
             "building_catalog": "b.json", "buildings": "bs.json", "client_landmarks": "m.json",
             "street_district_learned": "d.json", "street_ward_learned": "e.json",
             "street_district_counts": "f.json"}
    payload = {
        "locations": {"admin_units": [{"name": FAKE_WARD, "type": "ward"}],
                      "legacy_districts": [{"name": d} for d in FAKE_DISTRICTS],
                      "streets": [{"name": "Đường Thử Chín"}],
                      "projects_buildings": [{"name": "Tháp Thử"}],
                      "neighborhoods": [], "alleys": []},
        "ward_map": [{"new_unit": FAKE_WARD, "old_units": [], "old_districts": ["Bắc Thử"],
                      "origin": "thuthu_old"}],
        "ward_aliases": [], "buildings": [], "client_landmarks": {},
        "building_catalog": {"buildings": []},
    }
    for name, filename in files.items():
        (tmp_path / filename).write_text(json.dumps(payload.get(name, {}), ensure_ascii=False),
                                         encoding="utf-8")
    return files


def register_fake(cities, tmp_path, with_extras=True):
    """Register the made-up city. On main 91181d6 register_city takes no extra keywords, so
    with_extras=True raises TypeError there: that is the red state of the new tests."""
    kwargs = dict(name_vi="Thành phố Thử", name_en="Test City", aliases=("thanh pho thu",),
                  districts=FAKE_DISTRICTS, data_dir=str(tmp_path), files=fake_files(tmp_path))
    if with_extras:
        kwargs.update(FAKE_EXTRAS)
    cities.register_city(FAKE, **kwargs)


def unregister_fake(cities):
    cities.CITIES.pop(FAKE, None)
    try:
        from geo import locations
        locations.reload()
    except Exception:
        pass


def fold(value):
    text = unicodedata.normalize("NFD", str(value or ""))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d").replace("Đ", "D").lower()


def dn_words(district_names=DN_DISTRICTS):
    """Every Da Nang place spelling the 2b/2c files must stop writing in code: four spellings
    of each district, neighbour place and city name (as .coord/multicity2/inv_count.py), plus
    the catalogue origin tag."""
    words = set()
    for name in tuple(district_names) + DN_NEIGHBOURS + ("Đà Nẵng",):
        plain = fold(name)
        words.update({name, name.lower(), plain, plain.replace(" ", "_"), plain.replace(" ", "")})
    words.update({"Da Nang", DN_WARD_ORIGIN})
    words.discard("")
    assert len(words) >= 30, words
    return words


def fake_words():
    words = set()
    for name in FAKE_DISTRICTS:
        words.update({name, fold(name)})
    return words


def dn_district_words():
    """Only the Da Nang district spellings (for checking outputs of the made-up city)."""
    words = set()
    for name in DN_DISTRICTS:
        plain = fold(name)
        words.update({name, plain, plain.replace(" ", "_")})
    return words


def leaked(value):
    """Da Nang district names found anywhere inside a (nested) output value."""
    text = json.dumps(value, ensure_ascii=False, default=str)
    return sorted(w for w in dn_district_words() if w in text)


# ---------------------------------------------------------------- source scanner
def _docstring_starts(tree):
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                found.add((body[0].value.lineno, body[0].value.col_offset))
    return found


def _main_block_lines(tree):
    """Lines of a module-level ``if __name__ == "__main__":`` demo block (not product code)."""
    lines = set()
    for node in tree.body:
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare) \
                and isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__":
            lines.update(range(node.lineno, node.end_lineno + 1))
    return lines


def py_code_strings(path):
    """(line, text) of every string literal in a .py file except docstrings and the
    ``if __name__ == "__main__"`` demo block. Comments are not string tokens, so they never
    count. f-string pieces (Python 3.12+) are included."""
    source = Path(path).read_text(encoding="utf-8")
    tree = ast.parse(source)
    docs = _docstring_starts(tree)
    demo = _main_block_lines(tree)
    middle = getattr(tokenize, "FSTRING_MIDDLE", None)
    out = []
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.start[0] in demo:
            continue
        if tok.type == tokenize.STRING and tok.start not in docs:
            out.append((tok.start[0], tok.string))
        elif middle is not None and tok.type == middle:
            out.append((tok.start[0], tok.string))
    assert out, f"no string literal read from {path}: scanner broken"
    return out


def js_code_text(path):
    """JS source with // and /* */ comments removed (strings kept)."""
    src = Path(path).read_text(encoding="utf-8")
    out, i, n, quote = [], 0, len(src), None
    while i < n:
        ch = src[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in "'\"`":
            quote = ch
            out.append(ch)
            i += 1
            continue
        if src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _contains(word, text):
    if not word.isascii():
        return word.lower() in text.lower()
    return re.search(r"(?<![a-z0-9])" + re.escape(word.lower()) + r"(?![a-z0-9])", text.lower()) is not None


def hits_in(path, words):
    """[(file, line, word)] for every Da Nang spelling written in code (not comments/docstrings)."""
    path = Path(path)
    found = []
    if path.suffix == ".py":
        for line, text in py_code_strings(path):
            found += [(path.name, line, w) for w in words if _contains(w, text)]
    else:
        text = js_code_text(path)
        for w in words:
            for m in re.finditer(re.escape(w), text):
                found.append((path.name, text.count("\n", 0, m.start()) + 1, w))
    return found
