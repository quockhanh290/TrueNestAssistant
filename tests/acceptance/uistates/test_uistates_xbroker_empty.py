"""UISTATES acceptance, part 1: the cross-broker list's empty state has a next
step (gate round 0, G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Defect (390px audit 23/10, shots390/index.md:58): /xbroker with no request
shows only "Chưa có yêu cầu nào" and "Khi broker khác cần tìm căn, yêu cầu sẽ
hiện ở đây." (pages-lists.js:621) with no action.

What the product offers (measured): the list is every open request of other
brokers (db/match.py:979-1022, not filtered by inventory); the bot DMs a broker
when a new request matches his listings and his "Lead phù hợp" switch
(notify_match) is on (feat_match.py:607-650); that switch lives on
/profile/notifications (pages-more.js:311, :374). Owner default Q1 (spec):
the one next step is a link to /profile/notifications.

Spec: _spec_uistates.md section 1.
"""
import re

import pytest

from uis_harness import go_targets, render, scan, server_replies  # noqa: F401

PRONOUN = re.compile(r"\b(anh|chị)\b", re.I)


def _empty_page(server_replies, tmp_path, click=None):
    status, _body = server_replies["GET /api/xbroker"]
    assert status == 200 and '"requests": []' in _body, _body   # real server, empty account
    return render(tmp_path, "/xbroker", server_replies, click=click, name="xbroker")


def test_xbroker_empty_has_exactly_one_next_step(server_replies, tmp_path):
    first = _empty_page(server_replies, tmp_path)
    s = scan(first["first"]["html"])
    targets = go_targets(s)
    assert len(targets) == 1, (targets, s.alltext[:300])          # one action (CLAUDE.md "một hành động chính")
    target = targets[0]
    assert target not in ("/xbroker", "/"), target
    # the action is in the content: list screens have no bottom button (CLAUDE.md A3)
    assert "main" not in (first["buttons"][-1] if first["buttons"] else []), first["buttons"]
    assert not PRONOUN.search(s.alltext), s.alltext[:300]         # spec Q2 default: no pronoun
    # tapping it through the real router opens a registered screen (router.js:37 + :294-298)
    after = _empty_page(server_replies, tmp_path, click=("data-go", target))
    assert after["after"]["current"] == target, after["after"]["current"]
    assert "Không tìm thấy trang này" not in after["after"]["html"]   # pages-static.js:29 notFound


def test_xbroker_empty_next_step_is_notification_settings(server_replies, tmp_path):
    first = _empty_page(server_replies, tmp_path)
    s = scan(first["first"]["html"])
    # owner default Q1: the bot tells the broker when a request matches his listings,
    # if "Lead phù hợp" is on (feat_match.py:649, pages-more.js:311)
    assert go_targets(s) == ["/profile/notifications"], go_targets(s)
    assert "Chưa có yêu cầu nào" in s.headings, s.headings        # pages-lists.js:621 title kept
