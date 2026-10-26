"""Read-side premium expiry rules shared by reminder/UI layers."""
from contextlib import closing

from .core import connect
from . import gate, vntime


PREMIUM_EXPIRY_NOTICE_DAYS = 2  # Không gửi bù các Pro hết hạn trước cửa sổ thông báo.


def expired_pro_brokers(now=None, path=None, lookback_days=PREMIUM_EXPIRY_NOTICE_DAYS):
    """Return stored Pro accounts that have crossed expiry, without downgrading them."""
    now_ts = vntime.to_ts(now) if now is not None else vntime.to_ts(vntime.now())
    # Giữ tham số cũ để các caller cũ vẫn gọi được, nhưng chính sách P6 chỉ
    # cho phép cửa sổ gần nhất; không được gửi bù khi deploy.
    notice_days = min(lookback_days, PREMIUM_EXPIRY_NOTICE_DAYS)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT user_id, tier_expires_at FROM brokers "
            "WHERE tier = 'pro' AND tier_expires_at IS NOT NULL "
            "AND tier_expires_at <= ? AND tier_expires_at > ?",
            (now_ts, now_ts - notice_days * 86400)).fetchall()
    return [dict(row) for row in rows]


def premium_expiry_suppressed(path=None):
    """Pilot Pro entitlement suppresses expiry notices while the pilot is open."""
    return bool(gate.pilot_mode_status(path=path).get("enabled"))
