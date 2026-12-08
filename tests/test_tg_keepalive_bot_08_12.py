"""RANUT 08/12: renter bot /me answered after >20 s (staging renter_bot.log, same minute: "Bot API call failed
(TimedOut); retry 1/3"). on_me only sends one reply, so the time was the network: httpx drops an idle connection to
Telegram after 5 s, so a reply after a pause paid a new TCP+TLS handshake, and from the VPS one now and then stalls
5-20 s (measured 08/12). Telegram keeps an idle connection >= 240 s (measured 08/12), so the bots keep theirs 110 s.
"""
def test_bot_requests_keep_idle_connections_longer_than_a_pause_between_replies():
    """httpx's default keepalive_expiry is 5 s: every reply after a 5 s pause paid a new handshake."""
    from tgkit import tg_retry
    request = tg_retry.make_request()
    expiry = request._client._transport._pool._keepalive_expiry
    assert 30 <= expiry < 240                      # Telegram keeps idle >= 240 s (measured 08/12)
    assert request._client_kwargs["limits"].max_connections == tg_retry.POOL_SIZE
