"""RENTERUI5 acceptance harness (Opus round 0, 09/11/2026). Spec: _spec_renterui5.md (worktree root).

ACCEPTANCE FILES (rule R21): written before any code. Codex must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only. If a test looks wrong, stop and report it.

Worlds, server and phone come from the RENTERUI2 harness (-> c2 -> cb3 / s9 / s5s12 / contactlog / viewdone): temporary
SQLite file, fake bots, one fixed clock (Tuesday 3/11/2026 08:00 Vietnam time), brokers Linh L, Tuan T, Mai M, Hung H,
renter RENTER_TG, real threaded HTTP server signed with the renter bot token, Phone = the real mini app at 390x844.
"""
import json
import pathlib
import re
import sqlite3
import sys
from contextlib import closing

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("renterui2", "c2", "viewdone", "s5s12", "s9", "cb3", "contactlog", "clientbot", "compare"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from rui2_harness import (BAR, MAIN, ME_STATE, MOCK_ONLY, ROOT, V2, HEX, FUNC, accent_backgrounds,  # noqa: E402,F401
                          back_visible, css, go, me_ok, get_me, page_bg, rect, text_of, token, changed_since_base,
                          serve_main, main_source)
from rui2_harness import app, phone, rw  # noqa: E402,F401  (fixtures)
from c2_harness import (CONTACT, L, M, NAMES, OTHER_TG, RENTER_TG, SLOTS, T, booked, bot_paths, contacts_ok,  # noqa: E402,F401
                        end_closed, history, lang_ok, pick_homes, post_times, prod, stage)
from s5s12_harness import end_expired, kept_ok, get_kept, answer_keep, client_row, run_all, keep_asks  # noqa: E402,F401
from viewdone_harness import answer, after, booked, HOUR, web_card, seen_ids, card_id  # noqa: E402,F401  (booked keeps s.rw)
from s9_harness import Tapper  # noqa: E402,F401
from viewdone_harness import BROKER_TOKEN  # noqa: E402,F401

PROFILE = "/api/renter/profile"
DELETE = "/api/renter/profile/delete"
GUTTER = 16
LANGS = ("en", "vi", "ru", "zh", "ko")
DELETED_NAME = "Khách đã xóa"
# Sentences the mock carried that are false against S5 / S12 / D1 (spec section 5).
FALSE_WORDS = ("cannot be taken back", "không thu hồi", "broker told", "môi giới đã biết", "tells the broker",
               "báo môi giới", "24 months", "24 tháng")
NEW_HUB_KEYS = ("privacy_head", "privacy_head_sub", "privacy_group_private", "privacy_profile", "privacy_profile_sub",
                "privacy_never", "privacy_never_sub", "profile_title", "profile_sub", "profile_active",
                "profile_ended", "profile_pets", "profile_cell_bedrooms", "profile_cell_budget", "profile_cell_areas",
                "profile_cell_move_in", "profile_cell_kept", "profile_cell_language", "profile_kept", "profile_group",
                "profile_requests", "profile_requests_sub", "profile_viewings", "profile_viewings_sub",
                "profile_contacts_sub", "profile_keep_until", "profile_keep_until_sub", "profile_delete_note",
                "profile_delete", "profile_delete_confirm", "profile_deleted", "profile_empty_title",
                "profile_empty_body")
NEW_SCHEDULE_KEYS = ("keep_until", "contacts_head_sub", "contacts_own_number", "contacts_held", "contacts_homes_n",
                     "contacts_liked", "contacts_names_note", "contacts_booked_link")
RENTER_TABLES_GONE = ("renter_shortlist", "renter_availability", "renter_offer_skips", "renter_page_seen")


# ---- API -----------------------------------------------------------------------------------------------------------

def get_profile(app, uid=RENTER_TG):
    return app.call("GET", PROFILE, uid=uid)


def profile_ok(app, uid=RENTER_TG):
    status, body = get_profile(app, uid)
    assert status == 200, (status, str(body)[:300])
    return body


def delete_profile(app, uid=RENTER_TG):
    return app.call("POST", DELETE, uid=uid, body={})


def contact_logs(rw, uid=RENTER_TG):
    hub = prod("renter.renter_hub")
    assert hasattr(hub, "contact_logs"), "D3: renter_hub.contact_logs(tg_id, now) is the one list bot and web read"
    rw.bind()
    return hub.contact_logs(uid, rw.clock.t)


def contacts_paths(paths):
    return sorted(p for p in paths if p.startswith("/contacts/"))


def q(rw, sql, *args):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def put_web_photo(rw, listing_id, url="/media/rui5-test.jpg"):
    """Give a home one stored web photo (legacy photo_urls column), the kind C8 allows on contacts and kept rows."""
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE tg_listings SET photo_urls=?, photos='[]' WHERE id=?", (json.dumps([url]), listing_id))
        conn.commit()
    return url


def age_request(rw, rid, days):
    """Move a request's end back in time (closed/expired requests older than the 30-day hub window)."""
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET ended_at=ended_at-?, created_at=created_at-? WHERE id=?",
                     (days * 86400, days * 86400, rid))
        conn.commit()


def schedule_texts(app, lang="vi"):
    status, body = app.call("GET", "/api/renter/schedule-texts/" + lang)
    assert status == 200, (status, body)
    return body["texts"]


# ---- phone ---------------------------------------------------------------------------------------------------------

def framed(p, selector, index=0):
    """B frame (lane 2 P1): a rounded card inset 16 px on a page colour of its own."""
    box = rect(p, selector, index)
    assert abs(box["left"] - GUTTER) <= 1 and abs(box["right"] - (390 - GUTTER)) <= 1, (selector, box)
    radius = p.page.locator(selector).nth(index).evaluate("el => parseFloat(getComputedStyle(el).borderTopLeftRadius)")
    assert radius >= 14, (selector, "B cards are rounded")
    card = css(p, selector, "background-color", index)
    assert card not in ("", "rgba(0, 0, 0, 0)"), (selector, "the card has its own surface")


def bar_count(p):
    return len(p.visible(BAR))


def confirm_answer(p, answer):
    """Replace the fake Telegram showConfirm before the app scripts run: record the question, answer `answer`."""
    p.page.add_init_script(
        "window.__confirms = []; window.__confirmAnswer = %s;"
        "(() => { const w = window.Telegram && window.Telegram.WebApp; if (w) w.showConfirm = function (m, cb) {"
        " window.__confirms.push(m); cb(window.__confirmAnswer); }; })();" % json.dumps(bool(answer)))


def watch_posts(p):
    sent = []
    p.page.on("request", lambda req: sent.append(req.url) if req.method == "POST" else None)
    return sent


def no_false_words(text):
    low = text.lower()
    return [w for w in FALSE_WORDS if w.lower() in low]


def digits_run(text):
    return re.findall(r"\d[\d .\-]{7,}\d", text)
