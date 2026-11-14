"""Mechanical separation checker for SEP0 lane diffs."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path.cwd()


def _load_topic_dirs():
    import importlib.util
    path = Path(__file__).resolve().parents[2] / "_layout.py"
    spec = importlib.util.spec_from_file_location("_layout_sep", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return tuple(mod.TOPIC_DIRS)


TOPIC_DIRS = _load_topic_dirs()


def is_feature(module: str) -> bool:
    return any(part.startswith("feat_") for part in module.split("."))

INVENTORY = ROOT / "scripts" / "dev" / "sep_inventory.json"
STATUS_WORDS = "deleted draft active submitted uncertain cancelled rented pending_info"


def run_git(*args: str) -> str:
    return subprocess.check_output(
        ["git", *args], cwd=ROOT, text=True, encoding="utf-8", errors="replace"
    )


def normalize(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip())


def is_frontend(path: str) -> bool:
    return path.startswith("webapp/static/v2/") and path.endswith(".js") and not any(
        part in path.split("/") for part in ("vendor", "fonts")
    )


def is_ui(path: str) -> bool:
    name = Path(path).name
    return name == "bot.py" or name.startswith("feat_") or name in {
        "utils.py", "keyboard_policy.py"
    }


def is_web(path: str) -> bool:
    return path.startswith("webapp/") and path.endswith(".py")


def is_core(path: str, text: str = "") -> bool:
    if is_ui(path) or is_web(path) or is_frontend(path):
        return False
    if path.startswith("db/") and path.endswith(".py"):
        return True
    if path.endswith(".py") and ("/" not in path or path.split("/")[0] in TOPIC_DIRS):
        return True
    return False


def marker(line: str, name: str) -> bool:
    return bool(re.search(rf"(?:#|//)\s*{re.escape(name)}\s*$", line.strip()))


def imported_modules(line: str) -> set[str]:
    """Return modules imported by one real Python import statement."""
    try:
        tree = ast.parse(line.lstrip())
    except SyntaxError:
        return set()
    modules: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
            modules.update(f"{node.module}.{a.name}" for a in node.names if a.name != "*")
    return modules


def imports_layer(line: str, layer: str) -> bool:
    modules = imported_modules(line)
    if layer == "core":
        return any(
            module == "telegram"
            or module.startswith("telegram.")
            or module == "webapp"
            or module.startswith("webapp.")
            or is_feature(module)
            or module == "bot"
            or module.startswith("bot.")
            for module in modules
        )
    return any(
        module == "bot"
        or module.startswith("bot.")
        or is_feature(module)
        for module in modules
    )


def check_line(
    path: str,
    line: str,
    file_text: str | None = None,
    import_modules: set[str] | None = None,
) -> list[tuple[str, str]]:
    findings: list[tuple[str, str]] = []
    core_import = imports_layer(line, "core") if import_modules is None else any(
        module == "telegram"
        or module.startswith("telegram.")
        or module == "webapp"
        or module.startswith("webapp.")
        or is_feature(module)
        or module == "bot"
        or module.startswith("bot.")
        for module in import_modules
    )
    web_import = imports_layer(line, "web") if import_modules is None else any(
        module == "bot" or module.startswith("bot.") or is_feature(module)
        for module in import_modules
    )
    if is_core(path) and core_import:
        findings.append(("S1", "move the dependency behind a plain core/domain function"))
    if is_web(path) and web_import:
        findings.append(("S6", "keep web handlers independent of bot and feature modules"))
    if is_ui(path) or is_web(path):
        if re.search(r"\.execute\s*\(|\.executemany\s*\(|\.executescript\s*\(|\bsqlite3\.connect\s*\(", line):
            findings.append(("S2", "move database writes/connections into the core layer"))
        if re.search(r"\btime\.time\s*\(\)|\bdatetime\.now\b|\bdatetime\.utcnow\b|\bdate\.today\s*\(\)|\bvntime\.now\b", line) and not marker(line, "ui-timer"):
            findings.append(("S3", "read the shared clock in the core layer or mark a message timeout/debounce"))
        if is_ui(path) and path != "tgkit/keyboard_policy.py" and re.search(r"(?:len\s*\([^)]*\)|\bcount\b)\s*(?:==|!=|<=|>=|<|>)\s*\d+|\d+\s*(?:==|!=|<=|>=|<|>)\s*(?:len\s*\([^)]*\)|\bcount\b)", line):
            findings.append(("S5", "use keyboard_policy.py for button-limit policy"))
    if is_frontend(path) and not marker(line, "display-only"):
        if re.search(r"\bDate\.now\s*\(|\bnew\s+Date\s*\(\s*\)", line):
            findings.append(("S4", "use server-provided business time or mark the calculation display-only"))
        status = rf"(?:{STATUS_WORDS.replace(' ', '|')})"
        if re.search(rf"(?:\bstatus\b|\.status\b).*?(?:===|!==|==|!=).*?[\"']{status}[\"']|[\"']{status}[\"'].*?(?:===|!==|==|!=).*?(?:\bstatus\b|\.status\b)", line):
            findings.append(("S4", "use the server's status decision or mark the comparison display-only"))
        if re.search(r"(?:\*\s*1e6|1e6\s*\*)", line, re.I):
            findings.append(("S4", "move business scaling to the server or mark it display-only"))
        if re.search(r"\.slice\s*\(\s*(?:0\s*,\s*)?\d+\s*\)", line):
            findings.append(("S4", "let the server choose the list size or mark the slice display-only"))
    return findings


def import_ranges(text: str) -> list[tuple[int, int, set[str]]] | None:
    """Parse a file once and return import statements with their full line spans."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    ranges: list[tuple[int, int, set[str]]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        modules = (
            {alias.name for alias in node.names}
            if isinstance(node, ast.Import)
            else (
                ({node.module} | {f"{node.module}.{a.name}" for a in node.names if a.name != "*"})
                if node.module else set()
            )
        )
        ranges.append((node.lineno, getattr(node, "end_lineno", node.lineno), modules))
    return ranges


def import_code_lines(text: str) -> set[int]:
    """Return lines containing code, excluding comments and standalone strings."""
    import io
    import tokenize

    lines: set[int] = set()
    try:
        tokens = tokenize.generate_tokens(io.StringIO(text).readline)
        for token in tokens:
            if token.type not in {
                tokenize.ENCODING,
                tokenize.COMMENT,
                tokenize.NL,
                tokenize.NEWLINE,
                tokenize.INDENT,
                tokenize.DEDENT,
                tokenize.STRING,
            }:
                lines.add(token.start[0])
    except (IndentationError, tokenize.TokenError):
        return set()
    return lines


def source_files(base: str) -> list[str]:
    names = run_git("ls-tree", "-r", "--name-only", base).splitlines()
    names += [p for p in run_git("status", "--porcelain", "--untracked-files=all").splitlines() if p.startswith("?? ") for p in [p[3:]]]
    return sorted({p for p in names if p.endswith(('.py', '.js'))})


def base_text(base: str, path: str) -> str:
    try:
        return run_git("show", f"{base}:{path}")
    except subprocess.CalledProcessError:
        return ""


def build_inventory(base: str) -> dict:
    inventory: dict[str, dict[str, list[str]]] = {}
    for path in sorted(set(run_git("ls-tree", "-r", "--name-only", base).splitlines())):
        if not path.endswith(('.py', '.js')):
            continue
        entries: dict[str, list[str]] = {}
        text = base_text(base, path)
        for line in text.splitlines():
            checks = [check for check, _ in check_line(path, line, text)]
            if checks:
                key = normalize(line)
                if key in entries:
                    entries[key]["count"] += 1
                else:
                    entries[key] = {"checks": sorted(set(checks)), "count": 1}
        if entries:
            inventory[path] = entries
    inventory["base"] = base
    INVENTORY.parent.mkdir(parents=True, exist_ok=True)
    INVENTORY.write_text(json.dumps(inventory, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return inventory


def added_lines(base: str) -> list[tuple[str, int, str]]:
    result: list[tuple[str, int, str]] = []
    diff = run_git("diff", "--no-ext-diff", "--unified=0", base, "--")
    path = None
    new_line = 0
    for raw in diff.splitlines():
        if raw.startswith("+++ b/"):
            path = raw[6:]
        elif raw.startswith("@@"):
            match = re.search(r"\+(\d+)(?:,(\d+))?", raw)
            if match:
                new_line = int(match.group(1))
        elif raw.startswith("+") and not raw.startswith("+++") and path:
            result.append((path, new_line, raw[1:]))
            new_line += 1
        elif not raw.startswith("-") and path and raw:
            new_line += 1
    tracked = set(run_git("ls-files").splitlines())
    for status in run_git("status", "--porcelain", "--untracked-files=all").splitlines():
        if not status.startswith("?? "):
            continue
        path = status[3:]
        if path in tracked or not path.endswith(('.py', '.js')):
            continue
        result.extend(
            (path, number, line)
            for number, line in enumerate(
                Path(ROOT / path).read_text(encoding="utf-8", errors="replace").splitlines(), 1
            )
        )
    return result


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--all", action="store_true", dest="scan_all")
    args = parser.parse_args()
    if args.scan_all:
        inventory = build_inventory(args.base)
        counts: dict[str, int] = {}
        for path, entries in inventory.items():
            if path == "base":
                continue
            for entry in entries.values():
                checks = entry.get("checks", entry) if isinstance(entry, dict) else entry
                for check in checks:
                    counts[check] = counts.get(check, 0) + 1
        print(json.dumps({"files": len(inventory), "findings": counts}, sort_keys=True))
        return 0
    if not INVENTORY.exists():
        build_inventory(args.base)
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    inventory_base = inventory.get("base")
    if inventory_base and args.base != inventory_base:
        older_inventory = subprocess.run(
            ["git", "merge-base", "--is-ancestor", args.base, inventory_base], cwd=ROOT
        )
        if older_inventory.returncode == 0:
            print(f"WARN inventory base {inventory_base} is newer than requested base {args.base}; old findings may be frozen")
        ancestor = subprocess.run(
            ["git", "merge-base", "--is-ancestor", inventory_base, "HEAD"], cwd=ROOT
        )
        if ancestor.returncode != 0:
            print(f"WARN inventory base {inventory_base} is not an ancestor of HEAD")
    failures = 0
    file_texts: dict[str, str] = {}
    file_counts: dict[str, dict[str, int]] = {}
    changes = added_lines(args.base)
    import_lines: dict[str, dict[int, set[str]] | None] = {}
    for path, _, _ in changes:
        if path not in file_texts:
            current_path = ROOT / path
            file_texts[path] = (
                current_path.read_text(encoding="utf-8", errors="replace")
                if current_path.exists()
                else ""
            )
            counts: dict[str, int] = {}
            for candidate in file_texts[path].splitlines():
                key = normalize(candidate)
                counts[key] = counts.get(key, 0) + 1
            file_counts[path] = counts
            ranges = import_ranges(file_texts[path])
            code_lines = import_code_lines(file_texts[path])
            import_lines[path] = None if ranges is None else {
                number: modules
                for start, end, modules in ranges
                for number in range(start, end + 1)
                if number in code_lines
            }
    for path, number, line in changes:
        normalized = normalize(line)
        entry = inventory.get(path, {}).get(normalized, {})
        if isinstance(entry, list):
            ignored = set(entry)
            known_count = 1
        else:
            ignored = set(entry.get("checks", []))
            known_count = int(entry.get("count", 0))
        current_count = file_counts[path].get(normalized, 0)
        parsed_imports = import_lines.get(path)
        modules = None if parsed_imports is None else parsed_imports.get(number, set())
        for check, hint in check_line(
            path,
            line,
            file_texts[path],
            modules,
        ):
            if check in ignored and current_count <= known_count:
                continue
            severity = "WARN" if check == "S5" else "FAIL"
            if severity == "FAIL":
                failures += 1
            print(f"{severity} {path}:{number} {check}: {line} - {hint}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
