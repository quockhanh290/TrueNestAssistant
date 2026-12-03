"""ZALO-GATEFIX (d): short-chat answer via WhatsApp / Zalo db_cli uses the broker's own address."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from core import config
import db
from db import brokers
from whatsapp_bridge import bridge as wab, offtopic as wao

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def dbpath(tmp_path, monkeypatch):
    p = str(tmp_path / "pn.db")
    monkeypatch.setattr(config, "DB_PATH", p)
    db.init_db()
    return p


def _expected(p):
    return f"Dạ em chưa rõ {p} cần em làm gì ạ 🙂 Muốn thêm căn, {p} chuyển tiếp tin đăng (chữ + ảnh) vào đây giúp em nhé."


def test_wa_short_text_uses_chosen_pronoun(dbpath):
    db.get_or_create_broker(9301, "a", "A")
    db.get_or_create_broker(9302, "b", "B")
    brokers.update_broker(9302, pronoun="chị")
    assert wao.short_chat_text("ok bạn", wab._you_chosen(9302)) == _expected("chị")
    assert wao.short_chat_text("ok bạn", wab._you_chosen(9301)) == _expected("anh/chị")
    assert wao.short_chat_text("ok bạn", wab._you_chosen(None)) == _expected("anh/chị")


def test_zalo_db_cli_pronoun_empty_until_chosen(dbpath):
    import os
    db.get_or_create_broker(9303, "c", "C")
    env = dict(os.environ, BOT_DB_PATH=dbpath)
    def call():
        out = subprocess.run([sys.executable, str(ROOT / "zalo_bridge" / "db_cli.py"), "pronoun", "9303"],
                             capture_output=True, text=True, cwd=ROOT, env=env, timeout=60)
        return json.loads(out.stdout.strip().splitlines()[-1])
    assert call() == {"ok": True, "pronoun": ""}
    brokers.update_broker(9303, pronoun="chị")
    assert call() == {"ok": True, "pronoun": "chị"}


def test_zalo_core_short_text_uses_chosen_pronoun():
    out = subprocess.run(["node", str(ROOT / "tests" / "zalo_pronoun_driver.js")],
                         capture_output=True, text=True, encoding="utf-8", cwd=ROOT, timeout=60)
    assert out.returncode == 0, out.stdout[-800:] + out.stderr[-400:]
    assert "3/3 pass" in out.stdout
