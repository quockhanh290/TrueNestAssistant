"""ERR1-CLEAN acceptance: dead error code is gone (item 2 of the ERR1 round 4
gate list).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

Sources (rule R8):
  forms.js:78-85 the REASON table and forms.js:86 reasonText(r): no caller in
  webapp/static/v2 on main f01dfb2 (searched every v2 file: the only uses are
  the definition and the export at forms.js:615); the only test that reaches
  it is tests/test_err1_round4.py:61, which this lane replaces.
"""
import pytest

import e1c_harness as H


def test_forms_module_no_longer_exports_reason_text():
    out = H.run_node(H.FORMS_EXPORT_DRIVER, H.V2)
    assert not out.get("error"), out.get("error")
    exports = out.get("exports") or []
    # guard: the module really loaded and kept its live exports (forms.js:615)
    for live in ("clientMatchPrompt", "create", "open", "moneyParse", "doneCard"):
        assert live in exports, (live, exports)
    assert "reasonText" not in exports, exports                       # forms.js:615
