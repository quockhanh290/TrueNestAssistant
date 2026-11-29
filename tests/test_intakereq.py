"""INTAKEREQ: one required-list policy and no silently stranded bot draft."""
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

import pytest
from core import config
import db
import db.listing_rules as listing_rules
from intake import feat_intake
from listings import write_core
from test_flows import LinhFlowTest
from webapp import api


class TestRequiredListingContract:
    def setup_method(self):
        self.path = os.path.join(tempfile.mkdtemp(), "intakereq.sqlite")
        self.patch = patch.object(config, "DB_PATH", self.path)
        self.patch.start()
        db.init_db()
        self.uid = 912300
        db.get_or_create_broker(self.uid, "intakereq", "Intake Req")

    def teardown_method(self):
        self.patch.stop()

    def test_missing_phone_uses_web_error_and_preserves_bot_question(self):
        """Web validation is shared with its own error text; bot prompts stay conversational."""
        expected = listing_rules.listing_error_text("primary_phone", "required")
        assert feat_intake._question_text("anh")["primary_phone"] == "Còn thiếu SĐT để khách liên hệ, anh cho em nhé?"
        try:
            api.create_listing(self.uid, {"fields": {
                "price_vnd": 12_000_000, "district": "Sơn Trà",
                "bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
                "furnishing": "full", "available_from": "2026-10-20",
                "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask",
                "photo_add_urls": ["/media/" + "a" * 32 + ".jpg"],
            }})
        except db.FieldError as exc:
            assert (exc.field, exc.reason) == ("primary_phone", "required")
            assert listing_rules.listing_error_text(exc.field, exc.reason) == expected
        else:
            raise AssertionError("web accepted a listing without primary_phone")

    def test_web_and_bot_read_the_same_required_list(self):
        """The web path must be exercised before claiming a shared required-list regression."""
        assert config.CRITICAL_FIELDS == listing_rules.REQUIRED_LISTING_FIELDS
        with pytest.raises(db.FieldError) as exc:
            api.create_listing(self.uid, {"fields": {
                "price_vnd": 12_000_000,
                "district": "Sơn Trà",
                "photo_add_urls": ["/media/" + "d" * 32 + ".jpg"],
            }})
        assert exc.value.field == "primary_phone"
        result = write_core.submit_listing(self.uid, parsed={}, source="bot")
        assert result["missing_fields"] == list(listing_rules.REQUIRED_LISTING_FIELDS)

    def test_web_uses_profile_phone_when_form_omits_it(self):
        db.set_broker_phone(self.uid, "0905123456")
        body, status = api.create_listing(self.uid, {"fields": {
            "price_vnd": 12_000_000, "district": "Sơn Trà",
            "bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
            "furnishing": "full", "available_from": "2026-10-20",
            "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask",
            "photo_add_urls": ["/media/" + "b" * 32 + ".jpg"],
        }})
        assert status == 201
        assert body["listing"]["phone"] == "0905123456"

    def test_form_phone_uses_server_error_and_survives_profile_failure(self):
        forms = Path(__file__).parents[1] / "webapp" / "static" / "v2" / "forms.js"
        pages = Path(__file__).parents[1] / "webapp" / "static" / "v2" / "pages-forms.js"
        forms_text, pages_text = forms.read_text(encoding="utf-8"), pages.read_text(encoding="utf-8")
        assert "f.serverRequired && !cfg.validateServerRequired" in forms_text
        assert "serverRequired: true" in pages_text
        assert "API.profile().then(function (profile) { return profile; }, function () { return { phone: ''; }; })" not in pages_text
        assert "return { phone: '' };" in pages_text
        assert "hint: REQUIRED_PHONE_TEXT" not in pages_text


class TestBotRequiredAnswers(LinhFlowTest):
    async def asyncSetUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "intakereq_flow.sqlite")
        self.db_patch = patch.object(config, "DB_PATH", self.path)
        self.db_patch.start()
        await super().asyncSetUp()

    async def asyncTearDown(self):
        await super().asyncTearDown()
        self.db_patch.stop()

    async def _paste_and_confirm(self, uid):
        from db import listing_defaults as _ld
        _ld.mark_onboarding(uid, "asked")   # DEFAULTS1: this test is not about the first-save defaults question
        await self.text(uid, "Cho thuê căn 2PN full nội thất")
        await self.photo(uid, "intakereq-photo")
        await self.fire_flush(uid)
        await self.cb(uid, "buf:done")
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, f"cfm:hl_done:{lid}")
        await self.cb(uid, f"cfm:save:{lid}")
        return lid

    async def test_paste_hands_off_when_required_questions_do_not_fit(self):
        """More than two question messages hands the draft to the mini app."""
        uid = self.broker()  # no saved profile phone: all three are missing
        lid = await self._paste_and_confirm(uid)
        # CHATFIX Q-A2: the missing price is asked alone first; answering it leaves the rest
        # (phone, ...) that still does not fit and goes to the mini app.
        assert self.ctx(uid).user_data["awaiting"]["field"] == "price_vnd"
        await self.text(uid, "12tr")
        assert self.ctx(uid).user_data["awaiting"]["field"] == "web_required_fields"
        assert db.get_listing(lid)["status"] in ("draft", "pending_info")

    async def test_cancel_midway_keeps_an_unsendable_draft(self):
        """The cancellation path preserves work but never exposes it to clients."""
        uid = self.broker()
        lid = await self._paste_and_confirm(uid)
        await feat_intake.release_pending_steps(self.ctx(uid), uid, uid)
        listing = db.get_listing(lid)
        assert listing["status"] in ("draft", "pending_info")
        assert not db.matching.is_sendable(listing)
        active = db.search_listings(uid, {"status": "active"})
        assert lid not in {row["id"] for row in active}
