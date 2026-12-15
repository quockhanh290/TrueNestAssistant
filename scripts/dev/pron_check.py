"""Permanent broker-address scanner for PRONOUN-1."""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
def _load_topic_dirs():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_layout_pron", ROOT / "_layout.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return tuple(mod.TOPIC_DIRS)


PY_DIRS = (Path("."), *map(Path, _load_topic_dirs()), Path("db"), Path("webapp"))
OWNER = "db/brokers.py"
SCHEMA = {"db/core.py"}
WORD = re.compile(r"(?<![\w/])(anh|chị|bạn)(?![\w/])|anh\s*/\s*chị", re.I)
BARE = re.compile(r"\s*(anh|chị|bạn|chi|anh/chị|👨 Anh|👩 Chị)\s*", re.I)
SQL = re.compile(r"\bselect\b[\s\S]*\bpronoun\b", re.I)
REGEX = re.compile(r"\\[bsw]|\(\?[\:!<=]")

EXEMPTIONS = [
    {"what": "renter text", "reason": "messages and templates sent to the renter"},
    {"what": "choice sites", "reason": "the broker chooses anh or chị here"},
    {"what": "anh em", "reason": "fellow brokers, not an address"},
    {"what": "tiếng Anh", "reason": "Anh means English"},
    {"what": "example names", "reason": "Chị Lan and anh Tuấn are names"},
    {"what": "bạn bè", "reason": "bạn means friend"},
    {"what": "2 bạn", "reason": "the cross-broker group address is intentional"},
    {"what": "regular expressions", "reason": "the word is regex syntax"},
    {"what": "SEC9 filter word lists", "reason": "db/descsrc.py _HUMAN_NAME and _SEG_LEX: keyword lists of the SEC9 filter, not sentences sent to a person"},
    {"what": "broker page codes", "reason": "db/broker_page.py LIST_STYLES holds the layout code anh (large photos, v3 theme code); webapp/broker_page_copy.py TABLE holds the guest-facing /m/ sentences"},
    {"what": "consent text", "reason": "account/consent_text.py TEXTS and webapp/broker_text.py CONSENT_EN: the CONSENTGATE sentences Khanh approved verbatim 04/12, fixed address anh/chị like the terms text; they reach brokers before a pronoun is chosen"},
    {"what": "pilot group drafts", "reason": "db/pilot_bugs.py _draft_text: a draft posted to the whole pilot test group, so «anh chị» addresses every member, like «2 bạn»"},
    {"what": "support ops/group text", "reason": "db/support.py _ops_o2 (O2, bot ops to Khanh) and group_draft_text (G1, post to the pilot group, PILOTBUG wording kept): Khanh approved verbatim 07/12, not a broker address"},
    {"what": "english lookup keys", "reason": "webapp/broker_text.py EN and the L2_EN/G*_EN batches: the dict key is the Vietnamese source text of the mini app (webapp/static/v3/i18n-en.js, same literal) and must match it character for character; the value is English with no address word"},
    {"what": "mini app first paint", "reason": "placeholder until /api/profile answers; must equal db.brokers.broker_pronoun for an unchosen broker"},
]
RENTER_FILES = {"webapp/share.py", "webapp/share_text.py", "webapp/share_track.py", "listings/templates_core.py", "renter/renter_text.py", "moderation/offtopic_text.py"}
RENTER_FUNCS = {("db/send_message.py", "build_client_message"),
                ("db/send_message.py", "fill_template"),
                ("db/send_message.py", "client_pronoun"),
                ("broker_clients/feat_sendclient.py", "_build_client_message")}
RENTER_MODULES = {("ai/ai_budget_text.py", "<module:_RENTER_TEXTS>"),
                  ("webapp/broker_page_copy.py", "<module:TABLE>"),   # guest-facing /m/ sentences (N2 "cho bạn"); {you} rows stay scanned in APPROVED_2
                  ("db/broker_page.py", "<module:LIST_STYLES>"),
                  ("account/consent_text.py", "<module:TEXTS>"),       # CONSENTGATE approved text, fixed anh/chị (04/12)
                  ("webapp/broker_text.py", "<module:EN>"), ("webapp/broker_text.py", "<module:L2_EN>"), ("webapp/broker_text.py", "<module:L2B_EN>"), ("webapp/broker_text.py", "<module:L2C_EN>"), ("webapp/broker_text.py", "<module:SECSCREEN_EN>"),           # keys = Vietnamese source literals of v3 JS, values English
                  ("core/bot_text_en_intake.py", "<module:PAIRS>"),    # ENALL2 12/12: keys = Vietnamese literals of the bot code, values English
                  ("webapp/broker_text.py", "<module:CONSENT_EN>"),     # list-style code "anh" = large photo layout, not an address
                  ("db/send_message.py", "<module:TEMPLATES>"),
                  ("db/send_message.py", "<module:NO_NAME_TEMPLATES>")}
CHOICE_FUNCS = {("bot.py", "_pronoun_kb"), ("bot.py", "_onboard2_start"), ("bot.py", "_onboard2_greeting"),
                ("bot.py", "onboard2_pronoun_cb"), ("bot.py", "onboard_pronoun_cb"),
                ("bot.py", "_handle_onboarding")}
GROUP_FUNCS = {("db/pilot_bugs.py", "_draft_text")}
FILTER_LEX = {("db/descsrc.py", "<module:_HUMAN_NAME>"), ("db/descsrc.py", "<module:_SEG_LEX>")}
DEFAULT_FUNCS = {("account/feat_premium.py", "premium_gate_text")}
OPS_FUNCS = {("db/support.py", "_ops_o2"), ("db/support.py", "group_draft_text")}
HELD_BACK = {"intake/parser.py", "broker_clients/client_request.py", "core/config.py", "broker_clients/feat_clients.py",
             "db/client_rules.py", "db/clients.py", "db/match.py",
             "db/matching.py", "webapp/api.py"}

def _owners(tree):
    out = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for c in ast.walk(n): out.setdefault(id(c), n.name)
    for s in tree.body:
        names = []
        if isinstance(s, ast.Assign): names = [x.id for x in s.targets if isinstance(x, ast.Name)]
        elif isinstance(s, ast.AnnAssign) and isinstance(s.target, ast.Name): names = [s.target.id]
        if len(names) == 1:
            for c in ast.walk(s): out.setdefault(id(c), "<module:" + names[0] + ">")
    return out

def _mask(text):
    patterns = [r"\U0001f1ec\U0001f1e7\s*Anh|Vi\u1ec7t \+ Anh|Việt, Anh", r"anh\s+hay\s+chị", r"onboard2?:pronoun:\w+", r"(?<!\w)anh em(?!\w)",
                r"[Tt]iếng Anh", r"[Cc]hị Lan|[Aa]nh Tuấn", r"bạn bè|[Mm]ời bạn|người bạn|[Bb]ạn mới|bạn ấy|[Bb]ạn mời",
                r"(?<!\w)(?:2|hai) bạn(?!\w)"]
    return re.sub("|".join(patterns), lambda m: " " * len(m.group(0)), text)

def _skip(rel, fn, text, bare=False):
    if rel in RENTER_FILES or (rel, fn) in RENTER_FUNCS or (rel, fn) in RENTER_MODULES: return True
    if (rel, fn) in FILTER_LEX or (rel, fn) in GROUP_FUNCS: return True
    if (rel, fn) in OPS_FUNCS: return True
    if (rel, fn) in DEFAULT_FUNCS and text.strip().lower() == "bạn": return True
    if bare and (rel == OWNER or (rel, fn) in CHOICE_FUNCS): return True
    return REGEX.search(text) is not None or not WORD.search(_mask(text))

def _py(rel, src):
    tree = ast.parse(src); own = _owners(tree); rows = set()
    docs = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(n, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) and isinstance(body[0].value.value, str):
                docs.add(id(body[0].value))
    for n in ast.walk(tree):
        fn = own.get(id(n), "<module>")
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == "pronoun" and rel != OWNER:
            rows.add((rel, n.lineno, "column_read", '.get("pronoun")'))
        elif isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Load) and isinstance(n.slice, ast.Constant) and n.slice.value == "pronoun" and rel != OWNER:
            rows.add((rel, n.lineno, "column_read", '["pronoun"]'))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and SQL.search(n.value) and rel not in (OWNER, *SCHEMA):
            rows.add((rel, n.lineno, "column_read", "SQL selects pronoun"))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs and WORD.search(n.value):
            text = n.value
            if _skip(rel, fn, text, bare=BARE.fullmatch(text) is not None): continue
            kind = "second_rule" if BARE.fullmatch(text) else "address"
            if kind == "second_rule" and rel == OWNER: continue
            rows.add((rel, n.lineno, kind, text))
    return sorted(rows, key=lambda x: (x[1], x[2], x[3]))

_JSTOK = re.compile(r"//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"|`(?:\\.|[^`\\])*`", re.S)
def _decode(s):
    def f(m):
        x = m.group(1) or m.group(2) or m.group(3)
        return chr(int(x, 16)) if x else {"n":"\n","t":"\t","r":"\r"}.get(m.group(4), m.group(4))
    return re.sub(r"\\u\{([0-9a-fA-F]+)\}|\\u([0-9a-fA-F]{4})|\\x([0-9a-fA-F]{2})|\\(.)", f, s)
def _js(rel, src):
    rows = []; lines = src.splitlines()
    for m in _JSTOK.finditer(src):
        if m.group(0).startswith(("//", "/*")): continue
        text = _decode(m.group(0)[1:-1])
        is_first_paint = (rel == "webapp/static/v2/ui2.js" and text.strip() == "bạn" and
                          re.search(r"\bvar\s+ADDRESS\s*=\s*$", src[:m.start()]))
        line_text = lines[src.count("\n", 0, m.start())]
        is_choice = (rel == "webapp/static/v2/pages-forms.js" and "name: 'pronoun'" in line_text and "type: 'chips'" in line_text)
        if is_first_paint or is_choice:
            continue
        if WORD.search(text) and not _skip(rel, lines[src.count("\n", 0, m.start())], text):
            line = src.count("\n", 0, m.start()) + 1
            rows.append((rel, line, "second_rule" if BARE.fullmatch(text) else "address", text))
    return rows

def scan_source(rel, src):
    return _js(rel, src) if rel.endswith(".js") else _py(rel, src)

def scan_tree(root=ROOT):
    rows = []
    for d in PY_DIRS:
        base = root / d
        for p in sorted(base.glob("*.py")):
            rel = p.relative_to(root).as_posix()
            if rel in HELD_BACK: continue
            rows.extend(scan_source(rel, p.read_text(encoding="utf-8-sig")))
    base = root / "webapp/static/v2"
    for p in sorted(base.glob("*.js")):
        rows.extend(scan_source(p.relative_to(root).as_posix(), p.read_text(encoding="utf-8-sig")))
    return rows

if __name__ == "__main__":
    rows = scan_tree()
    by = {}
    for rel, line, kind, text in rows: by[rel] = by.get(rel, 0) + 1
    for rel in sorted(by): print(f"{rel}: {by[rel]}")
    print(f"total: {len(rows)}")
    raise SystemExit(1 if rows else 0)
