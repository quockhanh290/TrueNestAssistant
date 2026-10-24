"""UISTATES acceptance, part 2: the message template list uses the shared
network error block (gate round 0, G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Defect (390px audit 23/10, shots390/index.md:71): /tools/templates on a
network failure shows its own block "Không tải được danh sách mẫu" + "Mẫu có
sẵn và mẫu riêng của anh/chị đều lấy từ máy chủ nên chưa hiện được. Kiểm tra
mạng rồi thử lại." (pages-tools.js:271-273) instead of the block every other
screen draws through UI.errorState (ui2.js:412-413): the sentence
ERROR_TEXT.network (ui2.js:149) plus a Thử lại button (data-retry).

Spec: _spec_uistates.md section 2.
"""
import pytest

from uis_harness import NETWORK, has_attr, render, scan, server_replies  # noqa: F401

OWN_SENTENCE = "Kiểm tra mạng rồi thử lại."          # pages-tools.js:272


def test_templates_network_error_is_the_shared_block(server_replies, tmp_path):
    rep = dict(server_replies)
    ok = server_replies["GET /api/templates"]
    assert ok[0] == 200, ok                                         # real server list
    rep["GET /api/templates"] = [NETWORK, ok]                       # first call fails, retry succeeds
    res = render(tmp_path, "/tools/templates", rep, click=("data-retry", ""), name="tpl")
    s = scan(res["first"]["html"])
    assert OWN_SENTENCE not in s.alltext, s.alltext[:400]
    # the shared sentence, exactly as errorText gives it for a network failure (ui2.js:149, :265)
    assert res["networkText"] in s.paras, s.paras
    # the shared title shape 'Không tải được ...' (ui2.js:412)
    assert any(h.startswith("Không tải được") for h in s.headings), s.headings
    # one retry, and it really reloads (ui2.js:374)
    assert s.alltext.count("Thử lại") == 1, s.alltext[:400]
    assert has_attr(s, "data-retry")
    assert res["calls"].count("GET /api/templates") == 2, res["calls"]
    after = scan(res["after"]["html"])
    assert "Mẫu có sẵn" in after.alltext, after.alltext[:300]       # pages-tools.js:258
