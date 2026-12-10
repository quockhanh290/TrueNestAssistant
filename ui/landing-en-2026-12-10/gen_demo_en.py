"""LANDING-EN 10/12/2026: sinh ban English (khoa <k>-en) cho cac demo Daisy trong landing/src/js/home-3.js,
CHI tu bang Khanh da duyet nguyen van 10/12/2026 (daisy-demo-en.md muc A). Moi chuoi vi khop DUNG tung byte voi cot vi cua bang
-> thay bang cot en; chuoi khong co trong bang thi script DUNG (khong tu dich). Tin goc moi gioi dan vao (d:"me") giu tieng Viet.
Ban vi khong bi dong vao (chi them khoa moi cuoi tu dien). Chay lai nhieu lan an toan (xoa khoa -en cu roi sinh lai).
  python gen_demo_en.py            -> ghi home-3.js, in so chuoi da thay"""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
JS = ROOT / "landing" / "src" / "js" / "home-3.js"
LIVE = ["m1a", "m1b", "m1c", "v1", "v2", "dash", "m3", "b4", "mq", "mk", "inl", "m5"]   # demo co mat trong landing/src/pages/index.html
PRE = "window.TN_DEMOS="


def table():
    md = (HERE / "daisy-demo-en.md").read_text(encoding="utf-8")
    sec = md.split("## A.")[1].split("## B.")[0]
    conv = lambda c: c.replace("<br>", "\n").replace("\\|", "|")
    M = {}
    for ln in sec.splitlines():
        if not ln.startswith("|") or ln.startswith("|---") or ln.startswith("| Demo"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", ln)[1:-1]]
        assert len(cells) == 4, ln[:80]
        vi, en = conv(cells[1]), conv(cells[2])
        assert M.get(vi, en) == en, ("hai ban en cho mot cau vi", vi[:60])
        M[vi] = en
    return M


def _taps():
    """{khoa: [vi, en]} do tren man THAT; gom boi pack_img.py mini tu shots_*/taps(.json|-en.json) vao taps-en.json (co commit)."""
    f = HERE / "taps-en.json"
    return {k: tuple(v) for k, v in json.loads(f.read_text(encoding="utf-8")).items()} if f.is_file() else {}


def generate():
    """-> (noi dung home-3.js moi, bo dem chuoi). Khong ghi tep."""
    M = table()
    TAPS = _taps()
    raw = open(JS, encoding="utf-8", newline="").read()
    assert raw.startswith(PRE)
    tail = raw.rstrip()
    assert tail.endswith(";")
    demos = json.loads(tail[len(PRE):-1])
    assert json.dumps(demos, ensure_ascii=False) == tail[len(PRE):-1], "dinh dang home-3.js khac json.dumps mac dinh"
    for k in [k for k in demos if k.endswith("-en") and k[:-3] in LIVE]:
        del demos[k]
    n = {"name": 0, "text": 0, "row": 0, "tap": 0, "tab": 0, "fwd": 0}

    def tr(v, kind):
        if v not in M:
            raise SystemExit("KHONG co trong bang da duyet (%s): %r" % (kind, v[:90]))
        n[kind] += 1
        return M[v]

    for k in LIVE:
        sc = json.loads(json.dumps(demos[k]))
        sc["name"] = tr(sc["name"], "name")
        sc["lang"] = "en"
        if "only" in sc:
            sc["only"] = tr(sc["only"], "tab")
        for s in sc["steps"]:
            if "fwd" in s:
                s["fwd"] = tr(s["fwd"], "fwd")
            if "tab" in s:
                s["tab"] = tr(s["tab"], "tab")
            if s["k"] == "msg" and s.get("d") != "me":
                s["text"] = tr(s["text"], "text")
            if s["k"] == "tap" and not s.get("link"):
                s["t"] = tr(s["t"], "tap")
            for r in s.get("rows", []):
                for i, b in enumerate(r):
                    r[i] = tr(b, "row")
            if s["k"] == "app" and s.get("scr") == "dash":
                s["scr"] = "dash-en"
        # man mini app (nut «Mini app»): scr giu nguyen, trinh dien (home-4.js add) tu doi sang <scr>-en khi sc.lang = en;
        # toa do cham lay tu lan do tren man English (chi khi do vi cua cung khoa khop so trong JS => khong ghi de so cu da lech)
        if "mini" in sc:
            ms = sc["mini"] if isinstance(sc["mini"], list) else [sc["mini"]]
            for s in ms:
                if isinstance(s.get("tap"), list) and s.get("scr") in TAPS:
                    vi, en = TAPS[s["scr"]]
                    if all(abs(a - b) < 0.0011 for a, b in zip(vi, s["tap"])):
                        s["tap"] = en
        demos[k + "-en"] = sc
    return PRE + json.dumps(demos, ensure_ascii=False) + ";", n


def main():
    out, n = generate()
    open(JS, "w", encoding="utf-8", newline="").write(out)
    print("demo en:", len(LIVE), "| chuoi thay:", n, "| tong", sum(n.values()))


if __name__ == "__main__":
    main()
