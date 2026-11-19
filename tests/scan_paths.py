"""Walk the repo's own .py files for source-scanning tests, never into `.claude/`.

`.claude/worktrees/` holds the agent worktrees (20 copies of the repo, ~29,000 .py files on the main
checkout, 19/11/2026): a plain ``rglob`` read them all, flagged their code and killed xdist workers.
Directories are pruned while walking, so nothing under a skipped directory is even listed.
"""
import os
from pathlib import Path

ALWAYS_SKIP = frozenset({".claude", ".git", "__pycache__", "node_modules", "venv", ".venv"})


def py_files(root, skip_top=()):
    """Every ``*.py`` under ``root`` (sorted), skipping any directory named in ALWAYS_SKIP at
    any depth and the top-level directories in ``skip_top``."""
    root = Path(root)
    skip_top = set(skip_top)
    out = []
    for here, dirs, files in os.walk(root):
        top = Path(here) == root
        dirs[:] = [d for d in dirs if d not in ALWAYS_SKIP and not (top and d in skip_top)]
        out.extend(Path(here) / name for name in files if name.endswith(".py"))
    return sorted(out)
