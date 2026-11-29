"""MKT30 acceptance harness (02/11/2026). Spec: .coord/clientbot/spec-mkt30.md (rules M1-M15).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in
this folder; make the tests pass by changing product code only.

Two fake source databases are built in a temp folder with the REAL table definitions of the two scraped
stores (schema copied on 02/11/2026, no data copied; test_fake_schema_matches_the_real_schema_when_reachable
re-checks the column names against the real files when they can be opened). Every expected number in the test
file is a literal computed by hand. New product functions are reached through need(), so a missing one is an
AssertionError in that test only.
"""
import datetime as dt
import json
import pathlib
import sqlite3
import sys
from contextlib import closing
from zoneinfo import ZoneInfo

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "cb2a"))
sys.path.insert(0, str(_HERE.parent / "cb2b"))
from cb2a_harness import need, prod  # noqa: E402,F401
from cb2b_harness import RENTER_TG, World as _CB2bWorld  # noqa: E402,F401

VN = ZoneInfo("Asia/Ho_Chi_Minh")
TR = 1_000_000

# Fixed dates far from today: any code that counts the window back from "now" sees nothing.
FB_ASOF = "2026-06-15"      # newest day of the fake Facebook store
NT_ASOF = "2026-06-01"      # newest day of the fake Nhà Tốt store (different on purpose)

FB_PHONE = "0905111222"
NT_PHONE = "+84796646636"
FB_URL = "https://facebook.com/groups/g1/posts/"
NT_URL = "https://www.nhatot.com/thue-nha-dat-da-nang/"

# ---- table definitions copied from the real stores (schema only) -----------------------------
RID_DDL = """CREATE TABLE listings (
  id TEXT PRIMARY KEY, source TEXT NOT NULL, source_post_id TEXT NOT NULL, type TEXT, title TEXT,
  excerpt TEXT, price_vnd INTEGER, price_raw TEXT, bedrooms REAL, bathrooms REAL, area_m2 REAL,
  district TEXT, district_en TEXT, property_type TEXT, furnished TEXT, pets TEXT, phones TEXT,
  has_phone INTEGER, post_url TEXT, posted_at TEXT, first_seen_at TEXT, last_seen_at TEXT,
  image_count INTEGER, verified TEXT, notes TEXT, images TEXT, dup_of TEXT, dup_verified INTEGER DEFAULT 0,
  owner_name TEXT, full_text TEXT, qc_verdict TEXT, qc_reasons TEXT, title_en TEXT, street_raw TEXT,
  street_norm TEXT, dup_candidate TEXT, lat REAL, lng REAL, availability TEXT DEFAULT 'unknown',
  last_verified_at TEXT, district_std TEXT, district_source TEXT, area TEXT, amenities TEXT,
  prod_pass INTEGER DEFAULT 0, image_urls TEXT, neighborhood TEXT, nearby TEXT, prod_tier INTEGER DEFAULT 0,
  neighborhood_source TEXT, merged_phones TEXT, floor INTEGER, direction TEXT, negotiable INTEGER,
  beach_distance TEXT, contract_term TEXT, deposit TEXT, contact_internal TEXT, price_includes TEXT,
  owner_or_agent TEXT, match_signals TEXT DEFAULT NULL, variants TEXT, quality_flags TEXT,
  full_text_truncated_legacy INTEGER)"""
NT_DDL = [
    """CREATE TABLE source_payloads (
  source TEXT NOT NULL, external_id TEXT NOT NULL, payload_json TEXT NOT NULL,
  payload_sha256 TEXT NOT NULL, source_url TEXT, observed_at TEXT,
  PRIMARY KEY (source, external_id))""",
    """CREATE TABLE normalized_observations (
  source TEXT NOT NULL, external_id TEXT NOT NULL, normalized_json TEXT NOT NULL,
  text_norm TEXT, phone_norm TEXT, address_norm TEXT, district_norm TEXT,
  bedrooms REAL, bathrooms REAL, area_m2 REAL, price_vnd REAL,
  PRIMARY KEY (source, external_id))""",
    """CREATE TABLE dedup_clusters (
  source TEXT NOT NULL, cluster_id TEXT NOT NULL, external_id TEXT NOT NULL,
  cluster_status TEXT NOT NULL, PRIMARY KEY (source, external_id))""",
]
REAL_RID = "//wsl.localhost/Ubuntu-24.04/home/hatch/workspace/rental-leads/rental.db"
REAL_NT = "D:/RentInDanang/DanangRental/sale-leads/hidden_files/nhatot-evidence.db"


def day_before(asof, k):
    """Calendar date string k days before asof."""
    return (dt.date.fromisoformat(asof) - dt.timedelta(days=k)).isoformat()


def nt_ms(date_str, hour=12):
    """Epoch milliseconds (text) of a Vietnam wall-clock time."""
    d = dt.datetime.combine(dt.date.fromisoformat(date_str), dt.time(hour), VN)
    return str(int(d.timestamp() * 1000))


class Sources:
    """Two fake source databases plus the row builders. Rows are collected, then written by write()."""

    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.rid_path = str(self.folder / "rental.db")
        self.nt_path = str(self.folder / "nhatot-evidence.db")
        self.rid = []
        self.nt = []
        self._n = 0

    def _id(self):
        self._n += 1
        return self._n

    # -- Facebook (RID) row
    def fb(self, price, k=0, district="Hai Chau", bedrooms=2.0, ptype="apartment", dup_of=None,
           title=None, excerpt="cho thue can ho", asof=FB_ASOF, posted=None):
        n = self._id()
        self.rid.append(dict(
            id="fb%05d" % n, source="facebook", source_post_id="p%d" % n, type="rent", title=title,
            excerpt=excerpt, price_vnd=price, bedrooms=bedrooms, district=district, district_std=district,
            property_type=ptype, phones=json.dumps([FB_PHONE]), has_phone=1, post_url=FB_URL + str(n),
            posted_at=posted or "%s 10:30" % day_before(asof, k), dup_of=dup_of,
            images=json.dumps(["https://scontent.example/img%d.jpg" % n]), full_text="full text %d" % n,
            owner_name="Chu Nha %d" % n))
        return n

    # -- Nhà Tốt row (three tables)
    def nt_row(self, price, k=0, district="quan hai chau", bedrooms=2.0, ptype="apartment", status="active",
               title="Cho thue can ho", description="", subtype="Chung cư thương mại", cluster=None,
               cluster_status="singleton", asof=NT_ASOF, hour=12, ext=None):
        n = self._id()
        ext = ext or str(135000000 + n)
        observed = nt_ms(day_before(asof, k), hour)
        payload = dict(source="chotot", external_id=ext, title=title, description=description,
                       price_vnd=price, property_type=ptype, property_subtype=subtype, listing_status=status,
                       district=district, bedrooms=bedrooms, observed_at=observed,
                       contacts=[NT_PHONE], images=["https://cdn.chotot.com/%s.jpg" % ext],
                       source_url=NT_URL + ext + ".htm", seller={"account_id": 1, "account_name": "Chu Nha"})
        self.nt.append(dict(ext=ext, payload=payload, observed=observed, district=district, price=price,
                            bedrooms=bedrooms, cluster=cluster or ("nhatot:single%s" % ext),
                            cluster_status=cluster_status if cluster else "singleton"))
        return ext

    def write(self):
        with closing(sqlite3.connect(self.rid_path)) as c:
            c.execute(RID_DDL)
            for r in self.rid:
                cols = ",".join(r)
                c.execute("INSERT INTO listings (%s) VALUES (%s)" % (cols, ",".join("?" * len(r))),
                          list(r.values()))
            c.commit()
        with closing(sqlite3.connect(self.nt_path)) as c:
            for ddl in NT_DDL:
                c.execute(ddl)
            for r in self.nt:
                body = json.dumps(r["payload"], ensure_ascii=False)
                c.execute("INSERT INTO source_payloads VALUES (?,?,?,?,?,?)",
                          ("nhatot", r["ext"], body, "sha" + r["ext"], r["payload"]["source_url"], r["observed"]))
                c.execute("INSERT INTO normalized_observations VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                          ("nhatot", r["ext"], json.dumps({"external_id": r["ext"]}), "t", NT_PHONE, "addr",
                           r["district"], r["bedrooms"], 1.0, 60.0, r["price"]))
                c.execute("INSERT INTO dedup_clusters VALUES (?,?,?,?)",
                          ("nhatot", r["cluster"], r["ext"], r["cluster_status"]))
            c.commit()
        return self


# ---- hand-computed base data ------------------------------------------------------------------
# Facebook, Hải Châu, 2 bedrooms, apartment: sorted 6 7 8 9.2 10 11 12 13.2 14 16 (million VND)
#   n=10, median (10+11)/2 = 10.5, p25 position 2.25 -> 8+0.25*1.2 = 8.3, p75 position 6.75 -> 12+0.75*1.2 = 12.9
FB_BASE = [6 * TR, 7 * TR, 8 * TR, 9_200_000, 10 * TR, 11 * TR, 12 * TR, 13_200_000, 14 * TR, 16 * TR]
FB_BASE_NUMBERS = {"n": 10, "median": 10_500_000, "p25": 8_300_000, "p75": 12_900_000}
# Nhà Tốt, same cell: sorted 7 8 9 10.2 11 12 13 14.2 15 17: median 11.5, p25 9+0.25*1.2 = 9.3, p75 13+0.75*1.2 = 13.9
NT_BASE = [7 * TR, 8 * TR, 9 * TR, 10_200_000, 11 * TR, 12 * TR, 13 * TR, 14_200_000, 15 * TR, 17 * TR]
NT_BASE_NUMBERS = {"n": 10, "median": 11_500_000, "p25": 9_300_000, "p75": 13_900_000}
FIELDS_HC2 = {"areas": ["Hải Châu"], "bedrooms": 2}


def base_sources(folder, fb=True, nt=True):
    """10 valid Facebook rows (days 0..9 back, newest = FB_ASOF) and 10 valid Nhà Tốt rows, of which 3 are
    removed ads (deleted) and 7 active; newest Nhà Tốt row = NT_ASOF."""
    s = Sources(folder)
    if fb:
        for i, price in enumerate(FB_BASE):
            s.fb(price, k=i)
    if nt:
        for i, price in enumerate(NT_BASE):
            s.nt_row(price, k=i, status="deleted" if i in (2, 5, 8) else "active")
    return s


def build(src, out):
    """Write the sources and run the real builder; returns the basis dict."""
    src.write()
    return need("geo.market_cells", "build_cells")(src.rid_path, src.nt_path, str(out))


def answer(out, fields):
    return need("geo.market_cells", "market_for_request")(fields, path=str(out))


def rows(result):
    """The (facebook, nhatot) rows of a result that holds exactly one pair."""
    pairs = result["pairs"]
    assert len(pairs) == 1, "expected one pair, got %d" % len(pairs)
    got = {r["source"]: r for r in pairs[0]["rows"]}
    assert set(got) == {"facebook", "nhatot"}, "rows: %r" % [r.get("source") for r in pairs[0]["rows"]]
    return got["facebook"], got["nhatot"]


def pair_rows(pair):
    got = {r["source"]: r for r in pair["rows"]}
    assert set(got) == {"facebook", "nhatot"}
    return got["facebook"], got["nhatot"]


def shifted(numbers_dict, add):
    """Base numbers with every price moved by `add` VND (percentiles of shifted data shift the same)."""
    return {"n": numbers_dict["n"], "median": numbers_dict["median"] + add,
            "p25": numbers_dict["p25"] + add, "p75": numbers_dict["p75"] + add}


def numbers(row):
    return {k: row[k] for k in ("n", "median", "p25", "p75")}


# ---- world for the tests that go through the renter request API / the share page -------------
class World(_CB2bWorld):
    def request_with(self, fields):
        return self.queue_renter(fields)

    def listing_for_share(self, uid, price, district="Hải Châu", bedrooms=2):
        return self.db.create_listing(uid, status="submitted",
                                      parsed={"price_vnd": price, "bedrooms": bedrooms, "district": district,
                                              "property_type": "apartment"},
                                      raw_text="x" * 80, photo_file_ids=["1", "2", "3"])


@pytest.fixture
def w(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "mkt30.db"))


@pytest.fixture
def src(tmp_path):
    folder = tmp_path / "sources"
    folder.mkdir()
    return base_sources(folder)


@pytest.fixture
def out(tmp_path):
    return tmp_path / "market_cells.db"
