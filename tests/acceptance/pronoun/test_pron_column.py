"""PRONOUN acceptance, structure: only db/brokers.py reads the broker pronoun
column (spec section 4; owner 23/10: one shared function, utils.get_pronoun
merged into the domain function in db/brokers).

At 2d7f582 ten places read it elsewhere: bot.py 215, 267, 296, 458, 501, 526,
utils.py 298, db/viewings.py 238 and 255 (SQL), webapp/api_clients_deals.py
874. The self-checks below are not xfail: they prove the scanner can find
each kind of read, so an empty result means no read, not a blind scanner.
"""
import pytest

from pron_scan import column_reads, column_reads_in_source

PLANTED = '''
def a(b):
    return b.get("pronoun") or "anh"
def c(row):
    return row["pronoun"]
def d(conn):
    return conn.execute("SELECT b.pronoun FROM tg_brokers b").fetchone()
def ok(uid):
    update_broker(uid, pronoun="chị")
    return {"pronoun": "chị"}
'''


def test_scanner_finds_each_kind_of_read():
    hits = column_reads_in_source("x.py", PLANTED)
    kinds = sorted((h[2], h[3]) for h in hits)
    assert kinds == [("a", '.get("pronoun")'), ("c", '["pronoun"]'),
                     ("d", "SQL selects pronoun")], kinds


def test_scanner_sees_the_real_tree():
    import pron_scan
    files = pron_scan.product_py_files()
    assert len(files) > 50 and "bot.py" in files and "db/brokers.py" in files, len(files)


def test_only_db_brokers_reads_the_pronoun_column():
    hits = column_reads()
    assert hits == [], hits
