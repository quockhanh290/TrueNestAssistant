"""Toàn bộ câu chữ của bot (Khanh 14/12: «không phải câu trên trang H, mà là tất cả các câu của bot»).

Quét mã nguồn Python của hai bot (Daisy môi giới: bot.py + các gói; Ember người thuê: renter_bot.py + renter/) bằng AST,
gom mọi chuỗi bot gửi ra, chia 3 loại:
  tin   — đối số chữ của reply_text / edit_message_text / send_message / caption / answer (tin, chú thích ảnh, thông báo nổi);
  nut   — nhãn nút InlineKeyboardButton / KeyboardButton;
  cau   — câu tiếng Việt soạn sẵn ở hằng, bảng câu, biến, giá trị trả về (rồi mới được gửi).
Bỏ: docstring, log, print, exception, SQL, regex, prompt AI (gói ai/, chuỗi có «JSON»), chuỗi tiếng Việt quá ngắn (từ khoá dò tin).
f-string giữ chỗ trống {biểu thức}; chuỗi nối bằng + gộp thành một câu.
Chạy: python3 ui/bot-texts-2026-12-14/build.py   -> ui/bot-texts-2026-12-14/index.html"""
import ast
import html
import json
import re
import subprocess
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "index.html"
SRC = ["bot.py", "renter_bot.py", "bridge_numbers.py", "bridge_save.py", "account", "broker_clients", "core", "intake",
       "listings", "reminders", "renter", "db", "media", "moderation", "geo", "tgkit"]
SEND = {"reply_text", "edit_message_text", "send_message", "reply_html", "reply_markdown", "answer", "edit_text",
        "answer_callback_query", "edit_message_caption", "reply_photo", "send_photo", "reply_document", "send_document",
        "reply_media_group", "send_media_group", "reply_video", "send_video", "copy_message", "reply_animation"}
BUTTON = {"InlineKeyboardButton", "KeyboardButton"}
SKIPCALL = {"debug", "info", "warning", "warn", "error", "exception", "critical", "log", "print", "compile", "search",
            "match", "fullmatch", "findall", "finditer", "sub", "subn", "split", "execute", "executemany", "executescript",
            "startswith", "endswith", "replace", "strip", "lstrip", "rstrip", "getenv", "get_env", "fromisoformat", "strftime",
            "strptime", "join_path"}
VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.I)
REGEXY = re.compile(r"\(\?[:!=<]|\\[sbdwSWB]|\[\^|\w\|\w|\)\?")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐✅❌]")


def text_of(node):
    """Chuỗi chữ của một nút AST (hằng, f-string, nối bằng +, % hay .format), hoặc None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        out = []
        for v in node.values:
            if isinstance(v, ast.Constant):
                out.append(str(v.value))
            elif isinstance(v, ast.FormattedValue):
                out.append("{" + ast.unparse(v.value) + "}")
        return "".join(out)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = text_of(node.left), text_of(node.right)
        if a is None and b is None:
            return None
        return (a if a is not None else "{" + ast.unparse(node.left) + "}") + (b if b is not None else "{" + ast.unparse(node.right) + "}")
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
        return text_of(node.left)
    if isinstance(node, ast.IfExp):
        return None
    return None


def callname(call):
    f = call.func
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""


class V(ast.NodeVisitor):
    def __init__(self, rel, lines):
        self.rel, self.lines, self.items, self.fn, self.skip = rel, lines, [], ["(mức tệp)"], 0
        self.ctx = []

    def add(self, kind, node, txt, where=""):
        if txt is None or not txt.strip():
            return
        self.items.append({"k": kind, "t": txt, "f": self.rel, "l": node.lineno, "fn": self.fn[-1], "w": where})

    # hàm: ghi tên, bỏ docstring
    def _func(self, node):
        self.fn.append(node.name)
        body = node.body
        if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
            body = body[1:]
        for st in body:
            self.visit(st)
        for d in node.decorator_list:
            self.visit(d)
        self.fn.pop()
    visit_FunctionDef = visit_AsyncFunctionDef = _func

    def visit_ClassDef(self, node):
        self.fn.append(node.name)
        body = node.body
        if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
            body = body[1:]
        for st in body:
            self.visit(st)
        self.fn.pop()

    def visit_Module(self, node):
        body = node.body
        if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
            body = body[1:]
        for st in body:
            self.visit(st)

    def visit_Expr(self, node):
        if isinstance(node.value, (ast.Constant, ast.JoinedStr)):   # docstring / chuỗi đứng một mình
            return
        self.generic_visit(node)

    def visit_Raise(self, node):
        return

    def visit_Assert(self, node):
        return

    def visit_Call(self, node):
        name = callname(node)
        if name in SKIPCALL:
            return
        if name in BUTTON:
            arg = node.args[0] if node.args else next((k.value for k in node.keywords if k.arg == "text"), None)
            if arg is not None:
                t = text_of(arg)
                if t is not None:
                    self.add("nut", arg, t)
                else:
                    self.visit(arg)
            for a in node.args[1:]:
                self.visit(a)
            for k in node.keywords:
                if k.arg not in ("text", "callback_data", "url"):
                    self.visit(k.value)
            self.visit(node.func)
            return
        if name in SEND:
            cands = list(node.args[:2]) + [k.value for k in node.keywords if k.arg in ("text", "caption")]
            for a in cands:
                t = text_of(a)
                if t is not None:
                    self.add("tin", a, t, name)
                else:
                    self.visit(a)
            for a in node.args[2:]:
                self.visit(a)
            for k in node.keywords:
                if k.arg not in ("text", "caption", "parse_mode", "callback_data", "url"):
                    self.visit(k.value)
            self.visit(node.func)
            return
        self.generic_visit(node)

    def _strnode(self, node):
        t = text_of(node)
        if t is None:
            return False
        if REGEXY.search(t) or not re.search(r"[^\W\d_]{2}", t):   # biểu thức dò tin / từ khoá a|b / emoji đứng riêng
            return True
        if VI.search(t) and "JSON" not in t and not t.lstrip().upper().startswith(("SELECT", "INSERT", "UPDATE", "CREATE", "DELETE")):
            words = len(re.findall(r"\w+", t))
            if words >= 3 or "\n" in t or EMOJI.search(t) or "{" in t:
                self.add("cau", node, t)
        return True

    def visit_Constant(self, node):
        self._strnode(node)

    def visit_JoinedStr(self, node):
        self._strnode(node)

    def visit_BinOp(self, node):
        if not self._strnode(node):
            self.generic_visit(node)

    def visit_Dict(self, node):
        for k, v in zip(node.keys, node.values):
            if k is not None and isinstance(k, ast.Constant) and text_of(v) is not None:
                before = len(self.items)
                self.visit(v)
                for it in self.items[before:]:
                    it["w"] = it["w"] or "khoá «%s»" % k.value
            else:
                if k is not None and not isinstance(k, ast.Constant):
                    self.visit(k)
                self.visit(v)

    def visit_Assign(self, node):
        before = len(self.items)
        self.visit(node.value)
        tgt = ", ".join(ast.unparse(t) for t in node.targets)[:60]
        for it in self.items[before:]:
            it["w"] = it["w"] or tgt


# bảng dịch Việt→Anh (khoá là chính câu tiếng Việt đã có ở chỗ gốc): bỏ để không đếm trùng
SKIPFILE = re.compile(r"^core/bot_text_en_")
OPS = re.compile(r"(^tgkit/|ops_|admin|/pilot_|billing)")


def bot_of(rel):
    if rel.startswith(("renter/", "renter_bot")):
        return "ember"
    return "ops" if OPS.search(rel) else "daisy"


def collect():
    files = []
    for s in SRC:
        p = ROOT / s
        files += [p] if p.is_file() else sorted(p.rglob("*.py"))
    items = []
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        if "/tests/" in rel or rel.endswith("_test.py") or "__pycache__" in rel or SKIPFILE.search(rel):
            continue
        src = p.read_text(encoding="utf-8")
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        v = V(rel, src.splitlines())
        v.visit(tree)
        items += v.items
    return items


def render(t):
    s = html.escape(t)
    s = re.sub(r"&lt;(/?)(b|i|u|s|code|pre|blockquote)&gt;", r"<\1\2>", s)
    s = re.sub(r"\{([^{}]{1,80})\}", r'<span class="ph">{\1}</span>', s)
    return s.replace("\n", "<br>")


def main():
    items = collect()
    try:
        head = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%h %ad", "--date=short"], capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        head = ""
    groups = OrderedDict()
    for bot in ("daisy", "ember", "ops"):
        for it in sorted((i for i in items if bot_of(i["f"]) == bot), key=lambda i: (i["f"], i["l"])):
            groups.setdefault(bot, OrderedDict()).setdefault(it["f"], []).append(it)
    cnt = {b: {k: sum(1 for i in items if bot_of(i["f"]) == b and i["k"] == k) for k in ("tin", "nut", "cau")} for b in ("daisy", "ember", "ops")}
    lab = {"tin": "Tin", "nut": "Nút", "cau": "Câu"}
    titles = {"daisy": "Daisy · bot môi giới", "ember": "Ember · bot người thuê", "ops": "Vận hành · tin gửi quản trị (bot ops, cảnh báo, hoá đơn)"}
    blocks = []                      # (bot, tệp, html khối tệp) theo đúng thứ tự trang đầy đủ
    for bot, files in groups.items():
        for f, its in files.items():
            rows = []
            for it in its:
                rows.append('<li class="it k-%s" data-k="%s"><span class="kb">%s</span><div class="tx">%s</div><div class="src">%s:%d · %s%s</div></li>'
                            % (it["k"], it["k"], lab[it["k"]], render(it["t"]), html.escape(it["f"]), it["l"], html.escape(it["fn"]),
                               (" · " + html.escape(str(it["w"]))) if it["w"] else ""))
            blocks.append((bot, f, '<details class="file" open><summary><code>%s</code> <span class="n">%d</span></summary><ul>%s</ul></details>'
                           % (html.escape(f), len(its), "".join(rows))))
    css = (ROOT / "webapp" / "static" / "v3" / "tokens.css").read_text(encoding="utf-8")

    def page(bl, note=""):
        secs, cur = [], None
        for bot, f, h in bl:
            if bot != cur:
                if cur is not None:
                    secs.append("</section>")
                c = cnt[bot]
                secs.append('<section id="%s" class="bot"><h2>%s</h2><p class="meta">Cả bot: %d tin · %d nút · %d câu soạn sẵn · %d tệp</p>'
                            % (bot, titles[bot], c["tin"], c["nut"], c["cau"], len(groups[bot])))
                cur = bot
            secs.append(h)
        secs.append("</section>")
        return PAGE % {"head": html.escape(head) + note, "secs": "".join(secs), "total": len(items), "css": css}

    OUT.write_text(page(blocks), encoding="utf-8")
    # PHAN 14/12: trình xem chỉ hiện ~840 KB đầu của trang đầy đủ -> thêm các trang phần, mỗi phần <= ~380 KB và chỉ một bot
    parts, curp, size = [], [], 0
    for b in blocks:
        n = len(b[2].encode("utf-8"))
        if curp and (size + n > 380_000 or curp[-1][0] != b[0]):
            parts.append(curp); curp, size = [], 0
        curp.append(b); size += n
    parts.append(curp)
    pdir = OUT.parent / "phan"
    pdir.mkdir(exist_ok=True)
    for old in pdir.glob("phan-*.html"):
        old.unlink()
    for i, pb in enumerate(parts, 1):
        note = " · PHẦN %d/%d: %s → %s" % (i, len(parts), pb[0][1], pb[-1][1])
        (pdir / ("phan-%d.html" % i)).write_text(page(pb, note), encoding="utf-8")
        print("phan-%d" % i, titles[pb[0][0]].split(" ·")[0], pb[0][1], "->", pb[-1][1], len(pb), "tệp")
    print("ok", OUT, len(items), json.dumps(cnt))


PAGE = """<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Toàn bộ câu chữ bot TrueNest</title><style>%(css)s
*{box-sizing:border-box}body{margin:0;background:var(--b-bg);color:var(--b-ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
header{position:sticky;top:0;z-index:2;background:var(--b-bg);border-bottom:1px solid var(--b-line);padding:14px 18px}
header h1{margin:0 0 4px;font-size:20px}header p{margin:0 0 8px;font-size:13px;opacity:.8;max-width:980px}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.bar input{flex:1 1 260px;font:inherit;padding:7px 11px;border-radius:10px;border:1px solid var(--b-line);background:var(--b-surface);color:inherit}
.bar button,.bar a{font:inherit;font-size:13px;padding:6px 11px;border-radius:999px;border:1px solid var(--b-line);background:var(--b-surface);color:inherit;cursor:pointer;text-decoration:none}
.bar button[aria-pressed=true]{background:var(--b-primary);color:var(--b-on-primary);border-color:transparent}
main{max-width:1100px;margin:auto;padding:8px 18px 60px}h2{margin:28px 0 2px}.meta{margin:0 0 10px;opacity:.75;font-size:13px}
.file{margin:8px 0;border:1px solid var(--b-line);border-radius:12px;background:var(--b-surface)}
.file summary{cursor:pointer;padding:8px 12px;font-size:14px}.file .n{opacity:.6;font-size:12px}
ul{list-style:none;margin:0;padding:0 12px 8px}.it{display:grid;grid-template-columns:44px 1fr;gap:2px 10px;padding:8px 0;border-top:1px solid var(--b-line)}
.kb{grid-row:span 2;font-size:11px;font-weight:700;text-align:center;border-radius:6px;padding:2px 0;height:fit-content;border:1px solid currentColor;opacity:.85}
.k-tin .kb{color:var(--b-link)}.k-nut .kb{color:var(--b-signal)}
.k-nut .tx{display:inline-block;justify-self:start;padding:3px 12px;border-radius:8px;border:1px solid var(--b-line)}
.tx{word-wrap:break-word}.src{font-size:11.5px;opacity:.6;font-family:ui-monospace,monospace}
.ph{font-family:ui-monospace,monospace;font-size:12.5px;padding:0 3px;border-radius:4px;background:var(--b-surface-2);border:1px dashed var(--b-line)}
.hide{display:none}
</style></head><body>
<header><h1>Toàn bộ câu chữ bot TrueNest</h1>
<p>Quét tự động từ mã nguồn (commit %(head)s), %(total)d mục: <b>Tin</b> = chữ bot gửi trực tiếp (tin nhắn, chú thích ảnh, thông báo nổi), <b>Nút</b> = nhãn nút,
<b>Câu</b> = câu soạn sẵn trong hằng, bảng câu hoặc biến rồi mới gửi. Phần <span class="ph">{…}</span> là dữ liệu điền lúc chạy (tên khách, giá…).
Bot người thuê có nhiều ngôn ngữ: phần «Câu» chỉ lấy câu tiếng Việt. Mỗi dòng ghi tệp:dòng · hàm · biến/khoá.</p>
<div class="bar"><input id="q" type="search" placeholder="Tìm chữ, tên tệp, tên hàm…"><button data-f="all" aria-pressed="true">Tất cả</button><button data-f="tin" aria-pressed="false">Tin</button><button data-f="nut" aria-pressed="false">Nút</button><button data-f="cau" aria-pressed="false">Câu</button>
<a href="#daisy">Daisy</a><a href="#ember">Ember</a><a href="#ops">Vận hành</a><button id="fold" aria-pressed="false">Thu gọn tệp</button><span id="cnt"></span></div></header>
<main>%(secs)s</main>
<script>
if(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)document.documentElement.dataset.scheme="dark";
(function(){var q=document.getElementById('q'),f='all',its=[].slice.call(document.querySelectorAll('.it')),files=[].slice.call(document.querySelectorAll('.file')),cnt=document.getElementById('cnt');
its.forEach(function(e){e._s=e.textContent.toLowerCase()});
function run(){var s=q.value.trim().toLowerCase(),n=0;its.forEach(function(e){var ok=(f==='all'||e.dataset.k===f)&&(!s||e._s.indexOf(s)>=0);e.classList.toggle('hide',!ok);if(ok)n++});
files.forEach(function(d){d.classList.toggle('hide',!d.querySelector('.it:not(.hide)'))});cnt.textContent=n+' mục'}
q.addEventListener('input',run);[].forEach.call(document.querySelectorAll('[data-f]'),function(b){b.addEventListener('click',function(){f=b.dataset.f;[].forEach.call(document.querySelectorAll('[data-f]'),function(x){x.setAttribute('aria-pressed',x===b)});run()})});
var fold=document.getElementById('fold');fold.addEventListener('click',function(){var o=fold.getAttribute('aria-pressed')!=='true';fold.setAttribute('aria-pressed',o);fold.textContent=o?'Mở hết tệp':'Thu gọn tệp';files.forEach(function(d){d.open=!o})});run()})();
</script></body></html>"""

if __name__ == "__main__":
    main()
