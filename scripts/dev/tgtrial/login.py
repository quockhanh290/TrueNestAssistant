"""Đăng nhập một lần cho tài khoản Telegram thử riêng."""

from __future__ import annotations

import argparse
import asyncio
import getpass
import sys

from telethon import TelegramClient

from common import (
    ENV_PATH,
    SESSION_PATH,
    TrialConfigError,
    configure_utf8_stdio,
    read_env,
    validate_secret_locations,
)


def _display_name(user: object) -> str:
    first = getattr(user, "first_name", "") or ""
    last = getattr(user, "last_name", "") or ""
    username = getattr(user, "username", None)
    name = " ".join(part for part in (first, last) if part).strip()
    return name or (f"@{username}" if username else "tài khoản Telegram")


async def _run(check_only: bool) -> int:
    validate_secret_locations()
    env = read_env()
    SESSION_PATH.parent.mkdir(parents=True, exist_ok=True)
    client = TelegramClient(str(SESSION_PATH), int(env["TG_API_ID"]), env["TG_API_HASH"])
    await client.connect()
    try:
        authorized = await client.is_user_authorized()
        if check_only:
            if not authorized:
                print("Phiên chưa đăng nhập hoặc đã hết hiệu lực.", file=sys.stderr)
                return 1
            print(f"Phiên còn hiệu lực: {_display_name(await client.get_me())}")
            return 0
        if not authorized:
            await client.send_code_request(env["TG_PHONE"])
            code = input("Nhập mã OTP Telegram: ").strip()
            try:
                await client.sign_in(env["TG_PHONE"], code)
            except Exception as exc:
                from telethon.errors import SessionPasswordNeededError

                if not isinstance(exc, SessionPasswordNeededError):
                    raise
                password = getpass.getpass("Nhập mật khẩu xác minh 2 lớp: ")
                await client.sign_in(password=password)
        me = await client.get_me()
        print(f"Tài khoản thử: {_display_name(me)} — đã lưu phiên.")
        return 0
    finally:
        await client.disconnect()


def main() -> int:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true",
        help="Chỉ kiểm phiên; không hỏi OTP/mật khẩu và dùng được trong shell không tương tác.",
    )
    args = parser.parse_args()
    try:
        return asyncio.run(_run(args.check))
    except TrialConfigError as exc:
        print(f"Lỗi cấu hình: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Đã huỷ đăng nhập.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
