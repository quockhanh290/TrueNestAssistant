"""Mục 3 (03/12): phát lại câu trả lời AI đã lưu của bộ giữ riêng 1–3 qua read_demand_ex thật (không gọi AI),
đếm quận ở kết quả cuối. Chạy từ gốc worktree: python .coord/renterintakea-gate/district_replay.py <nhan>
In: số câu có quận, số câu ra đủ >=6 quận, số câu ra Hải Châu, và danh sách (id, quận) để so trước/sau.
"""
import datetime as dt
import json
import os
import sys
import tempfile
import urllib.request

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="district_replay_"), "t.db"))
os.environ["ANTHROPIC_API_KEY"] = "test-key"
sys.path.insert(0, os.getcwd())

from ai import ai_budget, ai_health, demand_ai  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NOW = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
ai_budget.reserve = lambda *a, **k: {"t": 1}
ai_budget.settle = lambda *a, **k: None
ai_health.ok = lambda *a, **k: None
ai_health.failed = lambda *a, **k: None


class _Resp:
    def __init__(self, text):
        self.body = json.dumps({"content": [{"type": "text", "text": text}],
                                "usage": {"input_tokens": 1, "output_tokens": 1}}).encode("utf-8")

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


def main(tag):
    rows = {}
    for hold, out in (("holdout.jsonl", "out_new.jsonl"), ("holdout2.jsonl", "out2_new.jsonl"),
                      ("holdout3.jsonl", "out3_new.jsonl")):
        texts = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(os.path.join(HERE, hold), encoding="utf-8")}
        for line in open(os.path.join(HERE, out), encoding="utf-8"):
            rec = json.loads(line)
            raw = rec.get("raw_text") or ""
            if raw:
                urllib.request.urlopen = lambda req, timeout=None, _r=raw, **_k: _Resp(_r)
            else:
                def _down(req, timeout=None, **_k):
                    raise OSError("no stored answer")
                urllib.request.urlopen = _down
            parsed = demand_ai.read_demand_ex(texts[rec["id"]], NOW)["parsed"]
            rows[rec["id"]] = sorted(a.get("district") or "" for a in (parsed.get("areas") or []))
    with_area = [k for k, v in rows.items() if v]
    print("%s: cau=%d co_quan=%d du_6_quan=%d hai_chau=%d" % (
        tag, len(rows), len(with_area), sum(len(v) >= 6 for v in rows.values()),
        sum("Hải Châu" in v for v in rows.values())))
    json.dump(rows, open(os.path.join(HERE, "district_%s.json" % tag), "w", encoding="utf-8"), ensure_ascii=False,
              indent=0, sort_keys=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "run")
