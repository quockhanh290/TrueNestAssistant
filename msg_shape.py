"""Privacy-safe structural descriptions of incoming Telegram messages."""


def _kind(msg):
    if getattr(msg, "text", None) is not None:
        return "text"
    if getattr(msg, "photo", None):
        return "photo"
    for name in ("document", "video", "contact", "location"):
        if getattr(msg, name, None) is not None:
            return name
    return "other"


def _forward_origin(msg):
    origin = getattr(msg, "forward_origin", None)
    if origin is not None:
        origin_type = getattr(origin, "type", None)
        return str(getattr(origin_type, "value", origin_type))
    legacy_fields = (
        "forward_from",
        "forward_from_chat",
        "forward_sender_name",
        "forward_date",
    )
    if any(getattr(msg, name, None) is not None for name in legacy_fields):
        return "legacy"
    return "none"


def describe(msg) -> str:
    """Return message field presence and sizes without logging message content."""
    entities = getattr(msg, "entities", None) or []
    caption_entities = getattr(msg, "caption_entities", None) or []
    photo = getattr(msg, "photo", None) or []
    media_group_id = getattr(msg, "media_group_id", None)
    return " ".join((
        f"kind={_kind(msg)}",
        f"media_group_id={media_group_id if media_group_id is not None else 'none'}",
        f"forward_origin={_forward_origin(msg)}",
        f"auto_forward={int(bool(getattr(msg, 'is_automatic_forward', False)))}",
        f"reply={int(getattr(msg, 'reply_to_message', None) is not None)}",
        f"text_length={len(getattr(msg, 'text', None) or '')}",
        f"caption_length={len(getattr(msg, 'caption', None) or '')}",
        f"entities={len(entities) + len(caption_entities)}",
        f"photo_sizes={len(photo)}",
        f"via_bot={int(getattr(msg, 'via_bot', None) is not None)}",
    ))
