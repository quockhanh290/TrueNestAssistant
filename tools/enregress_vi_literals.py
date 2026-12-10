"""ENREGRESS (10/12): so cac chuoi tieng Viet giua commit cha va commit EN.

Voi moi commit co BROKER-EN / BOTLANG / LEGAL-EN, lay moi tep san pham bi sua
(bo tests/, ui/, docs/), trich moi chuoi literal ('..', "..", `..`) co dau tieng
Viet o ban cha va ban con, roi bao:
  - MAT: chuoi Viet co o cha ma khong con nguyen van o con (vi bi doi/xoa)
  - MOI: chuoi Viet moi xuat hien o con
landing/src/strings.json: so rieng gia tri "vi" theo khoa.

Chay:  python tools/enregress_vi_literals.py [HEAD]   (mac dinh dfacfb24)
Thoat 0 luon; doc bang in ra.
"""
from __future__ import annotations

import collections
import json
import re
import subprocess
import sys

VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.I)
LIT = re.compile(r"""'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`""", re.S)
SKIP_PREFIX = ("tests/", "ui/", "UI/", "docs/", ".coord/", "zalo_bridge/test_")


def git(*a: str) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def show(rev: str, path: str) -> str:
    r = subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def vi_lits(src: str) -> collections.Counter:
    c = collections.Counter()
    for m in LIT.finditer(src):
        s = m.group(0)[1:-1]
        if VI.search(s):
            c[s] += 1
    return c


def landing_vi(src: str) -> dict:
    try:
        d = json.loads(src)
    except Exception:
        return {}
    out = {}

    def walk(o, p):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "vi" and isinstance(v, str):
                    out[p] = v
                else:
                    walk(v, f"{p}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{p}[{i}]")

    walk(d, "")
    return out


def main() -> None:
    head = sys.argv[1] if len(sys.argv) > 1 else "dfacfb24"
    commits = git("log", "--format=%h %s", "--no-merges", "--grep", "BROKER-EN", "--grep", "BOTLANG",
                  "--grep", "LEGAL-EN", head).splitlines()
    total_lost = 0
    for line in reversed(commits):
        h, subj = line.split(" ", 1)
        files = [f for f in git("show", "--name-only", "--format=", h).splitlines()
                 if f and not f.startswith(SKIP_PREFIX)]
        print(f"== {h} {subj[:90]}")
        for f in files:
            old, new = show(h + "^", f), show(h, f)
            if f.endswith("strings.json"):
                a, b = landing_vi(old), landing_vi(new)
                ch = [k for k in a if a.get(k) != b.get(k)]
                add = [k for k in b if k not in a]
                print(f"   {f}: vi doi {len(ch)}, vi moi {len(add)}")
                for k in ch[:10]:
                    print(f"      DOI {k}: {a[k][:70]!r} -> {b.get(k, '<mat>')[:70]!r}")
                total_lost += len(ch)
                continue
            if not f.endswith((".py", ".js", ".html", ".json")):
                continue
            a, b = vi_lits(old), vi_lits(new)
            lost = a - b
            gained = b - a
            # Buoc 2: chuoi mat co the chi bi tach ra boi T('..') / ${T('..')}. Cat chuoi mat thanh
            # doan chu (bo ${..}, {slot}, the HTML); doan nao co dau Viet ma khong con nguyen van
            # o ban con thi moi la chu Viet bi doi that.
            new_flat = WS.sub(" ", new)
            real = []
            for s in lost:
                for seg in SPLIT.split(s):
                    seg = WS.sub(" ", seg).strip(" .,:;-–·|()")
                    if VI.search(seg) and seg not in new_flat:
                        real.append((seg, s))
            if lost or gained:
                print(f"   {f}: MAT {sum(lost.values())}, MOI {sum(gained.values())}, DOAN DOI THAT {len(real)}")
            for seg, s in real[:40]:
                print(f"      DOI {seg[:90]!r}  <- {s[:80]!r}")
            total_lost += len(real)
    print(f"TONG doan chu Viet doi that: {total_lost}")


WS = re.compile(r"\s+")
SPLIT = re.compile(r"\$\{(?:[^{}]|\{[^{}]*\})*\}|\{\w+\}|<[^>]*>|[<>\"'=`]|\\n|\\u[0-9a-fA-F]{4}| \+ ")


if __name__ == "__main__":
    main()
