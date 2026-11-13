"""Offline integration run for ai_holdout.py and score.py."""

import io
import json
import os
from pathlib import Path
import shutil

import ai_holdout
import score


ROOT = Path(__file__).resolve().parent
TREE = ROOT.parents[1]
RUNS = ROOT / "fake_runs"


ANSWERS = (
    ("Nguyễn Văn Thoại", {"property_type": "apartment", "bedrooms": 2,
                            "price_vnd": 12000000, "street": "Nguyễn Văn Thoại",
                            "available_from": "2026-11-01"}),
    ("Trần Phú", {"property_type": "house", "bedrooms": 3,
                   "price_vnd": 18000000, "street": "Trần Phú",
                   "available_from": "2026-12-15"}),
    ("Hồ Nghinh", {"property_type": "studio", "bedrooms": 0,
                    "price_vnd": 7500000, "street": "Hồ Nghinh",
                    "available_from": "2027-01-05"}),
    ("An Thượng 4", {"property_type": "room", "bedrooms": 1,
                      "price_vnd": 5000000, "street": "An Thượng 4",
                      "available_from": "2027-02-01"}),
    ("2 Tháng 9", {"property_type": "villa", "bedrooms": 4,
                    "price_vnd": 35000000, "street": "2 Tháng 9",
                    "available_from": "2026-11-01"}),
)


class StubResponse:
    status = 200
    headers = {}

    def __init__(self, body):
        self._body = io.BytesIO(body)

    def read(self):
        return self._body.read()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self._body.close()
        return False


def stub_urlopen(request, timeout=8):
    del timeout
    payload = json.loads(request.data.decode("utf-8"))
    text = payload["messages"][0]["content"]
    answer = next(value for marker, value in ANSWERS if marker in text)
    body = json.dumps({
        "content": [{"type": "text", "text": json.dumps(answer, ensure_ascii=False)}],
        "usage": {"input_tokens": 100, "output_tokens": 20},
    }, ensure_ascii=False).encode("utf-8")
    return StubResponse(body)


def main():
    if RUNS.exists():
        shutil.rmtree(RUNS)
    os.environ["ANTHROPIC_API_KEY"] = "offline-stub-only"
    common = ["--tree", str(TREE), "--set", str(ROOT / "fake_set"),
              "--runs", "3", "--out", str(RUNS), "--yes"]
    assert ai_holdout.main(common + ["--mode", "product"], urlopen=stub_urlopen) == 0
    assert ai_holdout.main(common + ["--mode", "extended"], urlopen=stub_urlopen) == 0
    for mode in ("product", "extended"):
        usage = json.loads((RUNS / f"{mode}_usage.json").read_text(encoding="utf-8"))
        assert usage["calls"] == 15
        assert usage["failures"] == 0
        assert usage["input_tokens"] == 1500
        assert usage["output_tokens"] == 300
    return score.main([
        "--set", str(ROOT / "fake_set"),
        "--runs-dir", str(RUNS),
        "--labels", str(ROOT / "fake_set" / "labels.jsonl"),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
