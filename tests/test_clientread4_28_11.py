"""CLIENTREAD3 D (Khanh 28/11): the renter request page shows refused buildings by name and read-only
(not as their ward, not dropped), saving the page keeps them; the web client form takes the needs text a
bot message can carry (the Vallisa paste); a client note keeps its line breaks on the v3 detail."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "reqedit"))
from reqedit_harness import RENTER_TG, app, bot_fields, rw  # noqa: E402,F401

from broker_clients.client_request import parse_client_request  # noqa: E402
from db import client_rules  # noqa: E402
from renter import renter_rules  # noqa: E402

PATH = "/api/renter/request/"
SAMPLE = (Path(__file__).parent / "fixtures" / "clientread_vallisa.txt").read_text(encoding="utf-8")
TEXT = "Cần thuê căn 2PN Hải Châu, ngân sách 15tr. Không quan tâm đến: Sam Towers, Hiyori."
BUILDINGS = "Hiyori Garden Tower, Sam Towers"


def _excluded():
    out = parse_client_request(TEXT)["excluded_areas"]
    assert [x.get("level") for x in out] == ["building", "building"], out
    assert out[0]["ward"] == "An Hải" and out[1]["ward"] is None, "fixture: Hiyori has a ward, Sam Towers none"
    return out


def _rid(rw, lang="vi", extra=None):
    excluded = _excluded() + list(extra or [])
    return rw.request(fields={"excluded_areas": excluded}, lang=lang, bridge=False)


def _get(app, rid):
    status, body = app.call("GET", PATH + rid, uid=RENTER_TG)
    assert status == 200, body
    return body


def test_page_shows_buildings_by_name_read_only_not_as_ward(app, rw):
    body = _get(app, _rid(rw))
    assert body["texts"]["edit_excluded_buildings"] == "Không nhận tòa: " + BUILDINGS
    assert body["request"]["excluded_buildings"] == ["Hiyori Garden Tower", "Sam Towers"]
    assert "An Hải" not in body["request"]["fields"]["excluded_areas"]
    chips = [c["text"] for c in body["summary"]["chips"] if c["kind"] == "excluded"] \
        if isinstance(body["summary"], dict) else [c["text"] for c in body["summary"] if c["kind"] == "excluded"]
    assert not any("An Hải" in c for c in chips), chips
    assert any("Sam Towers" in c and "Hiyori Garden Tower" in c for c in chips), chips


@pytest.mark.parametrize("lang,line", [("en", "Not these buildings: "), ("ru", "Кроме зданий: "),
                                       ("zh", "不要这些楼盘："), ("ko", "제외할 건물: ")])
def test_page_line_in_every_renter_language(app, rw, lang, line):
    body = _get(app, _rid(rw, lang=lang))
    assert body["texts"]["edit_excluded_buildings"] == line + BUILDINGS


def test_edit_view_and_fingerprint_unchanged():
    """The rule functions the lead queue compares stay as they were: edit_view still lists the ward."""
    row = {"parsed_fields": dict(bot_fields(), excluded_areas=_excluded())}
    assert renter_rules.edit_view(row)["excluded_areas"] == ["An Hải"]
    assert renter_rules.edit_fingerprint(row) == renter_rules.edit_fingerprint(
        {"parsed_fields": dict(bot_fields(), excluded_areas=_excluded())})


def test_saving_untouched_page_changes_nothing_and_keeps_buildings(app, rw):
    rid = _rid(rw)
    form = dict(_get(app, rid)["request"]["fields"])
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": form})
    assert status == 200, body
    assert body["changed"] == []
    assert rw.rr(rid)["parsed_fields"]["excluded_areas"] == _excluded()


def test_adding_an_area_keeps_buildings_and_never_refuses_their_ward(app, rw):
    rid = _rid(rw)
    form = dict(_get(app, rid)["request"]["fields"])
    form["excluded_areas"] = list(form["excluded_areas"]) + ["Sơn Trà"]
    status, body = app.call("PUT", PATH + rid, uid=RENTER_TG, body={"changes": form})
    assert status == 200, body
    assert body["changed"] == ["excluded_areas"]
    saved = rw.rr(rid)["parsed_fields"]["excluded_areas"]
    plain = [x for x in saved if x.get("level") != "building"]
    assert [x.get("ward") or x.get("district") for x in plain] == ["Sơn Trà"]
    assert [x["name"] for x in saved if x.get("level") == "building"] == ["Hiyori Garden Tower", "Sam Towers"]
    assert "An Hải" not in body["request"]["fields"]["excluded_areas"]


def test_needs_text_takes_the_vallisa_paste_and_a_full_bot_message():
    assert len(SAMPLE) > 2000, "fixture: longer than the old web limit"
    assert client_rules.validate_client_fields({"name": "Vallisa", "requirements_raw": SAMPLE}, creating=True) == []
    assert client_rules.validate_client_fields({"requirements_raw": "x" * 4096}, creating=False) == []
    errors = client_rules.validate_client_fields({"requirements_raw": "x" * 4097}, creating=False)
    assert [(e.field, e.reason) for e in errors] == [("requirements_raw", "out_of_range")]
    assert "4.096" in client_rules._client_error_text_base("requirements_raw", "out_of_range")


def test_web_create_saves_the_vallisa_paste(tmp_path, monkeypatch):
    from core import config
    import db
    from webapp import api_clients_deals as api
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "cr4.db"))
    db.init_db()
    db.get_or_create_broker(7283, "cr4", "Clientread4")
    out, status = api.create_client_api(7283, {"name": "Vallisa", "requirements_raw": SAMPLE})
    assert status in (200, 201), out


def test_form_inputs_allow_the_same_length():
    client = (ROOT / "webapp/static/v3/pages-forms-client.js").read_text(encoding="utf-8")
    forms = (ROOT / "webapp/static/v2/forms.js").read_text(encoding="utf-8")
    assert "name: 'requirements_raw', label: 'Yêu cầu khác', type: 'textarea', optional: true, rows: 3, maxlength: 4096" in client
    assert 'data-paste-text maxlength="4096"' in client
    # the shared form renderer writes maxlength on a textarea (it used to drop it)
    assert "'\" placeholder=\"' + esc(f.placeholder || '') + '\"' + (f.maxlength ? ' maxlength=\"' + f.maxlength + '\"' : '') + '>' + esc(v) + '</textarea>'" in forms


def test_v3_note_keeps_line_breaks_without_raw_html():
    css = (ROOT / "webapp/static/v3/v3.css").read_text(encoding="utf-8")
    page = (ROOT / "webapp/static/v3/pages-clients.js").read_text(encoding="utf-8")
    assert ".v3-cnote__n{color:var(--b-ink-2);white-space:pre-line}" in css
    assert "'<p class=\"v3-cnote__n\">' + esc(c.notes) + '</p>'" in page
