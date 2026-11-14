"""INTAKERACE C1b acceptance tests (Opus, round 0, 6/11/2026; gate rules G1, G10-G12).

Spec: .coord/intakerace/c1-spec.md 3.1 (state), 3.2 (inbox_step), 3.3 (ack_for), owner decisions
6/11 (windows stay 5 s / 2 s; intake taps run after the batch in progress). Gate: c1-gate.md lane
C1b (pure, table-driven, no harness).

Pure module intake_inbox_core: no Telegram, no DB, no clock. Every test here builds a state by
hand and asks one question. Windows come from utils (MEDIA_GROUP_WINDOW, COLLECT_WINDOW); no test
writes 2 or 5.

Shapes assumed from spec 3.1-3.3 (keyword construction, dataclass-like):
  InboxState(broker_id, parts, executing, version, last_refusal_at, batch_id)
  BasketPart(deadline, version) / AlbumPart(key, first_at, last_at, has_caption, is_forward,
  web_target, version[, rejected]) / TapPart(event_id) / ImmediatePart(event_id)
  Step = Wait(until) | RunAlbum(key) | RunBasket | RunTap(event_id) | RunImmediate(event_id) | Idle
  ack_for(event: dict with intake_events columns, view: dict of spec 3.3 keys) -> AckKind | None
"rejected" on AlbumPart and the 10 s hold cap are named in rule 3 but not in 3.1; see
"Questions from test writer" in c1-spec.md.

Every test is red on main: the module does not exist (ImportError at collection, with the
spec section in the message).

    LISTING_AI=0 PYTHONUTF8=1 python -m pytest tests/acceptance/c1 -q -p no:cacheprovider
"""
import ast
import copy
import itertools
import os
import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
for _p in (str(_ROOT), str(_ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ.setdefault("LISTING_AI", "0")

import test_flows as _tf  # noqa: E402,F401  (temp BOT_DB_PATH before utils/config are read)
import utils  # noqa: E402


class _Missing:
    """Stands in for the module until it exists: every use raises ImportError with the reason,
    so each test is red on its own (no skip, and the C1a file still runs in the same session)."""

    def __init__(self, exc):
        self._exc = exc

    def __getattr__(self, attr):
        raise ImportError("intake_inbox_core.py does not exist yet (C1b, c1-spec 3.1-3.3): "
                          f"{self._exc}; needed core.{attr}")


try:
    import intake_inbox_core as core  # noqa: E402
except ImportError as _exc:  # red on main for the right reason, never skipped
    core = _Missing(_exc)

ALBUM_W = float(utils.MEDIA_GROUP_WINDOW)   # 2 s today (owner 6/11: unchanged in C1)
TEXT_W = float(utils.COLLECT_WINDOW)        # 5 s today
HOLD_CAP = 10.0                              # c1-spec 3.2 rule 3 safety cap
T0 = 1_000_000.0
EPS = 0.001



# --------------------------------------------------------------------------------------
# builders
# --------------------------------------------------------------------------------------
def basket(deadline, version=0):
    return core.BasketPart(deadline=deadline, version=version)


def album(key, first_at, last_at, *, caption=False, forward=False, web=False, rejected=None,
          version=0):
    kw = dict(key=key, first_at=first_at, last_at=last_at, has_caption=caption,
              is_forward=forward, web_target=web, version=version)
    if rejected is not None:
        kw["rejected"] = rejected
    return core.AlbumPart(**kw)


def tap(eid):
    return core.TapPart(event_id=eid)


def imm(eid):
    return core.ImmediatePart(event_id=eid)


def state(*parts, executing=False, last_refusal_at=None, uid=7):
    return core.InboxState(broker_id=uid, parts=list(parts), executing=executing, version=1,
                           last_refusal_at=last_refusal_at, batch_id=None)


def step(st, now):
    return core.inbox_step(st, now)


def kind(s):
    return type(s).__name__ if not isinstance(s, type) else s.__name__


def is_run_basket(s):
    rb = core.RunBasket
    return s is rb or (isinstance(rb, type) and isinstance(s, rb)) or s == rb


def is_idle(s):
    return s is core.Idle or (isinstance(core.Idle, type) and isinstance(s, core.Idle)) \
        or s == core.Idle


def is_run(s):
    return is_run_basket(s) or isinstance(s, (core.RunAlbum, core.RunTap, core.RunImmediate))


class StepCase(unittest.TestCase):

    def assertWait(self, s, until, msg=""):
        self.assertIsInstance(s, core.Wait, f"want Wait({until}), got {s!r}. {msg}")
        self.assertAlmostEqual(s.until, until, places=6, msg=msg)

    def assertRunAlbum(self, s, key, msg=""):
        self.assertIsInstance(s, core.RunAlbum, f"want RunAlbum({key}), got {s!r}. {msg}")
        self.assertEqual(s.key, key, msg)

    def assertRunBasket(self, s, msg=""):
        self.assertTrue(is_run_basket(s), f"want RunBasket, got {s!r}. {msg}")

    def assertNotRunBasket(self, s, msg=""):
        self.assertFalse(is_run_basket(s), f"basket ran: {s!r}. {msg}")


# --------------------------------------------------------------------------------------
# A. Purity and module rules
# --------------------------------------------------------------------------------------
class TestA_Pure(StepCase):

    def test_a1_module_imports_neither_telegram_nor_db(self):
        tree = ast.parse(Path(core.__file__).read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.add(node.module.split(".")[0])
        bad = names & {"telegram", "db", "sqlite3", "asyncio", "feat_intake", "bot"}
        self.assertFalse(bad, f"pure core imports {sorted(bad)}")

    def test_a2_inbox_step_does_not_change_the_state_it_reads(self):
        st = state(basket(T0 + TEXT_W), album("g", T0 + 1, T0 + 1.5), tap(3))
        before = copy.deepcopy(st)
        step(st, T0 + 2)
        self.assertEqual(repr(st), repr(before))

    def test_a3_same_state_and_time_give_the_same_step(self):
        st = state(album("g", T0, T0 + 0.5), basket(T0 + TEXT_W))
        self.assertEqual(repr(step(st, T0 + 1)), repr(step(copy.deepcopy(st), T0 + 1)))

    def test_a4_ack_for_does_not_change_the_view_it_reads(self):
        v = view(basket_has_text=True)
        before = dict(v)
        core.ack_for(photo_event(), v)
        self.assertEqual(v, before)


# --------------------------------------------------------------------------------------
# B. inbox_step rules 1, 4, 5: single parts, windows, Idle
# --------------------------------------------------------------------------------------
class TestB_SinglePart(StepCase):

    def test_b1_empty_inbox_is_idle(self):
        self.assertTrue(is_idle(step(state(), T0)), "empty inbox must be Idle")

    def test_b2_album_waits_until_last_photo_plus_album_window(self):
        st = state(album("g", T0, T0 + 0.7))
        self.assertWait(step(st, T0 + 0.7 + ALBUM_W - EPS), T0 + 0.7 + ALBUM_W)

    def test_b3_album_is_due_exactly_at_last_photo_plus_album_window(self):
        st = state(album("g", T0, T0 + 0.7))
        self.assertRunAlbum(step(st, T0 + 0.7 + ALBUM_W), "g")

    def test_b4_album_window_counts_from_the_last_photo_not_the_first(self):
        st = state(album("g", T0, T0 + 1.8))
        self.assertIsInstance(step(st, T0 + ALBUM_W + EPS), core.Wait,
                              "album closed from first photo, not last")

    def test_b5_basket_waits_for_its_deadline(self):
        st = state(basket(T0 + TEXT_W))
        self.assertWait(step(st, T0 + 1), T0 + TEXT_W)

    def test_b6_basket_is_due_at_its_deadline(self):
        st = state(basket(T0 + TEXT_W))
        self.assertRunBasket(step(st, T0 + TEXT_W))

    def test_b7_tap_runs_at_once_when_nothing_else_is_there(self):
        s = step(state(tap(41)), T0)
        self.assertIsInstance(s, core.RunTap, f"got {s!r}")
        self.assertEqual(s.event_id, 41)

    def test_b8_immediate_runs_at_once_when_nothing_else_is_there(self):
        s = step(state(imm(42)), T0)
        self.assertIsInstance(s, core.RunImmediate, f"got {s!r}")
        self.assertEqual(s.event_id, 42)


# --------------------------------------------------------------------------------------
# C. Rule 1: one thing at a time per broker
# --------------------------------------------------------------------------------------
class TestC_OneAtATime(StepCase):

    def test_c1_nothing_runs_while_executing_even_if_everything_is_due(self):
        st = state(album("g", T0, T0), basket(T0), tap(1), imm(2), executing=True)
        s = step(st, T0 + 60)
        self.assertFalse(is_run(s), f"ran {s!r} while another part executes")

    def test_c2_executing_inbox_with_parts_is_not_idle(self):
        """Idle closes the batch and ends the worker; that must not happen mid-run."""
        st = state(tap(1), executing=True)
        self.assertFalse(is_idle(step(st, T0)))

    def test_c3_tap_during_a_running_batch_runs_after_it(self):
        """Owner 6/11: an intake tap runs after the batch in progress."""
        running = state(tap(9), executing=True)
        self.assertFalse(is_run(step(running, T0)))
        done = state(tap(9), executing=False)
        self.assertIsInstance(step(done, T0), core.RunTap)


# --------------------------------------------------------------------------------------
# D. Rule 2 + 4: arrival order
# --------------------------------------------------------------------------------------
class TestD_Order(StepCase):

    def test_d1_two_due_albums_run_in_arrival_order(self):
        st = state(album("first", T0, T0 + 0.3), album("second", T0 + 0.5, T0 + 0.6))
        self.assertRunAlbum(step(st, T0 + 10), "first")

    def test_d2_due_basket_that_came_first_runs_before_a_due_forwarded_album(self):
        """Forwarded album: rule 3 does not apply, so plain arrival order decides."""
        st = state(basket(T0 + TEXT_W), album("g", T0 + 8, T0 + 8.5, forward=True))
        self.assertRunBasket(step(st, T0 + 20))

    def test_d3_due_album_that_came_first_runs_before_a_due_basket(self):
        st = state(album("g", T0, T0 + 0.5), basket(T0 + 3))
        self.assertRunAlbum(step(st, T0 + 20), "g")

    def test_d4_tap_waits_behind_an_earlier_due_basket(self):
        st = state(basket(T0 + TEXT_W), tap(5))
        self.assertRunBasket(step(st, T0 + TEXT_W + 1))

    def test_d5_tap_waits_behind_an_earlier_due_album(self):
        st = state(album("g", T0, T0 + 0.4), tap(5))
        self.assertRunAlbum(step(st, T0 + 0.4 + ALBUM_W), "g")

    def test_d6_tap_that_came_first_runs_before_a_later_basket(self):
        st = state(tap(5), basket(T0 + TEXT_W))
        s = step(st, T0 + TEXT_W + 1)
        self.assertIsInstance(s, core.RunTap, f"got {s!r}")

    def test_d7_immediate_waits_behind_an_earlier_due_basket(self):
        st = state(basket(T0 + TEXT_W), imm(6))
        self.assertRunBasket(step(st, T0 + TEXT_W))

    def test_d8_a_later_part_that_is_due_runs_while_an_earlier_one_still_waits(self):
        """Rule 4: taps wait behind earlier parts that are DUE; an album still collecting
        (here a forward, which holds nothing) does not block a later due basket."""
        st = state(album("fw", T0, T0 + 9, forward=True), basket(T0 + TEXT_W))
        self.assertRunBasket(step(st, T0 + TEXT_W + EPS))


# --------------------------------------------------------------------------------------
# E. Rule 3: a basket never closes while a manual album is collecting (C0-1, finding 1)
# --------------------------------------------------------------------------------------
class TestE_BasketHold(StepCase):

    def test_e1_text_basket_does_not_close_while_a_manual_album_is_collecting(self):
        """Finding 1 (RID50 run 1): text, then the album starts uploading just before the text
        window ends. Basket deadline passed, album still collecting: basket must wait."""
        st = state(basket(T0 + TEXT_W), album("g", T0 + 4, T0 + 6))
        s = step(st, T0 + TEXT_W + 0.5)
        self.assertNotRunBasket(s, "basket closed while the album was still collecting")
        self.assertWait(s, T0 + 6 + ALBUM_W, "should wait for the album's window")

    def test_e2_held_basket_lets_the_album_run_first(self):
        """The basket came first, but it was held by this album: the album runs (and merges
        into the basket) before the basket. See Questions from test writer (rule 2 vs 3)."""
        st = state(basket(T0 + TEXT_W), album("g", T0 + 4, T0 + 6))
        self.assertRunAlbum(step(st, T0 + 6 + ALBUM_W), "g")

    def test_e3_once_the_album_is_done_the_overdue_basket_runs_at_once(self):
        """Owner 5/11: no fresh 5 s after the album merged into the basket."""
        st = state(basket(T0 + TEXT_W))
        self.assertRunBasket(step(st, T0 + 6 + ALBUM_W))

    def test_e4_album_that_started_before_the_basket_also_holds_it(self):
        st = state(album("g", T0, T0 + 4.9), basket(T0 + 1 + TEXT_W))
        s = step(st, T0 + 1 + TEXT_W + EPS)
        self.assertNotRunBasket(s)

    def test_e5_forwarded_album_does_not_hold_the_basket(self):
        st = state(basket(T0 + TEXT_W), album("fw", T0 + 4, T0 + 6, forward=True))
        self.assertRunBasket(step(st, T0 + TEXT_W + 0.5))

    def test_e6_web_target_album_does_not_hold_the_basket(self):
        st = state(basket(T0 + TEXT_W), album("wt", T0 + 4, T0 + 6, web=True))
        self.assertRunBasket(step(st, T0 + TEXT_W + 0.5))

    def test_e7_rejected_album_does_not_hold_the_basket(self):
        st = state(basket(T0 + TEXT_W), album("rj", T0 + 4, T0 + 6, rejected=True))
        self.assertRunBasket(step(st, T0 + TEXT_W + 0.5))

    def test_e8_album_inside_the_text_window_runs_when_due_before_the_basket_deadline(self):
        st = state(basket(T0 + TEXT_W), album("g", T0 + 0.5, T0 + 1))
        due = T0 + 1 + ALBUM_W
        self.assertLess(due, T0 + TEXT_W, "test premise: album due before the text window ends")
        self.assertRunAlbum(step(st, due), "g")

    def test_e9_basket_held_past_its_deadline_plus_the_cap_runs_anyway(self):
        """Rule 3 safety cap: an album that keeps growing cannot hold a basket for ever."""
        st = state(basket(T0 + TEXT_W), album("g", T0 + 4, T0 + TEXT_W + HOLD_CAP + 0.4))
        self.assertRunBasket(step(st, T0 + TEXT_W + HOLD_CAP + 0.5))

    def test_e10_basket_inside_the_cap_is_still_held(self):
        st = state(basket(T0 + TEXT_W), album("g", T0 + 4, T0 + TEXT_W + HOLD_CAP - 0.6))
        self.assertNotRunBasket(step(st, T0 + TEXT_W + HOLD_CAP - 0.5))

    def test_e11_held_basket_wait_is_never_later_than_the_cap(self):
        st = state(basket(T0 + TEXT_W), album("g", T0 + 4, T0 + TEXT_W + HOLD_CAP - 0.1))
        s = step(st, T0 + TEXT_W + HOLD_CAP - 0.2)
        self.assertIsInstance(s, core.Wait, f"got {s!r}")
        self.assertLessEqual(s.until, T0 + TEXT_W + HOLD_CAP + EPS,
                             "worker would sleep past the basket hold cap")


# --------------------------------------------------------------------------------------
# F. Rule 5: Wait = earliest due time among parts that may run
# --------------------------------------------------------------------------------------
class TestF_Wait(StepCase):

    def test_f1_wait_is_the_earliest_due_time(self):
        st = state(album("a", T0, T0 + 1.5), album("b", T0 + 0.1, T0 + 0.2))
        self.assertWait(step(st, T0 + 0.5), T0 + 0.2 + ALBUM_W)

    def test_f2_wait_ignores_a_basket_that_may_not_run(self):
        """Basket deadline is earlier but held by the album: the wait is the album's due."""
        st = state(basket(T0 + TEXT_W), album("g", T0 + 4.5, T0 + 4.8))
        self.assertWait(step(st, T0 + 4.9), T0 + 4.8 + ALBUM_W)

    def test_f3_wait_is_in_the_future(self):
        st = state(basket(T0 + TEXT_W), album("g", T0 + 1, T0 + 1.2))
        s = step(st, T0 + 2)
        self.assertIsInstance(s, core.Wait)
        self.assertGreater(s.until, T0 + 2)


# --------------------------------------------------------------------------------------
# G. ack_for (spec 3.3): one receipt per event, decided from event + view only
# --------------------------------------------------------------------------------------
VIEW_KEYS = ("card_open", "basket_has_text", "basket_has_photo", "album_collecting",
             "unit_photo_ack_sent", "unit_photo_wait_sent", "explicit_photo_mode",
             "refusal_window_open", "text_class", "durable_route", "recent_listing_2h")
PHOTO_ACKS = ("PHOTO_RECEIVED", "PHOTO_FIRST_WAIT")
TEXT_ACKS = ("TEXT_WAIT_PHOTO", "NEW_POST_WHILE_CARD")


def view(**kw):
    v = dict(card_open=False, basket_has_text=False, basket_has_photo=False,
             album_collecting=False, unit_photo_ack_sent=False, unit_photo_wait_sent=False,
             explicit_photo_mode=False, refusal_window_open=False, text_class="none",
             durable_route="none", recent_listing_2h=False)
    unknown = set(kw) - set(v)
    assert not unknown, unknown
    v.update(kw)
    return v


def photo_event(caption=None, mg=None, eid=1):
    return {"id": eid, "kind": "photo", "file_id": f"f{eid}", "caption": caption,
            "media_group_id": mg, "text": None, "callback_data": None}


def text_event(text="Cho thuê 2PN 12tr Sơn Trà", eid=2):
    return {"id": eid, "kind": "text", "text": text, "caption": None, "file_id": None,
            "media_group_id": None, "callback_data": None}


def ack(event, **kw):
    return core.ack_for(event, view(**kw))


def name(a):
    return None if a is None else getattr(a, "name", str(a))


class TestG_Ack(unittest.TestCase):

    def assertAck(self, got, want, msg=""):
        self.assertEqual(name(got), want, msg)

    def test_g0_ackkind_has_the_four_receipts(self):
        for n in PHOTO_ACKS + TEXT_ACKS:
            self.assertTrue(hasattr(core.AckKind, n), f"AckKind.{n} missing")

    # photo rows -------------------------------------------------------------------------
    def test_g1_captionless_photo_inside_refusal_window_gets_no_receipt(self):
        """K8 / owner 5/11: photos within 15 s after a refused sale/motorbike/renter text."""
        self.assertIsNone(ack(photo_event(), refusal_window_open=True))

    def test_g2_refusal_window_beats_an_attach_route_or_text_basket(self):
        self.assertIsNone(ack(photo_event(), refusal_window_open=True, durable_route="attach"))
        self.assertIsNone(ack(photo_event(), refusal_window_open=True, basket_has_text=True))

    def test_g3_captioned_photo_is_its_own_post_even_inside_the_refusal_window(self):
        self.assertAck(ack(photo_event(caption="Cho thuê 2PN 12tr"), refusal_window_open=True),
                       "PHOTO_RECEIVED")

    def test_g4_captionless_photo_in_an_explicit_photo_mode_gets_no_receipt(self):
        self.assertIsNone(ack(photo_event(), explicit_photo_mode=True))

    def test_g5_captioned_photo_gets_photo_received(self):
        self.assertAck(ack(photo_event(caption="Cho thuê 2PN 12tr")), "PHOTO_RECEIVED")

    def test_g6_captionless_photo_with_text_in_the_basket_gets_photo_received(self):
        self.assertAck(ack(photo_event(), basket_has_text=True), "PHOTO_RECEIVED")

    def test_g7_captionless_photo_routed_to_a_kept_post_gets_photo_received(self):
        for route in ("attach", "attach_recent"):
            with self.subTest(route=route):
                self.assertAck(ack(photo_event(), durable_route=route), "PHOTO_RECEIVED")

    def test_g8_photo_received_is_sent_once_per_unit(self):
        self.assertIsNone(ack(photo_event(caption="Cho thuê 2PN"), unit_photo_ack_sent=True))
        self.assertIsNone(ack(photo_event(), basket_has_text=True, unit_photo_ack_sent=True))

    def test_g9_lone_captionless_photo_gets_photo_first_wait(self):
        self.assertAck(ack(photo_event()), "PHOTO_FIRST_WAIT")

    def test_g10_photo_first_wait_is_sent_once_per_unit(self):
        self.assertIsNone(ack(photo_event(), unit_photo_wait_sent=True))

    def test_g11_lone_photo_after_a_recent_listing_gets_no_wait_line(self):
        self.assertNotEqual(name(ack(photo_event(), recent_listing_2h=True)), "PHOTO_FIRST_WAIT")

    def test_g12_receipt_does_not_depend_on_an_open_card(self):
        """Finding 4: a captioned album lost "Đã nhận ảnh" while a summary card was open."""
        for mg in (None, "mg1"):
            with self.subTest(album=bool(mg)):
                closed = ack(photo_event(caption="Cho thuê 2PN 12tr", mg=mg), card_open=False)
                opened = ack(photo_event(caption="Cho thuê 2PN 12tr", mg=mg), card_open=True)
                self.assertAck(closed, "PHOTO_RECEIVED")
                self.assertEqual(name(opened), name(closed),
                                 "receipt changed because a card is open")

    def test_g13_captionless_photo_with_text_basket_gets_receipt_while_card_open(self):
        self.assertAck(ack(photo_event(mg="mg1"), card_open=True, basket_has_text=True),
                       "PHOTO_RECEIVED")

    # text rows --------------------------------------------------------------------------
    def test_g14_text_waiting_for_photo_gets_text_wait_photo(self):
        self.assertAck(ack(text_event(), text_class="waiting_photo"), "TEXT_WAIT_PHOTO")

    def test_g15_no_wait_for_photo_line_while_an_album_is_collecting(self):
        """Finding 5 / gate I6: album first, text second must not hear "Đang đợi ảnh"."""
        self.assertNotEqual(name(ack(text_event(), text_class="waiting_photo",
                                     album_collecting=True)), "TEXT_WAIT_PHOTO")

    def test_g16_no_wait_for_photo_line_when_the_basket_already_has_photos(self):
        self.assertNotEqual(name(ack(text_event(), text_class="waiting_photo",
                                     basket_has_photo=True)), "TEXT_WAIT_PHOTO")

    def test_g17_new_post_while_card_open_gets_new_post_receipt(self):
        self.assertAck(ack(text_event(), text_class="new_post", card_open=True),
                       "NEW_POST_WHILE_CARD")

    def test_g18_text_with_no_arrival_class_gets_no_receipt(self):
        self.assertIsNone(ack(text_event(), text_class="none"))

    # one receipt per event, by kind -----------------------------------------------------
    def test_g19_button_taps_and_commands_get_no_receipt(self):
        for k in ("callback", "command"):
            ev = {"id": 9, "kind": k, "callback_data": "buf:done" if k == "callback" else None,
                  "text": "/huy" if k == "command" else None, "caption": None,
                  "file_id": None, "media_group_id": None}
            with self.subTest(kind=k):
                self.assertIsNone(core.ack_for(ev, view(basket_has_text=True, card_open=True,
                                                        text_class="new_post")))

    def test_g20_every_event_gets_at_most_one_receipt_of_its_own_kind(self):
        """Over every combination of the view: a photo never gets a text receipt, a text never
        a photo receipt, and the answer is one AckKind or None (never a list)."""
        bools = ("card_open", "basket_has_text", "basket_has_photo", "album_collecting",
                 "unit_photo_ack_sent", "unit_photo_wait_sent", "explicit_photo_mode",
                 "refusal_window_open", "recent_listing_2h")
        events = [("photo", photo_event()), ("photo", photo_event(caption="Cho thuê 2PN")),
                  ("photo", photo_event(mg="g")), ("text", text_event())]
        for flags in itertools.product((False, True), repeat=len(bools)):
            base = dict(zip(bools, flags))
            for tc in ("none", "new_post", "correction", "waiting_photo"):
                for route in ("none", "attach", "attach_recent", "ask", "join_photo_first"):
                    v = view(**base, text_class=tc, durable_route=route)
                    for k, ev in events:
                        got = core.ack_for(ev, dict(v))
                        if got is None:
                            continue
                        self.assertIsInstance(got, core.AckKind, f"{got!r} for {k} {v}")
                        allowed = PHOTO_ACKS if k == "photo" else TEXT_ACKS
                        self.assertIn(name(got), allowed, f"{k} event got {name(got)} with {v}")

    def test_g21_receipt_ignores_view_keys_it_does_not_need_for_photos(self):
        """Receipt is decided from the event and the inbox view, never from routing: the same
        photo + view gives the same answer whatever text_class says (text-only field)."""
        for tc in ("none", "new_post", "correction", "waiting_photo"):
            self.assertAck(ack(photo_event(caption="Cho thuê 2PN"), text_class=tc),
                           "PHOTO_RECEIVED")


if __name__ == "__main__":
    unittest.main()
