"""PARSEB — đo AI THẬT cho điểm nổi bật (SPEC-B mục 10). Không thuộc bộ test thường.

Chạy (chỉ khi Khanh đồng ý chi phí, ~0,4 USD):
    set PARSEB_LIVE=1
    set PARSEB_LABELS=D:\\TrueNest\\parseb_holdout\\labels.json
    set ANTHROPIC_API_KEY=...            (khoá thật, đặt ngoài repo)
    python -m pytest tests/live_parseb_ai_measure.py -s -p no:cacheprovider

Tệp nhãn (ngoài repo, do agent CHƯA thấy prompt gắn):
    {"items": [{"id": "...", "lang": "en"|"vi", "text": "<tin, SĐT đã che>",
                "true": ["<điểm nổi bật thật, tiếng Việt>", ...]}]}

Ngưỡng (lấy lần chạy THẤP nhất trong 3 lần):
    recall điểm thật >= 75% mỗi ngôn ngữ; 0 nhãn tiện ích (mã đã có trong amenities);
    0 mục lặp trường; 100% mục <= 40 ký tự và <= 6 mục; tỉ lệ AI rỗng/lùi parser <= 1%.
    Mục sai <= 10%: in danh sách mục AI ra để chấm mù riêng (không chấm tự động ở đây).
"""
import json
import os
import re
import unicodedata
from pathlib import Path

import pytest

RUNS = 3
RECALL_MIN = 0.75
FALLBACK_MAX = 0.01
MAX_ITEMS, MAX_LEN = 6, 40

pytestmark = pytest.mark.skipif(
    not (os.environ.get("PARSEB_LIVE") == "1" and os.environ.get("PARSEB_LABELS")
         and os.environ.get("ANTHROPIC_API_KEY")),
    reason="đo AI thật: cần PARSEB_LIVE=1, PARSEB_LABELS, ANTHROPIC_API_KEY")


def _fold(value):
    value = unicodedata.normalize("NFD", str(value).lower().replace("đ", "d"))
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", value).strip()


def _hit(true_label, items):
    want = _fold(true_label)
    return any(want in _fold(x) or _fold(x) in want for x in items)


def test_live_highlights_recall_and_rules(monkeypatch):
    monkeypatch.setenv("LISTING_AI", "1")
    from ai import listing_ai
    from db import listing_rules
    real_answer = listing_ai._model_answer
    empty = {"n": 0}

    def counted(text):
        ans = real_answer(text)
        if not isinstance(ans, dict):
            empty["n"] += 1
        return ans
    monkeypatch.setattr(listing_ai, "_model_answer", counted)
    labels = json.loads(Path(os.environ["PARSEB_LABELS"]).read_text(encoding="utf-8"))["items"]
    per_run = []
    judge_dump = []
    for run in range(RUNS):
        listing_ai._CACHE.clear()
        stats = {"en": [0, 0], "vi": [0, 0]}
        amenity_leaks, repeats, shape_bad = [], [], []
        empty["n"] = 0
        for item in labels:
            res = listing_ai.read_listing(item["text"])
            fields = res.get("fields") or {}
            hls = list(fields.get("highlights") or [])
            amen = list(fields.get("amenities") or [])
            if len(hls) > MAX_ITEMS or any(len(x) > MAX_LEN for x in hls):
                shape_bad.append((item["id"], hls))
            for x in hls:
                code = listing_rules.highlight_amenity_code(x)
                if code and code in amen:
                    amenity_leaks.append((item["id"], x))
                if listing_rules.highlight_repeats_field(x):
                    repeats.append((item["id"], x))
            lang = item["lang"]
            for t in item.get("true") or []:
                stats[lang][1] += 1
                stats[lang][0] += 1 if _hit(t, hls) else 0
            if run == 0:
                judge_dump.append({"id": item["id"], "lang": lang, "highlights": hls})
        fallbacks = empty["n"]
        recall = {k: (v[0] / v[1] if v[1] else 1.0) for k, v in stats.items()}
        per_run.append({"recall": recall, "amenity_leaks": amenity_leaks, "repeats": repeats,
                        "shape_bad": shape_bad, "fallback_rate": fallbacks / max(1, len(labels))})
        print(f"lần {run + 1}: recall en={recall['en']:.0%} vi={recall['vi']:.0%} "
              f"tiện ích lọt={len(amenity_leaks)} lặp trường={len(repeats)} "
              f"sai dạng={len(shape_bad)} lùi parser={fallbacks}")
    out = Path(os.environ["PARSEB_LABELS"]).with_name("parseb_judge_items.json")
    out.write_text(json.dumps(judge_dump, ensure_ascii=False, indent=1), encoding="utf-8")
    print("mục để chấm mù:", out)
    worst = {lang: min(r["recall"][lang] for r in per_run) for lang in ("en", "vi")}
    assert all(v >= RECALL_MIN for v in worst.values()), ("recall thấp nhất", worst)
    assert all(not r["amenity_leaks"] for r in per_run), [r["amenity_leaks"] for r in per_run]
    assert all(not r["repeats"] for r in per_run), [r["repeats"] for r in per_run]
    assert all(not r["shape_bad"] for r in per_run), [r["shape_bad"] for r in per_run]
    assert max(r["fallback_rate"] for r in per_run) <= FALLBACK_MAX
