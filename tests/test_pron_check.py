from pathlib import Path

from scripts.dev import pron_check


def test_product_python_sources_have_no_pronoun_rows():
    rows = [row for row in pron_check.scan_tree(Path(__file__).parents[1]) if row[0].endswith(".py")]
    assert rows == [], rows[:20]
