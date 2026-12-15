"""Public landing page GET /gioi-thieu (Khanh approved the v3 mock 29/11).

Why /gioi-thieu and not /: GET "/" is already taken by the legacy redirect for old bot links (server.py `_legacy_v1_redirect`),
and `/` must keep working for them. A separate Vietnamese slug cannot collide with /v2, /v3, /s/<token>, /kho or /api.
Server-side only fills the bot links, the language and the <head> meta; the page itself is landing_template.html,
styled by static/landing/landing.css (colours only through static/v3/tokens.css, self-hosted fonts, no external host).
"""
import os
import re
from html import escape

_HERE = os.path.dirname(os.path.abspath(__file__))
_STATIC = os.path.join(_HERE, "static")
_LINK_RE = r'<a [^>]*href="\{\{%s\}\}"[^>]*>.*?</a>'

# BRAND 06/12: cung bo favicon voi /m/ va /kho (webapp/share.py FAVICON_LINKS)
_FAVICON = ('<link rel="icon" type="image/svg+xml" href="/static/brand/favicon.svg">'
            '<link rel="icon" href="/static/brand/favicon.ico" sizes="48x48">'
            '<link rel="apple-touch-icon" href="/static/brand/apple-touch-icon.png">')

_META = {
    "vi": ("TrueNest · Kết nối môi giới và người thuê",
           "Kết nối môi giới và người thuê. Tối ưu hóa hành trình tìm và cho thuê bất động sản."),
    "en": ("TrueNest · Connecting agents and renters",
           "Connecting agents and renters. Making renting and letting simpler."),
}


def _versioned(url):
    try:
        stamp = int(os.stat(os.path.join(_STATIC, url[len("/static/"):])).st_mtime)
    except OSError:
        stamp = 0
    return "%s?v=%d" % (url, stamp)


def _lang(q_lang, accept_language):
    if q_lang in ("vi", "en"):
        return q_lang
    return "en" if (accept_language or "").lower().startswith("en") else "vi"


def _bot_link(username):
    name = (username or "").strip().lstrip("@")
    return "https://t.me/" + name if name else ""


def page(q_lang=None, accept_language=None):
    """(html, 200). A bot button whose username is not configured is left out instead of pointing nowhere."""
    from core import config
    lang = _lang(q_lang, accept_language)
    with open(os.path.join(_HERE, "landing_template.html"), "r", encoding="utf-8") as f:
        body = f.read()
    for key, url in (("DAISY", _bot_link(getattr(config, "BOT_USERNAME", ""))),
                     ("EMBER", _bot_link(os.environ.get("RENTER_BOT_USERNAME", "")))):
        if url:
            body = body.replace("{{%s}}" % key, url)
        else:
            body = re.sub(_LINK_RE % key, "", body, flags=re.S)
    # KHOOFF 14/12 (Khanh): the «Xem kho tin» button follows the same switch as /kho; off = no button, no link.
    from db import settings
    if settings.get("RENTER_STOCK_ENABLED"):
        body = body.replace("{{KHO}}", "/kho")
    else:
        body = re.sub(_LINK_RE % "KHO", "", body, flags=re.S)
    title, desc = _META[lang]
    base = (getattr(config, "WEBAPP_URL", "") or "").rstrip("/")
    img = base + ("/static/landing/og-en.jpg" if lang == "en" else "/static/landing/og.jpg")  # BRAND 06/12: anh og tieng Anh rieng
    head = (
        '<!doctype html><html lang="%s" data-palette="cl" data-lang="%s"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<title>%s</title><meta name="description" content="%s">'
        '<meta property="og:type" content="website"><meta property="og:title" content="%s">'
        '<meta property="og:description" content="%s"><meta property="og:image" content="%s">'
        '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
        '<meta property="og:locale" content="%s">'
        '<meta name="twitter:card" content="summary_large_image">' + _FAVICON +
        '<link rel="stylesheet" href="%s"><link rel="stylesheet" href="%s">'
        '<script src="%s"></script><script src="%s" defer></script></head>'
    ) % (lang, lang, escape(title), escape(desc, quote=True), escape(title, quote=True), escape(desc, quote=True),
         escape(img, quote=True), "vi_VN" if lang == "vi" else "en_US",
         _versioned("/static/v3/tokens.css"), _versioned("/static/landing/landing.css"), _versioned("/static/landing/landing.js"), _versioned("/static/landing/demo.js"))
    return head + "<body>" + body + "</body></html>", 200
