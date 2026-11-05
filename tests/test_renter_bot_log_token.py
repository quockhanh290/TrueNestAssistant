import logging

import renter_bot


FAKE_TOKEN = "123:ABC"
FAKE_URL = f"https://api.telegram.org/bot{FAKE_TOKEN}/getUpdates"


def test_configure_logging_suppresses_http_client_info(tmp_path):
    root = logging.getLogger()
    old_handlers = root.handlers[:]
    old_level = root.level
    httpx = logging.getLogger("httpx")
    httpcore = logging.getLogger("httpcore")
    old_httpx_level = httpx.level
    old_httpcore_level = httpcore.level
    try:
        root.handlers.clear()
        httpx.setLevel(logging.NOTSET)
        httpcore.setLevel(logging.NOTSET)

        renter_bot._configure_logging(
            {"TRUENEST_LOG_DIR": str(tmp_path)}, str(tmp_path)
        )
        httpx.info("HTTP Request: POST %s", FAKE_URL)
        for handler in root.handlers:
            handler.flush()

        log_text = (tmp_path / "renter_bot.log").read_text(encoding="utf-8")
        assert FAKE_TOKEN not in log_text
        assert httpx.getEffectiveLevel() >= logging.WARNING
        assert httpcore.getEffectiveLevel() >= logging.WARNING
    finally:
        for handler in root.handlers:
            handler.close()
        root.handlers[:] = old_handlers
        root.setLevel(old_level)
        httpx.setLevel(old_httpx_level)
        httpcore.setLevel(old_httpcore_level)
