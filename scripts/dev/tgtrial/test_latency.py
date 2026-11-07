import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import latency_bursts  # noqa: E402

T0 = datetime(2026, 11, 5, 16, 59, 3, tzinfo=timezone.utc)


def msg(i, out, s, text="", buttons=()):
    return {"id": i, "out": out, "date": T0 + timedelta(seconds=s),
            "text": text, "buttons": list(buttons)}


class LatencyBurstsTest(unittest.TestCase):
    def test_trial_0959_shape_paste_then_photos_without_card(self):
        # Lần thử thật 5/11 09:59: dán bài, 3 ảnh, hai câu báo, thẻ không tới.
        bursts = latency_bursts([
            msg(319, True, 0, "Cho thuê căn hộ"),
            msg(320, False, 2, "Em nhận text rồi! Đang đợi ảnh"),
            msg(321, True, 3), msg(322, True, 4), msg(323, True, 4),
            msg(324, False, 6, "Đã nhận ảnh, em đang đọc tin của anh…"),
            msg(325, False, 7, "Đã nhận ảnh, em đang đọc tin của anh…"),
        ])
        self.assertEqual([b["n_sent"] for b in bursts], [1, 3])
        self.assertEqual(bursts[0]["reply_s"], 2.0)
        self.assertEqual(bursts[1]["reply_s"], 2.0)   # tính từ ảnh cuối của đợt
        self.assertEqual(bursts[1]["ack_s"], 2.0)
        self.assertIsNone(bursts[1]["card_s"])

    def test_card_found_by_save_button_and_slow_ack_fails(self):
        bursts = latency_bursts([
            msg(1, True, 0),
            msg(2, False, 3, "Đã nhận ảnh…"),
            msg(3, False, 9, "Tóm tắt", ["✅ Đúng rồi, lưu"]),
        ])
        self.assertEqual(bursts[0]["card_s"], 9.0)
        self.assertFalse(bursts[0]["ok"])            # câu ảnh 3 s > 2 s

    def test_card_time_starts_at_the_last_trial_action_not_the_wait_before_click(self):
        messages = [
            msg(1, True, 0, "bài trùng"),
            msg(2, False, 4, "Căn này có vẻ trùng", ["Cập nhật căn cũ"]),
            msg(3, False, 28, "Tóm tắt", ["✅ Đúng rồi, lưu"]),
        ]
        bursts = latency_bursts(
            messages,
            action_markers=[{"date": T0 + timedelta(seconds=24),
                             "kind": "inline_click"}],
            scenario_started_at=T0,
            scenario_finished_at=T0 + timedelta(seconds=32),
        )
        # Callback được gửi ở giây 24; 24 giây trial chờ/tìm nút không thuộc card_s.
        self.assertEqual(bursts[0]["card_s"], 4.0)
        self.assertEqual(bursts[0]["scenario_s"], 32.0)
        self.assertIsNone(bursts[0]["restart"])

    def test_restart_is_labelled_separately_from_card_and_total_scenario_time(self):
        bursts = latency_bursts(
            [msg(1, True, 0, "bài"),
             msg(2, False, 16, "Tóm tắt", ["✅ Đúng rồi, lưu"])],
            restart_markers=[{"date": T0 + timedelta(seconds=7),
                              "label": "RESTART (PID bot đổi)"}],
            scenario_started_at=T0,
            scenario_finished_at=T0 + timedelta(seconds=20),
        )
        self.assertEqual(bursts[0]["card_s"], 16.0)
        self.assertEqual(bursts[0]["scenario_s"], 20.0)
        self.assertEqual(bursts[0]["restart"], "RESTART (PID bot đổi)")

    def test_no_reply_is_not_ok_and_slow_reply_is_not_ok(self):
        self.assertFalse(latency_bursts([msg(1, True, 0)])[0]["ok"])
        self.assertFalse(latency_bursts([msg(1, True, 0), msg(2, False, 6, "x")])[0]["ok"])
        self.assertTrue(latency_bursts([msg(1, True, 0), msg(2, False, 5, "x")])[0]["ok"])

    def test_unordered_input_and_leading_bot_message(self):
        bursts = latency_bursts([msg(3, False, 2, "x"), msg(1, False, -5, "cũ"), msg(2, True, 0)])
        self.assertEqual(len(bursts), 1)
        self.assertEqual(bursts[0]["reply_s"], 2.0)


if __name__ == "__main__":
    unittest.main()
