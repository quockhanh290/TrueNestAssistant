"""Clients + message templates."""
from contextlib import closing
from .core import connect, _now, broker_default_city
import json
import time
import uuid
from geo import cities

from .validate import (to_number, client_money, iso_date, catalog_location, FieldError, choice,
                       combined_field_error)



CLIENT_STATUSES = ("new", "sent", "pending_viewing", "scheduled", "viewed",
                   "negotiating", "deposited", "contracted", "rented",
                   "cancelled",
                   # legacy status kept readable for old rows
                   "viewing")


CLIENT_SOURCES = ("share_booking", "manual", "renter_bot", "bridge", "group", "unknown")


def create_client(broker_id, name="", phone="", requirements_raw="",
                  requirements=None, urgency="normal", path=None,
                  status="new", gender=None, language=None, connection=None,
                  client_source="manual", source_listing_id=None):
    """Create a client. requirements is a parse_query-style filter dict.
    urgency: 'urgent' | 'normal' | 'low'.
    client_source (VIEWINGTIME 1b): where the client came from, written once here: one of CLIENT_SOURCES
    (named client_source because a `source=` keyword is the listing change-source label)."""
    choice(client_source, "client_source", CLIENT_SOURCES)
    choice(urgency, "urgency", ("urgent", "normal", "low"))
    if status == "viewing":
        raise FieldError("status", "legacy_status")
    choice(status, "status", CLIENT_STATUSES)
    from .client_rules import clean_gender
    choice(language, "language", ("vi", "en", "ko", "zh", "ru")) if language is not None else None
    gender = clean_gender(gender)
    client_id = "cli:" + uuid.uuid4().hex[:12]
    now = _now()
    r = _typed_requirements(requirements or {})
    if gender is None:
        gender = clean_gender(r.get("gender"))
    accepted_bedrooms = _json_list(r.get("accepted_bedrooms"))
    accepted_areas = _json_list(r.get("accepted_areas"))
    excluded_areas = _json_list(r.get("excluded_areas"))
    def insert(conn):
        columns = ["id", "broker_id", "name", "phone", "budget_min", "budget_max", "bedrooms", "district", "ward", "property_type", "accepted_bedrooms", "accepted_areas", "excluded_areas", "requirements_raw", "status", "urgency", "notes", "move_in_date", "pets", "lease_months", "budget_approx", "gender", "viewed_listings", "created_at", "updated_at", "last_contact_at",
                   "want_amenities", "want_views", "want_lease_type", "needs_foreigner_ok", "needs_ev",
                   "contacts", "preferred_buildings"]
        values = [client_id, broker_id, name, phone, r.get("min_price"), r.get("max_price"), r.get("bedrooms"), r.get("district"), r.get("ward"), r.get("property_type"), json.dumps(accepted_bedrooms, ensure_ascii=False), json.dumps(accepted_areas, ensure_ascii=False), json.dumps(excluded_areas, ensure_ascii=False), requirements_raw, status, urgency, "", r.get("move_in_date"), r.get("pets", ""), r.get("lease_months"), 1 if r.get("budget_approx") else 0, gender, "[]", now, now, now,
                  json.dumps(r.get("want_amenities") or [], ensure_ascii=False),
                  json.dumps(r.get("want_views") or [], ensure_ascii=False),
                  r.get("want_lease_type") or None, 1 if r.get("needs_foreigner_ok") else 0,
                  1 if r.get("needs_ev") else 0,
                  json.dumps(clean_text_list(r.get("contacts"), "contacts"), ensure_ascii=False),
                  json.dumps(clean_text_list(r.get("preferred_buildings"), "preferred_buildings"), ensure_ascii=False)]
        if "language" in {row[1] for row in conn.execute("PRAGMA table_info(clients)")}:
            columns.insert(22, "language")
            values.insert(22, language)
        if "source" in {row[1] for row in conn.execute("PRAGMA table_info(clients)")}:
            columns.extend(["source", "source_listing_id"])
            values.extend([client_source, source_listing_id])
        columns.append("city")
        values.append(cities.clean_city(r.get("city"), broker_default_city(conn, broker_id)))
        if "soft_keys" in {row[1] for row in conn.execute("PRAGMA table_info(clients)")}:
            from . import softreq      # SOFTREQ: keys read from the free text
            columns.append("soft_keys")
            values.append(softreq.stored_value(requirements_raw))
        marks = ", ".join("?" for _ in columns)
        conn.execute(f"INSERT INTO clients ({', '.join(columns)}) VALUES ({marks})", values)
        return client_id
    if connection is None:
        with closing(connect(path)) as conn:
            result = insert(conn)
            conn.commit()
            return result
    return insert(connection)


def _json_list(value):
    if value is None:
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            return []
    return list(value) if isinstance(value, (list, tuple)) else []


def _bedroom_scalar_from_choices(choices):
    """Keep the legacy single bedroom field consistent with a choice list."""
    numbers = []
    for value in choices or ():
        if isinstance(value, str) and value.strip().lower() == "studio":
            continue
        if isinstance(value, str) and value.strip().endswith("+"):
            try:
                number = int(value.strip()[:-1])
            except (TypeError, ValueError):
                continue
            numbers.append(number)
        else:
            try:
                number = to_number(value, "bedrooms")
            except FieldError:
                continue
            if number is not None:
                numbers.append(int(number))
    return min(numbers) if numbers else None


def bedroom_or_more(value):
    """Return the lower bound for a canonical n+ choice, otherwise None."""
    if isinstance(value, str) and value.strip().endswith("+"):
        try:
            return int(value.strip()[:-1])
        except (TypeError, ValueError):
            return None
    return None


WANT_LIST_FIELDS = {"want_amenities": "amenities", "want_views": "view"}
WANT_FLAG_FIELDS = ("needs_foreigner_ok", "needs_ev")
WANT_FIELDS = ("want_amenities", "want_views", "want_lease_type",
               "needs_foreigner_ok", "needs_ev")
# CLIENTREAD2 (Khanh 28/11): free-text lists the broker sees and edits; never used to filter listings.
TEXT_LIST_FIELDS = ("contacts", "preferred_buildings")
TEXT_LIST_MAX_ITEMS, TEXT_LIST_MAX_LEN = 12, 80


def clean_text_list(value, field):
    """A list of short distinct strings (FieldError on a wrong type or a too long item)."""
    if value is None:
        return []
    if isinstance(value, str):
        value = value.replace("\n", ",").split(",")
    if not isinstance(value, (list, tuple)):
        raise FieldError(field, "not_a_list")
    out = []
    for item in value:
        if not isinstance(item, str):
            raise FieldError(field, "bad_type")
        item = " ".join(item.split())
        if not item:
            continue
        if len(item) > TEXT_LIST_MAX_LEN:
            raise FieldError(field, "too_long")
        if item.casefold() not in {x.casefold() for x in out}:
            out.append(item)
    if len(out) > TEXT_LIST_MAX_ITEMS:
        raise FieldError(field, "too_many")
    return out


def _validated_wants(fields):
    """MATCHCODE: canonical values for the five coded wants, FieldError list.

    Lists hold only codes from data/listing_codes.json (deduplicated, order
    kept); anything else is ``not_allowed``."""
    from listings import listing_codes
    out, errors = {}, []
    for key, code_field in WANT_LIST_FIELDS.items():
        if key not in fields:
            continue
        value = fields[key]
        if value is None:
            out[key] = []
        elif not isinstance(value, (list, tuple)):
            errors.append(FieldError(key, "not_allowed"))
        else:
            valid = set(listing_codes.codes(code_field))
            if all(isinstance(item, str) and item in valid for item in value):
                out[key] = list(dict.fromkeys(value))
            else:
                errors.append(FieldError(key, "not_allowed"))
    if "want_lease_type" in fields:
        value = fields["want_lease_type"]
        if value in (None, ""):
            out["want_lease_type"] = None
        elif isinstance(value, str) and value in listing_codes.codes("lease_type"):
            out["want_lease_type"] = value
        else:
            errors.append(FieldError("want_lease_type", "not_allowed"))
    for key in WANT_FLAG_FIELDS:
        if key not in fields:
            continue
        value = fields[key]
        if value is None or value in (True, False, 0, 1) and not isinstance(value, str):
            out[key] = 1 if value else 0
        else:
            errors.append(FieldError(key, "not_allowed"))
    return out, errors


def _validated_choice_lists(fields):
    """Validate and canonicalize the code-owned multi-choice fields."""
    out = {}
    errors = []
    for key in ("accepted_bedrooms", "accepted_areas", "excluded_areas"):
        if key not in fields:
            continue
        value = fields[key]
        if value is None:
            out[key] = []
            continue
        if not isinstance(value, (list, tuple)):
            errors.append(FieldError(key, "not_a_list"))
            continue
        clean = []
        for item in value:
            if key == "accepted_bedrooms":
                if isinstance(item, str) and item.strip().lower() == "studio":
                    clean.append("studio")
                    continue
                if isinstance(item, str) and item.strip().endswith("+"):
                    try:
                        number = int(item.strip()[:-1])
                    except (TypeError, ValueError):
                        errors.append(FieldError(key, "not_a_number"))
                        continue
                    if not 1 <= number <= 10:
                        errors.append(FieldError(key, "out_of_range"))
                        continue
                    clean.append(f"{number}+")
                    continue
                try:
                    number = to_number(item, key)
                except FieldError as exc:
                    errors.append(exc)
                    continue
                if number is None or not number.is_integer() or not 0 <= number <= 10:
                    errors.append(FieldError(key, "out_of_range"))
                    continue
                clean.append(int(number))
                continue
            if key == "excluded_areas" and isinstance(item, dict) and (
                    item.get("building") or item.get("level") == "building"):
                # CLIENTREAD (Khanh 28/11): a building exclusion keeps only its name (matched by name, not ward).
                name = item.get("building") or item.get("name") or item.get("alias")
                if isinstance(name, str) and name.strip() and len(name.strip()) <= 80:
                    entry = {"building": name.strip()}
                    if entry not in clean:
                        clean.append(entry)
                continue
            if key == "excluded_areas" and isinstance(item, dict):
                area = {}
                for name in ("district", "ward"):
                    value = item.get(name)
                    if isinstance(value, str) and value.strip():
                        area[name] = catalog_location(value.strip(), key)
                if area:
                    clean.append(area)
                continue
            if not isinstance(item, str) or not item.strip():
                continue
            try:
                clean.append(catalog_location(item.strip(), key))
            except FieldError as exc:
                errors.append(exc)
        out[key] = clean
    if errors:
        raise combined_field_error(errors)
    return out


def _decode_client(row):
    d = dict(row)
    d["viewed_listings"] = _json_list(d.get("viewed_listings"))
    try:
        d["sent_listings"] = json.loads(d.get("sent_listings") or "[]")
    except (ValueError, TypeError):
        d["sent_listings"] = []
    try:
        d["client_choice"] = json.loads(d.get("client_choice") or "")
    except (ValueError, TypeError):
        d["client_choice"] = None
    for key in ("accepted_bedrooms", "accepted_areas", "excluded_areas"):
        d[key] = _json_list(d.get(key))
    d["budget_approx"] = bool(d.get("budget_approx"))
    for key in ("want_amenities", "want_views", *TEXT_LIST_FIELDS):
        d[key] = _json_list(d.get(key))
    d["want_lease_type"] = d.get("want_lease_type") or None
    for key in WANT_FLAG_FIELDS:
        d[key] = bool(d.get(key))
    return d


def _client_minimum(value, field):
    """Read a client minimum, where every spelling of zero means no floor."""
    if isinstance(value, str):
        compact = "".join(value.strip().lower().split())
        if compact in {"0đ", "0đồng", "0dong", "0vnd", "0vnđ"}:
            value = "0"
    amount = to_number(value, field, money=True)
    if amount == 0:
        return None
    return client_money(amount, field)


def _typed_requirements(r):
    """min/max price as money ("15tr" -> 15e6), bedrooms as a number.
    FieldError (webapp -> 400) for anything unreadable, e.g. "2PN"."""
    r = dict(r)
    _drop_outside_area(r)
    errors = []
    try:
        r.update(_validated_choice_lists(r))
    except FieldError as e:
        errors.append(e)
    for k, field in (("min_price", "budget_min"), ("max_price", "budget_max")):
        if k in r:
            try:
                if k == "min_price":
                    r[k] = _client_minimum(r[k], field)
                else:
                    r[k] = client_money(r[k], field)
            except FieldError as e:
                errors.append(e)
    if "bedrooms" in r:
        try:
            r["bedrooms"] = to_number(r["bedrooms"], "bedrooms")
            if r["bedrooms"] is not None and (not r["bedrooms"].is_integer()
                                                or not 0 <= r["bedrooms"] <= 10):
                raise FieldError("bedrooms", "out_of_range")
        except FieldError as e:
            errors.append(e)
    if "accepted_bedrooms" in r:
        r["bedrooms"] = _bedroom_scalar_from_choices(r["accepted_bedrooms"])
    if "district" in r:
        try:
            r["district"] = catalog_location(r["district"], "district")
        except FieldError as e:
            errors.append(e)
    if "ward" in r:
        try:
            r["ward"] = catalog_location(r["ward"], "ward")
        except FieldError as e:
            errors.append(e)
    if not errors and ("district" in r or "ward" in r):
        from geo import locations
        r.update(locations.area_levels(r.get("district"), r.get("ward")))
    if "property_type" in r and r["property_type"] not in (None, ""):
        try:
            from core import schema
            r["property_type"] = choice(str(r["property_type"]).strip().lower(),
                                         "property_type", schema.PROPERTY_TYPES)
        except FieldError as e:
            errors.append(e)
    if "move_in_date" in r:
        try:
            r["move_in_date"] = iso_date(r["move_in_date"], "move_in_date")
        except FieldError as e:
            errors.append(e)
    wants, want_errors = _validated_wants(r)
    r.update(wants)
    errors.extend(want_errors)
    if "pets" in r and (not isinstance(r["pets"], str) or len(r["pets"]) > 100):
        errors.append(FieldError("pets", "bad_text"))
    if "lease_months" in r:
        try:
            months = to_number(r["lease_months"], "lease_months")
            if months is None or not months.is_integer() or not 1 <= months <= 60:
                raise FieldError("lease_months", "out_of_range")
            r["lease_months"] = int(months)
        except FieldError as e:
            errors.append(e)
    if errors:
        raise combined_field_error(errors)
    if r.get("min_price") is not None and r.get("max_price") is not None and r["min_price"] > r["max_price"]:
        raise FieldError("budget_min", "min_gt_max")
    return r


def _drop_outside_area(fields):
    """Clear a recognized client-only area rejected by the write catalogue."""
    from . import client_rules
    if client_rules.outside_area_place(fields):
        fields["district"] = None
        fields["ward"] = None
        fields["accepted_areas"] = []
        fields["excluded_areas"] = []
    elif fields.get("ward") and not fields.get("district"):
        from geo import locations
        area = locations.guess_client_area(fields["ward"])
        if area.get("district"):
            fields["district"] = area["district"]
            fields["ward"] = area.get("ward")
    return fields


def touch_contact(client_id, path=None, broker_id=None):
    """Mark now as the last time the broker contacted this client."""
    with closing(connect(path)) as conn:
        sql = "UPDATE clients SET last_contact_at = ?, noshow_at = NULL, updated_at = ? WHERE id = ?"
        vals = [_now(), _now(), client_id]
        if broker_id is not None:
            sql += " AND broker_id = ?"
            vals.append(broker_id)
        cur = conn.execute(sql, vals)
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def get_client(client_id, path=None, broker_id=None, connection=None):
    def read(conn):
        sql = "SELECT * FROM clients WHERE id = ?"
        vals = [client_id]
        if broker_id is not None:
            sql += " AND broker_id = ?"
            vals.append(broker_id)
        row = conn.execute(sql, vals).fetchone()
        return _decode_client(row) if row else None
    if connection is None:
        with closing(connect(path)) as conn:
            return read(conn)
    return read(connection)


def list_clients(broker_id, status=None, urgency=None, limit=50, offset=0,
                 path=None, following_only=False):
    """List clients, urgency-first (urgent → normal → low), then newest."""
    conds = ["broker_id = ?"]
    vals = [broker_id]
    if status:
        conds.append("status = ?")
        vals.append(status)
    if urgency:
        conds.append("urgency = ?")
        vals.append(urgency)
    if following_only:
        conds.append("status NOT IN (%s)" % ", ".join("?" for _ in CLOSED_CLIENT_STATUSES))
        vals.extend(CLOSED_CLIENT_STATUSES)
    sql = (
        "SELECT * FROM clients WHERE " + " AND ".join(conds) +
        " ORDER BY CASE urgency WHEN 'urgent' THEN 0 WHEN 'normal' THEN 1"
        " ELSE 2 END, updated_at DESC LIMIT ? OFFSET ?"
    )
    vals.extend([limit, offset])
    with closing(connect(path)) as conn:
        rows = conn.execute(sql, vals).fetchall()
        conn.close()
        out = []
        for r in rows:
            out.append(_decode_client(r))
        return out


def count_clients(broker_id, status=None, urgency=None, path=None, following_only=False):
    with closing(connect(path)) as conn:
        conds = ["broker_id = ?"]
        vals = [broker_id]
        if status:
            conds.append("status = ?")
            vals.append(status)
        if urgency:
            conds.append("urgency = ?")
            vals.append(urgency)
        if following_only:
            conds.append("status NOT IN (%s)" % ", ".join("?" for _ in CLOSED_CLIENT_STATUSES))
            vals.extend(CLOSED_CLIENT_STATUSES)
        n = conn.execute(
            "SELECT COUNT(*) c FROM clients WHERE " + " AND ".join(conds),
            vals,
        ).fetchone()["c"]
        conn.close()
        return n


def stale_clients(broker_id, days=3, limit=20, path=None):
    """Clients not contacted for `days`+ days (uses last_contact_at,
    falling back to created_at), excluding closed ones."""
    cutoff = _now() - days * 86400
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM clients WHERE broker_id = ?"
            " AND status NOT IN ('rented', 'cancelled')"
            " AND COALESCE(last_contact_at, created_at) < ?"
            " ORDER BY COALESCE(last_contact_at, created_at) ASC LIMIT ?",
            (broker_id, cutoff, limit),
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            out.append(_decode_client(r))
        return out


def idle_new_clients(broker_id, days=2, limit=20, path=None):
    """Clients added `days`+ days ago that were never sent any listing."""
    cutoff = _now() - days * 86400
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM clients WHERE broker_id = ?"
            " AND status NOT IN ('rented', 'cancelled')"
            " AND created_at < ?"
            " AND (viewed_listings IS NULL OR viewed_listings = '[]')"
            " ORDER BY created_at ASC LIMIT ?",
            (broker_id, cutoff, limit),
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            out.append(_decode_client(r))
        return out


def update_client(client_id, path=None, broker_id=None, **fields):
    """Update client fields. requirements=parse_query dict refreshes the
    requirement columns + requirements_raw."""
    allowed = {"name", "phone", "budget_min", "budget_max", "bedrooms",
               "district", "ward", "property_type", "requirements_raw", "status",
               "urgency", "notes", "move_in_date", "pets", "lease_months",
               "accepted_bedrooms", "accepted_areas", "excluded_areas", "budget_approx", "noshow_at",
               "gender", "language", *WANT_FIELDS, *TEXT_LIST_FIELDS}
    sets, vals = [], []
    requirements_update = "requirements" in fields
    requirements_input = fields.get("requirements") if requirements_update else None
    if requirements_update:
        r = fields.pop("requirements") or {}
        fields["budget_min"] = r.get("min_price")
        fields["budget_max"] = r.get("max_price")
        fields["bedrooms"] = r.get("bedrooms")
        fields["district"] = r.get("district")
        fields["ward"] = r.get("ward")
        fields["property_type"] = r.get("property_type")
        fields["move_in_date"] = r.get("move_in_date")
        fields["budget_approx"] = bool(r.get("budget_approx"))
        for key in ("accepted_bedrooms", "accepted_areas", "excluded_areas"):
            if key in r:
                fields[key] = r[key]
        if "gender" in r:
            fields["gender"] = r["gender"]
        for key in (*WANT_FIELDS, *TEXT_LIST_FIELDS):
            if key in r:
                fields[key] = r[key]
    _drop_outside_area(fields)
    if ("budget_min" in fields or "budget_max" in fields) and "budget_approx" not in fields:
        fields["budget_approx"] = False
    unknown = set(fields) - allowed - {"requirements"}
    if unknown:
        unknown_errors = [FieldError(name, "unknown_field") for name in sorted(unknown)]
        raise combined_field_error(unknown_errors)
    errors = []
    if "gender" in fields:
        try:
            from .client_rules import clean_gender
            fields["gender"] = clean_gender(fields["gender"])
        except FieldError as e:
            errors.append(e)
    if "language" in fields:
        try:
            fields["language"] = choice(fields["language"], "language", ("vi", "en", "ko", "zh", "ru"))
        except FieldError as e:
            errors.append(e)
    if "urgency" in fields:
        try:
            choice(fields["urgency"], "urgency", ("urgent", "normal", "low"))
        except FieldError as e:
            errors.append(e)
    if "status" in fields:
        try:
            if fields["status"] == "viewing":
                raise FieldError("status", "legacy_status")
            choice(fields["status"], "status", CLIENT_STATUSES)
        except FieldError as e:
            errors.append(e)
    for k in ("budget_min", "budget_max"):
        if k in fields:
            try:
                if k == "budget_min":
                    fields[k] = _client_minimum(fields[k], k)
                else:
                    fields[k] = client_money(fields[k], k)
            except FieldError as e:
                errors.append(e)
    if "bedrooms" in fields:
        try:
            fields["bedrooms"] = to_number(fields["bedrooms"], "bedrooms")
            if fields["bedrooms"] is not None and (not fields["bedrooms"].is_integer()
                                                    or not 0 <= fields["bedrooms"] <= 10):
                raise FieldError("bedrooms", "out_of_range")
        except FieldError as e:
            errors.append(e)
    if "district" in fields:
        try:
            fields["district"] = catalog_location(fields["district"], "district")
        except FieldError as e:
            errors.append(e)
    if "ward" in fields:
        try:
            fields["ward"] = catalog_location(fields["ward"], "ward")
        except FieldError as e:
            errors.append(e)
    if "property_type" in fields and fields["property_type"] not in (None, ""):
        try:
            from core import schema
            fields["property_type"] = choice(str(fields["property_type"]).strip().lower(),
                                              "property_type", schema.PROPERTY_TYPES)
        except FieldError as e:
            errors.append(e)
    if "move_in_date" in fields:
        try:
            fields["move_in_date"] = iso_date(fields["move_in_date"], "move_in_date")
        except FieldError as e:
            errors.append(e)
    if "lease_months" in fields:
        try:
            months = to_number(fields["lease_months"], "lease_months")
            if months is None:
                fields["lease_months"] = None
            elif not months.is_integer() or not 1 <= months <= 60:
                raise FieldError("lease_months", "out_of_range")
            else:
                fields["lease_months"] = int(months)
        except FieldError as e:
            errors.append(e)
    try:
        fields.update(_validated_choice_lists(fields))
    except FieldError as e:
        errors.append(e)
    wants, want_errors = _validated_wants(fields)
    fields.update(wants)
    errors.extend(want_errors)
    if "pets" in fields and fields["pets"] not in (None, "") and (not isinstance(fields["pets"], str) or len(fields["pets"]) > 100):
        errors.append(FieldError("pets", "bad_text"))
    if "pets" in fields and fields["pets"] in (None, ""):
        fields["pets"] = None
    if errors:
        raise combined_field_error(errors)
    current = get_client(client_id, path=path) or {}
    changed_fields = set(fields)
    if "accepted_bedrooms" in fields:
        fields["bedrooms"] = _bedroom_scalar_from_choices(fields["accepted_bedrooms"])
    elif "bedrooms" in fields and not requirements_update:
        # A direct single-value edit replaces the old multi-choice bedroom rule.
        fields["accepted_bedrooms"] = (
            [int(fields["bedrooms"])] if fields["bedrooms"] is not None else [])
    elif requirements_update and "accepted_bedrooms" not in fields:
        # merge_requirements carries the old scalar value for an untouched edit.
        # A changed scalar is an intentional replacement; an unchanged scalar
        # must leave the existing list alone.
        old = current.get("bedrooms")
        new = fields.get("bedrooms")
        if current.get("accepted_bedrooms") and new != old:
            fields["accepted_bedrooms"] = (
                [int(new)] if new is not None else [])
    if "district" in fields and "accepted_areas" not in fields:
        if fields.get("district") != current.get("district"):
            fields["accepted_areas"] = (
                [fields["district"]] if fields.get("district") else [])
    for key in TEXT_LIST_FIELDS:
        if key in fields:
            fields[key] = clean_text_list(fields[key], key)
    for key in ("accepted_bedrooms", "accepted_areas", "excluded_areas",
                "want_amenities", "want_views", *TEXT_LIST_FIELDS):
        if key in fields:
            fields[key] = json.dumps(fields[key], ensure_ascii=False)
    if "district" in fields or "ward" in fields:
        from geo import locations
        fields.update(locations.area_levels(fields.get("district", current.get("district")),
                                            fields.get("ward", current.get("ward"))))
    # A partial update must still respect the other bound already in storage.
    if "budget_min" in fields or "budget_max" in fields:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT budget_min, budget_max FROM clients WHERE id = ?",
                               (client_id,)).fetchone()
        if row:
            lo = fields.get("budget_min", row["budget_min"])
            hi = fields.get("budget_max", row["budget_max"])
            if lo is not None and hi is not None and lo > hi:
                raise FieldError("budget_min", "min_gt_max")
    for k, v in fields.items():
        if k not in allowed:
            continue
        sets.append(f"{k} = ?")
        vals.append(v)
        if k == "requirements_raw":     # SOFTREQ: recompute the wishes when the text changes
            from . import softreq
            sets.append("soft_keys = ?")
            vals.append(softreq.stored_value(v))
    if not sets:
        return False
    sets.append("updated_at = ?")
    vals.append(_now())
    vals.append(client_id)
    where = "id = ?"
    if broker_id is not None:
        where += " AND broker_id = ?"
        vals.append(broker_id)
    with closing(connect(path)) as conn:
        cur = conn.execute(
            f"UPDATE clients SET {', '.join(sets)} WHERE {where}", vals
        )
        conn.commit()
        conn.close()
        changed = cur.rowcount > 0
    if changed:
        from . import match
        if fields.get("status") in {"rented", "cancelled", "deposit", "signed"}:
            # ONE closer for bot and web (both reach here through cancel_client /
            # set_client_status): every active request of the client, "open" AND
            # "matched" (a request with a proposal is "matched").
            match.close_requests_for_client(
                client_id, "client_cancelled" if fields["status"] == "cancelled" else "client_status",
                path=path)
        else:
            match.mark_requirement_changed(client_id, changed_fields, path=path)
    return changed


def add_note(client_id, note, path=None, broker_id=None):
    """Append a timestamped note (append-only)."""
    with closing(connect(path)) as conn:
        where = "id = ?"
        vals = [client_id]
        if broker_id is not None:
            where += " AND broker_id = ?"
            vals.append(broker_id)
        row = conn.execute(
            f"SELECT notes FROM clients WHERE {where}", vals
        ).fetchone()
        if not row:
            conn.close()
            return False
        from .vntime import fmt as _vn_fmt
        ts = _vn_fmt(_now(), "%d/%m %H:%M")
        entry = f"[{ts}] {note.strip()}"
        notes = (row["notes"] + "\n" + entry).strip() if row["notes"] else entry
        update_vals = [notes, _now(), _now(), client_id]
        if broker_id is not None:
            update_vals.append(broker_id)
        conn.execute(
            "UPDATE clients SET notes = ?, updated_at = ?, last_contact_at = ?"
            f" WHERE {where}", update_vals,
        )
        conn.commit()
        conn.close()
        return True


def link_listing(client_id, listing_id, path=None, broker_id=None):
    """Record that a client viewed / was sent a listing."""
    with closing(connect(path)) as conn:
        where = "id = ?"
        vals = [client_id]
        if broker_id is not None:
            where += " AND broker_id = ?"
            vals.append(broker_id)
        row = conn.execute(
            f"SELECT viewed_listings FROM clients WHERE {where}", vals
        ).fetchone()
        if not row:
            conn.close()
            return False
        seen = json.loads(row["viewed_listings"])
        if listing_id not in seen:
            seen.append(listing_id)
        update_vals = [json.dumps(seen, ensure_ascii=False), _now(), _now(),
                       client_id]
        if broker_id is not None:
            update_vals.append(broker_id)
        conn.execute(
            "UPDATE clients SET viewed_listings = ?, updated_at = ?,"
            f" last_contact_at = ? WHERE {where}", update_vals,
        )
        conn.commit()
        conn.close()
        return True


def record_sent_listings(client_id, listing_ids, path=None, broker_id=None):
    """Append listings to the client's sent_listings with sent_at timestamp."""
    with closing(connect(path)) as conn:
        where = "id = ?"
        vals = [client_id]
        if broker_id is not None:
            where += " AND broker_id = ?"
            vals.append(broker_id)
        row = conn.execute(
            f"SELECT sent_listings FROM clients WHERE {where}", vals
        ).fetchone()
        if not row:
            conn.close()
            return False
        try:
            sent = json.loads(row["sent_listings"] or "[]")
        except (ValueError, TypeError):
            sent = []
        now = _now()
        have = {s.get("id") for s in sent}
        for lid in listing_ids:
            if lid not in have:
                sent.append({"id": lid, "sent_at": now})
                have.add(lid)
        update_vals = [json.dumps(sent, ensure_ascii=False), now, now,
                       client_id]
        if broker_id is not None:
            update_vals.append(broker_id)
        conn.execute(
            "UPDATE clients SET sent_listings = ?, updated_at = ?,"
            f" last_contact_at = ? WHERE {where}", update_vals,
        )
        conn.commit()
        conn.close()
        return True


def record_client_choice(client_id, listing_id, path=None, broker_id=None):
    """Record which sent listing the client chose."""
    with closing(connect(path)) as conn:
        now = _now()
        where = "id = ?"
        vals = [json.dumps({"id": listing_id, "chosen_at": now},
                           ensure_ascii=False), now, now, client_id]
        if broker_id is not None:
            where += " AND broker_id = ?"
            vals.append(broker_id)
        cur = conn.execute(
            "UPDATE clients SET client_choice = ?, updated_at = ?,"
            f" last_contact_at = ? WHERE {where}", vals,
        )
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def clear_client_choice(client_id, path=None, broker_id=None):
    """Clear the recorded choice (e.g. client changed their mind)."""
    with closing(connect(path)) as conn:
        sql = "UPDATE clients SET client_choice = '', updated_at = ? WHERE id = ?"
        vals = [_now(), client_id]
        if broker_id is not None:
            sql += " AND broker_id = ?"
            vals.append(broker_id)
        cur = conn.execute(sql, vals)
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def clients_awaiting_choice(broker_id, days=2, limit=20, path=None):
    """Clients with sent listings but no recorded choice, sent >= days ago."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM clients WHERE broker_id = ?"
            " AND sent_listings != '[]' AND (client_choice IS NULL"
            " OR client_choice = '')",
            (broker_id,),
        ).fetchall()
        conn.close()
        out = []
        cutoff = _now() - days * 86400
        for r in rows:
            try:
                sent = json.loads(r["sent_listings"] or "[]")
            except (ValueError, TypeError):
                continue
            if not sent:
                continue
            latest = max((s.get("sent_at") or 0) for s in sent)
            if latest <= cutoff:
                d = _decode_client(r)
                d["sent_listings"] = sent
                d["client_choice"] = None
                out.append(d)
            if len(out) >= limit:
                break
        return out


def delete_client(client_id, path=None, broker_id=None):
    with closing(connect(path)) as conn:
        sql = "DELETE FROM clients WHERE id = ?"
        vals = [client_id]
        if broker_id is not None:
            sql += " AND broker_id = ?"
            vals.append(broker_id)
        cur = conn.execute(sql, vals)
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def create_template(broker_id, name, content, path=None):
    tpl_id = "tpl:" + uuid.uuid4().hex[:12]
    now = _now()
    with closing(connect(path)) as conn:
        conn.execute(
            "INSERT INTO templates (id, broker_id, name, content, created_at,"
            " updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (tpl_id, broker_id, name, content, now, now),
        )
        conn.commit()
        conn.close()
        return tpl_id


def list_templates(broker_id, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM templates WHERE broker_id = ? ORDER BY created_at ASC",
            (broker_id,),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def get_template(tpl_id, broker_id=None, path=None):
    """Read a template only for its owner."""
    if broker_id is None:
        return None
    with closing(connect(path)) as conn:
        sql, vals = "SELECT * FROM templates WHERE id = ? AND broker_id = ?", [tpl_id, broker_id]
        row = conn.execute(sql, vals).fetchone()
        conn.close()
        return dict(row) if row else None


def delete_template(tpl_id, broker_id=None, path=None):
    """Delete a template only for its owner."""
    if broker_id is None:
        return False
    with closing(connect(path)) as conn:
        sql, vals = "DELETE FROM templates WHERE id = ? AND broker_id = ?", [tpl_id, broker_id]
        cur = conn.execute(sql, vals)
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def update_template(tpl_id, broker_id, name, content, path=None):
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "UPDATE templates SET name = ?, content = ?, updated_at = ?"
            " WHERE id = ? AND broker_id = ?",
            (name, content, _now(), tpl_id, broker_id),
        )
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def count_templates(broker_id, path=None):
    with closing(connect(path)) as conn:
        count = conn.execute("SELECT COUNT(*) FROM templates WHERE broker_id = ?",
                             (broker_id,)).fetchone()[0]
        conn.close()
        return count


# statuses that mean the client no longer needs follow-up
CLOSED_CLIENT_STATUSES = ("rented", "cancelled", "closed")


def followup_clients(broker_id, quiet_days=5, limit=10, path=None):
    """Open clients needing attention: urgency 'urgent', or not updated
    for more than `quiet_days` days. Urgent first, then longest quiet."""
    cutoff = _now() - quiet_days * 86400
    ph = ", ".join("?" for _ in CLOSED_CLIENT_STATUSES)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM clients WHERE broker_id = ?"
            f" AND status NOT IN ({ph})"
            " AND (urgency = 'urgent' OR updated_at < ?)"
            " ORDER BY CASE urgency WHEN 'urgent' THEN 0 ELSE 1 END,"
            " updated_at ASC LIMIT ?",
            (broker_id, *CLOSED_CLIENT_STATUSES, cutoff, limit),
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            out.append(_decode_client(r))
        return out
