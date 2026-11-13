"""graceful_stop.STOP_FILE: default next to the module, BOT_STOP_FILE env overrides it."""
import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import graceful_stop


def _reload(env):
    with patch.dict(os.environ, env, clear=False):
        if "BOT_STOP_FILE" not in env:
            os.environ.pop("BOT_STOP_FILE", None)
        return importlib.reload(graceful_stop).STOP_FILE


class StopFilePath(unittest.TestCase):
    def tearDown(self):
        with patch.dict(os.environ):
            os.environ.pop("BOT_STOP_FILE", None)
            importlib.reload(graceful_stop)

    def test_default_unchanged(self):
        got = _reload({})
        self.assertEqual(got, Path(graceful_stop.__file__).with_name(".bot_stop"))

    def test_env_overrides(self):
        d = Path(tempfile.mkdtemp(prefix="gstop_env_"))
        target = d / "x" / ".bot_stop"
        self.assertEqual(_reload({"BOT_STOP_FILE": str(target)}), target)

    def test_empty_env_falls_back(self):
        got = _reload({"BOT_STOP_FILE": ""})
        self.assertEqual(got.name, ".bot_stop")
        self.assertEqual(got.parent, Path(graceful_stop.__file__).parent)

    def test_create_and_remove_at_env_path(self):
        d = Path(tempfile.mkdtemp(prefix="gstop_env_"))
        target = d / ".bot_stop"
        sf = _reload({"BOT_STOP_FILE": str(target)})
        sf.write_text("stop")
        self.assertTrue(graceful_stop.STOP_FILE.exists())
        graceful_stop.STOP_FILE.unlink()
        self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
