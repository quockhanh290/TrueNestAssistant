"""Standalone process for the renter sale bot."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import logging
from logging.handlers import RotatingFileHandler
import os
import socket

log = logging.getLogger(__name__)


def load_token(environ, base_dir):
    token = str(environ.get("RENTER_BOT_TOKEN", "") or "").strip()
    if not token:
        try:
            with open(os.path.join(base_dir, "renter_token.txt"), encoding="utf-8") as handle:
                token = handle.read().strip()
        except OSError:
            token = ""
    main_token = str(environ.get("TELEGRAM_BOT_TOKEN", "") or "").strip()
    return token if token and token != main_token else None


def _single_instance_lock(environ):
    port = int(environ.get("RENTER_LOCK_PORT", "47832"))
    lock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        lock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    lock.bind(("127.0.0.1", port))
    return lock


def _configure_logging(environ, base_dir):
    log_dir = str(environ.get("TRUENEST_LOG_DIR", "") or "").strip()
    if not log_dir:
        log_dir = os.path.join(base_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)
    handler = RotatingFileHandler(os.path.join(log_dir, "renter_bot.log"),
                                  maxBytes=5_000_000, backupCount=5,
                                  encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[handler])
    # HTTP client INFO records contain full Bot API URLs, including the token.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def main(environ=None, base_dir=None):
    environ = os.environ if environ is None else environ
    base_dir = os.path.dirname(os.path.abspath(__file__)) if base_dir is None else base_dir
    token = load_token(environ, base_dir)
    if not token:
        log.warning("RENTER_BOT_TOKEN or renter_token.txt is missing (or equals TELEGRAM_BOT_TOKEN)")
        return 0
    import importlib
    feat_renter = importlib.import_module("feat_renter")
    _configure_logging(environ, base_dir)
    lock = _single_instance_lock(environ)
    import tg_safe
    tg_safe.install()  # STALEQ: late button presses must not drop the action
    try:
        feat_renter.build_application(token).run_polling()
    finally:
        lock.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
