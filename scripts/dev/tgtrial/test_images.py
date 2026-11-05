from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from common import generate_trial_images


class GenerateTrialImagesTest(unittest.TestCase):
    def test_generates_eight_distinct_large_jpegs(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            paths = generate_trial_images(Path(temp), 8)
            self.assertEqual(len(paths), 8)
            hashes = {hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
            self.assertEqual(len(hashes), 8)
            for path in paths:
                with Image.open(path) as image:
                    self.assertEqual(image.format, "JPEG")
                    self.assertGreaterEqual(min(image.size), 800)
                    self.assertEqual(image.size, (960, 800))

    def test_rejects_empty_batch(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, "count"):
                generate_trial_images(Path(temp), 0)


if __name__ == "__main__":
    unittest.main()
