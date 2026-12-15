"""MARKETAI 12/12 — test chấp nhận (Opus viết; Codex không sửa tệp này).

Đặc tả: .coord/market-ai-12-12/spec.md mục «Cổng kiểm» 1–7; giao diện hàm: .coord/market-ai-12-12/contract.md.
Không gọi mạng: `ai_reader._post` bị thay bằng API giả, `urllib.request.urlopen` bị chặn làm lưới an toàn.
Mọi bài, tên, SĐT, email, link dưới đây là GIẢ. Dữ liệu đo thật (`.coord/market-ai-12-12/data/`) không commit;
thiếu tệp thì nhóm 1–2 skip có lý do.

Import `db.market.ai_reader` ở đầu tệp CÓ CHỦ Ý: thiếu module thì cả tệp đỏ (không importorskip).
"""
import copy
import hashlib
import importlib.util
import json
import logging
import os
import re
import sqlite3
import subprocess
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import market_build_fixture as BF  # noqa: E402

from db.market import ai_reader  # noqa: E402  (đỏ khi chưa có module — đúng ý)
from db.market import build as market_build  # noqa: E402
from db.market import reader  # noqa: E402

DATA = os.path.join(ROOT, ".coord", "market-ai-12-12", "data")
OLD_COMMIT = "ba19c8ab"          # HEAD trước khi sửa reader.py (regex pets cũ)
UTC = timezone.utc
VN = timezone(timedelta(hours=7))
NOW = BF.NOW                     # 30/11/2026 04:40 VN -> data_day 29/11, cửa sổ 35 ngày 26/10..29/11
SPEC_TABLES = {"ai_fields", "ai_posts", "ai_spend", "ai_runs"}


# ------------------------------------------------------------------ lưới an toàn + biến môi trường

@pytest.fixture(autouse=True)
def _no_network_clean_env(monkeypatch):
    def _blocked(*a, **k):
        raise AssertionError("test MARKETAI không được gọi mạng (urlopen bị chặn)")
    monkeypatch.setattr(urllib.request, "urlopen", _blocked)
    for k in ("MARKET_AI_ENABLED", "MARKET_AI_DAILY_USD", "MARKET_AI_MONTHLY_USD", "MARKET_AI_FIELDS"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-khong-that")


def _load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _need(*names):
    missing = [n for n in names if not os.path.isfile(os.path.join(DATA, n))]
    if missing:
        pytest.skip(f"thiếu dữ liệu đo {missing} trong {DATA} (không commit, chỉ có ở máy điều phối)")


# ================================================================== NHÓM 1 — chủ đề thú cưng (reader.py giữ nguyên HEAD)

@pytest.fixture(scope="module")
def old_reader(tmp_path_factory):
    try:
        src = subprocess.run(["git", "show", f"{OLD_COMMIT}:db/market/reader.py"], cwd=ROOT,
                             capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        pytest.skip(f"không lấy được reader.py bản {OLD_COMMIT} qua git: {e}")
    p = tmp_path_factory.mktemp("old_reader") / "reader_old_ba19.py"
    p.write_bytes(src)
    spec = importlib.util.spec_from_file_location("reader_old_ba19", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def renter_posts():
    _need("bai_khach.jsonl", "nhan_bai_khach.jsonl")
    posts = {o["id"]: o["text"] for o in _load_jsonl(os.path.join(DATA, "bai_khach.jsonl"))}
    labels = {o["id"]: o for o in _load_jsonl(os.path.join(DATA, "nhan_bai_khach.jsonl"))}
    rows = [(posts[i], bool(labels[i]["pets"])) for i in labels if labels[i].get("is_renter") is True and i in posts]
    assert len(rows) == 186, f"đặc tả đo trên 186 bài is_renter=true, dữ liệu có {len(rows)}"
    return rows


def test_g1_pets_duong_that_recall_precision(renter_posts):
    """Ghim chất lượng đường đếm thật: topics_in(text, "demand") (_PET_STRICT + _PET_NEG), không phải regex TOPICS
    «pets» (regex chết). Đo HEAD ba19c8ab 12/12: TP 22, FP 4, FN 1 -> P 0,85, R 0,96."""
    tp = fp = fn = 0
    for text, lab in renter_posts:
        got = "pets" in reader.topics_in(text, "demand")
        tp += got and lab
        fp += got and not lab
        fn += (not got) and lab
    assert tp + fn == 23, f"nhãn pets=true phải là 23 bài, thấy {tp + fn}"
    recall = tp / (tp + fn)
    precision = tp / (tp + fp) if tp + fp else 0.0
    msg = f"TP {tp}, FP {fp}, FN {fn}, precision {precision:.2f}, recall {recall:.2f}"
    assert recall >= 0.90, "recall < 0,90: " + msg
    assert precision >= 0.80, "precision < 0,80: " + msg


def test_g1_chu_de_khac_khong_doi(old_reader, renter_posts):
    for tid, _l, _g, pattern in old_reader.TOPICS:
        if tid != "pets":
            assert reader._RX[tid].pattern == pattern, f"regex chủ đề {tid} bị đổi"
    assert reader._PET_NEG.pattern == old_reader._PET_NEG.pattern, "_PET_NEG bị đổi"
    assert reader.TOPIC_IDS == old_reader.TOPIC_IDS
    texts = [t for t, _ in renter_posts]
    tin = os.path.join(DATA, "tin.jsonl")
    if os.path.isfile(tin):
        texts += [o["text"] for o in _load_jsonl(tin)]
    diff = []
    for t in texts:
        for side in ("demand", "supply"):
            a = old_reader.topics_in(t, side) - {"pets"}
            b = reader.topics_in(t, side) - {"pets"}
            if a != b:
                diff.append((side, sorted(a ^ b), t[:60]))
    assert not diff, f"{len(diff)} bài đổi chủ đề khác pets, ví dụ {diff[:3]}"


# ================================================================== NHÓM 2 — mask

LINK_SUBSTR = ("http", "www.", "zalo.me", "wa.me", "fb.com", "facebook.com", "m.me/")
EMAIL = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
# PIIMASK 12/12 (điều phối chốt): «còn SĐT» = số ĐÚNG DẠNG điện thoại VN, không còn tiêu chí «≥ 9 chữ số».
# Bắt đầu 0 / 84 / +84, rồi di động 9 chữ số đầu 3/5/7/8/9 hoặc cố định 10 chữ số đầu 2; dấu phân cách
# giữa các nhóm số: cách, chấm, phẩy, gạch, phẩy+cách. Cùng định nghĩa với tests/test_pii_mask_12_12.py.
_SEP = r"(?:, |[ .,\-])"
_RUN = re.compile(r"(?<!\d)\d+(?:" + _SEP + r"\d+)*(?!\d)")
_VN_PHONE = re.compile(r"(?:0|84)(?:[35789]\d{8}|2\d{9})")


def vn_phones(text):
    """Các SĐT dạng VN: một khúc liền các nhóm số (tách bởi dấu phân cách) ghép lại đúng dạng."""
    found = []
    for m in _RUN.finditer(text):
        toks = re.split(_SEP, m.group(0))
        for i in range(len(toks)):
            for j in range(i + 1, len(toks) + 1):
                if _VN_PHONE.fullmatch("".join(toks[i:j])):
                    found.append(" ".join(toks[i:j]))
    return found


RUN = re.compile(r"(?<!\d)\d(?:[ .\-]?\d)+(?!\d)")           # dãy số, chen tối đa 1 dấu cách/chấm/gạch
G3 = re.compile(r"\d{1,3}(?:[.,]\d{3})+")                    # giá nhóm-3: 12.000.000 / 8,500,000


def long_runs(text):
    """Tiêu chí cũ «dãy ≥ 9 chữ số không phải giá nhóm-3». Nhóm 2 thôi dùng (PIIMASK 12/12);
    giữ lại vì nhóm 5 (test_g5_payload) còn gọi — nhóm đó không thuộc phạm vi sửa lượt này."""
    out = []
    for m in RUN.finditer(text):
        s = m.group(0)
        if sum(ch.isdigit() for ch in s) < 9:
            continue
        if all(G3.fullmatch(tok) for tok in re.split(r"[ \-]", s)):
            continue
        out.append(s)
    return out


def leaks(text):
    low = text.lower()
    bad = [s for s in LINK_SUBSTR if s in low]
    bad += EMAIL.findall(text)
    bad += vn_phones(text)
    return bad


@pytest.fixture(scope="module")
def tin300():
    _need("tin.jsonl")
    rows = _load_jsonl(os.path.join(DATA, "tin.jsonl"))
    assert len(rows) >= 290
    return rows


def test_g2_300_tin_khong_con_sdt_link_email(tin300):
    before = sum(len(vn_phones(o["text"])) for o in tin300)
    links_before = sum(1 for o in tin300 if any(s in o["text"].lower() for s in LINK_SUBSTR))
    emails_before = sum(len(EMAIL.findall(o["text"])) for o in tin300)
    # công cụ không rỗng: dữ liệu thật phải có thứ để che (đo 12/12: 299 SĐT dạng VN, 44 tin có link, 5 email)
    assert before > 0 and links_before > 0 and emails_before > 0, (before, links_before, emails_before)
    bad = []
    for o in tin300:
        m = ai_reader.mask(o["text"])
        found = leaks(m)
        if found:
            bad.append((o["id"], found[:3]))
    assert not bad, f"{len(bad)} tin còn SĐT/link/email sau mask, ví dụ {bad[:5]}"


_LINKISH = re.compile(r"\S*(?:https?://|www\.|zalo\.me|wa\.me|fb\.com|facebook\.com|m\.me/)\S*", re.I)
_KEEP_TOKENS = re.compile(
    r"(?<![\d][ .\-])(?<![\d.,])(?:\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?\s?(?:m2|m²|tr\b|triệu)|\d+ tháng)"
    r"(?![.,]?\d)(?![ .\-]\d)", re.I)


def test_g2_300_tin_giu_nguyen_gia_dien_tich_thoi_han(tin300):
    total = 0
    lost = []
    for o in tin300:
        clean = EMAIL.sub(" ", _LINKISH.sub(" ", o["text"]))
        toks = [m.group(0) for m in _KEEP_TOKENS.finditer(clean)]
        total += len(toks)
        masked = ai_reader.mask(o["text"])
        for tok in set(toks):
            if masked.count(tok) < clean.count(tok):
                lost.append((o["id"], tok))
    assert total > 100, f"công cụ đếm giá/diện tích quá ít ({total}) — kiểm lại regex của test"
    assert not lost, f"{len(lost)} giá/diện tích/thời hạn bị mask đụng vào, ví dụ {lost[:5]}"


PHONE_CASES = [
    "LH 0905 123 456 nhé",
    "Gọi 0905.123.456",
    "Liên hệ +84 905 123 456",
    "WhatsApp 84905123456",
    "Số 090-512-3456",
    "LH0905123456",
    "zalo 0 9 0 5 1 2 3 4 5 6",
    "Giá 12.000.000, 45m2, 2PN, HĐ 6 tháng. LH 0905 123 456",
    "LH 84.905.123.456",
    "LH +84.905.123.456",
    "LH 84,905,123,456",
]


def test_g2_mask_sdt_84_cham_phay_canh_gia():
    m = ai_reader.mask("Giá 12.000.000/tháng, LH 84.905.123.456 hoặc +84.905.123.456 hoặc 84,905,123,456")
    assert "12.000.000" in m, m
    assert m.count("[SĐT]") == 3, m
    assert "905123456" not in re.sub(r"\D", "", m), m


@pytest.mark.parametrize("text", PHONE_CASES)
def test_g2_mask_che_sdt_viet_tay(text):
    m = ai_reader.mask(text)
    assert "[SĐT]" in m, m
    assert "905123456" not in re.sub(r"\D", "", m), m
    assert not vn_phones(m), m


def test_g2_mask_giu_phan_khong_phai_sdt_khi_che():
    m = ai_reader.mask("Giá 12.000.000, 45m2, 2PN, HĐ 6 tháng. LH 0905 123 456")
    for keep in ("12.000.000", "45m2", "2PN", "6 tháng"):
        assert keep in m, (keep, m)
    assert "[SĐT]" in m


@pytest.mark.parametrize("text,gone", [
    ("Email: chunha.thu@gmail.com nhé", "chunha"),
    ("Mail CHUNHA_GIA+1@example.vn", "example"),
])
def test_g2_mask_che_email(text, gone):
    m = ai_reader.mask(text)
    assert "[EMAIL]" in m and "@" not in m and gone.lower() not in m.lower(), m


@pytest.mark.parametrize("text,gone", [
    ("Xem ảnh https://zalo.me/g/abcxyz123", "abcxyz"),
    ("http://example.com/can-ho", "example"),
    ("Web: www.vidugia.com/x", "vidugia"),
    ("zalo.me/0905123456", "0905123456"),
    ("Nhắn wa.me/84905123456", "84905123456"),
    ("fb.com/chunhagia", "chunhagia"),
    ("facebook.com/chunha.gia", "chunha"),
    ("Inbox m.me/chunhagia", "chunhagia"),
])
def test_g2_mask_che_link(text, gone):
    m = ai_reader.mask(text)
    assert gone.lower() not in m.lower(), m
    assert not any(s in m.lower() for s in LINK_SUBSTR), m
    assert "[LINK]" in m or "[SĐT]" in m, m


@pytest.mark.parametrize("text", [
    "Giá 12.000.000 đ/tháng", "Giá 8,500,000 VND", "Giá bán 120.000.000 đồng", "Giá 8tr", "Diện tích 45m2",
    "HĐ 6 tháng", "SĐT đầu 0905 thôi", "5tr5 bao phí", "Căn 2PN view biển", "Cọc 2 tháng, tầng 12",
])
def test_g2_mask_khong_dung_gia_dien_tich_so_ngan(text):
    assert ai_reader.mask(text) == text


# ================================================================== NHÓM 3–5, 7 — bộ đọc AI với API giả

def _phone(i):
    d = f"{(i * 7919 + 1234567) % 100000000:08d}"
    fmt = i % 6
    if fmt == 0:
        return "09" + d
    if fmt == 1:
        return f"09{d[:2]} {d[2:5]} {d[5:]}"
    if fmt == 2:
        return f"+84 9{d[:2]} {d[2:5]} {d[5:]}"
    if fmt == 3:
        return f"849{d}"
    if fmt == 4:
        return f"09{d[:1]}-{d[1:4]}-{d[4:]}"
    return f"09{d[:2]}.{d[2:5]}.{d[5:]}"


def _text(tag, i):
    t = (f"Cho thuê căn hộ {1 + i % 3} phòng ngủ khu An Thượng [[{tag}]], giá {8 + i % 10} triệu/tháng, "
         f"có ban công, diện tích {40 + i % 20}m2. Liên hệ {_phone(i)}")
    if i % 7 == 0:
        t += f" hoặc email chunha{tag.lower()}@gmail.com"
    if i % 5 == 0:
        t += f" xem ảnh https://zalo.me/g/nhom{tag.lower()}"
    return t


class Snap:
    """Bản chụp mini kiểu Radar (supply + sweep) cho bộ đọc AI."""

    def __init__(self, d):
        self.dir = str(d)
        self.items = []      # dict(post_id, day, kind, dup_of, text|None, story=bool, tag)
        self.n = 0

    def add(self, day, text, *, kind="rent", dup_of=None, story=True, tag=None):
        self.n += 1
        pid = f"{BF.POST_PREFIX}ai{self.n:04d}"
        self.items.append(dict(post_id=pid, day=day, kind=kind, dup_of=dup_of, text=text, story=story, tag=tag))
        return pid

    def write(self):
        os.makedirs(self.dir, exist_ok=True)
        sup = os.path.join(self.dir, f"supply-{BF.STAMP_SUPPLY}.db")
        sw = os.path.join(self.dir, f"sweep-{BF.STAMP_SWEEP}.db")
        srows, stories = [], []
        for it in self.items:
            srows.append(dict(post_id=it["post_id"], first_seen_date=it["day"], kind=it["kind"], dup_of=it["dup_of"],
                              price_vnd=10_000_000, bedrooms=2.0, property_type="apartment", district="Son Tra",
                              amenities="[]", price_includes="[]", group_id="group_9000000001",
                              poster_id="poster_" + it["post_id"], phones=json.dumps([BF.FAKE_PHONES[0]]),
                              has_phone=1, text_hash=hashlib.sha1(it["post_id"].encode()).hexdigest()))
            if it["story"]:
                stories.append(dict(post_id=it["post_id"], group_id="group_9000000001",
                                    creation_time=BF.ts_vn(it["day"]), message_text=it["text"], is_demand=0,
                                    intent="LISTING", poster_name=BF.FAKE_NAMES[0]))
        BF._write_db(sup, BF.SUPPLY_SCHEMA, "supply_items", srows)
        BF._write_db(sw, BF.SWEEP_SCHEMA, "stories", stories)
        for p in (sup, sw):
            BF.set_age(p, 600)
        return self

    # tin đủ điều kiện gửi: rent, không dup, ngày ≥ 26/10 và ≤ 29/11, có chữ > 40 ký tự
    def eligible(self):
        return [it for it in self.items if it["kind"] == "rent" and it["dup_of"] is None and it["story"]
                and "2026-10-26" <= it["day"] <= "2026-11-29" and it["text"] and len(it["text"]) > 40]

    def texts(self):
        """chữ (đã cắt 2.500) -> ngày mới nhất của các tin cùng chữ"""
        out = {}
        for it in self.eligible():
            t = it["text"][:2500]
            out[t] = max(out.get(t, ""), it["day"])
        return out


def _day(offset):
    return (date(2026, 11, 29) - timedelta(days=offset)).isoformat()


LEN41 = "Cho thuê căn hộ đẹp gần biển Mỹ Khê nhé ạ"
assert len(LEN41) == 41
LEN40 = "Phòng trọ giá rẻ gần chợ Hàn, có gác nhé"
assert len(LEN40) == 40
LONG_TAIL_PHONE = "0977 654 321"


def make_snap(d):
    s = Snap(d)
    s.add(_day(0), _text("NEWEST", 999), tag="NEWEST")                  # mới nhất, một mình ngày 29/11
    for i in range(60):
        tag = f"U{i:02d}"
        s.add(_day(1 + i % 33), _text(tag, i), tag=tag)
    dupa, dupb = _text("DUPA", 100), _text("DUPB", 101)
    s.add(_day(9), dupa, tag="DUPA")
    s.add(_day(19), dupa, tag="DUPA")
    s.add(_day(14), dupb, tag="DUPB")
    s.add(_day(14), dupb, tag="DUPB")
    s.add(_day(3), LEN41, tag="L41")                    # 41 ký tự: được gửi
    s.add(_day(34), _text("EDGE", 102), tag="EDGE")                      # 26/10 = đầu cửa sổ: được gửi
    long_text = _text("LONG", 103) + " " + ("Nội thất đầy đủ, yên tĩnh. " * 120)
    long_text = long_text[:2600] + " LH " + LONG_TAIL_PHONE
    s.add(_day(2), long_text, tag="LONG")                                # > 2.500: cắt trước khi che
    # không được gửi
    s.add(_day(4), "Cho thuê phòng 3tr LH 0905123456", tag="SHORT")
    s.add(_day(4), LEN40, tag="L40")
    s.add(_day(5), "", tag="EMPTY")
    s.add(_day(5), None, story=False, tag="NOSTORY")
    s.add(_day(35), _text("OUT1", 104), tag="OUT1")                      # 25/10: ngoài cửa sổ
    s.add(_day(40), _text("OUT2", 105), tag="OUT2")
    s.add(_day(6), _text("SALE", 106), kind="sale", tag="SALE")
    s.add(_day(6), _text("DUPOF", 107), dup_of=f"{BF.POST_PREFIX}ai0002", tag="DUPOF")
    return s.write()


N_TEXTS = 66      # 61 riêng + DUPA + DUPB + L41 + EDGE + LONG
N_POSTS = 68
TIN_RX = re.compile(r'<tin id="(\d+)">(.*?)</tin>', re.S)


class FakeAPI:
    """Thay ai_reader._post. fail(call_no)->bool: ném lỗi ở lời gọi thứ call_no (đếm từ 1)."""

    def __init__(self, fail=None, usage=(1000, 200), fields=None, raw=None, fence=False):
        self.calls = []
        self.fail = fail or (lambda n: False)
        self.usage = usage
        self.fields = fields or (lambda tid, text: {"has_term": True, "wifi": True, "kitchen": False,
                                                    "ac": True, "pets": "allowed"})
        self.raw = raw
        self.fence = fence
        self.batches = []    # danh sách lô thành công: [chữ đã che]

    def __call__(self, payload):
        self.calls.append(copy.deepcopy(payload))
        if self.fail(len(self.calls)):
            raise OSError("HTTP 529 overloaded (giả)")
        content = payload["messages"][0]["content"]
        tins = TIN_RX.findall(content)
        if self.raw is not None:
            text = self.raw
        else:
            arr = []
            for tid, text_ in tins:
                el = self.fields(tid, text_)
                if el is None:
                    continue
                el = dict(el)
                if el.pop("_noid", False) is False:
                    el["id"] = int(tid) if int(tid) % 2 else tid
                arr.append(el)
            text = json.dumps(arr, ensure_ascii=False)
            if self.fence:
                text = "```json\n" + text + "\n```"
        self.batches.append([t for _, t in tins])
        return {"id": "msg_gia", "type": "message", "role": "assistant", "model": payload.get("model"),
                "content": [{"type": "text", "text": text}], "stop_reason": "end_turn",
                "usage": {"input_tokens": self.usage[0], "output_tokens": self.usage[1]}}

    def sent_texts(self):
        return [t for b in self.batches for t in b]


def _tag_of(masked):
    m = re.search(r"\[\[([A-Z0-9]+)\]\]", masked)
    if m:
        return m.group(1)
    return "L41" if masked.startswith(LEN41[:30]) else None


@pytest.fixture
def snap(tmp_path):
    return make_snap(tmp_path / "backup-staging")


@pytest.fixture
def out(tmp_path):
    return str(tmp_path / "market" / "market_ai.db")


@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setenv("MARKET_AI_ENABLED", "1")


@pytest.fixture
def alerts(monkeypatch):
    got = []
    monkeypatch.setattr(ai_reader, "_alert", lambda text: got.append(text))
    return got


def _fake(monkeypatch, api):
    monkeypatch.setattr(ai_reader, "_post", api)
    return api


def rows(path, sql, args=()):
    con = sqlite3.connect(path)
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


def _hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _ph(pid):
    return hashlib.sha256(str(pid).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- nhóm 3: lô, thứ tự, khử trùng

def test_g3_lo_toi_da_20_va_moi_nhat_truoc(monkeypatch, snap, out, enabled, alerts):
    api = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    sizes = [len(b) for b in api.batches]
    assert sizes and max(sizes) <= 20, sizes
    assert sum(sizes) == N_TEXTS, f"gửi {sum(sizes)} chữ, mong {N_TEXTS} (bỏ trùng/ngắn/rỗng/ngoài cửa sổ)"
    assert len(api.calls) == 4, f"{N_TEXTS} chữ / lô 20 = 4 lô, gọi {len(api.calls)}"
    for p in api.calls:
        ids = [int(i) for i, _ in TIN_RX.findall(p["messages"][0]["content"])]
        assert ids == list(range(len(ids))), ids
    assert "NEWEST" in [_tag_of(t) for t in api.batches[0]], "lô đầu phải có tin mới nhất (29/11)"
    day_of = {}
    for it in snap.eligible():
        day_of[it["tag"]] = max(day_of.get(it["tag"], ""), it["day"])
    days = [[day_of[_tag_of(t)] for t in b] for b in api.batches]
    for a, b in zip(days, days[1:]):
        assert min(a) >= max(b), f"thứ tự không phải mới nhất trước: {min(a)} < {max(b)}"
    tags = [_tag_of(t) for t in api.sent_texts()]
    assert None not in tags
    assert tags.count("DUPA") == 1 and tags.count("DUPB") == 1, "tin trùng chữ chỉ gửi một lần"
    assert not {"SHORT", "L40", "EMPTY", "NOSTORY", "OUT1", "OUT2", "SALE", "DUPOF"} & set(tags)
    assert {"EDGE", "L41", "LONG"} <= set(tags)
    assert rows(out, "SELECT count(*) FROM ai_fields")[0][0] == N_TEXTS
    got_posts = {r[0] for r in rows(out, "SELECT post_hash FROM ai_posts")}
    assert got_posts == {_ph(it["post_id"]) for it in snap.eligible()}, "ai_posts phải có mọi tin đã có bản AI"
    assert len(got_posts) == N_POSTS
    # text_hash = sha256 của chữ đã che (cắt 2.500 TRƯỚC khi che)
    want_hashes = {_hash(ai_reader.mask(t)) for t in snap.texts()}
    assert {r[0] for r in rows(out, "SELECT text_hash FROM ai_fields")} == want_hashes
    joined = rows(out, "SELECT count(*) FROM ai_posts p JOIN ai_fields f ON f.text_hash=p.text_hash")[0][0]
    assert joined == N_POSTS


def test_g3_so_chi_va_lan_chay(monkeypatch, snap, out, enabled, alerts):
    api = _fake(monkeypatch, FakeAPI(usage=(1000, 200)))
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    spend = rows(out, "SELECT vn_day, vn_month, input_tokens, output_tokens, cost_usd, n_posts FROM ai_spend")
    assert len(spend) == len(api.calls) == 4
    assert {(r[0], r[1]) for r in spend} == {("2026-11-30", "2026-11")}
    assert sum(r[5] for r in spend) == N_TEXTS
    assert sum(r[4] for r in spend) == pytest.approx(4 * (1000 * 0.10 + 200 * 0.50) / 1e6)
    runs = rows(out, "SELECT status, read_n, stopped_reason FROM ai_runs")
    assert len(runs) == 1 and runs[0][0] == "ok" and runs[0][2] is None, runs
    assert runs[0][1] in (N_TEXTS, N_POSTS), runs
    assert ai_reader.cost_usd(1_000_000, 1_000_000) == pytest.approx(0.60)


def test_g3_lan_hai_khong_gui_lai(monkeypatch, snap, out, enabled, alerts):
    first = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW, limit=5) == 0
    sent1 = first.sent_texts()
    assert 1 <= len(sent1) <= 5, f"limit=5 mà gửi {len(sent1)}"
    second = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    sent2 = second.sent_texts()
    assert not set(sent1) & set(sent2), "lần hai gửi lại tin đã có trong ai_fields"
    assert len(sent1) + len(sent2) == N_TEXTS
    third = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert third.calls == [], "mọi tin đã có bản AI: lần ba không được gọi API"
    assert rows(out, "SELECT count(DISTINCT post_hash) FROM ai_posts")[0][0] == N_POSTS
    assert [r[0] for r in rows(out, "SELECT skipped_cached FROM ai_runs ORDER BY id")][-1] >= N_TEXTS


def test_g3_phan_tu_thieu_id_va_gia_tri_la(monkeypatch, snap, out, enabled, alerts):
    def fields(tid, text):
        tag = _tag_of(text)
        if tag == "U03":
            return {"_noid": True, "has_term": True, "wifi": True, "kitchen": True, "ac": True, "pets": "allowed"}
        if tag == "U04":
            return {"has_term": False, "wifi": True, "kitchen": False, "ac": False, "pets": "maybe"}
        if tag == "U05":
            return {"has_term": True, "wifi": False, "kitchen": True, "ac": True, "pets": "not_allowed"}
        return {"has_term": True, "wifi": True, "kitchen": True, "ac": True, "pets": None}
    api = _fake(monkeypatch, FakeAPI(fields=fields))
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    by_tag = {_tag_of(t): t for t in api.sent_texts()}
    got = {r[0]: r[1:] for r in rows(out, "SELECT text_hash, has_term, wifi, kitchen, ac, pets FROM ai_fields")}
    assert _hash(by_tag["U03"]) not in got, "phần tử thiếu id: tin đó không được ghi"
    assert len(got) == N_TEXTS - 1, "các tin khác trong lô vẫn ghi"
    assert got[_hash(by_tag["U04"])] == (0, 1, 0, 0, None), "pets lạ -> NULL; bool -> 0/1"
    assert got[_hash(by_tag["U05"])] == (1, 0, 1, 1, "not_allowed")
    assert got[_hash(by_tag["U06"])] == (1, 1, 1, 1, None)
    u03 = [it for it in snap.items if it["tag"] == "U03"][0]
    assert not rows(out, "SELECT 1 FROM ai_posts WHERE post_hash=?", (_ph(u03["post_id"]),))
    # lần sau tin thiếu id được đọc lại
    again = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert [_tag_of(t) for t in again.sent_texts()] == ["U03"]


def test_g3_boc_rao_json(monkeypatch, snap, out, enabled, alerts):
    _fake(monkeypatch, FakeAPI(fence=True))
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert rows(out, "SELECT count(*) FROM ai_fields")[0][0] == N_TEXTS


def test_g3_ba_lo_loi_lien_tiep_thoat_5(monkeypatch, snap, out, enabled, alerts):
    api = _fake(monkeypatch, FakeAPI(fail=lambda n: True))
    assert ai_reader.run(snap.dir, out, now=NOW) == 5
    assert len(api.calls) == 6, f"3 lô × (1 lần + 1 thử lại) = 6 lời gọi, thấy {len(api.calls)} (có 4 lô)"
    assert rows(out, "SELECT status, stopped_reason FROM ai_runs") == [("error", "api_errors")]
    assert rows(out, "SELECT count(*) FROM ai_fields")[0][0] == 0


def test_g3_thu_lai_mot_lan_roi_thanh_cong(monkeypatch, snap, out, enabled, alerts):
    api = _fake(monkeypatch, FakeAPI(fail=lambda n: n == 1))
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert len(api.calls) == 5
    assert rows(out, "SELECT count(*) FROM ai_fields")[0][0] == N_TEXTS


def test_g3_mot_lo_loi_khong_dung(monkeypatch, snap, out, enabled, alerts):
    api = _fake(monkeypatch, FakeAPI(fail=lambda n: n in (1, 2)))      # lô 1 lỗi cả hai lần
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert len(api.calls) == 5
    assert rows(out, "SELECT count(*) FROM ai_fields")[0][0] == N_TEXTS - 20
    assert rows(out, "SELECT status FROM ai_runs") == [("ok",)]


def test_g3_lo_xen_ke_loi_khong_tinh_lien_tiep(monkeypatch, snap, out, enabled, alerts):
    # lô1 lỗi (gọi 1,2) · lô2 tốt (3) · lô3 lỗi (4,5) · lô4 lỗi (6,7): chỉ 2 lô lỗi liên tiếp
    api = _fake(monkeypatch, FakeAPI(fail=lambda n: n in (1, 2, 4, 5, 6, 7)))
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert len(api.calls) == 7


def test_g3_phan_hoi_khong_parse_duoc_la_lo_loi(monkeypatch, snap, out, enabled, alerts):
    _fake(monkeypatch, FakeAPI(raw="Xin lỗi, tôi không đọc được."))
    assert ai_reader.run(snap.dir, out, now=NOW) == 5
    assert rows(out, "SELECT count(*) FROM ai_fields")[0][0] == 0
    spend = rows(out, "SELECT count(*), sum(cost_usd) FROM ai_spend")[0]
    assert spend[0] >= 3 and spend[1] > 0, "đã tốn token thì vẫn ghi ai_spend"


@pytest.mark.parametrize("value", [None, "0", "false", "off", "no", ""])
def test_g3_tat_thi_khong_goi(monkeypatch, tmp_path, out, alerts, value):
    if value is not None:
        monkeypatch.setenv("MARKET_AI_ENABLED", value)
    api = _fake(monkeypatch, FakeAPI())
    snap = make_snap(tmp_path / "snaps")
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert ai_reader.run(str(tmp_path / "khong-co-thu-muc"), out, now=NOW) == 0
    assert api.calls == []


@pytest.mark.parametrize("value", ["1", "TRUE", "yes", "On"])
def test_g3_bat_theo_nhieu_cach_viet(monkeypatch, snap, out, alerts, value):
    monkeypatch.setenv("MARKET_AI_ENABLED", value)
    api = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert len(api.calls) == 4


def test_g3_thieu_ban_chup_hom_nay_thoat_3(monkeypatch, tmp_path, out, enabled, alerts):
    api = _fake(monkeypatch, FakeAPI())
    snap = make_snap(tmp_path / "snaps")
    assert ai_reader.run(snap.dir, out, now=NOW + timedelta(days=1)) == 3
    assert api.calls == []


# ---------------------------------------------------------------- nhóm 4: trần

def _seed_spend(out, entries):
    con = ai_reader.init_db(out)
    try:
        for day, cost in entries:
            con.execute("INSERT INTO ai_spend (vn_day, vn_month, input_tokens, output_tokens, cost_usd, n_posts, at) "
                        "VALUES (?,?,?,?,?,?,?)", (day, day[:7], 0, 0, cost, 0, day + "T04:30:00+07:00"))
        con.commit()
    finally:
        con.close()
    assert set(rows(out, "SELECT name FROM sqlite_master WHERE type='table'")) >= {(t,) for t in SPEC_TABLES}


def _cap_logged(caplog):
    return [r for r in caplog.records if r.levelno >= logging.ERROR and "market_ai cap" in r.getMessage()]


def test_g4_tran_ngay(monkeypatch, snap, out, enabled, alerts, caplog):
    caplog.set_level(logging.DEBUG)
    _seed_spend(out, [("2026-11-30", 0.99)])
    api = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert api.calls == []
    assert rows(out, "SELECT status, stopped_reason FROM ai_runs") == [("cap", "cap_day")]
    assert alerts, "chạm trần phải gọi _alert"
    assert _cap_logged(caplog), "chạm trần phải có log ERROR «market_ai cap»"


def test_g4_hom_qua_chi_nhieu_khong_tinh_vao_hom_nay(monkeypatch, snap, out, enabled, alerts):
    _seed_spend(out, [("2026-11-29", 0.99)])      # hôm qua theo giờ VN
    api = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert len(api.calls) == 4


def test_g4_tran_thang(monkeypatch, snap, out, enabled, alerts, caplog):
    caplog.set_level(logging.DEBUG)
    seeds = [(f"2026-11-{d:02d}", 0.75) for d in range(1, 20)] + [("2026-11-20", 0.74), ("2026-10-31", 0.9)]
    assert sum(c for day, c in seeds if day.startswith("2026-11")) == pytest.approx(14.99)
    _seed_spend(out, seeds)
    api = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert api.calls == []
    assert rows(out, "SELECT status, stopped_reason FROM ai_runs") == [("cap", "cap_month")]
    assert alerts and _cap_logged(caplog)


def test_g4_tran_doi_qua_bien_moi_truong(monkeypatch, snap, out, enabled, alerts):
    _seed_spend(out, [("2026-11-30", 0.49)])
    monkeypatch.setenv("MARKET_AI_DAILY_USD", "0.5")
    api = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert api.calls == []
    assert rows(out, "SELECT stopped_reason FROM ai_runs") == [("cap_day",)]
    monkeypatch.setenv("MARKET_AI_DAILY_USD", "2")
    monkeypatch.setenv("MARKET_AI_MONTHLY_USD", "0.5")
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert api.calls == []
    assert rows(out, "SELECT stopped_reason FROM ai_runs ORDER BY id")[-1] == ("cap_month",)
    monkeypatch.delenv("MARKET_AI_DAILY_USD")
    monkeypatch.delenv("MARKET_AI_MONTHLY_USD")
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert len(api.calls) == 4, "mặc định 1 USD/ngày: đã chi 0,49 vẫn chạy"


def test_g4_dung_giua_chung_khi_cham_tran(monkeypatch, snap, out, enabled, alerts, caplog):
    caplog.set_level(logging.DEBUG)
    per = ai_reader.cost_usd(3_000_000, 200_000)
    assert per == pytest.approx(0.40)
    api = _fake(monkeypatch, FakeAPI(usage=(3_000_000, 200_000)))
    # 0 -> 0,4 -> 0,8 -> 1,2 ; trước lô 4: 1,2 + 0,02 > 1 -> dừng
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert len(api.calls) == 3
    total = rows(out, "SELECT sum(cost_usd) FROM ai_spend WHERE vn_day='2026-11-30'")[0][0]
    assert total == pytest.approx(3 * per)
    assert total <= 1.0 + per + 1e-9
    assert rows(out, "SELECT status, stopped_reason FROM ai_runs") == [("cap", "cap_day")]
    assert alerts and _cap_logged(caplog)
    warn = [r for r in caplog.records if r.levelno == logging.WARNING and "market_ai 50%" in r.getMessage()]
    assert len(warn) == 1, "vượt 50% trần ngày: đúng một dòng WARNING «market_ai 50%»"


def test_g4_alert_loi_khong_lam_nga(monkeypatch, snap, out, enabled):
    def boom(text):
        raise RuntimeError("kênh báo hỏng (giả)")
    monkeypatch.setattr(ai_reader, "_alert", boom)
    _seed_spend(out, [("2026-11-30", 0.99)])
    _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0


@pytest.mark.parametrize("utc,day,month", [
    (datetime(2026, 11, 29, 16, 59, 59, tzinfo=UTC), "2026-11-29", "2026-11"),
    (datetime(2026, 11, 29, 17, 0, 0, tzinfo=UTC), "2026-11-30", "2026-11"),
    (datetime(2026, 11, 30, 16, 59, 59, tzinfo=UTC), "2026-11-30", "2026-11"),
    (datetime(2026, 11, 30, 17, 0, 0, tzinfo=UTC), "2026-12-01", "2026-12"),
    (datetime(2026, 12, 31, 17, 0, 0, tzinfo=UTC), "2027-01-01", "2027-01"),
    (datetime(2026, 12, 1, 0, 30, tzinfo=VN), "2026-12-01", "2026-12"),
])
def test_g4_ngay_thang_gio_vn(utc, day, month):
    assert ai_reader.vn_day(utc) == day
    assert ai_reader.vn_month(utc) == month


def test_g4_so_chi_dung_ngay_vn_cua_now(monkeypatch, snap, out, enabled, alerts):
    # now truyền giờ UTC: 21:40 UTC 29/11 = 04:40 VN 30/11 -> sổ chi ghi ngày VN 30/11, không phải 29/11
    _fake(monkeypatch, FakeAPI())
    now = datetime(2026, 11, 29, 21, 40, tzinfo=UTC)           # 04:40 VN 30/11
    assert ai_reader.run(snap.dir, out, now=now) == 0
    assert {r for r in rows(out, "SELECT vn_day, vn_month FROM ai_spend")} == {("2026-11-30", "2026-11")}


# ---------------------------------------------------------------- nhóm 5: payload

def test_g5_payload(monkeypatch, snap, out, enabled, alerts):
    api = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert api.calls
    planted = [_phone(i) for i in list(range(60)) + [999, 100, 101, 102, 103]] + [LONG_TAIL_PHONE]
    planted_mail = sorted({m for it in snap.eligible() for m in EMAIL.findall(it["text"])})
    assert len(planted_mail) >= 5
    for p in api.calls:
        assert p["model"] == "claude-haiku-5-5"
        assert p["thinking"] == {"type": "disabled"}
        assert p["max_tokens"] == 1500
        assert isinstance(p.get("system"), str) and p["system"].strip()
        assert len(p["messages"]) == 1 and p["messages"][0]["role"] == "user"
        content = p["messages"][0]["content"]
        assert isinstance(content, str)
        blob = json.dumps(p, ensure_ascii=False)
        for ph in planted:
            assert ph not in blob, f"payload chứa SĐT gốc {ph!r}"
        for em in planted_mail:
            assert em not in blob
        assert "zalo.me" not in blob.lower() and "https://" not in blob
        assert not long_runs(content), long_runs(content)[:3]
        for _id, chunk in TIN_RX.findall(content):
            assert len(chunk) <= 2500, "chữ tin phải cắt 2.500 ký tự"
    assert any("[SĐT]" in p["messages"][0]["content"] for p in api.calls)


# ---------------------------------------------------------------- nhóm 7: không đụng DB khác

def _state(d):
    return {fn: BF.file_state(os.path.join(d, fn)) for fn in sorted(os.listdir(d))}


def test_g7_snapshot_chi_doc_out_chi_4_bang(monkeypatch, snap, out, enabled, alerts):
    before = _state(snap.dir)
    opened = []
    real_connect = sqlite3.connect

    def spy(database, *a, **k):
        opened.append((str(database), bool(k.get("uri"))))
        return real_connect(database, *a, **k)
    monkeypatch.setattr(sqlite3, "connect", spy)
    _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    monkeypatch.setattr(sqlite3, "connect", real_connect)
    assert _state(snap.dir) == before, "bản chụp bị đổi/thêm tệp"
    target = os.path.normcase(os.path.abspath(out))
    for db, uri in opened:
        if uri or db.startswith("file:"):
            assert "mode=ro" in db, f"mở bản chụp không chỉ đọc: {db}"
        else:
            assert os.path.normcase(os.path.abspath(db)) == target, f"mở DB ngoài --out: {db}"
    tables = {r[0] for r in rows(out, "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    assert tables == SPEC_TABLES, tables
    assert "ai_calls" not in tables
    for fn in os.listdir(os.path.dirname(out)):
        assert fn.startswith("market_ai.db"), f"tệp lạ cạnh out: {fn}"


def test_g7_luoc_do_dung_dac_ta(tmp_path):
    p = str(tmp_path / "x" / "y" / "market_ai.db")
    ai_reader.init_db(p).close()
    cols = {t: [r[1] for r in rows(p, f'PRAGMA table_info("{t}")')] for t in SPEC_TABLES}
    assert cols["ai_fields"] == ["text_hash", "has_term", "wifi", "kitchen", "ac", "pets", "model", "read_at",
                               "prompt_version"]
    assert cols["ai_posts"] == ["post_hash", "text_hash", "first_seen_date"]
    assert cols["ai_spend"] == ["id", "vn_day", "vn_month", "input_tokens", "output_tokens", "cost_usd", "n_posts",
                                "at"]
    assert cols["ai_runs"] == ["id", "started_at", "finished_at", "status", "read_n", "skipped_cached",
                               "stopped_reason"]
    ai_reader.init_db(p).close()     # IF NOT EXISTS: gọi lại không ngã


# ================================================================== NHÓM 6 — build dùng trường AI

AI_SCHEMA = """
CREATE TABLE ai_fields(text_hash TEXT PRIMARY KEY, has_term INT, wifi INT, kitchen INT, ac INT, pets TEXT,
  model TEXT, read_at TEXT);
CREATE TABLE ai_posts(post_hash TEXT PRIMARY KEY, text_hash TEXT, first_seen_date TEXT);
CREATE TABLE ai_spend(id INTEGER PRIMARY KEY, vn_day TEXT, vn_month TEXT, input_tokens INT, output_tokens INT,
  cost_usd REAL, n_posts INT, at TEXT);
CREATE TABLE ai_runs(id INTEGER PRIMARY KEY, started_at TEXT, finished_at TEXT, status TEXT, read_n INT,
  skipped_cached INT, stopped_reason TEXT);
"""


def _write_ai_db(path):
    """s0001 (parser: mọi cờ bật) -> AI: thời hạn 0, wifi 1, bếp 0, máy lạnh 0, không nuôi.
    s0002 (parser: mọi cờ tắt) -> AI: mọi cờ bật, cho nuôi. Thêm một dòng mồ côi và một ai_posts trỏ hash thiếu."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    con = sqlite3.connect(path)
    try:
        con.executescript(AI_SCHEMA)
        con.executemany("INSERT INTO ai_fields VALUES (?,?,?,?,?,?,?,?)", [
            ("h_on", 0, 1, 0, 0, "not_allowed", "claude-haiku-5-5", "2026-11-30T04:31:00+07:00"),
            ("h_off", 1, 1, 1, 1, "allowed", "claude-haiku-5-5", "2026-11-30T04:31:00+07:00"),
            ("h_orphan", 1, 1, 1, 1, "allowed", "claude-haiku-5-5", "2026-11-30T04:31:00+07:00"),
        ])
        con.executemany("INSERT INTO ai_posts VALUES (?,?,?)", [
            (BF.k16(BF.FLAG_ROW_ON), "h_on", "2026-11-25"),
            (BF.k16(BF.FLAG_ROW_OFF), "h_off", "2026-11-25"),
            (BF.k16(f"{BF.POST_PREFIX}s0003"), "h_missing", "2026-11-25"),
        ])
        con.commit()
    finally:
        con.close()


def _dump(path):
    out = {}
    con = sqlite3.connect("file:" + str(path).replace("\\", "/") + "?mode=ro", uri=True)
    try:
        for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            out[t] = sorted(con.execute(f'SELECT * FROM "{t}"').fetchall(), key=repr)
    finally:
        con.close()
    return out


def _build(snaps, out):
    assert market_build.build(snapshot_dir=str(snaps), out=str(out), now=BF.NOW) == 0
    return _dump(out)


@pytest.fixture
def build_snaps(tmp_path):
    d = tmp_path / "backup-staging"
    BF.make_snapshots(str(d))
    return d


@pytest.fixture
def baseline(tmp_path, build_snaps):
    return _build(build_snaps, tmp_path / "base" / "market.db")


def _offer(dump, pid):
    # supply_offer: k, day, district, bed, ptype, price_m, has_term, has_avail, pets_ok, has_includes, has_wifi,
    #               has_ac, has_kitchen
    return [r for r in dump["supply_offer"] if r[0] == BF.k16(pid)][0]


@pytest.mark.parametrize("flag", [None, "0", "off"])
def test_g6_bien_tat_market_db_giong_het(monkeypatch, tmp_path, build_snaps, baseline, flag):
    if flag is not None:
        monkeypatch.setenv("MARKET_AI_FIELDS", flag)
    out = tmp_path / "m" / "market.db"
    _write_ai_db(os.path.join(os.path.dirname(out), "market_ai.db"))     # tệp có sẵn nhưng biến tắt
    assert _build(build_snaps, out) == baseline


def test_g6_bat_nhung_thieu_tep(monkeypatch, tmp_path, build_snaps, baseline):
    monkeypatch.setenv("MARKET_AI_FIELDS", "1")
    got = _build(build_snaps, tmp_path / "m" / "market.db")
    meta = dict(got["meta"])
    assert meta.get("ai_fields_on") == "0"
    for t in baseline:
        if t != "meta":
            assert got[t] == baseline[t], t
    base_meta = dict(baseline["meta"])
    assert {k: v for k, v in meta.items() if not k.startswith("ai_fields_")} == base_meta


def test_g6_bat_dung_gia_tri_ai(monkeypatch, tmp_path, build_snaps, baseline):
    monkeypatch.setenv("MARKET_AI_FIELDS", "1")
    out = tmp_path / "m" / "market.db"
    _write_ai_db(os.path.join(os.path.dirname(out), "market_ai.db"))
    got = _build(build_snaps, out)
    on_b, off_b = _offer(baseline, BF.FLAG_ROW_ON), _offer(baseline, BF.FLAG_ROW_OFF)
    assert (on_b[6], on_b[8], on_b[10], on_b[11], on_b[12]) == (1, 1, 1, 1, 1), "fixture: parser bật hết ở s0001"
    assert (off_b[6], off_b[8], off_b[10], off_b[11], off_b[12]) == (0, 0, 0, 0, 0), "fixture: parser tắt hết ở s0002"
    on, off = _offer(got, BF.FLAG_ROW_ON), _offer(got, BF.FLAG_ROW_OFF)
    # thời hạn, nuôi, wifi, máy lạnh, bếp theo AI
    assert (on[6], on[8], on[10], on[11], on[12]) == (0, 0, 1, 0, 0)
    assert (off[6], off[8], off[10], off[11], off[12]) == (1, 1, 1, 1, 1)
    # cột không thuộc AI giữ parser
    assert (on[7], on[9]) == (on_b[7], on_b[9]) and (off[7], off[9]) == (off_b[7], off_b[9])
    # tin khác (kể cả tin có ai_posts trỏ hash thiếu) giữ parser
    others_b = [r for r in baseline["supply_offer"] if r[0] not in (BF.k16(BF.FLAG_ROW_ON), BF.k16(BF.FLAG_ROW_OFF))]
    others = [r for r in got["supply_offer"] if r[0] not in (BF.k16(BF.FLAG_ROW_ON), BF.k16(BF.FLAG_ROW_OFF))]
    assert others == others_b
    meta = dict(got["meta"])
    assert meta.get("ai_fields_on") == "1"
    assert meta.get("ai_fields_n") == "2"
    # chỉ số build xuất: field_pct wifi tuần 23–29/11 tăng một tin (parser 1 tin -> AI 2 tin)
    def wifi_pct(d):
        return [r for r in d["market_week"] if r[0] == BF.WEEK_START and r[1] == "field_pct" and r[2] == "wifi"][0]
    wb, wg = wifi_pct(baseline), wifi_pct(got)
    assert wg[4] == wb[4]
    assert wg[3] == pytest.approx(round(100.0 * (round(wb[3] * wb[4] / 100) + 1) / wb[4], 1))
    assert wg[3] > wb[3]


# ================================================================== MKPROMPT 15/12 — siết prompt + đọc lại theo phiên bản

def test_mkprompt_prompt_chua_luat_moi():
    text = ai_reader._prompt()
    for need in ("CHỈ khi tin ghi kỳ hạn", "ở lâu dài", "thanh toán linh hoạt", "trả trước",
                 "CHỈ khi tin nêu đích danh bếp", "CHỈ khi tin nêu đích danh máy lạnh", "Full nội thất",
                 "Tin bán nhà", "pets null", "Ví dụ:"):
        assert need in text, need
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", ai_reader.PROMPT_VERSION)


def _stale_all(out):
    con = sqlite3.connect(out)
    try:
        con.execute("UPDATE ai_fields SET prompt_version='', has_term=0, wifi=0, kitchen=0, ac=0, pets=NULL")
        con.commit()
    finally:
        con.close()


def test_mkprompt_hang_cu_duoc_doc_lai_hang_moi_thi_khong(monkeypatch, snap, out, enabled, alerts):
    _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert {r[0] for r in rows(out, "SELECT prompt_version FROM ai_fields")} == {ai_reader.PROMPT_VERSION}
    fresh = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert fresh.calls == [], "hàng đã đọc bằng prompt hiện tại không được đọc lại"
    _stale_all(out)
    again = _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert len(again.sent_texts()) == N_TEXTS, "hàng khác phiên bản phải được đọc lại"
    assert {r[0] for r in rows(out, "SELECT prompt_version FROM ai_fields")} == {ai_reader.PROMPT_VERSION}
    assert rows(out, "SELECT count(*) FROM ai_fields")[0][0] == N_TEXTS


def test_mkprompt_doc_lai_dung_tran_chi_tieu(monkeypatch, snap, out, enabled, alerts):
    _fake(monkeypatch, FakeAPI())
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    _stale_all(out)
    monkeypatch.setenv("MARKET_AI_DAILY_USD", "0.025")     # trần ngày vẫn áp khi đọc lại
    api = _fake(monkeypatch, FakeAPI(usage=(100000, 100)))
    assert ai_reader.run(snap.dir, out, now=NOW) == 0
    assert len(api.calls) == 1
    left = rows(out, "SELECT count(*) FROM ai_fields WHERE prompt_version=''")[0][0]
    assert left > 0, "hết trần thì phần chưa đọc lại phải còn nguyên (hàng cũ)"


def test_mkprompt_build_van_dung_hang_cu_khi_chua_co_hang_moi(monkeypatch, tmp_path, build_snaps, baseline):
    monkeypatch.setenv("MARKET_AI_FIELDS", "1")
    out = tmp_path / "m" / "market.db"
    ai_db = os.path.join(os.path.dirname(out), "market_ai.db")
    _write_ai_db(ai_db)                      # lược đồ cũ 8 cột, không prompt_version
    ai_reader.init_db(ai_db).close()          # migration chạy trên DB có sẵn
    assert rows(ai_db, "SELECT prompt_version FROM ai_fields WHERE text_hash='h_on'") == [("",)]
    got = _build(build_snaps, out)
    on = _offer(got, BF.FLAG_ROW_ON)
    assert (on[6], on[8], on[10], on[11], on[12]) == (0, 0, 1, 0, 0), "hàng cũ vẫn phải được build dùng"
    assert dict(got["meta"]).get("ai_fields_n") == "2"


def test_mkprompt_migration_giu_du_lieu_va_chay_lai_an_toan(tmp_path):
    p = str(tmp_path / "old" / "market_ai.db")
    _write_ai_db(p)
    before = rows(p, "SELECT * FROM ai_fields ORDER BY text_hash")
    ai_reader.init_db(p).close()
    ai_reader.init_db(p).close()              # lần hai không ngã
    cols = [r[1] for r in rows(p, 'PRAGMA table_info("ai_fields")')]
    assert cols[-1] == "prompt_version" and cols.count("prompt_version") == 1
    after = rows(p, "SELECT text_hash,has_term,wifi,kitchen,ac,pets,model,read_at FROM ai_fields ORDER BY text_hash")
    assert after == before and len(after) == 3
    assert {r[0] for r in rows(p, "SELECT prompt_version FROM ai_fields")} == {""}
    assert rows(p, "SELECT count(*) FROM ai_posts")[0][0] == 3
