"""Shared domain builder for saved listing posts."""

import unicodedata

# Icons emitted by post_template.build_post.  Keep this in the domain
# extractor so edited template lines cannot become description text.
TEMPLATE_LINE_ICONS = frozenset((
    "\U0001f3e0", "\U0001f4b0", "\U0001f4cd", "\U0001f6cf",
    "\U0001f6c1", "\U0001f4d0", "\U0001f305", "\u2728",
    "\u2b50", "\U0001f4a1", "\U0001f4cb", "\U0001f4de",
    "\U0001f4ac",
))

def _post_line_key(line):
    return unicodedata.normalize("NFC", line).rstrip()


def extract_free_text(post_text, builds):
    """Return broker-authored paragraphs after removing rebuilt template lines."""
    if not isinstance(post_text, str):
        return ""
    template_lines = {
        _post_line_key(line)
        for build in (builds or ()) if isinstance(build, str)
        for line in build.splitlines() if line.strip()
    }
    kept = []
    for line in post_text.splitlines():
        normalized = unicodedata.normalize("NFC", line).lstrip()
        if normalized and normalized[0] in TEMPLATE_LINE_ICONS:
            continue
        if line.strip() and _post_line_key(line) in template_lines:
            continue
        kept.append(line.rstrip() if line.strip() else "")
    while kept and not kept[0]:
        kept.pop(0)
    while kept and not kept[-1]:
        kept.pop()
    out, previous_blank = [], False
    for line in kept:
        blank = not line.strip()
        if blank and previous_blank:
            continue
        out.append(line)
        previous_blank = blank
    return "\n".join(out)


def build_post_for_listing(listing, lang, settings=None, *, use_translation=True):
    """Build a post through the one translation-aware domain path."""
    import db
    from listings.post_template import build_post

    if settings is None and listing.get("broker_id") is not None:
        settings = db.get_post_settings(listing.get("broker_id"))

    def translator(text, target_lang, source_lang="vi"):
        if not use_translation:
            return None
        from db import translations
        stored = translations.get_translation_readonly(listing.get("id"), target_lang)
        if (stored and not stored.get("stale")
                and text == translations.public_source_text(listing)):
            return stored["text"]
        from ai import translate
        return translate.translate(text, target_lang, source_lang=source_lang)

    from db.descsrc import public_description
    public_fields = dict(listing.get("parsed") or {})
    public_fields["description"] = public_description(listing)
    return build_post(public_fields, lang, settings,
                      translator if use_translation else None)
