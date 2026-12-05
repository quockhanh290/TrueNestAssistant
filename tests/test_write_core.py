from contextlib import closing
import ast
import asyncio
import json
import inspect
import os
import pathlib
import re
import sqlite3
import subprocess
import sys
import tempfile
import types
import unittest
import shutil
from unittest.mock import AsyncMock, patch
import pytest


def _scan_tracked_queue_kinds(root):
    """Scan only tracked product Python files below the supplied checkout."""
    tracked = subprocess.check_output(
        ["git", "ls-files", "--", "*.py"], cwd=root, text=True
    ).splitlines()
    kinds = set()
    for rel in tracked:
        if rel.replace("\\", "/").startswith("tests/"):
            continue
        tree = ast.parse(pathlib.Path(root, rel).read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "queue_notification" and node.args
                    and isinstance(node.args[0], ast.Constant)):
                kinds.add(node.args[0].value)
    return kinds


def _scan_os_walk_queue_kinds(root):
    """The old broad scan, retained to prove the .coord fake is observable."""
    kinds = set()
    for current, _dirs, files in os.walk(root):
        for name in files:
            if not name.endswith(".py") or os.path.join("tests", "") in current:
                continue
            path = pathlib.Path(current, name)
            tree = ast.parse(path.read_text(encoding="utf-8-sig"))
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "queue_notification" and node.args
                        and isinstance(node.args[0], ast.Constant)):
                    kinds.add(node.args[0].value)
    return kinds

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.gettempdir(), "tn_write_core.db"))

import db
from intake import parser
import db.listing_rules as listing_rules
from core import config
from listings import write_core



def _old_rel(rel):
    """9bac7bc predates the package layout: topic-folder files lived at the repo root."""
    head, _, tail = rel.partition("/")
    return tail if head in ("core", "tgkit", "ai", "geo", "media", "intake", "moderation", "listings",
                            "broker_clients", "reminders", "account", "renter") else rel


_PKG_DIRS = ("core", "tgkit", "ai", "geo", "media", "intake", "moderation", "listings",
             "broker_clients", "reminders", "account", "renter")


def _old_source(rel, ref="9bac7bc"):
    """Old source of ``rel`` with its flat imports (import config, import write_core, from utils import ...) rewritten
    to the package layout; only the import lines change, so the comparison keeps its meaning."""
    root = pathlib.Path(__file__).resolve().parents[1]
    raw = subprocess.check_output(["git", "show", ref + ":" + _old_rel(rel)], cwd=root).decode("utf-8")
    home = {}
    for pkg in _PKG_DIRS:
        for f in (root / pkg).glob("*.py"):
            if f.stem != "__init__" and not (root / (f.stem + ".py")).exists():
                home.setdefault(f.stem, pkg)

    def fix(m):
        indent, kind, mod, rest = m.groups()
        if mod not in home or (kind == "import" and "," in rest):
            return m.group(0)
        if kind == "import":   # import X [as Y]  ->  from pkg import X [as Y]
            return "%sfrom %s import %s%s" % (indent, home[mod], mod, rest)
        return "%sfrom %s.%s%s" % (indent, home[mod], mod, rest)   # from X import ...  ->  from pkg.X import ...

    return re.sub(r"(?m)^([ 	]*)(import|from)[ 	]+(\w+)(?![\w.])(.*)$", fix, raw).encode("utf-8")


class TestWriteCore(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "db.sqlite")
        self.old_bot_db_path = os.environ.get("BOT_DB_PATH")
        os.environ["BOT_DB_PATH"] = self.path
        self.old_db_path = config.DB_PATH
        config.DB_PATH = self.path
        db.init_db()
        self.uid = 991001
        db.get_or_create_broker(self.uid, "writecore", "Write Core")

    def tearDown(self):
        config.DB_PATH = self.old_db_path
        if self.old_bot_db_path is None:
            os.environ.pop("BOT_DB_PATH", None)
        else:
            os.environ["BOT_DB_PATH"] = self.old_bot_db_path

    def test_schedule_fills_known_client_name_and_touches_contact(self):
        cid = db.create_client(self.uid, name="Nguyen Van A")
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("UPDATE clients SET last_contact_at = NULL WHERE id = ?", (cid,))
        # RV: every listing must be usable (an unknown id is refused) and the
        # time must be inside the shared window, so book a live listing soon.
        listing_id = db.create_listing(
            self.uid, status="submitted", parsed={"district": "Sơn Trà"})
        result = write_core.schedule_viewing(
            self.uid, client_id=cid, listing_ids=[listing_id],
            scheduled_at=__import__("time").time() + 3600)
        self.assertTrue(result["ok"])
        viewing = db.get_viewing(result["viewing_id"])
        self.assertEqual(viewing["client_name"], "Nguyen Van A")
        self.assertIsNotNone(db.get_client(cid)["last_contact_at"])

    def test_record_deal_rents_client(self):
        # DEAL30: only a TrueNest renter's deal owes a fee, so the fee-instructions flag needs one.
        from deal30_old_helpers import truenest_client
        with patch.dict(os.environ, {"TRUENEST_FEE_ENABLED": "true"}):
            cid = truenest_client(self.uid, name="A")
            return self._record_deal_rents_client(cid)

    def _record_deal_rents_client(self, cid):
        listing_id = db.create_listing(
            self.uid, status="submitted", parsed={"district": "Sơn Trà"})
        result = write_core.record_deal(
            self.uid, client_id=cid, listing_id=listing_id, commission_vnd="2tr")
        self.assertTrue(result["ok"])
        self.assertEqual(db.get_client(cid)["status"], "rented")
        self.assertTrue(result["enqueue_deal_fee_instructions"])

    def test_record_deal_duplicate_with_result_merge_is_safe(self):
        cid = db.create_client(self.uid, name="A")
        listing_id = db.create_listing(
            self.uid, status="submitted", parsed={"district": "Sơn Trà"})
        first = write_core.record_deal(
            self.uid, client_id=cid, listing_id=listing_id,
            commission_vnd="2tr")
        self.assertTrue(first["ok"])
        db.set_listing_status(listing_id, "submitted", path=self.path)
        duplicate = write_core.record_deal(
            self.uid, client_id=cid, listing_id=listing_id,
            commission_vnd="2tr")
        # write_core.py manual merge: duplicate result must expose this flag.
        self.assertEqual((duplicate["kind"], duplicate.get("listing_rented")),
                         ("duplicate_deal", False))

    def test_submit_keeps_post_generation_warning(self):
        listing_id = db.create_listing(
            self.uid, raw_text="complete", photo_file_ids=["photo"],
            parsed={"price_vnd": 15000000, "primary_phone": "0901234567",
                    "district": "Sơn Trà"})

        db.update_listing(listing_id, parsed={**db.get_listing(listing_id)["parsed"],
                                              "bedrooms": 2, "bathrooms": 1,
                                              "property_type": "apartment", "furnishing": "full",
                                              "available_from": db.vntime.today().isoformat(),
                                              "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"})

        def fails(*args, **kwargs):
            raise RuntimeError("post failed")

        with patch.dict(sys.modules, {"listings.feat_write": types.SimpleNamespace(generate_post=fails)}), \
             self.assertLogs("listings.write_core", level="WARNING") as logs:
            result = write_core.submit_listing(self.uid, listing_id)
        self.assertTrue(result["submitted"])
        self.assertIn("auto-generate vi post failed", "\n".join(logs.output))


    def test_required_values_are_stored_through_real_typed_answer_handler(self):
        import datetime as dt
        from intake import feat_intake
        class Bot:
            async def send_message(self, *args, **kwargs):
                return types.SimpleNamespace()
        class Ctx:
            def __init__(self):
                self.user_data = {}
                self.bot = Bot()
        class Reply:
            async def reply_text(self, *args, **kwargs):
                return None
        class Update:
            effective_user = type("User", (), {"id": 991001})()
            effective_chat = type("Chat", (), {"id": 991001})()
            message = Reply()
        base = {"price_vnd": 12000000, "primary_phone": "0905123456",
                "district": "Son Tra", "bedrooms": 2, "bathrooms": 1,
                "property_type": "apartment", "furnishing": "full",
                "available_from": dt.date.today().isoformat(),
                "min_lease_months": 1, "deposit_months": 1,
                "pet_policy": "ask"}
        cases = (("bedrooms", "3", 3.0),
                 ("deposit_months", "1,5", 1.5),
                 ("pet_policy", "khong", "not_allowed"),
                 ("available_from", "trong ngay", db.vntime.today().isoformat()))
        for field, answer, expected in cases:
            values = dict(base); values.pop(field)
            lid = db.create_listing(self.uid, parsed=values,
                                    photo_file_ids=["photo"], status="pending_info")
            asyncio.run(feat_intake._handle_answer(
                Update(), Ctx(), {"listing_id": lid, "field": field,
                                  "remaining": []}, answer))
            self.assertEqual(db.get_listing(lid)["parsed"].get(field), expected, field)


_FLOW_RUNNER = r'''
import asyncio, json, os, random, re, sqlite3
import db
from broker_clients import feat_deals
from intake import feat_intake
from broker_clients import feat_viewings

OUT = []
class User:
    id = 771001
    username = "equivalence"
    full_name = "Equivalence Broker"
class Message:
    def __init__(self): self.from_user = User(); self.chat_id = User.id
    async def reply_text(self, text, reply_markup=None, parse_mode=None, **kw):
        OUT.append({"kind": "reply", "text": text, "buttons": buttons(reply_markup)})
        return self
class Query:
    def __init__(self): self.from_user = User(); self.message = Message(); self.data = "vw:ok"
    async def answer(self, *a, **kw): pass
    async def edit_message_text(self, text, reply_markup=None, parse_mode=None, **kw):
        OUT.append({"kind": "edit", "text": text, "buttons": buttons(reply_markup)})
class Bot:
    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None, **kw):
        OUT.append({"kind": "send", "chat_id": chat_id, "text": text, "buttons": buttons(reply_markup)})
        return Message()
    async def send_chat_action(self, *a, **kw): pass
class Ctx:
    def __init__(self): self.user_data = {}; self.bot = Bot()
def buttons(markup):
    return [[{"text": b.text, "callback_data": b.callback_data, "url": b.url}
             for b in row] for row in getattr(markup, "inline_keyboard", [])] if markup else []
def rows(table):
    with sqlite3.connect(os.environ["BOT_DB_PATH"]) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute("SELECT * FROM " + table)]
def clean(value):
    if isinstance(value, str):
        value = re.sub(r"(?:tg|cli|deal|vw):[0-9a-f]+", "<id>", value)
        # the duplicate question's random hold token (dup:keepold:<token>:..., Khanh 20/11 b2)
        value = re.sub(r"(dup:[a-z]+:)[0-9a-f]{12}\b", r"\1<token>", value)
        return re.sub(r"<code>[0-9a-f]{6}</code>", "<code><id></code>", value)
    if isinstance(value, list): return [clean(x) for x in value]
    if isinstance(value, dict): return {k: clean(v) for k, v in value.items()}
    return value
async def main():
    random.seed(771001)
    db.init_db()
    uid = User.id
    db.get_or_create_broker(uid, "equivalence", "Equivalence Broker")
    parsed = {"price_vnd": 15000000, "primary_phone": "0900000000",
              "bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
              "furnishing": "full", "available_from": db.vntime.today().isoformat(),
              "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask",
              "district": "Hai Chau", "building_name": "Hai Chau"}
    first = db.create_listing(uid, raw_text="Can cho thue Hai Chau", photo_file_ids=["photo-1"],
                              parsed=parsed, content_hash="same-hash")
    ctx = Ctx()
    await feat_intake._try_final_submit(type("Update", (), {"message": Message()})(), ctx, uid, first, uid, "anh", False)
    duplicate = db.create_listing(uid, raw_text="Can cho thue Hai Chau", photo_file_ids=["photo-1"],
                                  parsed=parsed, content_hash="same-hash")
    await feat_intake._try_final_submit(type("Update", (), {"message": Message()})(), ctx, uid, duplicate, uid, "anh", False)
    ctx.user_data["dup_confirmed"] = True
    await feat_intake._try_final_submit(type("Update", (), {"message": Message()})(), ctx, uid, duplicate, uid, "anh", False)

    # Exact capped-missing-fields path: paste with no price or phone, but a
    # photo. Confirm, then answer the two questions that were asked.
    async def no_sleep(*a, **kw): pass
    feat_intake.asyncio.sleep = no_sleep
    intake_ctx = Ctx()
    # Owner decision round 16: a post needs an explicit pet object before parse_pet may fill pet_policy.
    await feat_intake._process_buffer(uid, {"texts": ["Cho thuê căn hộ Son Tra District 2PN 1WC 15tr 0901234567 apartment full furnishing con trong thue toi thieu 1 thang coc 1 thang cho nuoi pet"],
                                             "photos": ["photo-missing"], "chat_id": uid}, intake_ctx,
                                      )
    missing_id = intake_ctx.user_data["confirming"]["listing_id"]
    intake_ctx.user_data["confirming"]["awaiting_highlights"] = False
    update = type("Update", (), {"message": Message(), "effective_user": User(),
                                   "effective_chat": type("Chat", (), {"id": uid})()})()
    await feat_intake._finalize_after_confirm(update, intake_ctx, uid, missing_id, uid, False)
    # The equivalence flow compares publication writes; optional post-save
    # follow-up is exercised by its dedicated behaviour tests.
    typed_answers = {"price_vnd": "15tr", "primary_phone": "0901234567",
                     "bedrooms": "2", "bathrooms": "1", "property_type": "apartment",
                     "furnishing": "full", "available_from": "trống ngay",
                     "min_lease_months": "1", "deposit_months": "1", "pet_policy": "chưa rõ"}
    while intake_ctx.user_data.get("awaiting"):
        field = intake_ctx.user_data["awaiting"].get("field")
        if field not in typed_answers:
            break
        await feat_intake._handle_answer(update, intake_ctx,
                                         intake_ctx.user_data["awaiting"], typed_answers[field])
    if (intake_ctx.user_data.get("awaiting") or {}).get("optional_followup"):
        intake_ctx.user_data.pop("awaiting", None)
        intake_ctx.user_data.pop("optional_followup", None)
    if intake_ctx.user_data.get("awaiting"):
        await feat_intake._handle_answer(update, intake_ctx, intake_ctx.user_data["awaiting"], "15tr")
    if intake_ctx.user_data.get("awaiting"):
        await feat_intake._handle_answer(update, intake_ctx, intake_ctx.user_data["awaiting"], "0901234567")
    if not os.environ.get("TN_BASELINE_RULE"):
        for answer in ("2", "1", "apartment", "full", "Trống ngay", "1", "1", "chưa rõ"):
            if intake_ctx.user_data.get("awaiting"):
                await feat_intake._handle_answer(update, intake_ctx,
                                                 intake_ctx.user_data["awaiting"], answer)
    client = db.create_client(uid, name="Nguyen Van A")
    # RV: the shared window refuses a time already past, so book tomorrow
    # (Vietnam date); the stored epoch is normalised away by *_at below.
    import datetime as _dt
    from db import vntime as _vntime
    tomorrow = (_vntime.today() + _dt.timedelta(days=1)).strftime("%Y%m%d")
    ctx.user_data["scheduling"] = {"client_id": client, "date": tomorrow, "time": "1030",
                                    "listing_ids": [first]}
    q = Query()
    await feat_viewings.vw_confirm(type("Update", (), {"callback_query": q})(), ctx)
    deal_ctx = Ctx()
    deal_ad = {"client_id": client, "client_name": "Nguyen Van A", "listing_id": first}
    await feat_deals._handle_add_deal(type("Update", (), {"effective_user": User(), "message": Message()})(),
                                      deal_ctx, deal_ad, "2tr")
    await feat_deals._handle_add_deal(type("Update", (), {"effective_user": User(), "message": Message()})(),
                                      deal_ctx, deal_ad, "2tr")
    tables = {"tg_listings": rows("tg_listings"), "tg_events": rows("tg_events"),
              "viewings": rows("viewings"), "deals": rows("deals"), "clients": rows("clients"),
              "outbox": rows("outbox_notifications")}
    print(json.dumps({"tables": clean(tables), "messages": clean(OUT)}, ensure_ascii=False, sort_keys=True))
asyncio.run(main())
'''


class TestWriteFlowEquivalence(unittest.TestCase):
    NEW_PARSED_FIELDS = (
        "bedrooms", "bathrooms", "property_type", "furnishing",
        "available_from", "min_lease_months", "deposit_months", "pet_policy",
    )
    # Exact baseline delta: the current parser now understands Vietnamese
    # "trống ngay" while 9bac7bc did not.
    ALLOWED_VALUE_DIFFS = {
        "available_from": (None, db.vntime.today().isoformat()),
        "pet_policy": (None, "ask"),
        "deposit_months": (None, 1.0),
        "min_lease_months": (None, 1.0),
        "availability_note": (None, "available"),
    }
    # Các sai khác được phép phải là cặp giá trị chính xác, không phải lọc
    # theo một phần chuỗi.
    ALLOWED_MESSAGE_DIFFS = (
        ("message.text", None, "Gợi ý bổ sung sau (không ảnh hưởng việc đã lưu): giá điện, đơn vị điện, giá nước, đơn vị nước, phí quản lý."),
        ("message.text", None, "Cần có ít nhất 1 ảnh để lưu tin."),
    )
    ALLOWED_MESSAGE_REPLACEMENTS = (("\n📅 Tình trạng: Còn trống", ""),)
    ALLOWED_FIELD_DIFFS = (
        ("parsed.bedrooms", "<absent>", "<new>"),
        ("parsed.bathrooms", "<absent>", "<new>"),
        ("parsed.property_type", "<absent>", "<new>"),
        ("parsed.furnishing", "<absent>", "<new>"),
        ("parsed.available_from", "<absent>", "<new>"),
        ("parsed.min_lease_months", "<absent>", "<new>"),
        ("parsed.deposit_months", "<absent>", "<new>"),
        ("parsed.pet_policy", "<absent>", "<new>"),
        ("missing_fields", "<absent>", "<new>"),
        ("saved_post", "<historical-card>", "<required-spec-card>"),
    )
    # Outbox is intentionally not compared: this flow does not dispatch it and
    # it is not a bot-visible write result under equivalence review.
    tables = ("tg_listings", "tg_events", "viewings", "deals", "clients")
    # The only permitted intake deltas from HEAD are documented explicitly:
    # - district is now required;
    # - drafts missing a required field remain pending_info.
    # This flow supplies district and photos, so neither exception is present;
    # any observed row or message difference must fail below.
    allowed_differences = {
        "district_required": "RL1c requires district before publication.",
        "pending_drafts": "RL1c keeps incomplete drafts in pending_info.",
        "highlight_step_on_summary": "GROUPC L moves the highlight question to a summary button.",
        "single_save_message": "GROUPC L folds optional hints and the save tip into one save message.",
    }

    @staticmethod
    def _normalise_messages(messages):
        """Chuẩn hoá khác biệt đã được quyết định ở nút Menu dùng chung."""
        result = []
        for message in messages:
            if message.get("text") == listing_rules.WAITING_FOR_PHOTOS_TEXT:
                continue
            # G2: these milestone tips are now embedded in the save message.
            if isinstance(message.get("text"), str) and (
                    message["text"].startswith("✅ Đã lưu! 💡 Bấm") or
                    message["text"].startswith("🎉 5 căn rồi!")):
                continue
            if message.get("text") in {diff[2] for diff in TestWriteFlowEquivalence.ALLOWED_MESSAGE_DIFFS}:
                continue
            item = dict(message)
            callbacks = [button.get("callback_data") for row in item.get("buttons", [])
                         for button in row]
            # G2: GROUPC L replaces HEAD's separate highlights step with a
            # button on the summary; remove only that documented difference.
            if any(callback and callback.startswith("cfm:hl_done:")
                   for callback in callbacks):
                continue
            if any(callback and callback.startswith("cfm:add_hl:")
                   for callback in callbacks):
                continue
            item["buttons"] = [
                [button for button in row
                 if not (button.get("callback_data") or "").startswith("cfm:add_hl:")
                 and not (button.get("callback_data") or "").startswith("editcancel:")]
                for row in item.get("buttons", [])
            ]
            item["buttons"] = [row for row in item["buttons"] if row]
            # DUPUPDATE (owner 04/11): the duplicate card's "Gộp vào tin cũ"
            # (dup:skip) became a real "Cập nhật căn cũ" (dup:update:...).
            item["buttons"] = [
                [{"text": "<old-home>", "callback_data": "dup:old", "url": None}
                 if (button.get("callback_data") == "dup:skip"
                     or (button.get("callback_data") or "").startswith("dup:update:"))
                 # FIXPACK (c1): "Vẫn tạo tin mới" now carries the question token.
                 else ({**button, "callback_data": "dup:save"}
                       if (button.get("callback_data") or "").startswith("dup:save:") else button)
                 for button in row]
                for row in item["buttons"]]
            if isinstance(item.get("text"), str):
                # LISTNAME G2/G10: compare the listing-name facts while the
                # shared helper remains free to own its canonical separator.
                item["text"] = item["text"].replace(" · ", " ")
                # G2: the save message now contains the old separate optional
                # hint/tip, while the batch choice remains the same.
                item["text"] = re.sub(
                    r"\n\nGợi ý bổ sung sau \(không ảnh hưởng việc đã lưu\): .*?\.",
                    "", item["text"])
                item["text"] = re.sub(
                    r"\n\n(?:💡 Bấm .*|🎉 5 căn rồi! .*?\.)$", "", item["text"])
                item["text"] = item["text"].replace(
                    "Có thể nhập tiếp căn nữa.", "Nhập tiếp căn nữa không?")
                for old_text, new_text in TestWriteFlowEquivalence.ALLOWED_MESSAGE_REPLACEMENTS:
                    item["text"] = item["text"].replace(old_text, new_text)
            # Quyết định menu: thay lưới 11 nút cũ bằng một nút ☰ Menu.
            if "menu:new" in callbacks or "menu:home" in callbacks:
                item["buttons"] = [[{"text": "☰ Trang chính", "callback_data": "menu:home", "url": None}]]
            # E2EFIX1 merge adds this bot-only confirmation line; the frozen
            # HEAD overlay intentionally does not contain it.
            if item.get("text") == "Đã chuyển căn sang Đã cho thuê.":
                continue
            # UX-BROKER-REST item 14 (24/11): the rental line now ends the "Đã lưu deal" message.
            if isinstance(item.get("text"), str):
                item["text"] = re.sub(r" Căn .+? đã chuyển sang Đã cho thuê\.$", "", item["text"])
            if isinstance(item.get("text"), str) and item.get("text") == "<generated-text>":
                item["text"] = re.sub(r" \\(cọc [^)]+\\)", "", item["text"])
                item["text"] = re.sub(r" · 🛁.*?(?=\\n|$)", "", item["text"])
                if "🛏️" in item["text"] or "📞" in item["text"]:
                    item["text"] = "<listing-detail>"
            result.append(item)
        return result

    @staticmethod
    def _normalise_tables(tables):
        """Normalise only canonical photo-entry IDs for flow comparison."""

        def normalise_photos(value):
            entries = json.loads(value) if isinstance(value, str) else value
            return [dict(entry, id=f"<photo-entry:{index}>")
                    for index, entry in enumerate(entries, start=1)]

        result = {}
        for table in TestWriteFlowEquivalence.tables:
            rows = []
            for source in tables[table]:
                row = {}
                for key, value in source.items():
                    if key == "last_contact_at":
                        row[key] = value is not None
                    elif key.endswith("_at") or key in {"created", "updated"}:
                        continue
                    elif key == "parsed":
                        parsed = json.loads(value) if isinstance(value, str) else dict(value or {})
                        row[key] = json.dumps(parsed, ensure_ascii=False, sort_keys=True)
                    elif key == "missing_fields":
                        values = json.loads(value) if isinstance(value, str) else list(value or [])
                        row[key] = json.dumps(values, ensure_ascii=False)
                    elif key == "saved_post":
                        row[key] = value
                    elif key == "photos":
                        row[key] = normalise_photos(value)
                    else:
                        row[key] = value
                rows.append(row)
            all_keys = set().union(*(row.keys() for row in rows)) if rows else set()
            result[table] = sorted(
                [{key: row.get(key, "<absent>") for key in all_keys} for row in rows],
                key=lambda row: json.dumps(row, ensure_ascii=False, sort_keys=True))
        return result

    def _assert_photo_entry_ids(self, tables):
        for listing in tables["tg_listings"]:
            entries = json.loads(listing["photos"])
            ids = [entry.get("id") for entry in entries]
            self.assertTrue(all(isinstance(entry_id, str) and entry_id for entry_id in ids),
                            listing["id"])
            self.assertEqual(len(ids), len(set(ids)), listing["id"])

    def _assert_tables_with_explicit_diffs(self, historical, current):
        for table in self.tables:
            # E2EFIX1 (owner decision 21/10): recording a deal rents the
            # listing and records one listing-status-change event.
            if table == "tg_events":
                self.assertEqual(len(current[table]), len(historical[table]) + 1, table)
                extra_events = [row for row in current[table] if row not in historical[table]]
                self.assertEqual(len(extra_events), 1, table)
                self.assertEqual((extra_events[0].get("old_status"),
                                  extra_events[0].get("new_status")),
                                 ("submitted", "rented"), table)
                # E2EFIX1, owner decision 21/10: db/deals.py:156 records a deal-origin event.
                self.assertEqual(extra_events[0].get("changed_by"), "deal", table)
            else:
                self.assertEqual(len(historical[table]), len(current[table]), table)
            for old, new in zip(historical[table], current[table]):
                self.assertEqual(set(old), set(new), table)
                for key in old:
                    if key == "parsed":
                        old_p = json.loads(old[key])
                        new_p = json.loads(new[key])
                        for parsed_key in set(old_p) | set(new_p):
                            if (parsed_key in self.ALLOWED_VALUE_DIFFS and
                                    (old_p.get(parsed_key), new_p.get(parsed_key)) ==
                                    self.ALLOWED_VALUE_DIFFS[parsed_key]):
                                continue
                            self.assertEqual(old_p.get(parsed_key), new_p.get(parsed_key),
                                             f"{table}.parsed.{parsed_key}")
                    elif key == "missing_fields":
                        self.assertEqual(json.loads(old[key]), json.loads(new[key]), key)
                    elif key == "saved_post":
                        if old[key] != new[key]:
                            old_post, new_post = json.loads(old[key]), json.loads(new[key])
                            self.assertEqual(set(old_post), set(new_post), key)
                            for lang in old_post:
                                expected_old = (new_post[lang]
                                                .replace(" (cọc 1.0 tháng)", "")
                                                .replace("\n🐾 Hỏi chủ nhà", "")
                                                .replace(" · cọc 1 tháng · thuê tối thiểu 1 tháng", "")
                                                .replace("vào ở từ " + db.vntime.today().strftime("%d/%m/%Y") + " · ", ""))
                                self.assertEqual(old_post[lang], expected_old, key)
                    elif table == "tg_listings" and key == "saved_post_meta":
                        old_meta = json.loads(old[key] or "{}")
                        new_meta = json.loads(new[key] or "{}")
                        # 82cea2b1: the (current) db layer stamps a post's fingerprint just before the first edit of a
                        # field the post shows, for the old callers too; so the old side may carry meta, but only for
                        # languages it saved.
                        self.assertLessEqual(set(old_meta), set(json.loads(old["saved_post"] or "{}")))
                        saved_langs = set(json.loads(new["saved_post"] or "{}"))
                        self.assertEqual(set(new_meta), saved_langs)
                        for lang, meta in new_meta.items():
                            self.assertEqual(set(meta), {"fp", "inputs", "settings", "built_text_hash"}, lang)
                            self.assertTrue(meta["fp"], lang)
                            self.assertTrue(meta["inputs"], lang)
                            self.assertTrue(meta["settings"], lang)
                            self.assertTrue(meta["built_text_hash"], lang)
                    elif table == "tg_listings" and key == "status":
                        # E2EFIX1 (owner decision 21/10): submitted becomes rented.
                        if old[key] != new[key]:
                            self.assertEqual((old[key], new[key]), ("submitted", "rented"), key)
                    else:
                        self.assertEqual(old[key], new[key], f"{table}.{key}")

    def _run_flow(self, source, db_path, cwd, fallback_source=None, baseline_rule=False):
        runner = os.path.join(cwd, "flow_runner.py")
        pathlib.Path(runner).write_text(_FLOW_RUNNER, encoding="utf-8")
        env = os.environ.copy()
        env["BOT_DB_PATH"] = db_path
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONPATH"] = source + (os.pathsep + fallback_source if fallback_source else "") \
            + os.pathsep + env.get("PYTHONPATH", "")
        if baseline_rule:
            env["TN_BASELINE_RULE"] = "1"
        output = subprocess.check_output([sys.executable, runner], cwd=cwd, env=env,
                                         text=True, encoding="utf-8")
        return json.loads(output)

    def test_head_and_write_core_bot_flows_are_equivalent(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="tn_head_write_") as work:
            head = pathlib.Path(work, "head")
            head.mkdir()
            # Overlay only the pre-write API bot callers.  Keeping the current
            # DB implementation makes the schema identical on both sides, so
            # comparing the union of columns is meaningful.
            for rel in ("broker_clients/feat_deals.py", "intake/feat_intake.py", "broker_clients/feat_viewings.py", "broker_clients/feat_match.py", "listings/write_core.py", "intake/parser.py", "db/listing_rules.py"):
                target = head / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(_old_source(rel))
            # LISTNAME G2/G10: retain the historical write policy but render
            # names through the current shared helper; punctuation is not a
            # persisted-write difference owned by this equivalence test.
            rules_target = head / "db" / "listing_rules.py"
            with rules_target.open("a", encoding="utf-8") as stream:
                # B7AUD1: the current utils/api also read these two helpers.
                stream.write("\nimport re\n"
                             "from listings.listing_codes import pet_friendly_from_policy, pet_policy\n" +
                             "\n".join(inspect.getsource(fn) for fn in (
                                 listing_rules.listing_display_name,
                                 listing_rules.listing_pet_policy,
                                 listing_rules.is_studio,
                                 listing_rules.listing_quality_missing)))
                # Names added to db.listing_rules after the old tree (LISTING_FIELD_LABELS_VI,
                # normalize_available_from, ...) come from the current module; the old policy functions stay old.
                stream.write("\n\ndef __getattr__(name):\n"
                             "    import importlib.util as _u, sys as _y\n"
                             "    _m = _y.modules.get('db._tn_current_listing_rules')\n"
                             "    if _m is None:\n"
                             "        _s = _u.spec_from_file_location('db._tn_current_listing_rules', " + repr(str(root / "db" / "listing_rules.py")) + ")\n"
                             "        _m = _u.module_from_spec(_s); _y.modules[_s.name] = _m; _s.loader.exec_module(_m)\n"
                             "    return getattr(_m, name)\n")
            package = head / "db" / "__init__.py"
            package.write_text(
                "__path__.append(" + repr(str(root / "db")) + ")\n"
                "exec(compile(open(" + repr(str(root / "db" / "__init__.py")) +
                ", encoding='utf-8').read(), " + repr(str(root / "db" / "__init__.py")) + ", 'exec'), globals())\n"
                # BF2 (2/11) removed requires_enterprise_tier; the 9bac7bc callers still ask it. These flows hold
                # a handful of listings, far under the old 300 threshold, so the old answer was always False.
                "requires_enterprise_tier = globals().get('requires_enterprise_tier') or (lambda *a, **k: False)\n",
                encoding="utf-8")
            head_result = self._run_flow(str(head), os.path.join(work, "head.sqlite"), work,
                                         str(root), baseline_rule=True)
            current_result = self._run_flow(str(root), os.path.join(work, "current.sqlite"), work)

        for table in self.tables:
            self.assertTrue(head_result["tables"][table], table)
            self.assertTrue(current_result["tables"][table], table)
        self._assert_photo_entry_ids(head_result["tables"])
        self._assert_photo_entry_ids(current_result["tables"])
        self._assert_tables_with_explicit_diffs(
            self._normalise_tables(head_result["tables"]),
            self._normalise_tables(current_result["tables"]))
        self.assertEqual(self._normalise_messages(head_result["messages"]),
                         self._normalise_messages(current_result["messages"]))

    def test_equivalence_rejects_price_bedrooms_or_district_changes(self):
        base = {table: [] for table in self.tables}
        base["tg_listings"] = [{
            "id": "x", "parsed": json.dumps({
                "price_vnd": 10, "bedrooms": 2, "district": "Sơn Trà"},
                ensure_ascii=False),
            "photos": "[]",
        }]
        expected = self._normalise_tables(base)
        for field, value in (("price_vnd", 11), ("bedrooms", 3),
                             ("district", "Hải Châu"), ("deposit_months", 2),
                             ("pet_policy", "not_allowed")):
            changed = json.loads(base["tg_listings"][0]["parsed"])
            changed[field] = value
            candidate = {table: list(rows) for table, rows in base.items()}
            candidate["tg_listings"] = [{"id": "x", "parsed": json.dumps(
                changed, ensure_ascii=False), "photos": "[]"}]
            self.assertNotEqual(expected, self._normalise_tables(candidate), field)
        self.assertNotEqual(
            self._normalise_messages([{"text": "Đã lưu", "buttons": []}]),
            self._normalise_messages([]), "missing saved message")


    def test_manually_typed_deposit_value_is_parsed_exactly(self):
        self.assertEqual(parser.parse_deposit_lease("cọc 1,5 tháng")["deposit_months"][0], 1.5)


_SAME_INPUT_RUNNER = r'''
import asyncio, json, os
import db
from webapp import api
from intake import feat_intake

class Bot:
    async def send_message(self, *args, **kwargs): pass
    async def send_chat_action(self, *args, **kwargs): pass
class Ctx:
    def __init__(self): self.user_data = {}; self.bot = Bot()
class Message:
    async def reply_text(self, *args, **kwargs): pass
    async def edit_message_text(self, *args, **kwargs): pass
class Update:
    message = Message()
    effective_user = type("User", (), {"id": 771003})()
    effective_chat = type("Chat", (), {"id": 771003})()

async def main():
    db.init_db(); web_uid = 771002; bot_uid = 771003
    for uid, username in ((web_uid, "same-web"), (bot_uid, "same-bot")):
        db.get_or_create_broker(uid, username, username)
        if not os.environ.get("SAME_INPUT_NO_PHONE"):
            db.set_broker_phone(uid, "0905123456")
    url = "/media/" + "c" * 32 + ".jpg"
    try:
        web, status = api.create_listing(web_uid, {"fields": {
            "price_vnd": 12_000_000, "district": "Sơn Trà",
            "bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
            "furnishing": "full", "available_from": db.vntime.today().isoformat(),
            "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask",
            "photo_add_urls": [url]}})
    except Exception:
        web, status = {}, 400
    async def no_sleep(*args, **kwargs): pass
    feat_intake.asyncio.sleep = no_sleep
    ctx = Ctx()
    await feat_intake._process_buffer(bot_uid, {
        # Owner decision round 16: the fixture names the pet object explicitly.
        "texts": ["Cho thuê căn hộ Son Tra District 2PN 12tr 1 wc apartment full furnishing con trong thue toi thieu 1 thang coc 1 thang cho nuoi pet" + ("" if os.environ.get("SAME_INPUT_NO_PHONE") else " 0905123456")],
        "photos": ["same-input-photo"], "chat_id": bot_uid}, ctx,
        )
    lid = ctx.user_data["confirming"]["listing_id"]
    ctx.user_data["confirming"]["awaiting_highlights"] = False
    await feat_intake._finalize_after_confirm(Update(), ctx, bot_uid, lid, bot_uid, False)
    answers = {"price_vnd": "12tr", "primary_phone": "0905123456", "bedrooms": "2",
               "bathrooms": "1", "property_type": "apartment", "furnishing": "full",
               "available_from": "Trống ngay", "min_lease_months": "1",
               "deposit_months": "1", "pet_policy": "chưa rõ"}
    while ctx.user_data.get("awaiting"):
        field = ctx.user_data["awaiting"]["field"]
        if field == "web_required_fields":
            break
        if ctx.user_data["awaiting"].get("optional_followup"):
            break
        if field == "primary_phone" and os.environ.get("SAME_INPUT_NO_PHONE"):
            break
        await feat_intake._handle_answer(Update(), ctx, ctx.user_data["awaiting"],
                                         answers[field])
    def values(row):
        parsed = row["parsed"]
        return {"price_vnd": parsed.get("price_vnd"),
                "primary_phone": parsed.get("primary_phone"),
                "district": parsed.get("district")}
    web_row = db.get_listing(web["id"]) if web.get("id") else None
    bot_row = db.get_listing(lid)
    sendable = {"submitted", "uncertain", "active"}
    print(json.dumps({
        "status": status,
        "web": values(web_row) if web_row else None,
        "bot": values(bot_row),
        "web_status": web_row.get("status") if web_row else None,
        "bot_status": bot_row.get("status"),
        "web_sendable": bool(web_row and web_row.get("status") in sendable),
        "bot_sendable": bot_row.get("status") in sendable,
    }, ensure_ascii=False))
asyncio.run(main())
'''


class TestSameInputBotWeb(unittest.TestCase):
    def test_same_input_bot_and_web_save_identical_required_fields(self):
        """Both paths use the broker profile phone when the input omits it."""
        root = pathlib.Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="tn_same_input_") as work:
            baseline = pathlib.Path(work, "baseline")
            for rel in ("intake/feat_intake.py", "webapp/api.py", "listings/write_core.py", "intake/parser.py", "db/listing_rules.py"):
                target = baseline / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(_old_source(rel))
            # LISTNAME G2/G10: preserve the old required-field rules while
            # allowing the canonical current name in incidental output.
            rules_target = baseline / "db" / "listing_rules.py"
            with rules_target.open("a", encoding="utf-8") as stream:
                # B7AUD1: the current utils/api also read these two helpers.
                stream.write("\nimport re\n"
                             "from listings.listing_codes import pet_friendly_from_policy, pet_policy\n" +
                             "\n".join(inspect.getsource(fn) for fn in (
                                 listing_rules.listing_display_name,
                                 listing_rules.listing_pet_policy,
                                 listing_rules.is_studio,
                                 listing_rules.listing_quality_missing)))
                # Names added to db.listing_rules after the old tree (LISTING_FIELD_LABELS_VI,
                # normalize_available_from, ...) come from the current module; the old policy functions stay old.
                stream.write("\n\ndef __getattr__(name):\n"
                             "    import importlib.util as _u, sys as _y\n"
                             "    _m = _y.modules.get('db._tn_current_listing_rules')\n"
                             "    if _m is None:\n"
                             "        _s = _u.spec_from_file_location('db._tn_current_listing_rules', " + repr(str(root / "db" / "listing_rules.py")) + ")\n"
                             "        _m = _u.module_from_spec(_s); _y.modules[_s.name] = _m; _s.loader.exec_module(_m)\n"
                             "    return getattr(_m, name)\n")
            package = baseline / "db" / "__init__.py"
            package.write_text(
                "__path__.append(" + repr(str(root / "db")) + ")\n"
                "exec(compile(open(" + repr(str(root / "db" / "__init__.py")) +
                ", encoding='utf-8').read(), " + repr(str(root / "db" / "__init__.py")) + ", 'exec'), globals())\n"
                # BF2 (2/11) removed requires_enterprise_tier; the 9bac7bc callers still ask it. These flows hold
                # a handful of listings, far under the old 300 threshold, so the old answer was always False.
                "requires_enterprise_tier = globals().get('requires_enterprise_tier') or (lambda *a, **k: False)\n",
                encoding="utf-8")
            runner = pathlib.Path(work, "same_input.py")
            runner.write_text(_SAME_INPUT_RUNNER, encoding="utf-8")
            def run(source, name, no_phone=False):
                env = os.environ.copy()
                env["BOT_DB_PATH"] = os.path.join(work, name + ".sqlite")
                env["PYTHONPATH"] = str(source) + os.pathsep + str(root)
                # The canonical display name contains Vietnamese text on stdout.
                env["PYTHONIOENCODING"] = "utf-8"
                if name == "baseline":
                    env["TN_BASELINE_RULE"] = "1"
                if no_phone:
                    env["SAME_INPUT_NO_PHONE"] = "1"
                return json.loads(subprocess.check_output(
                    [sys.executable, str(runner)], cwd=root, env=env,
                    text=True, encoding="utf-8"))
            result = run(root, "current")
            old = run(baseline, "baseline")
            no_phone = run(root, "no_phone", no_phone=True)
        self.assertEqual(result["status"], 201)
        self.assertEqual(result["web_status"], "submitted")
        self.assertEqual(result["bot_status"], "submitted")
        self.assertEqual(result["web"], result["bot"])
        self.assertEqual(result["web"], {
            "price_vnd": 12_000_000.0,
            "primary_phone": "0905123456",
            "district": "Sơn Trà",
        })
        # The fixed historical commit publishes this same input on both
        # paths; the strict check above still proves the field payloads match.
        self.assertEqual((old["web_status"], old["bot_status"]),
                         ("submitted", "submitted"))
        self.assertFalse(no_phone["web_sendable"])
        self.assertFalse(no_phone["bot_sendable"])



class TestOutboxKinds(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "db.sqlite")
        self.old_bot_db_path = os.environ.get("BOT_DB_PATH")
        self.old_db_path = config.DB_PATH
        os.environ["BOT_DB_PATH"] = self.path
        config.DB_PATH = self.path
        db.init_db()
        self.uid = 991001
        db.get_or_create_broker(self.uid, "outbox", "Outbox")

    async def asyncTearDown(self):
        config.DB_PATH = self.old_db_path
        if self.old_bot_db_path is None:
            os.environ.pop("BOT_DB_PATH", None)
        else:
            os.environ["BOT_DB_PATH"] = self.old_bot_db_path

    async def test_unknown_kinds_are_dropped_so_the_next_page_is_sent(self):
        from broker_clients import feat_match
        sent = []

        class Bot:
            async def send_message(self, **kwargs):
                sent.append(kwargs)

        deal_id = db.create_deal(self.uid, client_name="A", listing_id="tg:x",
                                 commission_vnd=2000000)
        for _ in range(20):
            db.queue_notification("unknown_for_test", payload={})
        known_id = db.queue_notification(
            "deal_fee_instructions", payload={"broker_id": self.uid, "deal_id": deal_id})
        with patch("account.feat_payment", types.SimpleNamespace(
                payment_instructions_text=lambda deal: "fee:" + deal["id"],
                payment_instructions_markup=lambda deal: None)):
            await feat_match.process_outbox_notifications(type("Ctx", (), {"bot": Bot()})())
        self.assertEqual([message["chat_id"] for message in sent], [self.uid])
        self.assertEqual(db.pop_unsent_notifications(), [])
        self.assertNotIn(known_id, [n["id"] for n in db.pop_unsent_notifications()])

    async def test_referral_check_dispatches_and_marks_sent(self):
        from broker_clients import feat_match
        calls = []

        async def on_listing_submitted(ctx, broker_id):
            calls.append((ctx, broker_id))

        nid = db.queue_notification("referral_check", payload={"broker_id": 991001})
        ctx = type("Ctx", (), {"bot": type("Bot", (), {})()})()
        with patch("account.feat_referral", types.SimpleNamespace(
                on_listing_submitted=on_listing_submitted)):
            await feat_match.process_outbox_notifications(ctx)
        self.assertEqual(calls, [(ctx, 991001)])
        self.assertNotIn(nid, [n["id"] for n in db.pop_unsent_notifications()])

    async def test_broker_phone_invite_sends_one_share_number_button_to_its_broker(self):
        from broker_clients import feat_match
        sent = []

        class Bot:
            async def send_message(self, **kwargs):
                sent.append(kwargs)

        nid = db.queue_notification("broker_phone_invite", payload={"broker_id": self.uid})
        await feat_match.process_outbox_notifications(type("Ctx", (), {"bot": Bot()})())
        self.assertEqual([m["chat_id"] for m in sent], [self.uid])
        button = sent[0]["reply_markup"].keyboard[0][0]
        self.assertTrue(button.request_contact)
        self.assertNotIn(nid, [n["id"] for n in db.pop_unsent_notifications()])

    async def test_deal_fee_instructions_only_goes_to_its_owner(self):
        from broker_clients import feat_match
        other = self.uid + 1
        db.get_or_create_broker(other, "other", "Other")
        deal_id = db.create_deal(self.uid, client_name="A", listing_id="tg:x",
                                 commission_vnd=2000000)
        sent = []

        class Bot:
            async def send_message(self, **kwargs):
                sent.append(kwargs)

        with patch("account.feat_payment", types.SimpleNamespace(
                payment_instructions_text=lambda deal: "payment:" + deal["id"],
                payment_instructions_markup=lambda deal: None)):
            right = db.queue_notification(
                "deal_fee_instructions", payload={"broker_id": self.uid, "deal_id": deal_id})
            wrong = db.queue_notification(
                "deal_fee_instructions", payload={"broker_id": other, "deal_id": deal_id})
            await feat_match.process_outbox_notifications(type("Ctx", (), {"bot": Bot()})())
        self.assertEqual([message["chat_id"] for message in sent], [self.uid])
        self.assertEqual(sent[0]["text"], "payment:" + deal_id)
        self.assertNotIn(right, [n["id"] for n in db.pop_unsent_notifications()])
        self.assertNotIn(wrong, [n["id"] for n in db.pop_unsent_notifications()])

    async def test_every_enqueued_kind_is_behaviourally_dispatched(self):
        root = os.path.dirname(os.path.dirname(__file__))
        kinds = _scan_tracked_queue_kinds(root)
        tracked = [rel for rel in subprocess.check_output(
            ["git", "ls-files", "--", "*.py"], cwd=root, text=True
        ).splitlines() if not rel.replace("\\", "/").startswith("tests/")]
        # R19 proof: an untracked checkout folder must not contribute fake
        # queue kinds to the tracked-source scan.
        with tempfile.TemporaryDirectory(prefix="tn_coord_copy_") as copied:
            for rel in tracked:
                target = pathlib.Path(copied, rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(os.path.join(root, rel), target)
            fake = pathlib.Path(copied, ".coord", "fake.py")
            fake.parent.mkdir(parents=True, exist_ok=True)  # .coord may already be copied
            fake.write_text("db.queue_notification('fake_untracked_kind')\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=copied, check=True)
            subprocess.run(["git", "add", "."], cwd=copied, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "reset", "-q", "--", ".coord"], cwd=copied,
                           check=True)
            old_kinds = _scan_os_walk_queue_kinds(copied)
            copied_kinds = _scan_tracked_queue_kinds(copied)
            self.assertIn("fake_untracked_kind", old_kinds)
            self.assertNotIn("fake_untracked_kind", copied_kinds)
        kinds.update({"referral_check", "deal_fee_instructions"})
        from broker_clients import feat_match as _fm
        kinds -= set(_fm.CONSENT_NTYPES)   # CONSENTGATE: own lane in bot._outbox_send_job, never read here
        self.assertTrue(kinds)
        from broker_clients import feat_match
        calls, errors = [], []

        class Bot:
            async def send_message(self, **kwargs):
                calls.append(("send", kwargs))

        async def noted(*args, **kwargs):
            calls.append(("notify", args))

        deal_id = db.create_deal(self.uid, client_name="A", listing_id="tg:x",
                                 commission_vnd=2000000)
        payloads = {
            "slot_reopened": {}, "booking_created": {"broker_id": self.uid},
            "trial_expiring": {"broker_id": self.uid},
            "velocity_warning": {"broker_id": self.uid},
            "false_refresh_suspect": {}, "false_amenity_suspect": {},
            "premium_request": {}, "admin_action_notice": {"broker_id": self.uid, "text": "x"},
            "referral_check": {"broker_id": self.uid},
            "broker_phone_invite": {"broker_id": self.uid},
            "deal_fee_instructions": {"broker_id": self.uid, "deal_id": deal_id},
            "propose_submitted": {}, "web_draft_saved": {"broker_id": self.uid, "listing_id": "tg:x"},
            "listing_match": {"broker_id": self.uid, "listing_id": "tg:x"},
            "dup_question_closed": {"broker_id": self.uid, "token": "none", "note": "x"},
            "cap_question_closed": {"broker_id": self.uid, "messages": [], "note": "x"},
            "kho_stale_remind": {"broker_id": self.uid, "listing_ids": []},
            "listing_default_offer": {"broker_id": self.uid, "offers": [["deposit_months", "2"]]},
            "bridge_link_send": {"telegram_id": self.uid, "channel": "zalo", "code": "ZZ-TEST"},
            "viewing_home_done": {"viewing_id": "vw:none", "broker_id": self.uid, "home_index": 0, "text": "x"},
        }
        for kind in kinds:
            self.assertIn(kind, payloads, kind)
            db.queue_notification(kind, payload=payloads[kind])
        fake_notify = types.SimpleNamespace(
            notify_new_booking=noted, notify_trial_expiring=noted,
            notify_velocity_warning=noted, penalize_false_refresh=noted,
            penalize_false_amenity=noted, send_listing_match_notice=noted)
        with patch.object(feat_match.log, "error", side_effect=lambda *a: errors.append(a)), \
             patch.dict(sys.modules, {
                 "reminders.feat_notify": fake_notify,
                 "account.feat_referral": types.SimpleNamespace(on_listing_submitted=noted),
                 "account.feat_payment": types.SimpleNamespace(payment_instructions_text=lambda deal: "fee",
                                                             payment_instructions_markup=lambda deal: None),
             }):
            await feat_match.process_outbox_notifications(type("Ctx", (), {"bot": Bot()})())
        self.assertEqual(errors, [])
        self.assertEqual(db.pop_unsent_notifications(), [])
