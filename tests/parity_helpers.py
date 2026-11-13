"""Reusable real-path helpers for bot/web parity tests."""
import asyncio
import http.client
import inspect
import json
import os
import sys
import threading
import uuid
from unittest.mock import patch

from core import config


async def bot_call(handler, user_id, text=None, callback=None):
    """Run a bot handler with test_flows' Telegram mocks; return its outbox."""
    from test_flows import (MockCallbackQuery, MockChat, MockContext,
                            MockMessage, MockUpdate, MockUser)
    outbox = []
    user, chat = MockUser(user_id), MockChat(user_id)
    message = MockMessage(outbox, chat, user, text=text)
    if callback is not None:
        update = MockUpdate(callback_query=MockCallbackQuery(
            outbox, callback, user, message))
    else:
        update = MockUpdate(message=message)
    context = MockContext(outbox)
    result = handler(update, context)
    if inspect.isawaitable(result):
        await result
    return outbox


def web_call(method, path, body, broker):
    """Call a mini-app route through an actual temporary HTTP server."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    webapp = os.path.join(root, "webapp")
    if webapp not in sys.path:
        sys.path.insert(0, webapp)
    import server

    with patch.object(server, "DEV_MODE", True):
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            path += ("&" if "?" in path else "?") + f"demo=1&broker_id={broker}"
            data = None if body is None else json.dumps(body).encode()
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=15)
            try:
                headers = {"Content-Type": "application/json"}
                if method == "POST":
                    headers["Idempotency-Key"] = uuid.uuid4().hex
                conn.request(method, path, body=data, headers=headers)
                response = conn.getresponse()
                raw = response.read().decode("utf-8", "replace")
            finally:
                conn.close()
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=5)
    try:
        return response.status, json.loads(raw)
    except ValueError:
        return response.status, raw


def snapshot(tables):
    """Return normalised persistent rows, using the write-parity row reader."""
    from test_write_parity import _rows
    return {table: _rows(config.DB_PATH, table) for table in tables}
