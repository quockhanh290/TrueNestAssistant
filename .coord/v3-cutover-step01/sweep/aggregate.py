"""Gom results/*.json thành routes.json, summary.json, summary.md và thư mục chua-co-mau."""
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHOTS = ROOT / "ui" / "v3-cutover-sweep-2026-11-27"
MAP = (ROOT / "docs" / "design" / "v3-page-map-2026-11-23.md").read_text(encoding="utf-8")

routes = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "results").glob("route-*.json"))]
states = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "results").glob("state-*.json"))]

# mẫu duyệt theo bản đồ trang: cột "Mẫu v3"
cells = {}
for line in MAP.splitlines():
    m = re.match(r"\|\s*([\d–b-]+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|", line)
    if m:
        for r in re.findall(r"`([^`]+)`", m.group(2)):
            cells[r] = m.group(3)
            if r.startswith(":"):
                cells["/tools/templates/" + r] = m.group(3)


def no_mock(pattern):
    if pattern == "/tools":
        return False  # đã bỏ trang
    c = cells.get(pattern)
    if c is None:
        return True
    return bool(re.search(r"CHƯA|chưa có mẫu", c))


for r in routes:
    r["no_mock"] = no_mock(r["pattern"])
    r["map_cell"] = cells.get(r["pattern"], "(không có trong bản đồ)")[:70]

(HERE / "routes.json").write_text(json.dumps([{k: r[k] for k in ("n", "pattern", "group", "path")} for r in routes],
                                              ensure_ascii=False, indent=1), encoding="utf-8")
(HERE / "summary.json").write_text(json.dumps({"routes": routes, "states": states}, ensure_ascii=False, indent=1), encoding="utf-8")

mg = [r for r in routes if r["group"] == "mg"]
ad = [r for r in routes if r["group"] == "admin"]
white = [r for r in routes if r.get("blank")]
cons = [r for r in routes if r.get("errors")]
back_bad = [r for r in routes if not r.get("back_state_ok", False) or r.get("back_ok") is False]
v2 = [r for r in routes if r.get("v2")]
L = ["# Quét route v3 390px (27/11/2026)", "",
     "Môi giới %d (+ /tools v2 ngoài kế hoạch %d), admin %d. TRẮNG %d, lỗi console %d, Back sai %d, cờ V2 %d." % (
         len([r for r in mg]), len([r for r in routes if r["group"] == "mg-v2"]), len(ad), len(white), len(cons), len(back_bad), len(v2)),
     "Lõi v2 không tính cờ: platform, api2, router, ui2, forms, status-banner, renter-fallback.", "",
     "| NN | Route | Trắng | Console | Back hiện/ẩn | Back bấm -> | Nguồn | V2 | Chữ đầu |", "|---|---|---|---|---|---|---|---|---|"]
for r in routes:
    L.append("| %s | `%s` | %s | %s | %s | %s | %s | %s | %s |" % (
        r["n"], r["path"], "TRẮNG" if r.get("blank") else "ok",
        ("%d: %s" % (len(r["errors"]), r["errors"][0][:60])) if r.get("errors") else "0",
        "ok" if r.get("back_state_ok") else "SAI (hiện=%s)" % r.get("back_visible"),
        ("ok " if r.get("back_ok") else "SAI ") + r.get("back_after", "") if r.get("back_ok") is not None else "(hub)",
        r.get("route_src", "?"), "V2" if r.get("v2") else "", (r.get("text") or "").replace("|", "/")[:40]))
L += ["", "## Bốn trạng thái", "", "| NN | Route | Trạng thái | OK | Ghi chú |", "|---|---|---|---|---|"]
for s in states:
    L.append("| %s | `%s` | %s | %s | %s |" % (s["n"], s["pattern"], s["state"], "ok" if s.get("ok") else "SAI",
                                              (s.get("note") or "") + (" | " + (s.get("text") or "")[:50]).replace("|", "/")))
(HERE / "summary.md").write_text("\n".join(L), encoding="utf-8")

# chưa có mẫu
dst = SHOTS / "chua-co-mau"
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir(parents=True)
idx = ["# Màn chưa có mẫu duyệt (so với bản đồ trang v3 23/11)", "", "| Số | Route | Ghi chú |", "|---|---|---|"]
k = 0
for r in routes:
    if not r["no_mock"]:
        continue
    files = [p for p in sorted(SHOTS.glob(r["n"] + "-*.png"))]
    for p in files:
        k += 1
        shutil.copy(p, dst / ("%02d-%s" % (k, p.name[3:])))
        st = p.stem.rsplit("-", 1)[-1]
        tag = st if st in ("loading", "empty", "error", "401") else "khung đầu"
        idx.append("| %02d | `%s` | %s; %s |" % (k, r["path"], tag, r["map_cell"].replace("|", "/")))
(dst / "index.md").write_text("\n".join(idx), encoding="utf-8")
print("routes", len(routes), "mg", len(mg), "admin", len(ad), "white", [r["path"] for r in white], "console", [r["path"] for r in cons],
      "back", [r["path"] for r in back_bad], "v2", [r["path"] for r in v2], "images", len(list(SHOTS.glob("*.png"))), "nomock imgs", k)
