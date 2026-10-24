"""Shared domain builder for saved listing posts."""


def build_post_for_listing(listing, lang, settings=None, *, use_translation=True):
    """Build a post through the one translation-aware domain path."""
    import db
    from post_template import build_post

    if settings is None and listing.get("broker_id") is not None:
        settings = db.get_post_settings(listing.get("broker_id"))

    def translator(text, target_lang):
        if not use_translation:
            return None
        from db import translations
        stored = translations.get_translation_readonly(listing.get("id"), target_lang)
        if (stored and not stored.get("stale")
                and text == translations.public_source_text(listing)):
            return stored["text"]
        import translate
        return translate.translate(text, target_lang)

    return build_post(listing.get("parsed") or {}, lang, settings,
                      translator if use_translation else None)
