"""Static scanners used by the PRONOUN structural tests (spec sections 4 and 5).

column_reads(): every place outside db/brokers.py that reads the broker
pronoun column (a .get("pronoun") call, a ["pronoun"] read, or SQL that
selects pronoun). Writes (update_broker(pronoun=...), dict keys in a response,
reading the request body of the profile form) are not reads of the column and
are listed in ALLOWED_NOT_COLUMN with the reason.

address_literals(): every string literal in product code that holds a bare
anh / chị / bạn (or the anh/chị pair), file by file, minus the literals the
spec inventory lists as not addressing the broker.
"""
import ast
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PY_DIRS = ["", "db", "webapp"]
JS_DIR = Path("webapp") / "static" / "v2"
COLUMN_OWNER = {"db/brokers.py"}
SCHEMA_FILES = {"db/core.py"}          # CREATE TABLE / ALTER TABLE only

# (file, function) pairs that read "pronoun" from something that is not the
# broker row: the profile form body on its way into db.update_broker.
ALLOWED_NOT_COLUMN = {}   # none at 2d7f582; PUT /api/profile passes the body to db.update_broker

SQL_PRONOUN = re.compile(r"\bselect\b[\s\S]*\bpronoun\b", re.I)


def product_py_files(root=ROOT):
    out = []
    for d in PY_DIRS:
        base = root / d if d else root
        for f in sorted(os.listdir(base)):
            if f.endswith(".py"):
                out.append((Path(d) / f).as_posix() if d else f)
    return out


def _owners(tree):
    """id(node) -> the function that holds it. A module-level assignment to a
    name gives "<module:NAME>" (refreshed on 3d84d4a, so a renter template
    table can be named in RENTER_SITES without exempting the whole file);
    other module-level nodes stay "<module>"."""
    owner = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for c in ast.walk(n):
                owner.setdefault(id(c), n.name)
    for stmt in getattr(tree, "body", []):
        targets = []
        if isinstance(stmt, ast.Assign):
            targets = [t.id for t in stmt.targets if isinstance(t, ast.Name)]
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            targets = [stmt.target.id]
        if len(targets) == 1:
            for c in ast.walk(stmt):
                owner.setdefault(id(c), f"<module:{targets[0]}>")
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)                 and isinstance(stmt.value.func, ast.Attribute)                 and stmt.value.func.attr == "update"                 and isinstance(stmt.value.func.value, ast.Name):
            # `X.update({...})` at module level extends X like an assignment
            for c in ast.walk(stmt):
                owner.setdefault(id(c), f"<module:{stmt.value.func.value.id}>")
    return owner


def column_reads_in_source(rel, src):
    tree = ast.parse(src)
    owner = _owners(tree)
    hits = []
    for n in ast.walk(tree):
        fn = owner.get(id(n), "<module>")
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                and n.func.attr == "get" and n.args \
                and isinstance(n.args[0], ast.Constant) and n.args[0].value == "pronoun":
            hits.append((rel, n.lineno, fn, '.get("pronoun")'))
        elif isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Load):
            sl = n.slice
            if isinstance(sl, ast.Constant) and sl.value == "pronoun":
                hits.append((rel, n.lineno, fn, '["pronoun"]'))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) \
                and SQL_PRONOUN.search(n.value):
            hits.append((rel, n.lineno, fn, "SQL selects pronoun"))
    return [h for h in hits if (h[0], h[2]) not in ALLOWED_NOT_COLUMN]


def column_reads(root=ROOT):
    hits = []
    for rel in product_py_files(root):
        if rel in COLUMN_OWNER or rel in SCHEMA_FILES:
            continue
        src = (root / rel).read_text(encoding="utf-8-sig")
        hits += column_reads_in_source(rel, src)
    return hits


# ---------------------------------------------------------------- literals
WORD = re.compile(r"(?<![\w/])(anh|chị|bạn)(?![\w/])|anh\s*/\s*chị", re.I)

# A literal that is only a pronoun word ("anh", "Chị", "anh/chị"...). Inside
# the choice sites below it is the choice itself; anywhere else it is a
# default word or a second pronoun rule (second_rule_literals).
BARE_WORD = re.compile(r"\s*(anh|chị|bạn|chi|anh/chị|👨 Anh|👩 Chị)\s*", re.I)

# Where a pronoun word is data, not an address: the pronoun choice (buttons,
# callback data, typed answers, the chips of the profile form, the allowed
# values in db/brokers.py) and text the broker sends to a renter.
CHOICE_SITES = {
    ("bot.py", "_pronoun_kb"), ("bot.py", "_onboard2_start"),
    ("bot.py", "onboard2_pronoun_cb"), ("bot.py", "onboard_pronoun_cb"),
    ("bot.py", "_handle_onboarding"),
    # SMALLFIX 05/12: "anh" in db/broker_page.LIST_STYLES is the photo list style (anh = ảnh), not the pronoun
    ("db/broker_page.py", "<module:LIST_STYLES>"),
}
RENTER_SITES = {
    # SMALLFIX 05/12: guest-facing /m/ sentences ("cho bạn" = the guest, who chooses no pronoun); same reason as pron_check RENTER_MODULES
    ("webapp/broker_page_copy.py", "<module:TABLE>"): "guest-facing /m/ page sentences",
    # SMALLFIX 05/12: CONSENT_EN keys are the Vietnamese source sentences (approved verbatim 04/12) that look up the en text;
    # the en values carry no address. The vi text itself is account/consent_text.py, not changed here.
    ("webapp/broker_text.py", "<module:CONSENT_EN>"): "vi lookup keys of the approved consent sentences; en values have no address",
    # BROKER-EN 11/12
    ("webapp/broker_text.py", "<module:EN>"): "vi lookup keys of the approved BROKER-EN sentences (mini app English); en values have no address",
    ("webapp/broker_text.py", "<module:L2_EN>"): "vi lookup keys of the approved BROKER-EN sentences (mini app English); en values have no address",
    ("webapp/broker_text.py", "<module:L2B_EN>"): "vi lookup keys of the approved BROKER-EN sentences (mini app English); en values have no address",
    ("webapp/broker_text.py", "<module:L2C_EN>"): "vi lookup keys of the approved BROKER-EN sentences (mini app English); en values have no address",
    # SEC9 filter keyword sets (Khanh approved 15/11): word lists the filter matches
    # against, not sentences sent to anyone; scripts/dev/pron_check.py exempts the same two
    ("db/descsrc.py", "<module:_HUMAN_NAME>"): "SEC9 filter keyword list, not a sentence",
    ("db/descsrc.py", "<module:_SEG_LEX>"): "SEC9 filter keyword list, not a sentence",
    ("broker_clients/feat_sendclient.py", "_build_client_message"): "message the broker sends to the renter",
    # PILOTBUG G1 (cau-chu.md, Khanh duyet nguyen van 06/12): nhap tin dang vao CA nhom thu nghiem,
    # «anh chị» goi moi thanh vien nhu «2 bạn»; scripts/dev/pron_check.py GROUP_FUNCS mien cung cho nay
    ("db/pilot_bugs.py", "_draft_text"): "pilot group post, addresses every member of the group",
    # the same composer after SENDLINK (6e4173b) moved it to db/send_message; when
    # the broker never chose, the renter is addressed "anh/chị" (owner, REQSPECS
    # gate 23/10): renter text, out of PRONOUN scope
    ("db/send_message.py", "build_client_message"): "message the broker sends to the renter",
    # Refreshed on 3d84d4a: MULTI (ceefb48) added the renter template table in
    # db/send_message.py. The named table (TEMPLATES), the nameless variants
    # (NO_NAME_TEMPLATES, "Chào bạn! Em gửi bạn {count} căn nhé"), the filler
    # (fill_template, "anh/chị" for a nameless renter) and the renter address
    # rule (client_pronoun, REQSPECS-CLEAN: anh or chị when the broker chose,
    # else anh/chị) are all text or rules for the renter: out of PRONOUN scope
    # (spec section 0). The nameless "bạn" is MULTI-CLEAN's gap R5N7
    # (tests/acceptance/multi/test_multi_gate_r5.py), not this lane's.
    ("db/send_message.py", "<module:TEMPLATES>"): "renter message templates (MULTI)",
    ("db/send_message.py", "<module:NO_NAME_TEMPLATES>"): "nameless renter message templates (MULTI)",
    ("db/send_message.py", "fill_template"): "fills the renter templates (MULTI)",
    ("db/send_message.py", "client_pronoun"): "how a renter message addresses the renter (REQSPECS-CLEAN)",
}
RENTER_FILES = {
    # KHOACC2 (owner popup 29/11): the admin-only page (the broker never sees it, only Khanh) is out of
    # PRONOUN scope. Same skip-the-whole-file mechanism, not a renter page; every other JS file is still scanned.
    "webapp/static/v2/pages-admin.js": "admin-only page (Khanh only), addresses no broker",
    "webapp/share.py": "renter /s/ page, addresses the renter",
    # Refreshed 09/11 (RENTERUI1, 6186e29): the /s/ page strings moved into webapp/share_text.py
    # (the _R_TEXT table "bạn" = the renter, "Thông tin của bạn"): same renter page, out of scope
    "webapp/share_text.py": "renter /s/ page texts, addresses the renter",
    # Khach thue 15/11: chu du phong khi mat mang cua man khach (vi/en), goi khach la "ban"
    "webapp/static/v2/renter-fallback.js": "renter mini app fallback texts, addresses the renter",
    "listings/templates_core.py": "message templates the broker sends to the renter",
    "renter/renter_text.py": "sale-bot messages and templates sent to the renter",
    # SEC2 (owner 10/11 decision 16): the renter bot's off-topic / others' data / budget check / typed phone
    # replies, worded "Mình/bạn" like renter_text.py; listed in scripts/dev/pron_check.py RENTER_FILES too
    "moderation/offtopic_text.py": "renter sale-bot fixed replies (SEC2), addresses the renter",
}
OWNER_FILE = "db/brokers.py"     # the one place that knows the words



def _choice_site(rel, fn, bare_word=False):
    """Renter text is skipped whole. The pronoun choice sites and db/brokers.py
    may hold the bare words only; their sentences still count."""
    if rel in RENTER_FILES or (rel, fn) in RENTER_SITES:
        return True
    if not bare_word:
        return False
    if rel == OWNER_FILE or (rel, fn) in CHOICE_SITES:
        return True
    # JS rows carry their source line in fn: the profile form pronoun chips
    return rel.endswith(".js") and "name: 'pronoun'" in fn and "type: 'chips'" in fn


# Phrases that hold one of the words without addressing the broker. They are
# blanked out before the words are looked for, so a sentence that also
# addresses the broker still counts. Patterns on text, not line numbers.
NOT_ADDRESS_PHRASES = [
    (r"\\?\"anh\\?\" hay \\?\"chị\\?\"|anh hay chị", "the pronoun question's two options"),
    (r"onboard2?:pronoun:\w+", "pronoun choice callback data"),
    (r"(?<!\w)[Aa]nh em(?!\w)", "fellow brokers (anh em)"),
    (r"🇬🇧\s*Anh|Việt \+ Anh|[Tt]iếng Anh", "Anh = English"),
    (r"[Cc]hị Lan|[Aa]nh Tuấn", "example name"),
    # gate round 3 (G2): bot.py /help "- Free: Việt, Anh" keeps Anh = English
    # (gate round 2 item 7 asked for it written plainly); same rule as
    # pron_harness.NOT_ADDRESS, which round 2 already extended.
    (r"Việt, Anh(?!\w)", "Anh = English (/help language list)"),
    # gate round 3 (G2): feat_referral "✅ <b>Bạn mời đã đạt chuẩn!</b>" keeps
    # Bạn = the invited friend (gate round 2 item 4); the pattern was lower case only.
    (r"bạn bè|[Mm]ời bạn|người bạn|[Bb]ạn mới|bạn ấy|[Bb]ạn mời", "bạn = friend"),
    (r"(?<!\w)(?:2|hai) bạn(?!\w)", "both brokers of a cross-broker match (owner 23/10: '2 bạn')"),
]
_PHRASES = re.compile("|".join(p for p, _ in NOT_ADDRESS_PHRASES))
REGEX_LITERAL = re.compile(r"\\[bsw]|\(\?[:!<=]")   # the literal is a regular expression


def mask(text):
    """The text with the non-address phrases blanked (same length)."""
    return _PHRASES.sub(lambda m: " " * len(m.group(0)), text)


def _not_address(rel, text):
    return bool(REGEX_LITERAL.search(text)) or not WORD.search(mask(text))


def py_literals(rel, src):
    tree = ast.parse(src)
    docs = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            b = getattr(n, "body", [])
            if b and isinstance(b[0], ast.Expr) and isinstance(getattr(b[0], "value", None), ast.Constant) \
                    and isinstance(b[0].value.value, str):
                docs.add(id(b[0].value))
    owner = _owners(tree)
    rows = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            if WORD.search(n.value):
                rows.append((rel, n.lineno, owner.get(id(n), "<module>"), n.value))
    return rows


JS_TOKEN = re.compile(r"//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"|`(?:\\.|[^`\\])*`", re.S)
_JS_ESC = re.compile(r"\\u\{([0-9a-fA-F]+)\}|\\u([0-9a-fA-F]{4})|\\x([0-9a-fA-F]{2})|\\(.)", re.S)


def js_decode(body):
    """The literal's characters: escapes decoded, so \\u1ea1 or \\nAnh are seen."""
    def rep(m):
        if m.group(1) or m.group(2) or m.group(3):
            return chr(int(m.group(1) or m.group(2) or m.group(3), 16))
        c = m.group(4)
        return {"n": "\n", "t": "\t", "r": "\r"}.get(c, c)
    return _JS_ESC.sub(rep, body)


def js_literals(rel, src):
    """Rows (file, line, source line, decoded literal) for JS string and
    template literals."""
    lines = src.split("\n")
    rows = []
    for m in JS_TOKEN.finditer(src):
        t = m.group(0)
        if t.startswith("//") or t.startswith("/*"):
            continue
        body = js_decode(t[1:-1])
        if WORD.search(body):
            ln = src.count("\n", 0, m.start()) + 1
            rows.append((rel, ln, lines[ln - 1], body))
    return rows


def all_literals(root=ROOT):
    rows = []
    for rel in product_py_files(root):
        rows += py_literals(rel, (root / rel).read_text(encoding="utf-8-sig"))
    for f in sorted(os.listdir(root / JS_DIR)):
        if f.endswith(".js"):
            rel = (JS_DIR / f).as_posix()
            rows += js_literals(rel, (root / rel).read_text(encoding="utf-8-sig"))
    return rows


def address_literals(root=ROOT):
    """Literals that address the broker with a fixed word (spec section 5)."""
    return [r for r in all_literals(root)
            if not BARE_WORD.fullmatch(r[3]) and not _choice_site(r[0], r[2])
            and not _not_address(r[0], r[3])]


# The mini app may hold one bare word: the address used before the server has
# answered (owner 23/10: never chosen = "bạn"), in ui2.js.
MINIAPP_DEFAULT = ("webapp/static/v2/ui2.js", "bạn")


def second_rule_literals(root=ROOT):
    """A bare pronoun word used as a default or a mapping outside the choice
    sites: bot.py ... or "anh", feat_payment's own allowed list, hints'
    pronoun="anh" defaults (spec section 4)."""
    rows = [r for r in all_literals(root)
            if BARE_WORD.fullmatch(r[3]) and not _choice_site(r[0], r[2], bare_word=True)]
    default = [r for r in rows if (r[0], r[3].strip()) == MINIAPP_DEFAULT]
    if len(default) == 1:
        rows.remove(default[0])
    return rows
