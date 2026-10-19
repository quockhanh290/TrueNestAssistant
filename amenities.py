"""Canonical Vietnamese display labels for amenity codes.

Stored listings keep their codes.  Bot copy and WebApp API presentation both
read this table, while unknown broker-entered free text is returned unchanged.
"""

AMENITY_LABELS = {
    "pool": "Hồ bơi", "gym": "Gym", "parking": "Chỗ đậu xe",
    "seaview": "View biển", "cityview": "View thành phố", "balcony": "Ban công",
    "pet": "Cho pet", "security": "An ninh 24/7", "laundry": "Giặt sấy",
    "wifi": "Wifi mạnh", "kitchen": "Bếp đầy đủ", "ac": "Điều hòa",
    "cleaning": "Dọn phòng", "elevator": "Thang máy",
}


def amenity_label(value):
    """Known code -> shared Vietnamese label; free text is preserved."""
    return AMENITY_LABELS.get(str(value or "").strip().lower(), value)
