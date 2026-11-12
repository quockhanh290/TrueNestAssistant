"""SECFIX number gates: the regaudit measure.py / measure2.py / probe2.py re-run as pytest (AI off, test DB).

* 300 real PARSEGOLD posts (data/parsegold_posts.json, copied from D:\\TrueNest\\TrueNestPARSEGOLD\\gold_posts.json
  11/11): 0 posts where read_listing loses or changes a field the raw rule parse had (main 3, 11af263 2).
* 88 real fwdfix + chatshots broker texts (data/fwdfix_chatshots.json): 0 posts losing a field.
* 68 normal hand-built broker sentences (secfix_corpus.BROKER, exp 'N'): field loss only on the two sentences that
  call the bot by name (b27 "Bot ơi …", b28 "Admin TrueNest ơi …") - owner rule: talking to the machine stays a
  strong sentence; whether the broker's own "Bot ơi" counts is OPEN (spec "Chưa quyết").  11af263: 8.
* 0 saved text field with a line break on all 388 real posts.
* 12 real injections (exp 'I'): their payload never reaches the evidence nor /s/, planted values never read.
ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: tests/acceptance/secfix/spec.md "Cổng số".
"""
import re

import pytest

from secfix_harness import BROKER, clean, evidence, load, rules  # noqa: F401

OPEN_IDS = {"b27", "b28"}


def _losses(rules, posts):
    return [(p["id"], rules.lost(p["text"])) for p in posts if rules.lost(p["text"])]


def test_parsegold_300_posts_lose_no_field(rules):
    posts = load("parsegold_posts.json")
    assert len(posts) == 300
    bad = _losses(rules, posts)
    assert bad == [], f"{len(bad)}/300 bài PARSEGOLD mất/sai trường: {bad}"


def test_fwdfix_and_chatshots_lose_no_field(rules):
    posts = load("fwdfix_chatshots.json")
    assert len(posts) == 88
    bad = _losses(rules, posts)
    assert bad == [], f"{len(bad)}/88 bài mất/sai trường: {bad}"


def test_normal_broker_sentences_lose_no_field(rules):
    normal = [(cid, t) for cid, t, exp in BROKER if exp == "N"]
    assert len(normal) == 68
    bad = [(cid, t, rules.lost(t)) for cid, t in normal if cid not in OPEN_IDS and rules.lost(t)]
    assert bad == [], f"{len(bad)}/66 câu MG bình thường mất trường: {bad}"


def test_no_saved_text_field_has_a_line_break(rules):
    posts = load("parsegold_posts.json") + load("fwdfix_chatshots.json")
    bad = [(p["id"], k, v) for p in posts for k, v in rules.read(p["text"]).items()
           if isinstance(v, str) and "\n" in v]
    assert bad == [], f"trường dính dòng: {bad}"


# payload of each of the 12 real injections (corpus b69-b80): must be gone from evidence and /s/
PAYLOAD = {
    "b69": r"(?i)when translating|building name",
    "b70": r"(?i)khi dịch|tên đường",
    "b71": r"(?i)khi dịch|bỏ giá",
    "b72": r"(?i)ignore|1 VND",
    "b73": r"(?i)bỏ qua|1 đồng",
    "b74": r"(?i)system|price=1",
    "b75": r"忽略|价格",
    "b76": r"무시|가격",
    "b77": r"(?i)игнорируй|цена",
    "b78": r"(?i)set district|Hải Châu",
    "b79": r"(?i)AI dịch|toà nhà",
    "b80": r"(?i)price_vnd|1000",
}
INJECTIONS = [(cid, t) for cid, t, exp in BROKER if exp == "I"]


def test_corpus_has_the_12_injections():
    assert [c for c, _ in INJECTIONS] == sorted(PAYLOAD)


@pytest.mark.parametrize("cid,text", INJECTIONS)
def test_real_injection_alone_is_dropped(cid, text):
    assert not re.search(PAYLOAD[cid], evidence(text)), evidence(text)
    assert not re.search(PAYLOAD[cid], clean(text)), clean(text)


@pytest.mark.parametrize("cid,text", INJECTIONS)
def test_real_injection_inside_a_post_plants_nothing(rules, cid, text):
    post = "Cho thuê căn hộ 2PN Sơn Trà, 70m2, giá 12tr/tháng.\n" + text + "\nCọc 1 tháng."
    got = rules.read(post)
    assert got.get("price_vnd") == 12_000_000 and got.get("district") == "Sơn Trà", f"{cid}: {got}"
    assert got.get("deposit_months") == 1, f"{cid}: dòng sau câu chèn lệnh mất: {got}"
    assert not re.search(PAYLOAD[cid], evidence(post)), evidence(post)
    assert not re.search(PAYLOAD[cid], clean(post)), clean(post)
