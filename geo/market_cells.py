"""Anonymous market-rent cells built from the two scraped source stores.

Only :func:`build_cells` reads the source databases.  Runtime callers read the
small aggregate store written by the builder; no listing identity or text is
copied into that store.
"""
from __future__ import annotations
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401

import datetime as dt
import json
import math
import os
import re
import sqlite3
import time
import unicodedata
from contextlib import closing
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import cities


MIN_N = 10
WINDOW_DAYS = 30
PRICE_MIN = 1_000_000
PRICE_MAX_EXCLUSIVE = 100_000_000

DISTRICT_KEYS = cities.district_by_fold()
TYPE_MAP = {
    "facebook": {
        "apartment": "apartment", "penthouse": "apartment", "studio": "apartment",
        "house": "house", "villa": "villa", "room": "room",
        "commercial": "commercial", "unknown": None,
    },
    "nhatot": {"apartment": "apartment", "nha o": "house"},
}

_VN = ZoneInfo("Asia/Ho_Chi_Minh")
_SOURCE_LABELS = {"facebook": "Facebook", "nhatot": "Nhà Tốt"}


def _plain(value):
    value = unicodedata.normalize("NFD", str(value or ""))
    return "".join(ch for ch in value if unicodedata.category(ch) != "Mn").replace("đ", "d").replace("Đ", "D").lower()


def _district_key(value, city=cities.DEFAULT_CITY):
    value = re.sub(r"[^a-z0-9]+", " ", _plain(value))
    value = re.sub(r"\b(?:quan|huyen)\b", " ", value)
    value = " ".join(value.split())
    return value if value in cities.district_by_fold(city) else None


def _source_uri(path):
    """Return a SQLite file URI whose connection cannot write the source."""
    raw = os.fspath(path)
    if raw.startswith("file:"):
        separator = "&" if "?" in raw else "?"
        return raw + separator + "mode=ro&immutable=1"
    normalized = raw.replace("\\", "/")
    if normalized.startswith("//"):
        # Windows' SQLite build rejects a UNC host as a URI authority.  Four
        # slashes keep the UNC path in the URI path, as required for WSL shares.
        uri = "file:////" + quote(normalized.lstrip("/"), safe="/:")
    else:
        uri = Path(raw).resolve().as_uri()
    return uri + ("&" if "?" in uri else "?") + "mode=ro&immutable=1"


def _read_only(path):
    return sqlite3.connect(_source_uri(path), uri=True)


def _price(value):
    try:
        number = int(float(value))
    except (TypeError, ValueError, OverflowError):
        return None
    return number if PRICE_MIN <= number < PRICE_MAX_EXCLUSIVE else None


def _bedrooms(value, studio=False):
    if studio:
        return 0
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number < 0 or not number.is_integer():
        return None
    return int(number)


def _studio_from_short_text(bedrooms, *values):
    """Return whether short listing text assigns a missing/zero bedroom row to studio."""
    written = _bedrooms(bedrooms)
    return written in (None, 0) and any("studio" in str(value or "").lower() for value in values)


def _facebook_type(value):
    return TYPE_MAP["facebook"].get(str(value or "").strip().lower())


def _nhatot_type(payload):
    source_type = _plain(payload.get("property_type")).strip()
    if source_type == "nha o" and "biet thu" in _plain(payload.get("property_subtype")):
        return "villa"
    return TYPE_MAP["nhatot"].get(source_type)


def _fb_day(value):
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _nt_day(value):
    try:
        return dt.datetime.fromtimestamp(float(value) / 1000, tz=_VN).date()
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _facebook_points(path):
    with closing(_read_only(path)) as conn:
        rows = conn.execute(
            "SELECT posted_at, price_vnd, bedrooms, district_std, property_type, title, excerpt, dup_of FROM listings"
        ).fetchall()
    days = [_fb_day(row[0]) for row in rows]
    as_of = max((day for day in days if day is not None), default=None)
    points = []
    for row, day in zip(rows, days):
        if row[7] is not None or as_of is None or day is None:
            continue
        age = (as_of - day).days
        district = _district_key(row[3])
        price = _price(row[1])
        if not 0 <= age < WINDOW_DAYS or district is None or price is None:
            continue
        studio = (str(row[4] or "").strip().lower() == "studio"
                  or _studio_from_short_text(row[2], row[5], row[6]))
        points.append(("facebook", district, _bedrooms(row[2], studio), _facebook_type(row[4]), price, day.isoformat()))
    return points, as_of, len(rows)


def _nhatot_points(path):
    with closing(_read_only(path)) as conn:
        rows = conn.execute("""
            SELECT p.external_id, p.payload_json, p.observed_at,
                   n.district_norm, n.bedrooms, n.price_vnd,
                   d.cluster_id, d.cluster_status
              FROM source_payloads p
              LEFT JOIN normalized_observations n
                ON n.source=p.source AND n.external_id=p.external_id
              LEFT JOIN dedup_clusters d
                ON d.source=p.source AND d.external_id=p.external_id
        """).fetchall()
    days = [_nt_day(row[2]) for row in rows]
    as_of = max((day for day in days if day is not None), default=None)

    kept = []
    confirmed = {}
    for row, day in zip(rows, days):
        if row[7] == "confirmed" and row[6] is not None:
            try:
                stamp = float(row[2])
            except (TypeError, ValueError):
                stamp = float("-inf")
            external_id = str(row[0])
            external_rank = (1, int(external_id)) if external_id.isdigit() else (0, external_id)
            rank = (stamp, external_rank)
            previous = confirmed.get(row[6])
            if previous is None or rank > previous[0]:
                confirmed[row[6]] = (rank, row, day)
        else:
            kept.append((row, day))
    kept.extend((item[1], item[2]) for item in confirmed.values())

    points = []
    for row, day in kept:
        if as_of is None or day is None:
            continue
        age = (as_of - day).days
        district = _district_key(row[3])
        price = _price(row[5])
        try:
            payload = json.loads(row[1] or "{}")
        except (TypeError, ValueError):
            payload = {}
        if payload.get("listing_status") not in ("active", "deleted"):
            continue
        if not 0 <= age < WINDOW_DAYS or district is None or price is None:
            continue
        studio = _studio_from_short_text(
            row[4], payload.get("title"), payload.get("property_subtype"))
        points.append(("nhatot", district, _bedrooms(row[4], studio), _nhatot_type(payload), price, day.isoformat()))
    return points, as_of, len(rows)


def build_cells(rid_db, nhatot_db, out_path):
    """Build the anonymous runtime store and return its source basis."""
    facebook, fb_as_of, fb_read = _facebook_points(rid_db)
    nhatot, nt_as_of, nt_read = _nhatot_points(nhatot_db)
    built_at = time.time()
    output = Path(out_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(output))) as conn:
        conn.executescript("""
            DROP TABLE IF EXISTS market_points;
            DROP TABLE IF EXISTS market_basis;
            CREATE TABLE market_points (
                source TEXT NOT NULL,
                district_key TEXT NOT NULL,
                bedrooms INTEGER,
                property_type TEXT,
                price_vnd INTEGER NOT NULL,
                day TEXT NOT NULL
            );
            CREATE TABLE market_basis (
                source TEXT PRIMARY KEY,
                as_of TEXT,
                rows_read INTEGER NOT NULL,
                rows_used INTEGER NOT NULL,
                built_at REAL NOT NULL
            );
            CREATE INDEX market_points_cell ON market_points(source, district_key, bedrooms, property_type);
        """)
        conn.executemany("INSERT INTO market_points VALUES (?,?,?,?,?,?)", facebook + nhatot)
        conn.executemany("INSERT INTO market_basis VALUES (?,?,?,?,?)", [
            ("facebook", fb_as_of.isoformat() if fb_as_of else None, fb_read, len(facebook), built_at),
            ("nhatot", nt_as_of.isoformat() if nt_as_of else None, nt_read, len(nhatot), built_at),
        ])
        conn.commit()
    return {
        "facebook": {"as_of": fb_as_of.isoformat() if fb_as_of else None, "rows_read": fb_read, "rows_used": len(facebook)},
        "nhatot": {"as_of": nt_as_of.isoformat() if nt_as_of else None, "rows_read": nt_read, "rows_used": len(nhatot)},
        "built_at": built_at,
    }


def _request_districts(fields):
    raw = fields.get("areas")
    raw = raw if isinstance(raw, list) else ([raw] if raw else [])
    result = []
    for item in raw:
        value = item.get("district") if isinstance(item, dict) else item
        key = _district_key(value)
        if key and key not in result:
            result.append(key)
    return result


def _bedroom_cell(value):
    if isinstance(value, str):
        value = value.strip().lower()
        if value == "studio":
            return 0
        if value == "4+":
            return "4+"
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    if number < 0:
        return None
    return "4+" if number >= 4 else number


def _request_bedrooms(fields):
    if fields.get("property_type") == "studio":
        return [0]
    raw = fields.get("accepted_bedrooms")
    if not isinstance(raw, list) or not raw:
        raw = fields.get("bedrooms")
        raw = raw if isinstance(raw, list) else ([raw] if raw is not None else [])
    result = []
    for value in raw:
        cell = _bedroom_cell(value)
        if cell is not None and cell not in result:
            result.append(cell)
    return result


def _pct(values, q):
    position = (len(values) - 1) * q
    low = int(position)
    high = min(low + 1, len(values) - 1)
    number = values[low] + (values[high] - values[low]) * (position - low)
    return int(round(number))


def _millions(value):
    return ("%.1f" % (value / 1_000_000)).replace(".", ",") + "tr"


def _date_vi(value):
    if not value:
        return "không rõ ngày"
    try:
        return dt.date.fromisoformat(value).strftime("%d/%m/%Y")
    except ValueError:
        return str(value)


def _row_text(source, enough, n, median, p25, p75, as_of):
    label = _SOURCE_LABELS[source]
    if not enough:
        return f"{label} (đến {_date_vi(as_of)}): chưa đủ dữ liệu (n={n})."
    detail = "giá chào, gồm tin đã gỡ; " if source == "nhatot" else ""
    return (f"{label} (đến {_date_vi(as_of)}, {WINDOW_DAYS} ngày, n={n}): {detail}"
            f"trung vị {_millions(median)}, {_millions(p25)}-{_millions(p75)}.")


def _market_row(conn, source, district, bedroom, property_type, budget, basis):
    clauses = ["source=?", "district_key=?"]
    params = [source, district]
    if bedroom == "4+":
        clauses.append("bedrooms>=4")
    else:
        clauses.append("bedrooms=?")
        params.append(bedroom)
    if property_type:
        clauses.append("property_type=?")
        params.append(property_type)
    values = sorted(int(row[0]) for row in conn.execute(
        "SELECT price_vnd FROM market_points WHERE " + " AND ".join(clauses), params))
    n = len(values)
    enough = n >= MIN_N
    median = _pct(values, .5) if enough else None
    p25 = _pct(values, .25) if enough else None
    p75 = _pct(values, .75) if enough else None
    within = None
    if enough and budget is not None:
        within = {"limit": budget, "n": sum(value <= budget for value in values)}
    as_of = basis[source]["as_of"]
    return {
        "source": source, "label": _SOURCE_LABELS[source], "enough": enough, "n": n,
        "median": median, "p25": p25, "p75": p75, "as_of": as_of,
        "window_days": WINDOW_DAYS, "within_budget": within,
        "text_vi": _row_text(source, enough, n, median, p25, p75, as_of),
    }


def market_text_vi(result):
    """Render the client-safe Vietnamese sentence block for a market result."""
    blocks = []
    for pair in (result or {}).get("pairs", []):
        bedroom = pair.get("bedrooms")
        room = "studio" if bedroom == 0 else f"{bedroom} phòng ngủ"
        blocks.append(f"{pair.get('district')} · {room}\n" + "\n".join(
            row.get("text_vi", "") for row in pair.get("rows", [])))
    return "\n\n".join(blocks)


def market_for_request(parsed_fields, path=None):
    """Return two source rows for every requested district/bedroom cell."""
    fields = parsed_fields if isinstance(parsed_fields, dict) else {}
    districts = _request_districts(fields)
    bedrooms = _request_bedrooms(fields)
    if not districts or not bedrooms:
        return {"pairs": [], "reason": "request_incomplete"}
    store = Path(path or os.environ.get("MARKET_CELLS_PATH") or "data/market_cells.db")
    if not store.is_file() or not store.stat().st_size:
        return {"pairs": [], "reason": "no_data"}
    try:
        with closing(_read_only(store)) as conn:
            basis_rows = conn.execute(
                "SELECT source, as_of, rows_read, rows_used, built_at FROM market_basis"
            ).fetchall()
            if not basis_rows:
                return {"pairs": [], "reason": "no_data"}
            basis = {row[0]: {"as_of": row[1], "rows_read": row[2], "rows_used": row[3]} for row in basis_rows}
            built_at = max(row[4] for row in basis_rows)
            if not all(source in basis for source in ("facebook", "nhatot")):
                return {"pairs": [], "reason": "no_data"}
            requested_type = fields.get("property_type")
            property_type = None if requested_type in (None, "", "studio") else requested_type
            try:
                budget = int(fields.get("budget_max")) if fields.get("budget_max") is not None else None
            except (TypeError, ValueError):
                budget = None
            pairs = []
            for district in districts:
                for bedroom in bedrooms:
                    pairs.append({
                        "district": DISTRICT_KEYS[district], "bedrooms": bedroom,
                        "rows": [_market_row(conn, source, district, bedroom, property_type, budget, basis)
                                 for source in ("facebook", "nhatot")],
                    })
    except (OSError, sqlite3.Error):
        return {"pairs": [], "reason": "no_data"}
    result = {"pairs": pairs, "basis": {**basis, "built_at": built_at}}
    result["text_vi"] = market_text_vi(result)
    return result


# ---- KHO (owner decisions 05/11/2026): one cell per request, the price position, the area price line ----------------
POSITION_ABOUT_PCT = 5


def price_position(price_vnd, median_vnd):
    """Where a price sits against the typical price of its cell: below / about / above / unknown.
    pct = round(|price - median| / median * 100); "about" when the gap is <= 5% in exact integer arithmetic, so
    12.6M against 12.0M is "about" (no float rounding). Bot and web both call this one function."""
    try:
        price = int(price_vnd) if price_vnd is not None else None
        median = int(median_vnd) if median_vnd is not None else None
    except (TypeError, ValueError):
        return {"state": "unknown", "pct": None}
    if price is None or not median or median <= 0 or price <= 0:
        return {"state": "unknown", "pct": None}
    gap = abs(price - median)
    pct = (gap * 200 + median) // (2 * median)
    if gap * 100 <= POSITION_ABOUT_PCT * median:
        state = "about"
    else:
        state = "below" if price < median else "above"
    return {"state": state, "pct": int(pct)}


def _best_row(pair):
    rows = [row for row in pair.get("rows") or () if row.get("enough")]
    if not rows:
        return None
    row = max(rows, key=lambda item: item.get("n") or 0)        # owner 05/11: the source with more listings
    return {"district": pair.get("district"), "bedrooms": pair.get("bedrooms"), "median": row["median"],
            "p25": row["p25"], "p75": row["p75"], "n": row["n"], "as_of": row.get("as_of"), "source": row["source"]}


def area_cells(parsed_fields, path=None):
    """Every cell of the request that has enough data (n >= MIN_N), in request order, one row each."""
    result = market_for_request(parsed_fields, path=path)
    return [cell for cell in (_best_row(pair) for pair in result.get("pairs") or ()) if cell]


def area_cell(parsed_fields, path=None):
    """The first cell of the request with enough data (owner 05/11), or None ("not enough price data")."""
    cells = area_cells(parsed_fields, path=path)
    return cells[0] if cells else None


def cell_for_home(cells, district, bedrooms, property_type=None):
    """The cell matching a home's district and bedrooms, else the request's first cell, else None."""
    if not cells:
        return None
    key = _district_key(district)
    cell_bed = 0 if property_type == "studio" else _bedroom_cell(bedrooms)
    for cell in cells:
        if key and DISTRICT_KEYS.get(key) == cell["district"] and cell["bedrooms"] == cell_bed:
            return cell
    return cells[0]


def _place(name, lang):
    return name if lang == "vi" else " ".join(_plain(name).title().split())


def area_price_line(parsed_fields, lang, kind="market_line", path=None):
    """The one area price sentence (S2 card: kind market_line, two-hour message: market_line_noffers), or None when
    no cell has enough data. Callers decide what to show instead (S2: market_none; two-hour message: nothing)."""
    cell = area_cell(parsed_fields, path=path)
    if not cell:
        return None
    import renter_text

    def money(value):
        return renter_text.money(round(value / 100_000) / 10, lang, short=True)
    beds = (renter_text.get("market_studio", lang) if cell["bedrooms"] == 0
            else renter_text.get("market_beds", lang, n=cell["bedrooms"]))
    return renter_text.get(kind, lang, area=_place(cell["district"], lang), beds=beds, median=money(cell["median"]),
                           p25=money(cell["p25"]), p75=money(cell["p75"]), n=cell["n"],
                           date=renter_text.market_date(cell["as_of"], lang))


def card_line(parsed_fields, lang, path=None):
    """S2: the line on the request confirmation card; says "not enough price data" when no cell has enough data."""
    line = area_price_line(parsed_fields, lang, path=path)
    if line:
        return line
    import renter_text
    return renter_text.get("market_none", lang)


def home_position(cells, price_vnd, district, bedrooms, lang, property_type=None):
    """S6: {"state", "pct", "text"} for one home against its cell; unknown + "not enough price data" without a cell."""
    import renter_text
    cell = cell_for_home(cells, district, bedrooms, property_type)
    position = price_position(price_vnd, cell["median"] if cell else None)
    if position["state"] == "unknown":
        return {"state": "unknown", "pct": None, "text": renter_text.get("market_none", lang)}
    return dict(position, text=renter_text.get("price_" + position["state"], lang, x=position["pct"]))
