"""LF0d: the exporter writes the same rows label_app writes, last label wins, bad rows are reported."""
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from tools.kho_label import export_artifact_labels as ex  # noqa: E402
from tools.kho_label import label_app  # noqa: E402

PAIRS = ["fb:1|fb:2", "nt:3|nt:4", "nt:5|fb:6"]


def doc(pid, label, ts, **extra):
    a, b = pid.split("|")
    return {"pair_id": pid, "a": a, "b": b, "label": label, "group": "cross_broker", "split": "bo_kiem", "ts": ts,
            "started_at": "t0", "ended_at": "t1", "seconds": 3.5, **extra}


def test_rows_have_the_label_app_fields_and_follow_pairs_order():
    dump = {"docs": [{"id": "p002", "data": doc(PAIRS[1], "different", 5)}, {"id": "p001", "data": doc(PAIRS[0], "same", 4)}]}
    rows, notes, problems = ex.convert(dump, PAIRS)
    assert [r["pair_id"] for r in rows] == PAIRS[:2] and not problems and not notes
    assert tuple(rows[0]) == ex.FIELDS
    written = {"pair_id", "a", "b", "label", "group", "split", "ts", "started_at", "ended_at", "seconds"}
    assert set(rows[0]) == written, "same field set as label_app.append_label"


def test_last_label_wins_and_note_goes_apart():
    dump = [doc(PAIRS[0], "same", 1), doc(PAIRS[0], "skip", 9, note="ảnh mờ"), doc(PAIRS[0], "different", 3)]
    rows, notes, _ = ex.convert(dump, PAIRS)
    assert len(rows) == 1 and rows[0]["label"] == "skip" and "note" not in rows[0]
    assert notes == [{"pair_id": PAIRS[0], "note": "ảnh mờ"}]


def test_unknown_pair_and_label_are_reported_not_written():
    dump = [doc("x|y", "same", 1), doc(PAIRS[1], "maybe", 2), doc(PAIRS[2], "same", 3)]
    rows, _, problems = ex.convert(dump, PAIRS)
    assert [r["pair_id"] for r in rows] == [PAIRS[2]] and len(problems) == 2


def test_cli_roundtrip_matches_label_app_labels_reader(tmp_path):
    pairs = tmp_path / "pairs.jsonl"
    pairs.write_text("".join(json.dumps({"pair_id": p}) + "\n" for p in PAIRS), encoding="utf-8")
    dump = tmp_path / "dump.json"
    dump.write_text(json.dumps([doc(PAIRS[0], "same", 1), doc(PAIRS[2], "skip", 2)]), encoding="utf-8")
    out = tmp_path / "labels.jsonl"
    assert ex.main([str(dump), "--pairs", str(pairs), "--out", str(out)]) == 0
    _, done = label_app.load_state(str(pairs), str(out))
    assert done == {PAIRS[0]: "same", PAIRS[2]: "skip"}
