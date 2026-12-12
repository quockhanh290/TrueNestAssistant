"""LEGALFEE 12/12: the public Terms page (/legal/tos) drew section 5 (the fee articles) as the raw Python list
[{'n': 1, 'title': ...}]. It must draw numbered articles and clauses like the mini app (renderFee in
webapp/static/v3/pages-terms.js), with every word of the text unchanged."""
import html
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from db import broker_terms  # noqa: E402
from deal30_harness import fee_on, h, setting  # noqa: E402,F401
from webapp import legal_public  # noqa: E402


@pytest.mark.parametrize("lang", ["vi", "en"])
@pytest.mark.parametrize("on_rent", [False, True])
def test_fee_articles_are_numbered_text_not_a_python_list(h, lang, on_rent):
    fee_on(rate=0.25)
    if on_rent:
        setting("TRUENEST_FEE_ON_RENT", True)
    body, status = legal_public.render("tos", lang)
    assert status == 200
    assert "{'n'" not in body and "{&#x27;n&#x27;" not in body and "&#x27;clauses&#x27;" not in body
    arts = broker_terms.articles(lang=lang)
    assert arts
    pos = 0
    for a in arts:                                        # every article and clause, word for word, in order
        head = "<b>" + html.escape(f"{a['n']}. {a['title']}") + "</b>"
        pos = body.index(head, pos)
        for c in a["clauses"]:
            pos = body.index("<p>" + html.escape(f"{c['n']}. {c['text']}") + "</p>", pos)
    out = os.environ.get("LEGALFEE_DUMP_DIR")             # for the 390px before/after pictures only
    if out:
        pathlib.Path(out, f"tos-{lang}-{'rent' if on_rent else 'commission'}.html").write_text(body, encoding="utf-8")
