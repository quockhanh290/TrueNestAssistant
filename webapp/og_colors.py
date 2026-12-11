"""OGIMG 07/12: colours of the /s/ link-preview image (Pillow cannot read CSS variables).

Every value is copied from webapp/static/v3/tokens.css, palette `cl`, light scheme (the preview card is drawn
once for every viewer, so it uses the default light `cl` look of the /s/ page; mock
C:/tmp/sdesign-0707/mock/og/og.css draws it the same way). Change a token there -> change it here.
"""


def _hex(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def _mix(color, percent, base):
    """CSS color-mix(in srgb, color percent%, base)."""
    return tuple(round(c * percent / 100 + b * (100 - percent) / 100) for c, b in zip(color, base))


SURFACE = _hex("#fbfaf6")        # --b-surface (cl light)
INK = _hex("#141413")            # --b-ink (cl light)
PRIMARY = _hex("#b5502d")        # --b-primary (cl light)
ON_PRIMARY = _hex("#ffffff")     # --b-on-primary (cl light)
PHOTO_BG = _hex("#e3dfd2")       # --b-photo-bg (cl light)
HERO_BG = _hex("#b5502d")        # --b-hero-bg (cl light): the no-photo card
HERO_FG = _hex("#ffffff")        # --b-hero-fg (cl light)
HERO_LINE = _hex("#cf7a58")      # --b-hero-line (cl light): the faint house drawing
ON_SCRIM = _hex("#ffffff")       # --b-on-scrim (shared)
SCRIM_RGB = _hex("#141413")      # --b-scrim rgba(20,20,19,.62) / --b-shade rgba(20,20,19,.80)
SCRIM_ALPHA = 0.62               # --b-scrim
SHADE_ALPHA = 0.80               # --b-shade

# Name-bar colours from Khanh's approved 11/12 mock.
NAMEBAR_MUTED = (170, 164, 154)
NAMEBAR_DARK_TINT = (18, 16, 14)
NAMEBAR_GLASS_MUTED = (205, 198, 188)
NAMEBAR_GLASS_LINK = (246, 200, 178)

# Status chip: text = --b-open / --b-rented / --b-urgent (shared, light); background = --st-*-soft,
# i.e. color-mix(in srgb, <status> 14%, --b-surface).
_OPEN = _hex("#0b6b35")          # --b-open
_RENTED = _hex("#56636b")        # --b-rented
_URGENT = _hex("#b32616")        # --b-urgent (the page shows "uncertain" with the attn = urgent colours)
STATUS = {
    "open": (_mix(_OPEN, 14, SURFACE), _OPEN),
    "rented": (_mix(_RENTED, 14, SURFACE), _RENTED),
    "uncertain": (_mix(_URGENT, 14, SURFACE), _URGENT),
}
