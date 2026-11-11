"""GEOLITE mutation plugin (in-process only; nothing on disk of the repo changes).
Use (from the repo root):
  GL_MUT=<name> PYTHONPATH=.coord/geolite python -m pytest <tests> -p mut_plugin -p no:cacheprovider -p no:randomly
JS mutations run on a temp copy of webapp/static/v2 (gd_harness.V2 is repointed to it)."""
import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

MUT = os.environ.get("GL_MUT", "")
ROOT = Path(__file__).resolve().parents[2]


class Proxy:
    def __init__(self, real, **over):
        self._real, self._over = real, over

    def __getattr__(self, name):
        return self._over[name] if name in self._over else getattr(self._real, name)


ORIG_V2 = []


def _js_copy(edit):
    import gd_harness
    if not ORIG_V2:
        ORIG_V2.append(gd_harness.V2)
    tmp = Path(tempfile.mkdtemp(prefix="glmut_")) / "v2"
    shutil.copytree(ORIG_V2[0], tmp)
    edit(tmp)
    gd_harness.V2 = tmp


def _sub(path, old, new):
    with open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    nl = "\r\n" if "\r\n" in text else "\n"
    old, new = old.replace("\n", nl), new.replace("\n", nl)
    assert old in text, (path, old)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text.replace(old, new, 1))


@pytest.fixture(autouse=True)
def _mutation(monkeypatch, tmp_path):
    if not MUT:
        yield
        return
    sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "groupd"))
    sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "geolite"))
    m = monkeypatch
    if MUT.startswith("M1."):
        import listing_ai
        real = listing_ai._name_is_numbered_street
        if MUT in ("M1.1", "M1.2"):
            def wrapped(name, folded):
                loc = sys._getframe(1).f_locals
                if MUT == "M1.1":   # guard removed from both paths (prefix match restored)
                    return False
                if MUT == "M1.2" and folded is loc.get("folded_text"):   # scan guard only
                    return False
                return real(name, folded)
            m.setattr(listing_ai, "_name_is_numbered_street", wrapped)
        else:  # M1.3: every "hoa son" unit match dropped
            orig = listing_ai._legacy_unit_district
            m.setattr(listing_ai, "_legacy_unit_district",
                      lambda v, t: None if "hoa son" in listing_ai._fold("%s %s" % (v, t)) else orig(v, t))
    elif MUT.startswith("M2."):
        import locations
        import db.listing_rules as lr
        real = lr.district_options
        seven = list(locations.OLD_DISTRICTS)
        if MUT == "M2.1":
            m.setattr(lr, "district_options", lambda f: [] if (f or {}).get("district") else list(seven))
        elif MUT == "M2.2":
            m.setattr(lr, "district_options", lambda f: sorted(real(f), key=seven.index))
        elif MUT == "M2.3":
            sys.path.insert(0, str(ROOT / "webapp"))
            import api as wapi                      # webapp/server.py imports these two top-level names
            import api_clients_deals as wacd
            m.setattr(wapi, "listing_rules", Proxy(lr, district_options=lambda f: []))
            m.setattr(wacd, "listing_rules", Proxy(lr, district_options=lambda f: []))
        elif MUT == "M2.4":
            import feat_intake
            m.setattr(feat_intake, "listing_rules", Proxy(lr, district_from_code=lambda v: None))
        elif MUT == "M2.5":
            import feat_intake
            orig = feat_intake._missing_keyboard_for_fields
            m.setattr(feat_intake, "_missing_keyboard_for_fields",
                      lambda lid, fields, with_districts=True: orig(lid, fields, True))
        elif MUT == "M2.6":
            import db
            import feat_listings
            real_cb = feat_listings.edit_value_cb

            async def loose(update, ctx):
                q = update.callback_query
                c = feat_listings.parse_edit_cb(q.data, "editval")
                if c["field"] == "district":
                    await q.answer()
                    parsed = dict(db.get_listing(c["lid"])["parsed"])
                    parsed["district"] = lr.district_from_code(c["val"])
                    db.update_listing(c["lid"], parsed=parsed)
                    return None
                return await real_cb(update, ctx)
            m.setattr(feat_listings, "edit_value_cb", loose)
        elif MUT == "M2.7":   # chips not rendered
            _js_copy(lambda d: _sub(d / "pages-forms.js", "if (original && !original.district) bindDistrictChips(",
                                    "if (false) bindDistrictChips("))
        elif MUT == "M2.8":
            m.setattr(lr, "district_options", lambda f: real(f) if (f or {}).get("street") else [])
        elif MUT == "M2.9a":   # no threshold
            m.setattr(lr, "DISTRICT_OPTIONS_MIN_LISTINGS", 0)
        elif MUT == "M2.9b":   # threshold 4
            m.setattr(lr, "DISTRICT_OPTIONS_MIN_LISTINGS", 4)
    elif MUT.startswith("M3."):
        from db import core
        labels = core.NOTIFY_PREF_LABELS
        if MUT in ("M3.1", "M3.3"):
            m.setitem(labels, "notify_match", "Lead phù hợp")
        if MUT == "M3.1":
            m.setitem(labels, "notify_trial", "Lượt dùng thử")
        if MUT == "M3.2":   # JS override with different text
            _js_copy(lambda d: _sub(d / "pages-more.js", "name = UI.stripLeadingEmoji(p.label || p.key)",
                                    "name = (p.key === 'notify_trial' ? 'Lượt dùng thử' : UI.stripLeadingEmoji(p.label || p.key))"))
    elif MUT.startswith("M4."):
        if MUT == "M4.1":
            _js_copy(lambda d: _sub(d / "pages-hub.js", "App.replace('/');", "App.go('/');"))
        elif MUT == "M4.2":
            _js_copy(lambda d: _sub(d / "pages-hub.js", "if (d && d.registered === false) return",
                                    "App.replace('/'); if (d && d.registered === false) return"))
        elif MUT == "M4.3":
            _js_copy(lambda d: _sub(d / "pages-hub.js", "      App.replace('/');\n      return '';",
                                    "      return UI.errorState({ status: 404 }, 'màn chào');"))
    elif MUT.startswith("M5."):
        from db import core
        real = core._migrate_refresh_log
        hide, skip = MUT == "M5.1", MUT == "M5.2"

        class Conn:
            def __init__(self, c):
                self.c = c

            def execute(self, sql, *a):
                if skip and "ADD COLUMN velocity_flag" in sql:
                    return None
                if hide and "table_info(listing_refresh_log)" in sql:
                    return []
                if hide and "ADD COLUMN velocity_flag" in sql:
                    try:
                        return self.c.execute(sql, *a)
                    except Exception:
                        return None
                return self.c.execute(sql, *a)

            def __getattr__(self, n):
                return getattr(self.c, n)
        m.setattr(core, "_migrate_refresh_log", lambda conn: real(Conn(conn)))
    elif MUT.startswith("M6."):
        import subprocess
        import cities
        import locations
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_street_district as bsd
        out = tmp_path / "data"
        out.mkdir()
        names = ("street_district_counts", "street_district_learned", "street_ward_learned")
        if MUT == "M6.1":
            m.setattr(bsd, "_fold_d", lambda v: str(v or "").replace("đ", "").replace("Đ", ""))
        elif MUT == "M6.3":   # rows whose address is missing/unusable are dropped
            m.setattr(bsd, "_fold_d", lambda v: "")
        m.setattr(bsd, "OUTPUT", str(out / "street_district_learned.json"))
        m.setattr(bsd, "WARD_OUTPUT", str(out / "street_ward_learned.json"))
        m.setattr(bsd, "COUNTS_OUTPUT", str(out / "street_district_counts.json"))
        bsd.build()
        if MUT == "M6.2":   # counts rebuilt only: siblings back to the main versions
            for name in names[1:]:
                (out / (name + ".json")).write_bytes(subprocess.check_output(
                    ["git", "show", "ca4141a:data/%s.json" % name], cwd=str(ROOT)))
        import test_gl6_street_counts_d as t6
        m.setattr(t6, "DATA", out)
        m.setattr(locations, "_STREET_EVIDENCE", {})
        real_path = cities.catalog_path
        m.setattr(cities, "catalog_path", lambda name, city=cities.DEFAULT_CITY: (
            str(out / (name + ".json")) if (out / (name + ".json")).exists() else real_path(name, city)))
    yield
