"""ONEHOME acceptance (owner approved the wording 21/11): a message that sends exactly ONE listing does not
close with a question about choosing among several listings. Messages with two or more listings keep today's
wording character for character.

Approved closing lines for one listing (vi / en, client with a name and without; the pronoun slot works as in
the current templates, so a client with no gender gets "Anh/chị"):
  greet   vi "{pronoun} thấy ưng thì em sắp xếp đi xem nhé ạ? 😊"      en "Would you like to view it? 😊"
  viewing vi "{pronoun} muốn đi xem hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅"
          en named "{pronoun}, tell me when you would like to view it. 📅" / no name "Tell me when you would like to view it. 📅"
  short   vi unchanged                                                en "..., message me after you view it!" / "Message me after you view it!"
ko / zh / ru are translated by Codex from the vi / en meaning; pinned here only by meaning: no "which one"
question left in the closing line (ko "어떤 매물" / "어떤 집", zh "哪一套" / "哪套", ru "Какой вариант"), the greet and
viewing closing lines differ from the several-listing ones, and the Russian count words are singular.

Real paths, like LINKLINE: the bot (bot.on_callback through mt_harness: compose, template menu, Copy), POST
/api/share with the built-in template, and the mini app review box (send_rules.preview_send text, then POST
/api/share with that text). Fresh temporary SQLite per test (Harness), never broker_bot.db.

TWO_LISTINGS below is today's output (first line, closing line) captured from main c932766c on 20/11 for the
fixture listings: the regression guard for two listings.

ACCEPTANCE FILE (rule R21): written by the gate (Claude Opus). Codex must not edit, rename, skip or xfail it.
"""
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

from db import send_rules, send_message  # noqa: E402
from mt_harness import Harness  # noqa: E402

LANGS = ("vi", "en", "ko", "zh", "ru")
TEMPLATES = tuple(send_message.TEMPLATE_KEYS)
WHO = {"named": "Lan", "noname": ""}

# (who, lang, template) -> (first line, closing line) of today's two-listing message
TWO_LISTINGS = {
    ('named', 'en', 'greet'): ('Hi Lan! I found 2 properties matching your needs:', 'Which one would you like to view? 😊'),
    ('named', 'en', 'short'): ('Hi Lan, I am sending Lan 2 properties:', 'Lan, message me after you view them!'),
    ('named', 'en', 'viewing'): ('Hi Lan! Here are the 2 properties we discussed:', 'Lan, tell me which one and when you would like to view it. 📅'),
    ('named', 'ko', 'greet'): ('안녕하세요 Lan님! 요청하신 조건에 맞는 매물 2개를 찾았습니다:', '어떤 매물을 보시겠어요? 😊'),
    ('named', 'ko', 'short'): ('Lan님, Lan께 매물 2개를 보내요:', 'Lan, 보신 뒤 연락 주세요!'),
    ('named', 'ko', 'viewing'): ('Lan님, 이야기한 매물 2개를 다시 보내요:', 'Lan, 언제 어떤 집을 볼지 알려주세요. 📅'),
    ('named', 'ru', 'greet'): ('Здравствуйте, Lan! Нашёл 2 варианта по вашему запросу:', 'Какой вариант хотите посмотреть? 😊'),
    ('named', 'ru', 'short'): ('Lan, отправляю Lan 2 варианта:', 'Lan, напишите после просмотра!'),
    ('named', 'ru', 'viewing'): ('Lan, вот 2 объекта, которые мы обсуждали:', 'Lan, сообщите, что и когда посмотреть. 📅'),
    ('named', 'vi', 'greet'): ('Chào Lan! Em có 2 căn phù hợp với nhu cầu của anh/chị đây ạ:', 'Anh/chị ưng căn nào để em sắp xếp đi xem ạ? 😊'),
    ('named', 'vi', 'short'): ('Chào Lan, em gửi anh/chị 2 căn nhé:', 'Anh/chị xem rồi nhắn em nha!'),
    ('named', 'vi', 'viewing'): ('Chào Lan! Em gửi lại anh/chị 2 căn mình đã trao đổi:', 'Anh/chị muốn đi xem căn nào, hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅'),
    ('named', 'zh', 'greet'): ('您好Lan！我找到了2套符合您需求的房源：', '您想看哪一套呢？😊'),
    ('named', 'zh', 'short'): ('Lan，我给Lan发2套房源：', 'Lan，看完请联系我！'),
    ('named', 'zh', 'viewing'): ('Lan，这是我们讨论过的2套房源：', 'Lan想看哪套、什么时候看请告诉我。📅'),
    ('noname', 'en', 'greet'): ('Hi! I found 2 properties matching your needs:', 'Which one would you like to view? 😊'),
    ('noname', 'en', 'short'): ('Hi! I am sending you 2 properties:', 'Message me after you view them!'),
    ('noname', 'en', 'viewing'): ('Hi! Here are the 2 properties we discussed:', 'Tell me which one and when you would like to view it. 📅'),
    ('noname', 'ko', 'greet'): ('안녕하세요! 요청하신 조건에 맞는 매물 2개를 찾았습니다:', '어떤 매물을 보시겠어요? 😊'),
    ('noname', 'ko', 'short'): ('안녕하세요! 요청하신 매물 2개를 보내요:', '보신 뒤 연락 주세요!'),
    ('noname', 'ko', 'viewing'): ('안녕하세요! 이야기한 매물 2개를 다시 보내요:', '언제 어떤 집을 볼지 알려주세요. 📅'),
    ('noname', 'ru', 'greet'): ('Здравствуйте! Нашёл 2 варианта по вашему запросу:', 'Какой вариант хотите посмотреть? 😊'),
    ('noname', 'ru', 'short'): ('Здравствуйте! Отправляю вам 2 варианта:', 'Напишите после просмотра!'),
    ('noname', 'ru', 'viewing'): ('Здравствуйте! Вот 2 объекта, которые мы обсуждали:', 'Сообщите, что и когда посмотреть. 📅'),
    ('noname', 'vi', 'greet'): ('Chào anh/chị! Em có 2 căn phù hợp với nhu cầu của anh/chị đây ạ:', 'Anh/chị ưng căn nào để em sắp xếp đi xem ạ? 😊'),
    ('noname', 'vi', 'short'): ('Chào anh/chị! Em gửi anh/chị 2 căn nhé:', 'Anh/chị xem rồi nhắn em nha!'),
    ('noname', 'vi', 'viewing'): ('Chào anh/chị! Em gửi lại anh/chị 2 căn mình đã trao đổi:', 'Anh/chị muốn đi xem căn nào, hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅'),
    ('noname', 'zh', 'greet'): ('您好！我找到了2套符合您需求的房源：', '您想看哪一套呢？😊'),
    ('noname', 'zh', 'short'): ('您好！给您发2套房源：', '看完请联系我！'),
    ('noname', 'zh', 'viewing'): ('您好！这是我们讨论过的2套房源：', '想看哪套、什么时候看请告诉我。📅'),
}

ONE_EXACT = {
    ("named", "vi", "greet"): "Anh/chị thấy ưng thì em sắp xếp đi xem nhé ạ? 😊",
    ("noname", "vi", "greet"): "Anh/chị thấy ưng thì em sắp xếp đi xem nhé ạ? 😊",
    ("named", "vi", "short"): "Anh/chị xem rồi nhắn em nha!",
    ("noname", "vi", "short"): "Anh/chị xem rồi nhắn em nha!",
    ("named", "vi", "viewing"): "Anh/chị muốn đi xem hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅",
    ("noname", "vi", "viewing"): "Anh/chị muốn đi xem hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅",
    ("named", "en", "greet"): "Would you like to view it? 😊",
    ("noname", "en", "greet"): "Would you like to view it? 😊",
    ("named", "en", "short"): "Lan, message me after you view it!",
    ("noname", "en", "short"): "Message me after you view it!",
    ("named", "en", "viewing"): "Lan, tell me when you would like to view it. 📅",
    ("noname", "en", "viewing"): "Tell me when you would like to view it. 📅",
}
NO_CHOICE = {"ko": ("어떤 매물", "어떤 집"), "zh": ("哪一套", "哪套"), "ru": ("Какой вариант",)}


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _lines(text):
    return [ln.strip() for ln in (text or "").splitlines() if ln.strip()]


def _messages(h, uid, n, who, lang, template):
    """{path: client message} for one broker, one client, n listings, on the three real paths."""
    me = h.broker(uid)
    lids = h.listings(me, n, "GN")
    cid = h.client(me, WHO[who])
    h.compose(me, cid, lids, lang)
    bot_msg, _ = h.bot_template_copy(me, template)
    assert bot_msg, f"{who}/{lang}/{template}/{n}: the bot gave no client message"
    code, body = h.web_send(me, cid, lids, lang=lang, template=template)
    assert code == 200, body
    review = send_rules.preview_send(me, lids, cid, lang=lang, template=template)
    assert review["ok"], review
    code2, body2 = h.web_send(me, cid, lids, lang=lang, template=template, text=review["text"])
    assert code2 == 200, body2
    out = {"bot": bot_msg, "web": body["message"], "review box": body2["message"]}
    assert h.normalize(out["bot"]) == h.normalize(out["web"]), \
        f"{who}/{lang}/{template}/{n}: bot and web differ:\n{out['bot']!r}\nvs\n{out['web']!r}"
    return out


def _uid(base, who, lang, template):
    return base + list(WHO).index(who) * 100 + LANGS.index(lang) * 10 + TEMPLATES.index(template)


@pytest.mark.parametrize("template", TEMPLATES)
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("who", list(WHO))
def test_one_listing_closing_line_speaks_of_one_home(h, who, lang, template):
    msgs = _messages(h, _uid(9700, who, lang, template), 1, who, lang, template)
    two_first, two_last = TWO_LISTINGS[(who, lang, template)]
    for path, msg in msgs.items():
        ctx = f"{who}/{lang}/{template}/1 listing/{path}"
        last = _lines(msg)[-1]
        if (who, lang, template) in ONE_EXACT:
            want = ONE_EXACT[(who, lang, template)]
            assert last == want, f"{ctx}: closing line {last!r}, approved {want!r}: {msg!r}"
            continue
        for phrase in NO_CHOICE[lang]:
            assert phrase not in last, f"{ctx}: closing line still asks which one ({phrase!r}): {last!r}"
        if template in ("greet", "viewing"):
            assert last != two_last, f"{ctx}: closing line is still the several-listing one: {last!r}"
        if lang == "ru":
            assert not re.search(r"\b1 (варианта|вариантов|объекта|объектов)\b", msg), \
                f"{ctx}: Russian count word not singular: {msg!r}"


@pytest.mark.parametrize("template", TEMPLATES)
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("who", list(WHO))
def test_two_listings_wording_unchanged(h, who, lang, template):
    """Guard: with two listings the first and closing lines stay exactly today's."""
    msgs = _messages(h, _uid(9900, who, lang, template), 2, who, lang, template)
    want_first, want_last = TWO_LISTINGS[(who, lang, template)]
    for path, msg in msgs.items():
        lines = _lines(msg)
        ctx = f"{who}/{lang}/{template}/2 listings/{path}"
        assert lines[0] == want_first, f"{ctx}: first line {lines[0]!r}, want {want_first!r}"
        assert lines[-1] == want_last, f"{ctx}: closing line {lines[-1]!r}, want {want_last!r}"
