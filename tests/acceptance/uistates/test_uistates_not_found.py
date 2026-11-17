"""UISTATES acceptance, part 3: one shared not-found state (gate round 0, G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Defect (390px audit 23/10, shots390/index.md:47-76): a detail or edit screen
opened with an id the broker does not have shows "Không tìm thấy" and the
sentence ERROR_TEXT.not_found "Không tìm thấy dữ liệu, anh/chị kiểm tra lại rồi
thử lại giúp em nhé." (ui2.js:153 via errorState ui2.js:411), which asks for a
retry that cannot help, and offers no way to the list. deal-edit
(pages-lists.js:512) and template-detail (pages-tools.js:446-448) draw their
own variants; template-detail's button calls App.back (pages-tools.js:527),
a self-drawn Back, which CLAUDE.md A3 forbids inside Telegram.

Server facts: an id that is not the broker's answers 404 {"error":"not_found"}
(webapp/server.py:169 ownership check); the replies here come from the real
server for an empty account (uis_harness.server_replies).

Spec: _spec_uistates.md section 3.
"""
import re

import pytest

from uis_harness import (NETWORK, NOT_FOUND_SCREENS, MISSING_LISTING, go_targets, has_attr,
                         render, scan, server_replies)  # noqa: F401

IDS = [s[0] for s in NOT_FOUND_SCREENS]
PRONOUN = re.compile(r"\b(anh|chị)\b", re.I)


@pytest.mark.parametrize("name,path,list_path", NOT_FOUND_SCREENS, ids=IDS)
def test_not_found_links_to_its_list(server_replies, tmp_path, name, path, list_path):
    res = render(tmp_path, path, server_replies, click=("data-go", list_path), name=name)
    s = scan(res["first"]["html"])
    # one way out, in the content, to the list of docs/design/navigation-2026-10-17.md:123-151
    assert list_path in go_targets(s), (name, go_targets(s), s.alltext[:300])
    # no self-drawn Back inside Telegram (CLAUDE.md A3; pages-tools.js:447 data-back -> App.back)
    assert not has_attr(s, "data-back"), (name, s.alltext[:300])
    # a 404 is not cured by retrying (ui2.js:411 has no retry; keep it that way)
    assert not has_attr(s, "data-retry"), (name, s.alltext[:300])
    # tapping it through the real router (router.js:294-298) opens that list
    assert res["after"]["current"] == list_path, (name, res["after"]["current"])


@pytest.mark.parametrize("name,path,list_path", NOT_FOUND_SCREENS, ids=IDS)
def test_not_found_sentence_fits_a_missing_item(server_replies, tmp_path, name, path, list_path):
    res = render(tmp_path, path, server_replies, name=name)
    s = scan(res["first"]["html"])
    text = s.alltext
    assert res["notFoundOld"] not in text, (name, text[:300])     # ui2.js:153 sentence
    assert "thử lại" not in text.lower(), (name, text[:300])      # nothing to retry on a 404
    # the server's 404 means deleted OR not this account's (server.py:169)
    assert "xóa" in text and "tài khoản" in text, (name, text[:300])
    # pronoun: the page cannot know the broker's choice; the new sentence uses none (spec Q2 default)
    assert not PRONOUN.search(text), (name, text[:300])
    # a heading still names the state (ui2.js:411 'Không tìm thấy')
    assert any(h.startswith("Không tìm thấy") for h in s.headings), (name, s.headings)


def test_not_found_state_is_shared_and_errors_keep_retry(server_replies, tmp_path):
    sentences = {}
    for name, path, _list in NOT_FOUND_SCREENS:
        res = render(tmp_path, path, server_replies, name=name)
        s = scan(res["first"]["html"])
        sentences[name] = tuple(p for p in s.paras if p)
        # list screens and not-found states have no bottom button (CLAUDE.md A3)
        assert "main" not in (res["buttons"][-1] if res["buttons"] else []), (name, res["buttons"])
    # the same explanatory sentence on every screen = one shared helper in ui2.js
    assert len(set(sentences.values())) == 1, sentences
    # guard: a network failure on a detail screen is still the shared retry block
    rep = dict(server_replies)
    rep["GET /api/listing/" + MISSING_LISTING] = NETWORK
    res = render(tmp_path, "/listings/" + MISSING_LISTING, rep, name="net")
    s = scan(res["first"]["html"])
    assert res["networkText"] in s.paras, (s.paras,)                # ui2.js:149 + :412
    assert has_attr(s, "data-retry"), s.alltext[:300]               # ui2.js:413
    assert "/listings" not in go_targets(s), go_targets(s)          # not the not-found state
