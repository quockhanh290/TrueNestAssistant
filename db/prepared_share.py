"""Pending/confirmation lifecycle for Telegram PreparedInlineMessage sends."""
from . import clients, send_rules, share


def prepare_send(broker_id, listing_ids, client_id=None, *, lang=None,
                 existing_token=None, pronoun="chi", path=None,
                 template="greet", text=None):
    """Compose with shared rules, then keep the resulting page uncounted."""
    result = send_rules.prepare_send(
        broker_id, listing_ids, client_id, lang=lang,
        existing_token=existing_token, pronoun=pronoun, path=path,
        template=template, text=text)
    if not result.get("ok") or not result.get("token"):
        return result
    token = result["token"]
    page = share.get_share_page(token, path=path, bump_view=False)
    if not page or page.get("prepared_at") is not None:
        return result
    if existing_token and token == existing_token:
        pending = share.create_share_page(
            broker_id, result.get("listing_ids") or listing_ids,
            title=page.get("title") or result.get("title") or "",
            client_id=client_id, path=path, lang=result.get("lang") or lang,
            prepared=True, origin="tg_send")
        result = dict(result, token=pending,
                      message=str(result.get("message") or "").replace(token, pending))
    else:
        share.mark_share_page_prepared(token, broker_id, path=path, origin="tg_send")
    return result


def confirm_send(broker_id, token, *, path=None):
    """Count an owned Telegram prepared share once after callback success."""
    confirmed = share.confirm_prepared_share_page(token, broker_id, path=path)
    if not confirmed.get("ok"):
        return confirmed
    if confirmed.get("changed") and confirmed.get("client_id"):
        send_rules.record_sent_to_client(
            broker_id, confirmed["client_id"], confirmed.get("listing_ids") or [],
            source="web", lang=confirmed.get("lang"))
    client = (clients.get_client(confirmed.get("client_id"), broker_id=broker_id,
                                 path=path) if confirmed.get("client_id") else None)
    return {"ok": True, "changed": bool(confirmed.get("changed")),
            "client_name": (client or {}).get("name") or None}
