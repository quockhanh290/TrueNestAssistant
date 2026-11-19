"""K3 (review 19/11): the session-expired text names the bot of THIS environment, never a fixed @truenest_bot."""
import pathlib

from core import config
from webapp import server

STATIC = pathlib.Path(__file__).resolve().parent.parent / "webapp" / "static" / "v2"


def test_no_hardcoded_bot_name_in_ui():
    for name in ("ui2.js", "pages-schedule.js", "pages-admin.js", "forms.js"):
        assert "truenest_bot" not in (STATIC / name).read_text(encoding="utf-8"), name


def test_meta_carries_configured_bot(monkeypatch):
    monkeypatch.setattr(config, "BOT_USERNAME", "@truenest_assistant_stagingbot")
    meta = server.v2_bot_meta()
    assert meta == '<meta name="tn-bot" content="truenest_assistant_stagingbot">'


def test_meta_empty_when_unset(monkeypatch):
    monkeypatch.setattr(config, "BOT_USERNAME", "")
    assert server.v2_bot_meta() == '<meta name="tn-bot" content="">'


def test_platform_reads_meta_and_ui_uses_it():
    platform = (STATIC / "platform.js").read_text(encoding="utf-8")
    assert "tn-bot" in platform and "botUsername" in platform
    ui = (STATIC / "ui2.js").read_text(encoding="utf-8")
    assert "botUsername" in ui
