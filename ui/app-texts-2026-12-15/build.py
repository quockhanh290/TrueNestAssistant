"""Toàn bộ câu chữ của mini app (Khanh 15/12: «làm thêm bộ trang câu chữ app», bản bot ở ui/bot-texts-2026-12-14).

Quét:
  - Giao diện v3 đang dùng: webapp/static/v3/*.js. Bộ tách chuỗi JS tự viết (bỏ chú thích, regex, console.*),
    lấy mọi chuỗi '…' "…" `…` có chữ tiếng Việt; thẻ HTML trong chuỗi được bỏ, chỉ giữ chữ; ${…} giữ dạng {…}.
  - Câu máy chủ gửi ra app và trang công khai: webapp/*.py, dùng lại bộ quét AST của trang câu chữ bot.
Không quét: v2 (sắp bỏ), i18n-en.js (bảng dịch tiếng Anh, khoá là câu tiếng Việt đã có ở chỗ gốc), tests.
Chia nhóm: Môi giới / Người thuê / Quản trị / Dùng chung / Trang công khai. Mỗi trang phần ≤ ~380 KB vì trình xem chỉ hiện ~840 KB đầu.
Chạy: python3 ui/app-texts-2026-12-15/build.py   -> ui/app-texts-2026-12-15/index.html + phan/phan-*.html + cau-chu-app.md"""
import ast
import html
import importlib.util
import json
import re
import subprocess
from collections import OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("bottexts", ROOT / "ui" / "bot-texts-2026-12-14" / "build.py")
BT = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BT)
VI = BT.VI

# ---------- nhóm ----------
SHARED_JS = {"shell3.js", "ui3.js", "theme.js", "forms3.js", "listpick.js", "gmap-near.js"}
RENTER_JS = re.compile(r"^(pages-r3-|pages-schedule3|renter3)")
ADMIN_JS = re.compile(r"^(pages-admin|pilot-rows3|pages-pilotbug3)")
PUBLIC_PY = re.compile(r"^(share|broker_page|kho_public|landing_public|legal_public|premium_page|og_|photo_namebar|zalo_qr|public_)")
SKIP_JS = {"i18n-en.js"}


def group_of(rel):
    name = rel.rsplit("/", 1)[-1]
    if rel.endswith(".js"):
        if name in SHARED_JS:
            return "chung"
        if RENTER_JS.search(name):
            return "thue"
        if ADMIN_JS.search(name):
            return "admin"
        return "mg"
    if name in ("api_renter.py", "renter_text.py"):
        return "thue"
    if name in ("api_admin.py", "api_pilot.py"):
        return "admin"
    if PUBLIC_PY.search(name):
        return "congkhai"
    if name in ("server.py", "read_meter.py"):
        return "chung"
    return "mg"


# ---------- tách chuỗi JS ----------
REGEX_PREV = set("(,=:[!&|?{};+-*%<>~^") | {""}
KW_BEFORE_REGEX = {"return", "typeof", "case", "do", "else", "in", "of", "new", "delete", "void", "throw"}


def js_strings(src):
    """Trả về [(dòng, chuỗi, ngữ cảnh trước chuỗi)] của mọi chuỗi chữ trong mã JS; `…${x}…` thành `…{x}…`."""
    out, i, n, line = [], 0, len(src), 1
    last_sig, last_word = "", ""
    stack = []  # độ sâu {} bên trong ${…} của template đang mở

    def ctx(pos):
        ls = src.rfind("\n", 0, pos) + 1
        return src[ls:pos].strip()[-48:]

    def read_template(j):
        """đọc từ sau dấu ` tới dấu ` đóng; trả (chuỗi, vị trí sau, số dòng)."""
        buf, nl = [], 0
        while j < n:
            c = src[j]
            if c == "\\":
                buf.append(src[j:j + 2]); j += 2; continue
            if c == "`":
                return "".join(buf), j + 1, nl
            if c == "$" and src[j + 1:j + 2] == "{":
                depth, k = 1, j + 2
                while k < n and depth:
                    ch = src[k]
                    if ch in "'\"":
                        q = ch; k += 1
                        while k < n and src[k] != q:
                            k += 2 if src[k] == "\\" else 1
                    elif ch == "`":
                        _, k2, _nl = read_template(k + 1); k = k2 - 1
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                    k += 1
                expr = src[j + 2:k - 1]
                nl += expr.count("\n")
                buf.append("{" + re.sub(r"\s+", " ", expr).strip()[:60] + "}")
                j = k; continue
            if c == "\n":
                nl += 1
            buf.append(c); j += 1
        return "".join(buf), j, nl

    while i < n:
        c = src[i]
        if c == "\n":
            line += 1; i += 1; continue
        if c in " \t\r":
            i += 1; continue
        if src.startswith("//", i):
            j = src.find("\n", i); i = n if j < 0 else j; continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2); j = n if j < 0 else j + 2
            line += src[i:j].count("\n"); i = j; continue
        if c in "'\"":
            j, buf = i + 1, []
            while j < n and src[j] != c and src[j] != "\n":
                if src[j] == "\\":
                    buf.append(src[j:j + 2]); j += 2
                else:
                    buf.append(src[j]); j += 1
            out.append((line, "".join(buf), ctx(i)))
            i = j + 1; last_sig, last_word = "s", ""; continue
        if c == "`":
            s, j, nl = read_template(i + 1)
            out.append((line, s, ctx(i)))
            line += nl; i = j; last_sig, last_word = "s", ""; continue
        if c == "/" and (last_sig in REGEX_PREV or last_word in KW_BEFORE_REGEX):
            j, cls = i + 1, False
            while j < n and src[j] != "\n":
                ch = src[j]
                if ch == "\\":
                    j += 2; continue
                if ch == "[":
                    cls = True
                elif ch == "]":
                    cls = False
                elif ch == "/" and not cls:
                    break
                j += 1
            j += 1
            while j < n and src[j].isalpha():
                j += 1
            i = j; last_sig, last_word = "r", ""; continue
        m = re.match(r"[A-Za-z_$][\w$]*", src[i:i + 64])
        if m:
            last_word, last_sig = m.group(0), "w"; i += len(m.group(0)); continue
        m = re.match(r"\d[\w.]*", src[i:i + 32])
        if m:
            last_sig, last_word = "n", ""; i += len(m.group(0)); continue
        last_sig, last_word = c, ""; i += 1
    return out


TAG = re.compile(r"<[^<>]*>")
ENT = re.compile(r"&(nbsp|amp|lt|gt|quot|#39|rsaquo|middot|hellip|times|ndash|mdash);")


def clean(s):
    s = s.replace("\\n", "\n").replace("\\'", "'").replace('\\"', '"').replace("\\u00a0", " ")
    s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)
    s = html.unescape(ENT.sub(lambda m: "&" + m.group(1) + ";", s))
    s = TAG.sub(" · ", s)
    s = re.sub(r"(\s*·\s*)+", " · ", s)
    s = re.sub(r"[ \t]+", " ", s).strip(" ·\n")
    return s


SKIPCTX = re.compile(r"console\.\w+\($|\.(querySelector(All)?|getElementById|matches|closest|test|match|replace|split|indexOf|startsWith)\($|RegExp\($")


def collect_js():
    items = []
    for p in sorted((ROOT / "webapp" / "static" / "v3").glob("*.js")):
        if p.name in SKIP_JS:
            continue
        rel = p.relative_to(ROOT).as_posix()
        for ln, raw, cx in js_strings(p.read_text(encoding="utf-8")):
            if SKIPCTX.search(cx):
                continue
            t = clean(raw)
            if not VI.search(t) or not re.search(r"[^\W\d_]{2}", t) or BT.REGEXY.search(raw):
                continue
            items.append({"k": "man", "t": t, "f": rel, "l": ln, "fn": "", "w": cx})
    return items


class PV(BT.V):
    """Bộ quét AST của trang bot, nới luật: câu máy chủ gửi ra app chỉ cần có chữ tiếng Việt và ≥ 2 từ."""
    def _strnode(self, node):
        t = BT.text_of(node)
        if t is None:
            return False
        if BT.REGEXY.search(t) or not re.search(r"[^\W\d_]{2}", t):
            return True
        if VI.search(t) and "JSON" not in t and not t.lstrip().upper().startswith(("SELECT", "INSERT", "UPDATE", "CREATE", "DELETE")):
            if len(re.findall(r"\w+", t)) >= 2:
                self.add("cau", node, t)
        return True


def collect_py():
    items = []
    for p in sorted((ROOT / "webapp").glob("*.py")):
        rel = p.relative_to(ROOT).as_posix()
        src = p.read_text(encoding="utf-8")
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        v = PV(rel, src.splitlines())
        v.visit(tree)
        for it in v.items:
            it["k"] = "may"
            it["t"] = clean(it["t"]) if "<" in it["t"] else it["t"]
            if it["t"]:
                items.append(it)
    return items


def collect_renter():
    """App người thuê lấy chữ qua t('khoá') từ bảng renter/renter_text.py (máy chủ gửi kèm). Lấy câu tiếng Việt của:
    các bộ khoá máy chủ gửi cho app (PUBLIC_MINIAPP_TEXT_KINDS, PUBLIC_MINIAPP_EXTRA_TEXT_KINDS, SCHEDULE_KINDS)
    + mọi khoá t('…') trong giao diện v3 (khoá kết thúc bằng «_» là tiền tố: lấy mọi khoá bắt đầu như vậy)."""
    import sys
    sys.path.insert(0, str(ROOT))
    from renter import renter_text as R
    src = (ROOT / "renter" / "renter_text.py").read_text(encoding="utf-8")
    lines = src.splitlines()
    allkeys = list(OrderedDict.fromkeys(re.findall(r'"([a-z][a-z0-9_]+)":\s*[("f]', src)))
    want = OrderedDict()
    for k in tuple(R.PUBLIC_MINIAPP_TEXT_KINDS) + tuple(R.PUBLIC_MINIAPP_EXTRA_TEXT_KINDS) + tuple(R.SCHEDULE_KINDS):
        want[k] = "bộ khoá gửi app"
    for p in sorted((ROOT / "webapp" / "static" / "v3").glob("*.js")):
        for m in re.finditer(r"\bt\(\s*['\"]([a-z][a-z0-9_]+)['\"]", p.read_text(encoding="utf-8")):
            k = m.group(1)
            for kk in ([x for x in allkeys if x.startswith(k)] if k.endswith("_") else [k]):
                want.setdefault(kk, p.name)
    items = []
    for k, why in want.items():
        try:
            t = R.get(k, "vi")
        except Exception:  # noqa: BLE001 — khoá cần thêm chỗ điền: lấy câu thô
            t = None
        if not t or t == k:
            continue
        ln = next((i + 1 for i, l in enumerate(lines) if '"%s":' % k in l and t[:12] in l), None) or \
            next((i + 1 for i, l in enumerate(lines) if '"%s":' % k in l), 0)
        items.append({"k": "bang", "t": t, "f": "renter/renter_text.py", "l": ln, "fn": "", "w": "khoá «%s» · %s" % (k, why)})
    return items


GROUPS = OrderedDict([("mg", "Môi giới · mini app"), ("thue", "Người thuê · mini app"), ("chung", "Dùng chung · khung app, nút, ô nhập"),
                      ("admin", "Quản trị · mini app"), ("congkhai", "Trang công khai · trang giới thiệu căn /s/, trang cá nhân /m/, kho, Premium, Điều khoản")])
LAB = {"man": "Màn", "may": "Máy chủ", "bang": "Bảng câu"}


def main():
    items = collect_js() + collect_py() + collect_renter()
    head = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%h %ad", "--date=short"], capture_output=True, text=True).stdout.strip()
    groups = OrderedDict()
    for g in GROUPS:
        for it in sorted((i for i in items if group_of(i["f"]) == g), key=lambda i: (not i["f"].endswith(".js"), i["f"], i["l"])):
            groups.setdefault(g, OrderedDict()).setdefault(it["f"], []).append(it)
    cnt = {g: {k: sum(1 for i in items if group_of(i["f"]) == g and i["k"] == k) for k in LAB} for g in GROUPS}
    blocks = []
    for g, files in groups.items():
        for f, its in files.items():
            rows = "".join('<li class="it k-%s" data-k="%s"><span class="kb">%s</span><div class="tx">%s</div><div class="src">%s:%d%s%s</div></li>'
                           % (it["k"], it["k"], LAB[it["k"]], BT.render(it["t"]), html.escape(it["f"]), it["l"],
                              (" · " + html.escape(it["fn"])) if it["fn"] and it["fn"] != "(mức tệp)" else "",
                              (" · " + html.escape(str(it["w"]))) if it["w"] else "") for it in its)
            blocks.append((g, f, '<details class="file" open><summary><code>%s</code> <span class="n">%d</span></summary><ul>%s</ul></details>'
                           % (html.escape(f), len(its), rows)))
    css = (ROOT / "webapp" / "static" / "v3" / "tokens.css").read_text(encoding="utf-8")

    def page(bl, note=""):
        secs, cur = [], None
        for g, f, h in bl:
            if g != cur:
                if cur is not None:
                    secs.append("</section>")
                c = cnt[g]
                secs.append('<section id="%s" class="bot"><h2>%s</h2><p class="meta">Cả nhóm: %d chữ trên màn · %d câu máy chủ · %d câu bảng · %d tệp</p>'
                            % (g, GROUPS[g], c["man"], c["may"], c["bang"], len(groups[g])))
                cur = g
            secs.append(h)
        secs.append("</section>")
        return PAGE % {"head": html.escape(head) + note, "secs": "".join(secs), "total": len(items), "css": css}

    (HERE / "index.html").write_text(page(blocks), encoding="utf-8")
    # MD 15/12 (Khanh: «xuất thành file md»): cùng nội dung, một tệp, nhóm → tệp → từng dòng
    def md_text(t):
        return re.sub(r"\s*\n\s*", " ⏎ ", t).replace("|", "\\|").strip()
    md = ["# Toàn bộ câu chữ mini app TrueNest", "",
          "Quét tự động từ mã nguồn (commit %s), %d mục. Dựng bằng `python3 ui/app-texts-2026-12-15/build.py`." % (head, len(items)), "",
          "- **Màn**: chữ viết trong giao diện v3 (tiêu đề, nhãn, nút, trạng thái rỗng/lỗi…). Thẻ HTML đã bỏ, các mảnh chữ nối bằng « · ».",
          "- **Máy chủ**: câu máy chủ soạn rồi gửi ra app hoặc trang công khai.",
          "- **Bảng câu**: câu tiếng Việt app người thuê đọc qua khoá từ `renter/renter_text.py` (dùng chung với bot Ember).",
          "- `{…}` là dữ liệu điền lúc chạy; « ⏎ » là xuống dòng. Mỗi dòng ghi `tệp:dòng` và đoạn mã ngay trước chuỗi.", "",
          "## Mục lục", ""]
    for g in groups:
        c = cnt[g]
        md.append("- [%s](#%s): %d chữ trên màn · %d câu máy chủ · %d câu bảng · %d tệp"
                  % (GROUPS[g], re.sub(r"[^\w\- ]", "", GROUPS[g].lower()).strip().replace(" ", "-"), c["man"], c["may"], c["bang"], len(groups[g])))
    for g, files in groups.items():
        md += ["", "## " + GROUPS[g], ""]
        for f, its in files.items():
            md += ["", "### `%s` (%d)" % (f, len(its)), ""]
            for it in its:
                w = (" · " + str(it["w"]).replace("`", "'")) if it["w"] else ""
                md.append("- **%s** · %s  \n  `%s:%d%s`" % (LAB[it["k"]], md_text(it["t"]), it["f"].rsplit("/", 1)[-1], it["l"], w))
    (HERE / "cau-chu-app.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    parts, curp, size = [], [], 0
    for b in blocks:
        n = len(b[2].encode("utf-8"))
        if curp and (size + n > 380_000 or curp[-1][0] != b[0]):
            parts.append(curp); curp, size = [], 0
        curp.append(b); size += n
    parts.append(curp)
    pdir = HERE / "phan"
    pdir.mkdir(exist_ok=True)
    for old in pdir.glob("phan-*.html"):
        old.unlink()
    for i, pb in enumerate(parts, 1):
        note = " · PHẦN %d/%d: %s → %s" % (i, len(parts), pb[0][1], pb[-1][1])
        (pdir / ("phan-%d.html" % i)).write_text(page(pb, note), encoding="utf-8")
        print("phan-%d" % i, GROUPS[pb[0][0]].split(" ·")[0], pb[0][1], "->", pb[-1][1], len(pb), "tệp",
              len(page(pb).encode()) // 1024, "KB")
    print("ok", len(items), json.dumps(cnt))


PAGE = (BT.PAGE.replace("Toàn bộ câu chữ bot TrueNest", "Toàn bộ câu chữ mini app TrueNest")
        .replace("""Quét tự động từ mã nguồn (commit %(head)s), %(total)d mục: <b>Tin</b> = chữ bot gửi trực tiếp (tin nhắn, chú thích ảnh, thông báo nổi), <b>Nút</b> = nhãn nút,
<b>Câu</b> = câu soạn sẵn trong hằng, bảng câu hoặc biến rồi mới gửi. Phần <span class="ph">{…}</span> là dữ liệu điền lúc chạy (tên khách, giá…).
Bot người thuê có nhiều ngôn ngữ: phần «Câu» chỉ lấy câu tiếng Việt. Mỗi dòng ghi tệp:dòng · hàm · biến/khoá.""",
                 """Quét tự động từ mã nguồn (commit %(head)s), %(total)d mục: <b>Màn</b> = chữ viết trong giao diện v3 (tiêu đề, nhãn, nút, trạng thái rỗng/lỗi…),
<b>Máy chủ</b> = câu máy chủ soạn rồi gửi ra app hoặc trang công khai. Thẻ HTML trong chuỗi đã bỏ, các mảnh chữ nối bằng « · ». Phần <span class="ph">{…}</span> là dữ liệu điền lúc chạy.
<b>Bảng câu</b> = câu tiếng Việt app người thuê đọc qua khoá từ <code>renter/renter_text.py</code> (bảng này dùng chung với bot Ember, nên các câu này cũng có ở bộ trang câu chữ bot 14/12). Câu bot Daisy, Ember xem ở bộ trang bot. Mỗi dòng ghi tệp:dòng · đoạn mã ngay trước chuỗi.""")
        .replace("""<button data-f="tin" aria-pressed="false">Tin</button><button data-f="nut" aria-pressed="false">Nút</button><button data-f="cau" aria-pressed="false">Câu</button>
<a href="#daisy">Daisy</a><a href="#ember">Ember</a><a href="#ops">Vận hành</a>""",
                 """<button data-f="man" aria-pressed="false">Màn</button><button data-f="may" aria-pressed="false">Máy chủ</button><button data-f="bang" aria-pressed="false">Bảng câu</button>
<a href="#mg">Môi giới</a><a href="#thue">Người thuê</a><a href="#chung">Dùng chung</a><a href="#admin">Quản trị</a><a href="#congkhai">Trang công khai</a>""")
        .replace(".k-tin .kb{color:var(--b-link)}.k-nut .kb{color:var(--b-signal)}", ".k-man .kb{color:var(--b-link)}.k-may .kb{color:var(--b-signal)}.k-bang .kb{color:var(--b-ink)}")
        .replace('placeholder="Tìm chữ, tên tệp, tên hàm…"', 'placeholder="Tìm chữ, tên tệp…"'))
assert "Màn</button>" in PAGE and "mini app" in PAGE

if __name__ == "__main__":
    main()
