"""REDCODE: the Zalo/WA bridge duplicate-review sentence follows the broker's own address word."""
import pytest

from db import brokers
from intake import bridge_relay


@pytest.mark.parametrize("choice,word", [("chị", "chị"), ("anh", "anh"), (None, "bạn")])
def test_dup_review_text_uses_the_brokers_word(monkeypatch, choice, word):
    monkeypatch.setattr(brokers, "get_broker", lambda broker_id, path=None: {"pronoun": choice})
    text = bridge_relay.dup_review_text(123)
    assert f"TrueNest để {word} chọn giữ" in text
    assert "/" not in text.split("TrueNest để ")[1].split(" chọn")[0]
