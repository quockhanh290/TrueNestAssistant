import sys, json, traceback
from pathlib import Path
OUT = Path(__file__).resolve().parent
sys.path.insert(0,str(OUT))
import rec as _r
from rec import *
import cases  # noqa
from rec import CASES

def main(only=None):
    results = []
    for cid, title, desc, fn in CASES:
        if only and cid not in only: continue
        r = None
        try:
            r = fn()
            ev = r.done()
            status = "ok"; err = ""
        except Exception as exc:
            ev = r.done() if r else []
            status = "lỗi dựng"; err = traceback.format_exc(limit=3)
        finally:
            if r: r.close()
        (OUT / f"{cid}.json").write_text(json.dumps({"id": cid, "title": title, "desc": desc, "status": status, "error": err, "events": ev}, ensure_ascii=False, indent=1), encoding="utf-8")
        results.append((cid, status, len(ev)))
        print(cid, status, len(ev), err[-300:] if err else "")
if __name__ == "__main__":
    main(sys.argv[1:] or None)
