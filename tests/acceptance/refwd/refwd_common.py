"""REFWD harness (Opus, 21/11/2026). Spec: .coord/refwd/spec.md.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

Every bot step enters through the real handlers (bot.on_text, feat_intake.on_photo, bot.on_callback)
with the DUPUPDATE/INTAKE2/FWDFIX harness (temp SQLite, one fake clock, LISTING_AI=0).

Data: REAL Nha Tot posts of Da Nang (tests/acceptance/dupupdate2/nhatot_ads_extract.json).
  POST_P = ad 133620303, POST_X = ad 134349695: the same house on Phan Trong Tue (Hai Chau), two
  different post texts, the same three photos (same dHash/pHash). The broker's old home X was saved from
  POST_X; POST_P is the post he forwards again and again.
A re-forwarded Telegram photo is a NEW file id with the same picture, so every forward uses new file ids
and the fake media.photos.upload_photo gives them the real hashes of the ad.

Never import this file outside pytest (importing the app outside pytest wipes the real broker_bot.db).
"""
import datetime
import json
import pathlib
import sys
from unittest.mock import patch

_HERE = pathlib.Path(__file__).resolve().parent
for _p in (str(_HERE.parent / "dupupdate"), str(_HERE.parent / "intake2")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import test_dupupdate as dd  # noqa: E402  (DupCase, temp DB, fake clock)

db = dd.db
DAYS = dd.DAYS
LIVE = dd.LIVE

ADS = json.load(open(_HERE.parent / "dupupdate2" / "nhatot_ads_extract.json", encoding="utf-8"))["ads"]
P_AD, X_AD = "133620303", "134349695"
POST_P = ADS[P_AD]["description"]
POST_X = ADS[X_AD]["description"]
# Same post, the broker edited the price (17 -> 18 triệu): NOT the same content.
POST_P_PRICE = POST_P.replace("17 Triệu", "18 Triệu")
assert POST_P_PRICE != POST_P
# Cosmetic difference only (letter case, extra spaces/line breaks): the same content.
POST_P_SPACED = "  " + POST_P.upper().replace("\n", "\n\n") + "  "

_PAIRS = list(zip(ADS[P_AD]["dhashes"], ADS[P_AD]["phashes"]))
NEW_PHOTO = ("c3c3c3c3c3c3c3c3", "3c3c3c3c3c3c3c3c")      # a picture none of the homes has
HASH = {}
for _tag in ("x", "a", "b", "c", "d", "e", "f", "f2", "p", "q", "r", "s", "z"):
    for _i, _pair in enumerate(_PAIRS):
        HASH[f"{_tag}{_i}"] = _pair
    HASH[f"{_tag}new"] = NEW_PHOTO


def photos(tag):
    """Three new Telegram file ids for the ad's three pictures."""
    return tuple(f"{tag}{i}" for i in range(len(_PAIRS)))


async def _fake_upload(file_id, bot_token):
    dh, ph = HASH.get(file_id, (None, None))
    return None, dh, ph


FULL_FIELDS = {"bathrooms": 2, "furnishing": "full", "min_lease_months": 1, "deposit_months": 1,
               "pet_policy": "ask"}


class RefwdCase(dd.DupCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._p_real = patch("media.photos.upload_photo", _fake_upload)
        self._p_real.start()

    async def asyncTearDown(self):
        self._p_real.stop()
        await super().asyncTearDown()

    # -- the broker's homes -----------------------------------------------------------------
    def seed_hashes(self, lid, file_ids):
        for fid in file_ids:
            if fid in HASH:
                db.add_photo_hash(lid, "telegram:" + fid, *HASH[fid])

    def complete(self, lid, uid):
        """The broker fills the missing fields in the mini app; the shared writer publishes."""
        from listings import write_core
        row = db.get_listing(lid)
        parsed = dict(row["parsed"])
        parsed.update(FULL_FIELDS, available_from=datetime.date.today().isoformat())
        db.update_listing(lid, parsed=parsed)
        write_core.submit_listing(uid, lid, source="webapp", duplicate_action="new", check_missing=True)
        self.assertEqual(db.get_listing(lid)["status"], "submitted", "fixture: could not publish")

    async def saved_x(self, uid):
        """Old home X, saved and published from POST_X days ago."""
        files = photos("x")
        await self.fwd_album(uid, list(files), caption=POST_X, mg_id="x")
        await self.fire_media(uid)
        lid = self.confirming_id(uid)
        await self.cb(uid, f"cfm:save:{lid}")
        await self.drain(12)
        self.seed_hashes(lid, files)
        self.complete(lid, uid)
        self.clock.advance(DAYS)
        return lid

    async def forward(self, uid, text=POST_P, files=None, tag="a", door="album"):
        mark = len(self.outbox)
        if door == "album":
            await self.fwd_album(uid, list(files if files is not None else photos(tag)), caption=text,
                                 mg_id=f"mg-{tag}-{len(self.outbox)}")
            await self.fire_media(uid)
        elif door == "text":
            await self.fwd_text(uid, text)
            await self.fire_flush(uid)
        elif door == "hand_album":
            # Q6: pasted by hand (no forward); the broker confirms the summary card as usual.
            await self.album(uid, list(files if files is not None else photos(tag)), caption=text,
                             mg_id=f"hand-{tag}-{len(self.outbox)}")
            await self.fire_media(uid)
            await self.drain(12)
            cfm = self.ud(uid).get("confirming")
            if cfm and f"cfm:save:{cfm['listing_id']}" in self.data_since(mark):
                await self.cb(uid, f"cfm:save:{cfm['listing_id']}")
        else:
            self.fail(door)
        await self.drain(12)
        return mark

    async def tap_new(self, uid, mark):
        """Tap 'Vẫn tạo mới' on the question shown since mark; return the home it made."""
        before = {r["id"] for r in self.live(uid)}
        save = [d for d in self.dup_buttons(mark) if d.startswith("dup:save")]
        self.assertTrue(save, f"fixture: no 'Vẫn tạo mới' to make N1: {self.dup_buttons(mark)}")
        await self.cb(uid, save[-1])
        await self.drain(12)
        made = [r["id"] for r in self.live(uid) if r["id"] not in before]
        self.assertEqual(len(made), 1, f"fixture: 'Vẫn tạo mới' made {made}: {self.shape(uid)}")
        return made[0]

    async def x_and_n1(self, uid):
        """The state the owner described: X answered 'căn khác' once, N1 made from POST_P."""
        x_id = await self.saved_x(uid)
        mark = await self.forward(uid, tag="a")
        n1 = await self.tap_new(uid, mark)
        self.seed_hashes(n1, photos("a"))      # PHOTOINV stores them on arrival; make sure
        self.clock.advance(DAYS)
        return x_id, n1

    # -- what the broker sees / ends up with -------------------------------------------------
    def live(self, uid):
        return db.list_broker_listings(uid, limit=50, statuses=LIVE)

    def live_ids(self, uid):
        return sorted(r["id"] for r in self.live(uid))

    def messages(self, mark=0):
        return [m for m in self.outbox[mark:] if m.get("text")]

    def buttons(self, mark=0):
        out = []
        for m in self.outbox[mark:]:
            for row in getattr(m.get("markup"), "inline_keyboard", None) or []:
                out.extend(row)
        return out


    # -- RULE (Khanh 21/11): every bot message that names a home has a button opening that home -----
    @staticmethod
    def _rows(msg):
        return [b for row in getattr(msg.get("markup"), "inline_keyboard", None) or [] for b in row]

    @staticmethod
    def opens(button, listing_id):
        """True when the button opens the home's detail in the mini app (web_app /listings/<id>)."""
        from urllib.parse import quote
        url = getattr(getattr(button, "web_app", None), "url", None) or getattr(button, "url", None) or ""
        path = url.split("?")[0].rstrip("/")
        return any(path.endswith(f"/listings/{lid}") for lid in (listing_id, quote(listing_id, safe="")))

    def assert_links(self, msg, listing_id, why):
        self.assertTrue(any(self.opens(b, listing_id) for b in self._rows(msg)),
                        f"{why}: no button opens home {listing_id} in the mini app: "
                        f"{[(b.text, b.callback_data, getattr(getattr(b, 'web_app', None), 'url', None)) for b in self._rows(msg)]}")

    def message_with_button_for(self, mark, listing_id):
        """Messages since mark whose buttons carry listing_id (in callback data or a link)."""
        def carries(b):
            return (listing_id in (b.callback_data or "") or self.opens(b, listing_id))
        return [m for m in self.outbox[mark:] if any(carries(b) for b in self._rows(m))]

    def name_of(self, lid):
        from db import listing_rules
        return listing_rules.listing_display_name(db.get_listing(lid)["parsed"])

    def labels(self, msg):
        return [b.text or "" for b in self._rows(msg)]

    def button_data(self, msg, word):
        hits = [b.callback_data for b in self._rows(msg) if word.lower() in (b.text or "").lower()
                and b.callback_data]
        self.assertTrue(hits, f"no button with {word!r}: {self.labels(msg)}")
        return hits[0]

    def assert_same_post_notice(self, mark, n1, why):
        """Meaning of the owner's decisions 21/11 (Q1 merged question + Q3 + link rule), not a sentence:
        - no 'Vẫn tạo mới' (dup:save), no 'Cập nhật' chain question: ONE question about N1;
        - the message names N1 (display name) and asks whether it is still free;
        - answers 'Còn trống' / 'Đã thuê' / 'Bỏ', the extra 'Căn khác cùng toà', and a button opening N1."""
        data = self.dup_buttons(mark)
        self.assertFalse([d for d in data if d.startswith("dup:save")],
                         f"{why}: 'Vẫn tạo mới' still offered (the chain goes on): {data}")
        hits = self.message_with_button_for(mark, n1)
        self.assertTrue(hits, f"{why}: no message points at N1 {n1}: "
                              f"{[(m.get('text') or '')[:160] for m in self.messages(mark)]}")
        msg = hits[-1]
        text = msg.get("text") or ""
        self.assertIn(self.name_of(n1), text, f"{why}: N1 not named: {text}")
        self.assertIn("còn trống", text.lower(), f"{why}: does not ask whether N1 is still free: {text}")
        labels = [t.lower() for t in self.labels(msg)]
        for word in ("còn trống", "đã thuê", "bỏ"):
            self.assertTrue(any(word in t for t in labels), f"{why}: no {word!r} answer: {labels}")
        self.assertTrue(any("cùng toà" in t or "cùng tòa" in t for t in labels),
                        f"{why}: no 'Căn khác cùng toà': {labels}")
        self.assertFalse(any("tạo mới" in t or "cập nhật" in t for t in labels),
                         f"{why}: the old duplicate answers are still there: {labels}")
        self.assert_links(msg, n1, why)
        return msg
