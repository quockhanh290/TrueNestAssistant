from __future__ import annotations

import unittest

from common import grade_expectation


EXPECTATION = {
    # broker-trial-2026-11-04.md mục 1: thẻ phải có căn hộ, 2 phòng ngủ và nút.
    "must_see": [["căn hộ"], ["2 phòng ngủ", "2 pn"]],
    "must_not_see": ["quá ngắn"],
    "min_buttons": 1,
}


class GradeExpectationTest(unittest.TestCase):
    def test_passes_when_each_meaning_group_and_button_are_present(self) -> None:
        result = grade_expectation(
            ["Em tóm tắt: Căn hộ, 2 PN"], ["Đúng rồi, lưu tin"], EXPECTATION
        )
        self.assertEqual(result.status, "ĐẠT")
        self.assertEqual(result.missing_groups, ())
        self.assertEqual(result.button_count, 1)

    def test_fails_with_missing_group(self) -> None:
        result = grade_expectation(["Em tóm tắt: căn hộ"], ["Lưu"], EXPECTATION)
        self.assertEqual(result.status, "SAI")
        self.assertEqual(result.missing_groups, (("2 phòng ngủ", "2 pn"),))

    def test_fails_on_forbidden_text_or_button_shortage(self) -> None:
        result = grade_expectation(
            ["Căn hộ 2 phòng ngủ nhưng bài quá ngắn"], [], EXPECTATION
        )
        self.assertEqual(result.status, "SAI")
        self.assertEqual(result.forbidden_hits, ("quá ngắn",))
        self.assertEqual(result.required_buttons, 1)

    def test_is_unclear_without_bot_evidence(self) -> None:
        result = grade_expectation([], [], EXPECTATION)
        self.assertEqual(result.status, "KHÔNG RÕ")
        self.assertEqual(len(result.missing_groups), 2)


if __name__ == "__main__":
    unittest.main()
