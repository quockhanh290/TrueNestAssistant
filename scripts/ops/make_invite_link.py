"""DEMANDHOOK: make the invite link a broker sends to a new broker, with the area code.

Usage: python scripts/ops/make_invite_link.py --bot <bot username> --ref <broker id or ref code> --area <district code>
Prints https://t.me/<bot>?start=ref_<ref>__k_<area>.  The area code is checked with the same function the
bot uses when it receives the link (db.demand_counts.parse_area_code), so a printed link is always accepted.
Reads no secret file and touches no database.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

BOT_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{3,31}$")
REF_RE = re.compile(r"^[A-Za-z0-9]{1,24}$")


def build_link(bot, ref, area):
    """The link, or raises ValueError with a Vietnamese reason."""
    from db import demand_counts
    bot = str(bot or "").lstrip("@")
    if not BOT_RE.match(bot):
        raise ValueError("Tên bot không hợp lệ")
    ref = str(ref or "")
    if ref.startswith("ref_"):
        ref = ref[len("ref_"):]
    if not REF_RE.match(ref):
        raise ValueError("Mã giới thiệu chỉ gồm chữ và số")
    area = str(area or "")
    if demand_counts.parse_area_code("k_" + area) != area:
        raise ValueError("Mã quận không hợp lệ: %s" % area)
    param = "ref_%s__k_%s" % (ref, area)
    if len(param) > 64:
        raise ValueError("Tham số start dài quá 64 ký tự")
    return "https://t.me/%s?start=%s" % (bot, param)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--bot", required=True, help="bot username, with or without @")
    parser.add_argument("--ref", required=True, help="inviter broker id or ref code")
    parser.add_argument("--area", required=True, help="district code, for example ngu_hanh_son")
    args = parser.parse_args(argv)
    try:
        print(build_link(args.bot, args.ref, args.area))
    except ValueError as exc:
        sys.stderr.reconfigure(encoding="utf-8")
        print("Lỗi: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
