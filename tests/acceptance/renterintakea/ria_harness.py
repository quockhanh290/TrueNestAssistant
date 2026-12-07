"""RENTERINTAKE A (Khanh 03/12/2026) acceptance harness. Spec: renter-intake-a-spec-03-12.md (side-session notes).

ACCEPTANCE FILE (rule R21): written by the gate. Do not edit, rename, skip or xfail anything in this folder; change
product code only.

Builds on tests/acceptance/clientbot/cb_harness.py (temporary SQLite file, one VN clock, fake Telegram objects, the AI
faked at the HTTP layer urllib.request.urlopen, never by stubbing read_demand).
"""
import datetime as dt
import json
import pathlib
import sys
from zoneinfo import ZoneInfo

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "clientbot"), str(HERE.parents[1]), str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

from cb_harness import env  # noqa: E402,F401

VN = ZoneInfo("Asia/Ho_Chi_Minh")
LANGS = ("vi", "en", "ru", "zh", "ko")

# The 9 SOFTREQ keys (db/softreq.py:25) and their approved labels (db/softreq.py:28-39, Khanh 30/11).
from db import softreq  # noqa: E402

KEYS = softreq.KEYS
STORE_KEY = "softreq_keys"            # spec A1: the parsed_fields key holding the renter's SOFTREQ wishes

# ---- wording Khanh approved 03/12 (ui/mock-v3-renter-request-2026-12-03/README.md, report section "Phuong an A") ----
# RENTERCOPY 07/12 (A4, Khanh duyệt): any of five languages, and the bot asks for what is missing; same example.
ASK_TEXT_VI_TAIL = ('viết nhu cầu thuê trong một tin, bằng tiếng Việt, English, Русский, 中文 hay 한국어 đều được. '
                    'Càng chi tiết, căn gửi tới càng sát; thiếu gì mình sẽ hỏi thêm. Ví dụ: '
                    '"Căn hộ 2PN ở Sơn Trà, tối đa 15 triệu, đủ nội thất, vào ở đầu tháng 1, thuê 12 tháng, có nuôi '
                    'chó nhỏ, gần biển, yên tĩnh."')
ASK_TEXT_EN = ('Write your rental request in one message, in any of Vietnamese, English, Russian, Chinese or Korean. '
               "The more detail, the closer the homes; if something is missing I'll ask. For "
               'example: "2-bedroom apartment in Son Tra, up to 15 million, fully furnished, move in early January, '
               '12-month lease, I have a small dog, near the beach, quiet."')
EXAMPLE_VI = ("Căn hộ 2PN ở Sơn Trà, tối đa 15 triệu, đủ nội thất, vào ở đầu tháng 1, thuê 12 tháng, có nuôi chó "
              "nhỏ, gần biển, yên tĩnh.")
EXAMPLE_EN = ("2-bedroom apartment in Son Tra, up to 15 million, fully furnished, move in early January, 12-month "
              "lease, I have a small dog, near the beach, quiet.")
ASK_MOVE_IN = {"vi": "muốn vào ở khi nào?", "en": "When would you like to move in?"}   # vi after [[You]]
MOVE_IN_BUTTONS = {"vi": ["Trong tháng này", "Tháng sau", "Sau nữa", "Chưa rõ"],
                   "en": ["This month", "Next month", "Later", "Not sure"]}
FURN_CARD = {"vi": {"full": "đủ nội thất", "basic": "nội thất cơ bản", "empty": "nhà trống"},
             "en": {"full": "fully furnished", "basic": "basic furniture", "empty": "unfurnished"}}
EDIT_LABELS = {
    "vi": {"lease": "Thời hạn thuê", "lease_opts": ["Dưới 6 tháng", "6–11 tháng", "Từ 12 tháng"],
           "furn": "Nội thất", "furn_opts": ["Đủ nội thất", "Cơ bản", "Không cần"],
           "wants": "Mong muốn thêm",
           "wants_sub": "Khi có căn hợp, môi giới sẽ được hỏi căn có đáp ứng không. Chạm để thêm hoặc bỏ."},
    "en": {"lease": "Lease length", "lease_opts": ["Under 6 months", "6–11 months", "12 months or more"],
           "furn": "Furnishing", "furn_opts": ["Fully furnished", "Basic", "Unfurnished is fine"],
           "wants": "Also important to you",
           "wants_sub": "When a home fits, its agent is asked whether it meets these. Tap to add or remove."},
}
POST_FURN = {"full": "đủ", "basic": "cơ bản", "empty": "không cần"}     # «Nội thất: {đủ/cơ bản/không cần}»
KITCHEN = {"vi": "Có bếp", "en": "Kitchen"}                              # A8, Khanh 03/12

LEASE_BUCKETS = (3, 6, 12)        # spec A5: chip values of "Dưới 6 tháng" / "6–11 tháng" / "Từ 12 tháng"
FURN_CODES = ("full", "basic", "empty")   # db/request_fields.py:13


def prod(name):
    import importlib
    return importlib.import_module(name)


def text(kind, lang, **slots):
    """renter_text.get, or None when the key does not exist yet (a missing key is a missing feature, not a crash)."""
    t = prod("renter.renter_text")
    try:
        return t.get(kind, lang, **slots)
    except KeyError:
        return None


def datas(entries):
    out = []
    for e in entries:
        for row in (getattr(e.get("markup"), "inline_keyboard", None) or []):
            out += [b.callback_data for b in row if getattr(b, "callback_data", None)]
    return out


def buttons(entries):
    out = []
    for e in entries:
        for row in (getattr(e.get("markup"), "inline_keyboard", None) or []):
            out += [(b.text, getattr(b, "callback_data", None)) for b in row]
    return out


def ai_on(env, monkeypatch, reply):
    """The AI reader with a fake HTTP layer; the budget/delivery side effects run inline (holdai renv pattern)."""
    from ai import ai_budget
    monkeypatch.setattr(ai_budget, "_now", lambda: env.clock.now.timestamp())
    monkeypatch.setattr(ai_budget, "_spawn", lambda fn, *a, **k: fn(*a, **k))
    monkeypatch.setattr(ai_budget, "_deliver", lambda *a, **k: True)
    return env.ai(reply)


def ai_reply(**over):
    """A model answer with the keys of spec A1 (old keys demand_ai.py:121 + new ones)."""
    r = {"max_price_vnd": 15_000_000, "bedrooms": [2], "districts": ["Sơn Trà"], "move_in": None,
         "min_price_vnd": None, "lease_months": None, "furnishing": None, "pets": None, "property_type": None,
         STORE_KEY: [], "off_topic": False}
    r.update(over)
    return r


def vn_today(env):
    return env.clock.now.astimezone(VN).date()


def first_of_month(day, plus):
    month = day.month - 1 + plus
    return dt.date(day.year + month // 12, month % 12 + 1, 1)


def make_request(env, fields, original_text="", lang="vi", tg=881900):
    """A saved renter request straight through db.renter.create_request (the bot's own save function)."""
    from db import renter
    now = env.clock.now.timestamp()
    return renter.create_request(tg, "Anna", fields, original_text, language=lang, now=now,
                                 expires_at=now + 7 * 86400)


def base_fields(**over):
    f = {"max_price": 15_000_000, "accepted_bedrooms": [2], "bedrooms": 2,
         "areas": [{"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}], "district": "Sơn Trà"}
    f.update(over)
    return f


def confirm_card(lang, fields, original_text=""):
    """The confirm step the bot sends (feat_renter._step_view, the same view on_text/on_callback send)."""
    feat = prod("renter.feat_renter")
    draft = {"language": lang, "token": "tok", "step": "confirm", "parsed_fields": fields,
             "original_text": original_text}
    return feat._step_view(draft)[0]


def dump(value):
    return json.dumps(value, ensure_ascii=False)


__all__ = ["env", "pytest"]
