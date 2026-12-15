"""Deals / commission."""
import sqlite3
from contextlib import closing
from .core import connect, _now
from .listings import get_listing
from .clients import list_clients
import uuid

from .validate import to_epoch, commission_money, client_money
from .validate import FieldError
import json
import time
import datetime as _dt
import logging
from . import vntime
from . import pair_events
from .gate import usable_listing


class DealConflictError(RuntimeError):
    """A deal exists but cannot be changed by its broker right now."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


_EDIT_GUARDS = "paid = 0 AND bill_sent_at IS NULL"
_OWNERSHIP_GUARD = "broker_id = ?"
log = logging.getLogger(__name__)


def offer_deal_after_status(broker_id, new_status, result_kind):
    from . import gate
    return (result_kind == "changed" and new_status == "rented" and
            gate.requires_tier_readonly(broker_id, "commission"))


def _deal_fee(deal, commission_vnd=None):
    """The fee stored on the deal (DEAL30): one rule in db.deal_source, never commission x a global rate."""
    from .deal_source import deal_fee_vnd
    return deal_fee_vnd(deal, commission_vnd)


def _snapshot(row):
    return json.dumps(dict(row), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def _audit_value(field, value):
    """Stable textual audit representation; money is always whole VND."""
    if field == "commission_vnd" and value is not None:
        return str(int(value))
    return str(value)


def _audit(conn, *, deal_id, broker_id, action, field, old_value, new_value,
           fee_old, fee_new, actor_id, source, snapshot, at, fee_rate=None):
    from core import config
    conn.execute(
        "INSERT INTO deal_audit (id, deal_id, broker_id, action, field, "
        "old_value, new_value, fee_old, fee_new, fee_rate, actor_id, source, "
        "snapshot, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        ("dlog:" + uuid.uuid4().hex[:12], deal_id, broker_id, action, field,
         old_value, new_value, fee_old, fee_new,
         config.PLATFORM_FEE_RATE if fee_rate is None else fee_rate,
         actor_id, source, snapshot, at),
    )



def count_listings_created(broker_id, start_ts, end_ts, path=None):
    with closing(connect(path)) as conn:
        n = conn.execute(
            "SELECT COUNT(*) c FROM tg_listings WHERE broker_id = ?"
            " AND status != 'draft' AND created_at >= ? AND created_at < ?",
            (broker_id, start_ts, end_ts),
        ).fetchone()["c"]
        conn.close()
        return n


def deals_closed_between(broker_id, start_ts, end_ts, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM deals WHERE broker_id = ?"
            " AND closed_at >= ? AND closed_at < ? ORDER BY closed_at DESC",
            (broker_id, start_ts, end_ts),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


# A second deal for the same broker, client and listing inside this window is
# a double submit; after it, a renewal or a new lease is a real deal (owner 17/10).
DUPLICATE_DEAL_WINDOW_S = 30 * 86400


def commission_optional(path=None):
    """NOCOMM 13/12: True while the fee is on rent - a deal may be saved without a commission amount."""
    from .deal_source import fee_basis
    return fee_basis(path) == "rent"


def deal_field_values(commission_vnd, closed_at=None):
    """Validate and normalise the typed deal fields (bot and web, RD).

    Runs before any client lookup so a bad amount or date is always the
    first refusal, whichever side the deal comes from.  Returns
    ``(commission_vnd, closed_at)`` or raises ``FieldError``."""
    # "15tr5" goes through the same money reader as the bot's commission step
    # NOCOMM 13/12 (Khanh «Bỏ hỏi hoa hồng đi»): with the fee on rent (TRUENEST_FEE_ON_RENT) the commission is
    # optional - the bot no longer asks it, the mini app keeps the field as «không bắt buộc». Switch off: required.
    commission_vnd = commission_money(commission_vnd, optional=commission_optional())
    closed_at = to_epoch(closed_at, "closed_at")
    # Deals are dated in Vietnam wall time.  A time later today is valid;
    # only a *future Vietnam date* is refused.
    if closed_at is not None and vntime.from_ts(closed_at).date() > vntime.today():
        raise FieldError("closed_at", "too_far")
    return commission_vnd, closed_at


EXTRA_FIELDS = ("rent_price_vnd", "move_in_date", "lease_months")
LEASE_MONTHS_MAX = 60


def deal_extra_value(field, value):
    """V3-API5: validate one record-only deal field (rent price, move-in date, lease length).

    These three never enter the platform-fee rule (db.deal_source); None/"" = not given."""
    if value is None or value == "":
        return None
    if field == "rent_price_vnd":
        return int(client_money(value, field))
    if field == "move_in_date":
        if (not isinstance(value, str) or len(value) != 10
                or value[4] != "-" or value[7] != "-"):
            raise FieldError(field, "bad_date")
        try:
            day = _dt.date.fromisoformat(value)
        except ValueError:
            raise FieldError(field, "bad_date") from None
        today = vntime.today()
        try:
            limit = today.replace(year=today.year + 2)
        except ValueError:
            limit = today.replace(year=today.year + 2, day=28)
        if day.year < 2000 or day > limit:
            raise FieldError(field, "too_far")
        return value
    if field == "lease_months":
        if isinstance(value, bool):
            raise FieldError(field, "not_a_number")
        if isinstance(value, str) and value.strip().isdigit():
            value = int(value.strip())
        if not isinstance(value, int):
            raise FieldError(field, "not_a_number")
        if not 1 <= value <= LEASE_MONTHS_MAX:
            raise FieldError(field, "out_of_range")
        return value
    raise FieldError(field, "unknown_field")


def create_deal(broker_id, client_id=None, client_name="", listing_id=None,
                commission_vnd=None, closed_at=None, notes="", path=None,
                return_result=False, rent_price_vnd=None, move_in_date=None,
                lease_months=None):
    now = _now()
    commission_vnd, closed_at = deal_field_values(commission_vnd, closed_at)
    rent_price_vnd = deal_extra_value("rent_price_vnd", rent_price_vnd)
    move_in_date = deal_extra_value("move_in_date", move_in_date)
    lease_months = deal_extra_value("lease_months", lease_months)
    from .deal_source import fee_terms
    terms = fee_terms(broker_id, client_id, listing_id, commission_vnd, path=path,
                      rent_price_vnd=rent_price_vnd, lease_months=lease_months)
    if terms.get("needs_rent"):
        raise FieldError("rent_price_vnd", "required")      # FEERENT: a charged deal needs a rent to base the fee on
    with closing(connect(path)) as conn:
        # Serialize the ownership/dedup check with the insert.  This protects
        # against both forged callers and two rapid commission submissions.
        conn.execute("BEGIN IMMEDIATE")
        if client_id:
            owned = conn.execute(
                "SELECT 1 FROM clients WHERE id = ? AND broker_id = ?",
                (client_id, broker_id),
            ).fetchone()
            if not owned:
                conn.rollback()
                conn.close()
                raise LookupError("client_not_found")
        if client_id and listing_id:
            duplicate = conn.execute(
                "SELECT 1 FROM deals WHERE broker_id = ? AND client_id = ?"
                " AND listing_id = ? AND created_at > ? LIMIT 1",
                (broker_id, client_id, listing_id,
                 now - DUPLICATE_DEAL_WINDOW_S),
            ).fetchone()
            if duplicate:
                conn.rollback()
                conn.close()
                return ({"deal_id": None, "listing_rented": False,
                         "listing_transition_failed": False}
                        if return_result else None)
        deal_id = "deal:" + uuid.uuid4().hex[:12]
        conn.execute(
            "INSERT INTO deals (id, broker_id, client_id, client_name, listing_id,"
            " commission_vnd, closed_at, notes, created_at, updated_at,"
            " source, renter_request_id, viewing_id, fee_rate, fee_vnd, fee_reason,"
            " rent_price_vnd, move_in_date, lease_months, fee_shadow_vnd,"
            " fee_basis, fee_base_vnd, fee_base_source, fee_floor_vnd, fee_cap_vnd,"
            " fee_short_months, fee_round_vnd, fee_max_share, fee_full_months)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (deal_id, broker_id, client_id, client_name, listing_id,
             commission_vnd, closed_at or now, notes, now, now,
             terms["source"], terms["renter_request_id"], terms["viewing_id"],
             terms["fee_rate"], terms["fee_vnd"], terms["fee_reason"],
             rent_price_vnd, move_in_date, lease_months, terms.get("fee_shadow_vnd", 0),
             terms.get("fee_basis"), terms.get("fee_base_vnd"), terms.get("fee_base_source"),
             terms.get("fee_floor_vnd"), terms.get("fee_cap_vnd"),
             terms.get("fee_short_months"), terms.get("fee_round_vnd"), terms.get("fee_max_share"),
             terms.get("fee_full_months")),
        )
        price_cut_possible = False
        if terms["source"] == "truenest" and listing_id:
            try:                              # FEERENT 3: cheap pre-check on this connection, no new one
                from . import deal_price_flags
                price_cut_possible = deal_price_flags.may_have_cut(conn, listing_id)
            except Exception:
                price_cut_possible = True
        conn.commit()
        conn.close()
        if price_cut_possible:
            try:                              # FEERENT 3: flag a price cut made after the renter opened the home
                from . import deal_price_flags
                deal_price_flags.check_deal(deal_id, path=path)
            except Exception:
                log.exception("deal price flag failed for %s", deal_id)
        listing_rented = False
        listing_transition_failed = False
        owner_asked_text = None
        if listing_id:
            try:
                # Preserve the exact broker/web Rented-button rule, including
                # its optional DB path for isolated deal transactions.
                from .listing_rules import change_listing_status
                result = change_listing_status(
                    broker_id, listing_id, "rented", source="deal", path=path)
                listing_rented = bool(result.get("ok") and
                                      result.get("kind") == "changed")
                if result.get("kind") == "not_found":
                    # XRENTCONFIRM: another broker's listing is never moved by this report; its owner is asked.
                    from .xbroker_rent import report_rented
                    asked = report_rented(broker_id, listing_id, source="deal", path=path)
                    owner_asked_text = asked.get("text_vi")
            except Exception:
                # The deal is durable; record_deal must still finish.
                log.exception("listing rental transition failed for %s", listing_id)
                listing_transition_failed = True
        pair_events.on_deal_created_own(broker_id, client_id, listing_id, deal_id, listing_rented, now, path)
        from . import deal_renewal               # FEERENEW: the renewal question ~7 days before the lease ends
        deal_renewal.schedule(deal_id, path)
        if return_result:
            return {"deal_id": deal_id, "listing_rented": listing_rented,
                    "listing_transition_failed": listing_transition_failed,
                    "owner_asked_text": owner_asked_text}
        return deal_id


def _month_bounds(month=None):
    """Vietnam-calendar bounds and canonical ``YYYY-MM`` for a month."""
    if month is None:
        wall = vntime.now()
        year, number = wall.year, wall.month
    else:
        try:
            year, number = (int(part) for part in month.split("-"))
            _dt.datetime(year, number, 1)
        except (AttributeError, TypeError, ValueError):
            raise ValueError("bad_month") from None
    start_wall = _dt.datetime(year, number, 1)
    end_wall = (_dt.datetime(year + 1, 1, 1) if number == 12
                else _dt.datetime(year, number + 1, 1))
    return f"{year:04d}-{number:02d}", vntime.to_ts(start_wall), vntime.to_ts(end_wall)


def month_summary(broker_id, month=None, path=None):
    """Commission and platform-fee totals for one Vietnam calendar month."""
    from . import gate

    label, start, end = _month_bounds(month)
    deals = list_deals(broker_id, start, end, limit=10000, path=path)
    total = sum(int(deal.get("commission_vnd") or 0) for deal in deals)
    fee_paid = sum(_deal_fee(deal)
                   for deal in deals
                   if deal.get("paid") and not gate.deal_fee_waived(deal, path=path))
    fee_owed = sum(_deal_fee(deal)
                   for deal in deals if gate.fee_owed_for_deal(deal, path=path))
    return {"month": label, "start": start, "end": end,
            "total_commission_vnd": total, "fee_paid_vnd": fee_paid,
            "fee_owed_vnd": fee_owed, "count": len(deals), "deals": deals}


def get_deal(deal_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT * FROM deals WHERE id = ?", (deal_id,)
        ).fetchone()
        conn.close()
        return dict(row) if row else None


def list_deals(broker_id, start_ts=None, end_ts=None, limit=100, path=None):
    with closing(connect(path)) as conn:
        conds = ["broker_id = ?"]
        vals = [broker_id]
        if start_ts is not None:
            conds.append("closed_at >= ?")
            vals.append(start_ts)
        if end_ts is not None:
            conds.append("closed_at < ?")
            vals.append(end_ts)
        rows = conn.execute(
            "SELECT * FROM deals WHERE " + " AND ".join(conds) +
            " ORDER BY closed_at DESC LIMIT ?",
            (*vals, limit),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def deal_month_summaries(broker_id, start_ts, end_ts, path=None):
    """Paid and owed commission totals grouped by Vietnam calendar month."""
    from . import gate

    first = vntime.from_ts(start_ts)
    last = vntime.from_ts(end_ts - 1)
    rows = []
    year, number = first.year, first.month
    while (year, number) <= (last.year, last.month):
        summary = month_summary(broker_id, f"{year:04d}-{number:02d}", path=path)
        deals = summary["deals"]
        # LO2RED: "paid_*" = the deals GET /api/deals?month= lists under "closed" (gate.deal_counts_as_settled), so
        # a no-fee deal settled by COMMREC 29/11 (own client / fee switch off) is counted here too, as on that list.
        settled = [d for d in deals if gate.deal_counts_as_settled(d, path=path)]
        rows.append({"month": summary["month"],
                     "paid_count": len(settled),
                     "paid_commission_vnd": sum(d.get("commission_vnd") or 0 for d in settled),
                     "owed_count": sum(gate.fee_owed_for_deal(d, path=path) for d in deals),
                     "owed_commission_vnd": sum(d.get("commission_vnd") or 0 for d in deals
                                                if gate.fee_owed_for_deal(d, path=path)),
                     "total_commission_vnd": summary["total_commission_vnd"],
                     "fee_paid_vnd": summary["fee_paid_vnd"],
                     "fee_owed_vnd": summary["fee_owed_vnd"]})
        number += 1
        if number == 13:
            year, number = year + 1, 1
    return rows


def deal_listing_label(broker_id, deal):
    """Owned live-listing label only; foreign/deleted IDs never leak names."""
    listing_id = deal.get("listing_id") if deal else None
    listing = usable_listing(broker_id, listing_id) if listing_id else None
    if not listing:
        return ""
    from .listing_rules import listing_display_name
    return listing_display_name(listing.get("parsed") or {})


def delete_deal(deal_id, path=None):
    with closing(connect(path)) as conn:
        cur = conn.execute("DELETE FROM deals WHERE id = ?", (deal_id,))
        conn.commit()
        conn.close()
    if cur.rowcount > 0:
        from . import deal_renewal               # RENEWMG: a deleted deal keeps no reminder
        deal_renewal.cancel_reminders(deal_id, path)
    return cur.rowcount > 0


def _refusal_after_guard(conn, deal_id, broker_id):
    """Distinguish a concurrent lock from a missing/foreign deal."""
    row = conn.execute(
        "SELECT paid, bill_sent_at FROM deals WHERE id = ? AND " + _OWNERSHIP_GUARD,
        (deal_id, broker_id),
    ).fetchone()
    if not row:
        return None
    if row["paid"]:
        raise DealConflictError("deal_paid")
    if row["bill_sent_at"] is not None:
        raise DealConflictError("bill_pending")
    # The guarded write lost a race.  Re-read once more with the same policy.
    # A caller can safely retry; do not claim an edit that did not happen.
    return None


def update_deal(deal_id, broker_id, actor_id, source, commission_vnd=None,
                closed_at=None, notes=None, path=None, rent_price_vnd=None,
                move_in_date=None, lease_months=None):
    """Edit mutable deal fields and append one audit row per changed field."""
    supplied = {
        "commission_vnd": commission_vnd,
        "closed_at": closed_at,
        "notes": notes,
        "rent_price_vnd": deal_extra_value("rent_price_vnd", rent_price_vnd),
        "move_in_date": deal_extra_value("move_in_date", move_in_date),
        "lease_months": deal_extra_value("lease_months", lease_months),
    }
    if commission_vnd is not None:
        supplied["commission_vnd"] = commission_money(commission_vnd)
    if closed_at is not None:
        supplied["closed_at"] = to_epoch(closed_at, "closed_at")
        if supplied["closed_at"] > time.time():
            raise FieldError("closed_at", "too_far")
    now = _now()
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        old = conn.execute(
            "SELECT * FROM deals WHERE id = ? AND " + _OWNERSHIP_GUARD,
            (deal_id, broker_id),
        ).fetchone()
        if not old:
            conn.rollback()
            return None
        changed = [field for field, value in supplied.items()
                   if value is not None and value != old[field]]
        if not changed:
            if old["paid"]:
                conn.rollback()
                raise DealConflictError("deal_paid")
            if old["bill_sent_at"] is not None:
                conn.rollback()
                raise DealConflictError("bill_pending")
            conn.commit()
            return {"changed": [], "deal": dict(old)}
        values = [supplied[field] for field in changed]
        sets = [f"{field} = ?" for field in changed]
        is_rent = old["fee_basis"] == "rent"
        fee_changing = False
        frozen = {}
        if is_rent and old["source"] == "truenest" and old["fee_reason"] in ("charged", "pilot") and (
                "lease_months" in changed or ("rent_price_vnd" in changed and old["fee_base_source"] in ("declared", "missing"))):
            # FEERENT 11/12: recompute from the numbers frozen on the deal (rate, floor, cap); the commission never matters.
            from .deal_source import FULL_LEASE_MONTHS, declared_base, recompute_rent_fee
            lease = supplied["lease_months"] if "lease_months" in changed else old["lease_months"]
            base = old["fee_base_vnd"]
            if "rent_price_vnd" in changed and old["fee_base_source"] in ("declared", "missing"):
                client = old["client_id"]
                new_base = declared_base(supplied["rent_price_vnd"], client, path)
                if new_base > 0:
                    base = new_base
                    sets.extend(["fee_base_vnd = ?", "fee_base_source = ?"])
                    values.extend([new_base, "declared"])
                    if old["fee_floor_vnd"] is None:        # a "missing" pilot deal had no numbers frozen
                        from . import settings as _st
                        frozen = {"fee_rate": float(_st.get("TRUENEST_FEE_RATE", path)),
                                  "fee_floor_vnd": int(_st.get("TRUENEST_FEE_FLOOR_VND", path)),
                                  "fee_cap_vnd": int(_st.get("TRUENEST_FEE_CAP_VND", path)),
                                  "fee_short_months": int(_st.get("TRUENEST_FEE_SHORT_LEASE_MONTHS", path)),
                                  "fee_round_vnd": int(_st.get("TRUENEST_FEE_ROUND_VND", path)),
                                  "fee_max_share": float(_st.get("TRUENEST_FEE_MAX_SHARE", path)),
                                  "fee_full_months": FULL_LEASE_MONTHS}
                        for col, val in frozen.items():
                            sets.append(f"{col} = ?")
                            values.append(val)
            if base:
                probe = dict(old)
                probe.update(frozen)
                fee = recompute_rent_fee(probe, lease, base)
                sets.append("fee_vnd = ?" if old["fee_reason"] == "charged" else "fee_shadow_vnd = ?")
                values.append(fee)
                fee_changing = True
        if is_rent:
            pass                                    # a rent-basis fee ignores the commission
        elif "commission_vnd" in changed and old["fee_reason"] == "charged":
            # DEAL30 D2: a charged deal keeps the rate it was recorded with.
            sets.append("fee_vnd = ?")
            values.append(_deal_fee(dict(old), supplied["commission_vnd"]))
        if (not is_rent) and "commission_vnd" in changed and old["fee_reason"] == "pilot" and old["source"] == "truenest":
            # COMMREC 29/11: the admin-only "fee it would have owed" follows the edited commission.
            from .deal_source import shadow_fee_vnd
            sets.append("fee_shadow_vnd = ?")
            values.append(shadow_fee_vnd(supplied["commission_vnd"], path))
        cur = conn.execute(
            "UPDATE deals SET " + ", ".join(sets)
            + ", updated_at = ? WHERE id = ? AND " + _OWNERSHIP_GUARD + " AND " + _EDIT_GUARDS,
            (*values, now, deal_id, broker_id),
        )
        if cur.rowcount == 0:
            result = _refusal_after_guard(conn, deal_id, broker_id)
            conn.rollback()
            return result
        new = conn.execute("SELECT * FROM deals WHERE id = ?", (deal_id,)).fetchone()
        snapshot = _snapshot(old)
        for field in changed:
            if (field == "commission_vnd" and not is_rent) or (
                    fee_changing and field in ("lease_months", "rent_price_vnd")):
                fee_old = (old["fee_shadow_vnd"] if is_rent and old["fee_reason"] == "pilot" else _deal_fee(dict(old)))
                fee_new = (new["fee_shadow_vnd"] if is_rent and new["fee_reason"] == "pilot" else _deal_fee(dict(new)))
            else:
                fee_old = fee_new = None
            _audit(conn, deal_id=deal_id, broker_id=broker_id, action="edit",
                   field=field, old_value=_audit_value(field, old[field]),
                   new_value=_audit_value(field, new[field]),
                   fee_old=fee_old, fee_new=fee_new, actor_id=actor_id,
                   source=source, snapshot=snapshot, at=now,
                   fee_rate=new["fee_rate"])
        conn.commit()
        from . import deal_renewal               # FEERENEW: an unsent renewal question follows the new dates
        deal_renewal.schedule(deal_id, path)
        return {"changed": changed, "deal": dict(new)}


def cancel_deal(deal_id, broker_id, actor_id, source, *, path=None):
    """Delete an unlocked deal while retaining its complete audit snapshot."""
    now = _now()
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        old = conn.execute(
            "SELECT * FROM deals WHERE id = ? AND " + _OWNERSHIP_GUARD,
            (deal_id, broker_id),
        ).fetchone()
        if not old:
            conn.rollback()
            return None
        snapshot = _snapshot(old)
        cur = conn.execute(
            "DELETE FROM deals WHERE id = ? AND " + _OWNERSHIP_GUARD + " AND " + _EDIT_GUARDS,
            (deal_id, broker_id),
        )
        if cur.rowcount == 0:
            result = _refusal_after_guard(conn, deal_id, broker_id)
            conn.rollback()
            return result
        _audit(conn, deal_id=deal_id, broker_id=broker_id, action="delete",
               field="*", old_value=snapshot, new_value="",
               fee_old=_deal_fee(dict(old)), fee_new=0,
               actor_id=actor_id, source=source, snapshot=snapshot, at=now,
               fee_rate=old["fee_rate"])
        pair_events.on_deal_cancelled(conn, broker_id, old["client_id"], old["listing_id"], deal_id, now)
        conn.commit()
    from . import deal_renewal                   # RENEWMG: a cancelled deal keeps no reminder
    deal_renewal.cancel_reminders(deal_id, path)
    return True


# FLOWFIX-D F15 (Khanh 29/11): a deal pushes its listing to "rented" (record_deal, source "deal").  Deleting
# that deal must ask "reopen this home?"; the state before the deal is read from tg_events (no new column).
_REOPEN_STATUSES = ("submitted", "negotiating", "deposited", "uncertain")
REOPEN_TEXT_VI = "Căn {label} đang được đánh dấu «Đã thuê» theo giao dịch vừa xóa. {Pn} muốn chuyển căn này về «Còn trống» không?"
REOPEN_FREE_VI = "Chuyển về còn trống"
REOPEN_KEEP_VI = "Giữ trạng thái đã thuê"
REOPEN_DONE_FREE_VI = "Đã chuyển căn về «Còn trống» ✓"
REOPEN_DONE_KEEP_VI = "Đã giữ trạng thái «Đã thuê» ✓"
REOPEN_STALE_VI = "Trạng thái căn đã thay đổi. Câu hỏi này không còn hiệu lực."


def _deal_rented_event(conn, broker_id, listing_id, deal_created_at=None):
    """(listing row, last "-> rented" event) when the listing is still rented, owned, has no other deal and
    that last rented change was made by a deal (not before the deal, not by the broker); else None."""
    listing = conn.execute("SELECT status, broker_id FROM tg_listings WHERE id = ?", (listing_id,)).fetchone()
    if not listing or listing["broker_id"] != broker_id or listing["status"] != "rented":
        return None
    if conn.execute("SELECT 1 FROM deals WHERE listing_id = ? LIMIT 1", (listing_id,)).fetchone():
        return None
    event = conn.execute(
        "SELECT old_status, changed_by, created_at FROM tg_events WHERE listing_id = ? AND new_status = 'rented'"
        " ORDER BY id DESC LIMIT 1", (listing_id,)).fetchone()
    if not event or event["changed_by"] != "deal":
        return None
    if deal_created_at is not None and event["created_at"] < float(deal_created_at) - 2:
        return None
    return listing, event


def reopen_text_vi(broker_id, label, path=None):
    """F15 question in the broker's own address word (FINAL345: no pronoun written into the copy)."""
    from db.brokers import broker_pronoun
    return REOPEN_TEXT_VI.format(label=label, Pn=broker_pronoun(broker_id, path=path).capitalize())


def reopen_question_after_delete(broker_id, deal, path=None):
    """F15: after a deal is deleted, {"listing_id", "prior_status"} when the home it forced to rented should be
    asked "reopen?"; None when the home was already rented before the deal, or the broker changed it since."""
    listing_id = (deal or {}).get("listing_id")
    if not listing_id:
        return None
    with closing(connect(path)) as conn:
        found = _deal_rented_event(conn, broker_id, listing_id, (deal or {}).get("created_at"))
    if not found:
        return None
    prior = found[1]["old_status"]
    label = deal_listing_label(broker_id, deal) or "căn này"
    return {"listing_id": listing_id, "prior_status": prior if prior in _REOPEN_STATUSES else "submitted",
            "label": label, "text_vi": reopen_text_vi(broker_id, label, path=path),
            "free_vi": REOPEN_FREE_VI, "keep_vi": REOPEN_KEEP_VI}


def answer_reopen_after_delete(broker_id, listing_id, choice, *, source, path=None):
    """F15: the broker's answer. choice "free" puts the home back to its state before the deleted deal,
    "rented" keeps it rented.  A repeat tap, or a home that changed since, is kind "stale" (nothing written)."""
    if choice not in ("free", "rented"):
        return {"ok": False, "kind": "bad_choice"}
    with closing(connect(path)) as conn:
        found = _deal_rented_event(conn, broker_id, listing_id)
    if not found:
        return {"ok": False, "kind": "stale"}
    if choice == "rented":
        return {"ok": True, "kind": "kept", "status": "rented"}
    from .listing_rules import change_listing_status
    prior = found[1]["old_status"]
    prior = prior if prior in _REOPEN_STATUSES else "submitted"
    result = change_listing_status(broker_id, listing_id, prior, source=source, path=path)
    if not result.get("ok"):
        return {"ok": False, "kind": result.get("kind") or "failed"}
    return {"ok": True, "kind": "reopened", "status": (get_listing(listing_id, path=path) or {}).get("status", prior)}


def audit_for_admin(since, broker_id=None, path=None):
    """Append-only deal changes since an epoch, newest first."""
    with closing(connect(path)) as conn:
        if broker_id is None:
            rows = conn.execute(
                "SELECT * FROM deal_audit WHERE at >= ? ORDER BY at DESC, id DESC",
                (since,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM deal_audit WHERE at >= ? AND broker_id = ? "
                "ORDER BY at DESC, id DESC",
                (since, broker_id),
            ).fetchall()
        return [dict(row) for row in rows]


def unpaid_deals(broker_id, path=None, missing_table_ok=False):
    """Unpaid deals (công nợ) for a broker, oldest first.

    Only deals with a positive commission count — zero/None commissions
    are not debts.
    missing_table_ok=True (R14, DEBTPHOTO bill offer): a database without the deals table reads as "no debt"
    instead of raising; the default keeps the old behaviour for every other caller.
    """
    from . import gate

    with closing(connect(path)) as conn:
        try:
            rows = conn.execute(
                "SELECT * FROM deals WHERE broker_id = ? AND paid = 0"
                " AND commission_vnd > 0 ORDER BY closed_at ASC, id ASC",
                (broker_id,),
            ).fetchall()
        except sqlite3.OperationalError as exc:
            if missing_table_ok and "no such table" in str(exc).lower():
                return []
            raise
        conn.close()
        return [deal for deal in (dict(r) for r in rows)
                if gate.fee_owed_for_deal(deal, path=path)]


DEBT_GRACE_DAYS = 7      # default; the live value is debt_grace_days() (setting DEBT_GRACE_DAYS)


def debt_grace_days(path=None):
    """Whole days a fee may stay unpaid before it counts as overdue (admin setting, 3-30, default 7)."""
    from . import settings
    return int(settings.get("DEBT_GRACE_DAYS", path=path))


def debt_gate_enabled(path=None):
    """ADMINSETTINGS switch DEBTGATE_ENABLED (default on). Off = nobody is stopped for debt; the debt itself is untouched."""
    from . import settings
    return bool(settings.get("DEBTGATE_ENABLED", path=path))


def overdue_fees(broker_id, now=None, path=None):
    """DEBTGATE (Khanh 01/12/2026): the platform fees a broker still owes MORE THAN 7 whole days after the deal closed.

    Returns {"count", "total_vnd", "oldest_overdue_days", "deal_ids"}; count 0 when nothing is overdue.
    "oldest_overdue_days" = whole days of the oldest fee PAST the 7-day mark. A fee whose bill waits for review is
    still overdue (it still blocks); only approval (paid) ends it."""
    from .deal_source import deal_fee_vnd
    now = time.time() if now is None else now
    grace = debt_grace_days(path)
    ids, total, oldest = [], 0, 0
    for deal in unpaid_deals(broker_id, path=path, missing_table_ok=True):
        closed = deal.get("closed_at")
        if closed is None:
            continue
        days = int((now - float(closed)) // 86400)
        if days <= grace:
            continue
        ids.append(deal["id"])
        total += int(deal_fee_vnd(deal))
        oldest = max(oldest, days - grace)
    return {"count": len(ids), "total_vnd": total, "oldest_overdue_days": oldest, "deal_ids": ids}


def payable_fees(broker_id, now=None, path=None):
    """PRIVACYBILL (Khanh 04/12/2026, option A): every unpaid platform fee, overdue or not: what /v3/pay lists and
    what one bill photo pays. Same shape as overdue_fees plus "overdue_count" (fees past the 7-day mark, the ones
    that block publishing). The publish block itself still reads overdue_fees only."""
    from .deal_source import deal_fee_vnd
    now = time.time() if now is None else now
    grace = debt_grace_days(path)
    ids, total, oldest, overdue = [], 0, 0, 0
    for deal in unpaid_deals(broker_id, path=path, missing_table_ok=True):
        ids.append(deal["id"])
        total += int(deal_fee_vnd(deal))
        closed = deal.get("closed_at")
        days = int((now - float(closed)) // 86400) if closed is not None else 0
        if closed is not None and days > grace:
            overdue += 1
            oldest = max(oldest, days - grace)
    return {"count": len(ids), "total_vnd": total, "oldest_overdue_days": oldest, "deal_ids": ids,
            "overdue_count": overdue}


def has_unpaid_debt(broker_id, path=None):
    """True if the broker has any unpaid deal (công nợ)."""
    return bool(unpaid_deals(broker_id, path=path))


def mark_deal_paid(deal_id, path=None, expected_sent_at=None):
    """Mark a deal as paid. Returns True if a row was updated."""
    from . import bill_groups

    with closing(connect(path)) as conn:
        sent_guard = "" if expected_sent_at is None else " AND bill_sent_at = ?"
        args = [_now(), deal_id]
        if expected_sent_at is not None:
            args.append(expected_sent_at)
        cur = conn.execute(
            "UPDATE deals SET paid = 1, updated_at = ? WHERE id = ? AND paid = 0" + sent_guard,
            args,
        )
        if cur.rowcount == 1 and bill_groups.open_group_for_deal(deal_id, conn=conn):
            conn.rollback()
            return False
        conn.commit()
        conn.close()
        return cur.rowcount > 0


def set_deal_bill_sent(deal_id, sent_at=None, path=None):
    """Lock an unpaid deal after its receipt reaches the admin."""
    from . import bill_groups

    return bill_groups.set_single_sent(
        deal_id, sent_at if sent_at is not None else _now(), path=path)


def clear_deal_bill_sent(deal_id, path=None):
    """Unlock a receipt rejected by the admin."""
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "UPDATE deals SET bill_sent_at = NULL, updated_at = ? "
            "WHERE id = ? AND paid = 0",
            (_now(), deal_id),
        )
        conn.commit()
        return cur.rowcount > 0


def deal_exists(broker_id, client_id, listing_id, path=None):
    """Already recorded a deal for this client+listing pair?"""
    with closing(connect(path)) as conn:
        n = conn.execute(
            "SELECT COUNT(*) c FROM deals WHERE broker_id = ? AND client_id = ?"
            " AND listing_id = ?",
            (broker_id, client_id, listing_id),
        ).fetchone()["c"]
        conn.close()
        return n > 0


def recent_duplicate_deal_id(broker_id, client_id, listing_id, path=None):
    """The duplicate that would block a new deal, if any."""
    if not client_id or not listing_id:
        return None
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT id FROM deals WHERE broker_id=? AND client_id=? AND listing_id=?"
            " AND created_at > ? ORDER BY created_at DESC LIMIT 1",
            (broker_id, client_id, listing_id, _now() - DUPLICATE_DEAL_WINDOW_S),
        ).fetchone()
        return row["id"] if row else None


# BWFIX2 A (broker-walk 28/11, kịch bản 21): a listing the broker just marked rented is the deal he wants to
# write.  The clients that were sent it, viewed it, chose it or have a viewing on it are the candidates.
JUST_RENTED_WINDOW_S = 14 * 86400


def client_listing_links(client, path=None):
    """{listing_id: last touch ts} for one client: sent, viewed, chosen and viewing listings."""
    links = {}

    def touch(lid, ts):
        if lid:
            links[lid] = max(links.get(lid, 0), float(ts or 0))

    for s in client.get("sent_listings") or []:
        if isinstance(s, dict):
            touch(s.get("id"), s.get("sent_at"))
        else:
            touch(s, 0)
    for lid in client.get("viewed_listings") or []:
        touch(lid if isinstance(lid, str) else (lid or {}).get("id"), 0)
    choice = client.get("client_choice")
    if isinstance(choice, str):
        try:
            choice = json.loads(choice)
        except ValueError:
            choice = {"id": choice}
    if isinstance(choice, dict):
        touch(choice.get("id"), choice.get("chosen_at"))
    from .viewings import client_viewings
    for v in client_viewings(client["id"], path=path, broker_id=client.get("broker_id")):
        for lid in v.get("listing_ids") or []:
            touch(lid, v.get("updated_at") or v.get("scheduled_at"))
    return links


def recently_rented_listing_ids(broker_id, window_s=JUST_RENTED_WINDOW_S, path=None):
    """Own listings that are rented now and were marked rented in the window, newest mark first."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT l.id, MAX(e.created_at) AS at FROM tg_listings l"
            " JOIN tg_events e ON e.listing_id = l.id AND e.new_status = 'rented'"
            " WHERE l.broker_id = ? AND l.status = 'rented' AND e.created_at > ?"
            " GROUP BY l.id ORDER BY at DESC", (broker_id, _now() - window_s)).fetchall()
    return [r["id"] for r in rows]


def suggested_deal_pairs(broker_id, path=None):
    """Candidate (client, listing) pairs for deal entry.

    First (BWFIX2 A): every listing marked rented in the last 14 days, newest first, paired with each
    client linked to it (sent / viewed / chosen / viewing), whatever the client's status (a cancelled
    client never: a deal cannot be written for him).
    Then: client with status rented/deposited/negotiating AND at least one viewed listing; the most
    recently viewed listing is paired.  Sorted: rented first, then deposited, then negotiating.
    Pairs that already have a recorded deal are skipped.
    """
    rank = {"rented": 0, "deposited": 1, "negotiating": 2}
    every = list_clients(broker_id, limit=10000, path=path)
    first, seen = [], set()
    rented_ids = recently_rented_listing_ids(broker_id, path=path)
    if rented_ids:
        links = {c["id"]: client_listing_links(c, path=path) for c in every
                 if c.get("status") != "cancelled"}
        for lid in rented_ids:
            l = get_listing(lid, path=path)
            if not l or l.get("broker_id") != broker_id:
                continue
            linked = sorted((c for c in every if lid in links.get(c["id"], {})),
                            key=lambda c: -links[c["id"]][lid])
            for c in linked:
                if deal_exists(broker_id, c["id"], lid, path=path):
                    continue
                first.append({"client": c, "listing": l, "rank": -1})
                seen.add((c["id"], lid))
    out = []
    for c in every:
        st = c.get("status")
        if st not in rank:
            continue
        viewed = c.get("viewed_listings") or []
        if not viewed:
            continue
        listing_id = viewed[-1]
        if (c["id"], listing_id) in seen:
            continue
        l = get_listing(listing_id, path=path)
        if not l or l.get("broker_id") != broker_id or l.get("status") == "deleted":
            continue
        if deal_exists(broker_id, c["id"], listing_id, path=path):
            continue
        out.append({"client": c, "listing": l, "rank": rank[st]})
    out.sort(key=lambda p: (p["rank"], -p["client"]["updated_at"]))
    return first + out
