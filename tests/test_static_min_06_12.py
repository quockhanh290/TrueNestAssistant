"""MINIFY 06/12: the server serves the build-time minified .js when it exists; WEBAPP_MIN=0 or a missing copy -> source."""
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import test_flows  # noqa: E402,F401
import server  # noqa: E402


class StaticMinCase(unittest.TestCase):
    def test_min_copy_wins_and_can_be_turned_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "v3"))
            open(os.path.join(tmp, "v3", "pages-hub.js"), "w").write("a")
            # T2FIX 13/12: other test modules set WEBAPP_MIN=0 at import and leak it into this worker; this test needs it unset.
            env = {k: v for k, v in os.environ.items() if k != "WEBAPP_MIN"}
            with patch.object(server, "STATIC_MIN_DIR", tmp), patch.dict(os.environ, env, clear=True):
                full, inside = server.Handler._resolve("v3/pages-hub.js")
                self.assertTrue(inside)
                self.assertEqual(os.path.dirname(os.path.dirname(full)), tmp)
                with patch.dict(os.environ, {"WEBAPP_MIN": "0"}):
                    self.assertTrue(server.Handler._resolve("v3/pages-hub.js")[0].startswith(server.STATIC_DIR))
                # no min copy for this file, and css/html never switch
                self.assertTrue(server.Handler._resolve("v3/pages-clients.js")[0].startswith(server.STATIC_DIR))
                self.assertTrue(server.Handler._resolve("v3/index.html")[0].startswith(server.STATIC_DIR))

    def test_traversal_still_refused(self):
        self.assertFalse(server.Handler._resolve("../../token.txt")[1])


if __name__ == "__main__":
    unittest.main()
