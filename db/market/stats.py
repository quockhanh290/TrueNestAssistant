"""Phép tính thống kê thuần cho Bản tin thị trường."""
from __future__ import annotations

import math
import statistics


def price_arrow(this_prices, prev_prices, min_offers: int = 30, z95: float = 1.96):
    """Mũi tên khi KTC Welch 95% của chênh trung bình không chứa 0."""
    a, b = list(this_prices), list(prev_prices)
    if len(a) < min_offers or len(b) < min_offers:
        return None
    delta = statistics.mean(a) - statistics.mean(b)
    se = math.sqrt(statistics.variance(a) / len(a) + statistics.variance(b) / len(b))
    margin = z95 * se
    if delta - margin > 0:
        return "up"
    if delta + margin < 0:
        return "down"
    return None

