"""Forward pairing measured on Telegram's send time (btn14 07/11).

A restart held the text of an album 12 s; measured on arrival it missed the
5 s window, was kept alone, and a late photo later joined it into a wrong
card that blocked the next posts.

Run: PYTHONUTF8=1 python -m pytest tests/test_forward_join_sent_time.py -q -p no:cacheprovider
"""
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

os.environ.setdefault("BOT_DB_PATH", os.path.join(
    tempfile.mkdtemp(prefix="fwdsent_"), "scratch.db"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from db import paste_drafts  # noqa: E402

T0 = 1_800_000_000.0


def album_state(at=T0, sent_at=T0):
    return {"kind": "photos", "source": "Kevin", "origin_ts": None,
            "at": at, "sent_at": sent_at, "draft_id": "pd:x"}


class TextAfterAlbum(unittest.TestCase):
    def action(self, state, now, sent_at):
        return paste_drafts.forward_text_action(
            state, source="Kevin", origin_ts=None, now=now, sent_at=sent_at)

    def test_sent_2s_after_but_arrives_12s_after_joins(self):
        self.assertEqual(self.action(album_state(), T0 + 12, T0 + 2), "complete_photos")

    def test_sent_8s_after_is_a_new_post(self):
        self.assertEqual(self.action(album_state(), T0 + 8, T0 + 8), "keep_text")

    def test_arrival_lag_beyond_grace_is_a_new_post(self):
        lag = paste_drafts.FORWARD_ARRIVAL_GRACE + 1
        self.assertEqual(self.action(album_state(), T0 + lag, T0 + 2), "keep_text")

    def test_without_send_times_the_arrival_rule_stays(self):
        old = album_state(sent_at=None)
        self.assertEqual(self.action(old, T0 + 4, None), "complete_photos")
        self.assertEqual(self.action(old, T0 + 6, None), "keep_text")
        self.assertEqual(self.action(album_state(), T0 + 6, None), "keep_text")

    def test_other_person_never_joins(self):
        self.assertEqual(paste_drafts.forward_text_action(
            album_state(), source="Lan", origin_ts=None, now=T0 + 1, sent_at=T0 + 1),
            "keep_text")


class PhotoAfterText(unittest.TestCase):
    def test_photo_sent_right_after_text_joins_even_if_late(self):
        state = {"kind": "text", "source": "Kevin", "origin_ts": None,
                 "at": T0, "sent_at": T0, "draft_id": "pd:y"}
        self.assertEqual(paste_drafts.forward_photo_action(
            state, is_album=False, source="Kevin", origin_ts=None,
            now=T0 + 15, sent_at=T0 + 1), "join_text")


class StateCarriesSendTime(unittest.TestCase):
    def test_forward_state_records_message_date(self):
        from intake import feat_intake
        msg = SimpleNamespace(date=datetime.fromtimestamp(T0, tz=timezone.utc),
                              forward_origin=None, forward_from=None,
                              forward_sender_name=None, forward_from_chat=None,
                              forward_date=None, forward_signature=None)
        ctx = SimpleNamespace(user_data={})
        state = feat_intake._forward_state(ctx, msg, "photos", draft_id="pd:z")
        self.assertEqual(state["sent_at"], T0)
        self.assertIs(ctx.user_data["forward_join"], state)

    def test_missing_date_gives_none(self):
        from intake import feat_intake
        self.assertIsNone(feat_intake._sent_ts(SimpleNamespace()))


if __name__ == "__main__":
    unittest.main()
