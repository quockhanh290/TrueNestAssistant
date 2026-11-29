"""ZALOGROUP probe: node test of zalo_bridge/groupprobe.js + the read-only summary script."""
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
import zalo_group_probe_summary as S  # noqa: E402


def test_groupprobe_node():
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    r = subprocess.run([node, "--test", str(ROOT / "zalo_bridge" / "test_groupprobe.js")], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]


def _rec(thread, uid, typ="text"):
    return {"kind": "zalo_group_probe", "threadId": thread,
            "uidFrom": {"present": uid is not None, "len": len(uid or "")},
            "uidHash": hashlib.sha256(uid.encode()).hexdigest()[:16] if uid else "",
            "msgType": typ, "dataKeys": ["content"], "textLen": 3, "photoCount": 0,
            "isSelf": False, "at": "2026-11-28T00:00:00.000Z"}


def test_summary_counts_and_match_readonly(tmp_path, capsys):
    db = tmp_path / "t.db"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE zalo_links (zalo_id TEXT PRIMARY KEY, telegram_id INTEGER, zalo_name TEXT, linked_at INTEGER)")
    c.execute("INSERT INTO zalo_links VALUES ('1111111111', 5, 'x', 1)")
    c.commit()
    c.close()
    lines = ["Nov 28 node[1]: " + json.dumps(_rec("AAAA1234", "1111111111"), separators=(",", ":")),
             json.dumps(_rec("AAAA1234", "2222222222", "image"), separators=(",", ":")),
             json.dumps(_rec("AAAA1234", None), separators=(",", ":")),
             json.dumps(_rec("BBBB9999", "1111111111"), separators=(",", ":")),
             "noise line", '{"kind":"zalo_group_probe", broken']
    log = tmp_path / "b.log"
    log.write_text("\n".join(lines), encoding="utf-8")
    recs = S.read_records(lines)
    assert len(recs) == 4
    res = S.summarize(recs, S.linked_hashes(db))
    assert res["total"] == 4 and res["with_uid"] == 3
    assert res["senders"] == 2 and res["matched"] == 1
    assert res["groups"]["1234"]["n"] == 3 and res["groups"]["1234"]["types"] == {"text": 2, "image": 1}
    assert res["groups"]["9999"]["matched"] == 1
    assert S.main(["--log", str(log), "--db", str(db)]) == 0
    out = capsys.readouterr().out
    assert "group messages: 4" in out and "with sender id: 3 (75%)" in out
    assert "1111111111" not in out and "AAAA1234" not in out and "group ...1234" in out
    # db stays untouched / read-only
    ro = sqlite3.connect("file:" + str(db).replace("\\", "/") + "?mode=ro", uri=True)
    assert ro.execute("SELECT COUNT(*) FROM zalo_links").fetchone()[0] == 1
    ro.close()
