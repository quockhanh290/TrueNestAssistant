"""SECFIX 14/12 (4): the secretary's reader on one-to-one chat lines.  Thresholds fixed BEFORE tuning:
holdout recall >= 90 %, private/greeting read as a request <= 5 %."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import secretary_intent_cases as cases  # noqa: E402
from db import secretary  # noqa: E402


def _need(text):
    return secretary.read_request(text)[2]


def _rate(items, fn):
    return sum(1 for t in items if fn(t)) / len(items)


def test_sets_are_big_enough_and_holdout_is_separate():
    assert len(cases.TUNE_ASK) + len(cases.TUNE_CHAT) + len(cases.HOLDOUT_ASK) + len(cases.HOLDOUT_CHAT) >= 100
    assert len(cases.HOLDOUT_ASK) + len(cases.HOLDOUT_CHAT) >= 30
    assert not set(cases.HOLDOUT_ASK + cases.HOLDOUT_CHAT) & set(cases.TUNE_ASK + cases.TUNE_CHAT)


def test_holdout_asks_are_caught_and_private_talk_is_not():
    assert _rate(cases.HOLDOUT_ASK, _need) >= 0.90
    assert _rate(cases.HOLDOUT_CHAT, _need) <= 0.05


def test_tune_set_meets_the_same_thresholds():
    assert _rate(cases.TUNE_ASK, _need) >= 0.90
    assert _rate(cases.TUNE_CHAT, _need) <= 0.05


def test_the_reported_lines_are_requests_and_greetings_are_not():
    for text in ("tầm 10 triệu, tháng sau vào", "khoảng 15 triệu", "10tr", "đầu tháng 1 em vào ở", "cho em xin giá"):
        assert _need(text), text
    for text in ("anh ơi", "ok", "cảm ơn", "cuối tuần em về quê thăm gia đình", "ok em vào ngay"):
        assert not _need(text), text
