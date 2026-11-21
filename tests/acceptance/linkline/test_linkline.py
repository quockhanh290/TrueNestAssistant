"""LINKLINE acceptance (owner approved 21/11): a link in a message to the client always sits on its own line.

Real bug: the default line "🔗 Ảnh và chi tiết: {link}" reached a phone as the link
"t:%20https://.../s/aLRKvkard" (the link started at the "t:" of "tiết:" and lost the last 3 characters
of the token), because Telegram on phones guessed the link boundary from the text around it.

Rule pinned here:
  * the line that holds a share link holds only that link (strip), nothing glued before or after;
  * for the built-in templates the line just above it is the localized label (link_labels), which ends with
    a colon (":" or the full-width "：" of Chinese);
  * the link keeps its whole token; the compare link keeps "#so-sanh";
  * a broker-edited text gets the same treatment wherever {link} / {compare_link} was typed; a text that
    already has the link on its own line is not changed (no blank line added);
  * bot and mini app give the same message for the same input;
  * what is stored (the broker's saved templates, the template tables) is not rewritten: only the built
    message changes.

Real paths only: db.send_message.build_client_message (the builder behind send_rules.prepare_send, used by the
bot compose step and by POST /api/share), send_rules.preview_send (the review box text), the bot through
bot.on_callback (mt_harness.Harness.compose / bot_template_copy) and the web through the real HTTP server
(Harness.web_send). Each test runs on a fresh temporary SQLite file (Harness), never broker_bot.db.

Note: the bot has no "edit the text" step (feat_sendclient only offers the 3 built-in templates), so
bot = web is checked on the built-in templates; edited texts are checked on the builder and on POST /api/share.

ACCEPTANCE FILE (rule R21): written by the gate (Claude Opus). Codex must not edit, rename, skip or xfail it.
"""
import copy
import os
import pathlib
import re
import sys

import pytest


def _find_root():
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "bot.py").exists() and (parent / "geo/locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))

import db  # noqa: E402
from db import send_rules, send_message  # noqa: E402
from mt_harness import Harness, HTTPS_BASE  # noqa: E402

LANGS = ("vi", "en", "ko", "zh", "ru")
TEMPLATES = tuple(send_message.TEMPLATE_KEYS)
TOKEN = "aLRKvkard7Qx2mPz9TbW4nYc"          # shape of the real token that lost its last 3 characters
URL = HTTPS_BASE + "/s/" + TOKEN
CMP = URL + "#so-sanh"
COLONS = (":", "\uff1a")                     # ":" and the full-width colon of the Chinese labels
_TOKEN_IN_TEXT = re.compile(re.escape(HTTPS_BASE) + r"/s/([A-Za-z0-9_-]+)")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _setup(h, uid, n, name="Lan"):
    me = h.broker(uid)
    lids = h.listings(me, n, "LL")
    cid = h.client(me, name)
    return me, cid, lids


def _rows(lids):
    return [db.get_listing(x) for x in lids]


def _hits(lines, url):
    """Indexes of the lines that hold url (the main link does not count inside the compare link)."""
    if url.endswith("#so-sanh"):
        return [i for i, ln in enumerate(lines) if url in ln]
    return [i for i, ln in enumerate(lines) if url in ln.replace(url + "#so-sanh", "")]


def assert_alone(msg, url, ctx, label=None):
    """The link appears once, alone on its line; with label, the line just above is exactly that label."""
    lines = msg.splitlines()
    hits = _hits(lines, url)
    assert len(hits) == 1, f"{ctx}: link {url} must appear exactly once, found {len(hits)}: {msg!r}"
    i = hits[0]
    assert lines[i].strip() == url, \
        f"{ctx}: the link line must hold only the link, got {lines[i]!r} in {msg!r}"
    if label is not None:
        assert label.endswith(COLONS), f"{ctx}: label {label!r} must end with a colon"
        assert i > 0 and lines[i - 1].strip() == label, \
            f"{ctx}: the line just above the link must be the label {label!r}, got " \
            f"{(lines[i - 1] if i else None)!r} in {msg!r}"
    return i


def assert_whole_tokens(msg, token, ctx):
    found = _TOKEN_IN_TEXT.findall(msg)
    assert found and all(t == token for t in found), \
        f"{ctx}: every share link must carry the whole token {token!r}, found {found} in {msg!r}"


def _labels(template, lang, n):
    main, compare = send_message.link_labels(template, lang, n)
    return main.strip(), compare.strip()


# ----------------------------------------------------------------- a. built-in templates, 5 languages
@pytest.mark.parametrize("template", TEMPLATES)
@pytest.mark.parametrize("lang", LANGS)
def test_builtin_template_puts_each_link_alone_under_its_label(h, lang, template):
    """Both message paths of the built-in templates, client with a name and without, 1 and 2 listings:
    composed directly (bot compose, prepare_send text=None) and from the review box text (mini app,
    preview_send text then POST /api/share with that text)."""
    me, cid, lids = _setup(h, 9100 + LANGS.index(lang) * 10 + TEMPLATES.index(template), 2)
    for n in (1, 2):
        ids = lids[:n]
        main_label, cmp_label = _labels(template, lang, n)
        for who, client in (("named", db.get_client(cid)), ("no client", None)):
            review = send_rules.preview_send(me, ids, cid if client else None, lang=lang,
                                             template=template)
            assert review["ok"], review
            paths = {
                "composed": send_message.build_client_message(
                    client, _rows(ids), "chị", lang, base_url=HTTPS_BASE, token=TOKEN,
                    template=template),
                "review box": send_message.build_client_message(
                    client, _rows(ids), "chị", lang, base_url=HTTPS_BASE, token=TOKEN,
                    template=template, text=review["text"]),
            }
            for path, msg in paths.items():
                ctx = f"{lang}/{template}/{n} listing(s)/{who}/{path}"
                assert "{link}" not in msg and "{compare_link}" not in msg, f"{ctx}: {msg!r}"
                i_main = assert_alone(msg, URL, ctx, label=main_label)
                if n >= 2 and template != "short":
                    i_cmp = assert_alone(msg, CMP, ctx + " compare", label=cmp_label)
                    assert i_cmp > i_main, f"{ctx}: compare link must come after the main link: {msg!r}"
                else:
                    # approved short template (TPLFIX 8/11) has only the main link at any count
                    assert "#so-sanh" not in msg, \
                        f"{ctx}: one listing / short template gets no compare link: {msg!r}"
                assert_whole_tokens(msg, TOKEN, ctx)
                assert "\n\n\n" not in msg, f"{ctx}: double blank gap: {msg!r}"


# ----------------------------------------------------------------- b. texts the broker edited
# (text typed in the review box, 1 or 2 listings, expected label line above the link or None)
EDITED = {
    "label with space": ("Chào chị\nXem chi tiết: {link}\nCảm ơn chị", 1, "Xem chi tiết:"),
    "label glued": ("Chào chị\nXem tại{link}\nCảm ơn chị", 1, "Xem tại"),
    "colon glued, dot after": ("Chào chị\nLink:{link}.\nCảm ơn chị", 1, "Link:"),
    "link starts the line": ("Chào chị\n{link} chị xem nhé\nCảm ơn chị", 1, "Chào chị"),
    "link inside a sentence": ("Chào chị, xem ở {link} nhé", 1, "Chào chị, xem ở"),
    "both links glued": ("Chào chị\nXem: {link}\nSo sánh:{compare_link}\nCảm ơn chị", 2, "Xem:"),
}
# words of the edited text that must survive somewhere in the message
KEPT = {
    "label with space": ["Chào chị", "Xem chi tiết:", "Cảm ơn chị"],
    "label glued": ["Chào chị", "Xem tại", "Cảm ơn chị"],
    "colon glued, dot after": ["Chào chị", "Link:", "Cảm ơn chị"],
    "link starts the line": ["Chào chị", "chị xem nhé", "Cảm ơn chị"],
    "link inside a sentence": ["Chào chị, xem ở", "nhé"],
    "both links glued": ["Chào chị", "Xem:", "So sánh:", "Cảm ơn chị"],
}


def _edited_message(h, me, cid, lids, text, path):
    """(message, main url) for an edited text on the builder or on the real POST /api/share."""
    if path == "builder":
        return send_message.build_client_message(db.get_client(cid), _rows(lids), "chị", "vi",
                                                  base_url=HTTPS_BASE, token=TOKEN,
                                                  template="greet", text=text), URL
    code, body = h.web_send(me, cid, lids, "vi", template="greet", text=text)
    assert code == 200, body
    return body["message"], body["url"]


@pytest.mark.parametrize("path", ["builder", "web"])
@pytest.mark.parametrize("case", list(EDITED))
def test_edited_text_link_goes_to_its_own_line(h, case, path):
    text, n, above = EDITED[case]
    me, cid, lids = _setup(h, 9300 + list(EDITED).index(case) * 2 + (path == "web"), n)
    msg, url = _edited_message(h, me, cid, lids, text, path)
    ctx = f"{case}/{path}"
    lines = msg.splitlines()
    i = assert_alone(msg, url, ctx)
    assert i > 0 and lines[i - 1].strip() == above, \
        f"{ctx}: the text before the link ({above!r}) must stay on the line just above it: {msg!r}"
    if n >= 2:
        assert_alone(msg, url + "#so-sanh", ctx + " compare")
        j = _hits(lines, url + "#so-sanh")[0]
        assert lines[j - 1].strip() == "So sánh:", f"{ctx}: compare label must stay above it: {msg!r}"
    token = url.rsplit("/s/", 1)[1]
    assert_whole_tokens(msg, token, ctx)
    for words in KEPT[case]:
        assert words in msg, f"{ctx}: the broker's words {words!r} were lost: {msg!r}"
    assert "\n\n" not in msg, f"{ctx}: a blank line was added: {msg!r}"


ALREADY_RIGHT = {
    "label line then link": ("Chào chị\nXem chi tiết:\n{link}\nCảm ơn chị", 1),
    "link first line": ("{link}\nChào chị, căn này đẹp lắm", 1),
    "both links on own lines": ("Chào chị\nXem:\n{link}\nSo sánh:\n{compare_link}\nCảm ơn chị", 2),
}


@pytest.mark.parametrize("case", list(ALREADY_RIGHT))
def test_text_with_link_already_on_its_own_line_is_unchanged(h, case):
    """Guard: a text that already has every link on a line of its own only gets the placeholders replaced."""
    text, n = ALREADY_RIGHT[case]
    me, cid, lids = _setup(h, 9400 + list(ALREADY_RIGHT).index(case), n)
    msg, _ = _edited_message(h, me, cid, lids, text, "builder")
    want = text.replace("{link}", URL).replace("{compare_link}", CMP)
    assert msg == want, f"{case}: expected the text with only the links filled in:\n{want!r}\ngot\n{msg!r}"


# ----------------------------------------------------------------- c. bot = mini app
@pytest.mark.parametrize("template", TEMPLATES)
@pytest.mark.parametrize("lang", LANGS)
def test_bot_and_web_give_the_same_message_with_links_alone(h, lang, template):
    me, cid, lids = _setup(h, 9500 + LANGS.index(lang) * 10 + TEMPLATES.index(template), 2)
    h.compose(me, cid, lids, lang)
    bot_msg, _ = h.bot_template_copy(me, template)
    assert bot_msg, f"{lang}/{template}: the bot gave no client message"
    code, body = h.web_send(me, cid, lids, lang=lang, template=template)
    assert code == 200, body
    web_msg = body["message"]
    assert h.normalize(bot_msg) == h.normalize(web_msg), \
        f"{lang}/{template}: bot and web differ:\n{bot_msg!r}\nvs\n{web_msg!r}"
    main_label, cmp_label = _labels(template, lang, 2)
    for side, msg in (("bot", bot_msg), ("web", web_msg)):
        tokens = h.tokens(msg)
        assert tokens, f"{lang}/{template}/{side}: no share link: {msg!r}"
        url = HTTPS_BASE + "/s/" + tokens[0]
        ctx = f"{lang}/{template}/{side}"
        assert_alone(msg, url, ctx, label=main_label)
        if template != "short":
            assert_alone(msg, url + "#so-sanh", ctx + " compare", label=cmp_label)
        else:
            assert "#so-sanh" not in msg, f"{ctx}: short template gets no compare link: {msg!r}"
        assert_whole_tokens(msg, tokens[0], ctx)


# ----------------------------------------------------------------- d. stored data is not rewritten
def test_saved_template_and_template_tables_are_not_rewritten(h):
    """Guard: only the built message changes; the broker's saved template row, the review box text and the
    template tables in memory stay exactly as they were."""
    me, cid, lids = _setup(h, 9600, 2)
    content = "Chào chị\nXem chi tiết: {link}\nSo sánh:{compare_link}\nCảm ơn chị"
    tpl_id = db.create_template(me, "Mẫu có link", content)
    before_row = dict(db.get_template(tpl_id, broker_id=me))
    tables = [send_message.TEMPLATES, send_message.NO_NAME_TEMPLATES, send_message.LINK_LABELS]
    before_tables = copy.deepcopy(tables)
    before_review = {(lang, t): send_rules.preview_send(me, lids, cid, lang=lang, template=t)["text"]
                     for lang in LANGS for t in TEMPLATES}

    code, body = h.web_send(me, cid, lids, "vi", template="greet", text=before_row["content"])
    assert code == 200, body
    for lang in LANGS:
        for t in TEMPLATES:
            send_message.build_client_message(db.get_client(cid), _rows(lids), "chị", lang,
                                              base_url=HTTPS_BASE, token=TOKEN, template=t)
            send_message.build_client_message(db.get_client(cid), _rows(lids), "chị", lang,
                                              base_url=HTTPS_BASE, token=TOKEN, template=t,
                                              text=before_review[(lang, t)])

    assert db.get_template(tpl_id, broker_id=me) == before_row, "the saved template row was rewritten"
    assert tables == before_tables, "building a message changed the template tables in memory"
    after_review = {(lang, t): send_rules.preview_send(me, lids, cid, lang=lang, template=t)["text"]
                    for lang in LANGS for t in TEMPLATES}
    assert after_review == before_review, "the review box text changed after sending"
