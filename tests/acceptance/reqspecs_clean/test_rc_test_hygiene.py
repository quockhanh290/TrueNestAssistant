"""REQSPECS-CLEAN acceptance: the misnamed parse_pet test is renamed.

Written by the gate (round 0). Codex must not edit this file (R21).

Carried gap: tests/test_reqspecs_r17.py:92-95 is named
test_pet_reader_keeps_non_whole_english_animal_words_empty and its comment
says dog/cat match only as whole words, but its inputs "no dogs" and
"cats ok" ARE whole English words (plural). The name and comment describe
something the test does not test, and "no dogs" pins an empty value that
this lane changes to not_allowed (see test_rc_pet_negation.py).

This reads the collected test ids through pytest itself (not a text grep).
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
OLD_NAME = "test_pet_reader_keeps_non_whole_english_animal_words_empty"


def _collected_ids():
    env = dict(os.environ)
    env["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="rc_hyg_"), "t.db")
    env["PYTHONIOENCODING"] = "utf-8"
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
         "tests/test_reqspecs_r17.py"],
        cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-2000:]
    return [line.strip() for line in out.stdout.splitlines() if "::" in line]


def test_rc_misnamed_pet_test_is_gone():
    ids = _collected_ids()
    # Control: the file still collects its pet tests.
    assert any("test_pet_reader" in node for node in ids), ids
    assert not [node for node in ids if OLD_NAME in node]  # PINNED: red on 4c61fa0
