"""ENREGRESS (10/12): ve cac man mini app moi gioi v3 o tieng Viet (khong chon ngon ngu, khong nap bang EN)
o commit cha va commit EN, so HTML tung byte.

Dung bo chay node cua tests/test_broker_en_03_12.py (du lieu gia ASCII_REPLIES, cung cho ca hai ben), nhung
tep JS lay tu cay WT (git worktree rieng) da checkout dung commit.

    python tools/enregress_render_vi.py <WT> <out.txt> <commit> [<commit> ...] [--modes data,network]

Moi commit: checkout <commit>^ trong WT, ve; checkout <commit>, ve; in man nao khac. Khong dung DB, khong mang.
"""
from __future__ import annotations

import difflib
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT))

import test_broker_en_03_12 as en  # noqa: E402
import test_v3_n1 as n1  # noqa: E402

n1.DRIVER = n1.DRIVER.replace(en._OLD_Q, en._NEW_Q)


def render_all(wt: pathlib.Path, modes):
    n1.V2 = wt / "webapp" / "static" / "v2"
    n1.V3 = wt / "webapp" / "static" / "v3"
    out = {}
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="enr_"))
    for path in en.SCREENS:
        for mode in modes:
            try:
                res = n1.run(tmp, en.scripts(None), path=path, mode=mode, replies=en.ASCII_REPLIES, prefs={},
                             name="vi_%s_%s" % (path, mode))
                out[(path, mode)] = res.get("html") or ""
            except Exception as exc:  # noqa: BLE001
                out[(path, mode)] = "<LOI %s>" % type(exc).__name__
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    modes = ["data"]
    for a in sys.argv[1:]:
        if a.startswith("--modes="):
            modes = a.split("=", 1)[1].split(",")
    wt, outfile, commits = pathlib.Path(args[0]), pathlib.Path(args[1]), args[2:]
    lines = []
    for c in commits:
        subprocess.run(["git", "-C", str(wt), "checkout", "-q", "--detach", c + "^"], check=True)
        a = render_all(wt, modes)
        subprocess.run(["git", "-C", str(wt), "checkout", "-q", "--detach", c], check=True)
        b = render_all(wt, modes)
        diff = [k for k in a if a[k] != b.get(k)]
        empty = sum(1 for k in a if not a[k] or a[k].startswith("<LOI"))
        lines.append("== %s: %d man x %s, khac %d, rong/loi o cha %d" % (c, len(a), ",".join(modes), len(diff), empty))
        for k in diff:
            d = [x for x in difflib.unified_diff(a[k].split(">"), b[k].split(">"), lineterm="", n=0)
                 if x[:1] in "+-" and not x.startswith(("+++", "---"))]
            lines.append("   %s [%s]: %s" % (k[0], k[1], " | ".join(s[:160] for s in d[:6])))
        print(lines[-1 - len(diff)], flush=True)
    outfile.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
