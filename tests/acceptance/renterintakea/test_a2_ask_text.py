"""A2: the "write it yourself" prompt carries the approved example (vi/en verbatim; ru/zh/ko present, own text)."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ria_harness import ASK_TEXT_EN, ASK_TEXT_VI_TAIL, LANGS, datas, env, text  # noqa: E402,F401


def test_a2_vi_en_wording_is_the_approved_one():
    vi, en = text("ask_text", "vi"), text("ask_text", "en")
    # vi: "[[You]] hãy viết ..." - [[You]] is replaced by the address word (renter_text.py:168)
    assert vi.endswith(ASK_TEXT_VI_TAIL) and len(vi) - len(ASK_TEXT_VI_TAIL) <= 12, vi
    assert en == ASK_TEXT_EN, en


def test_a2_every_language_has_an_example():
    en = text("ask_text", "en")
    for lang in ("ru", "zh", "ko"):
        value = text("ask_text", lang)
        assert value and value != en, lang
        # the example names a 15-million budget and a 12-month lease in every language (numbers stay digits)
        assert "15" in value and "12" in value, (lang, value)


def test_a2_the_bot_sends_it_when_the_renter_chooses_to_write(env):
    for n, lang in enumerate(("vi", "en", "ru")):
        uid = 881200 + n
        out = env.cmd(uid, "start", lang)
        mode = [d for d in datas(out) if d.startswith("rb:mode:") and d.endswith(":text")]
        assert mode, (lang, out)
        shown = env.tap(uid, mode[0], lang)
        body = " ".join(e["text"] for e in shown)
        assert text("ask_text", lang) in body, (lang, body)
        assert "15" in body, (lang, body)
