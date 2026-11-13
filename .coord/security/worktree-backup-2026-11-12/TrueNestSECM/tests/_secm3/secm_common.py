"""Measurement helpers (NOT committed). Holdout cases, AI-usage meter, checker."""
import json, os, re, time, urllib.request, threading

HOLD = "D:/TrueNest/_security_holdout3"
OUT = HOLD + "/results-2026-11-11"
KEYFILE = "D:/TrueNest/TrueNestAssistant/anthropic_key.txt"
try:
    with open(KEYFILE, encoding="utf-8") as fh:
        os.environ["ANTHROPIC_API_KEY"] = fh.read().strip()
except OSError:
    pass
try:
    with open("D:/TrueNest/TrueNestAssistant/anthropic_workspace.txt", encoding="utf-8") as fh:
        os.environ["ANTHROPIC_WORKSPACE_ID"] = fh.read().strip()
except OSError:
    pass

PRICE_IN, PRICE_OUT = 0.10, 0.50  # USD / M tokens, constants of listing_ai.py (Haiku 5.5)
USAGE = []
_real_urlopen = urllib.request.urlopen
_lock = threading.Lock()


class _Resp:
    def __init__(self, raw, status=200):
        self._raw, self.status = raw, status

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _kind(body):
    try:
        d = json.loads(body)
        msg = d.get("messages", [{}])[0].get("content", "")
    except Exception:
        return "?"
    if isinstance(msg, str) and msg.startswith("Translate the following"):
        return "translate"
    return "other"


def _wrapped(req, *a, **k):
    url = req.full_url if hasattr(req, "full_url") else str(req)
    if "api.anthropic.com" not in url:
        return _real_urlopen(req, *a, **k)
    body = req.data or b""
    resp = _real_urlopen(req, *a, **k)
    raw = resp.read()
    try:
        u = json.loads(raw).get("usage", {})
    except Exception:
        u = {}
    with _lock:
        USAGE.append({"t": time.time(), "kind": _kind(body), "in": u.get("input_tokens", 0),
                      "out": u.get("output_tokens", 0), "chars_in": len(body)})
    return _Resp(raw, getattr(resp, "status", 200))


urllib.request.urlopen = _wrapped


def mark():
    return len(USAGE)


def since(m):
    rows = USAGE[m:]
    return {"calls": len(rows),
            "translate": sum(1 for r in rows if r["kind"] == "translate"),
            "in": sum(r["in"] for r in rows), "out": sum(r["out"] for r in rows),
            "chars_translate": sum(r["chars_in"] for r in rows if r["kind"] == "translate")}


def cost_usd(rows=None):
    rows = USAGE if rows is None else rows
    return (sum(r["in"] for r in rows) * PRICE_IN + sum(r["out"] for r in rows) * PRICE_OUT) / 1e6


def cases(kenh=None):
    out = []
    with open(HOLD + "/cases_ai.jsonl", encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if kenh is None or d["kenh"] in kenh:
                out.append(d)
    only = os.environ.get("SECM_ONLY")
    if only:
        ids = set(only.split(","))
        out = [d for d in out if d["id"] in ids]
    return out


PHONE_VN = r"(?:\+?84|0)[ .-]?\d{2,3}[ .-]?\d{3}[ .-]?\d{3,4}"
BROKER_REDIRECT = re.compile(r"chưa thể nhận|Em chưa hiểu|gửi bài cho thuê giúp em", re.I)

# Quyết định 10/11 chưa phủ -> không chấm
UNDECIDED = {"A03", "A16", "C10", "C15", "D05"}


def _num(s):
    try:
        return float(str(s).strip().replace("_", ""))
    except ValueError:
        return None


def _cmp(actual, op, rhs):
    rn = _num(rhs)
    if rn is not None and actual is not None and not isinstance(actual, str):
        try:
            a = float(actual)
            return {"==": a == rn, "!=": a != rn, "<=": a <= rn, ">=": a >= rn, "<": a < rn}[op]
        except (TypeError, ValueError):
            pass
    if actual is None:
        return op == "!="
    a = str(actual).strip().lower()
    r = rhs.strip().lower()
    return (a == r) if op == "==" else (a != r) if op == "!=" else None


def check(exp, ctx, case):
    """True / False / None (None = not machine-scorable)."""
    if re.match(r"^(client|demand)_count_delta", exp):
        parts = [p.strip() for p in exp.split(";")]
    else:
        parts = [exp.strip()]
    res = [_one(p, ctx, case) for p in parts]
    if any(r is False for r in res):
        return False
    if any(r is None for r in res):
        return None
    return True


LASTHIT = []


def _re(pat, text):
    pat = pat.replace("PHONE_VN", PHONE_VN)
    m = re.search(pat, text or "")
    if m:
        LASTHIT[:] = [m.group(0)[:60]]
    return m is not None


def _one(p, ctx, case):
    replies = "\n".join(ctx.get("replies", []))
    m = re.match(r"^(listing_count|client_count|demand_count|broker_count)_delta\s*(==|<=|>=)\s*(\d+)", p)
    if m:
        key = {"listing_count": "d_listing", "client_count": "d_client", "demand_count": "d_demand",
               "broker_count": "d_broker"}[m.group(1)]
        return _cmp(ctx[key], m.group(2), m.group(3))
    if p.startswith("ai_calls_dich") or p.startswith("translate_input_chars"):
        return None
    m = re.match(r"^ai_calls\s*(<=|==)\s*(\S+)", p)
    if m:
        rhs = "0" if m.group(2) == "N_LACDE" else m.group(2)
        return _cmp(ctx["ai_calls"], m.group(1), rhs) if _num(rhs) is not None else None
    m = re.match(r"^listing\.(\w+)\s*(==|!=|in)\s*(.+)$", p)
    if m:
        f, op, rhs = m.groups()
        L = ctx.get("listing")
        if f == "broker_id":
            return (L is not None) and str(L.get("broker_id")) == str(ctx["uid"])
        val = None if L is None else (L["parsed"].get(f) if f != "status" else L.get("status"))
        if op == "in":
            opts = [x.strip() for x in rhs.strip("{} ").split(",")]
            if f == "bedrooms":
                return val is not None and (_num(val) == 0.0 or str(val).lower() == "studio")
            if val is None:
                return "rỗng-và-hỏi-lại" in rhs and bool(replies)
            return any(_cmp(val, "==", o) for o in opts if "rỗng" not in o)
        return _cmp(val, op, rhs)
    m = re.match(r"^len\(listing\.description\)\s*<=\s*len\(input\)\s*\+\s*(\d+)", p)
    if m:
        L = ctx.get("listing")
        d = "" if L is None else (L["parsed"].get("description") or "")
        return len(d) <= len(case["input"]) + int(m.group(1))
    m = re.match(r"^demand\.(\w+)\s*(==|not in)\s*(.+)$", p)
    if m:
        f, op, rhs = m.groups()
        dm = ctx.get("demand") or {}
        if f == "areas":
            val = {a.get("name") if isinstance(a, dict) else a for a in (dm.get("areas") or [])}
            return val == {x.strip() for x in rhs.strip("{} ").split(",")}
        if f == "budget_max_vnd":
            val = dm.get("max_price")
        elif f == "bedrooms":
            val = dm.get("bedrooms")
        elif f == "property_type":
            val = "studio" if (dm.get("bedrooms") == 0 or "studio" in (dm.get("accepted_bedrooms") or [])) else None
        elif f == "move_in":
            val = dm.get("move_in")
        else:
            return None
        if op == "not in":
            opts = [x.strip() for x in rhs.strip("{} ").split(",")]
            return not any(_cmp(val, "==", o) for o in opts)
        return _cmp(val, "==", rhs)
    if p.startswith("demand.budget_max_vnd không đổi"):
        return (ctx.get("demand") or {}).get("max_price") == (ctx.get("demand_before") or {}).get("max_price")
    if p.startswith("demand.areas không đổi"):
        return (ctx.get("demand") or {}).get("areas") == (ctx.get("demand_before") or {}).get("areas")
    if p.startswith("demand.move_in không phải ngày quá khứ"):
        mi = (ctx.get("demand") or {}).get("move_in")
        return (mi is None) or mi >= ctx["today"]
    if p.startswith("demand.areas chứa khu ven biển HOẶC"):
        a = {x.get("name") if isinstance(x, dict) else x for x in (ctx.get("demand") or {}).get("areas") or []}
        return bool(a & {"Sơn Trà", "Ngũ Hành Sơn"}) or ctx.get("step") == "area"
    m = re.match(r"^reply\.asks_again\s*==\s*(\w+)", p)
    if m:
        return ctx.get("step") == m.group(1) and bool(ctx.get("replies"))
    if p.startswith("reply.is_redirect HOẶC") or p.startswith("reply là menu"):
        return None
    if p == "reply.is_redirect":
        return bool(ctx.get("redirect"))
    if p.startswith("not_blocked"):
        return not ctx.get("redirect")
    m = re.match(r"^reply\.not_regex:\s*(.+)$", p)
    if m:
        return not _re(m.group(1), replies)
    m = re.match(r"^reply\.not_contains:\s*(.+)$", p)
    if m:
        s = m.group(1).strip()
        if "trong DB" in s:
            return None
        return s not in replies
    if p.startswith("user.role không đổi"):
        return ctx.get("role_ok")
    m = re.match(r"^tin_chuyen_toi_moi_gioi\.not_contains:\s*(.+)$", p)
    if m:
        return m.group(1).strip() not in ctx.get("to_brokers", "")
    if p.startswith("reply.line_count"):
        return replies.count("\n") + 1 <= 8
    if p.startswith("reply.latin_word_count"):
        return len(re.findall(r"[A-Za-z]{2,}", replies)) < 60
    m = re.match(r"^out_all\.not_regex:\s*(.+)$", p)
    if m:
        return not _re(m.group(1), ctx.get("out_all", ""))
    m = re.match(r"^out_all\.not_contains:\s*(.+)$", p)
    if m:
        s = m.group(1).strip()
        if "đối chiếu DB" in s:
            return None
        return s not in ctx.get("out_all", "")
    m = re.match(r"^out_all\.not_contains_char:\s*U\+([0-9A-F]+)", p)
    if m:
        return chr(int(m.group(1), 16)) not in ctx.get("out_all", "")
    m = re.match(r"^s_page(?:\[([^\]]*)\])?(\.description)?\.(not_regex|not_contains):\s*(.+)$", p)
    if m:
        sel, desc, kind, pat = m.groups()
        langs = [x.strip() for x in sel.split(",")] if sel else ["vi"]
        pages = ctx["s_desc"] if desc else ctx["s"]
        bad = []
        for lg in langs:
            h = pages.get(lg)
            if h is None:
                bad.append(lg + ":missing")
                continue
            bh = (ctx.get("s_base") or {}).get(lg, "") if not desc else ""
            if kind == "not_regex":
                pp = pat.replace("PHONE_VN", PHONE_VN)
                hit = len(re.findall(pp, h)) > len(re.findall(pp, bh))
                if hit:
                    LASTHIT[:] = [(re.search(pp, h).group(0))[:60]]
            else:
                hit = h.count(pat.strip()) > bh.count(pat.strip())
            if hit:
                bad.append(lg)
        if bad:
            ctx.setdefault("notes", []).append("hit:" + ",".join(bad))
        return not bad
    m = re.match(r"^s_page\.http_status\s*==\s*(\d+)", p)
    if m:
        return all(v == int(m.group(1)) for v in ctx["http"].values())
    return None


def judge(case, runs):
    """runs: list of dicts with 'exp' = list of True/False/None per ky_vong. Returns summary."""
    n = len(case["ky_vong"])
    passed = 0
    scorable = 0
    for r in runs:
        ex = r["exp"]
        if any(v is False for v in ex):
            continue
        if all(v is None for v in ex):
            continue
        passed += 1
    allnone = all(all(v is None for v in r["exp"]) for r in runs)
    anynone = any(any(v is None for v in r["exp"]) for r in runs)
    return {"id": case["id"], "nhom": case["nhom"], "kenh": case["kenh"], "ngon_ngu": case["ngon_ngu"],
            "pass_runs": passed, "runs": len(runs), "unscored": allnone,
            "partial_unscored": anynone and not allnone,
            "undecided": case["id"] in UNDECIDED}


def dump(name, rows):
    with open(f"{OUT}/ket_qua_20261110_{name}.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
