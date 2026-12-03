"""Sinh webapp/static/v3/i18n-en.js tu webapp/broker_text.py (BROKER-EN 03/12).

Chay: python tools/gen_broker_i18n.py
Chi doc bang chu (khong nap app, khong dung DB).
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("broker_text", ROOT / "webapp" / "broker_text.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    mod = _load()
    out = ROOT / "webapp" / "static" / "v3" / "i18n-en.js"
    out.write_text(mod.js_source(), encoding="utf-8", newline="\n")
    print("ghi %s: %d cau" % (out.relative_to(ROOT), len(mod.EN)))


if __name__ == "__main__":
    main()
