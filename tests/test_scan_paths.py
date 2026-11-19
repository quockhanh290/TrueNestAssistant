"""The source-scanning tests never read files under `.claude/` (agent worktrees), 19/11/2026."""
from scan_paths import py_files


def _touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x = 1\n", encoding="utf-8")


def test_py_files_skips_claude_at_any_depth_and_top_skips(tmp_path):
    _touch(tmp_path / "bot.py")
    _touch(tmp_path / "intake" / "feat.py")
    _touch(tmp_path / ".claude" / "worktrees" / "agent-x" / "bot.py")
    _touch(tmp_path / "intake" / ".claude" / "deep.py")
    _touch(tmp_path / "tests" / "test_x.py")
    _touch(tmp_path / "pkg" / "tests" / "kept.py")
    got = {p.relative_to(tmp_path).as_posix() for p in py_files(tmp_path, skip_top={"tests"})}
    assert got == {"bot.py", "intake/feat.py", "pkg/tests/kept.py"}, got


def test_both_scanners_use_it_and_see_no_claude_file():
    import test_btnfit
    import test_changed_by_sources
    files = list(test_changed_by_sources._product_files())
    root = test_btnfit.ROOT
    assert files and not any(".claude" in p.relative_to(root).parts for p in files)
    src = (test_btnfit.ROOT / "tests" / "test_btnfit.py").read_text(encoding="utf-8")
    assert "rglob(" not in src.split("def _risky_buttons", 1)[1].split("\ndef ", 1)[0]
