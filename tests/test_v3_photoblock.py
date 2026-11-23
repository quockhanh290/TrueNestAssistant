"""UI v3 F1: khoi 'Anh' trung tinh luc mo, chi bao loi sau khi nguoi dung thu dang / roi khoi ma chua co anh (Khanh, iPhone that, 23/11/2026).

Loi that: container dung nham class `v3-ph` (da la class to mau cua chu in dam) nen ca khoi nhuom nau; dong do 'Can co it nhat 1 anh' hien ngay.
Chay: python -m pytest tests/test_v3_photoblock.py -q
"""
import _layout  # noqa: F401
import re
from pathlib import Path

import pytest

import test_v3_n1 as n1
import test_v3_n4b as b

V3 = n1.V3
CSS = (V3 / "v3.css").read_text(encoding="utf-8")
JS = (V3 / "pages-forms-listing.js").read_text(encoding="utf-8")


def rules(sel_re):
    return [m for m in re.findall(r"([^{}]+)\{([^{}]*)\}", CSS) if re.search(sel_re, m[0])]


def test_css_default_photo_block_is_neutral():
    base = [m for m in rules(r"(^|,|\s)\.v3-phb(\s*$|,)") if "is-error" not in m[0]]
    assert base, "can rule .v3-phb mac dinh"
    for sel, body in base + rules(r"\.v3-ph__add(\s*$|,)") + rules(r"\.v3-ph__note"):
        assert not re.search(r"bad|urgent|destructive|accent-soft", body), sel + ": mac dinh khong dung mau loi/to nen"


def test_error_style_only_under_is_error():
    errs = [m for m in rules(r"\.v3-phb") if re.search(r"bad", m[1])]
    assert errs and all("is-error" in m[0] for m in errs)


def test_container_no_longer_uses_tint_class():
    assert 'class="v3-ph"' not in JS and "'<div class=\"v3-ph\"" not in JS
    assert not re.search(r'class="v3-ph[\s"]', JS)


@b.needs_node
def test_f1_open_has_no_error_state_or_line(tmp_path):
    h = b.sc(tmp_path, "v3", "f1_open")["html"]
    assert "v3-phb" in h and "is-error" not in h and "data-photo-error" not in h
    assert "Cần có ít nhất 1 ảnh" not in h
    assert "Ảnh đầu là ảnh bìa. Tối đa 20 ảnh." in h


def test_error_state_is_driven_by_validate_and_focusout():
    """Nut dang bi khoa khi chua anh nen harness khong bam duoc; khoa o ma nguon: validate va roi o khac moi bat loi."""
    assert re.search(r"validate: function \(\) \{.{0,80}picker\.flag\(\)", JS)
    assert "'focusout'" in JS and "picker.flag()" in JS
    assert "flagged && !n" in JS, "loi chi ve khi co co flag VA chua co anh"
    assert "var flagged = false" in JS or "flagged = false" in JS


@b.needs_node
def test_f1_error_clears_once_photo_added(tmp_path):
    r = b.run(tmp_path, "v3", "/listings/new", replies=b.R1, steps=[b.PHOTO])
    h = b.last(r)
    assert "is-error" not in h and "Cần có ít nhất 1 ảnh" not in h
    assert r["afters"][-1]["buttons"]["main"]["disabled"] is False


@b.needs_node
def test_f1_main_still_disabled_without_photo(tmp_path):
    assert b.sc(tmp_path, "v3", "f1_open")["buttons0"]["main"]["disabled"] is True
