"""OPENPERF 14/12: bang trung vi / min / max thoi gian mo mini app tu cac dong `perf-open` trong webapp.log.

Chay: python tools/perf_open_report.py <webapp.log> [them.log ...]
VPS : /opt/truenest/venv/bin/python tools/perf_open_report.py /var/lib/truenest/staging/logs/webapp.log
Nhom theo platform (ios/android/tdesktop...) va theo ap/lanh cua telegram-web-app.js: tgsrc=cache -> ap, net -> lanh;
opaque (khac goc, khong co Timing-Allow-Origin, trinh duyet giau transferSize) doan theo tgd (thoi gian tai) <= 25 ms -> ap.
Don vi mili giay, tinh tu luc bat dau dieu huong. Chi doc, khong ghi gi.
"""
import re
import statistics
import sys
from collections import defaultdict

OPAQUE_WARM_MS = 25
METRICS = ("html", "tg", "js", "api1s", "api1", "hub", "splash", "res", "cached")
_LINE = re.compile(r"perf-open (.*)")
_PAIR = re.compile(r"(\w+)=(\S+)")


def parse_line(line):
    m = _LINE.search(line)
    if not m:
        return None
    row = {}
    for key, val in _PAIR.findall(m.group(1)):
        row[key] = val
    tg = re.fullmatch(r"(-|\d+)\((cache|net|opaque|none)\)", row.get("tg", ""))
    if not tg:
        return None
    row["tg"] = tg.group(1)
    row["tgsrc"] = tg.group(2)
    if "plat" not in row or "uid" not in row:
        return None
    return row


def _val(row, key):
    v = row.get(key)
    return int(v) if v is not None and v.isdigit() else None


def warmth(row):
    src = row["tgsrc"]
    if src == "cache":
        return "am"
    if src == "net":
        return "lanh"
    if src == "opaque":
        d = _val(row, "tgd")
        return "am~" if d is not None and d <= OPAQUE_WARM_MS else "lanh~"
    return "khong ro"


def read_rows(paths):
    rows = []
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                row = parse_line(line)
                if row:
                    rows.append(row)
    return rows


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["plat"], warmth(row))].append(row)
    out = []
    for (plat, warm), items in sorted(groups.items()):
        entry = {"plat": plat, "warm": warm, "n": len(items), "timeouts": sum(1 for r in items if r.get("to") == "1"), "m": {}}
        for key in METRICS:
            vals = [v for v in (_val(r, key) for r in items) if v is not None]
            if vals:
                entry["m"][key] = (int(statistics.median(vals)), min(vals), max(vals), len(vals))
        out.append(entry)
    return out


def render(rows):
    if not rows:
        return "Khong co dong perf-open nao."
    lines = ["perf-open: %d lan mo, %d nguoi dung" % (len(rows), len({r["uid"] for r in rows})),
             "Moi o: trung vi (min-max) ms; res/cached la so dem. am = telegram-web-app.js lay tu cache, lanh = tai mang, ~ = doan tu tgd."]
    for e in summarize(rows):
        lines.append("")
        lines.append("%s / %s  (n=%d, het 15 s=%d)" % (e["plat"], e["warm"], e["n"], e["timeouts"]))
        for key in METRICS:
            if key in e["m"]:
                med, lo, hi, n = e["m"][key]
                lines.append("  %-7s %6d  (%d-%d)  n=%d" % (key, med, lo, hi, n))
    return "\n".join(lines)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    print(render(read_rows(argv[1:])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
