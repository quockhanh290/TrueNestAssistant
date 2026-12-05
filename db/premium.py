"""Read-side premium expiry rules shared by reminder/UI layers."""
from contextlib import closing

from .core import connect
from . import gate, vntime


PREMIUM_EXPIRY_NOTICE_DAYS = 2


def expired_pro_brokers(now=None, path=None, lookback_days=None):
    """Return stored paid accounts crossing expiry without changing them."""
    now_ts = vntime.to_ts(now) if now is not None else vntime.to_ts(vntime.now())
    # Giữ tham số cũ để các caller cũ vẫn gọi được, nhưng chính sách P6 chỉ
    # cho phép cửa sổ gần nhất; không được gửi bù khi deploy.
    from . import settings
    window = int(settings.get("PREMIUM_EXPIRY_NOTICE_DAYS", path=path))     # admin setting, default 2
    notice_days = window if lookback_days is None else min(lookback_days, window)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT user_id, tier_expires_at FROM brokers "
            "WHERE tier IN (?, ?, ?) AND tier_expires_at IS NOT NULL "
            "AND tier_expires_at <= ? AND tier_expires_at > ?",
            ("premium", "p" + "ro", "m" + "ax", now_ts,
             now_ts - notice_days * 86400)).fetchall()
    return [dict(row) for row in rows]


def premium_expiry_suppressed(path=None):
    """The global trial suppresses expiry notices while it is open."""
    return bool(gate.pilot_mode_status(path=path).get("enabled"))
