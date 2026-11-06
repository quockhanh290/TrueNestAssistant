import asyncio
import io
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cases_mode  # noqa: E402
from cases_mode import CasesRunner  # noqa: E402

REAL_CASES = Path(r"D:\TrueNest\TrueNestAssistant\.coord\tgtrial\rid50\cases.jsonl")
BASE = datetime(2026, 11, 5, 20, 0, 0, tzinfo=timezone.utc)


class Msg:
    def __init__(self, i, out, date, text="", kind="text"):
        self.id, self.out, self.date, self.raw_text, self.kind = i, out, date, text, kind
        self.buttons = []
        self.visible_at = None


class FloodFake(Exception):
    def __init__(self, seconds):
        super().__init__("flood")
        self.seconds = seconds


class Clock:
    def __init__(self):
        self.t = 1000.0
        self.sleeps = []

    def now(self):
        return self.t

    async def sleep(self, s):
        self.sleeps.append(s)
        self.t += s


class FakeClient:
    """Telegram giả: reply_fn(sent_msg) -> list[(delay_s, text)] bot trả lời."""

    def __init__(self, clock, reply_fn=None, flood_first=False):
        self.clock, self.reply_fn = clock, reply_fn or (lambda m: [(1.0, "ok")])
        self.messages, self.next_id, self.calls = [], 1, []
        self.flood_first = flood_first

    def _date(self):
        return BASE + timedelta(seconds=self.clock.t - 1000.0)

    def _add_out(self, kind, text=""):
        m = Msg(self.next_id, True, self._date(), text, kind)
        self.next_id += 1
        self.messages.append(m)
        return m

    def _bot_replies(self, m):
        for delay, text in self.reply_fn(m):
            r = Msg(self.next_id, False, m.date + timedelta(seconds=delay), text)
            r.visible_at = self.clock.t + delay
            self.next_id += 1
            self.messages.append(r)

    async def send_message(self, bot, text):
        if self.flood_first:
            self.flood_first = False
            raise FloodFake(3)
        self.calls.append(("text", text))
        m = self._add_out("text", text)
        self._bot_replies(m)
        return m

    async def send_file(self, bot, paths, caption=None):
        self.calls.append(("album", list(paths), caption))
        out = [self._add_out("photo", caption or "" if i == 0 else "") for i, _ in enumerate(paths)]
        self._bot_replies(out[-1])
        return out

    async def get_messages(self, bot, limit=1):
        return self.messages[-limit:][::-1]

    async def iter_messages(self, bot, min_id=0, reverse=True, limit=100):
        for m in [m for m in self.messages if m.id > min_id
                  and (m.visible_at is None or m.visible_at <= self.clock.t)]:
            yield m


class Recorder:
    def __init__(self):
        self.rows = []

    def write(self, row):
        self.rows.append(row)


def run_cases(cases, reply_fn=None, gap=70, flood_first=False):
    clock = Clock()
    client = FakeClient(clock, reply_fn, flood_first)
    rec = Recorder()
    runner = CasesRunner(client, object(), rec, run_tag="T1", gap=gap, clock=clock.now,
                         sleep=clock.sleep, flood_error=FloodFake, out=lambda s: None)
    results = asyncio.run(runner.run(cases))
    return runner, client, rec, results, clock


def case(mode, photos=("a.jpg", "b.jpg"), text="Cho thuê căn hộ", cid="C1"):
    return {"id": cid, "labels": [], "photos": list(photos), "send_mode": mode, "text": text}


def kinds(client):
    return [c[0] for c in client.calls]


class SendModesTest(unittest.TestCase):
    def test_album_with_caption(self):
        _, client, *_ = run_cases([case("album_with_caption")])
        self.assertEqual(client.calls[0], ("album", ["a.jpg", "b.jpg"], "Cho thuê căn hộ"))
        self.assertEqual(client.calls[1], ("text", "/huy"))
        self.assertEqual(len(client.calls), 2)

    def test_album_then_text(self):
        _, client, *_ = run_cases([case("album_then_text")])
        self.assertEqual(client.calls[:2], [("album", ["a.jpg", "b.jpg"], None), ("text", "Cho thuê căn hộ")])
        self.assertEqual(client.calls[2], ("text", "/huy"))

    def test_text_then_album(self):
        _, client, *_ = run_cases([case("text_then_album")])
        self.assertEqual(client.calls[:2], [("text", "Cho thuê căn hộ"), ("album", ["a.jpg", "b.jpg"], None)])

    def test_text_only_ignores_photos(self):
        _, client, *_ = run_cases([case("text_only")])
        self.assertEqual(kinds(client), ["text", "text"])


class FallbackTest(unittest.TestCase):
    def test_caption_1024_boundary_keeps_caption(self):
        _, client, _, results, _ = run_cases([case("album_with_caption", text="x" * 1024)])
        self.assertEqual(client.calls[0][0], "album")
        self.assertEqual(results[0]["fallbacks"], [])

    def test_caption_over_1024_sends_text_then_album_uncut(self):
        text = "y" * 1025
        _, client, rec, results, _ = run_cases([case("album_with_caption", text=text)])
        self.assertEqual(client.calls[0], ("text", text))
        self.assertEqual(client.calls[1], ("album", ["a.jpg", "b.jpg"], None))
        self.assertEqual(results[0]["fallbacks"], ["caption_too_long_fallback"])
        exch = [r for r in rec.rows if r["event"] == "case_exchange"][0]
        self.assertEqual(exch["fallbacks"], ["caption_too_long_fallback"])

    def test_no_photos_sends_text_only(self):
        for mode in ("album_with_caption", "album_then_text", "text_then_album"):
            _, client, _, results, _ = run_cases([case(mode, photos=())])
            self.assertEqual(kinds(client), ["text", "text"], mode)
            self.assertEqual(results[0]["fallbacks"], ["no_photos_fallback"], mode)


class GapAndLimitsTest(unittest.TestCase):
    def test_gap_respected_between_cases_not_after_last(self):
        runner, _, _, _, clock = run_cases([case("text_only", cid=f"C{i}") for i in range(3)])
        self.assertEqual(runner.gap_sleeps, [70.0, 70.0])
        self.assertEqual(sum(1 for s in clock.sleeps if s == 70.0), 2)

    def test_gap_never_below_65(self):
        runner, *_ = run_cases([case("text_only", cid="A"), case("text_only", cid="B")], gap=10)
        self.assertEqual(runner.gap_sleeps, [65.0])
        self.assertEqual(cases_mode.clamp_gap(1), 65.0)

    def test_flood_wait_retried(self):
        _, client, rec, results, clock = run_cases([case("text_only")], flood_first=True)
        self.assertTrue(any(r["event"] == "flood_wait" for r in rec.rows))
        self.assertIn(3, clock.sleeps)
        self.assertEqual(client.calls[0], ("text", "Cho thuê căn hộ"))

    def test_sent_cap_400_counts_our_messages_only(self):
        clock = Clock()
        client = FakeClient(clock)
        runner = CasesRunner(client, object(), Recorder(), clock=clock.now, sleep=clock.sleep,
                             out=lambda s: None)
        runner.sent_count = 399
        with self.assertRaises(RuntimeError):
            asyncio.run(runner.run_case(case("text_only")))  # 1 gửi + /huy = 2 > 400

    def test_run_tag_in_every_line(self):
        _, _, rec, *_ = run_cases([case("text_only")])
        self.assertTrue(rec.rows)
        self.assertTrue(all(r["run_tag"] == "T1" for r in rec.rows))


class SummaryTest(unittest.TestCase):
    def test_counts_over_limit_ack_and_trouble(self):
        def replies(m):
            if m.raw_text == "/huy":
                return [(1.0, "Đã huỷ")]
            if m.kind == "text" and "SLOW" in m.raw_text:
                return [(6.5, "chậm")]
            if m.kind == "text" and "TROUBLE" in m.raw_text:
                return [(1.0, "Em gặp chút trục trặc")]
            if m.kind == "text" and "SILENT" in m.raw_text:
                return []
            if m.kind == "photo":
                return [(3.0, "Đã nhận ảnh")]
            return [(1.0, "ok")]

        cs = [
            case("text_only", text="SLOW", cid="slow"),
            case("text_only", text="TROUBLE", cid="trouble"),
            case("text_only", text="SILENT", cid="silent"),
            case("album_then_text", text="fine", cid="ack"),
            case("text_only", text="fine", cid="ok"),
        ]
        runner, _, rec, results, _ = run_cases(cs, replies)
        by = {r["id"]: r for r in results}
        self.assertTrue(by["slow"]["over_limit"])
        self.assertEqual(by["slow"]["max_latency_s"], 6.5)
        self.assertTrue(by["trouble"]["trouble"])
        self.assertEqual(by["silent"]["bot_replies"], 0)
        self.assertEqual(by["ack"]["photo_ack_s"], 3.0)
        self.assertTrue(by["ack"]["photo_ack_over"])
        self.assertFalse(by["ok"]["over_limit"])
        self.assertIsNone(by["ok"]["photo_ack_s"])
        summary = [r for r in rec.rows if r["event"] == "cases_summary"][0]
        self.assertEqual(summary["totals"], {
            "cases": 5, "cases_over_limit": 1, "photo_acks_over_limit": 1,
            "trouble_count": 1, "cases_no_reply": 1,
        })

    def test_cancel_reply_recorded_not_counted(self):
        _, _, rec, results, _ = run_cases([case("text_only")], lambda m: [(1.0, "Đã huỷ" if m.raw_text == "/huy" else "ok")])
        cancel = [r for r in rec.rows if r["event"] == "case_cancel"][0]
        self.assertEqual(cancel["bot_messages"][0]["text"], "Đã huỷ")
        self.assertEqual(results[0]["bot_replies"], 1)


class FinalWaitTest(unittest.TestCase):
    INTERIM = "Đã nhận ảnh, em đang đọc tin của anh…"
    CARD = "Em đã lưu tin này rồi ✅"

    def test_interim_then_silence_then_card_waits_for_card(self):
        def replies(m):
            if m.raw_text == "/huy":
                return [(1.0, "Đã hủy")]
            return [(1.0, self.INTERIM), (20.0, self.CARD)]
        _, client, rec, results, _ = run_cases([case("text_only")], replies)
        r = results[0]
        self.assertFalse(r["timeout_no_final"])
        self.assertEqual(r["final_latency_s"], 20.0)
        self.assertEqual(r["final_kind"], "thẻ đã lưu")
        self.assertEqual(r["bot_replies"], 2)

    def test_only_interim_times_out_at_120s(self):
        def replies(m):
            return [] if m.raw_text == "/huy" else [(1.0, self.INTERIM)]
        _, client, rec, results, clock = run_cases([case("text_only")], replies)
        r = results[0]
        self.assertTrue(r["timeout_no_final"])
        self.assertIsNone(r["final_latency_s"])
        self.assertGreaterEqual(sum(clock.sleeps), 120)
        summary = [x for x in rec.rows if x["event"] == "cases_summary"][0]
        self.assertEqual(summary["final"]["timeout_no_final"], 1)

    def test_cancel_sent_only_after_final_message(self):
        def replies(m):
            return [] if m.raw_text == "/huy" else [(1.0, self.INTERIM), (25.0, self.CARD)]
        _, client, *_ = run_cases([case("text_only")], replies)
        huy = next(m for m in client.messages if m.raw_text == "/huy")
        card = next(m for m in client.messages if m.raw_text == self.CARD)
        self.assertGreaterEqual(huy.date, card.date)


class DryRunTest(unittest.TestCase):
    @unittest.skipUnless(REAL_CASES.exists(), "cases.jsonl thật không có trên máy này")
    def test_dry_run_prints_50_lines_for_real_cases(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            plans = cases_mode.print_plan(cases_mode.load_cases(REAL_CASES))
        lines = [l for l in buf.getvalue().splitlines() if l.startswith("RID-")]
        self.assertEqual(len(plans), 50)
        self.assertEqual(len(lines), 50)

    def test_select_start_at_and_limit(self):
        cs = [case("text_only", cid=f"C{i}") for i in range(5)]
        sel = cases_mode.select_cases(cs, start_at="C2", limit=2)
        self.assertEqual([c["id"] for c in sel], ["C2", "C3"])


if __name__ == "__main__":
    unittest.main()
