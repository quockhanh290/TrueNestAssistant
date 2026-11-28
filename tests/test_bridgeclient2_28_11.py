"""BRIDGECLIENT2 item 1 (Khanh 28/11): the client's original text (requirements_raw) may be up to
4,096 chars like "Yêu cầu khác", so the 2,790-char bilingual Vallisa post saves on every channel."""
import pytest

from db import client_rules
from test_bridgeclient_28_11 import (ROOT, UID, _STORY, _clients, _run, broker_path)  # noqa: F401

FULL = (ROOT / "tests" / "fixtures" / "clientread_vallisa.txt").read_text(encoding="utf-8")


def test_requirements_raw_limit_is_4096():
    assert len(FULL) > 2000
    assert client_rules.validate_client_fields({"requirements_raw": FULL}, creating=False) == []
    assert client_rules.validate_client_fields({"requirements_raw": "x" * 4096}, creating=False) == []
    errs = client_rules.validate_client_fields({"requirements_raw": "x" * 4097}, creating=False)
    assert [(e.field, e.reason) for e in errs] == [("requirements_raw", "out_of_range")]


@pytest.mark.parametrize("channel", ["zalo", "whatsapp"])
def test_full_bilingual_post_saves_on_the_bridge(broker_path, channel):  # noqa: F811
    story = [dict(s) for s in _STORY]
    story[0] = {"forward": {"text": FULL, "photos": [], "src_ref": "SRC_R"}}
    res = _run(broker_path, story, channel=channel)
    assert _clients(broker_path) == ["Vallisa"]
    assert any("Đã lưu khách" in (r.get("text") or "") for r in res["relay"])
