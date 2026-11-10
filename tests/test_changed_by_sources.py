"""tg_events.changed_by is a source label; unknown labels are refused (AUD1)."""
import ast
import re
from pathlib import Path

import pytest

import test_flows  # noqa: F401  (sets BOT_DB_PATH before config import)
from db import listings

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {"tests", ".git", "scripts", ".coord", "__pycache__"}


def _product_files():
    for p in ROOT.rglob("*.py"):
        rel = p.relative_to(ROOT).parts
        if rel[0] in SKIP_DIRS or any(part.startswith("TrueNest") for part in rel):
            continue
        yield p


def test_unknown_changed_by_is_refused():
    with pytest.raises(ValueError):
        listings._check_changed_by("someone_else")
    with pytest.raises(ValueError):
        listings.set_listing_status("no-such-id", "submitted", changed_by="bogus")
    with pytest.raises(ValueError):
        listings.update_listing_field("no-such-id", "description", "x", changed_by="bogus")
    with pytest.raises(ValueError):
        listings.create_listing(1, raw_text="x", changed_by="bogus")
    with pytest.raises(ValueError):
        listings._log_field_edit(None, "id", "f", 1, 2, "bogus", 0.0)


def test_every_literal_changed_by_in_product_code_is_known():
    seen = set()
    for p in _product_files():
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "changed_by" \
                    and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                seen.add(node.value.value)
    assert seen, "fixture: the scan found no changed_by literal"
    assert seen <= listings.CHANGE_SOURCES, seen - listings.CHANGE_SOURCES


def test_every_literal_source_reaching_the_rules_is_known():
    """listing_rules / write_core pass source= on as changed_by."""
    seen = set()
    for p in _product_files():
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "source" \
                    and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                seen.add(node.value.value)
    unknown = seen - listings.CHANGE_SOURCES
    # "web"/"bot"/... are all listed; anything else must be a different feature's label
    assert not unknown, unknown
