"""Owner decision 30/10: posts are translated by Claude only."""
from ai import translate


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


# Owner decision 30/10: the public share page drops the free fallback too.
def _share_listing(tmp_path, monkeypatch):
    from core import config
    import db
    from db import translations
    path = str(tmp_path / "t.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(1, "b", "B")
    lid = db.create_listing(1, raw_text="x", status="submitted",
                            parsed={"description": "Căn hộ sáng gần biển"})
    from db import rawdesc
    rawdesc.mark_broker(lid)  # DESCSRC Khanh 08/11: this fixture text stands for a broker-typed description (confirmed)
    translate._failed_until.clear()
    monkeypatch.setattr(translate.config, "TRANSLATION_ENABLED", True)
    for name in ("_mymemory", "_lingva"):
        if hasattr(translate, name):
            monkeypatch.setattr(translate, name, _forbid)
    return lid, path, translations


def test_share_page_failure_shows_vietnamese_with_label(tmp_path, monkeypatch):
    lid, path, translations = _share_listing(tmp_path, monkeypatch)
    monkeypatch.setattr(translate, "_anthropic", lambda *a, **k: None)
    text = translate.translate_listing(lid, "en", path=path)
    source = translations.public_source_text(db_listing(lid, path))
    assert text.startswith(source)
    assert translations.FALLBACK_LABEL in text
    assert translations.get_translation(lid, "en", path=path) is None


def test_saved_free_translation_is_not_shown_when_claude_fails(tmp_path, monkeypatch):
    lid, path, translations = _share_listing(tmp_path, monkeypatch)
    source = translations.public_source_text(db_listing(lid, path))
    translations.save_translation(lid, "en", source, "Wrong free text",
                                  path=path, provider="mymemory")
    monkeypatch.setattr(translate, "_anthropic", lambda *a, **k: None)
    text = translate.translate_listing(lid, "en", path=path)
    assert "Wrong free text" not in text
    assert text.startswith(source)


def test_saved_free_translation_upgrades_to_claude(tmp_path, monkeypatch):
    lid, path, translations = _share_listing(tmp_path, monkeypatch)
    source = translations.public_source_text(db_listing(lid, path))
    translations.save_translation(lid, "en", source, "Wrong free text",
                                  path=path, provider="mymemory")
    monkeypatch.setattr(translate, "_anthropic", lambda *a, **k: "Bright flat")
    assert translate.translate_listing(lid, "en", path=path) == "Bright flat"


def test_saved_claude_translation_survives_a_failure(tmp_path, monkeypatch):
    lid, path, translations = _share_listing(tmp_path, monkeypatch)
    source = translations.public_source_text(db_listing(lid, path))
    translations.save_translation(lid, "en", source, "Good text",
                                  path=path, provider="ai")
    monkeypatch.setattr(translate, "_anthropic", lambda *a, **k: None)
    assert translate.translate_listing(lid, "en", path=path) == "Good text"


def db_listing(lid, path):
    import db
    return db.get_listing(lid, path=path)
