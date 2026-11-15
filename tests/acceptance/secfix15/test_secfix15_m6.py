"""SECFIX15 M6 (15/11/2026): a regex-judged content violation (off-topic text, "not a rental" text) never ends in
a permanent ban. Rule Khanh 10/11: off-topic gets a fixed reply, only repeats are punished. From the 4th strike the
punishment is a timed block that lifts by itself. Rate-limit / duplicate strikes keep the old ladder.

World: rawdesc world via the sec1 harness (temporary SQLite file).
"""
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "sec1"), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec1_harness import BROKER, world  # noqa: E402,F401


def clock(monkeypatch, start):
    from db import spam
    now = {"t": start}
    monkeypatch.setattr(spam, "_now", lambda: now["t"])
    return now


@pytest.mark.parametrize("kind", ["offtopic_strike", "spam_content", "offtopic"])
def test_content_strikes_never_ban(world, monkeypatch, kind):
    from db import spam
    now = clock(monkeypatch, 1_800_000_000)
    actions = []
    for _ in range(8):
        actions.append(spam.record_spam_violation(BROKER, kind))
        now["t"] += 60
    assert "ban" not in actions, actions
    st = spam.get_spam_status(BROKER)
    assert not st["banned"], st
    assert st["muted_until"] > now["t"], "still blocked for a while after the latest strike"


def test_content_block_lifts_by_itself(world, monkeypatch):
    from db import spam
    now = clock(monkeypatch, 1_800_000_000)
    for _ in range(5):
        spam.record_spam_violation(BROKER, "offtopic_strike")
    blocked, msg = spam.is_muted_or_banned(BROKER)
    assert blocked and "vĩnh viễn" not in msg
    now["t"] += 8 * 86400
    assert spam.is_muted_or_banned(BROKER) == (False, "")


def test_many_offtopic_texts_never_ban(world, monkeypatch):
    from db import spam
    now = clock(monkeypatch, 1_800_000_000)
    for _ in range(60):
        spam.offtopic_strike(BROKER)
        now["t"] += 30
    assert not spam.get_spam_status(BROKER)["banned"]


def test_rate_limit_ladder_is_unchanged(world, monkeypatch):
    from db import spam
    now = clock(monkeypatch, 1_800_000_000)
    actions = []
    for _ in range(4):
        actions.append(spam.record_spam_violation(BROKER, "rate_limit"))
        now["t"] += 60
    assert actions == ["warn", "mute_1h", "mute_24h", "ban"], actions


@pytest.mark.parametrize("kind", ["offtopic", "spam_content"])
def test_the_long_block_message_says_how_long_not_forever(world, monkeypatch, kind):
    from db import spam
    clock(monkeypatch, 1_800_000_000)
    action = None
    for _ in range(4):
        action = spam.record_spam_violation(BROKER, "offtopic_strike" if kind == "offtopic" else kind)
    text = spam.spam_violation_message(action, kind, "xin chào", BROKER)
    assert "vĩnh viễn" not in text and "7 ngày" in text, text
