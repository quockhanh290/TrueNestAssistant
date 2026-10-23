import ast
import asyncio
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import AsyncMock, patch
import pytest

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.gettempdir(), "tn_write_core.db"))

import db
import db.listing_rules as listing_rules
import config
import write_core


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
        with sqlite3.connect(self.path) as conn:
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
        cid = db.create_client(self.uid, name="A")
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

        def fails(*args, **kwargs):
            raise RuntimeError("post failed")

        with patch.dict(sys.modules, {"feat_write": types.SimpleNamespace(generate_post=fails)}), \
             self.assertLogs("write_core", level="WARNING") as logs:
            result = write_core.submit_listing(self.uid, listing_id)
        self.assertTrue(result["submitted"])
        self.assertIn("auto-generate vi post failed", "\n".join(logs.output))


_FLOW_RUNNER = r'''
import asyncio, json, os, random, re, sqlite3
import db
import feat_deals
import feat_intake
import feat_viewings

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
              "bedrooms": 2, "building_name": "Hai Chau"}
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
    await feat_intake._process_buffer(uid, {"texts": ["Cho thuê căn hộ Sơn Trà 2PN"],
                                             "photos": ["photo-missing"], "chat_id": uid}, intake_ctx)
    missing_id = intake_ctx.user_data["confirming"]["listing_id"]
    intake_ctx.user_data["confirming"]["awaiting_highlights"] = False
    update = type("Update", (), {"message": Message(), "effective_user": User(),
                                   "effective_chat": type("Chat", (), {"id": uid})()})()
    await feat_intake._finalize_after_confirm(update, intake_ctx, uid, missing_id, uid, False)
    await feat_intake._handle_answer(update, intake_ctx, intake_ctx.user_data["awaiting"], "15tr")
    await feat_intake._handle_answer(update, intake_ctx, intake_ctx.user_data["awaiting"], "0901234567")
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
    }

    @staticmethod
    def _normalise_messages(messages):
        """Chuẩn hoá khác biệt đã được quyết định ở nút Menu dùng chung."""
        result = []
        for message in messages:
            if message.get("text") == listing_rules.WAITING_FOR_PHOTOS_TEXT:
                continue
            item = dict(message)
            callbacks = [button.get("callback_data") for row in item.get("buttons", [])
                         for button in row]
            # Quyết định menu: thay lưới 11 nút cũ bằng một nút ☰ Menu.
            if "menu:new" in callbacks:
                item["buttons"] = [[{"text": "☰ Menu", "callback_data": "menu:home", "url": None}]]
            # E2EFIX1 merge adds this bot-only confirmation line; the frozen
            # HEAD overlay intentionally does not contain it.
            if item.get("text") == "Đã chuyển căn sang Đã cho thuê.":
                continue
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

    def _run_flow(self, source, db_path, cwd, fallback_source=None):
        runner = os.path.join(cwd, "flow_runner.py")
        pathlib.Path(runner).write_text(_FLOW_RUNNER, encoding="utf-8")
        env = os.environ.copy()
        env["BOT_DB_PATH"] = db_path
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONPATH"] = source + (os.pathsep + fallback_source if fallback_source else "") \
            + os.pathsep + env.get("PYTHONPATH", "")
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
            for rel in ("feat_deals.py", "feat_intake.py", "feat_viewings.py", "feat_match.py"):
                target = head / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(subprocess.check_output(["git", "show", "HEAD:" + rel], cwd=root))
            head_result = self._run_flow(str(head), os.path.join(work, "head.sqlite"), work,
                                         str(root))
            current_result = self._run_flow(str(root), os.path.join(work, "current.sqlite"), work)

        for table in self.tables:
            self.assertTrue(head_result["tables"][table], table)
            self.assertTrue(current_result["tables"][table], table)
        self._assert_photo_entry_ids(head_result["tables"])
        self._assert_photo_entry_ids(current_result["tables"])
        self.assertEqual(self._normalise_tables(head_result["tables"]),
                         self._normalise_tables(current_result["tables"]))
        self.assertEqual(self._normalise_messages(head_result["messages"]),
                         self._normalise_messages(current_result["messages"]))


_SAME_INPUT_RUNNER = r'''
import asyncio, json, os
import db
from webapp import api
import feat_intake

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
            "photo_add_urls": [url]}})
    except Exception:
        web, status = {}, 400
    async def no_sleep(*args, **kwargs): pass
    feat_intake.asyncio.sleep = no_sleep
    ctx = Ctx()
    await feat_intake._process_buffer(bot_uid, {
        "texts": ["Cho thuê căn 2PN ở Sơn Trà, 12tr/tháng"],
        "photos": ["same-input-photo"], "chat_id": bot_uid}, ctx)
    lid = ctx.user_data["confirming"]["listing_id"]
    ctx.user_data["confirming"]["awaiting_highlights"] = False
    await feat_intake._finalize_after_confirm(Update(), ctx, bot_uid, lid, bot_uid, False)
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
            for rel in ("feat_intake.py", "webapp/api.py"):
                target = baseline / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(subprocess.check_output(
                    ["git", "show", "d3bb358:" + rel], cwd=root))
            runner = pathlib.Path(work, "same_input.py")
            runner.write_text(_SAME_INPUT_RUNNER, encoding="utf-8")
            def run(source, name, no_phone=False):
                env = os.environ.copy()
                env["BOT_DB_PATH"] = os.path.join(work, name + ".sqlite")
                env["PYTHONPATH"] = str(source) + os.pathsep + str(root)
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
        self.assertEqual((old["web_status"], old["bot_status"]),
                         ("pending_info", "submitted"))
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
        import feat_match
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
        with patch.dict(sys.modules, {"feat_payment": types.SimpleNamespace(
                payment_instructions_text=lambda deal: "fee:" + deal["id"])}):
            await feat_match.process_outbox_notifications(type("Ctx", (), {"bot": Bot()})())
        self.assertEqual([message["chat_id"] for message in sent], [self.uid])
        self.assertEqual(db.pop_unsent_notifications(), [])
        self.assertNotIn(known_id, [n["id"] for n in db.pop_unsent_notifications()])

    async def test_referral_check_dispatches_and_marks_sent(self):
        import feat_match
        calls = []

        async def on_listing_submitted(ctx, broker_id):
            calls.append((ctx, broker_id))

        nid = db.queue_notification("referral_check", payload={"broker_id": 991001})
        ctx = type("Ctx", (), {"bot": type("Bot", (), {})()})()
        with patch.dict(sys.modules, {"feat_referral": types.SimpleNamespace(
                on_listing_submitted=on_listing_submitted)}):
            await feat_match.process_outbox_notifications(ctx)
        self.assertEqual(calls, [(ctx, 991001)])
        self.assertNotIn(nid, [n["id"] for n in db.pop_unsent_notifications()])

    async def test_deal_fee_instructions_only_goes_to_its_owner(self):
        import feat_match
        other = self.uid + 1
        db.get_or_create_broker(other, "other", "Other")
        deal_id = db.create_deal(self.uid, client_name="A", listing_id="tg:x",
                                 commission_vnd=2000000)
        sent = []

        class Bot:
            async def send_message(self, **kwargs):
                sent.append(kwargs)

        with patch.dict(sys.modules, {"feat_payment": types.SimpleNamespace(
                payment_instructions_text=lambda deal: "payment:" + deal["id"])}):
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
        kinds = set()
        for base, _, files in os.walk(root):
            if os.path.basename(base) in {".git", "tests"}:
                continue
            for name in files:
                if not name.endswith(".py"):
                    continue
                text = open(os.path.join(base, name), encoding="utf-8").read()
                tree = ast.parse(text)
                for node in ast.walk(tree):
                    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                            and node.func.attr == "queue_notification" and node.args
                            and isinstance(node.args[0], ast.Constant)):
                        kinds.add(node.args[0].value)
        kinds.update({"referral_check", "deal_fee_instructions"})
        self.assertTrue(kinds)
        import feat_match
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
            "premium_request": {}, "referral_check": {"broker_id": self.uid},
            "deal_fee_instructions": {"broker_id": self.uid, "deal_id": deal_id},
            "propose_submitted": {},
        }
        for kind in kinds:
            self.assertIn(kind, payloads, kind)
            db.queue_notification(kind, payload=payloads[kind])
        fake_notify = types.SimpleNamespace(
            notify_new_booking=noted, notify_trial_expiring=noted,
            notify_velocity_warning=noted, penalize_false_refresh=noted,
            penalize_false_amenity=noted)
        with patch.object(feat_match.log, "error", side_effect=lambda *a: errors.append(a)), \
             patch.dict(sys.modules, {
                 "feat_notify": fake_notify,
                 "feat_referral": types.SimpleNamespace(on_listing_submitted=noted),
                 "feat_payment": types.SimpleNamespace(payment_instructions_text=lambda deal: "fee"),
             }):
            await feat_match.process_outbox_notifications(type("Ctx", (), {"bot": Bot()})())
        self.assertEqual(errors, [])
        self.assertEqual(db.pop_unsent_notifications(), [])
