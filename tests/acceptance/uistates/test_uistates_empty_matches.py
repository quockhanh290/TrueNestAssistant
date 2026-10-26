"""UISTATES acceptance, part 4: the two empty match screens lead to the form
that can change the match (gate round 0, G1; owner answer Q5, 23/10).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Defects at af8b7c9 (measured with a real listing and a real client that do not
match, replies from the real server):
  * /listings/<id>/clients with no client shows "Chưa có khách phù hợp" and
    "Khi có khách khớp với căn này, họ sẽ hiện ở đây." with no action
    (pages-listings.js:361).
  * /clients/<id>/matches with no listing shows "Chưa có căn khớp" and
    "Thử nới ngân sách hoặc khu vực của khách. Sửa nhu cầu hiện làm qua bot."
    with no action (pages-more.js:162-163); the last sentence is wrong since
    /clients/<id>/edit has the needs fields (pages-forms.js:474).
Owner answer Q5: listing-clients empty links to editing this listing;
client-matches empty links to editing this client's needs on the web form, and
the "qua bot" sentence goes.

MULTI (worktree 47) rewrites how /clients/<id>/matches loads its data. These
tests pin only the empty state's text and link, never the load path; the
harness records the real reply of MULTI's endpoint too (uis_harness.py
EMPTY_MATCH_GETS), and the guard below fails loudly if the page calls an
endpoint the harness does not record.

Spec: _spec_uistates.md section 4.
"""
import json
import re
from urllib.parse import unquote

import pytest

from uis_harness import empty_match_replies, go_targets, render, scan  # noqa: F401

PRONOUN = re.compile(r"\b(anh|chị)\b", re.I)


def _page(replies, tmp_path, path, click=None, name="m"):
    r = render(tmp_path, path, replies, click=click, name=name)
    unknown = [c for c in r["calls"] if c not in replies]
    # harness must follow the endpoint the page really calls (MULTI note in the spec)
    assert not unknown, ("page called an endpoint the harness does not record", unknown)
    return r


def _check_one_link(r, target, replies, tmp_path, path, name):
    s = scan(r["first"]["html"])
    goes = go_targets(s)
    # one in-content action; the id may be written URL-encoded or not
    assert [unquote(g) for g in goes] == [target], (goes, s.alltext[:300])
    # list-like screen: the action is in the content, not a bottom button (CLAUDE.md A3)
    assert all("main" not in b for b in r["buttons"]), r["buttons"]
    assert not any(PRONOUN.search(p) for p in s.paras), s.paras      # Q2 decided: no pronoun
    after = _page(replies, tmp_path, path, click=("data-go", goes[0]), name=name + "-go")
    assert unquote(after["after"]["current"]) == target, after["after"]["current"]   # real router lands there
    assert "Không tìm thấy trang này" not in after["after"]["html"]        # pages-static.js:29
    return s


def test_listing_clients_empty_links_to_edit_this_listing(empty_match_replies, tmp_path):
    replies, lid, _cid = empty_match_replies
    status, body = replies["GET /api/listing/" + lid + "/clients"]
    assert status == 200 and '"items": []' in body, body               # real server, no client fits
    path = "/listings/" + lid + "/clients"
    r = _page(replies, tmp_path, path, name="lc")
    s = _check_one_link(r, "/listings/" + lid + "/edit", replies, tmp_path, path, "lc")
    assert "Chưa có khách phù hợp" in s.headings, s.headings           # pages-listings.js:361 title kept


def test_client_matches_empty_links_to_edit_this_client(empty_match_replies, tmp_path):
    # CHANGED by the gate in round 1 under coordinator ruling A (24/10): since MULTI the page
    # loads GET /api/send/listings, which returns every sendable listing with a matched flag
    # (db/send_rules.py:49-78). Old text: the whole page has exactly one data-go and no bottom
    # button. New text: the empty "Hợp với khách" part has exactly one way out, to
    # /clients/<id>/edit; the available listings and "Xem lại (n)" stay as on main; nothing hidden.
    replies, lid, cid = empty_match_replies
    status, body = replies["GET /api/client/" + cid + "/matches"]
    assert status == 200 and '"items": []' in body, body               # real server, no listing fits
    status, body = replies["GET /api/send/listings"]
    rows = json.loads(body)["items"]
    assert status == 200 and [(i["id"], i["matched"]) for i in rows] == [(lid, False)], body
    path = "/clients/" + cid + "/matches"
    target = "/clients/" + cid + "/edit"
    r = _page(replies, tmp_path, path, name="cm")
    s = scan(r["first"]["html"])
    card = "/listings/" + lid
    goes = [unquote(g) for g in go_targets(s)]
    # G2/S7: besides listing cards, the empty state keeps the edit-client step and adds the inventory step.
    assert target in goes, (goes, s.alltext[:300])
    assert "/listings" in goes, (goes, s.alltext[:300])
    assert "Chưa có căn khớp" in s.headings, s.headings                # ruling B: listings exist, none match
    # nothing hidden: the available listing stays pickable and the bottom button stays (main/MULTI)
    assert any(a.get("data-pick") == lid for _t, a in s.attrs), s.alltext[-300:]
    assert any("main" in b for b in r["buttons"]), r["buttons"]
    assert not any(PRONOUN.search(p) for p in s.paras), s.paras      # Q2 decided: no pronoun
    after = _page(replies, tmp_path, path, click=("data-go", target), name="cm-go")
    assert unquote(after["after"]["current"]) == target, after["after"]["current"]
    assert "Không tìm thấy trang này" not in after["after"]["html"]        # pages-static.js:29


def test_client_matches_empty_drops_the_bot_sentence(empty_match_replies, tmp_path):
    replies, _lid, cid = empty_match_replies
    r = _page(replies, tmp_path, "/clients/" + cid + "/matches", name="cm2")
    s = scan(r["first"]["html"])
    assert "Chưa có căn khớp" in s.headings, s.headings                # the empty state is shown
    # pages-more.js:163: wrong since the web form edits the needs (pages-forms.js:474)
    assert not re.search(r"qua bot", s.alltext, re.I), s.alltext[-300:]
