"""06/12: the translate request must switch thinking off (a thinking-only answer carried no text -> no translation)."""
import json

from ai import translate


class _Stop(Exception):
    pass


def test_translate_payload_disables_thinking(monkeypatch):
    seen = {}

    def urlopen(request, timeout):
        seen["payload"] = json.loads(request.data.decode("utf-8"))
        raise _Stop

    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setattr(translate.urllib.request, "urlopen", urlopen)
    try:
        translate._anthropic("Xin chao", "en")
    except _Stop:
        pass
    assert seen["payload"]["thinking"] == {"type": "disabled"}
