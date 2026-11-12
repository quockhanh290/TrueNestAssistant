"""RUIFIX17 item S3 acceptance (Opus round 0, 12/11/2026). Rule R21: Sonnet/Codex must not edit this file.

Spec _spec_ruifix17.md section 2. Today the Russian count rule (1 / 2-4 / 5+, with 11-14 as 5+) is written three
times: db/send_message.py:271 _ru_variant, db/send_message.py:279 _ru_object_clause, post_template.py:139
_ru_count_form. After the lane: one rule, ru_plural.ru_form(n, forms) in the new pure module ru_plural.py, and the
three helpers call it through the module attribute (ru_plural.ru_form), keeping their names and outputs.
"""
import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
NUMS = (1, 2, 5, 11, 21, 22, 12, 14, 0, 111, 101, 104)
# 0 = one, 1 = few, 2 = many (standard Russian plural; db/send_message.py:271-285, post_template.py:139-148)
WANT = {1: 0, 2: 1, 5: 2, 11: 2, 21: 0, 22: 1, 12: 2, 14: 2, 0: 2, 111: 2, 101: 0, 104: 1}
VARIANT = ("вариант", "варианта", "вариантов")                               # db/send_message.py:273-276
OBJECT = ("объект, который", "объекта, которые", "объектов, которые")       # db/send_message.py:282-285
BATH = ("ванная", "ванные", "ванных")                                        # post_template.py bathroom_forms
BED_TWO = ("спальней", "спальнями")                                          # post_template.py bedroom_forms


def _sm():
    from db import send_message
    return send_message


def _pt():
    import post_template
    return post_template


def _rp():
    """The shared rule module; missing today -> an AssertionError, not an import error (G1)."""
    try:
        import ru_plural
    except ImportError:
        raise AssertionError("ru_plural.py missing (RUIFIX17 S3)")
    return ru_plural


# ------------------------------------------------------------------ guards: GREEN today, must stay green
@pytest.mark.parametrize("n", NUMS)
def test_guard_three_helpers_give_the_same_form_for_each_count(n):
    sm, pt = _sm(), _pt()
    assert sm._ru_variant(n) == VARIANT[WANT[n]]
    assert sm._ru_object_clause(n) == OBJECT[WANT[n]]
    assert pt._ru_count_form(n, BATH) == BATH[WANT[n]]


@pytest.mark.parametrize("n", NUMS)
def test_guard_two_form_table_keeps_its_rule(n):
    """post_template.py:142-143: with two forms, 'one' only for n%10==1 and n%100!=11, else the second form."""
    assert _pt()._ru_count_form(n, BED_TWO) == BED_TWO[0 if WANT[n] == 0 else 1]


def test_guard_bot_module_still_exports_ru_variant():
    """feat_sendclient.py:34 and :436 import _ru_variant from db.send_message (R25: name stays)."""
    import feat_sendclient
    assert feat_sendclient._ru_variant(5) == "вариантов"


@pytest.mark.parametrize("n,word", [(1, "1 вариант "), (2, "2 варианта "), (5, "5 вариантов ")])
def test_guard_filled_russian_template_uses_the_right_form(n, word):
    """db/send_message.py:92-94: the greet template replaces 'варианта' by the counted form."""
    listings = [{"id": i + 1, "parsed": {}} for i in range(n)]
    text = _sm().fill_template("greet", "ru", {"name": "Lan"}, listings, "вы", {})
    assert word in text, text.splitlines()[0]


# ------------------------------------------------------------------ RED today
@pytest.mark.xfail(strict=True, reason="RUIFIX17 S3: shared ru_plural.ru_form does not exist yet")
@pytest.mark.parametrize("n", NUMS)
def test_one_shared_rule_matches_every_count(n):
    ru_plural = _rp()
    assert ru_plural.ru_form(n, VARIANT) == VARIANT[WANT[n]]
    assert ru_plural.ru_form(n, BED_TWO) == BED_TWO[0 if WANT[n] == 0 else 1]


@pytest.mark.xfail(strict=True, reason="RUIFIX17 S3: the three helpers do not go through one rule yet")
def test_all_three_helpers_follow_the_one_rule(monkeypatch):
    """Break the one rule (always the first form): every helper must follow it. Today none does."""
    ru_plural = _rp()
    sm, pt = _sm(), _pt()
    monkeypatch.setattr(ru_plural, "ru_form", lambda n, forms: forms[0])
    got = (sm._ru_variant(5), sm._ru_object_clause(5), pt._ru_count_form(5, BATH))
    assert got == (VARIANT[0], OBJECT[0], BATH[0]), got


def _mod_ops(path):
    """Count `x % 10` / `x % 100` expressions in a module."""
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    return sum(1 for node in ast.walk(tree)
               if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod)
               and isinstance(node.right, ast.Constant) and node.right.value in (10, 100))


@pytest.mark.xfail(strict=True, reason="RUIFIX17 S3: the rule is still written in three places")
def test_structure_only_one_definition_of_the_rule():
    """Brief 12/11: one definition. The two caller files hold no %10 / %100 any more; ru_plural.py holds it."""
    counts = {f: _mod_ops(f) for f in ("db/send_message.py", "post_template.py")}
    assert counts == {"db/send_message.py": 0, "post_template.py": 0}, counts
    assert (ROOT / "ru_plural.py").exists(), "ru_plural.py missing"
    src = ast.parse((ROOT / "ru_plural.py").read_text(encoding="utf-8"))
    imports = [n for n in ast.walk(src) if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert imports == [], "ru_plural.py is pure (R24): no imports"

