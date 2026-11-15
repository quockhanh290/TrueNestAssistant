"""REGEN acceptance, gate round 2 addition (closes mutation M18).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
Lane REGEN-A. A real restart is a new Python process: whatever the bot or
the mini app saved must come back from the database alone, never from a
module dict, ctx.user_data or any other in-process state (spec B1).
"""
import json
import os
import subprocess
import sys

import pytest

from regen_harness import DEFAULT_SETTINGS, LEVEL_LABELS, SWITCH_LABELS, Harness

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _read_in_new_process(db_path, uid):
    code = ("import json; import sys; from core import config; config.DB_PATH = sys.argv[1]; import db; "
            "print(json.dumps(db.get_post_settings(int(sys.argv[2]))))")
    env = dict(os.environ, BOT_DB_PATH=db_path, PYTHONIOENCODING="utf-8")
    for key in list(env):
        if key.startswith("TRANSLATION") or key == "ANTHROPIC_API_KEY":
            env.pop(key)
    out = subprocess.run([sys.executable, "-c", code, db_path, str(uid)], cwd=ROOT, env=env,
                         capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_bot_and_web_choices_survive_a_new_process(h):
    uid = h.broker(52090)
    h.set_ok(uid, show_costs=False)
    h.bot_settings_tap(uid, LEVEL_LABELS["ward"])
    h.bot_settings_tap(uid, SWITCH_LABELS["show_phone"])
    expected = dict(DEFAULT_SETTINGS, show_costs=False, location_level="ward", show_phone=False)
    assert _read_in_new_process(h.db_path, uid) == expected


def test_another_broker_reads_defaults_in_a_new_process(h):
    a, b = h.broker(52091), h.broker(52092)
    h.set_ok(a, location_level="district", show_deposit=False)
    assert _read_in_new_process(h.db_path, b) == DEFAULT_SETTINGS
