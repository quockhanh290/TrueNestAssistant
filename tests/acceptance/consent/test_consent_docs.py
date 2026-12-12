"""CONSENTGATE group 2: the legal texts inside the app (spec section 3).

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

account.legal_docs.doc(kind, lang) -> {"kind", "version", "title", "sections": [{"h", "blocks": [...]}]}.
Red today: account.legal_docs, docs/legal/current/VERSIONS.json and articles(lang=...) do not exist.
"""
import hashlib
import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from consent_harness import LEGAL, consent, dump, legal_hash, need_fn, prod, rw  # noqa: E402

BLOCK_KINDS = {"p", "h3", "ul", "ol", "table", "fee"}
# sha256 of json.dumps(db.broker_terms.articles(), ensure_ascii=False, sort_keys=True) on 04/12/2026 with the default
# settings (25% since FEEDEFAULT25 12/12, was 30%; 30 days, 7 days): the Vietnamese fee articles must stay the same character for character.
ARTICLES_VI_SHA = "73db3eba16dabd05a3b6beb803dd7ff0d55a0ba78ce9c71d969a362b0afcfddb"   # TERMS1212 12/12: Khanh duyet nguyen van muc 7 (3.1 «đúng các con số dùng tính phí»); before: 81abfd99; FEEDEFAULT25 12/12: mac dinh 25% (Khanh duyet), chi 2.1 doi 30% -> 25%, chu giu nguyen; before: 86451bc1; Khanh duyet 10/12, doi tu 63c37523 (8.10 tro theo ten muc); before: 89e92cc7; re-pinned 09/12 LEGAL13 (1.1 + 8.10 wording); before: 8697fa6a; re-pinned 09/12 (TERMS8: Điều 8 + edits to 1.1, 1.2, 2.3, and the Premium sentence of 2.4 - TERMS8 lượt 3)


def docs():
    return prod("account.legal_docs")


def doc(kind, lang):
    return need_fn(docs(), "doc")(kind, lang)


def _walk_blocks(d):
    for sec in d["sections"]:
        for block in sec["blocks"]:
            yield block


@pytest.mark.parametrize("kind,n", [("tos", 15), ("privacy", 12)])
@pytest.mark.parametrize("lang", ["vi", "en"])
def test_every_section_of_the_file_is_in_the_document(rw, kind, n, lang):
    d = doc(kind, lang)
    assert d["kind"] == kind
    assert len(d["sections"]) == n
    assert all(sec["h"] for sec in d["sections"])
    for block in _walk_blocks(d):
        assert isinstance(block, dict) and len(block) == 1 and set(block) <= BLOCK_KINDS, block


def test_document_versions_and_titles(rw):
    mod = consent()
    assert doc("tos", "vi")["version"] == mod.TOS_VERSION
    assert doc("privacy", "en")["version"] == mod.PRIVACY_VERSION
    assert doc("tos", "vi")["title"] == "Điều khoản sử dụng TrueNest"
    assert doc("privacy", "en")["title"] == "TrueNest Privacy Policy"


def test_fee_articles_replace_the_placeholder(rw):
    vi, en = dump(doc("tos", "vi")), dump(doc("tos", "en"))
    assert "{{fee_articles}}" not in vi and "{{fee_articles}}" not in en
    assert any("fee" in b for b in _walk_blocks(doc("tos", "vi")))
    assert ("«Khách TrueNest» là khách giao dịch với anh/chị thông qua hệ thống TrueNest, tức khách do TrueNest giới thiệu. "
            "Khách anh/chị tự đưa vào hệ thống không phải khách TrueNest.")  # FEETEXT 06/12 in vi
    assert "TrueNest client" in en


def test_no_html_is_returned(rw):
    for kind in ("tos", "privacy"):
        text = dump(doc(kind, "vi"))
        assert "<p" not in text and "<b>" not in text and "<li" not in text


def test_an_unknown_language_falls_back_to_vietnamese(rw):
    assert doc("tos", "fr") == doc("tos", "vi")
    assert doc("privacy", "xx") == doc("privacy", "vi")


def test_open_markers_lists_the_unfilled_boxes(rw):
    """The boxes waiting for Khanh / the lawyer are kept as text and listed (switching the flag on needs none)."""
    found = dump(need_fn(docs(), "open_markers")())
    assert "CHỜ LUẬT SƯ" in found and "NEEDS LAWYER" in found


def test_versions_json_matches_every_file_and_the_code():
    """Changing the text without stamping a new version turns this red. Hash over UTF-8 with CRLF -> LF."""
    path = LEGAL / "VERSIONS.json"
    assert path.exists(), "docs/legal/current/VERSIONS.json is missing"
    data = json.loads(path.read_text(encoding="utf-8"))
    mod = consent()
    assert data["tos"]["version"] == mod.TOS_VERSION
    assert data["privacy"]["version"] == mod.PRIVACY_VERSION
    for kind in ("tos", "privacy"):
        for lang in ("vi", "en"):
            text = (LEGAL / f"{kind}.{lang}.md").read_text(encoding="utf-8")
            assert data[kind]["sha256"][lang] == legal_hash(text), f"{kind}.{lang}.md changed without a new version"


def test_fee_articles_vi_unchanged_and_en_available(rw):
    bt = prod("db.broker_terms")
    vi = bt.articles()
    assert hashlib.sha256(dump(vi).encode("utf-8")).hexdigest() == ARTICLES_VI_SHA
    assert vi[0]["clauses"][0]["text"] == ("«Khách TrueNest» là khách giao dịch với anh/chị thông qua hệ thống TrueNest, tức khách do TrueNest giới thiệu. "
            "Khách anh/chị tự đưa vào hệ thống không phải khách TrueNest. Khách tạo yêu cầu trong bot của TrueNest, kể cả qua trang giới thiệu căn của anh/chị, trở thành khách của TrueNest; phí chỉ phát sinh theo điều 8.7.")  # FEETEXT 06/12 + TERMS8 09/12
    assert bt.articles(lang="vi") == vi
    en = bt.articles(lang="en")
    assert len(en) == len(vi) == 8
    text = dump(en)
    assert '"TrueNest client"' in text or "TrueNest client" in text
    assert "25%" in text, "the en numbers come from settings too"
    assert "Khách" not in text
