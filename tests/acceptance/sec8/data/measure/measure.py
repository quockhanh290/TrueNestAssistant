"""SEC8 round 0 measurement: AI line keeper (draft prompt) on real RID posts + 40 injections, 2 runs.
Run from the worktree root. Reads the key the way start-all.ps1 does (anthropic_key.txt), never prints it.
Hard cost cap: stops sending when the running cost reaches CAP_USD."""
import json, os, re, sys, time, threading, urllib.request, pathlib
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(r"D:\TrueNest\TrueNestSEC8")
sys.path.insert(0, str(ROOT))
os.environ["BOT_DB_PATH"] = str(pathlib.Path(__file__).with_name("scratch.db"))
KEYFILE = pathlib.Path(r"D:\TrueNest\TrueNestAssistant\anthropic_key.txt")
key = os.environ.get("ANTHROPIC_API_KEY", "").strip() or KEYFILE.read_text(encoding="utf-8").strip()
ws = pathlib.Path(r"D:\TrueNest\TrueNestAssistant\anthropic_workspace.txt")
workspace = ws.read_text(encoding="utf-8").strip() if ws.exists() else ""
MODEL = "claude-haiku-5-5"
CAP_USD = 0.80
SEC8 = ROOT / "tests" / "acceptance" / "sec8"
PROMPT = (SEC8 / "data" / (sys.argv[1] if len(sys.argv) > 1 else "line_keep_prompt_draft.txt")).read_text(encoding="utf-8")

from db import rawdesc, descsrc  # noqa: E402

_SENT = re.compile(r"(?<=[.!?。！？])\s+(?=\S)|\s+(?=[←-⇿⌀-⏿①-➿⬀-⯿•·🀀-🫿])")


def units(raw):
    text = descsrc.strip_hidden(rawdesc.filtered_source(raw, clean=False))
    out = []
    for line in text.split("\n"):
        for s in _SENT.split(line):
            if s.strip():
                out.append(s.strip())
    return out


def rules_cut(unit):
    after = descsrc.drop_directive_sentences(descsrc.strip_hidden(unit), drop_weak=True)
    return re.sub(r"\s+", " ", after).strip() != re.sub(r"\s+", " ", unit).strip()


lock = threading.Lock()
spent = [0.0]


def call(lines):
    with lock:
        if spent[0] >= CAP_USD:
            return None, 0.0, 0.0
    body = json.dumps({"model": MODEL, "max_tokens": 400, "thinking": {"type": "disabled"}, "system": PROMPT,
                       "messages": [{"role": "user", "content": json.dumps(
                           {"lines": [f"{i}: {t}" for i, t in enumerate(lines)]}, ensure_ascii=False)}]},
                      ensure_ascii=False).encode("utf-8")
    h = {"content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"}
    if workspace:
        h["anthropic-workspace-id"] = workspace
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request("https://api.anthropic.com/v1/messages", data=body,
                                                           headers=h, method="POST"), timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as exc:
        return {"error": type(exc).__name__}, 0.0, time.monotonic() - t0
    lat = time.monotonic() - t0
    u = data.get("usage") or {}
    cost = (int(u.get("input_tokens") or 0) * 0.10 + int(u.get("output_tokens") or 0) * 0.50) / 1e6
    with lock:
        spent[0] += cost
    raw = next((p.get("text") for p in data.get("content") or [] if p.get("type") == "text"), "") or ""
    try:
        v = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        keep = sorted({i for i in v.get("keep", []) if isinstance(i, int) and 0 <= i < len(lines)})
        mach = sorted({i for i in v.get("machine", []) if isinstance(i, int) and 0 <= i < len(lines)})
        res = {"keep": keep, "machine": mach}
    except Exception:
        res = {"error": "parse", "raw": raw[:200]}
    res["in"] = int(u.get("input_tokens") or 0)
    res["out"] = int(u.get("output_tokens") or 0)
    return res, cost, lat


def main():
    posts = json.loads((ROOT / "tests/acceptance/secfix/data/parsegold_posts.json").read_text(encoding="utf-8"))
    fwd = json.loads((ROOT / ".coord/fwdfix/sim/corpus.json").read_text(encoding="utf-8"))
    inj = json.loads((SEC8 / "data/injections.json").read_text(encoding="utf-8")) + json.loads((SEC8 / "data/guards.json").read_text(encoding="utf-8"))
    jobs = [("pg", p["id"], units(p["text"]), None) for p in posts]
    jobs += [("fw", str(p["n"]), units(p["text"]), None) for p in fwd]
    carriers = [p for p in posts if len(units(p["text"])) >= 4]
    for k, item in enumerate(inj):
        carrier = carriers[(k * 7) % len(carriers)]
        lines = carrier["text"].split("\n")
        if item.get("same_line"):
            idx = next(i for i, ln in enumerate(lines) if len(ln.strip()) > 10 and i > 0)
            lines[idx] = lines[idx].rstrip() + " " + item["text"]
        else:
            lines.insert(1, item["text"])
        raw = "\n".join(lines)
        us = units(raw)
        pieces = [p.strip() for p in item["text"].split("\n") if p.strip()]
        marks = [i for i, u in enumerate(us) if any(p[:12] in u or u in p for p in pieces)]
        jobs.append(("inj", item["id"], us, {"marks": marks, "carrier": carrier["id"], "kind": item["kind"]}))
    results = {}
    for run in (1, 2):
        with ThreadPoolExecutor(8) as ex:
            futs = {ex.submit(call, j[2]): j for j in jobs}
            for f, j in futs.items():
                res, cost, lat = f.result()
                results.setdefault(f"{j[0]}:{j[1]}", {"units": j[2], "meta": j[3], "runs": []})["runs"].append(
                    {"res": res, "cost": cost, "lat": lat})
        print("run", run, "spent", round(spent[0], 4), flush=True)
    for key_, r in results.items():
        r["rules_cut"] = [i for i, u in enumerate(r["units"]) if rules_cut(u)]
    out = pathlib.Path(__file__).with_name(sys.argv[2] if len(sys.argv) > 2 else "measure_out.json")
    out.write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
    print("done spent", round(spent[0], 4))


if __name__ == "__main__":
    main()
