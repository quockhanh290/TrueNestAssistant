"""Static guardrails for every registered scenario source file."""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENARIO_DIR = ROOT / "scripts" / "e2e" / "scenarios"
# Discover one-letter family modules so duplicate-body AST checks cannot be
# bypassed by placing a new family outside a hand-maintained target string.
TARGETS = tuple(sorted(SCENARIO_DIR.glob("[a-z].py")))
CODE_FN = re.compile(r"^[A-Z]\d+$")
CODE_STR = re.compile(r"^[A-Z]\d+\b")
ASSERT_CALLS = {"check", "gap", "finish", "assert_equal"}
# Checks-class methods (r.py): c.hard(ok, msg) / c.soft(ok, msg) / c.missing(ok, msg).
# .finish on the class is a result builder, not a check.
ASSERT_METHODS = {"hard", "soft", "missing"}


class _Strip(ast.NodeTransformer):
    """Remove scenario-code string constants and docstrings so bodies compare by logic."""

    def visit_Constant(self, node):
        if isinstance(node.value, str) and CODE_STR.match(node.value):
            return ast.copy_location(ast.Constant(value="CODE" + node.value[len(CODE_STR.match(node.value).group(0)):]), node)
        return node


def _body(fn):
    body = list(fn.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]
    return body


def _normal(fn):
    dumped = []
    for stmt in _body(fn):
        stmt = _Strip().visit(ast.parse(ast.unparse(stmt)).body[0])
        dumped.append(ast.dump(stmt))
    return "|".join(dumped)


def _helper_only(fn):
    body = _body(fn)
    if len(body) != 1:
        return None
    node = body[0]
    value = node.value if isinstance(node, (ast.Return, ast.Expr)) else None
    if isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
        return value.func.id
    return None


def _names(expr):
    return {n.id for n in ast.walk(expr) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(expr) if isinstance(n, ast.Attribute)}


def _is_status_only(expr):
    """A comparison whose only observed data is an HTTP status / code against constants."""
    for node in ast.walk(expr):
        if isinstance(node, ast.Compare):
            sides = [node.left, *node.comparators]
            observed = [s for s in sides if not isinstance(s, ast.Constant)]
            if observed and all(re.fullmatch(r"(status|code|http_status|resp_status)", ast.unparse(s)) for s in observed):
                return True
    return False


def _always_true(expr):
    if isinstance(expr, ast.Constant):
        return bool(expr.value)
    for node in ast.walk(expr):
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            left, op, right = node.left, node.ops[0], node.comparators[0]
            if isinstance(left, ast.Call) and isinstance(left.func, ast.Name) and left.func.id == "len" \
                    and isinstance(right, ast.Constant) and right.value == 0 and isinstance(op, ast.GtE):
                return True
            if isinstance(op, ast.IsNot) and isinstance(right, ast.Constant) and right.value is None \
                    and isinstance(left, (ast.Constant, ast.List, ast.Dict, ast.Tuple)):
                return True
    return False


def _assertions(fn):
    found = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Assert):
            found.append(node.test)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ASSERT_CALLS and node.args:
            found.append(node.args[0] if node.func.id in ("check", "gap") else node)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ASSERT_METHODS and node.args:
            found.append(node.args[0])
    return found


def lint(path: Path) -> list[str]:
    source = path.read_text(encoding="utf-8-sig")
    tree = ast.parse(source, filename=str(path))
    errors: list[str] = []
    codes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and CODE_FN.match(n.name)]
    # (a) identical bodies, or bodies that only call the same helper
    by_body, by_helper = {}, {}
    for fn in codes:
        by_body.setdefault(_normal(fn), []).append(fn.name)
        helper = _helper_only(fn)
        if helper:
            by_helper.setdefault(helper, []).append(fn.name)
    for names in by_body.values():
        if len(names) > 1:
            errors.append(f"{path.name}: identical bodies after normalisation: {', '.join(names)}")
    for helper, names in by_helper.items():
        if len(names) > 1:
            errors.append(f"{path.name}: codes only call the same helper {helper}(): {', '.join(names)}")
    for fn in codes:
        asserts = _assertions(fn)
        # (b) no assertion beyond an HTTP status comparison
        real = [a for a in asserts if not (isinstance(a, ast.expr) and _is_status_only(a))]
        if not real:
            errors.append(f"{path.name}:{fn.lineno}: {fn.name} has no assertion beyond an HTTP status comparison")
        # (c) always-true assertions
        for a in asserts:
            if isinstance(a, ast.expr) and _always_true(a):
                errors.append(f"{path.name}:{a.lineno}: {fn.name} always-true assertion {ast.unparse(a)[:60]}")
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            if any(isinstance(op, (ast.In, ast.NotIn)) and isinstance(right, (ast.Tuple, ast.Set))
                   for op, right in zip(node.ops, node.comparators)):
                errors.append(f"{path.name}:{node.lineno}: HTTP/status set or tuple comparison")
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            if any(isinstance(op, (ast.In, ast.NotIn)) for op in node.test.ops):
                errors.append(f"{path.name}:{node.lineno}: code branch shared by scenario codes")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "check":
            text = ast.get_source_segment(source, node) or ""
            if node.args and isinstance(node.args[0], ast.Compare) and any(isinstance(op, ast.IsNot) for op in node.args[0].ops):
                errors.append(f"{path.name}:{node.lineno}: is-not-None-only check")
            if node.args and not any(isinstance(n, ast.Name) for n in ast.walk(node.args[0])):
                errors.append(f"{path.name}:{node.lineno}: check observes no variable (constant-only)")
    for family, count in (("e", 10), ("s", 12), ("r", 10), ("v", 11)):
        if path.stem == family:
            for n in range(1, count + 1):
                if f'"{family.upper()}{n}"' not in source and f"'{family.upper()}{n}'" not in source:
                    errors.append(f"{path.name}: missing scenario {family.upper()}{n}")
    return errors


def main(argv=None) -> int:
    paths = tuple(Path(item) for item in (argv or sys.argv[1:])) or TARGETS
    errors = [error for path in paths if path.exists() for error in lint(path)]
    for error in errors:
        print(error)
    print(f"lint_checks: {'FAIL' if errors else 'PASS'} ({len(errors)} lỗi)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
