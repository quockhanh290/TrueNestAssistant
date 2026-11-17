"""PROBE (khong phai test chap nhan): sau khi moi gioi tra loi "can khac" (review_queue.dup_new), cac duong
trong luong that co hoi lai cung cap (tin moi, tin cu) khong?  Chi ghi nhan va in ra, luon pass.
Chay: python -m pytest .coord/dupharness/probe_reask -q -s
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "dupfix"))

import db  # noqa: E402
from core import config  # noqa: E402
from dupfix_common import BROKER, H, add  # noqa: E402
from intake import review_queue  # noqa: E402
from db import listing_dupupdate as dupupdate  # noqa: E402
from listings import write_core  # noqa: E402

REPORT = []


def _fresh(monkeypatch, tmp_path, name):
    path = str(tmp_path / f"{name}.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()


def _complete(lid):
    """Fill whatever submit_listing wants so it reaches the duplicate rule instead of pending_info."""
    from db import listing_rules
    row = db.get_listing(lid)
    guesses = {"primary_phone": ["0901234567"], "bathrooms": [1], "furnishing": ["full", "fully_furnished"],
               "available_from": ["2026-12-01"], "min_lease_months": [6], "deposit_months": [1],
               "pet_policy": ["no_pets", "none", "no", "allowed", "cats_only"]}
    for m in listing_rules.missing_required_fields(row, allow_legacy_pet_friendly=True):
        field = m["field"]
        for value in guesses.get(field, []):
            try:
                cur = db.get_listing(lid)
                db.update_listing(lid, parsed={**(cur.get("parsed") or {}), field: value})
                break
            except Exception:
                continue
    left = [m["field"] for m in listing_rules.missing_required_fields(db.get_listing(lid),
                                                                       allow_legacy_pet_friendly=True)]
    REPORT.append(("_complete", "-", 0, f"still missing: {left}"))


def _pair(status="draft"):
    old = add(photos=[H["a"], H["b"]], status="submitted")
    new = add(photos=[H["a"], H["b"]], status=status)
    return old, new


def _holds(new):
    return dupupdate.list_holds_for_draft(BROKER, new)


def _answer_other(new_status):
    old, new = _pair(new_status)
    hold = review_queue.notice_duplicate(BROKER, new)
    assert hold, "precondition: the first question is asked"
    done = review_queue.dup_new(BROKER, hold["token"], source="bot")
    assert done.get("ok"), done
    assert [h["status"] for h in _holds(new)] == ["answered"], _holds(new)
    return old, new


def _scenario(monkeypatch, tmp_path, name, new_status, act):
    _fresh(monkeypatch, tmp_path, name)
    old, new = _answer_other(new_status)
    before = len(_holds(new))
    note = act(old, new)
    after = len(_holds(new))
    REPORT.append((name, new_status, after - before, note))


def test_probe_reask(monkeypatch, tmp_path):
    # control: the raw rule, as the earlier measurement did
    def raw(old, new):
        row = db.get_listing(new)
        got = db.find_duplicate_listing(BROKER, parsed=row["parsed"], raw_text=row["raw_text"],
                                        photo_hashes=db.listing_hash_groups(row), exclude_id=new)
        return f"find_duplicate_listing -> {got and got['id'] == old}"

    def notice(old, new):
        return f"notice_duplicate -> {bool(review_queue.notice_duplicate(BROKER, new))}"

    def after_price(old, new):
        row = db.get_listing(new)
        db.update_listing(new, parsed={**row["parsed"], "price_vnd": 13_000_000})
        return notice(old, new)

    def after_photo(old, new):
        db.add_photo_hash(new, "https://example.com/probe/extra.jpg", H["c"])
        return notice(old, new)

    def after_old_edit(old, new):
        row = db.get_listing(old)
        db.update_listing(old, parsed={**row["parsed"], "price_vnd": 12_500_000})
        return notice(old, new)

    def find_match(old, new):
        m = review_queue._find_match(BROKER, db.get_listing(new))
        return f"_find_match -> {m and m['old_ids']}"

    def draft_match(old, new):
        m = review_queue.draft_match(BROKER, db.get_listing(new))
        return f"draft_match (Can xem) -> {m and m['old_ids']}"

    def recheck(old, new):
        db.recheck_open_duplicate_holds(new) if hasattr(db, "recheck_open_duplicate_holds") else None
        return f"recheck (chi dong cau OPEN, khong tao) + {notice(old, new)}"

    def submit_ask(old, new):
        _complete(new)
        r = write_core.submit_listing(BROKER, new, source="bot", duplicate_action="ask", check_missing=True)
        return (f"submit_listing(ask) kind={r.get('kind')} "
                f"-> {'BOT/WEB SE HOI LAI (_ask_duplicate_confirm / 409)' if r.get('kind') == 'possible_duplicate' else 'khong hoi'}"
                f"; notice={bool(r.get('duplicate_notice'))}")

    def attach(old, new):
        _complete(new)
        r = write_core.attach_photos(BROKER, new, ["probe_file_1"], source="bot")
        return (f"attach_photos kind={r.get('kind')} "
                f"-> {'BOT SE HOI LAI (feat_intake:4660)' if r.get('kind') == 'possible_duplicate' else 'khong hoi'}")

    cases = [("raw_rule_control", raw), ("notice_again", notice), ("edit_new_price+notice", after_price),
             ("add_photo_new+notice", after_photo), ("edit_old_price+notice", after_old_edit),
             ("_find_match", find_match), ("draft_match", draft_match), ("recheck_open", recheck),
             ("submit_ask", submit_ask), ("attach_photos", attach)]
    for status in ("draft", "pending_info"):
        for name, act in cases:
            _scenario(monkeypatch, tmp_path, f"{name}_{status}", status, act)
    print("\n==== PROBE REASK (new holds after the 'khac' answer) ====")
    for name, status, n, note in REPORT:
        print(f"{name:28s} status={status:12s} new_holds={n}  {note}")
