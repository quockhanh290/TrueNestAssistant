"""PARSEB R5 — kéo đầu ra THÔ của model và kết quả sau bộ lọc cho từng tin (không chấm, chỉ ghi).

Không thuộc bộ test thường (cần khoá thật). Chạy:
    set PARSEB_LIVE=1 & set PARSEB_LABELS=<labels.json> & set PARSEB_OUT=<out.json> & set PARSEB_RUNS=1
    python -m pytest tests/live_parseb_dump.py -s -p no:cacheprovider
Ghi {id, lang, runs: [{raw: [...], merged: [...]}]}. Dùng chung cho đo trước/sau.
"""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    not (os.environ.get("PARSEB_LIVE") == "1" and os.environ.get("PARSEB_LABELS")
         and os.environ.get("PARSEB_OUT") and os.environ.get("ANTHROPIC_API_KEY")),
    reason="đo AI thật: cần PARSEB_LIVE, PARSEB_LABELS, PARSEB_OUT, ANTHROPIC_API_KEY")


def test_dump_raw_and_merged(monkeypatch):
    monkeypatch.setenv("LISTING_AI", "1")
    from ai import listing_ai
    items = json.loads(Path(os.environ["PARSEB_LABELS"]).read_text(encoding="utf-8"))["items"]
    runs = int(os.environ.get("PARSEB_RUNS", "1"))
    out = [{"id": it["id"], "lang": it["lang"], "runs": []} for it in items]

    def one(args):
        idx, run = args
        text = items[idx]["text"]
        ans = listing_ai._model_answer(text)
        raw = ans.get("highlights") if isinstance(ans, dict) else None
        res = listing_ai.read_listing(text)
        merged = list((res.get("fields") or {}).get("highlights") or [])
        return idx, run, raw, merged, isinstance(ans, dict)

    for run in range(runs):
        listing_ai._CACHE.clear()
        with ThreadPoolExecutor(max_workers=4) as pool:
            for idx, r, raw, merged, ok in pool.map(one, [(i, run) for i in range(len(items))]):
                out[idx]["runs"].append({"raw": raw, "merged": merged, "ai_ok": ok})
        Path(os.environ["PARSEB_OUT"]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
