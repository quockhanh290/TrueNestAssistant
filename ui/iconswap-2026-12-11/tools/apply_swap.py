"""TAM: thay icon dat ten bang Lucide 1.89 de TRUNG chup anh 'sau'. Khong commit; xong thi git checkout. Dung: apply_swap.py <repo> <lucide_dir>"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mapping import NAMED, KEEP
REPO, LUC = sys.argv[1], sys.argv[2]
lib = {}
for f in glob.glob(os.path.join(LUC, "package", "icons", "*.svg")):
    s = open(f, encoding="utf-8").read()
    lib[os.path.basename(f)[:-4]] = re.sub(r"\s+", " ", re.search(r"<svg[^>]*>(.*)</svg>", s, re.S).group(1)).strip().replace('> <', '><').replace(' />', '/>')
TABLE = re.compile(r"""(^\s*,?\s*'?)([A-Za-z][A-Za-z0-9_]*)('?\s*:\s*')(<(?:path|circle|rect|line|polyline|polygon|ellipse|g)[^']*)(')""", re.M)
n = 0
for rel in ("webapp/static/v2/ui2.js", "webapp/broker_page_icons.py", "webapp/static/landing/demo.js", "webapp/static/kho/kho-ui.js"):
    p = os.path.join(REPO, rel); src = open(p, encoding="utf-8").read()

    def sub(m):
        global n
        k = m.group(2)
        if k in KEEP or k not in NAMED:
            return m.group(0)
        n += 1
        return m.group(1) + k + m.group(3) + lib[NAMED[k][0]].replace("'", "\\'") + m.group(5)
    open(p, "w", encoding="utf-8", newline="").write(TABLE.sub(sub, src))
p = os.path.join(REPO, "webapp", "share.py"); src = open(p, encoding="utf-8").read()


def ssub(m):
    global n
    k = m.group(1)
    if k in KEEP or k not in NAMED:
        return m.group(0)
    n += 1
    return '<symbol id="%s"%s>%s</symbol>' % (k, m.group(2), lib[NAMED[k][0]])
open(p, "w", encoding="utf-8", newline="").write(re.sub(r'<symbol id="([^"]+)"([^>]*)>(.*?)</symbol>', ssub, src, flags=re.S))
print("da thay", n)

