"""DUPPREVIEW 16/12: shared frame of test_groupdup_16_12*.py (not collected: no test_ prefix).

Real group flow with REAL photo hashes (data/demo/img/area-0N.jpg through photos.py's own
hash code); only the Telegram download is replaced by reading those jpegs, and AI is off as in
the other group tests. The frame registers the duplicate notifier as ``bot._post_init`` does.
"""
import os
import sys
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (os.path.join(ROOT, "tests"), ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import test_grouppack_29_11 as gp  # noqa: E402
import test_groupintake_29_11 as gi  # noqa: E402
import db  # noqa: E402
from core import config  # noqa: E402
from media import photos as photos_mod  # noqa: E402

IMG = os.path.join(ROOT, "data", "demo", "img")
POST = gp.POST_A
POST_1WORD = POST.replace("hồ bơi", "hồ bơi 🏊")
POST_PRICE = POST.replace("12tr/tháng", "11tr/tháng")
G1, G2 = gp.G1, gp.G2


def sql(query, args=()):
    return gp._sql(query, args)


def _file_for(fid):
    # file ids "f-<n>-<tag>": any tag is another Telegram file id of the same real picture
    return os.path.join(IMG, "area-0%s.jpg" % fid.split("-")[1])


def _disable_inherited_tests(cls):
    for name in dir(cls):
        if name.startswith("test") and callable(getattr(cls, name)) and name not in cls.__dict__:
            setattr(cls, name, None)
    return cls


@_disable_inherited_tests
class GroupDupBase(gp.GroupPackTest):
    register_notifier = True

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._ps = [
            patch.object(config, "BOT_TOKEN", "T"),
            patch.object(photos_mod, "_get_file_path", lambda fid, tok, *a, **k: "photos/" + fid + ".jpg"),
            patch.object(photos_mod, "_download_file",
                         lambda fp, tok, *a, **k: open(_file_for(os.path.basename(fp)[:-4]), "rb").read()),
        ]
        for p in self._ps:
            p.start()
        photos_mod._fetch_cache.clear()
        from intake import review_queue
        from intake import feat_intake
        mb = gi.GroupBot(self.outbox)

        async def _notify(broker_id, hold):
            await feat_intake.send_duplicate_notice(mb, broker_id, hold)
        if self.register_notifier:
            review_queue.set_duplicate_notifier(_notify)      # as bot._post_init does in production

    async def asyncTearDown(self):
        for p in self._ps:
            p.stop()
        from intake import review_queue
        review_queue.set_duplicate_notifier(None)
        await super().asyncTearDown()

    async def settle(self):
        for _ in range(8):
            await self.drain(60)
            await self._real_sleep(0.05)

    def listings_of(self, uid):
        return sql("SELECT id, status FROM tg_listings WHERE broker_id=? ORDER BY created_at", (uid,))

    def holds_of(self, uid):
        return [tuple(r) for r in sql(
            "SELECT status, question_kind FROM listing_duplicate_holds WHERE broker_id=?", (uid,))]

    def dup_questions(self, uid):
        return [m["text"] or "" for m in self.sends_to(uid) if "Tin vừa lưu có vẻ giống" in (m["text"] or "")]

    async def two_posts(self, uid, second_text, *, save_first=True, same_group=False, seconds_apart=None):
        """First post (album of 3 real photos) in group 1, optionally saved; the second in group 2 (or 1).
        seconds_apart: pretend the second post comes that many seconds after the first (None = real clock)."""
        await self.galbum(uid, ["f-1-a", "f-2-a", "f-3-a"], POST, "mg1", chat_id=G1, title="Nhom 1")
        await self.settle()
        lid = self.confirming_id(uid)
        if save_first:
            await self.cb(uid, f"cfm:save:{lid}")
            await self.settle()
            if db.get_listing(lid)["status"] != "submitted":
                db.set_listing_status(lid, "submitted", changed_by="bot")
        if seconds_apart is not None:
            # The second post "arrives" exactly this long after the first: the 10-minute window
            # (paste_drafts.recent_same_intake) is read at first-post time + seconds_apart, so the
            # test's own run time cannot move a 599 s / 601 s boundary.
            from db import paste_drafts
            first_at = sql("SELECT MIN(created_at) FROM tg_listings WHERE broker_id=?", (uid,))[0][0]
            real = paste_drafts.recent_same_intake
            patcher = patch.object(paste_drafts, "recent_same_intake",
                                   lambda b, t, p=(), *, now=None: real(b, t, p, now=first_at + seconds_apart))
            patcher.start()
            self.addCleanup(patcher.stop)
        await self.galbum(uid, ["f-1-b", "f-2-b", "f-3-b"], second_text, "mg2",
                          chat_id=G1 if same_group else G2, title="Nhom 1" if same_group else "Nhom 2")
        await self.settle()
        return lid
