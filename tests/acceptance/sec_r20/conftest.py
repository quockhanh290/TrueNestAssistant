"""SEC-R20: register the marker of the tests whose AI answer is faked (no network)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))


def pytest_configure(config):
    config.addinivalue_line("markers", "ai_fake: the model answer is faked; tests the merge rule, never the network")
