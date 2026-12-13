"""Behaviour tests for the 20/10 required listing specification."""
import datetime as dt
import asyncio
import json
import os
import tempfile
import pathlib
import re
import subprocess
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

import db
from core import config
import db.listing_rules as rules
from intake import feat_intake
from listings import feat_listings
from listings import write_core
from intake import parser
from db.listings import _check_parsed_value
from webapp import api


def _fields(**extra):
    value = {
        "price_vnd": 12_000_000, "primary_phone": "0905123456",
        "district": "Sơn Trà", "bedrooms": 0, "bathrooms": 1,
        "property_type": "studio", "furnishing": "full",
        "available_from": rules.vntime.today().isoformat(),
        "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask",
    }
    value.update(extra)
    return value


def test_complete_studio_without_area_submits_and_area_is_not_missing():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990101; db.get_or_create_broker(uid, "req", "Req")
        result = write_core.submit_listing(uid, parsed=_fields(), photos=["p"],
                                            source="bot", duplicate_action="new")
        assert result["submitted"]
        assert "area_m2" not in write_core._critical_missing(db.get_listing(result["listing_id"]))


def test_now_date_is_shared_by_bot_rule_and_web_create():
    vietnam_today = dt.date(2031, 10, 21)
    with patch.object(rules.vntime, "today", return_value=vietnam_today):
        assert rules.normalize_available_from("now") == vietnam_today.isoformat()
        assert rules.normalize_available_from("Trống ngay") == vietnam_today.isoformat()


def test_post_parser_reads_all_vietnamese_available_now_forms_and_date():
    for text in ("trống ngay", "trống ngay,,", "dọn vào ngay", "vào ở ngay"):
        assert parser.parse_availability(text)[0] == "available"
        assert parser.parse_listing(text)["fields"]["available_from"]
    assert parser.parse_availability("trống từ 1/11")[0] == "from 1/11"


def test_post_parser_reads_date_after_trong_and_dau_thang_forms():
    assert parser.parse_availability("còn trống từ 15/11")[0] == "from 15/11"
    assert parser.parse_availability("sẵn sàng từ 1/12")[0] == "from 1/12"
    assert parser.parse_availability("trống 1/12")[0] == "from 1/12"
    assert rules.normalize_available_from("đầu tháng 11", today=dt.date(2032, 10, 20)) == "2032-11-01"


def test_empty_required_edit_is_refused_but_old_listing_other_edit_is_allowed():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990102; db.get_or_create_broker(uid, "req", "Req")
        lid = db.create_listing(uid, status="submitted", parsed={"price_vnd": 1_000_000}, photos=["p"])
        assert rules.edit_listing_field(uid, lid, "price_vnd", 2_000_000, source="bot")["ok"]
        refused = rules.edit_listing_field(uid, lid, "furnishing", "", source="bot")
        assert refused["kind"] == "missing_info"


def test_every_required_intake_keyboard_is_at_most_six_buttons_and_three_per_row():
    for field in ("bedrooms", "bathrooms", "property_type", "furnishing",
                  "available_from", "min_lease_months", "deposit_months", "pet_policy"):
        markup = feat_intake._missing_keyboard("tg:abc123", field)
        buttons = [button for row in markup.inline_keyboard for button in row]
        assert len(buttons) <= 6
        assert all(len(row) <= 3 for row in markup.inline_keyboard)


class _Bot:
    def __init__(self): self.sent = []; self.recipients = []
    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self.recipients.append(chat_id)
        self.sent.append((text, reply_markup))
        return SimpleNamespace(message_id=len(self.sent))


def test_available_date_reader_uses_vietnam_clock_not_machine_clock():
    host_today = dt.date(2032, 10, 20)
    vietnam_today = dt.date(2032, 10, 21)
    with patch.object(rules.vntime, "today", return_value=vietnam_today):
        assert rules.normalize_available_from("Trống ngay") == vietnam_today.isoformat()
        assert rules.normalize_available_from("Trống ngay") != host_today.isoformat()
        assert _check_parsed_value("available_from", vietnam_today.isoformat()) == vietnam_today.isoformat()


def test_bot_handoff_marker_is_not_visible_in_web_private_notes():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990105; db.get_or_create_broker(uid, "req", "Req")
        lid = db.create_listing(uid, parsed=_fields(), photo_file_ids=["p"], status="draft")
        db.update_listing(lid, private_note="broker note\n[bot_handoff_pending]")
        detail = api.listing_detail(db.get_listing(lid))
        assert detail["private_note"] == "broker note"
        incomplete = _fields(); incomplete.pop("deposit_months")
        lid2 = db.create_listing(uid, parsed=incomplete, photo_file_ids=["p"], status="draft")
        db.update_listing(lid2, private_note="[bot_handoff_pending]")
        _, status = api.update_listing(uid, lid2, {"private_note": "broker note 2"})
        assert status == 200
        stored = db.get_listing(lid2)["private_note"]
        assert stored.count("[bot_handoff_pending]") == 1
        assert "broker note 2" in api.listing_detail(db.get_listing(lid2))["private_note"]


class _Message:
    def __init__(self, sink=None): self.sink = sink
    async def reply_text(self, text, reply_markup=None, **kwargs):
        if self.sink is not None:
            self.sink.append((text, reply_markup))
        return None


def _update(uid, sink=None):
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid),
                           effective_chat=SimpleNamespace(id=uid),
                           message=_Message(sink))


def test_forwarded_post_without_bedrooms_asks_five_buttons_and_studio_saves_zero():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990103; db.get_or_create_broker(uid, "req", "Req")
        parsed = _fields(); parsed.pop("bedrooms"); parsed.pop("property_type")
        lid = db.create_listing(uid, raw_text="forwarded Facebook post", photo_file_ids=["p"], parsed=parsed)
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        asyncio.run(feat_intake._ask_missing(uid, uid, lid, "bedrooms", ctx, []))
        buttons = [b for row in ctx.bot.sent[-1][1].inline_keyboard for b in row]
        assert [b.text for b in buttons] == ["Studio", "1PN", "2PN", "3PN", "4PN+"]
        assert db.get_listing(lid)["status"] != "submitted"
        asyncio.run(feat_intake._handle_answer(_update(uid), ctx, ctx.user_data["awaiting"], "0"))
        saved = db.get_listing(lid)
        assert saved["status"] == "submitted"
        assert saved["parsed"]["bedrooms"] == 0
        assert saved["parsed"]["property_type"] == "studio"


def test_real_intake_typed_deposit_answer_is_stored_as_one_and_a_half():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990104; db.get_or_create_broker(uid, "req", "Req")
        values = _fields(); values.pop("deposit_months")
        lid = db.create_listing(uid, parsed=values, photo_file_ids=["p"], status="pending_info")
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        awaiting = {"listing_id": lid, "field": "deposit_months", "remaining": []}
        asyncio.run(feat_intake._handle_answer(_update(uid), ctx, awaiting, "1,5"))
        assert db.get_listing(lid)["parsed"]["deposit_months"] == 1.5


def test_real_callback_path_saves_after_button_taps_and_opens_next_draft():
    class Query:
        def __init__(self, data, uid):
            self.data = data; self.from_user = SimpleNamespace(id=uid)
            self.message = _Message(); self.edited = []; self.answers = []
        async def answer(self, *args, **kwargs): self.answers.append((args, kwargs))
        async def edit_message_text(self, text, reply_markup=None, **kwargs):
            self.edited.append((text, reply_markup))
    class Update:
        def __init__(self, query, uid):
            self.callback_query = query
            self.effective_user = SimpleNamespace(id=uid)
            self.effective_chat = SimpleNamespace(id=uid)
            self.message = None
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990109; db.get_or_create_broker(uid, "req", "Req")
        first_values = _fields(); first_values.pop("bedrooms"); first_values.pop("property_type")
        first = db.create_listing(uid, parsed=first_values, photo_file_ids=["p"], status="pending_info")
        # A different home: since DUPUPDATE (Q4, owner 05/11) a queued draft
        # with the same fields is a duplicate candidate and gets asked about.
        next_id = db.create_listing(
            uid, parsed=_fields(district="Hải Châu", price_vnd=25_000_000,
                                bedrooms=2, property_type="apartment"),
            photo_file_ids=["p2"], status="draft")
        ctx = SimpleNamespace(user_data={"confirming_queue": [{"listing_id": next_id}]}, bot=_Bot())
        asyncio.run(feat_intake._ask_missing(uid, uid, first, "bedrooms", ctx, ["property_type"]))
        q = Query(f"editval:{first}:bedrooms:0:0:s:a", uid)
        asyncio.run(feat_listings.edit_value_cb(Update(q, uid), ctx))
        q.data = f"editval:{first}:property_type:studio:0:s:a"
        asyncio.run(feat_listings.edit_value_cb(Update(q, uid), ctx))
        assert db.get_listing(first)["status"] == "submitted"
        # SAVEMSG 12/12: a tapped save no longer overwrites the tapped message; «Đã lưu» is a new message
        assert not any("Đã lưu" in text for text, _ in q.edited)
        saved_messages = [(text, markup) for text, markup in ctx.bot.sent
                           if "Đã lưu" in text]
        assert len(saved_messages) == 1
        saved_text, saved_markup = saved_messages[0]
        assert "Gợi ý bổ sung sau" in saved_text
        assert "Bỏ qua" in saved_text or any(
            b.text == "Bỏ qua" for row in (saved_markup.inline_keyboard if saved_markup else [])
            for b in row)
        assert saved_text.count("Đã lưu") == 1
        assert ctx.user_data["confirming"]["listing_id"] == next_id


def test_five_missing_fields_are_grouped_into_at_most_three_keyboard_messages():
    ctx = SimpleNamespace(user_data={}, bot=_Bot())
    # CHATFIX Q-A2 (Khanh 11/11): a missing price is asked alone first, so the grouping rule
    # is exercised on the remaining four required fields.
    asyncio.run(feat_intake._ask_missing(1, 1, "tg:one", "primary_phone", ctx,
                                         ["bedrooms", "bathrooms", "deposit_months"]))
    assert len(ctx.bot.sent) <= 3
    assert all(sum(len(row) for row in markup.inline_keyboard) <= 6 and
               all(len(row) <= 3 for row in markup.inline_keyboard)
               for _, markup in ctx.bot.sent)


def test_two_nine_button_questions_keep_the_original_split_after_a_tap():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); db.get_or_create_broker(990111, "split", "Split")
        values = _fields(); values.pop("bedrooms"); values.pop("property_type")
        lid = db.create_listing(990111, parsed=values, photo_file_ids=["p"])
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        asyncio.run(feat_intake._ask_missing(
            990111, 990111, lid, "bedrooms", ctx, ["property_type"]))
        first_text = ctx.bot.sent[0][0]
        first_field = ctx.user_data["awaiting"]["field"]
        assert sum(len(row) for row in ctx.bot.sent[0][1].inline_keyboard) <= 6
        asyncio.run(feat_intake._handle_answer(
            _update(990111), ctx, ctx.user_data["awaiting"],
            "2" if first_field == "bedrooms" else "apartment"))
        assert len(ctx.bot.sent) >= 2
        assert ctx.bot.recipients[1] == 990111
        next_field = "property_type" if first_field == "bedrooms" else "bedrooms"
        # feat_intake.py:1528-1542 defines the required question by field.
        assert feat_intake._question_text("anh")[next_field] in ctx.bot.sent[1][0]
        assert feat_intake._question_text("anh")[first_field] not in ctx.bot.sent[1][0]
        assert sum(len(row) for row in ctx.bot.sent[1][1].inline_keyboard) <= 6


def test_first_two_question_group_stays_active_until_both_answers_in_any_tap_order():
    """An old callback message remains an intake message, not a menu button."""
    class Query:
        def __init__(self, data, uid):
            self.data = data
            self.from_user = SimpleNamespace(id=uid)
            self.message = _Message()
            self.edited = []
            self.answers = []
        async def answer(self, *args, **kwargs): self.answers.append((args, kwargs))
        async def edit_message_text(self, text, reply_markup=None, **kwargs):
            self.edited.append((text, reply_markup))

    class Update:
        def __init__(self, q, uid):
            self.callback_query = q
            self.effective_user = SimpleNamespace(id=uid)
            self.effective_chat = SimpleNamespace(id=uid)
            self.message = None

    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")), \
         patch.object(feat_intake.asyncio, "sleep", new=AsyncMock()):
        db.init_db(); uid = 990121; db.get_or_create_broker(uid, "split", "Split")
        values = _fields()
        for name in ("available_from", "pet_policy", "deposit_months"):
            values.pop(name)
        lid = db.create_listing(uid, parsed=values, photo_file_ids=["p"], status="pending_info")
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        asyncio.run(feat_intake._ask_missing(uid, uid, lid, "available_from", ctx,
                                             ["deposit_months", "pet_policy"]))
        first = ctx.user_data["awaiting"]
        assert set(first["prompt_fields"]) == {"available_from", "deposit_months"}
        assert len(ctx.bot.sent) == 1
        assert ctx.bot.recipients[0] == uid
        grouped_text = ctx.bot.sent[0][0]
        # feat_intake.py:1528-1542 and _ask_missing keep only the active group.
        assert feat_intake._question_text("anh")["available_from"] in grouped_text
        assert feat_intake._question_text("anh")["deposit_months"] in grouped_text
        assert feat_intake._question_text("anh")["pet_policy"] not in grouped_text
        # Answer the second question in the first group first.
        q = Query(f"editval:{lid}:deposit_months:1:0:s:a", uid)
        asyncio.run(feat_listings.edit_value_cb(Update(q, uid), ctx))
        assert len(ctx.bot.sent) == 1
        assert "deposit_months" not in ctx.user_data["awaiting"]["prompt_fields"]
        # The old first-message date button is still an intake answer.
        q.data = f"editval:{lid}:available_from:now:0:s:a"
        asyncio.run(feat_listings.edit_value_cb(Update(q, uid), ctx))
        assert len(ctx.bot.sent) == 2
        assert q.edited and "Ngày nào" in q.edited[-1][0], \
            "stale intake tap must remain an intake question, not the management card"
        # Only now is the second group allowed to appear.
        assert ctx.user_data["awaiting"]["prompt_fields"] == ["pet_policy"]
        original_deposit = db.get_listing(lid)["parsed"].get("deposit_months")
        q.data = f"editval:{lid}:deposit_months:3:0:s:a"
        asyncio.run(feat_listings.edit_value_cb(Update(q, uid), ctx))
        assert db.get_listing(lid)["parsed"].get("deposit_months") == original_deposit
        assert any("đã được trả lời" in str(args[0]).lower()
                   for args, _ in q.answers if args)
        shown = "\n".join(text for text, _ in ctx.bot.sent)
        assert shown.lower().count("ngày") == 1


def test_pending_info_complete_bot_edit_publishes_like_web_edit():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990122; db.get_or_create_broker(uid, "parity", "Parity")
        bot_id = db.create_listing(uid, parsed=_fields(), photo_file_ids=["b"], status="pending_info")
        web_id = db.create_listing(uid, parsed=_fields(), photo_file_ids=["w"], status="pending_info")
        assert rules.edit_listing_field(uid, bot_id, "price_vnd", 13_000_000,
                                        source="bot")["ok"]
        result, status = api.update_listing(uid, web_id, {"price_vnd": 13_000_000})
        assert status == 200
        assert db.get_listing(bot_id)["status"] == db.get_listing(web_id)["status"] == "submitted"
        assert result["listing"]["status"] == "submitted"


def test_more_than_two_missing_question_groups_handoff_to_draft_edit_form_and_save():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990108; db.get_or_create_broker(uid, "req", "Req")
        values = _fields()
        for name in ("bedrooms", "bathrooms", "property_type", "furnishing",
                     "available_from", "min_lease_months", "deposit_months"):
            values.pop(name)
        lid = db.create_listing(uid, parsed=values, photo_file_ids=["p"], status="draft")
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        asyncio.run(feat_intake._ask_missing(uid, uid, lid, "bedrooms", ctx,
                                             ["bathrooms", "property_type", "furnishing",
                                              "available_from", "min_lease_months", "deposit_months"]))
        text, markup = ctx.bot.sent[-1]
        assert "Căn còn thiếu" in text
        button = markup.inline_keyboard[0][0]
        assert button.web_app.url.endswith(f"/listings/{lid}/edit")
        result, status = api.update_listing(uid, lid, _fields())
        assert status == 200
        assert result["listing"]["status"] == "submitted"


def test_web_missing_bathrooms_returns_one_required_field_error_and_bot_uses_same_reason():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990104; db.get_or_create_broker(uid, "req", "Req")
        fields = _fields(); fields.pop("bathrooms")
        try:
            api.create_listing(uid, {"fields": {**fields, "photo_urls": ["/media/" + "a" * 32 + ".jpg"]}})
        except db.FieldError as error:
            assert error.field == "bathrooms"
            assert error.reason == "required"
        else:
            raise AssertionError("web create phải từ chối bathrooms thiếu")
        assert "bathrooms" in write_core._critical_missing({"parsed": fields, "photo_urls": ["x"]})


def test_trong_ngay_and_typed_bot_date_share_web_iso_storage_and_pet_chua_ro_is_filled():
    vietnam_today = dt.date(2031, 10, 21)
    with patch.object(rules.vntime, "today", return_value=vietnam_today):
        assert rules.normalize_available_from("Trống ngay") == vietnam_today.isoformat()
    frozen = vietnam_today
    typed = (frozen + dt.timedelta(days=1)).strftime("%d/%m/%Y")
    expected = (frozen + dt.timedelta(days=1)).isoformat()
    assert rules.normalize_available_from(typed) == expected
    parsed = _fields(available_from=expected, pet_policy="ask")
    assert "available_from" not in write_core._critical_missing({"parsed": parsed, "photo_file_ids": ["p"]})
    assert "pet_policy" not in write_core._critical_missing({"parsed": parsed, "photo_file_ids": ["p"]})


def test_typed_date_answer_is_stored_by_the_real_intake_handler():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")), \
         patch.object(rules.vntime, "today", return_value=dt.date(2031, 10, 21)):
        db.init_db(); uid = 990125; db.get_or_create_broker(uid, "req", "Req")
        values = _fields(); values.pop("available_from")
        lid = db.create_listing(uid, parsed=values, photo_file_ids=["p"], status="pending_info")
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        awaiting = {"listing_id": lid, "field": "available_from", "remaining": []}
        asyncio.run(feat_intake._handle_answer(_update(uid), ctx, awaiting, "15/11"))
        assert db.get_listing(lid)["parsed"]["available_from"] == "2031-11-15"


def test_optional_soft_message_has_skip_button_after_listing_is_saved():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990105; db.get_or_create_broker(uid, "req", "Req")
        lid = db.create_listing(uid, parsed=_fields(), photo_file_ids=["p"])
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        with patch("listings.feat_write._maybe_write_post_finish", new=AsyncMock(return_value=False)), \
             patch.object(feat_intake.asyncio, "sleep", new=AsyncMock()):
            asyncio.run(feat_intake._try_final_submit(_update(uid, ctx.bot.sent), ctx, uid, lid, uid, "anh", False))
        assert db.get_listing(lid)["status"] == "submitted"
        saved_messages = [(text, markup) for text, markup in ctx.bot.sent
                           if "Đã lưu" in text]
        assert len(saved_messages) == 1
        saved_text, saved_markup = saved_messages[0]
        assert "Gợi ý bổ sung sau" in saved_text
        assert saved_text.count("Đã lưu") == 1
        assert any(b.text == "Bỏ qua"
                   for row in (saved_markup.inline_keyboard if saved_markup else [])
                   for b in row)


def test_optional_followup_accepts_typed_fee_and_saved_listing_is_not_replaced():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990107; db.get_or_create_broker(uid, "req", "Req")
        lid = db.create_listing(uid, parsed=_fields(), photo_file_ids=["p"])
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        with patch("listings.feat_write._maybe_write_post_finish", new=AsyncMock(return_value=False)), \
             patch.object(feat_intake.asyncio, "sleep", new=AsyncMock()):
            asyncio.run(feat_intake._try_final_submit(_update(uid), ctx, uid, lid, uid, "anh", False))
        asyncio.run(feat_intake._handle_answer(
            _update(uid), ctx, ctx.user_data["awaiting"], "5000"))
        assert db.get_listing(lid)["parsed"]["electricity_price"] == 5000
        assert db.get_listing(lid)["status"] == "submitted"


def test_real_add_form_blocks_missing_required_pet_policy_without_calling_api():
    # pages-forms.js:307-314 registers the add form; forms.js:255-270 validates it.
    root = pathlib.Path(__file__).resolve().parents[1]
    script = r'''
const fs = require('fs'), vm = require('vm');
function host() { let html = '', listeners = {}; return {
  listeners, set innerHTML(v) { html = v; }, get innerHTML() { return html; },
  querySelector(sel) { if (sel === '[data-banner]') return {html:'', set innerHTML(v){this.html=v;}};
    if (sel === '[data-body]') return this; if (sel === '[data-photo-picker="photos"]') return host();
    if (sel === 'input' || sel === 'input[type="file"]') return {files:[], addEventListener(){}}; return null; },
  querySelectorAll() { return []; }, addEventListener(t, f) { (listeners[t] || (listeners[t]=[])).push(f); },
  classList: {toggle(){}, add(){}, remove(){}}, scrollIntoView() {}
}; }
const routes = {}, el = host(); let called = false;
const icons = new Proxy({}, {get: () => () => ''});
const window = {TrueNestUI:{ICON:icons,esc:s=>String(s),sec:s=>s,chip:s=>s,rows:s=>s,note:s=>s,skCard:s=>s,skWrap:s=>s,skRows:s=>s,dayKey:()=> '2031-10-21',listingTitle:()=> 'Căn'},
  TrueNestPlatform:{setClosingConfirm(){},haptic:{tap(){},error(){},success(){},select(){}},openBotLink(){}},
  TrueNestApp:{route:(p,t,f)=>routes[p]=f,current:()=>'',refreshChrome(){},replace(){}},
  TrueNestAPI:{newKey:()=> 'k',listingCodes:()=>Promise.resolve({property_type:{},pet_policy:{}}),profile:()=>Promise.resolve({phone:'0905123456'}),createListing:()=>{called=true;return Promise.resolve({});}}};
vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'), {window,setTimeout,Promise,console});
window.TrueNestForms.take = () => ({values:{price_vnd:'12000000',primary_phone:'0905123456',district:'Sơn Trà',bedrooms:'2',bathrooms:'1',property_type:'apartment',furnishing:'full',available_from:'2031-10-21',min_lease_months:'1',deposit_months:'1'}});
vm.runInNewContext(fs.readFileSync(process.argv[2],'utf8'), {window,setTimeout,Promise,console});
const page=routes['/listings/new']({el,path:'/listings/new',query:{}});
setTimeout(()=>{page.buttons().main.onClick();setTimeout(()=>console.log(JSON.stringify({called,html:el.innerHTML})),0);},0);
'''
    got = json.loads(subprocess.check_output(["node", "-e", script,
        str(root / "webapp/static/v2/forms.js"), str(root / "webapp/static/v2/pages-forms.js")], text=True, encoding="utf-8"))
    # forms.js:104-107 renders the real chip values; pages-forms.js:23 defines BATHS.
    bath_group = re.search(r'data-chips="bathrooms">(.*?)</div>', got["html"])
    web_baths = re.findall(r'data-v="([^"]+)"', bath_group.group(1))
    bot_baths = [button.callback_data.rsplit(":", 5)[1]
                 for row in feat_intake._missing_keyboard("tg:bath", "bathrooms").inline_keyboard
                 for button in row]
    assert web_baths == bot_baths == ["1", "2", "3", "4"]
    # forms.js:267-280 blocks before cfg.send when clientValidate returns errors.
    assert got["called"] is False
    # pages-forms.js:149 marks pet_policy required on the add form.
    assert "Nuôi thú cưng" in got["html"]


def test_each_required_field_is_refused_when_it_is_the_only_missing_field():
    required_fields = tuple(rules.REQUIRED_LISTING_FIELDS)
    assert required_fields
    for field in required_fields:
        values = _fields()
        values.pop(field, None)
        listing = {"parsed": values, "photo_file_ids": [] if field == "photos" else ["p"]}
        assert field in write_core._critical_missing(listing), field


def test_typed_short_dates_use_vietnamese_year_and_leap_day_rules():
    reference = dt.date.today().replace(month=10, day=20)
    assert rules.normalize_available_from("15/01", today=reference) == f"{reference.year + 1}-01-15"
    assert rules.normalize_available_from("1/11/26", today=reference) == f"{reference.year}-11-01"
    try:
        _check_parsed_value("available_from", rules.normalize_available_from(
            f"29/02/{reference.year + 1}", today=reference))
    except db.FieldError:
        pass
    else:
        raise AssertionError("ngày 29/02 của năm không nhuận phải bị từ chối")


def test_typed_pet_policy_vietnamese_values_are_accepted():
    for answer, expected in (("chưa rõ", "ask"), ("có", "allowed"), ("không", "not_allowed")):
        with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
            db.init_db(); uid = 990106; db.get_or_create_broker(uid, "req", "Req")
            values = _fields(); values.pop("pet_policy")
            lid = db.create_listing(uid, parsed=values, photo_file_ids=["p"])
            ctx = SimpleNamespace(user_data={}, bot=_Bot())
            asyncio.run(feat_intake._handle_answer(_update(uid), ctx,
                                                   {"listing_id": lid, "field": "pet_policy"}, answer))
            assert db.get_listing(lid)["parsed"]["pet_policy"] == expected
def test_post_parser_rejects_numbers_that_follow_inside_or_unit_words():
    probes = (
        "còn trống 2/3 phòng", "nằm trong 2/3 khu đô thị",
        "trong 3/4 tầng", "thuê trong 6/12 tháng",
        "đặt cọc trong ngày", "liên hệ trong ngày",
        "phản hồi trong ngày", "xem nhà trong ngày",
    )
    assert all(parser.parse_availability(text)[0] is None for text in probes)
    assert parser.parse_availability("trống đầu tháng 11")[0] == "from 1/11"


def test_availability_fraction_tail_never_becomes_a_date():
    # parser.py:321-347 must inspect the first tail token after the fraction.
    for text in ("còn trống 2/3 phòng, giá 5tr",
                 "trống 2/3 căn, liên hệ",
                 "còn trống 2/3 phòng. Giá 5tr",
                 "còn trống 2/3 tầng, giá 6tr/tháng"):
        assert parser.parse_availability(text)[0] is None
    assert parser.parse_availability("trong 2/3 phòng còn trống")[0] == "available"
    assert parser.parse_availability("còn trống, giá 6tr/tháng")[0] == "available"
    assert parser.parse_availability("còn trống. Giá từ 1/12")[0] == "available"


def test_year_lease_requires_month_unit_and_explicit_months_win_ranges():
    # parser.py:385 requires a month unit for the explicit lease regex.
    assert parser.parse_deposit_lease("hợp đồng 1 năm")["min_lease_months"][0] == 12
    assert parser.parse_deposit_lease("HĐ 3 năm")["min_lease_months"][0] == 36
    assert parser.parse_deposit_lease("thuê tối thiểu 3 tháng, 6 tháng - 1 năm")["min_lease_months"][0] == 3
    assert isinstance(parser.parse_deposit_lease("hợp đồng 1 năm")["min_lease_months"][0], int)
    assert "min_lease_months" not in parser.parse_deposit_lease("thuê tối thiểu 3")
    assert "min_lease_months" not in parser.parse_deposit_lease("nhà mới xây 3 năm")
    assert "min_lease_months" not in parser.parse_deposit_lease("2 năm kinh nghiệm")
    assert "min_lease_months" not in parser.parse_deposit_lease(
        "hợp đồng lâu dài, thanh toán 6 tháng - 1 năm/lần")


def test_coordinator_date_boundaries_use_vietnam_date():
    reference = dt.date(2031, 10, 21)
    # db/listing_rules.py:66-76 uses the shared Vietnam reference date.
    with patch.object(rules.vntime, "today", return_value=reference):
        assert rules.normalize_available_from("30/9") == reference.isoformat()
        assert rules.normalize_available_from("21/9") == reference.isoformat()
        assert rules.normalize_available_from("1/10") == reference.isoformat()
        assert rules.normalize_available_from("đầu tháng 10") == reference.isoformat()
        assert rules.normalize_available_from("15/7") == reference.isoformat()
        assert rules.normalize_available_from("1/1") == "2032-01-01"
        assert rules.normalize_available_from("1/3") == "2032-03-01"


def test_pet_negation_requires_a_pet_object():
    # parser.py:300 must not turn unrelated uses of ``không`` into a pet rule.
    # Khanh decided 19/11 (option A): a bare "không nuôi" ending the phrase means "no pets";
    # "không nuôi được cây/gà" (a different object) is still not a pet rule.
    reads = ("không nuôi pet", "không cho nuôi thú cưng", "không nhận vật nuôi",
             "không nhận thú cưng", "hỏi chủ nhà về thú cưng", "không nuôi")
    empties = ("không gian", "không nhận xe điện", "không chung chủ",
               "không nuôi được cây", "hỏi chủ nhà", "chưa rõ")
    assert all(parser.parse_pet(text)[0] == "not_allowed" for text in reads[:4] + reads[5:])
    assert parser.parse_pet(reads[4])[0] == "ask"
    assert all(parser.parse_pet(text)[0] is None for text in empties)
    assert parser.parse_pet("competitive price")[0] is None


@pytest.mark.parametrize("status", ("active", "uncertain", "deposited", "rented"))
def test_old_missing_keyboard_tap_is_blocked_for_each_terminal_status(status):
    class Query:
        def __init__(self, data, uid):
            self.data = data
            self.from_user = SimpleNamespace(id=uid)
            self.answers = []
        async def answer(self, text=None, *args, **kwargs):
            self.answers.append(text)
        async def edit_message_text(self, *args, **kwargs):
            raise AssertionError("stale intake tap opened the listing card")

    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990107; db.get_or_create_broker(uid, "req", "Req")
        lid = db.create_listing(uid, parsed=_fields(), photo_file_ids=["p"], status=status)
        button = feat_intake._missing_keyboard(lid, "deposit_months").inline_keyboard[0][0]
        query = Query(button.callback_data, uid)
        asyncio.run(feat_listings.edit_value_cb(
            SimpleNamespace(callback_query=query), SimpleNamespace(user_data={})))
        assert query.answers == ["Tin này đã lưu rồi ạ; bạn sửa từ thẻ tin nhé."]
        assert db.get_listing(lid)["parsed"]["deposit_months"] == 1


def test_old_missing_keyboard_tap_is_blocked_for_draft_after_restart():
    class Query:
        def __init__(self, data, uid):
            self.data = data
            self.from_user = SimpleNamespace(id=uid)
            self.answers = []
        async def answer(self, text=None, *args, **kwargs):
            self.answers.append(text)
        async def edit_message_text(self, *args, **kwargs):
            raise AssertionError("stale intake tap opened the listing card")

    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990107; db.get_or_create_broker(uid, "req", "Req")
        lid = db.create_listing(uid, parsed=_fields(), photo_file_ids=["p"], status="draft")
        button = feat_intake._missing_keyboard(lid, "deposit_months").inline_keyboard[0][0]
        import importlib
        importlib.reload(feat_listings)
        query = Query(button.callback_data, uid)
        asyncio.run(feat_listings.edit_value_cb(
            SimpleNamespace(callback_query=query), SimpleNamespace(user_data={})))
        assert query.answers == ["Phiên nhập tin này đã hết, bạn nhập lại giúp em nhé."]
        assert db.get_listing(lid)["parsed"]["deposit_months"] == 1


def test_old_intake_button_after_skip_is_consumed_after_restart():
    class Query:
        def __init__(self, data, uid):
            self.data = data
            self.from_user = SimpleNamespace(id=uid)
            self.answers = []
        async def answer(self, *args, **kwargs):
            self.answers.append((args, kwargs))
        async def edit_message_text(self, *args, **kwargs):
            raise AssertionError("nút intake cũ không được mở thẻ quản lý")

    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 990106; db.get_or_create_broker(uid, "req", "Req")
        lid = db.create_listing(uid, parsed=_fields(), photo_file_ids=["p"], status="submitted")
        data = f"editval:{lid}:deposit_months:3:0:s:a:i"
        skip_query = Query(f"editcancel:{lid}:0:s:a", uid)
        asyncio.run(feat_listings.edit_cancel_cb(
            SimpleNamespace(callback_query=skip_query),
            SimpleNamespace(user_data={"optional_followup": {"listing_id": lid}})))
        query = Query(data, uid)
        update = SimpleNamespace(callback_query=query, effective_user=SimpleNamespace(id=uid))
        asyncio.run(feat_listings.edit_value_cb(update, SimpleNamespace(user_data={})))
        assert query.answers and "đã lưu" in query.answers[0][0][0].lower()
        assert db.get_listing(lid)["parsed"]["deposit_months"] == 1
        import importlib
        importlib.reload(feat_listings)
        query2 = Query(data, uid)
        update2 = SimpleNamespace(callback_query=query2, effective_user=SimpleNamespace(id=uid))
        asyncio.run(feat_listings.edit_value_cb(update2, SimpleNamespace(user_data={})))
        assert query2.answers and "đã lưu" in query2.answers[0][0][0].lower()
        assert db.get_listing(lid)["parsed"]["deposit_months"] == 1
def test_owner_past_date_is_now_but_next_cycle_date_stays_next_year():
    reference = dt.date(2031, 10, 21)
    # db/listing_rules.py:45 normalize_available_from uses the shared Vietnam clock.
    assert rules.normalize_available_from("20/10", today=reference) == reference.isoformat()
    assert rules.normalize_available_from("1/1", today=reference) == "2032-01-01"


def test_post_parser_recovered_date_phrases_and_invalid_dates_are_safe():
    # parser.py:304 parse_availability must prefer no false date over guessing.
    assert parser.parse_availability("còn trống. Giá từ 1/12")[0] == "available"
    assert parser.parse_availability("trong 2/3 phòng còn trống")[0] == "available"
    assert parser.parse_availability("trống + trong 3/4 tầng")[0] is None
    assert parser.parse_availability("trống từ ngày 15/11")[0] == "from 15/11"
    assert parser.parse_availability("trong ngay")[0] == "available"
    assert parser.parse_availability("trống trong ngày")[0] == "available"
    assert parser.parse_availability("dọn trong ngày")[0] == "available"
    assert parser.parse_availability("vào ở trong ngày")[0] == "available"
    # parser.py:523 parse_listing stores only normalized ISO dates.
    assert parser.parse_listing("trống từ 30/2")['fields'].get("available_from") is None


def test_minimum_lease_years_need_lease_context_and_do_not_override_months():
    # parser.py:339 parse_deposit_lease applies the owner year rule.
    assert "min_lease_months" not in parser.parse_deposit_lease("nhà mới xây 3 năm")
    assert "min_lease_months" not in parser.parse_deposit_lease("2 năm kinh nghiệm")
    assert parser.parse_deposit_lease("thuê 2 năm")["min_lease_months"][0] == 24
    assert parser.parse_deposit_lease("tối thiểu 6 tháng - 1 năm")["min_lease_months"][0] == 6
