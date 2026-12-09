"""LEGAL13 (Khanh 09/12): the head line of the privacy policy reads its date and version from db/consent.py."""
from account import legal_docs
from db.consent import PRIVACY_VERSION


def test_head_line_is_filled_from_the_code_version():
    y, m, d = PRIVACY_VERSION.split("-")
    for lang, label in (("vi", "Cập nhật"), ("en", "Updated")):
        raw = (legal_docs.ROOT / f"privacy.{lang}.md").read_text(encoding="utf-8")
        head = raw.splitlines()[2]
        assert "{{effective_date}}" in head and "{{version}}" in head and "[" not in head
        filled = legal_docs._fill_version(head, PRIVACY_VERSION)
        assert filled.startswith(f"{label}: {d}/{m}/{y}") and filled.endswith(PRIVACY_VERSION)
    assert legal_docs._fill_version("không có ô", "2026-12-10") == "không có ô"


def test_doc_returns_the_head_line_for_both_documents_and_languages():
    from db.consent import TOS_VERSION
    for kind, ver in (("tos", TOS_VERSION), ("privacy", PRIVACY_VERSION)):
        y, m, d = ver.split("-")
        assert legal_docs.doc(kind, "vi")["head"] == f"Cập nhật: {d}/{m}/{y} · Phiên bản: {ver}"
        assert legal_docs.doc(kind, "en")["head"] == f"Updated: {d}/{m}/{y} · Version: {ver}"
