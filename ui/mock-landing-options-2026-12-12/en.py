"""Bản tiếng Anh của landing H (bạn 16/12): demo (khung chat .tgw, màn app .tmk, máy hero .wall) giữ tiếng Việt.
Mỗi «đơn vị chữ» (phần tử chỉ chứa nội dung inline, nút là ranh giới) nhận data-en = HTML tiếng Anh;
thuộc tính (aria-label, title, alt) nhận data-en-a. Nút EN/VI ở header đổi tại chỗ, nhớ lựa chọn, ?lang=en mở thẳng tiếng Anh.
Bản dịch: en_map.py (khoá = HTML tiếng Việt đã bỏ icon robot, svg khác thành ⟦n⟧)."""
import re, sys, json, html as H
from pathlib import Path
from bs4 import BeautifulSoup, Comment, Doctype, NavigableString
from sections import botify, BI

SKIP = {"tgw", "tmk", "wall"}
INL = {"span", "a", "b", "i", "u", "em", "strong", "small", "br", "img", "code", "sup", "sub", "mark", "s", "time", "abbr", "svg",
       "path", "rect", "circle", "line", "polyline", "polygon", "g", "ellipse", "use", "defs", "label", "kbd", "q", "cite", "wbr"}
ATTRS = ("aria-label", "title", "alt", "placeholder")


ALLOW = {"tmh"}  # tiêu đề tính năng trong khung công cụ (.tmk) là chữ landing đã duyệt (A07.4–A07.11, B06.4–B06.6)


def skipped(e):
    for a in [e] + list(e.parents):
        if a.name in ("script", "style", "svg", "head", "noscript", "title", "template"):
            return True
        cl = set(a.get("class", []) or [])
        if cl & ALLOW:
            return False
        if cl & SKIP:
            return True
    return False


def hasblock(x):
    return any(d.name not in INL for d in x.find_all(True))


def units(soup):
    out, seen = [], set()
    for t in soup.find_all(string=True):
        if isinstance(t, (Comment, Doctype)) or not re.search("[A-Za-zÀ-ỹ]", t) or t.parent is None or skipped(t.parent):
            continue
        u = t.parent
        while (u.parent is not None and u.parent.name not in ("body", "[document]") and u.name in INL
               and not hasblock(u.parent) and not (set(u.parent.get("class", []) or []) & SKIP) and not (set(u.get("class", []) or []) & ALLOW)):
            u = u.parent
        if id(u) not in seen:
            seen.add(id(u)); out.append(u)
    return out


def clean(u):
    c = BeautifulSoup(u.decode_contents(), "html.parser")
    for sp in c.find_all("span"):
        if not sp.attrs and sp.find("svg", class_="bi") and all(isinstance(k, NavigableString) or (k.name == "svg" and "bi" in k.get("class", [])) for k in sp.children):
            sp.unwrap()
    for s in c.find_all("svg", class_="bi"):
        s.decompose()
    svgs = []
    for s in c.find_all("svg"):
        svgs.append(str(s)); s.replace_with("⟦%d⟧" % (len(svgs) - 1))
    t = re.sub(r"\s+", " ", str(c)).strip()
    return t, svgs


def norm(t):
    return re.sub(r"\s+", " ", t).strip()


def tr_attrs(frag, A):
    def rep(m):
        v = H.unescape(m.group(2))
        return '%s="%s"' % (m.group(1), H.escape(A[v], quote=True)) if v in A else m.group(0)
    return re.sub(r'\b(%s)="([^"]*)"' % "|".join(ATTRS), rep, frag)


def build(path, M, A, dump=None):
    doc = Path(path).read_text(encoding="utf-8")
    soup = BeautifulSoup(doc, "html.parser")
    us = units(soup)
    lines = doc.split("\n")
    offs = [0]
    for l in lines:
        offs.append(offs[-1] + len(l) + 1)
    ins, miss = [], []
    for u in us:
        key, svgs = clean(u)
        if key not in M:
            miss.append(key); continue
        en = M[key]
        if en is None:
            continue
        en = re.sub(r"⟦(\d+)⟧", lambda m: svgs[int(m.group(1))], en)
        en = tr_attrs(en, A)
        en = botify('<div data-page="x">' + en + "</div>", start='<div data-page="x">')[len('<div data-page="x">'):-len("</div>")]
        pos = offs[u.sourceline - 1] + u.sourcepos + 1 + len(u.name)
        ins.append((pos, ' data-en="%s"' % H.escape(en, quote=True)))
    # thuộc tính của phần tử ngoài đơn vị chữ (đơn vị đã mang bản dịch thuộc tính bên trong data-en)
    inside = set()
    for u in us:
        for d in u.find_all(True):
            inside.add(id(d))
    for e in soup.find_all(True):
        if id(e) in inside or e.sourceline is None or skipped(e) and e.name not in ("svg",):
            continue
        if skipped(e):
            continue
        a = {k: A[e[k]] for k in ATTRS if e.has_attr(k) and e[k] in A}
        miss += ["@" + e[k] for k in ATTRS if e.has_attr(k) and re.search("[À-ỹ]", e[k]) and e[k] not in A]
        if a:
            pos = offs[e.sourceline - 1] + e.sourcepos + 1 + len(e.name)
            ins.append((pos, " data-en-a='%s'" % H.escape(json.dumps(a, ensure_ascii=False), quote=False).replace("'", "&#39;")))
    if dump is not None:
        seen = []
        for k in miss:
            if k not in seen: seen.append(k)
        Path(dump).write_text(json.dumps(seen, ensure_ascii=False, indent=0), encoding="utf-8")
    for pos, s in sorted(ins, reverse=True):
        doc = doc[:pos] + s + doc[pos:]
    return doc, miss


def load(path="en_map.txt"):
    M, A, vi = {}, {}, None
    for line in Path(path).read_text(encoding="utf-8").split("\n"):
        for pre, d in (("vi: ", None), ("@vi: ", None)):
            pass
        if line.startswith("vi: ") or line.startswith("@vi: "):
            vi = line.split(": ", 1)[1]
        elif line.startswith("en: ") and vi is not None:
            M[norm(vi)] = line[4:]; vi = None
        elif line.startswith("@en: ") and vi is not None:
            A[vi] = line[5:]; vi = None
    return M, A


TITLE_EN = "TrueNest · Option H · Proposed"
RUNTIME = """<script>(function(){var D=document,R=D.documentElement,TV=D.title,TE=%s;
window.TNL=function(v,e){return R.lang==='en'?e:v};
function each(q,f){[].forEach.call(D.querySelectorAll(q),f)}
function set(l){l=l==='en'?'en':'vi';
 each('[data-en]',function(e){if(e._vi==null)e._vi=e.innerHTML;var h=l==='en'?e.getAttribute('data-en'):e._vi;if(e.innerHTML!==h)e.innerHTML=h});
 each('[data-en-a]',function(e){var a=JSON.parse(e.getAttribute('data-en-a'));if(!e._va){e._va={};for(var k in a)e._va[k]=e.getAttribute(k)}for(var k in a)e.setAttribute(k,l==='en'?a[k]:e._va[k])});
 R.lang=l;D.title=l==='en'?TE:TV;
 each('[data-lang-toggle]',function(b){b.textContent=l==='en'?'VI':'EN';b.setAttribute('aria-label',l==='en'?'Chuyển sang tiếng Việt':'Switch to English')});
 try{localStorage.setItem('tn-lang',l)}catch(e){}
 D.dispatchEvent(new CustomEvent('tn-lang',{detail:l}))}
window.TNsetLang=set;
D.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-lang-toggle]');if(b){e.preventDefault();set(R.lang==='en'?'vi':'en')}});
var q=/[?&]lang=(en|vi)\\b/.exec(location.search),s=null;try{s=localStorage.getItem('tn-lang')}catch(e){}
var l=q?q[1]:(s||'vi');if(l==='en'){if(D.readyState==='loading')D.addEventListener('DOMContentLoaded',function(){set('en')});else set('en')}})()</script>"""


if __name__ == "__main__":
    M, A = load()
    p = "h-chot/index.html"
    src = Path(p).read_text(encoding="utf-8")
    assert "data-en=" not in src, "en.py đã chạy trên tệp này; chạy lại build_dg.py + sections.py trước"
    # chữ không có dấu tiếng Việt (TrueNest, Premium, đường dẫn) giữ nguyên
    class Id(dict):
        def __contains__(self, k):
            return dict.__contains__(self, k) or not re.search("[À-ỹđĐ]", BeautifulSoup(k, "html.parser").get_text())
        def __getitem__(self, k):
            return dict.__getitem__(self, k) if dict.__contains__(self, k) else None
    MI = Id(M)
    doc, miss = build(p, MI, A, dump=sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else None)
    print("thiếu bản dịch:", len(set(miss)))
    if miss and "--force" not in sys.argv:
        sys.exit(1)
    doc = doc.replace("</head>", RUNTIME % json.dumps(TITLE_EN) + "</head>", 1)
    Path(p).write_text(doc, encoding="utf-8")
    print(p, "data-en:", doc.count(" data-en="), "data-en-a:", doc.count(" data-en-a="))
