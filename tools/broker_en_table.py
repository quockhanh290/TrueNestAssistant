"""In bang doi chieu vi->en tu webapp/broker_text.py, theo nhom (dong chu thich "# --- ... ---" trong bang).

Chay: python tools/broker_en_table.py > docs/design/broker-en-table.md
Dung de Khanh duyet cau chu tieng Anh truoc khi chup anh (BROKER-EN 03/12).
"""
import ast
import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "webapp" / "broker_text.py"


def rows():
    text = SRC.read_text(encoding="utf-8")
    tree = ast.parse(text)
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "EN")
    heads = {i + 1: m.group(1) for i, line in enumerate(text.splitlines())
             if (m := re.match(r"\s*# --- (.+?) ---", line))}
    group, out = "", []
    for k, v in zip(node.value.keys, node.value.values):
        for line in sorted(h for h in heads if h < k.lineno):
            group = heads[line]
        out.append((group, k.value, v.value))
    return out


def cell(s):
    return s.replace("|", "\\|").replace("\n", " ")


def main():
    print("# Bảng đối chiếu tiếng Anh — mini app môi giới v3\n")
    print("Nguồn: `webapp/broker_text.py`. Chỗ trống `{...}` là phần app tự điền (số, tên, bot).\n")
    group = None
    n = 0
    for g, vi, en in rows():
        if g != group:
            group = g
            print("\n## %s\n\n| # | Tiếng Việt (gốc) | English |\n|---|---|---|" % g)
        n += 1
        print("| %d | %s | %s |" % (n, cell(vi), cell(en)))


if __name__ == "__main__":
    main()
