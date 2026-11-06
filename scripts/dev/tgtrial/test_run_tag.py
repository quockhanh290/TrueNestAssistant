from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image

import run_trial
from common import generate_trial_images, grade_expectation


def _dhash(path: Path) -> int:
    img = Image.open(path).convert("L").resize((9, 8))
    px = list(img.getdata())
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (px[row * 9 + col] > px[row * 9 + col + 1])
    return bits


class RunTagTest(unittest.TestCase):
    def test_tag_is_letters_only_and_differs_between_runs(self) -> None:
        a, b = run_trial.make_run_tag(1_000_000), run_trial.make_run_tag(1_000_007)
        self.assertRegex(a, r"^[A-Z]{5}$")
        self.assertNotEqual(a, b)

    def test_different_runs_give_different_text_for_every_post(self) -> None:
        p1, p2 = run_trial.make_posts("AAAAB"), run_trial.make_posts("AAAAC")
        for key in ("A", "B", "B_NO_DATE", "C", "D"):
            self.assertNotEqual(p1[key], p2[key], key)

    def test_same_run_repeats_are_identical(self) -> None:
        self.assertEqual(run_trial.make_posts("QWERT")["A"], run_trial.make_posts("QWERT")["A"])

    def test_must_see_fields_survive(self) -> None:
        posts = run_trial.make_posts("QWERT")
        a = posts["A"].casefold()
        for token in ("căn hộ", "2 phòng ngủ", "15/11", "12tr", "võ nguyên giáp"):
            self.assertIn(token.casefold(), a)
        self.assertIn("nguyễn văn thoại", posts["C"].casefold())
        self.assertIn("an thượng 4", posts["D"].casefold())
        self.assertIn("hồ nghinh", posts["B"].casefold())
        self.assertIn("hồ nghinh", posts["B_NO_DATE"].casefold())
        self.assertNotRegex(run_trial.make_run_tag(), r"\d")
        # tag không thêm chữ số nào vào bài
        for key, base in (("A", run_trial.POST_A), ("C", run_trial.POST_C), ("D", run_trial.POST_D)):
            self.assertEqual(
                [c for c in posts[key] if c.isdigit()], [c for c in base if c.isdigit()])

    def test_images_change_with_seed_and_stay_same_without(self) -> None:
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2, \
                tempfile.TemporaryDirectory() as t3:
            base = generate_trial_images(Path(t1), 8)
            again = generate_trial_images(Path(t2), 8)
            seeded1 = generate_trial_images(Path(t3), 8, seed="AAAAB")
            self.assertEqual([p.read_bytes() for p in base], [p.read_bytes() for p in again])
            with tempfile.TemporaryDirectory() as t4:
                seeded2 = generate_trial_images(Path(t4), 8, seed="AAAAC")
                for x, y in zip(seeded1, seeded2):
                    dist = bin(_dhash(x) ^ _dhash(y)).count("1")
                    self.assertGreater(dist, 5, x.name)
                for x, y in zip(base, seeded1):
                    self.assertGreater(bin(_dhash(x) ^ _dhash(y)).count("1"), 5, x.name)

    def test_new_scenarios_registered(self) -> None:
        names = list(run_trial.SCENARIOS)
        self.assertEqual(names[-2:], ["TEXTFIRST", "DUPUPDATE"])
        self.assertNotIn("OLDPHOTO", names)
        verdict = grade_expectation(
            ["💡 Tin này có vẻ giống tin X", "Em đã nhận lựa chọn cập nhật căn cũ ✓"],
            ["🔄 Cập nhật căn cũ"], run_trial.SCENARIOS["DUPUPDATE"]["expect"])
        self.assertEqual(verdict.status, "ĐẠT")


if __name__ == "__main__":
    unittest.main()
