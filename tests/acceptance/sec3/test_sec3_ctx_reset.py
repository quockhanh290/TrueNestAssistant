"""SEC3a: the AI caller is reset per update / per request, whatever the concurrency or HTTP model."""
import asyncio
from types import SimpleNamespace

from ai import ai_budget


def test_bot_second_update_in_same_context_sees_none(monkeypatch):
    import bot
    # pre-seed so record_last_seen returns before touching any database
    monkeypatch.setitem(bot._last_seen_writes, 111, 1e12)
    u1 = SimpleNamespace(effective_user=SimpleNamespace(id=111, is_bot=False),
                         effective_chat=SimpleNamespace(type="group"))
    u2 = SimpleNamespace(effective_user=None, effective_chat=SimpleNamespace(type="channel"))
    seen = []

    async def main():  # one task = one shared context, updates run back to back
        await bot.record_last_seen(u1, None)
        seen.append(ai_budget.current_actor())
        await bot.record_last_seen(u2, None)
        seen.append(ai_budget.current_actor())

    asyncio.run(main())
    assert seen[0] is not None and seen[0][0] == 111
    assert seen[1] is None


def test_server_second_request_in_same_thread_sees_none():
    from webapp import server
    seen = []

    def make(authed):
        h = object.__new__(server.Handler)
        h.headers = {}   # _guarded now reads request headers before dispatch

        def fake_handle(method):
            if authed:
                ai_budget.set_actor(42, "broker")
            seen.append(ai_budget.current_actor())
        h._handle = fake_handle
        return h

    make(True)._guarded("GET")
    make(False)._guarded("GET")   # public request, same thread/context
    assert seen[0] is not None and seen[0][0] == 42
    assert seen[1] is None
