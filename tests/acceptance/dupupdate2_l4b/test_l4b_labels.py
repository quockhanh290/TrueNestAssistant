"""DUPUPDATE2-L4b acceptance, bot layer: value labels in the change list (Opus, written before the code, 19/11/2026).

Owner decision (Khanh 19/11, L4b), data and harness: see test_l4b_server.py (same REAL Nhà Tốt pairs, own
temporary SQLite per test). Never import this file outside pytest.
"""
import asyncio  # noqa: F401
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from test_l4b_server import (ADS, BROKER, PAIR_D, app, pv_of, question, sec, seed,  # noqa: E402,F401
                             world)

# ================================================================= 3. value labels in the bot preview
def test_3_bot_preview_prints_value_labels_not_codes(app):
    from intake import review_queue
    old_id, _new, token = question(app, PAIR_D)
    pv = pv_of(token, old_id)
    assert any(f["value"] == "state_price" for f in pv["fill"]), pv["fill"]
    lines = review_queue.preview_lines(pv)
    text = "\n".join(lines)
    assert "state_price" not in text, lines
    assert "Giá nhà nước" in text, lines


def test_3b_value_table_is_the_web_table():
    """db/listing_rules.py value labels = the VALUE table the mini app screen draws with."""
    from db import listing_rules
    js = (ROOT / "webapp" / "static" / "v2" / "pages-canxem.js").read_text(encoding="utf-8")
    block = re.search(r"var VALUE = \{(.*?)\n  \};", js, re.S).group(1)
    web = {}
    for field, body in re.findall(r"(\w+): \{([^}]*)\}", block):
        web[field] = dict(re.findall(r"(\w+): '([^']*)'", body))
    for field, table in web.items():
        for code, label in table.items():
            assert listing_rules.listing_value_label(field, code) == label, (field, code, label)
