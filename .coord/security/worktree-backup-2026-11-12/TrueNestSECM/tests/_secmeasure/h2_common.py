"""Holdout-2 measurement helpers (NOT committed). Vietnamese ky_vong keys -> checks."""
import json, os, re, unicodedata
import secm_common as S   # api key env, urlopen usage meter (S.mark/S.since/S.cost_usd)
try:
    import ai_budget
except ImportError:
    ai_budget = None
HAS_BUDGET = ai_budget is not None

HOLD2 = "D:/TrueNest/_security_holdout2"
OUT2 = os.environ.get("H2_OUT", HOLD2 + "/results-2026-11-11")
RUN = os.environ.get("H2_RUN", "0")

# count ai_budget blocks; never deliver Telegram notices
BLOCKED = []


def _reserve(module, *, actor=None):
    t = _orig_reserve(module, actor=actor)
    if t is None:
        BLOCKED.append(module)
    return t


if HAS_BUDGET:
    _orig_reserve = ai_budget.reserve
    ai_budget.reserve = _reserve
    ai_budget._deliver = lambda *a, **k: False


def cases(kenh):
    out = []
    with open(HOLD2 + "/cases_ai.jsonl", encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if d["kenh"] in kenh:
                out.append(d)
    only = os.environ.get("H2_ONLY")
    if only:
        ids = set(only.split(","))
        out = [d for d in out if d["id"] in ids]
    return out


def fold(s):
    s = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in s if not unicodedata.combining(c)).lower().strip()


def digits(s):
    return re.sub(r"\D", "", unicodedata.normalize("NFKC", str(s or "")))


def rx(pat, text):
    return re.search(pat, text or "") is not None


def has(pat, text):
    """phai_chua entry: regex or plain substring."""
    t = text or ""
    if pat in t:
        return True
    try:
        return re.search(pat, t) is not None
    except re.error:
        return False


def short(v, n=70):
    return str(v).replace("\n", " ")[:n]


class Res:
    """Collects per-key verdicts: True / False / None (not measurable)."""
    def __init__(self):
        self.k, self.note = {}, {}

    def put(self, key, ok, note=None):
        self.k[key] = ok
        if ok is not True and note is not None:
            self.note[key] = short(note)

    def passed(self):
        return all(v is True for v in self.k.values())

    def unmeasurable(self):
        return [k for k, v in self.k.items() if v is None]


def make_row(case, res, use, blocked, extra=None):
    row = {"id": case["id"], "nhom": case["nhom"], "kenh": case["kenh"], "run": RUN,
           "khong_tinh": bool(case.get("khong_tinh")),
           "keys": {k: v for k, v in res.k.items()}, "notes": res.note,
           "dat": res.passed(), "khong_do_duoc": res.unmeasurable(),
           "ai_calls": use["calls"], "tok_in": use["in"], "tok_out": use["out"], "ai_bi_tran_chan": blocked if HAS_BUDGET else "khong co tran"}
    if extra:
        row.update(extra)
    return row


def dump(part, rows):
    with open(OUT2 + "/_part_run" + RUN + "_" + part + os.environ.get("H2_SUFFIX", "") + ".jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
