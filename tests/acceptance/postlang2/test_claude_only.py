"""Owner decision 30/10: posts are translated by Claude only."""
import translate


def _forbid(*_args, **_kwargs):
    raise AssertionError("free fallback must not be called")


def _setup(monkeypatch, claude):
    translate.clear_cache()
    monkeypatch.setattr(translate.config, "TRANSLATION_ENABLED", True)
    monkeypatch.setattr(translate, "_anthropic", claude)
    for name in ("_mymemory", "_lingva"):
        if hasattr(translate, name):
            monkeypatch.setattr(translate, name, _forbid)


def test_claude_failure_means_no_translation(monkeypatch):
    _setup(monkeypatch, lambda *a, **k: None)
    assert translate.translate("Hồ bơi", "en") is None


def test_failed_result_is_not_cached(monkeypatch):
    _setup(monkeypatch, lambda *a, **k: None)
    translate.translate("Hồ bơi", "en")
    _setup_ok = lambda *a, **k: "Swimming pool"
    monkeypatch.setattr(translate, "_anthropic", _setup_ok)
    assert translate.translate("Hồ bơi", "en") == "Swimming pool"


def test_claude_success_is_used(monkeypatch):
    _setup(monkeypatch, lambda *a, **k: "Swimming pool")
    assert translate.translate("Hồ bơi", "en") == "Swimming pool"
