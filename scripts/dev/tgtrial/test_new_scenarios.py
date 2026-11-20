from __future__ import annotations
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))

import asyncio
import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import run_trial
from intake import feat_intake
from account import feat_menu
from common import (
    TRIAL_VIDEO_DURATION_S,
    TRIAL_VIDEO_HEIGHT,
    TRIAL_VIDEO_WIDTH,
    generate_trial_video,
    grade_expectation,
)


class RecordingRunner(run_trial.TrialRunner):
    def __init__(self) -> None:
        self.run_tag = "QWERT"
        self.posts = run_trial.make_posts(self.run_tag)
        self.actions: list[tuple] = []

    async def send_text(self, scenario, text, **kwargs):
        self.actions.append(("text", scenario, text, kwargs))
        return []

    async def send_photo(self, scenario, path, **kwargs):
        self.actions.append(("photo", scenario, path, kwargs))
        return []

    async def send_video(self, scenario, path, **kwargs):
        self.actions.append(("video", scenario, path, kwargs))
        return []

    async def save_if_offered(self, scenario):
        self.actions.append(("save", scenario))

    async def _guided_click(self, labels):
        self.actions.append(("click", tuple(labels)))


class MemoryRecorder:
    def __init__(self) -> None:
        self.rows = []

    def write(self, row) -> None:
        self.rows.append(row)


class FakeVideoClient:
    def __init__(self) -> None:
        self.send_file_calls = []

    async def get_messages(self, entity, *, limit):
        return []

    async def send_file(self, entity, path, **kwargs):
        self.send_file_calls.append((entity, path, kwargs))
        return SimpleNamespace(id=73)


class NewScenarioExpectationsTest(unittest.TestCase):
    @staticmethod
    def _labels(markup) -> list[str]:
        return [button.text for row in markup.inline_keyboard for button in row]

    def test_guidedphoto_plan_uses_labels_built_by_the_real_bot_in_step_order(self) -> None:
        labels = run_trial.GUIDEDPHOTO_LABELS
        # feat_menu.py:19-38 — /menu trả main_menu_keyboard.
        self.assertIn(labels["listings_menu"], self._labels(feat_menu.main_menu_keyboard()))
        # feat_menu.py:41-46 — Nhập căn chỉ có sau menu Quản lý căn.
        self.assertIn(labels["new_listing"], self._labels(feat_menu.listings_menu_keyboard()))

        query = SimpleNamespace(
            from_user=SimpleNamespace(id=123), answer=AsyncMock(),
            edit_message_text=AsyncMock())
        update = SimpleNamespace(callback_query=query)
        with patch.object(feat_intake.listing_rules, "listing_cap_refusal", return_value=None), \
                patch.object(feat_intake.listing_rules, "listing_rate_limit_attempt", return_value=None), \
                patch.object(feat_intake, "get_pronoun", return_value="anh"), \
                patch.object(feat_intake, "natural_delay", new=AsyncMock()):
            asyncio.run(feat_intake.on_new_listing_prompt(update, SimpleNamespace(user_data={})))
        # feat_intake.py:1464-1471 — lựa chọn mode thật của handler.
        mode_keyboard = query.edit_message_text.await_args.kwargs["reply_markup"]
        self.assertIn(labels["guided_mode"], self._labels(mode_keyboard))

        expected = [
            ("bedrooms", "bedrooms"), ("bathrooms", "bathrooms"),
            ("ptype", "ptype"), ("area", "skip"), ("ward", "skip"),
            ("street", "skip"), ("landmark", "skip"),
            ("floor", "skip"), ("furnishing", "furnishing"),
            ("pet", "pet"), ("availability", "availability"),
            ("lease_min", "lease_min"), ("deposit", "deposit"),
            ("pay_schedule", "pay_schedule"),
            ("amenities", "amenities_done"),
        ]
        built_steps = []
        with patch.object(feat_intake, "get_pronoun", return_value="anh"):
            for step_name, label_key in expected:
                gd = {"step": feat_intake.GUIDED_STEPS.index(step_name), "answers": {}}
                _prompt, keyboard = feat_intake._guided_step_content(gd, broker_id=123)
                # feat_intake.py:5117-5121, 5175-5365 — builder canonical của guided.
                self.assertIn(labels[label_key], self._labels(keyboard), step_name)
                built_steps.append(step_name)
        self.assertEqual(
            built_steps,
            [step for step in feat_intake.GUIDED_STEPS if step not in {
                "price", "building_detail", "photos", "description"}],
        )

    def test_guidedphoto_expectation_requires_summary_photos_and_no_photo_retry(self) -> None:
        expectation = run_trial.SCENARIOS["GUIDEDPHOTO"]["expect"]
        good = grade_expectation(
            [
                # feat_intake.py:5803-5804
                "Em đã giữ phần tin đang nhập thành nháp rồi nhé ✓",
                # utils.py:787,879
                "Em tóm tắt lại tin này nhé:\n📸 Ảnh: 2 ảnh",
            ],
            ["✅ Đúng rồi, lưu tin"],  # utils.py:909
            expectation,
        )
        self.assertEqual(good.status, "ĐẠT")
        bad = grade_expectation(
            [
                "Em đã giữ phần tin đang nhập thành nháp rồi nhé ✓",
                "Em tóm tắt lại tin này nhé:\n📸 Ảnh: 2 ảnh",
                # feat_intake.py:3425-3426
                "Em nhận bài mới rồi! Anh gửi ảnh ngay sau tin này (trong 5 giây) giúp em nhé 📥",
            ],
            ["✅ Đúng rồi, lưu tin"], expectation,
        )
        self.assertEqual(bad.status, "SAI")

    def test_lonevideo_expectation_distinguishes_both_video_paths(self) -> None:
        expectation = run_trial.SCENARIOS["LONEVIDEO"]["expect"]
        good = grade_expectation(
            [
                # feat_intake.py:4259
                "🎬 Em lấy chữ kèm video rồi; video em chưa lưu được, chỉ lưu ảnh nhé.",
                # utils.py:787
                "Em tóm tắt lại tin này nhé:",
                # bot.py:407
                "🎬 Video em chưa lưu được ạ. Gửi ảnh giúp em nhé, em cần ảnh để lưu tin.",
            ],
            ["✅ Đúng rồi, lưu tin"],  # utils.py:909
            expectation,
        )
        self.assertEqual(good.status, "ĐẠT")
        bad = grade_expectation(
            [
                "🎬 Em lấy chữ kèm video rồi; video em chưa lưu được, chỉ lưu ảnh nhé.",
                "Em tóm tắt lại tin này nhé:",
                "🎬 Video em chưa lưu được ạ. Gửi ảnh giúp em nhé, em cần ảnh để lưu tin.",
                # bot.py:401-403
                "Em hiểu chữ và ảnh ạ. Gửi chữ hoặc ảnh để em xử lý nhé.",
            ],
            ["✅ Đúng rồi, lưu tin"], expectation,
        )
        self.assertEqual(bad.status, "SAI")

    def test_entries_are_selectable_and_all_order_places_them_after_dupupdate(self) -> None:
        self.assertIn("GUIDEDPHOTO", run_trial.SCENARIOS)
        self.assertIn("LONEVIDEO", run_trial.SCENARIOS)
        self.assertEqual(
            run_trial.all_scenario_names()[-3:],
            ["DUPUPDATE", "GUIDEDPHOTO", "LONEVIDEO"])
        posts = run_trial.make_posts("QWERT")
        self.assertIn("Ghi chú nội bộ: QWERT.", posts["GUIDED"])
        self.assertIn("Ghi chú nội bộ: QWERT.", posts["VIDEO"])

    def test_all_dry_run_needs_no_secret_and_prints_the_correct_guided_entry_path(self) -> None:
        output = io.StringIO()
        with patch.object(sys, "argv", ["run_trial.py", "--all", "--dry-run"]), \
                patch.object(run_trial, "validate_secret_locations",
                             side_effect=AssertionError("dry-run không được đọc secret")), \
                patch.object(run_trial, "read_env",
                             side_effect=AssertionError("dry-run không được đọc env")), \
                contextlib.redirect_stdout(output):
            result = run_trial.main()
        self.assertEqual(result, 0)
        self.assertIn(
            "Bước đầu: /menu → Quản lý căn → Nhập căn → "
            "✍️ Nhập từ đầu (em hỏi từng bước)", output.getvalue())

    def test_guidedphoto_sends_two_generated_photos_then_the_tagged_post(self) -> None:
        runner = RecordingRunner()
        source = SimpleNamespace(
            image_paths=[Path("one.jpg"), Path("two.jpg")],
            video_path=Path("video.mp4"))
        with patch("run_trial.asyncio.sleep", new=AsyncMock()):
            asyncio.run(runner.scenario_guidedphoto(source))
        clicks = [item[1][0] for item in runner.actions if item[0] == "click"]
        labels = run_trial.GUIDEDPHOTO_LABELS
        self.assertEqual(
            clicks[:3],
            [labels["listings_menu"], labels["new_listing"], labels["guided_mode"]],
        )
        self.assertEqual(
            clicks[3:],
            [labels["bedrooms"], labels["bathrooms"], labels["ptype"],
             labels["skip"], labels["skip"], labels["skip"], labels["skip"],
             labels["skip"], labels["furnishing"], labels["pet"],
             labels["availability"], labels["lease_min"], labels["deposit"],
             labels["pay_schedule"], labels["amenities_done"]],
        )
        photos = [item for item in runner.actions if item[0] == "photo"]
        self.assertEqual(
            photos,
            [("photo", "GUIDEDPHOTO", Path("one.jpg"), {"wait": False}),
             ("photo", "GUIDEDPHOTO", Path("two.jpg"), {"wait": False})])
        pasted = [item for item in runner.actions
                  if item[:2] == ("text", "GUIDEDPHOTO")][-1]
        self.assertEqual(pasted[2], "/huy")
        tagged = [item for item in runner.actions
                  if item[:2] == ("text", "GUIDEDPHOTO")][-2]
        self.assertIn("Ghi chú nội bộ: QWERT.", tagged[2])
        self.assertIn(("save", "GUIDEDPHOTO"), runner.actions)

    def test_lonevideo_sends_captioned_then_uncaptioned_video_and_saves(self) -> None:
        runner = RecordingRunner()
        source = SimpleNamespace(
            image_paths=[Path("one.jpg"), Path("two.jpg"), Path("three.jpg")],
            video_path=Path("trial.mp4"))
        asyncio.run(runner.scenario_lonevideo(source))
        videos = [item for item in runner.actions if item[0] == "video"]
        self.assertEqual(videos[0][1:3], ("LONEVIDEO", Path("trial.mp4")))
        self.assertIn("Ghi chú nội bộ: QWERT.", videos[0][3]["caption"])
        self.assertEqual(videos[1], ("video", "LONEVIDEO", Path("trial.mp4"), {}))
        self.assertIn(("save", "LONEVIDEO"), runner.actions)
        self.assertIn(("text", "LONEVIDEO", "/huy", {}), runner.actions)

    def test_lonevideo_expectations_are_the_real_bot_constants(self) -> None:
        expectation = run_trial.SCENARIOS["LONEVIDEO"]["expect"]
        required = [group[0] for group in expectation["must_see"]]
        # feat_intake.py:4259 và bot.py:407 — hai câu trả lời canonical.
        import bot
        self.assertEqual(required[0], feat_intake.ALBUM_VIDEO_NOTE)
        self.assertEqual(required[2], bot.LONE_VIDEO_NOTE)

    def test_local_bot_pid_change_marks_the_active_scenario_as_restart(self) -> None:
        fingerprints = iter([((10, 100.0),), ((11, 101.0),)])
        recorder = MemoryRecorder()
        runner = run_trial.TrialRunner(
            SimpleNamespace(), SimpleNamespace(), recorder, run_tag="QWERT",
            clock=lambda: run_trial.datetime(2026, 11, 7, tzinfo=run_trial.timezone.utc),
            restart_probe=lambda: next(fingerprints),
        )
        runner.current_scenario = "1"
        runner._poll_restart()
        self.assertEqual(runner.restart_markers[0]["scenario"], "1")
        self.assertEqual(runner.restart_markers[0]["label"], "RESTART (PID bot đổi)")
        self.assertEqual(recorder.rows[0]["event"], "restart")

    def test_send_video_supplies_explicit_streamable_video_metadata(self) -> None:
        client = FakeVideoClient()
        runner = run_trial.TrialRunner(
            client, 456, MemoryRecorder(), run_tag="QWERT", restart_probe=lambda: ())
        runner.last_action = float("-inf")
        with patch.object(runner, "wait_bot", new=AsyncMock(return_value=[])):
            asyncio.run(runner.send_video(
                "LONEVIDEO", Path("trial.mp4"), caption="Video thử"))

        self.assertEqual(len(client.send_file_calls), 1)
        entity, path, kwargs = client.send_file_calls[0]
        self.assertEqual(entity, 456)
        self.assertEqual(path, "trial.mp4")
        self.assertEqual(kwargs["caption"], "Video thử")
        self.assertEqual(kwargs["mime_type"], "video/mp4")
        self.assertIs(kwargs["supports_streaming"], True)
        self.assertNotIn("force_document", kwargs)
        self.assertEqual(len(kwargs["attributes"]), 1)
        attribute = kwargs["attributes"][0]
        self.assertIsInstance(attribute, run_trial.DocumentAttributeVideo)
        self.assertEqual(attribute.duration, TRIAL_VIDEO_DURATION_S)
        self.assertEqual(attribute.w, TRIAL_VIDEO_WIDTH)
        self.assertEqual(attribute.h, TRIAL_VIDEO_HEIGHT)
        self.assertIs(attribute.supports_streaming, True)


class GenerateTrialVideoTest(unittest.TestCase):
    def test_generates_a_small_valid_mp4_in_the_requested_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = generate_trial_video(root, seed="QWERT")
            self.assertEqual(path.parent, root)
            self.assertEqual(path.suffix, ".mp4")
            data = path.read_bytes()
            self.assertIn(b"ftyp", data[:64])
            self.assertIn(b"moov", data)
            self.assertIn(b"mdat", data)
            ffprobe = shutil.which("ffprobe")
            if ffprobe:
                result = subprocess.run(
                    [ffprobe, "-v", "error", "-show_entries", "stream=codec_type",
                     "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                    capture_output=True, text=True, timeout=15, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip().splitlines(), ["video", "audio"])

    def test_fails_in_vietnamese_when_no_writer_is_available(self) -> None:
        real_import = __import__

        def without_cv2(name, *args, **kwargs):
            if name == "cv2":
                raise ImportError("cv2 bị tắt trong test")
            return real_import(name, *args, **kwargs)

        with tempfile.TemporaryDirectory() as temp, \
                patch("common.shutil.which", return_value=None), \
                patch("builtins.__import__", side_effect=without_cv2):
            with self.assertRaisesRegex(
                    RuntimeError, "Không tạo được video MP4 thử nghiệm"):
                generate_trial_video(Path(temp), seed="NOPE")


if __name__ == "__main__":
    unittest.main()
