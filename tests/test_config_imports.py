"""Leaf-config regressions: imports must not depend on import order."""
import pathlib
import subprocess
import sys

from core import config
from db.listing_rules import REQUIRED_LISTING_FIELDS


def test_critical_fields_match_listing_requirements():
    assert config.CRITICAL_FIELDS == REQUIRED_LISTING_FIELDS


def test_config_and_db_import_in_fresh_processes():
    root = pathlib.Path(__file__).resolve().parents[1]
    for module in ("db", "core.config"):
        result = subprocess.run([sys.executable, "-c", f"import {module}"], cwd=root,
                                capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
