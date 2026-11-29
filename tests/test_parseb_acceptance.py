"""PARSEB (việc B kế hoạch parser): điểm nổi bật đúng nghĩa. Opus viết 15/11/2026.

Đặc tả: .coord/parser-amen-hl/SPEC-B.md. Người code KHÔNG sửa tệp này hay tests/fixtures/parseb_*.json.
Mọi tin là tin thật (SĐT đã che), văn bản lấy từ tests/fixtures/parsea_holdout.json + parsea_traps.json:
  tests/fixtures/parseb_legacy.json  điểm nổi bật + tiện ích main 071cf797 trả cho 88 tin có điểm nổi bật
                                     (trạng thái CŨ của tin đã lưu: di cư, khớp khách trước/sau)
  tests/fixtures/parseb_cases.json   ca theo quyết định 15/11 + câu trả lời AI GIẢ cho hợp đồng trường AI
Phần cần AI thật KHÔNG nằm ở đây: tests/live_parseb_ai_measure.py (chạy tay, ngưỡng ghi trong SPEC-B mục 7).
Ngưỡng đặt TRƯỚC khi có code: 0 nhãn tiện ích (mã đã có trong amenities) còn trong điểm nổi bật; 0 nhãn tiện ích
bị phủ định / chỉ ở xung quanh; nhãn đúng nghĩa cũ không mất; trúng từ khoá khách không tụt ở tin nào.
Chạy CHỈ bằng pytest:  python -m pytest tests/test_parseb_acceptance.py -q
"""
import json
import os
import re
import sys
import time
from contextlib import closing
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_INTAKE2 = _ROOT / "tests" / "acceptance" / "intake2"
if str(_INTAKE2) not in sys.path:
    sys.path.insert(0, str(_INTAKE2))
os.environ["LISTING_AI"] = "0"

from test_intake2 import IntakeCase  # noqa: E402,F401  (cùng cách nạp như parsea: DB tạm của conftest)
from core import config  # noqa: E402
from db import listing_rules  # noqa: E402
from intake import parser as listing_parser  # noqa: E402
from listings import listing_codes  # noqa: E402

_FIX = _ROOT / "tests" / "fixtures"


def _load(name):
    return json.loads((_FIX / name).read_text(encoding="utf-8"))


TEXT = {}
for _name in ("parsea_holdout.json", "parsea_traps.json"):
    for _x in _load(_name)["items"]:
        TEXT[_x["id"]] = _x["text"]
HOLD_IDS = [x["id"] for x in _load("parsea_holdout.json")["items"]]
TRAPS = _load("parsea_traps.json")["items"]
LEGACY = _load("parseb_legacy.json")["items"]
CASES = _load("parseb_cases.json")
FROZEN = _load("parsea_frozen.json")

# Quyết định 15/11 (2): bảng nhãn -> mã tiện ích. "Sân tennis" KHÔNG có mã, ở lại điểm nổi bật.
TABLE = {
    "Hồ bơi vô cực": "pool", "Hồ bơi": "pool", "Phòng gym": "gym", "Spa": "spa_sauna", "Khu BBQ": "bbq",
    "Có thang máy": "elevator", "Chỗ đậu ô tô": "parking", "An ninh 24/7": "security",
    "Sân thượng": "rooftop_terrace", "Ban công rộng": "balcony",
}
MAX_ITEMS = 6
MAX_LEN = 40


def _fold(text):
    import unicodedata
    text = unicodedata.normalize("NFD", str(text or "").lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn").replace("đ", "d").strip()


def _need(name):
    fn = getattr(listing_rules, name, None)
    if fn is None:
        raise AssertionError(f"thiếu listing_rules.{name} (SPEC-B mục 3)")
    return fn


_PARSE_CACHE = {}


def fields_of(pid):
    if pid not in _PARSE_CACHE:
        _PARSE_CACHE[pid] = listing_parser.parse_listing(TEXT[pid])["fields"]
    return _PARSE_CACHE[pid]


def hl_of(pid):
    return list(fields_of(pid).get("highlights") or [])


# ============================================================================================
# B1. Bảng nhãn -> mã và hàm bỏ nhãn trùng (hàm chung, thuần)
# ============================================================================================
def test_b1_label_to_code_table_is_the_decided_ten_rows():
    table = getattr(listing_rules, "HIGHLIGHT_AMENITY_CODES", None)
    assert table is not None, "thiếu listing_rules.HIGHLIGHT_AMENITY_CODES"
    assert dict(table) == TABLE
    assert set(TABLE.values()) <= set(listing_codes.codes("amenities"))


def test_b1_highlight_amenity_code_reads_table_and_catalog_labels():
    code_of = _need("highlight_amenity_code")
    for label, code in TABLE.items():
        assert code_of(label) == code, label
        assert code_of(label.upper()) == code, "không phân biệt hoa thường"
        assert code_of("  " + label.lower() + " ") == code
    for code in ("gym", "elevator", "pool", "parking"):          # nhãn vi/en của danh mục 18 mã cũng là tiện ích
        assert code_of(listing_codes.label("amenities", code, "vi")) == code
        assert code_of(listing_codes.label("amenities", code, "en")) == code
    for label in ("Sân tennis", "Gần biển", "View biển", "Khu yên tĩnh", "Mới renovate", "", None):
        assert code_of(label) is None, label


def test_b1_drop_amenity_highlights_only_drops_codes_already_in_amenities():
    drop = _need("drop_amenity_highlights")
    src = ["Hồ bơi", "Sân tennis", "Gần biển", "Phòng gym", "Hồ bơi vô cực"]
    keep = list(src)
    assert drop(src, ["pool"]) == ["Sân tennis", "Gần biển", "Phòng gym"]
    assert src == keep, "không được sửa danh sách đầu vào"
    assert drop(src, ["Hồ bơi", "Gym"]) == ["Sân tennis", "Gần biển"], "amenities có thể là nhãn vi/en"
    assert drop(src, []) == src and drop(src, None) == src
    assert drop([], ["pool"]) == [] and drop(None, ["pool"]) == []


# ============================================================================================
# B2. parse_listing (không AI): 0 nhãn tiện ích trùng, chặn phủ định / xung quanh, giữ nhãn đúng nghĩa
# ============================================================================================
def test_b2_no_label_whose_code_is_in_amenities_on_348_posts():
    bad = []
    for pid in TEXT:
        f = fields_of(pid)
        am = set(f.get("amenities") or [])
        bad += [(pid, x) for x in f.get("highlights") or [] if TABLE.get(x) in am]
    assert bad == [], f"{len(bad)} nhãn tiện ích còn trong điểm nổi bật (main: 44 nhãn / 34 tin)"


def test_b2_negated_or_nearby_amenity_never_becomes_a_highlight():
    leaks = []
    for item in TRAPS:
        hls = hl_of(item["id"])
        for trap in item["traps"]:
            if trap["expected_present"]:
                continue
            labels = [lab for lab, code in TABLE.items() if code == trap["code"]]
            leaks += [(item["id"], trap["type"], lab) for lab in labels if lab in hls]
    assert leaks == [], f"{len(leaks)} nhãn tiện ích từ chữ phủ định/gần (main: 11, đều 'Phòng gym')"


def test_b2_surroundings_and_business_type_are_not_highlights():
    for case in CASES["surroundings"]:
        assert case["label"] not in hl_of(case["id"]), case


def test_b2_true_selling_points_from_the_old_table_are_kept():
    lost = []
    for pid, old in LEGACY.items():
        want = [x for x in old["highlights"] if x not in TABLE and x not in CASES["not_asserted_labels"]]
        got = hl_of(pid)
        lost += [(pid, x) for x in want if x not in got]
    assert lost == [], f"{len(lost)} nhãn đúng nghĩa bị mất"


def test_b2_tennis_court_stays_and_the_pool_moves_to_amenities():
    pid = CASES["tennis"]["id"]
    f = fields_of(pid)
    assert "pool" in (f.get("amenities") or []), "tiền đề: bài có hồ bơi (việc A)"
    assert "Sân tennis" in hl_of(pid)
    assert not {"Hồ bơi", "Hồ bơi vô cực"} & set(hl_of(pid))


def test_b2_every_parser_output_respects_cap_and_length():
    for pid in TEXT:
        hls = hl_of(pid)
        assert len(hls) <= MAX_ITEMS and all(isinstance(x, str) and 0 < len(x) <= MAX_LEN for x in hls), (pid, hls)


# ============================================================================================
# B3. Trường "highlights" trong CÙNG lần gọi listing_ai (AI GIẢ; không gọi mạng)
# ============================================================================================
@pytest.fixture
def fake_ai(monkeypatch):
    from ai import listing_ai
    state = {"answer": None}

    def install(text, items):
        rule = listing_parser.parse_listing(listing_ai.evidence_text(text))["fields"]
        if items is None:
            state["answer"] = None
        else:
            ans = {f: rule.get(f) for f in listing_ai._AI_FIELDS}
            ans["highlights"] = items
            state["answer"] = ans
        listing_ai._CACHE.clear()
        return rule

    monkeypatch.setattr(listing_ai, "_call_model", lambda text, **kw: state["answer"])
    listing_ai._CACHE.clear()
    yield install
    listing_ai._CACHE.clear()


def _read(text):
    from ai import listing_ai
    return listing_ai.read_listing(text)["fields"]


def _check_shape(hls):
    assert len(hls) <= MAX_ITEMS, hls
    for x in hls:
        assert isinstance(x, str) and 0 < len(x) <= MAX_LEN, x
        assert not re.search(r"\d{9,}", x), x


@pytest.mark.parametrize("name", ["grounding", "negated", "fees_included", "dragon_bridge"])
def test_b3_ai_items_kept_or_dropped_by_the_rules(fake_ai, name):
    case = CASES["ai"][name]
    text = TEXT[case["id"]]
    for quote in case.get("precondition_absent", []):
        assert quote.lower() not in text.lower(), "tiền đề: câu này không có trong bài"
    for quote in case.get("precondition_present", []):
        assert quote in text, "tiền đề: câu này có trong bài"
    fake_ai(text, case["fake_items"])
    f = _read(text)
    hls = list(f.get("highlights") or [])
    for code in case.get("precondition_amenities", []):
        assert code in (f.get("amenities") or []), "tiền đề: tiện ích tự đọc (việc A)"
    for vi in case["kept"]:
        assert vi in hls, (name, vi, hls)
    for vi in case["dropped"]:
        assert vi not in hls, (name, vi, case["why"].get(vi), hls)
    _check_shape(hls)


def test_b3_precondition_repeat_reader_sees_bedrooms():
    assert listing_rules.highlight_repeats_field("1 phòng ngủ") == "bedrooms"


def _plain_lines(text, n):
    """Real lines of the post with no digits, no negation, no amenity, no repeated field (generic grounded quotes)."""
    out = []
    for line in re.split(r"[\n.,;!|]+", text):
        s = re.sub(r"^[^\w]+", "", line.strip()).strip()
        if not 10 <= len(s) <= 100 or re.search(r"\d", s):
            continue
        if re.search(r"(?i)\b(?:no|not|without|khong|ko|chua)\b", _fold(s)):
            continue
        if (listing_rules.auto_amenities(s) or listing_rules.highlight_repeats_field(s)
                or listing_parser.parse_highlights(s)):
            continue
        out.append(s)
        if len(out) == n:
            break
    return out


def test_b3_rule_labels_first_no_duplicate_and_cap_six(fake_ai):
    pid = CASES["ai"]["cap"]["id"]
    text = TEXT[pid]
    rule_only = hl_of(pid)
    assert 1 <= len(rule_only) <= 4, ("tiền đề: bài có 1-4 nhãn bảng sau B", rule_only)
    near_sea = re.search(r"(?i)g[ầa]n\s+bi[ểe]n", text)
    assert near_sea, "tiền đề: bài ghi 'gần biển'"
    lines = _plain_lines(text, 5)
    assert len(lines) >= 4, ("tiền đề: đủ 4 đoạn thật làm câu chứng cứ", lines)
    assert len(rule_only) + len(lines) > MAX_ITEMS, ("tiền đề: đủ ứng viên vượt trần", rule_only, lines)
    items = [{"vi": "Gần biển", "quote": near_sea.group(0)}]
    items += [{"vi": "Điểm riêng " + "ABCDE"[i], "quote": q} for i, q in enumerate(lines)]
    fake_ai(text, items)
    hls = list(_read(text).get("highlights") or [])
    # PARSEB R5 (16/11): nhãn bảng vẫn đứng trước, trừ nhãn CHUNG CHUNG ("Vị trí trung tâm"...) nhường chỗ
    # cho mục AI cụ thể khi đầy trần (đo: 26/265 mục AI đúng bị cắt, khôi phục 20)
    specific = [x for x in rule_only if listing_rules._hl_key(listing_rules._hl_fold(x)) not in listing_rules._HL_GENERIC_RULE]
    assert all(x in hls for x in specific), ("nhãn bảng cụ thể (có bản dịch sẵn) vẫn còn", specific, hls)
    assert [_fold(x) for x in hls].count("gan bien") == 1, hls
    assert len(hls) == MAX_ITEMS, ("trần 6 mục, đủ ứng viên thì lấp đủ", hls)
    _check_shape(hls)


def test_b3_ai_blocked_by_budget_falls_back_to_parser(fake_ai):
    from ai import listing_ai
    pid = CASES["ai"]["grounding"]["id"]
    text = TEXT[pid]
    fake_ai(text, None)
    assert _read(text).get("highlights") == listing_parser.parse_listing(
        listing_ai.evidence_text(text))["fields"].get("highlights")


@pytest.mark.parametrize("bad", ["Gần biển", [1, None, {"vi": None, "quote": 3}, {"vi": "x"}], {"vi": "a"}])
def test_b3_malformed_ai_highlights_are_ignored(fake_ai, bad):
    from ai import listing_ai
    pid = CASES["ai"]["cap"]["id"]
    text = TEXT[pid]
    fake_ai(text, bad)
    assert _read(text).get("highlights") == listing_parser.parse_listing(
        listing_ai.evidence_text(text))["fields"].get("highlights")


def test_b3_prompt_asks_for_highlights_with_quote_and_keeps_security_rule():
    prompt = (_ROOT / "data" / "listing_ai_prompt.txt").read_text(encoding="utf-8")
    assert '"highlights"' in prompt and '"quote"' in prompt and '"vi"' in prompt
    assert "BẢO MẬT" in prompt and "<listing_post>" in prompt
    src = (_ROOT / "ai" / "listing_ai.py").read_text(encoding="utf-8")
    m = re.search(r'"max_tokens":\s*(\d+)', src)
    assert m and int(m.group(1)) >= 2000, "đầu ra đo 15/11: p90 809, max 1175 token; thêm điểm nổi bật cần chỗ"


# ============================================================================================
# B4. Khớp khách: từ khoá khách đọc cả amenities; trúng từ khoá không tụt; cảnh báo/làm giàu không sai
# ============================================================================================
def _listing_dict(highlights, amenities):
    return {"id": "x", "parsed": {"highlights": list(highlights or []), "amenities": list(amenities or [])}}


KEYWORDS = sorted({_fold(x) for x in TABLE} | {"gan bien", "khu yen tinh", "view song", "view bien", "san tennis"})


def test_b4_keyword_hits_read_amenity_codes():
    from db import matching
    assert matching._keyword_hits(_listing_dict([], ["pool"]), ["ho boi"]) == 1
    assert matching._keyword_hits(_listing_dict([], ["gym"]), ["phong gym"]) == 1
    assert matching._keyword_hits(_listing_dict([], ["elevator"]), ["co thang may"]) == 1
    assert matching._keyword_hits(_listing_dict(["Hồ bơi"], []), ["ho boi"]) == 1, "nhãn tay cũ vẫn trúng"
    assert matching._keyword_hits(_listing_dict(["Gần biển"], ["pool"]), ["phong gym"]) == 0


def test_b4_keyword_hits_never_shrink_after_dropping_duplicate_labels():
    from db import matching
    drop = _need("drop_amenity_highlights")
    lost, wrong_gain = [], []
    for pid, old in LEGACY.items():
        before = _listing_dict(old["highlights"], old["amenities"])
        after = _listing_dict(drop(old["highlights"], old["amenities"]), old["amenities"])
        for k in KEYWORDS:
            b, a = matching._keyword_hits(before, [k]), matching._keyword_hits(after, [k])
            if b and not a:
                lost.append((pid, k))
            if a and not b:
                codes = {c for lab, c in TABLE.items() if _fold(lab) == k}
                if not codes & set(old["amenities"]):
                    wrong_gain.append((pid, k))
    assert lost == [], f"{len(lost)} lần tin mất trúng từ khoá khách"
    assert wrong_gain == [], "tin chỉ được trúng thêm khi có đúng mã tiện ích"


@pytest.fixture
def match_db(tmp_path, monkeypatch):
    import db
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "parseb.db"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://example.test")
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 0)
    db.init_db()
    db.get_or_create_broker(BROKER, "pb", "PB")
    db.set_tier(BROKER, "pro")
    return db


BROKER = 8151
DAY = 86400
BASE = {"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà", "primary_phone": "0901234567",
        "area_m2": 70, "furnishing": "full", "pet_friendly": True}


def _mk(db, extra, days=0, status="submitted"):
    from db.core import connect
    data = dict(BASE)
    data.update(extra)
    lid = db.create_listing(BROKER, status=status, parsed=data, raw_text="", photo_file_ids=["p0"])
    now = time.time()
    with closing(connect()) as conn:
        conn.execute("UPDATE tg_listings SET created_at = ?, updated_at = ?, confirmed_at = ? WHERE id = ?",
                     (now - days * DAY, now - days * DAY, now - days * DAY, lid))
        conn.commit()
    return lid


def _client(db):
    cid = db.create_client(BROKER, name="Lan", requirements={"bedrooms": 2, "district": "Sơn Trà",
                                                            "min_price": 10_000_000, "max_price": 20_000_000})
    return db.get_client(cid)


def test_b4_pool_amenity_listing_wins_the_tie_and_scores_do_not_move(match_db):
    from db import matching
    db = match_db
    plain = _mk(db, {}, days=1)
    pool = _mk(db, {"amenities": ["pool"]}, days=2)
    client = _client(db)
    base = matching.client_matches(BROKER, client)
    kw = matching.client_matches(BROKER, client, keywords=["ho boi"])
    assert [i["listing"]["id"] for i in kw["items"]][0] == pool
    assert sorted(i["score"] for i in base["items"]) == sorted(i["score"] for i in kw["items"])
    assert {i["listing"]["id"] for i in base["items"]} == {plain, pool}


def test_b4_enrich_options_skip_labels_whose_code_is_in_amenities():
    from broker_clients import feat_clients
    opts = feat_clients._enrich_missing(_listing_dict([], ["pool", "gym"]))
    assert not {"Hồ bơi", "Hồ bơi vô cực", "Phòng gym"} & set(opts), "không ghi ngược nhãn trùng"
    assert {"Sân tennis", "Gần biển", "Khu BBQ"} <= set(opts)


def test_b4_enrichment_warning_counts_amenities_as_having_the_keyword(match_db):
    from broker_clients import feat_clients
    db = match_db
    for d in range(3):
        _mk(db, {"amenities": ["pool"]}, days=d)
    warns = feat_clients._enrichment_warnings(BROKER, {}, ["Hồ bơi"])
    assert not [w for w in warns if w[0] == "Hồ bơi"], warns
    warns = feat_clients._enrichment_warnings(BROKER, {}, ["Sân tennis"])
    assert [w for w in warns if w[0] == "Sân tennis"], "cảnh báo thật vẫn còn"


# ============================================================================================
# B5. Sửa tay (bot = web qua edit_listing_field): nhãn có mã đã nằm trong amenities không được lưu
# ============================================================================================
def test_b5_typed_highlight_duplicate_is_dropped_with_a_notice(match_db):
    db = match_db
    lid = _mk(db, {"amenities": ["pool"], "highlights": ["Gần biển"]})
    res = listing_rules.edit_listing_field(BROKER, lid, "highlights", ["Hồ bơi", "Sân tennis", "Gần biển"],
                                           source="broker")
    assert res.get("ok"), res
    assert db.get_listing(lid)["parsed"]["highlights"] == ["Sân tennis", "Gần biển"]
    assert "Tiện ích" in (res.get("notice_vi") or ""), "môi giới được báo vì sao một mục không lưu"


def test_b5_adding_an_amenity_prunes_the_old_label(match_db):
    db = match_db
    lid = _mk(db, {"amenities": ["pool"], "highlights": ["Phòng gym", "Gần biển"]})
    res = listing_rules.edit_listing_field(BROKER, lid, "amenities", ["pool", "gym"], source="broker")
    assert res.get("ok"), res
    assert db.get_listing(lid)["parsed"]["highlights"] == ["Gần biển"]


# ============================================================================================
# B6. Di cư một lần cho tin đã lưu: xem trước, áp, chạy lại không đổi; giữ mốc thời gian và bản dịch
# ============================================================================================
def _stamps(db, lid):
    from db.core import connect
    with closing(connect()) as conn:
        row = conn.execute("SELECT status, created_at, updated_at, confirmed_at FROM tg_listings WHERE id = ?",
                           (lid,)).fetchone()
    return tuple(row)


def test_b6_migration_dry_run_apply_and_idempotent(match_db):
    db = match_db
    migrate = _need("dedupe_stored_highlights")
    drop = _need("drop_amenity_highlights")
    ids = {}
    for n, (pid, old) in enumerate(sorted(LEGACY.items())):
        ids[pid] = _mk(db, {"highlights": old["highlights"], "amenities": old["amenities"]}, days=n % 20)
    want_changed = sum(1 for old in LEGACY.values() if drop(old["highlights"], old["amenities"]) != old["highlights"])
    assert want_changed == CASES["legacy_duplicates"], "tiền đề: số tin có nhãn trùng ở main"
    stamps = {lid: _stamps(db, lid) for lid in ids.values()}
    preview = migrate(dry_run=True)
    assert preview["changed"] == want_changed and preview["checked"] >= len(ids)
    assert all(db.get_listing(ids[p])["parsed"]["highlights"] == o["highlights"] for p, o in LEGACY.items())
    done = migrate()
    assert done["changed"] == want_changed
    for pid, old in LEGACY.items():
        lid = ids[pid]
        assert db.get_listing(lid)["parsed"]["highlights"] == drop(old["highlights"], old["amenities"]), pid
        assert db.get_listing(lid)["parsed"].get("amenities") == old["amenities"], "không đụng tiện ích"
        assert _stamps(db, lid) == stamps[lid], "không đổi trạng thái/mốc thời gian (độ mới khi khớp khách)"
    assert migrate()["changed"] == 0


def test_b6_migration_keeps_the_stored_translation_usable(match_db):
    from db import translations
    db = match_db
    migrate = _need("dedupe_stored_highlights")
    case = CASES["translation"]
    lid = _mk(db, {"highlights": case["highlights"], "amenities": case["amenities"]})
    source = translations.public_source_content(db.get_listing(lid))
    assert translations.save_content_translation(lid, "en", source, {"description": "",
                                                                     "highlights": case["en"]})
    assert translations.stored_highlight_map(lid, "en") == dict(zip(case["highlights"], case["en"]))
    migrate()
    assert translations.stored_highlight_map(lid, "en") == case["after_en_map"]


# ============================================================================================
# R. Chặn hồi quy
# ============================================================================================
def test_r1_other_parse_fields_unchanged_on_holdout():
    import hashlib
    # LO2RED 29/11: 13 posts changed by STREETGATE (Khanh approved) are listed one by one, with the decision, in
    # tests/parse_frozen_approved.py; only their learned district may differ from the frozen hash.
    from parse_frozen_approved import frozen_view
    excluded = set(FROZEN["excluded"])
    assert "highlights" in excluded
    changed = []
    for pid in HOLD_IDS:
        r = listing_parser.parse_listing(TEXT[pid])
        view = frozen_view(pid, r, excluded)
        blob = json.dumps(list(view), ensure_ascii=False, sort_keys=True, default=str) if view else ""
        if hashlib.sha1(blob.encode("utf8")).hexdigest() != FROZEN["sha1"][pid]:
            changed.append(pid)
    assert changed == [], f"{len(changed)} tin đổi trường ngoài điểm nổi bật/tiện ích"


def test_r2_fixture_texts_have_no_phone_runs():
    def strings(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from strings(v)
        elif isinstance(node, list):
            for v in node:
                yield from strings(v)
        elif isinstance(node, str) and not re.fullmatch(r"[\w:]+", node):
            yield node
    blob = " ".join(list(strings(CASES)) + list(strings(LEGACY)))
    blob = re.sub(r"[A-Za-z]+:\d+", " ", blob)  # mã tin (grp:..., tg:...) không phải SĐT
    assert not re.search(r"\d[\d .-]{7,}\d", blob), "số điện thoại lọt vào fixture"


def test_r3_score_weight_unchanged_three_points_six_items():
    from core import schema
    assert schema.COMMON_SCHEMA["highlights"][2] == 3 and schema.HIGHLIGHT_POINT_PER_ITEM == 0.5


def test_r5_same_idea_written_twice_collapses_and_generic_rule_label_yields():
    f = listing_rules.highlight_same_idea
    assert f("Khu yên tĩnh", "Khu vực yên tĩnh") and f("Gần biển", "Gần biển Mỹ Khê")
    assert f("Mới 100%", "Nhà mới 100%") and f("Giá thương lượng", "Giá có thương lượng")
    assert not f("Mới 100%", "Nội thất mới 100%") and not f("View biển", "Gần biển")
    assert not f("Vào ở ngay", "Nhận khách nước ngoài") and not f("Thoáng mát", "Ban công thoáng mát")
    text = "Khu vực yên tĩnh. Nhận khách nước ngoài. Vào ở ngay. Giá thương lượng. Kiệt ô tô. Có phòng thờ. Sân vườn."
    rule = ["Khu yên tĩnh", "Vị trí trung tâm", "Thoáng mát", "Gần chợ", "Gần biển"]
    items = [{"vi": "Khu vực yên tĩnh", "quote": "Khu vực yên tĩnh"},
             {"vi": "Nhận khách nước ngoài", "quote": "Nhận khách nước ngoài"},
             {"vi": "Vào ở ngay", "quote": "Vào ở ngay"},
             {"vi": "Giá thương lượng", "quote": "Giá thương lượng"}]
    out = listing_rules.merge_ai_highlights(rule, items, text)
    assert len(out) == MAX_ITEMS and [_fold(x) for x in out].count("khu yen tinh") == 1, out
    assert {"Nhận khách nước ngoài", "Vào ở ngay", "Giá thương lượng"} <= set(out), out
