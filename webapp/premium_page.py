"""PAYSAFE (04/12/2026): the always-open public Premium payment page GET /premium and POST /premium/paid.

Not tied to the payment safe mode switch: the page keeps the price and the receiving account whatever the switch says.
Every sentence of the page lives in TEXTS (spec _spec_paysafe.md section 5); numbers and accounts come from settings.
POST /premium/paid creates the same premium_requests row and the same outbox notification as the mini app path,
so the admin still approves with /approve. The answer never tells whether a code exists.
"""
import json
import os
import re
import time
from html import escape

import db
from db import broker_terms, settings
from db.deal_source import fee_charging_now
from db.rate_limit import PersistentWindow


TEXTS = {
  "vi": {
    "title": "Gói Premium TrueNest",
    "lead": "Thêm công cụ để môi giới ghép khách và đăng tin nhanh hơn.",
    "per_month": "/ tháng",
    "benefits_head": "Gói Premium có",
    "how_head": "Cách thanh toán",
    "steps": ["Chuyển khoản {price} tới tài khoản bên dưới.",
              "Nội dung chuyển khoản: mã tài khoản TrueNest (xem trong bot TrueNest, mục Gói).",
              "Chuyển xong, nhập mã tài khoản rồi bấm «Tôi đã chuyển khoản». TrueNest đối chiếu, kích hoạt gói và bot sẽ báo lại."],
    "bank_head": "Tài khoản nhận",
    "no_bank": "Thông tin chuyển khoản đang được cập nhật.",
    "code_label": "Mã tài khoản",
    "code_placeholder": "Ví dụ: 123456789",
    "submit": "Tôi đã chuyển khoản",
    "ok": "Đã ghi nhận. TrueNest sẽ kích hoạt gói sau khi đối chiếu chuyển khoản.",
    "bad_code": "Mã tài khoản chỉ gồm chữ số.",
    "rate_limited": "Thử lại sau ít phút nhé.",
    "network": "Chưa gửi được, thử lại nhé.",
    "back": "Về trang giới thiệu TrueNest",
  },
  "en": {
    "title": "TrueNest Premium",
    "lead": "More tools for agents to match clients and post listings faster.",
    "per_month": "/ month",
    "benefits_head": "Premium includes",
    "benefits": ["Everything in the Free plan",
                 "Priority over Free for renters from TrueNest",
                 "Instant alerts when a new home matches a client",
                 "Search in plain language",
                 "Compose client messages in Chinese, Korean and Russian too",
                 "Unlimited cross-agent requests",
                 "Message templates: ready-made and your own",
                 "Statistics Dashboard: revenue, commission, monthly trends",
                 "A personal agent page under the agent's name",
                 "Up to {n} new listings per hour"],
    "note": "Premium does not waive the referral fee; the fee in this article applies to Premium too.",
    "how_head": "How to pay",
    "steps": ["Transfer {price} to the account below.",
              "Transfer note: your TrueNest account code (shown in the TrueNest bot, Plan section).",
              "After transferring, enter your account code and tap “I have transferred”. TrueNest checks the transfer, activates the plan and the bot lets you know."],
    "bank_head": "Receiving account",
    "no_bank": "Transfer details are being updated.",
    "code_label": "Account code",
    "code_placeholder": "e.g. 123456789",
    "submit": "I have transferred",
    "ok": "Received. TrueNest will activate your plan once the transfer is checked.",
    "bad_code": "The account code is digits only.",
    "rate_limited": "Please try again in a few minutes.",
    "network": "Could not send, please try again.",
    "back": "About TrueNest",
  },
}

# Same rule as the vi note (broker_terms.plan_note_vi): the fee sentence shows only while a fee is being charged.
_NOTE_FEE_EN = " The TrueNest client fee ({rate} of commission) applies on every plan."

_STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_rate = PersistentWindow("premiumweb", 5, 60)     # per IP, survives a restart
_CODE_RE = re.compile(r"[0-9]{5,15}")


def reset():
    """Clear the per-IP counter (tests)."""
    _rate.clear()


def _lang(q_lang, accept_language):
    if q_lang in TEXTS:
        return q_lang
    return "en" if (accept_language or "").strip().lower().startswith("en") else "vi"


def _asset(url):
    try:
        stamp = int(os.stat(os.path.join(_STATIC, url[len("/static/"):])).st_mtime)
    except OSError:
        stamp = 0
    return f"{url}?v={stamp}"


def _money(value):
    """149000 -> '149.000 ₫' (dot thousands in both languages)."""
    return f"{int(value or 0):,}".replace(",", ".") + " ₫"


def _og(t):
    """OGAUDIT 11/12: preview of /premium = the page title and lead (approved texts) + the landing image."""
    try:
        try:
            import share      # the server's copy (webapp/ on sys.path, as server.py imports it)
        except ImportError:
            from webapp import share
        return share._og_meta({"site_name": "TrueNest", "title": t["title"], "description": t["lead"],
                               "image": share.LANDING_OG_IMAGE})
    except Exception:
        return ""


def page(q_lang=None, accept_language=None):
    """GET /premium: open whatever the payment safe mode switch says."""
    lang = _lang(q_lang, accept_language)
    t = TEXTS[lang]
    price = _money(settings.get("PREMIUM_PRICE_VND"))
    if lang == "vi":
        premium = next(c for c in db.brokers.plan_cards() if c["tier"] == "premium")
        benefits, note = premium["benefits_vi"], broker_terms.plan_note_vi()
    else:
        per_hour = settings.get("LISTING_RATE_PREMIUM_PER_HOUR")    # {n}: same admin setting as the vi card
        t = dict(t, benefits=[b.format(n=per_hour) for b in t["benefits"]])
        benefits, note = t["benefits"], t["note"]
        if fee_charging_now():
            fee_n = broker_terms.numbers()
            fee_note = _NOTE_FEE_EN.format(rate=fee_n["rate_text"])
            if fee_n["on_rent"]:                   # FEERENT 5 (A13): the basis words follow the admin switch
                fee_note = fee_note.replace("of commission", "of one month's rent")
            note += fee_note
    accounts = [str(v).strip() for v in (settings.get("PAYMENT_BANK"), settings.get("PAYMENT_MOMO"))
                if str(v or "").strip()]
    accounts_html = ("".join(f"<p>{escape(v)}</p>" for v in accounts) if accounts
                     else f'<p class="muted">{escape(t["no_bank"])}</p>')
    steps = "".join(f"<li>{escape(s.format(price=price))}</li>" for s in t["steps"])
    items = "".join(f"<li>{escape(b)}</li>" for b in benefits)
    texts_json = json.dumps(t, ensure_ascii=False).replace("</", "<\\/")
    html = f'''<!doctype html>
<html lang="{lang}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex"><title>{escape(t["title"])}</title>
{_og(t)}<link rel="stylesheet" href="{_asset('/static/premium/premium.css')}">
<script id="premium-texts" type="application/json">{texts_json}</script>
<script src="{_asset('/static/premium/premium.js')}" defer></script>
</head><body><main>
<header><h1>{escape(t["title"])}</h1><p class="lead">{escape(t["lead"])}</p></header>
<section class="card price"><strong>{escape(price)}</strong> <span>{escape(t["per_month"])}</span></section>
<section class="card"><h2>{escape(t["benefits_head"])}</h2><ul class="benefits">{items}</ul>
<p class="note">{escape(note)}</p></section>
<section class="card"><h2>{escape(t["how_head"])}</h2><ol class="steps">{steps}</ol></section>
<section class="card"><h2>{escape(t["bank_head"])}</h2><div class="accounts">{accounts_html}</div></section>
<form id="premium-paid" class="card" novalidate>
<label for="account-code">{escape(t["code_label"])}</label>
<input id="account-code" name="code" inputmode="numeric" pattern="[0-9]*" autocomplete="off" placeholder="{escape(t["code_placeholder"], quote=True)}">
<button type="submit">{escape(t["submit"])}</button>
<p id="premium-result" role="status" aria-live="polite"></p>
</form>
<a class="back" href="/gioi-thieu?lang={lang}">{escape(t["back"])}</a>
</main></body></html>'''
    return html, 200


def paid(body, client_ip):
    """POST /premium/paid {"code": "<digits>"}: same request + notification as the mini app; never says if the code exists."""
    allowed = _rate.hit(str(client_ip or "unknown"), time.monotonic())
    raw = body.get("code") if isinstance(body, dict) else None
    code = raw.strip() if isinstance(raw, str) else ""
    # SMALLFIX 05/12: the attempt limit is checked first, so a wrong-shape code also costs one attempt.
    if not allowed:
        return {"error": "rate_limited"}, 429
    if not _CODE_RE.fullmatch(code):
        return {"error": "bad_code"}, 400
    broker_id = int(code)
    broker = db.get_broker(broker_id)
    if broker and db.brokers.premium_request_refusal(broker_id, "premium") is None:
        rid = db.create_premium_request(broker_id, tier_requested="premium")
        db.queue_notification("premium_request", None, {
            "broker_id": broker_id, "request_id": rid, "tier": "premium",
            "broker_name": broker.get("display_name") or broker.get("username") or str(broker_id),
            "via": "web"})
    return {"ok": True}, 200
