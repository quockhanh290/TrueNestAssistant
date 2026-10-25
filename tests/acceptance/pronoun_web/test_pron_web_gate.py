"""Gate PRONOUN-2: the mini app word before /api/profile answers is the server's word."""
import re
from pathlib import Path

import db.brokers

ROOT = Path(__file__).resolve().parents[3]


def _first_paint_word():
    src = (ROOT / "webapp/static/v2/ui2.js").read_text(encoding="utf-8-sig")
    found = re.findall(r"\bvar\s+ADDRESS\s*=\s*'([^']*)'", src)
    assert len(found) == 1, found
    return found[0]


def test_first_paint_word_equals_the_server_word_for_an_unchosen_broker():
    assert _first_paint_word() == db.brokers.broker_pronoun(broker={})
    assert _first_paint_word() == db.brokers.broker_pronoun(broker={"pronoun": None})


def test_the_app_takes_its_word_from_the_profile_address_field():
    router = (ROOT / "webapp/static/v2/router.js").read_text(encoding="utf-8-sig")
    server = (ROOT / "webapp/api_clients_deals.py").read_text(encoding="utf-8-sig")
    assert "setAddress(profile.address)" in router
    assert re.search(r'"address":\s*db\.brokers\.broker_pronoun\(', server)
