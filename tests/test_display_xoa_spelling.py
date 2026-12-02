"""17/11 (Khanh): shown text spells it 'Xóa/xóa' (sign on the o), never 'Xoá/xoá'. Comments are left alone."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = "account broker_clients core db intake listings media renter webapp tgkit whatsapp_bridge zalo_bridge".split()   # cầu: thử WA staging 27/11 "Đã huỷ liên kết"
OLD = re.compile(r"[Xx]oá|[Hh]uỷ")


def _shown(line, path):
    st = line.strip()
    if st.startswith(("#", "//", "/*", "*", "_GUIDED_CANCEL_WORDS")) or '"""' in st:  # that set matches what the broker TYPES
        return ""
    m = re.search(r"\s//\s", line) if path.endswith(".js") else re.search(r"\s#\s", line)
    return line[:m.start()] if m else line


def test_no_displayed_xoa_with_old_spelling():
    scanned, bad = 0, []
    for d in DIRS:
        for r, _, fs in os.walk(os.path.join(ROOT, d)):
            if "node_modules" in r:
                continue
            for f in fs:
                if not f.endswith((".py", ".js")) or f.startswith("test_"):
                    continue
                p = os.path.join(r, f)
                in_doc = False       # inside a multi-line """docstring""": a comment, left alone like "#" lines
                for n, line in enumerate(open(p, encoding="utf-8"), 1):
                    scanned += 1
                    if in_doc or '"""' in line:
                        if line.count('"""') % 2:
                            in_doc = not in_doc
                        if in_doc or '"""' in line.strip():
                            continue
                    if OLD.search(_shown(line, p)):
                        bad.append(f"{os.path.relpath(p, ROOT)}:{n}")
    assert scanned > 10000, "scan walked nothing"
    assert not bad, bad[:10]
