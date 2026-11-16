from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import uuid

import pytest

from scripts.dev.rid_testdb import build, score


def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_score_counts_correct_wrong_missing_and_skips_null_key_fields():
    keys = [
        {"case_id": "correct", "text_sha256": _digest("a"),
         "price_vnd": 10_000_000, "bedrooms": 2, "property_type": "apartment",
         "district": "Sơn Trà", "ward": None, "street": "Ngô Quyền",
         "phone_present": True},
        {"case_id": "wrong", "text_sha256": _digest("b"),
         "price_vnd": 20_000_000, "bedrooms": None, "property_type": None,
         "district": None, "ward": None, "street": None,
         "phone_present": None},
        {"case_id": "missing", "text_sha256": _digest("c"),
         "price_vnd": None, "bedrooms": 3, "property_type": None,
         "district": None, "ward": None, "street": None,
         "phone_present": False},
    ]
    saved = {
        _digest("a"): {"price_vnd": 10_000_000, "bedrooms": 2,
                       "property_type": "APARTMENT", "district": "Sơn Trà",
                       "street": "Ngô Quyền", "phone_present": True},
        _digest("b"): {"price_vnd": 21_000_000},
        _digest("c"): {"bedrooms": None, "phone_present": False},
    }

    result = score.score_rows(keys, saved)

    assert result["overlap"] == 3
    assert result["fields"]["price_vnd"] == {
        "correct": 1, "wrong": 1, "missing": 0,
        "wrong_cases": ["wrong:wrong"],
    }
    assert result["fields"]["bedrooms"] == {
        "correct": 1, "wrong": 0, "missing": 1,
        "wrong_cases": ["missing:missing"],
    }
    assert result["fields"]["ward"] == {
        "correct": 0, "wrong": 0, "missing": 0, "wrong_cases": [],
    }
    assert result["fields"]["phone_present"]["correct"] == 2


def test_score_marks_nonoverlapping_case_fields_missing():
    key = [{"case_id": "absent", "text_sha256": _digest("absent"),
            "price_vnd": 1, "bedrooms": None, "property_type": None,
            "district": None, "ward": None, "street": None,
            "phone_present": None}]

    result = score.score_rows(key, {})

    assert result["overlap"] == 0
    assert result["fields"]["price_vnd"]["missing"] == 1
    assert result["fields"]["price_vnd"]["wrong_cases"] == ["absent:missing"]


@pytest.mark.parametrize("prefix", ["Quận ", "q. "])
def test_score_normalizes_accents_and_district_prefixes(prefix):
    keys = [{"case_id": "district", "text_sha256": _digest("district"),
             "district": "Son Tra", "street": None}]
    saved = {_digest("district"): {"district": prefix + "Sơn Trà"}}

    result = score.score_rows(keys, saved)

    assert result["fields"]["district"]["correct"] == 1


@pytest.mark.parametrize("prefix", ["Đường", "Phố", "Kiệt", "Hẻm", "Ngõ"])
def test_score_street_drops_prefix_and_matches_whole_word_substring(prefix):
    keys = [{"case_id": "street", "text_sha256": _digest(prefix),
             "district": None, "street": "le van quy an hai"}]
    saved = {_digest(prefix): {"street": f"{prefix} Lê Văn Quý"}}

    result = score.score_rows(keys, saved)

    assert result["fields"]["street"]["correct"] == 1


def test_score_street_rejects_weak_single_word_fragment():
    keys = [{"case_id": "weak", "text_sha256": _digest("weak"),
             "district": None, "street": "le van quy an hai"}]
    saved = {_digest("weak"): {"street": "An"}}

    result = score.score_rows(keys, saved)

    assert result["fields"]["street"]["wrong"] == 1


def test_score_reports_free_text_street_and_phone_missing_sample():
    raw_texts = [
        f"Call me at the number shown in listing {index}. " + ("x" * 120)
        for index in range(6)
    ]
    keys = [
        {"case_id": f"diagnostic-{index}", "text_sha256": _digest(raw_text),
         "district": None,
         "street": ("located just behind tran cao van only 10m from the main"
                    if index == 0 else None),
         "phone_present": True}
        for index, raw_text in enumerate(raw_texts)
    ]
    saved = {
        _digest(raw_text): {"street": None, "phone_present": False,
                            "_raw_text": raw_text}
        for raw_text in raw_texts
    }

    result = score.score_rows(keys, saved)

    assert result["street_free_text"] == 1
    assert result["phone_missing_samples"] == [
        {"case_id": f"diagnostic-{index}", "raw_text": raw_texts[index][:120]}
        for index in range(5)
    ]
    assert result["fields"]["phone_present"]["wrong"] == 6


def test_build_output_guard_accepts_only_scratch_db():
    accepted = build.validate_output_path(Path("C:/tmp/rid_testdb/nested/test.db"))
    assert accepted == Path("C:/tmp/rid_testdb/nested/test.db").resolve()

    with pytest.raises(ValueError, match="output must be under"):
        build.validate_output_path(Path("C:/tmp/not-rid-testdb/test.db"))
    with pytest.raises(ValueError, match="output must be a .db file"):
        build.validate_output_path(Path("C:/tmp/rid_testdb/not-a-db.txt"))


def test_build_includes_every_answer_key_case(monkeypatch, tmp_path):
    from core import config

    case_texts = [
        "Cho thuê căn hộ 2 phòng ngủ giá 10 triệu/tháng tại Sơn Trà, "
        "liên hệ 0905123456.",
        "Cho thuê nhà 3 phòng ngủ giá 15 triệu/tháng tại Hải Châu, "
        "liên hệ 0906123456.",
    ]
    cases = tmp_path / "cases.jsonl"
    cases.write_text(
        "".join(json.dumps({"id": f"case-{index}", "text": text},
                           ensure_ascii=False) + "\n"
                for index, text in enumerate(case_texts, 1)),
        encoding="utf-8",
    )
    random_rows = [
        (101, case_texts[0]),
        (102, "Cho thuê căn hộ 1 phòng ngủ giá 8 triệu/tháng tại Ngũ Hành Sơn, "
              "liên hệ 0907123456."),
        (103, "Cho thuê studio giá 7 triệu/tháng tại Cẩm Lệ, "
              "liên hệ 0908123456."),
    ]
    scratch = tmp_path / "rid_testdb"
    monkeypatch.setattr(build, "SAFE_ROOT", scratch)
    monkeypatch.setattr(build, "SOURCE_CASES", cases, raising=False)
    monkeypatch.setattr(build.seed_db, "_read_sample",
                        lambda limit, seed: random_rows[:limit])
    out = scratch / f"pytest-{uuid.uuid4().hex}.db"
    monkeypatch.setattr(config, "DB_PATH", str(out))
    assert build.main(["--dry-run", "--limit", "3", "--out", str(out)]) == 0
    uri = out.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn, conn:
        saved_hashes = {
            _digest(row[0])
            for row in conn.execute("SELECT raw_text FROM tg_listings")
        }
    # Bug contract: all answer-key texts must survive byte-for-byte in raw_text.
    assert {_digest(text) for text in case_texts} <= saved_hashes
    # Brief: duplicate random posts are skipped while the build still reaches --limit.
    assert len(saved_hashes) == 3
